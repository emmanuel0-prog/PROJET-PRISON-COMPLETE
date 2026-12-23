from datetime import timedelta

from django.db import transaction
from django.utils import timezone
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from users.permissions import HasDynamicPermission

from .access import EstablishmentScopeMixin, scope_queryset
from .models import (
    Detenu,
    DocumentEcrou,
    AffectationUtilisateur,
    ProlongationDetention,
    Prison,
    TacheVigie,
)
from .serializers import (
    ProlongationDetentionSerializer,
    TacheVigieSerializer,
)

PRETRIAL_STATUSES = ("PREVENU", "DETENU_PREVENTIF", "CONDAMNE_PREVENTIF")


def _level_for_deadline(date_expiration):
    remaining = (date_expiration - timezone.localdate()).days
    if remaining < 0:
        return "CRITIQUE", "Échéance passée — vérification urgente requise", remaining
    if remaining <= 2:
        return "URGENT", "Échéance dans les 48 heures", remaining
    if remaining <= 7:
        return "URGENT", "Échéance dans les 7 jours", remaining
    return "ATTENTION", "Échéance dans les 30 jours", remaining


def _legal_alerts(detenus):
    detainees = list(
        detenus.filter(
            est_supprime=False,
            statut_juridique__in=PRETRIAL_STATUSES,
        ).select_related("prison__ville__province")
    )
    if not detainees:
        return []

    detainee_ids = [detainee.pk for detainee in detainees]
    documents = list(
        DocumentEcrou.objects.filter(
            detenu_id__in=detainee_ids,
            type_document="ODP",
            est_archive=False,
        ).select_related("detenu", "detenu__prison").order_by("date_emission", "pk")
    )
    extensions = list(
        ProlongationDetention.objects.filter(
            document_initial__detenu_id__in=detainee_ids,
        ).select_related(
            "document_initial",
            "document_prolongation",
            "document_initial__detenu",
        )
    )
    superseded_document_ids = {
        extension.document_initial_id
        for extension in extensions
        if extension.statut_verification == "VALIDEE"
        and extension.document_prolongation.verification_statut == "VALIDE"
    }
    pending_extension_document_ids = {
        extension.document_prolongation_id
        for extension in extensions
        if extension.statut_verification != "VALIDEE"
        or extension.document_prolongation.verification_statut != "VALIDE"
    }

    documents_by_detainee = {}
    for document in documents:
        documents_by_detainee.setdefault(document.detenu_id, []).append(document)
    extensions_by_detainee = {}
    for extension in extensions:
        extensions_by_detainee.setdefault(
            extension.document_initial.detenu_id,
            [],
        ).append(extension)

    alerts = []
    today = timezone.localdate()
    for detainee in detainees:
        detainee_documents = documents_by_detainee.get(detainee.pk, [])
        current_documents = [
            document
            for document in detainee_documents
            if document.pk not in superseded_document_ids
            and document.pk not in pending_extension_document_ids
        ]
        current_document = current_documents[-1] if current_documents else None
        full_name = " ".join(
            value for value in (detainee.nom, detainee.postnom, detainee.prenom) if value
        )

        def append_alert(level, title, detail, document=None, days=None, extension=None):
            alerts.append({
                "id": f"detenu-{detainee.pk}-{document.pk if document else 'titre'}",
                "detenu_id": detainee.pk,
                "detenu_nom_complet": full_name,
                "detenu_matricule": detainee.matricule,
                "etablissement_id": detainee.prison_id,
                "etablissement_nom": detainee.prison.nom,
                "province_nom": detainee.prison.ville.province.nom,
                "document_id": document.pk if document else None,
                "extension_id": extension.pk if extension else None,
                "reference_document": document.numero_document if document else None,
                "document_date_emission": document.date_emission if document else None,
                "date_expiration": document.date_expiration if document else None,
                "jours_restants": days,
                "verification_statut": document.verification_statut if document else None,
                "niveau": level,
                "titre": title,
                "detail": detail,
            })

        if current_document is None:
            append_alert(
                "CRITIQUE",
                "Pièce ODP à identifier",
                "Aucune pièce ODP active n'est enregistrée. Vérification du dossier par un agent requise.",
            )
        elif current_document.verification_statut == "REJETE":
            append_alert(
                "CRITIQUE",
                "Pièce à régulariser",
                current_document.note_verification or "La pièce a été rejetée lors d'une vérification humaine.",
                current_document,
            )
        elif current_document.verification_statut != "VALIDE":
            append_alert(
                "URGENT",
                "Vérification humaine requise",
                "La pièce n'a pas encore été vérifiée par un agent habilité.",
                current_document,
            )
        elif current_document.date_expiration is None:
            append_alert(
                "ATTENTION",
                "Échéance à confirmer",
                "Aucune date d'expiration n'est enregistrée sur cette pièce.",
                current_document,
            )
        elif current_document.date_expiration <= today + timedelta(days=30):
            level, message, days = _level_for_deadline(
                current_document.date_expiration
            )
            append_alert(
                level,
                message,
                "La date est reprise de la pièce et doit être confirmée par le greffe; elle ne décide pas d'une libération.",
                current_document,
                days,
            )

        for extension in extensions_by_detainee.get(detainee.pk, []):
            if (
                extension.statut_verification != "VALIDEE"
                or extension.document_prolongation.verification_statut != "VALIDE"
            ):
                append_alert(
                    "URGENT",
                    "Prolongation en attente de vérification",
                    "La nouvelle pièce ne remplace pas le titre actif tant que sa vérification humaine n'est pas validée.",
                    extension.document_prolongation,
                    extension=extension,
                )

    priority = {"CRITIQUE": 0, "URGENT": 1, "ATTENTION": 2, "INFORMATION": 3}
    return sorted(
        alerts,
        key=lambda alert: (
            priority.get(alert["niveau"], 4),
            alert["jours_restants"] if alert["jours_restants"] is not None else -1,
            alert["detenu_nom_complet"],
        ),
    )


