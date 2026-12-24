from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone
from django.urls import reverse
from rest_framework.test import APIClient

from core.models import (
    AffectationUtilisateur,
    Detenu,
    Prison,
    Province,
    Ville,
    Visiteur,
)
from users.models import Permission, RolePermission

from .services.ia_avance_service import IAAvanceService
from .services.intelligence_service import IntelligenceService
from .views.intelligence_views import IntelligenceDashboardView


class DashboardPermissionSeedTests(TestCase):
    def test_seed_creates_permissions_for_ui_and_authorized_roles(self):
        from seed_permissions_full import seed_permissions

        seed_permissions()

        required_permissions = {
            "view_detenu",
            "view_prison",
            "view_carte_prisons",
            "view_dashboard_ia_avance",
            "dashboard_view",
            "view_dashboard_global",
            "dashboard_intelligence_view",
            "generer_rapports_ia",
        }
        self.assertTrue(
            required_permissions.issubset(
                set(Permission.objects.values_list("code", flat=True))
            )
        )
        for role, codes in {
            "MINISTRE": required_permissions,
            "INSPECTEUR": {
                "view_detenu",
                "view_prison",
                "view_carte_prisons",
                "dashboard_intelligence_view",
                "generer_rapports_ia",
            },
            "DIRECTEUR": {
                "view_detenu",
                "view_prison",
                "view_dashboard_ia_avance",
                "dashboard_intelligence_view",
                "generer_rapports_ia",
            },
            "SECURITE": {
                "view_detenu",
                "view_dashboard_ia_avance",
                "dashboard_intelligence_view",
            },
        }.items():
            with self.subTest(role=role):
                assigned_codes = set(
                    RolePermission.objects.filter(role=role).values_list(
                        "permission__code",
                        flat=True,
                    )
                )
                self.assertTrue(codes.issubset(assigned_codes))

    def test_seed_can_be_rerun_without_breaking_inspector_role_grants(self):
        from seed_permissions_full import seed_permissions

        seed_permissions()
        seed_permissions()

        self.assertTrue(
            RolePermission.objects.filter(
                role="INSPECTEUR",
                permission__code="view_carte_prisons",
            ).exists()
        )


class ScopedDashboardApiTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username="dashboard-director",
            password="test-password",
            role="DIRECTEUR",
        )
        self.permission, _ = Permission.objects.get_or_create(
            code="view_dashboard_ia_avance",
            defaults={"name": "Consulter le tableau IA avancé"},
        )
        RolePermission.objects.get_or_create(
            role=self.user.role,
            permission=self.permission,
        )
        province = Province.objects.create(nom="Province dashboard")
        ville = Ville.objects.create(
            nom="Ville dashboard",
            province=province,
        )
        self.prison = Prison.objects.create(
            nom="Établissement dashboard",
            code="DASH-001",
            adresse="Adresse de test",
            ville=ville,
            capacite=100,
            directeur="Directeur",
        )
        AffectationUtilisateur.objects.create(
            utilisateur=self.user,
            etablissement=self.prison,
        )
        self.client = APIClient()
        self.client.force_authenticate(self.user)

    @patch(
        "dashboard.views.ia_avance_views.IAAvanceService.get_dashboard_avance",
        return_value={"score_visiteurs": []},
    )
    def test_local_dashboard_passes_only_the_assigned_establishment(
        self,
        get_dashboard_avance,
    ):
        response = self.client.get(reverse("dashboard-ia-avance"))

        self.assertEqual(response.status_code, 200)
        get_dashboard_avance.assert_called_once_with(
            prison_ids=(self.prison.pk,)
        )

    @patch(
        "dashboard.views.ia_avance_views.IAAvanceService.get_dashboard_avance"
    )
    def test_local_dashboard_without_assignment_is_denied(
        self,
        get_dashboard_avance,
    ):
        AffectationUtilisateur.objects.filter(utilisateur=self.user).delete()

        response = self.client.get(reverse("dashboard-ia-avance"))

        self.assertEqual(response.status_code, 403)
        get_dashboard_avance.assert_not_called()

    @patch(
        "dashboard.views.intelligence_views.IntelligenceService.get_dashboard",
        return_value={"alertes": [], "top_cibles": []},
    )
    def test_intelligence_dashboard_uses_permission_and_establishment_scope(
        self,
        get_dashboard,
    ):
        permission, _ = Permission.objects.get_or_create(
            code="dashboard_intelligence_view",
            defaults={"name": "Consulter le tableau d'intelligence"},
        )
        RolePermission.objects.get_or_create(
            role=self.user.role,
            permission=permission,
        )

        response = self.client.get(reverse("dashboard-intelligence"))

        self.assertEqual(response.status_code, 200)
        get_dashboard.assert_called_once_with(prison_ids=(self.prison.pk,))

    @patch(
        "dashboard.views.geographie_views.Prison.objects.all",
        return_value=[],
    )
    def test_geography_endpoint_uses_seeded_national_permission(
        self,
        unused_prisons,
    ):
        minister = get_user_model().objects.create_user(
            username="dashboard-minister-geo",
            password="test-password",
            role="MINISTRE",
        )
        permission, _ = Permission.objects.get_or_create(
            code="view_carte_prisons",
            defaults={"name": "Voir la cartographie nationale"},
        )
        RolePermission.objects.get_or_create(
            role=minister.role,
            permission=permission,
        )
        self.client.force_authenticate(minister)

        response = self.client.get(reverse("dashboard-geo"))

        self.assertEqual(response.status_code, 200)

