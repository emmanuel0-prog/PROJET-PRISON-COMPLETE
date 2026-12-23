from datetime import date, timedelta
from tempfile import TemporaryDirectory
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from rest_framework.test import APIClient

from users.models import Permission, RolePermission

from .models import (
    AffectationUtilisateur,
    Detenu,
    DocumentEcrou,
    Prison,
    Province,
    Ville,
)
from .vigie import _legal_alerts, _level_for_deadline


class DeadlinePriorityTests(TestCase):
    @patch("core.vigie.timezone.localdate", return_value=date(2026, 5, 10))
    def test_deadlines_are_operational_priorities_not_release_decisions(self, _today):
        self.assertEqual(_level_for_deadline(date(2026, 5, 9))[0], "CRITIQUE")
        self.assertEqual(_level_for_deadline(date(2026, 5, 12))[0], "URGENT")
        self.assertEqual(_level_for_deadline(date(2026, 5, 17))[0], "URGENT")
        self.assertEqual(_level_for_deadline(date(2026, 6, 9))[0], "ATTENTION")


class VigieAccessTests(TestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._media_directory = TemporaryDirectory()
        cls._media_settings = override_settings(
            MEDIA_ROOT=cls._media_directory.name,
        )
        cls._media_settings.enable()

    @classmethod
    def tearDownClass(cls):
        cls._media_settings.disable()
        cls._media_directory.cleanup()
        super().tearDownClass()

    def setUp(self):
        user_model = get_user_model()
        self.creator = user_model.objects.create_user(
            username="vigie-greffier-a",
            password="test-password",
            role="GREFFIER",
        )
        self.reviewer = user_model.objects.create_user(
            username="vigie-greffier-b",
            password="test-password",
            role="GREFFIER",
        )
        for code, label in (
            ("view_vigie_local", "Consulter la Vigie locale"),
            ("manage_vigie", "Gérer les tâches de la Vigie"),
            ("validate_vigie", "Vérifier une pièce"),
            ("gerer_documents", "Gérer les documents d'écrou"),
        ):
            permission, _ = Permission.objects.get_or_create(
                code=code,
                defaults={"name": label},
            )
            RolePermission.objects.get_or_create(
                role="GREFFIER",
                permission=permission,
            )

        province = Province.objects.create(nom="Province Vigie")
        city = Ville.objects.create(nom="Ville Vigie", province=province)
        self.prison = self.create_prison(city, "VIGIE-001")
        self.other_prison = self.create_prison(city, "VIGIE-002")
        AffectationUtilisateur.objects.create(
            utilisateur=self.creator,
            etablissement=self.prison,
        )
        AffectationUtilisateur.objects.create(
            utilisateur=self.reviewer,
            etablissement=self.prison,
        )
        self.detenu = self.create_detenu(self.prison, "Aline")
        self.autre_detenu = self.create_detenu(self.other_prison, "Jean")
        self.client = APIClient()

    @staticmethod
    def create_prison(city, code):
        return Prison.objects.create(
            nom=f"Établissement {code}",
            code=code,
            adresse="Adresse de test",
            ville=city,
            capacite=100,
            directeur="Direction de test",
        )

    @staticmethod
    def create_detenu(prison, prenom):
        return Detenu.objects.create(
            prison=prison,
            nom="KABUYA",
            postnom="TEST",
            prenom=prenom,
            sexe="F" if prenom == "Aline" else "M",
            date_naissance=date(1990, 1, 1),
        )

    def add_scan(self):
        return SimpleUploadedFile(
            "ordonnance.pdf",
            b"%PDF-1.4 test",
            content_type="application/pdf",
        )

    def test_local_dashboard_is_scoped_to_assigned_establishment(self):
        self.client.force_authenticate(self.creator)

        response = self.client.get(reverse("vigie-procedurale"))

        self.assertEqual(response.status_code, 200)
        displayed_names = [alert["detenu_nom_complet"] for alert in response.data["alertes"]]
        self.assertIn("KABUYA TEST Aline", displayed_names)
        self.assertNotIn("KABUYA TEST Jean", displayed_names)

    def test_document_creator_cannot_verify_but_another_agent_can(self):
        document = DocumentEcrou.objects.create(
            detenu=self.detenu,
            type_document="ODP",
            numero_document="ODP-TEST-001",
            fichier_scanne=self.add_scan(),
            date_emission=date.today(),
            date_expiration=date.today() + timedelta(days=40),
            enregistre_par=self.creator,
        )
        url = reverse("documentecrou-verifier-document", kwargs={"pk": document.pk})

        self.client.force_authenticate(self.creator)
        denied = self.client.post(url, {"decision": "VALIDE"}, format="json")
        self.assertEqual(denied.status_code, 403)

        self.client.force_authenticate(self.reviewer)
        accepted = self.client.post(url, {"decision": "VALIDE"}, format="json")
        self.assertEqual(accepted.status_code, 200)
        document.refresh_from_db()
        self.detenu.refresh_from_db()
        self.assertEqual(document.verification_statut, "VALIDE")
        self.assertEqual(self.detenu.statut_juridique, "PREVENU")

    def test_pending_extension_is_an_alert_and_does_not_replace_verified_title(self):
        initial = DocumentEcrou.objects.create(
            detenu=self.detenu,
            type_document="ODP",
            numero_document="ODP-INITIAL",
            fichier_scanne=self.add_scan(),
            date_emission=date.today() - timedelta(days=10),
            date_expiration=date.today() + timedelta(days=40),
            verification_statut="VALIDE",
            enregistre_par=self.creator,
        )
        extension = DocumentEcrou.objects.create(
            detenu=self.detenu,
            type_document="ODP",
            numero_document="ODP-PROLONGATION",
            fichier_scanne=self.add_scan(),
            date_emission=date.today(),
            date_expiration=date.today() + timedelta(days=80),
            enregistre_par=self.creator,
        )
        from .models import ProlongationDetention

        prolongation = ProlongationDetention.objects.create(
            document_initial=initial,
            document_prolongation=extension,
            date_expiration_precedente=initial.date_expiration,
            cree_par=self.creator,
        )

        alerts = _legal_alerts(Detenu.objects.filter(pk=self.detenu.pk))

        self.assertEqual(len(alerts), 1)
        self.assertEqual(alerts[0]["extension_id"], prolongation.pk)
        self.assertEqual(alerts[0]["document_id"], extension.pk)
        extension.refresh_from_db()
        self.assertEqual(extension.verification_statut, "A_VERIFIER")
        self.assertEqual(initial.verification_statut, "VALIDE")

    def test_extension_without_scanned_official_document_is_rejected(self):
        initial = DocumentEcrou.objects.create(
            detenu=self.detenu,
            type_document="ODP",
            numero_document="ODP-INITIAL-FILE",
            fichier_scanne=self.add_scan(),
            date_emission=date.today() - timedelta(days=10),
            date_expiration=date.today() + timedelta(days=40),
            verification_statut="VALIDE",
            enregistre_par=self.creator,
        )
        extension = DocumentEcrou.objects.create(
            detenu=self.detenu,
            type_document="ODP",
            numero_document="ODP-SANS-SCAN",
            date_emission=date.today(),
            date_expiration=date.today() + timedelta(days=80),
            enregistre_par=self.creator,
        )
        self.client.force_authenticate(self.creator)

        response = self.client.post(
            reverse("vigie-prolongation-list"),
            {
                "document_initial": initial.pk,
                "document_prolongation": extension.pk,
            },
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("document_prolongation", response.data)