def create_document_tasks(document, creator):
    if document.type_document != "ODP":
        return

    today = timezone.localdate()
    if document.verification_statut != "VALIDE":
        TacheVigie.objects.get_or_create(
            cle_automatique=f"document-{document.pk}-verification",
            defaults={
                "detenu": document.detenu,
                "document": document,
                "type_tache": "VERIFIER_TITRE",
                "titre": f"Vérifier la pièce {document.numero_document}",
                "description": "Comparer la référence et les dates avec la pièce officielle jointe.",
                "niveau": "URGENT",
                "date_echeance": today,
                "cree_par": creator,
            },
        )
    if document.date_expiration:
        task_date = max(today, document.date_expiration - timedelta(days=30))
        TacheVigie.objects.get_or_create(
            cle_automatique=f"document-{document.pk}-echeance",
            defaults={
                "detenu": document.detenu,
                "document": document,
                "type_tache": "SUIVRE_ECHEANCE",
                "titre": f"Suivre l'échéance {document.numero_document}",
                "description": "Confirmer la suite procédurale sur la base de pièces officielles.",
                "niveau": "ATTENTION",
                "date_echeance": task_date,
                "cree_par": creator,
            },
        )


def _close_related_tasks(queryset, user, resolution):
    now = timezone.now()
    for task in queryset.filter(statut__in=("OUVERTE", "EN_COURS")):
        task.statut = "TERMINEE"
        task.resolution = resolution
        task.termine_par = user
        task.date_terminee = now
        task.save()


class VigieProceduraleAPIView(APIView):
    permission_classes = [IsAuthenticated, HasDynamicPermission]
    permission_code = "view_vigie_local"

    def get(self, request):
        detainees = scope_queryset(
            Detenu.objects.all(),
            request.user,
            "prison",
        )
        alerts = _legal_alerts(detainees)
        tasks = scope_queryset(
            TacheVigie.objects.select_related(
                "detenu",
                "document",
                "assigne_a",
                "cree_par",
            ),
            request.user,
            "detenu__prison",
        ).filter(statut__in=("OUVERTE", "EN_COURS"))
        documents = scope_queryset(
            DocumentEcrou.objects.filter(
                type_document="ODP",
                est_archive=False,
            ).select_related("detenu"),
            request.user,
            "detenu__prison",
        )
        extensions = scope_queryset(
            ProlongationDetention.objects.select_related(
                "document_initial",
                "document_prolongation",
                "document_initial__detenu",
                "verifie_par",
            ),
            request.user,
            "document_initial__detenu__prison",
        )

        counts = {
            level.lower(): sum(alert["niveau"] == level for alert in alerts)
            for level in ("CRITIQUE", "URGENT", "ATTENTION")
        }
        return Response({
            "indicateurs": {
                **counts,
                "taches_ouvertes": tasks.count(),
                "dossiers_surveillees": len({
                    alert["detenu_id"] for alert in alerts
                }),
            },
            "alertes": alerts,
            "taches": TacheVigieSerializer(tasks, many=True).data,
            "documents": [
                {
                    "id": document.pk,
                    "detenu_id": document.detenu_id,
                    "detenu_nom_complet": (
                        f"{document.detenu.nom} {document.detenu.postnom} "
                        f"{document.detenu.prenom}"
                    ).strip(),
                    "detenu_matricule": document.detenu.matricule,
                    "numero_document": document.numero_document,
                    "date_emission": document.date_emission,
                    "date_expiration": document.date_expiration,
                    "verification_statut": document.verification_statut,
                    "a_fichier": bool(document.fichier_scanne),
                }
                for document in documents.order_by("-date_emission", "-pk")
            ],
            "prolongations": ProlongationDetentionSerializer(
                extensions,
                many=True,
            ).data,
            "rappel": (
                "Les alertes signalent des vérifications à effectuer. "
                "Elles ne constituent pas une décision judiciaire ni une autorisation de libération."
            ),
        })


