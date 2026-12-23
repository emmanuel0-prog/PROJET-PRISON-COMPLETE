import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


def create_vigie_permissions(apps, schema_editor):
    Permission = apps.get_model("users", "Permission")
    RolePermission = apps.get_model("users", "RolePermission")
    permission_roles = {
        "view_vigie_local": ("Consulter la Vigie procédurale locale", ("DIRECTEUR", "GREFFIER")),
        "manage_vigie": ("Gérer le suivi procédural", ("DIRECTEUR", "GREFFIER")),
        "validate_vigie": ("Vérifier les pièces procédurales", ("DIRECTEUR", "GREFFIER")),
        "view_vigie_national": (
            "Consulter les indicateurs procéduraux nationaux",
            ("ADMIN", "INSPECTEUR", "MINISTRE"),
        ),
    }

    for code, (name, roles) in permission_roles.items():
        permission, _ = Permission.objects.using(schema_editor.connection.alias).get_or_create(
            code=code,
            defaults={"name": name, "category": "VIGIE"},
        )
        for role in roles:
            RolePermission.objects.using(schema_editor.connection.alias).get_or_create(
                role=role,
                permission_id=permission.pk,
            )


def remove_vigie_permissions(apps, schema_editor):
    Permission = apps.get_model("users", "Permission")
    RolePermission = apps.get_model("users", "RolePermission")
    codes = (
        "view_vigie_local",
        "manage_vigie",
        "validate_vigie",
        "view_vigie_national",
    )
    alias = schema_editor.connection.alias
    RolePermission.objects.using(alias).filter(permission__code__in=codes).delete()
    Permission.objects.using(alias).filter(code__in=codes).delete()


class Migration(migrations.Migration):

    dependencies = [
        ("core", "0011_activitejournaliere_prison_agent_prison_and_more"),
        ("users", "0006_alter_menuitemrole_role_alter_rolepermission_role_and_more"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.AddField(
            model_name="documentecrou",
            name="verification_statut",
            field=models.CharField(
                choices=[
                    ("A_VERIFIER", "À vérifier"),
                    ("VALIDE", "Vérifié par un agent habilité"),
                    ("REJETE", "À régulariser"),
                ],
                default="A_VERIFIER",
                max_length=20,
            ),
        ),
        migrations.AddField(
            model_name="documentecrou",
            name="enregistre_par",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name="documents_ecrou_enregistres",
                to=settings.AUTH_USER_MODEL,
            ),
        ),
        migrations.AddField(
            model_name="documentecrou",
            name="verifie_par",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name="documents_ecrou_verifies",
                to=settings.AUTH_USER_MODEL,
            ),
        ),
        migrations.AddField(
            model_name="documentecrou",
            name="date_verification",
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name="documentecrou",
            name="note_verification",
            field=models.TextField(blank=True),
        ),
        migrations.CreateModel(
            name="ProlongationDetention",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("statut_verification", models.CharField(
                    choices=[
                        ("A_VERIFIER", "À vérifier"),
                        ("VALIDEE", "Validée par un agent habilité"),
                        ("REJETEE", "À régulariser"),
                    ],
                    default="A_VERIFIER",
                    max_length=20,
                )),
                ("date_expiration_precedente", models.DateField()),
                ("date_verification", models.DateTimeField(blank=True, null=True)),
                ("note_verification", models.TextField(blank=True)),
                ("date_creation", models.DateTimeField(auto_now_add=True)),
                (
                    "cree_par",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="prolongations_detention_creees",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
                (
                    "document_initial",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="prolongations_emises",
                        to="core.documentecrou",
                    ),
                ),
                (
                    "document_prolongation",
                    models.OneToOneField(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="prolongation_de",
                        to="core.documentecrou",
                    ),
                ),
                (
                    "verifie_par",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="prolongations_detention_verifiees",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
            ],
            options={"ordering": ["-date_creation"]},
        ),
        migrations.CreateModel(
            name="TacheVigie",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("type_tache", models.CharField(
                    choices=[
                        ("VERIFIER_TITRE", "Vérifier une pièce juridique"),
                        ("SUIVRE_ECHEANCE", "Suivre une échéance"),
                        ("REGULARISER_TITRE", "Régulariser une pièce rejetée"),
                        ("SUIVRE_PROLONGATION", "Vérifier une prolongation"),
                        ("AUTRE", "Autre suivi procédural"),
                    ],
                    max_length=30,
                )),
                ("titre", models.CharField(max_length=180)),
                ("description", models.TextField(blank=True)),
                ("niveau", models.CharField(
                    choices=[
                        ("INFORMATION", "Information"),
                        ("ATTENTION", "À surveiller"),
                        ("URGENT", "Urgent"),
                        ("CRITIQUE", "Critique"),
                    ],
                    default="ATTENTION",
                    max_length=20,
                )),
                ("statut", models.CharField(
                    choices=[
                        ("OUVERTE", "Ouverte"),
                        ("EN_COURS", "En cours"),
                        ("TERMINEE", "Terminée"),
                        ("ANNULEE", "Annulée"),
                    ],
                    default="OUVERTE",
                    max_length=20,
                )),
                ("date_echeance", models.DateField(blank=True, null=True)),
                ("cle_automatique", models.CharField(blank=True, max_length=160, null=True, unique=True)),
                ("resolution", models.TextField(blank=True)),
                ("date_terminee", models.DateTimeField(blank=True, null=True)),
                ("date_creation", models.DateTimeField(auto_now_add=True)),
                ("date_modification", models.DateTimeField(auto_now=True)),
                (
                    "assigne_a",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="taches_vigie_assignees",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
                (
                    "cree_par",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="taches_vigie_creees",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
                (
                    "detenu",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="taches_vigie",
                        to="core.detenu",
                    ),
                ),
                (
                    "document",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="taches_vigie",
                        to="core.documentecrou",
                    ),
                ),
                (
                    "prolongation",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="taches_vigie",
                        to="core.prolongationdetention",
                    ),
                ),
                (
                    "termine_par",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="taches_vigie_terminees",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
            ],
            options={"ordering": ["date_echeance", "-date_creation"]},
        ),
        migrations.RunPython(create_vigie_permissions, remove_vigie_permissions),
    ]
