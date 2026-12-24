from django.test import TestCase
from django.test import override_settings
from django.core.cache import cache
from django.core import mail
from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework.test import APIRequestFactory, force_authenticate
from rest_framework.test import APIClient
from unittest.mock import patch

from .models import MenuItem, MenuItemRole, MenuSection, RolePermission
from .views import UserMenuView
from core.models import Prison, Province, Ville


class MenuSeedIdempotencyTests(TestCase):
    def test_running_menu_seed_twice_does_not_duplicate_entries(self):
        from seed_menu import seed_menu

        seed_menu()
        first_counts = (
            MenuSection.objects.count(),
            MenuItem.objects.count(),
            MenuItemRole.objects.count(),
        )

        seed_menu()

        self.assertEqual(
            (
                MenuSection.objects.count(),
                MenuItem.objects.count(),
                MenuItemRole.objects.count(),
            ),
            first_counts,
        )

    def test_release_menu_is_limited_to_directors(self):
        from seed_menu import seed_menu

        seed_menu()
        item = MenuItem.objects.get(path="/detenus/liberation")
        roles = set(
            MenuItemRole.objects.filter(menu_item=item).values_list("role", flat=True)
        )

        self.assertEqual(roles, {"DIRECTEUR"})


class ReleasePermissionSeedingTests(TestCase):
    def test_only_director_receives_operational_release_permission(self):
        from seed_permissions_full import seed_permissions

        seed_permissions()

        self.assertTrue(
            RolePermission.objects.filter(
                role="DIRECTEUR",
                permission__code="liberate_detenu",
            ).exists()
        )
        self.assertFalse(
            RolePermission.objects.filter(
                role="GREFFIER",
                permission__code="liberate_detenu",
            ).exists()
        )
        self.assertFalse(
            RolePermission.objects.filter(
                role="MINISTRE",
                permission__code="liberate_detenu",
            ).exists()
        )


class LoginAuthenticationTests(TestCase):
    def test_login_preserves_leading_and_trailing_password_spaces(self):
        user = get_user_model().objects.create_user(
            username="login-space-password",
            password=" correct horse ",
        )

        with patch("users.views.log_auth_event"):
            response = APIClient().post(
                reverse("login"),
                {"username": user.username, "password": " correct horse "},
                format="json",
            )

        self.assertEqual(response.status_code, 200)
        self.assertIn("access", response.data)


class PasswordResetRequestTests(TestCase):
    def test_missing_smtp_configuration_is_reported_without_account_enumeration(self):
        client = APIClient()
        get_user_model().objects.create_user(
            username="existing-user",
            email="existing@example.test",
            password="test-password",
        )
        with override_settings(
            EMAIL_BACKEND="django.core.mail.backends.smtp.EmailBackend",
            EMAIL_HOST="",
        ):
            known = client.post(
                reverse("password-reset-request"),
                {"identifier": "existing-user"},
                format="json",
            )
            unknown = client.post(
                reverse("password-reset-request"),
                {"identifier": "unknown-user"},
                format="json",
            )

        self.assertEqual(known.status_code, 503)
        self.assertEqual(unknown.status_code, 503)
        self.assertEqual(known.data, unknown.data)

    @override_settings(
        EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
        EMAIL_HOST="smtp.example.test",
    )
    def test_otp_is_stored_only_after_email_is_accepted(self):
        user = get_user_model().objects.create_user(
            username="reset-user",
            email="reset-user@example.test",
            password="old-password",
        )

        with patch("users.views.random.randint", return_value=123456):
            response = APIClient().post(
                reverse("password-reset-request"),
                {"identifier": " reset-user "},
                format="json",
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn("123456", mail.outbox[0].body)
        self.assertEqual(cache.get(f"pwd_reset_{user.id}"), "123456")

    @override_settings(
        EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
        EMAIL_HOST="smtp.example.test",
    )
    def test_failed_email_delivery_does_not_leave_a_valid_otp(self):
        user = get_user_model().objects.create_user(
            username="reset-mail-failure",
            email="failure@example.test",
            password="old-password",
        )

        with patch("users.views.send_mail", side_effect=OSError("SMTP unavailable")):
            response = APIClient().post(
                reverse("password-reset-request"),
                {"identifier": user.username},
                format="json",
            )

        self.assertEqual(response.status_code, 200)
        self.assertIsNone(cache.get(f"pwd_reset_{user.id}"))


class UserMenuRoleFilteringTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username="menu-greffier",
            password="test-password",
            role="GREFFIER",
        )
        section = MenuSection.objects.create(title="Test", order=1)
        allowed_item = MenuItem.objects.create(
            section=section,
            title="Liste des détenus",
            path="/detenus/liste",
            icon="PeopleAltOutlined",
        )
        blocked_item = MenuItem.objects.create(
            section=section,
            title="Utilisateurs",
            path="/users",
            icon="PersonOutlined",
        )
        MenuItemRole.objects.create(menu_item=allowed_item, role="GREFFIER")
        MenuItemRole.objects.create(menu_item=blocked_item, role="GREFFIER")

    def test_menu_excludes_directly_assigned_routes_outside_role_scope(self):
        request = APIRequestFactory().get("/api/menu/")
        force_authenticate(request, user=self.user)

        response = UserMenuView.as_view()(request)

        self.assertEqual(response.status_code, 200)
        paths = [
            item["path"]
            for section in response.data
            for item in section["items"]
        ]
        self.assertEqual(paths, ["/detenus/liste"])

    def test_minister_role_has_only_strategic_interfaces(self):
        self.assertTrue(UserMenuView.role_can_access_path("MINISTRE", "/dashministre"))
        self.assertFalse(UserMenuView.role_can_access_path("MINISTRE", "/detenus/liste"))


class UserEstablishmentAssignmentTests(TestCase):
    def setUp(self):
        self.admin = get_user_model().objects.create_user(
            username="admin-affectation",
            password="test-password",
            role="ADMIN",
        )
        self.province = Province.objects.create(nom="Province utilisateurs")
        self.ville = Ville.objects.create(
            nom="Ville utilisateurs",
            province=self.province,
        )
        self.prison = Prison.objects.create(
            nom="Établissement utilisateurs",
            code="USER-001",
            adresse="Adresse de test",
            ville=self.ville,
            capacite=100,
            directeur="Directeur",
        )
        self.client = APIClient()
        self.client.force_authenticate(self.admin)

    def test_local_user_creation_requires_and_stores_an_establishment(self):
        without_site = self.client.post(
            reverse("create-user"),
            {
                "username": "agent-sans-site",
                "email": "agent@example.test",
                "password": "test-password",
                "role": "AGENT",
            },
            format="json",
        )
        self.assertEqual(without_site.status_code, 400)

        with patch("users.views.send_mail"):
            response = self.client.post(
                reverse("create-user"),
                {
                    "username": "agent-local",
                    "email": "agent-local@example.test",
                    "password": "test-password",
                    "role": "AGENT",
                    "etablissement_id": self.prison.pk,
                },
                format="json",
            )

        self.assertEqual(response.status_code, 201)
        agent = get_user_model().objects.get(username="agent-local")
        self.assertEqual(
            agent.affectation_penitentiaire.etablissement_id,
            self.prison.pk,
        )