class VigieNationaleAPIView(APIView):
    permission_classes = [IsAuthenticated, HasDynamicPermission]
    permission_code = "view_vigie_national"

    def get(self, request):
        if request.user.role not in {"ADMIN", "INSPECTEUR", "MINISTRE"} and not request.user.is_superuser:
            raise PermissionDenied("Cette synthèse agrégée est réservée aux profils nationaux habilités.")

        alerts = _legal_alerts(Detenu.objects.all())
        by_establishment = {}
        for alert in alerts:
            row = by_establishment.setdefault(
                alert["etablissement_id"],
                {
                    "etablissement_id": alert["etablissement_id"],
                    "etablissement": alert["etablissement_nom"],
                    "province": alert["province_nom"],
                    "_dossiers_ids": set(),
                    "critiques": 0,
                    "urgentes": 0,
                    "attention": 0,
                },
            )
            row["_dossiers_ids"].add(alert["detenu_id"])
            row[{
                "CRITIQUE": "critiques",
                "URGENT": "urgentes",
                "ATTENTION": "attention",
            }[alert["niveau"]]] += 1

        prisons = Prison.objects.select_related("ville__province").order_by(
            "nom"
        ).values_list("id", "nom", "ville__province__nom")
        rows = []
        for prison_id, name, province in prisons:
            row = by_establishment.get(
                prison_id,
                {
                    "etablissement_id": prison_id,
                    "etablissement": name,
                    "province": province,
                    "_dossiers_ids": set(),
                    "critiques": 0,
                    "urgentes": 0,
                    "attention": 0,
                },
            )
            row["dossiers_a_verifier"] = len(row.pop("_dossiers_ids"))
            rows.append(row)
        return Response({
            "etablissements": rows,
            "rappel": "Indicateurs agrégés; aucune décision de libération n'est automatisée.",
        })