class DashboardServiceScopeTests(TestCase):
    def setUp(self):
        province = Province.objects.create(nom="Province intelligence")
        ville = Ville.objects.create(
            nom="Ville intelligence",
            province=province,
        )
        self.own_prison = self.create_prison(ville, "INTEL-001")
        self.other_prison = self.create_prison(ville, "INTEL-002")
        self.own_detainee = self.create_detainee(self.own_prison, "Local")
        self.other_detainee = self.create_detainee(self.other_prison, "Autre")

    def test_advanced_scores_are_filtered_by_establishment(self):
        self.create_visits(self.own_detainee, "local-phone", "LOCAL-ID", 3)
        self.create_visits(self.other_detainee, "other-phone", "OTHER-ID", 5)

        scores = IAAvanceService.score_visiteurs(
            prison_ids=(self.own_prison.pk,)
        )

        self.assertEqual(len(scores), 1)
        self.assertEqual(scores[0]["telephone"], "local-phone")
        self.assertEqual(scores[0]["nombre_visites"], 3)

    def test_intelligence_alerts_and_targets_are_filtered_by_establishment(self):
        self.create_visits(
            self.own_detainee,
            "local-phone",
            "LOCAL-ID",
            1,
            alert=True,
        )
        self.create_visits(
            self.other_detainee,
            "other-phone",
            "OTHER-ID",
            1,
            alert=True,
        )

        data = IntelligenceService.get_dashboard(
            prison_ids=(self.own_prison.pk,)
        )

        self.assertEqual(len(data["alertes"]), 1)
        self.assertIn("Visiteur LOCAL-ID", data["alertes"][0]["message"])
        self.assertEqual(
            [target["detenu"] for target in data["top_cibles"]],
            ["KABUYA TEST"],
        )

    @staticmethod
    def create_prison(ville, code):
        return Prison.objects.create(
            nom=f"Établissement {code}",
            code=code,
            adresse="Adresse de test",
            ville=ville,
            capacite=100,
            directeur="Directeur",
        )

    @staticmethod
    def create_detainee(prison, prenom):
        return Detenu.objects.create(
            prison=prison,
            nom="KABUYA",
            postnom="TEST",
            prenom=prenom,
            sexe="M",
            date_naissance="1990-01-01",
        )

    @staticmethod
    def create_visits(detainee, phone, identity, count, alert=False):
        for _ in range(count):
            Visiteur.objects.create(
                detenu_visite=detainee,
                telephone=phone,
                piece_identite_numero=identity,
                nom_complet=f"Visiteur {identity}",
                alerte_securite=alert,
                heure_entree=timezone.now(),
            )
