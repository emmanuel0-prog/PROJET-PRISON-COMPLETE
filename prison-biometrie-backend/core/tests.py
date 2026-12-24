import json
from types import SimpleNamespace
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.contrib.contenttypes.models import ContentType
from django.core.exceptions import ValidationError
from django.test import RequestFactory, SimpleTestCase, TestCase
from django.urls import reverse
from rest_framework.exceptions import ValidationError as SerializerValidationError
from rest_framework.parsers import JSONParser
from rest_framework.request import Request
from rest_framework.test import APIClient, APIRequestFactory, force_authenticate

from users.models import Permission, RolePermission

from .middleware import AuditMiddleware
from .models import (
    AffectationUtilisateur,
    Article,
    Detenu,
    MouvementStock,
    Prison,
    Province,
    TraceurAudit,
    Ville,
)
from .serializers import RationAlimentaireSerializer, VisiteurSerializer
from .views import CanInspectAudit, DashboardStatsView, MouvementStockAPIView


class EstablishmentScopeTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username="directeur-scope",
            password="test-password",
            role="DIRECTEUR",
        )
        permission, _ = Permission.objects.get_or_create(
            code="view_detenu",
            defaults={"name": "Voir les détenus"},
        )
        RolePermission.objects.get_or_create(
            role="DIRECTEUR",
            permission=permission,
        )
        history_permission, _ = Permission.objects.get_or_create(
            code="view_detenu_history",
            defaults={"name": "Consulter l'historique des détenus"},
        )
        dashboard_permission, _ = Permission.objects.get_or_create(
            code="dashboard_view",
            defaults={"name": "Consulter le tableau de bord"},
        )
        RolePermission.objects.get_or_create(
            role="DIRECTEUR",
            permission=history_permission,
        )
        RolePermission.objects.get_or_create(
            role="DIRECTEUR",
            permission=dashboard_permission,
        )
        self.province = Province.objects.create(nom="Province scope")
        self.ville = Ville.objects.create(
            nom="Ville scope",
            province=self.province,
        )
        self.prison = self.create_prison("SITE-001")
        self.other_prison = self.create_prison("SITE-002")
        AffectationUtilisateur.objects.create(
            utilisateur=self.user,
            etablissement=self.prison,
        )
        self.own_detainee = self.create_detainee(self.prison, "Propre")
        self.other_detainee = self.create_detainee(self.other_prison, "Autre")
        self.client = APIClient()
        self.client.force_authenticate(self.user)

    def create_prison(self, code):
        return Prison.objects.create(
            nom=f"Établissement {code}",
            code=code,
            adresse="Adresse de test",
            ville=self.ville,
            capacite=100,
            directeur="Directeur",
        )

    @staticmethod
    def create_detainee(prison, first_name):
        return Detenu.objects.create(
            prison=prison,
            nom="KABUYA",
            postnom="TEST",
            prenom=first_name,
            sexe="M",
            date_naissance="1990-01-01",
        )

    def test_director_lists_only_detainees_in_the_assigned_establishment(self):
        response = self.client.get(reverse("detenu-list"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual([row["id"] for row in response.data], [self.own_detainee.pk])

    def test_mobile_detainee_list_is_scoped_and_excludes_sensitive_fields(self):
        response = self.client.get(reverse("detenu-mobile"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual([row["id"] for row in response.data], [self.own_detainee.pk])
        self.assertEqual(
            set(response.data[0]),
            {
                "id",
                "matricule",
                "nom_complet",
                "sexe",
                "statut_juridique",
                "statut_juridique_label",
                "date_entree",
                "etat",
                "prison_nom",
                "pavillon_actuel",
                "cellule_actuelle",
            },
        )

    def test_mobile_detainee_list_requires_view_permission(self):
        unauthorized_user = get_user_model().objects.create_user(
            username="agent-without-detainee-access",
            password="test-password",
            role="AGENT",
        )
        self.client.force_authenticate(unauthorized_user)

        response = self.client.get(reverse("detenu-mobile"))

        self.assertEqual(response.status_code, 403)

    def test_director_cannot_retrieve_another_establishments_detainee(self):
        response = self.client.get(
            reverse("detenu-detail", kwargs={"pk": self.other_detainee.pk})
        )

        self.assertEqual(response.status_code, 404)

    def test_director_cannot_create_a_detainee_at_another_establishment(self):
        permission, _ = Permission.objects.get_or_create(
            code="add_detenu",
            defaults={"name": "Ajouter un détenu"},
        )
        RolePermission.objects.get_or_create(
            role="DIRECTEUR",
            permission=permission,
        )

        response = self.client.post(
            reverse("detenu-list"),
            {
                "prison": self.other_prison.pk,
                "nom": "KABUYA",
                "postnom": "TEST",
                "prenom": "Interdit",
                "sexe": "M",
                "date_naissance": "1990-01-01",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 403)
        self.assertFalse(Detenu.objects.filter(prenom="Interdit").exists())

    def test_director_cannot_read_another_establishments_medical_history(self):
        response = self.client.get(
            reverse(
                "historique_detenu",
                kwargs={"detenu_id": self.other_detainee.pk},
            )
        )

        self.assertEqual(response.status_code, 404)

    def test_dashboard_statistics_are_scoped_to_assigned_establishment(self):
        request = APIRequestFactory().get("/api/dashboard-stats/")
        force_authenticate(request, user=self.user)

        response = DashboardStatsView.as_view()(request)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["total"], 1)
        self.assertEqual(response.data["prevenus"], 1)
        self.assertEqual(response.data["condamnes"], 0)

    def test_minister_can_read_national_prisons_and_detainees(self):
        minister = get_user_model().objects.create_user(
            username="minister-national-scope",
            password="test-password",
            role="MINISTRE",
        )
        for code, name in (
            ("view_prison", "Voir les établissements"),
            ("view_detenu", "Voir les détenus"),
        ):
            permission, _ = Permission.objects.get_or_create(
                code=code,
                defaults={"name": name},
            )
            RolePermission.objects.get_or_create(
                role=minister.role,
                permission=permission,
            )
        self.client.force_authenticate(minister)

        prisons_response = self.client.get(reverse("prison-list"))
        detainees_response = self.client.get(reverse("detenu-list"))

        self.assertEqual(prisons_response.status_code, 200)
        self.assertEqual(detainees_response.status_code, 200)
        self.assertEqual(
            {row["id"] for row in prisons_response.data},
            {self.prison.pk, self.other_prison.pk},
        )
        self.assertEqual(
            {row["id"] for row in detainees_response.data},
            {self.own_detainee.pk, self.other_detainee.pk},
        )


class OptionalFaceRecognitionTests(TestCase):
    def test_staff_pointage_reports_facial_recognition_unavailable(self):
        user = get_user_model().objects.create_user(
            username="pointage-no-face-library",
            password="test-password",
            role="AGENT",
        )
        client = APIClient()
        client.force_authenticate(user)

        with patch("core.views.face_recognition", None):
            response = client.post(reverse("pointage-scanner"), {}, format="json")

        self.assertEqual(response.status_code, 503)
        self.assertIn("reconnaissance faciale", response.data["error"])


class TraceurAuditTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username="audit-test",
            password="test-password",
            role="INSPECTEUR",
        )
        self.content_type = ContentType.objects.get_for_model(self.user)

    def create_entry(self, **overrides):
        fields = {
            "content_type": self.content_type,
            "object_id": str(self.user.pk),
            "type_action": "UPDATE",
            "table_concernee": "Detenu",
            "module": "Detenus",
            "entite_cible": "Detenu",
            "entite_id": "detenu-42",
            "etat_ancien": {"etat": "ABSENT"},
            "etat_actuel": {"etat": "PRESENT"},
            "utilisateur": self.user,
            "role_utilisateur": "INSPECTEUR",
            "adresse_ip": "127.0.0.1",
            "user_agent": "Audit test",
            "statut_succes_echec": True,
        }
        fields.update(overrides)
        return TraceurAudit.objects.create(**fields)

    def test_hash_chain_links_entries_and_verifies(self):
        first = self.create_entry()
        second = self.create_entry(type_action="READ_SENSITIVE")

        self.assertEqual(second.previous_hash, first.entry_hash)
        self.assertEqual(len(first.entry_hash), 64)
        self.assertTrue(TraceurAudit.verify_hash_chain())

    def test_audit_entries_cannot_be_updated_or_deleted(self):
        entry = self.create_entry()

        with self.assertRaises(ValidationError):
            entry.save()
        with self.assertRaises(ValidationError):
            TraceurAudit.objects.filter(pk=entry.pk).update(type_action="DELETE")
        with self.assertRaises(ValidationError):
            entry.delete()
        with self.assertRaises(ValidationError):
            TraceurAudit.objects.filter(pk=entry.pk).delete()
        with self.assertRaises(ValidationError):
            TraceurAudit.objects.bulk_create([entry])

    def test_api_request_is_recorded_with_outcome_and_actor(self):
        request = RequestFactory().get("/api/detenus/42/")
        request.user = self.user

        AuditMiddleware(lambda unused_request: None).record_api_request(
            request,
            status_code=403,
        )

        entry = TraceurAudit.objects.get(entite_id="42")
        self.assertEqual(entry.type_action, "READ_SENSITIVE")
        self.assertEqual(entry.role_utilisateur, "INSPECTEUR")
        self.assertFalse(entry.statut_succes_echec)

    def test_inspector_can_read_audit_but_greffier_cannot(self):
        permission = CanInspectAudit()
        request = RequestFactory().get("/api/audit-logs/")
        request.user = self.user
        self.assertTrue(permission.has_permission(request, None))

        self.user.role = "GREFFIER"
        request.user = self.user
        self.assertFalse(permission.has_permission(request, None))


class VisiteurSerializerTests(SimpleTestCase):
    def test_visit_exposes_full_detainee_name(self):
        detenu = SimpleNamespace(nom="KABUYA", postnom="MUKENDI", prenom="Jean")
        visiteur = SimpleNamespace(detenu_visite=detenu)

        self.assertEqual(
            VisiteurSerializer().get_detenu_visite_nom(visiteur),
            "KABUYA MUKENDI Jean",
        )

    def test_visit_rejects_released_or_deleted_detainees(self):
        serializer = VisiteurSerializer()
        for detenu in (
            SimpleNamespace(est_supprime=True, statut_juridique="CONDAMNE"),
            SimpleNamespace(est_supprime=False, statut_juridique="LIBERE"),
            SimpleNamespace(est_supprime=False, statut_juridique="MORT"),
        ):
            with self.subTest(detenue=detenu):
                with self.assertRaises(SerializerValidationError):
                    serializer.validate_detenu_visite(detenu)


class RationAlimentaireSerializerTests(SimpleTestCase):
    def test_served_count_cannot_exceed_expected_count(self):
        serializer = RationAlimentaireSerializer(data={
            'repas': 'DEJEUNER',
            'total_attendu': 100,
            'total_servi': 101,
        })

        self.assertFalse(serializer.is_valid())
        self.assertIn('total_servi', serializer.errors)

    def test_valid_ration_reports_missing_servings(self):
        serializer = RationAlimentaireSerializer(data={
            'repas': 'DINER',
            'total_attendu': 100,
            'total_servi': 96,
        })

        self.assertTrue(serializer.is_valid(), serializer.errors)


class MouvementStockTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username="stock-test",
            password="test-password",
            role="INTENDANT",
        )
        province = Province.objects.create(nom="Province stock")
        ville = Ville.objects.create(nom="Ville stock", province=province)
        prison = Prison.objects.create(
            nom="Établissement stock",
            code="STOCK-001",
            adresse="Adresse de test",
            ville=ville,
            capacite=100,
            directeur="Directeur",
        )
        AffectationUtilisateur.objects.create(
            utilisateur=self.user,
            etablissement=prison,
        )
        self.article = Article.objects.create(
            nom="Riz test",
            categorie="Alimentation",
            quantite=8,
            unite="sac",
            prison=prison,
        )

    def submit_movement(self, payload):
        django_request = RequestFactory().post(
            "/api/stocks/mouvement/",
            data=json.dumps(payload),
            content_type="application/json",
        )
        request = Request(django_request, parsers=[JSONParser()])
        request.user = self.user
        return MouvementStockAPIView().post(request)

    def test_stock_is_updated_once_and_transaction_reference_is_returned(self):
        response = self.submit_movement({
            "article_id": self.article.pk,
            "type_mouvement": "SORTIE",
            "quantite": 3,
            "motif": "Pavillon A",
        })

        self.article.refresh_from_db()
        self.assertEqual(response.status_code, 201)
        self.assertEqual(self.article.quantite, 5)
        self.assertTrue(response.data["transaction_id"].startswith("MVT-"))
        self.assertEqual(MouvementStock.objects.filter(article=self.article).count(), 1)

    def test_invalid_or_insufficient_movement_does_not_change_stock(self):
        response = self.submit_movement({
            "article_id": self.article.pk,
            "type_mouvement": "SORTIE",
            "quantite": 9,
            "motif": "Pavillon A",
        })

        self.article.refresh_from_db()
        self.assertEqual(response.status_code, 400)
        self.assertEqual(self.article.quantite, 8)
        self.assertFalse(MouvementStock.objects.filter(article=self.article).exists())