class ProlongationDetentionViewSet(
    EstablishmentScopeMixin,
    viewsets.ModelViewSet,
):
    establishment_lookup = "document_initial__detenu__prison"
    queryset = ProlongationDetention.objects.select_related(
        "document_initial",
        "document_prolongation",
        "document_initial__detenu",
        "cree_par",
        "verifie_par",
    )
    serializer_class = ProlongationDetentionSerializer
    http_method_names = ["get", "post", "head", "options"]
    permission_classes = [IsAuthenticated, HasDynamicPermission]

    def get_permissions(self):
        self.permission_code = {
            "list": "view_vigie_local",
            "retrieve": "view_vigie_local",
            "agents": "view_vigie_local",
            "verifier": "validate_vigie",
        }.get(self.action, "manage_vigie")
        return [permission() for permission in self.permission_classes]

    def perform_create(self, serializer):
        self._validate_write_scope(serializer)
        extension = serializer.save(cree_par=self.request.user)
        create_document_tasks(
            extension.document_prolongation,
            self.request.user,
        )
        TacheVigie.objects.get_or_create(
            cle_automatique=f"prolongation-{extension.pk}-verification",
            defaults={
                "detenu": extension.document_initial.detenu,
                "document": extension.document_prolongation,
                "prolongation": extension,
                "type_tache": "SUIVRE_PROLONGATION",
                "titre": f"Vérifier la prolongation {extension.document_prolongation.numero_document}",
                "description": "Vérifier la pièce officielle et les dates avant de valider la prolongation.",
                "niveau": "URGENT",
                "date_echeance": timezone.localdate(),
                "cree_par": self.request.user,
            },
        )

    @action(detail=True, methods=["post"], url_path="verifier")
    def verifier(self, request, pk=None):
        extension = self.get_object()
        decision = request.data.get("decision")
        note = str(request.data.get("note", "")).strip()
        if decision not in {"VALIDEE", "REJETEE"}:
            raise ValidationError({"decision": "Choisissez VALIDEE ou REJETEE."})
        if decision == "REJETEE" and not note:
            raise ValidationError({"note": "La justification du rejet est obligatoire."})
        document = extension.document_prolongation
        if decision == "VALIDEE":
            if extension.cree_par_id == request.user.pk:
                raise PermissionDenied("La prolongation doit être vérifiée par un autre agent habilité.")
            if extension.document_initial.verification_statut != "VALIDE":
                raise ValidationError({
                    "document_initial": "Le titre initial n'est plus vérifié."
                })
            if not document.fichier_scanne or not document.date_expiration:
                raise ValidationError({
                    "document_prolongation": "La pièce scannée et sa date d'échéance sont requises."
                })

        with transaction.atomic():
            extension.statut_verification = decision
            extension.verifie_par = request.user
            extension.date_verification = timezone.now()
            extension.note_verification = note
            extension.save()
            document.verification_statut = (
                "VALIDE" if decision == "VALIDEE" else "REJETE"
            )
            document.verifie_par = request.user
            document.date_verification = extension.date_verification
            document.note_verification = note
            document.save()
            _close_related_tasks(
                TacheVigie.objects.filter(prolongation=extension),
                request.user,
                note or "Vérification humaine terminée.",
            )
            if decision == "REJETEE":
                TacheVigie.objects.get_or_create(
                    cle_automatique=f"prolongation-{extension.pk}-regularisation",
                    defaults={
                        "detenu": extension.document_initial.detenu,
                        "document": document,
                        "prolongation": extension,
                        "type_tache": "REGULARISER_TITRE",
                        "titre": f"Régulariser la prolongation {document.numero_document}",
                        "description": note,
                        "niveau": "CRITIQUE",
                        "date_echeance": timezone.localdate(),
                        "cree_par": request.user,
                    },
                )

        return Response(self.get_serializer(extension).data)


class TacheVigieViewSet(EstablishmentScopeMixin, viewsets.ModelViewSet):
    establishment_lookup = "detenu__prison"
    queryset = TacheVigie.objects.select_related(
        "detenu",
        "document",
        "prolongation",
        "assigne_a",
        "cree_par",
        "termine_par",
    )
    serializer_class = TacheVigieSerializer
    http_method_names = ["get", "post", "patch", "head", "options"]
    permission_classes = [IsAuthenticated, HasDynamicPermission]

    def get_permissions(self):
        self.permission_code = (
            "view_vigie_local"
            if self.action in {"list", "retrieve"}
            else "manage_vigie"
        )
        return [permission() for permission in self.permission_classes]

    def perform_create(self, serializer):
        self._validate_write_scope(serializer)
        serializer.save(cree_par=self.request.user)

    def perform_update(self, serializer):
        self._validate_write_scope(serializer)
        previous_status = serializer.instance.statut
        next_status = serializer.validated_data.get("statut", previous_status)
        if next_status == "TERMINEE":
            serializer.save(
                termine_par=self.request.user,
                date_terminee=timezone.now(),
            )
            return
        if previous_status == "TERMINEE":
            serializer.save(termine_par=None, date_terminee=None)
            return
        serializer.save()

    @action(detail=False, methods=["get"], url_path="agents")
    def agents(self, request):
        establishment_ids = (
            self.request.user.affectation_penitentiaire.etablissement_id
            if hasattr(self.request.user, "affectation_penitentiaire")
            else None
        )
        if establishment_ids is None:
            requested_id = request.query_params.get("etablissement_id")
            if not request.user.is_superuser or not requested_id:
                return Response([])
            establishment_ids = requested_id

        assignments = AffectationUtilisateur.objects.filter(
            etablissement_id=establishment_ids,
            utilisateur__is_active=True,
            utilisateur__role__in=("DIRECTEUR", "GREFFIER"),
        ).select_related("utilisateur").order_by("utilisateur__username")
        return Response([
            {
                "id": str(assignment.utilisateur_id),
                "username": assignment.utilisateur.username,
                "nom_complet": assignment.utilisateur.get_full_name()
                or assignment.utilisateur.username,
                "role": assignment.utilisateur.role,
            }
            for assignment in assignments
        ])
