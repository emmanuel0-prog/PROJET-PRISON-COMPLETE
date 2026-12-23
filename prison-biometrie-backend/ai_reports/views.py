import logging
import hashlib
import uuid

from django.contrib.contenttypes.models import ContentType
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from core.middleware import get_current_ip, get_current_user
from core.models import AffectationUtilisateur, TraceurAudit
from users.permissions import HasDynamicPermission

from .services import PrisonReportingAI

logger = logging.getLogger(__name__)


class MonthlyAIReportView(APIView):
    permission_classes = [IsAuthenticated, HasDynamicPermission]
    permission_code = "generer_rapports_ia"

    def post(self, request):
        destinataire = request.data.get("destinataire")
        if destinataire not in ("ministre", "directeur"):
            return Response(
                {"error": "Le destinataire doit valoir 'ministre' ou 'directeur'."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        user = request.user
        prison_id = None
        if destinataire == "directeur":
            if getattr(user, "role", "") != "DIRECTEUR":
                return Response({"error": "Ce rapport est réservé aux directeurs."}, status=403)
            assignment = AffectationUtilisateur.objects.select_related("etablissement").filter(
                utilisateur=user
            ).first()
            if assignment is None:
                return Response(
                    {"error": "Aucun établissement n'est affecté à ce compte."},
                    status=status.HTTP_403_FORBIDDEN,
                )
            prison_id = assignment.etablissement_id
        elif not (
            getattr(user, "is_staff", False)
            or getattr(user, "role", "") in {"ADMIN", "MINISTRE", "INSPECTEUR"}
        ):
            return Response({"error": "Ce rapport national est réservé aux autorités habilitées."}, status=403)

        try:
            user = get_current_user() or user
            reporter = PrisonReportingAI()
            report_content = reporter.generate_report(
                target_audience=destinataire,
                prison_id=prison_id,
            )
            metrics = reporter.last_metrics
            report_sha256 = hashlib.sha256(
                report_content.encode("utf-8")
            ).hexdigest()
            audit_uuid = uuid.uuid4()
            audit_entry = TraceurAudit.objects.create(
                audit_uuid=audit_uuid,
                content_type=ContentType.objects.get_for_model(user),
                object_id=str(user.pk),
                type_action="EXPORT",
                table_concernee="Rapports",
                module="Rapports",
                entite_cible="Rapport IA mensuel",
                entite_id=str(audit_uuid),
                etat_ancien={},
                etat_actuel={
                    "destinataire": destinataire,
                    "report_sha256": report_sha256,
                },
                utilisateur=user,
                role_utilisateur=getattr(user, "role", ""),
                matricule_agent=getattr(user, "matricule", ""),
                etablissement_penitentiaire_id=prison_id,
                adresse_ip=get_current_ip(),
                user_agent=request.META.get("HTTP_USER_AGENT", ""),
                statut_succes_echec=True,
            )
            request._request.audit_logged = True
            return Response(
                {
                    "success": True,
                    "destinataire": destinataire,
                    "format": "Markdown",
                    "rapport_ia": report_content,
                    "metrics": metrics,
                    "audit_id": str(audit_entry.audit_uuid),
                    "report_sha256": report_sha256,
                    "generated_at": timezone.localtime(audit_entry.date_action).isoformat(),
                    "verification_url": request.build_absolute_uri(
                        f"/api/ai/verifier-rapport/{audit_entry.audit_uuid}/"
                    ),
                },
                status=status.HTTP_200_OK,
            )
        except Exception:
            logger.exception("Échec de génération du rapport institutionnel.")
            return Response(
                {"error": "Une erreur interne est survenue lors de la génération du rapport."},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )


@api_view(["GET"])
@permission_classes([AllowAny])
def verify_official_report(request, audit_id):
    entry = get_object_or_404(
        TraceurAudit,
        audit_uuid=audit_id,
        type_action="EXPORT",
        module="Rapports",
    )
    return Response({
        "valid": TraceurAudit.verify_hash_chain(),
        "audit_id": str(entry.audit_uuid),
        "generated_at": timezone.localtime(entry.date_action).isoformat(),
        "report_sha256": (entry.etat_actuel or {}).get("report_sha256"),
        "entry_hash": entry.entry_hash,
    })
