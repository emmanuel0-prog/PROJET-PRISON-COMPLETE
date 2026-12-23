from unittest.mock import Mock, patch
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIRequestFactory

from core.models import (
    AffectationUtilisateur,
    Detenu,
    DocumentEcrou,
    Prison,
    Province,
    Ville,
    TraceurAudit,
)
from .views import MonthlyAIReportView
from .services import PrisonReportingAI


class OfficialReportAccessTests(TestCase):
    def setUp(self):
        self.factory = APIRequestFactory()
        self.user = get_user_model().objects.create_user(
            username="directeur-test",
            password="test-password",
            role="DIRECTEUR",
        )
        province = Province.objects.create(nom="Province de test")
        ville = Ville.objects.create(nom="Ville de test", province=province)
        self.prison = Prison.objects.create(
            nom="Établissement de test",
            code="TEST-001",
            adresse="Adresse de test",
            ville=ville,
            capacite=100,
            directeur="Directeur de test",
        )

    def post_report(self):
        raw_request = self.factory.post(
            "/api/ai/generer-rapport/",
            {"destinataire": "directeur"},
            format="json",
        )
        request = MonthlyAIReportView().initialize_request(raw_request)
        request.user = self.user
        return MonthlyAIReportView().post(request)

    def test_director_without_establishment_assignment_is_denied(self):
        response = self.post_report()

        self.assertEqual(response.status_code, 403)

    def test_population_metrics_match_the_establishment_records(self):
        Detenu.objects.create(
            prison=self.prison,
            nom="Agent",
            postnom="Test",
            prenom="Premier",
            sexe="M",
            date_naissance="1990-01-01",
            statut_juridique="PREVENU",
        )
        Detenu.objects.create(
            prison=self.prison,
            nom="Agent",
            postnom="Test",
            prenom="Seconde",
            sexe="F",
            date_naissance="2015-01-01",
            statut_juridique="CONDAMNE",
        )
        Detenu.objects.create(
            prison=self.prison,
            nom="Agent",
            postnom="Test",
            prenom="Troisième",
            sexe="M",
            date_naissance="1990-01-01",
            statut_juridique="DETENU_PREVENTIF",
        )
        Detenu.objects.create(
            prison=self.prison,
            nom="Agent",
            postnom="Test",
            prenom="Quatrième",
            sexe="F",
            date_naissance="1990-01-01",
            statut_juridique="CONDAMNE_PREVENTIF",
        )
        for statut in ("LIBERE", "MORT"):
            Detenu.objects.create(
                prison=self.prison,
                nom="Agent",
                postnom="Test",
                prenom=statut,
                sexe="M",
                date_naissance="1990-01-01",
                statut_juridique=statut,
            )

        metrics = PrisonReportingAI.__new__(PrisonReportingAI)._collect_monthly_metrics(
            prison_id=self.prison.pk
        )

        self.assertEqual(metrics["total_detenus"], 4)
        self.assertEqual(metrics["prevenus"], 2)
        self.assertEqual(metrics["condamnes"], 2)
        self.assertEqual(metrics["hommes"], 2)
        self.assertEqual(metrics["femmes"], 2)
        self.assertEqual(metrics["mineurs"], 1)
        self.assertEqual(metrics["capacite_totale"], 100)
        self.assertEqual(metrics["taux_occupation_pourcentage"], 4.0)

    def test_expired_custody_orders_are_not_counted_as_upcoming_alerts(self):
        detainee = Detenu.objects.create(
            prison=self.prison,
            nom="KABUYA",
            postnom="TEST",
            prenom="ODP",
            sexe="M",
            date_naissance="1990-01-01",
        )
        today = timezone.localdate()
        DocumentEcrou.objects.create(
            detenu=detainee,
            type_document="ODP",
            numero_document="ODP-EXPIRED",
            date_emission=today - timedelta(days=30),
            date_expiration=today - timedelta(days=1),
        )
        DocumentEcrou.objects.create(
            detenu=detainee,
            type_document="ODP",
            numero_document="ODP-UPCOMING",
            date_emission=today - timedelta(days=30),
            date_expiration=today + timedelta(days=1),
        )

        metrics = PrisonReportingAI.__new__(PrisonReportingAI)._collect_monthly_metrics(
            prison_id=self.prison.pk
        )

        self.assertEqual(metrics["alertes_ecrou_48h"], 1)

    @patch("ai_reports.views.PrisonReportingAI")
    def test_director_report_is_scoped_and_audited(self, reporter_class):
        AffectationUtilisateur.objects.create(
            utilisateur=self.user,
            etablissement=self.prison,
        )
        reporter = Mock()
        reporter.generate_report.return_value = "Rapport opérationnel"
        reporter.last_metrics = {
            "etablissement_id": self.prison.pk,
            "total_detenus": 0,
        }
        reporter_class.return_value = reporter

        response = self.post_report()

        self.assertEqual(response.status_code, 200)
        reporter.generate_report.assert_called_once_with(
            target_audience="directeur",
            prison_id=self.prison.pk,
        )
        audit = TraceurAudit.objects.get(audit_uuid=response.data["audit_id"])
        self.assertEqual(audit.etablissement_penitentiaire_id, self.prison.pk)
        self.assertEqual(audit.type_action, "EXPORT")
        self.assertTrue(TraceurAudit.verify_hash_chain())
        self.client.force_login(self.user)
        verification = self.client.get(reverse(
            "verify-official-report",
            kwargs={"audit_id": response.data["audit_id"]},
        ))
        self.assertEqual(verification.status_code, 200)
        self.assertTrue(verification.data["valid"])
        self.assertEqual(
            verification.data["report_sha256"],
            response.data["report_sha256"],
        )
