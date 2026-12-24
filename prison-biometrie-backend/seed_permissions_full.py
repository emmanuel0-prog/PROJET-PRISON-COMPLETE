# ==========================================
# SEED GLOBAL - VERSION SCRIPT (STANDALONE)
# ==========================================

import os
import django
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

# 🔧 Config Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'prison_biometrie.settings')
django.setup()

from users.models import Permission, RolePermission


def seed_permissions():

    print("\n🔄 Début du seed GLOBAL...\n")

    # ==========================================
    # 1. PERMISSIONS
    # ==========================================
    permissions = [

        # ===== PARQUET =====
        ("Voir Parquets", "voir_parquets", "Lecture des parquets", "PARQUET"),
        ("Gérer Parquets", "gerer_parquets", "Gestion des parquets", "PARQUET"),

        # ===== DOSSIERS =====
        ("Voir Dossiers", "voir_dossiers", "Lecture dossiers judiciaires", "DOSSIER"),
        ("Gérer Dossiers", "gerer_dossiers", "Gestion dossiers judiciaires", "DOSSIER"),

        # ===== DOCUMENTS =====
        ("Voir Documents", "voir_documents", "Lecture documents écrou", "DOCUMENT"),
        ("Gérer Documents", "gerer_documents", "CRUD documents écrou", "DOCUMENT"),
        ("Audit Documents", "audit_documents", "Historique documents", "DOCUMENT"),

        # ===== CANTINE =====
        ("Consulter Cantine", "consulter_cantine", "Voir articles", "CANTINE"),
        ("Effectuer Achat", "effectuer_achat_cantine", "Achat cantine", "CANTINE"),

        # ===== DETENUS =====
        ("Voir Détenus", "voir_detenus", "Consulter détenus", "DETENU"),
        ("Consulter les dossiers des détenus", "view_detenu", "Lecture des dossiers des détenus", "DETENU"),
        ("Gérer Détenus", "gerer_detenus", "CRUD détenus", "DETENU"),
        ("Libérer Détenu", "liberate_detenu", "Libération détenu", "DETENU"),
        ("Corbeille Détenu", "corbeille_detenu", "Voir corbeille", "DETENU"),
        ("Restaurer Détenu", "restaurer_detenu", "Restaurer détenu", "DETENU"),
        ("Purger Détenu", "purger_detenu", "Suppression définitive", "DETENU"),
        ("Historique Détenu", "historique_detenu", "Voir historique", "DETENU"),
        ("Update Statut", "update_status_detenu", "Changer statut", "DETENU"),

        # ===== PAVILLON =====
        ("Voir Pavillons", "voir_pavillons", "Consulter pavillons", "PAVILLON"),
        ("Gérer Pavillons", "gerer_pavillons", "CRUD pavillons", "PAVILLON"),
        ("Corbeille Pavillons", "corbeille_pavillons", "Voir pavillons supprimés", "PAVILLON"),
        ("Restaurer Pavillon", "restaurer_pavillon", "Restaurer pavillon", "PAVILLON"),
        ("Historique Pavillon", "historique_pavillon", "Voir historique pavillon", "PAVILLON"),

        # ===== CELLULE =====
        ("Voir Cellules", "voir_cellules", "Consulter cellules", "CELLULE"),
        ("Gérer Cellules", "gerer_cellules", "CRUD cellules", "CELLULE"),
        ("Corbeille Cellules", "corbeille_cellules", "Voir cellules supprimées", "CELLULE"),
        ("Restaurer Cellule", "restaurer_cellule", "Restaurer cellule", "CELLULE"),
        ("Historique Cellule", "historique_cellule", "Voir historique cellule", "CELLULE"),

        # ===== AFFECTATION =====
        ("Voir Affectations", "voir_affectations", "Consulter affectations", "AFFECTATION"),
        ("Gérer Affectations", "gerer_affectations", "CRUD affectations", "AFFECTATION"),
        ("Corbeille Affectations", "corbeille_affectations", "Voir affectations supprimées", "AFFECTATION"),
        ("Restaurer Affectation", "restaurer_affectation", "Restaurer affectation", "AFFECTATION"),
        ("Historique Affectation", "historique_affectation", "Voir historique affectation", "AFFECTATION"),

        # ===== TRIBUNAL =====
        ("Voir Tribunaux", "voir_tribunaux", "Consulter tribunaux", "TRIBUNAL"),
        ("Gérer Tribunaux", "gerer_tribunaux", "CRUD tribunaux", "TRIBUNAL"),

        # ===== MOUVEMENT =====
        ("Voir Mouvements", "voir_mouvements", "Consulter mouvements", "MOUVEMENT"),
        ("Gérer Mouvements", "gerer_mouvements", "CRUD mouvements", "MOUVEMENT"),
        ("Corbeille Mouvements", "corbeille_mouvements", "Voir mouvements supprimés", "MOUVEMENT"),
        ("Restaurer Mouvement", "restaurer_mouvement", "Restaurer mouvement", "MOUVEMENT"),
        ("Historique Mouvement", "historique_mouvement", "Voir historique mouvement", "MOUVEMENT"),
        ("Enregistrer Sortie", "enregistrer_sortie", "Sortie détenu", "MOUVEMENT"),
        ("Retour Détenu", "retour_detenu", "Retour détenu", "MOUVEMENT"),
        ("Vérifier Détenu", "verifier_detenu", "Recherche détenu", "MOUVEMENT"),

        # ===== TABLEAUX DE BORD ET RAPPORTS =====
        ("Voir les établissements", "view_prison", "Consulter les établissements autorisés", "ETABLISSEMENT"),
        ("Voir la cartographie nationale", "view_carte_prisons", "Consulter la cartographie des établissements", "DASHBOARD"),
        ("Consulter le tableau IA avancé", "view_dashboard_ia_avance", "Consulter les indicateurs IA autorisés", "DASHBOARD"),
        ("Consulter le tableau de bord", "dashboard_view", "Consulter les indicateurs de tableau de bord autorisés", "DASHBOARD"),
        ("Consulter le tableau global", "view_dashboard_global", "Consulter la synthèse globale autorisée", "DASHBOARD"),
        ("Consulter le tableau d'intelligence", "dashboard_intelligence_view", "Consulter les indicateurs d'intelligence autorisés", "DASHBOARD"),
        ("Générer les rapports IA", "generer_rapports_ia", "Générer les rapports institutionnels autorisés", "RAPPORT"),
    ]

    created = 0

    for name, code, desc, cat in permissions:
        obj, is_created = Permission.objects.get_or_create(
            code=code,
            defaults={
                "name": name,
                "description": desc,
                "category": cat
            }
        )

        if is_created:
            created += 1
            print(f"✅ Créée : {code}")
        else:
            print(f"ℹ️ Existe : {code}")

    print(f"\n🔑 Total nouvelles permissions : {created}\n")

    # ==========================================
    # 2. ROLES
    # ==========================================
    print("🔐 Attribution des permissions...\n")

    ALL_PERMS = list(Permission.objects.all())

    ROLE_CONFIG = {

        "ADMIN": ALL_PERMS,
        "MINISTRE": [
            permission for permission in ALL_PERMS
            if permission.code != "liberate_detenu"
        ],

        "DIRECTEUR": [
            "voir_detenus", "view_detenu", "gerer_detenus", "liberate_detenu",
            "view_prison", "view_dashboard_ia_avance", "dashboard_intelligence_view",
            "generer_rapports_ia",
            "voir_dossiers", "gerer_dossiers",
            "voir_documents", "gerer_documents",
            "voir_pavillons", "gerer_pavillons",
            "voir_cellules", "gerer_cellules",
            "voir_affectations", "gerer_affectations",
            "voir_mouvements", "gerer_mouvements",
            "voir_tribunaux"
        ],

        "GREFFIER": [
            "view_detenu", "voir_dossiers", "gerer_dossiers",
            "voir_documents", "audit_documents"
        ],

        "MEDECIN": [
            "view_detenu", "voir_detenus",
            "historique_detenu"
        ],

        "INTENDANT": [
            "consulter_cantine",
            "effectuer_achat_cantine"
        ],

        "AGENT": [
            "view_detenu", "voir_detenus",
            "update_status_detenu",
            "voir_cellules",
            "voir_affectations",
            "verifier_detenu",
            "enregistrer_sortie",
            "retour_detenu"
        ],

        "SECURITE": [
            "view_detenu", "voir_detenus",
            "historique_detenu",
            "view_dashboard_ia_avance", "dashboard_intelligence_view",
            "voir_mouvements",
            "historique_mouvement"
        ],

        "INSPECTEUR": [
            "view_detenu", "view_prison", "view_carte_prisons",
            "dashboard_intelligence_view", "generer_rapports_ia",
        ],
    }

    created_links = 0

    for role, perms in ROLE_CONFIG.items():

        if role in {"ADMIN", "MINISTRE"}:
            perm_objects = ALL_PERMS
            if role == "MINISTRE":
                perm_objects = [
                    permission
                    for permission in ALL_PERMS
                    if permission.code != "liberate_detenu"
                ]
        else:
            perm_objects = Permission.objects.filter(code__in=perms)

        for perm in perm_objects:
            obj, is_created = RolePermission.objects.get_or_create(
                role=role,
                permission=perm
            )

            if is_created:
                created_links += 1
                print(f"🔗 {role} → {perm.code}")

    print("\n===================================")
    print("✅ SEED GLOBAL TERMINÉ")
    print(f"🔑 Permissions créées : {created}")
    print(f"🔗 Assignations : {created_links}")
    print("===================================\n")


# ==========================================
# EXECUTION
# ==========================================
if __name__ == "__main__":
    seed_permissions()