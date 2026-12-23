import uuid
from django.contrib.auth.models import AbstractUser
from django.db import models
import pyotp

class User(AbstractUser):
    ROLE_CHOICES = (
        ('ADMIN', 'Administrateur Système'),
        ('MINISTRE', 'Ministre de la Justice'),
        ('INSPECTEUR', "Inspecteur d'audit"),
        ('DIRECTEUR', 'Directeur de Prison'),
        ('GREFFIER', 'Greffier De la Justice'),
        ('MEDECIN', 'Service Médical'),
        ('INTENDANT', 'Logistique & Intendance'),
        ('AGENT', 'Agent de Détention'),
        ('SECURITE', 'Chef de Sécurité'),
    )

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='AGENT', db_index=True)
    telephone = models.CharField(max_length=15, null=True, blank=True)

    # 🔐 2FA
    two_factor_enabled = models.BooleanField(default=False)
    otp_secret = models.CharField(max_length=100, null=True, blank=True)

    is_verified = models.BooleanField(default=False)
    last_login_ip = models.GenericIPAddressField(null=True, blank=True)

    def enable_2fa(self):
        """Active proprement le 2FA"""
        import pyotp
        self.otp_secret = pyotp.random_base32()
        self.two_factor_enabled = True
        self.save()

    def disable_2fa(self):
        """Désactive proprement le 2FA"""
        self.two_factor_enabled = False
        self.otp_secret = None
        self.save()


class Permission(models.Model):
    name = models.CharField(max_length=100)  # ex: "Éditer Dossier Médical"
    code = models.CharField(max_length=100, unique=True)  # ex: "edit_medical"
    description = models.TextField(null=True, blank=True)
    category = models.CharField(max_length=50, default="GENERAL") # Pour grouper dans le frontend

    def __str__(self):
        return f"{self.name} [{self.code}]"

class RolePermission(models.Model):
    role = models.CharField(max_length=20, choices=User.ROLE_CHOICES)
    permission = models.ForeignKey(Permission, on_delete=models.CASCADE, related_name="roles")

    class Meta:
        # 🛡️ Empêche d'ajouter deux fois la même permission à un rôle
        unique_together = ('role', 'permission')

    def __str__(self):
        return f"{self.role} -> {self.permission.code}"



# ==========================================
# GESTION DES MENUS DYNAMIQUES
# ==========================================

class MenuSection(models.Model):
    title = models.CharField(
        max_length=100,
        blank=True,
        null=True,
        help_text="Titre du groupe (ex: 'Gestion des Détenus'). Laissez vide pour les liens principaux."
    )
    order = models.PositiveIntegerField(default=0, help_text="Ordre d'affichage de la section")
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['order']
        verbose_name = "Section de Menu"
        verbose_name_plural = "Sections de Menu"

    def __str__(self):
        return self.title if self.title else "Section Principale (Sans titre)"


class MenuItem(models.Model):
    section = models.ForeignKey(MenuSection, on_delete=models.CASCADE, related_name='items')
    title = models.CharField(max_length=100, help_text="Libellé du menu (ex: Liste des Détenus)")
    path = models.CharField(max_length=200, help_text="Route React (ex: /detenus/liste)")
    icon = models.CharField(max_length=100, help_text="Nom exact de l'icône MUI (ex: PeopleAltOutlined)")
    order = models.PositiveIntegerField(default=0, help_text="Ordre à l'intérieur de la section")
    is_active = models.BooleanField(default=True)

    # 🔐 Option 1 : Permission spécifique requise (optionnel)
    required_permission = models.ForeignKey(
        Permission,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="menu_items",
        help_text="Si renseigné, l'utilisateur doit avoir cette permission pour voir ce menu."
    )

    class Meta:
        ordering = ['order']
        verbose_name = "Élément de Menu"
        verbose_name_plural = "Éléments de Menu"

    def __str__(self):
        return f"{self.title} ({self.path})"


class MenuItemRole(models.Model):
    """
    🔐 Option 2 : Association directe entre un menu et tes ROLE_CHOICES
    """
    menu_item = models.ForeignKey(MenuItem, on_delete=models.CASCADE, related_name='allowed_roles')
    role = models.CharField(max_length=20, choices=User.ROLE_CHOICES)

    class Meta:
        unique_together = ('menu_item', 'role')
        verbose_name = "Rôle autorisé pour le menu"
        verbose_name_plural = "Rôles autorisés pour les menus"

    def __str__(self):
        return f"{self.menu_item.title} -> {self.role}"