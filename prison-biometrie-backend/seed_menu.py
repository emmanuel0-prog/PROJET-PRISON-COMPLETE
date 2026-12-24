import os
import django

# Configuration de l'environnement Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'prison_biometrie.settings')
django.setup()
from users.models import MenuSection, MenuItem, MenuItemRole

def seed_menu():
    print("Initialisation idempotente du menu dynamique...")

    # Structure des menus extraite du composant React SideBar.jsx
    menu_structure = [
        {
            "section": "General",
            "order": 1,
            "items": [
                {
                    "title": "Tableau de Bord",
                    "path": "/",
                    "icon": "DashboardOutlined",
                    "order": 1,
                    "roles": ["ADMIN", "DIRECTEUR", "AGENT", "SECURITE", "MEDECIN", "MINISTRE", "INTENDANT"],
                }
            ]
        },
        {
            "section": "Gestion des Détenus",
            "order": 2,
            "items": [
                {"title": "Liste des Détenus", "path": "/detenus/liste", "icon": "PeopleAltOutlined", "order": 1, "roles": ["ADMIN", "DIRECTEUR", "AGENT", "SECURITE"]},
                {"title": "Enregistrement Détenu", "path": "/detenus/nouveau", "icon": "PersonOutlined", "order": 2, "roles": ["ADMIN", "DIRECTEUR", "AGENT", "SECURITE"]},
                {"title": "Validation Décès", "path": "/validation-deces", "icon": "EventNoteOutlined", "order": 3, "roles": ["ADMIN", "DIRECTEUR", "AGENT", "SECURITE"]},
                {"title": "Dossiers Judiciaires", "path": "/detenus/juridique", "icon": "ContactsOutlined", "order": 4, "roles": ["ADMIN", "DIRECTEUR", "AGENT", "SECURITE"]},
                {"title": "Identification Biométrique", "path": "/detenus/identification", "icon": "ContactsOutlined", "order": 5, "roles": ["ADMIN", "DIRECTEUR", "AGENT", "SECURITE"]},
                {"title": "Alertes Juridiques", "path": "/detenus/alertes", "icon": "WarningAmber", "order": 6, "roles": ["ADMIN", "DIRECTEUR", "AGENT", "SECURITE"]},
                {"title": "Libération", "path": "/detenus/liberation", "icon": "ExitToAppOutlined", "order": 7, "roles": ["DIRECTEUR"]},
                {"title": "Affectation Cellules", "path": "/detenus/affectations", "icon": "MapOutlined", "order": 8, "roles": ["ADMIN", "DIRECTEUR", "AGENT", "SECURITE"]},
                {"title": "Cartes Détenus", "path": "/detenus/carte", "icon": "ReceiptOutlined", "order": 9, "roles": ["ADMIN", "DIRECTEUR", "AGENT", "SECURITE"]},
                {"title": "Gestion des Dossiers judiciaires", "path": "/dossiers", "icon": "GavelOutlined", "order": 10, "roles": ["ADMIN", "DIRECTEUR", "AGENT", "SECURITE"]},
                {"title": "Gestion des Documents Ecrou", "path": "/documents-ecrou", "icon": "GavelOutlined", "order": 11, "roles": ["ADMIN", "DIRECTEUR", "AGENT", "SECURITE"]},
                {"title": "Gestion des Affectations cellules", "path": "/managaffectations", "icon": "SwapHorizOutlined", "order": 12, "roles": ["ADMIN", "DIRECTEUR", "AGENT", "SECURITE"]},
                {"title": "Gestion des Mouvements extérieurs", "path": "/mouvements-exterieurs-manage", "icon": "DirectionsWalkOutlined", "order": 13, "roles": ["ADMIN", "DIRECTEUR", "AGENT", "SECURITE"]},
                {"title": "Gestion des Décès", "path": "/manage-deces", "icon": "DirectionsWalkOutlined", "order": 14, "roles": ["ADMIN", "DIRECTEUR", "AGENT", "SECURITE"]},
                {"title": "Absences", "path": "/absences", "icon": "EventBusyOutlined", "order": 15, "roles": ["ADMIN", "DIRECTEUR", "AGENT", "SECURITE"]},
            ]
        },
        {
            "section": "Vie Carcérale",
            "order": 3,
            "items": [
                {"title": "Vie Carcérale", "path": "/carcerale", "icon": "CheckCircleOutline", "order": 1, "roles": ["ADMIN", "DIRECTEUR", "AGENT", "SECURITE", "MEDECIN"]},
                {"title": "Contrôle de Présence", "path": "/carcerale/controle", "icon": "CheckCircleOutline", "order": 2, "roles": ["ADMIN", "DIRECTEUR", "AGENT", "SECURITE", "MEDECIN"]},
                {"title": "Sorties & Retours", "path": "/carcerale/mouvement", "icon": "TimelineOutlined", "order": 3, "roles": ["ADMIN", "DIRECTEUR", "AGENT", "SECURITE", "MEDECIN"]},
                {"title": "Suivi Médical", "path": "/carcerale/medical", "icon": "HelpOutlineOutlined", "order": 4, "roles": ["ADMIN", "DIRECTEUR", "AGENT", "SECURITE", "MEDECIN"]},
                {"title": "Cantine", "path": "/carcerale/cantine", "icon": "DonutLargeOutlined", "order": 5, "roles": ["ADMIN", "DIRECTEUR", "AGENT", "SECURITE", "MEDECIN"]},
                {"title": "Déclaration Deces", "path": "/carcerale/deces", "icon": "DescriptionOutlined", "order": 6, "roles": ["ADMIN", "DIRECTEUR", "AGENT", "SECURITE", "MEDECIN"]},
                {"title": "Dashboard Medecine", "path": "/dashboard-medecin", "icon": "MedicalServicesOutlined", "order": 7, "roles": ["ADMIN", "DIRECTEUR", "AGENT", "SECURITE", "MEDECIN"]},
            ]
        },
        {
            "section": "Visiteurs & Sécurité",
            "order": 4,
            "items": [
                {"title": "Gestion des Visiteurs", "path": "/visiteurs", "icon": "PeopleAltOutlined", "order": 1, "roles": ["ADMIN", "DIRECTEUR", "SECURITE"]},
                {"title": "Intelligence Visiteurs", "path": "/visiteurs/intelligence", "icon": "InsightsOutlined", "order": 2, "roles": ["ADMIN", "DIRECTEUR", "SECURITE"]},
                {"title": "Visites", "path": "/visiteurs/visites", "icon": "CalendarTodayOutlined", "order": 3, "roles": ["ADMIN", "DIRECTEUR", "SECURITE"]},
                {"title": "Controle d'Accès", "path": "/visiteurs/control", "icon": "CheckCircleOutline", "order": 4, "roles": ["ADMIN", "DIRECTEUR", "SECURITE"]},
                {"title": "Fiches de Renseignement", "path": "/visiteurs/ficheintelligent", "icon": "DescriptionOutlined", "order": 5, "roles": ["ADMIN", "DIRECTEUR", "SECURITE"]},
                {"title": "Self-Service Biometrique", "path": "/visiteurs/selfservice", "icon": "ContactsOutlined", "order": 6, "roles": ["ADMIN", "DIRECTEUR", "SECURITE"]},
                {"title": "Cartes Visiteurs", "path": "/visiteurs/cartes", "icon": "ReceiptOutlined", "order": 7, "roles": ["ADMIN", "DIRECTEUR", "SECURITE"]},
                {"title": "Gestion du Contrôle biométrique", "path": "/biometrie", "icon": "SwapHorizOutlined", "order": 8, "roles": ["ADMIN", "DIRECTEUR", "SECURITE"]},
                {"title": "Journal d'activité", "path": "/journal", "icon": "ListAltOutlined", "order": 9, "roles": ["ADMIN", "DIRECTEUR", "SECURITE"]},
            ]
        },
        {
            "section": "Personnel Pénitentiaire",
            "order": 5,
            "items": [
                {"title": "Personnel", "path": "/personnel", "icon": "PersonOutlined", "order": 1, "roles": ["ADMIN", "DIRECTEUR", "MINISTRE"]},
                {"title": "Présences Personnel", "path": "/personnel/presence", "icon": "CheckCircleOutline", "order": 2, "roles": ["ADMIN", "DIRECTEUR", "MINISTRE"]},
                {"title": "Presence en Temps Réel", "path": "/personnel/kiosque", "icon": "MapOutlined", "order": 3, "roles": ["ADMIN", "DIRECTEUR", "MINISTRE"]},
                {"title": "Gestion Agents", "path": "/personnel/gestion", "icon": "PeopleAltOutlined", "order": 4, "roles": ["ADMIN", "DIRECTEUR", "MINISTRE"]},
                {"title": "Biométrie Personnel", "path": "/personnel/biometriepersonnel", "icon": "ContactsOutlined", "order": 5, "roles": ["ADMIN", "DIRECTEUR", "MINISTRE"]},
                {"title": "Horaires & Congés", "path": "/personnel/horaires", "icon": "CalendarTodayOutlined", "order": 6, "roles": ["ADMIN", "DIRECTEUR", "MINISTRE"]},
                {"title": "Agents", "path": "/agents", "icon": "SecurityOutlined", "order": 7, "roles": ["ADMIN", "DIRECTEUR", "MINISTRE"]},
                {"title": "Parquets", "path": "/parquets", "icon": "AccountBalance", "order": 8, "roles": ["ADMIN", "DIRECTEUR", "MINISTRE"]},
                {"title": "Tribunaux", "path": "/tribunaux", "icon": "Gavel", "order": 9, "roles": ["ADMIN", "DIRECTEUR", "MINISTRE"]},
            ]
        },
        {
            "section": "Gestion Globale",
            "order": 6,
            "items": [
                {"title": "Paramètres Système", "path": "/parametres", "icon": "SettingsOutlined", "order": 1, "roles": ["ADMIN"]},
                {"title": "Logs & Audits", "path": "/audit-logs", "icon": "TimelineOutlined", "order": 2, "roles": ["ADMIN", "INSPECTEUR"]},
                {"title": "Audit d'Authentification", "path": "/auth-audit", "icon": "SecurityOutlined", "order": 3, "roles": ["ADMIN", "INSPECTEUR"]},
                {"title": "Maintenance", "path": "/maintenance", "icon": "BuildOutlined", "order": 4, "roles": ["ADMIN"]},
            ]
        },
        {
            "section": "Infrastructure",
            "order": 7,
            "items": [
                {"title": "Gestion des Provinces", "path": "/provinces", "icon": "PublicOutlined", "order": 1, "roles": ["ADMIN", "MINISTRE", "DIRECTEUR"]},
                {"title": "Gestion des Villes", "path": "/villes", "icon": "LocationCityOutlined", "order": 2, "roles": ["ADMIN", "MINISTRE", "DIRECTEUR"]},
                {"title": "Gestion des Prisons", "path": "/prisons", "icon": "AccountBalanceOutlined", "order": 3, "roles": ["ADMIN", "MINISTRE", "DIRECTEUR"]},
                {"title": "Gestion des Pavillons", "path": "/pavillons", "icon": "ApartmentOutlined", "order": 4, "roles": ["ADMIN", "MINISTRE", "DIRECTEUR"]},
                {"title": "Gestion des Cellules", "path": "/cellules", "icon": "MeetingRoomOutlined", "order": 5, "roles": ["ADMIN", "MINISTRE", "DIRECTEUR"]},
            ]
        },
        {
            "section": "Santé & Médical",
            "order": 8,
            "items": [
                {"title": "Consultations", "path": "/consultations", "icon": "LocalHospitalOutlined", "order": 1, "roles": ["ADMIN", "DIRECTEUR", "MEDECIN"]},
                {"title": "Stock médicaments", "path": "/medicaments", "icon": "MedicationOutlined", "order": 2, "roles": ["ADMIN", "DIRECTEUR", "MEDECIN"]},
            ]
        },
        {
            "section": "Cantine & Stock",
            "order": 9,
            "items": [
                {"title": "Articles cantine", "path": "/articles", "icon": "StorefrontOutlined", "order": 1, "roles": ["ADMIN", "DIRECTEUR", "INTENDANT"]},
                {"title": "Transactions", "path": "/transactions", "icon": "ShoppingCartOutlined", "order": 2, "roles": ["ADMIN", "DIRECTEUR", "INTENDANT"]},
                {"title": "Mouvements de stock", "path": "/stocks", "icon": "InventoryOutlined", "order": 3, "roles": ["ADMIN", "DIRECTEUR", "INTENDANT"]},
            ]
        },
        {
            "section": "Activités",
            "order": 10,
            "items": [
                {"title": "Corvées, Activités journalières et Rations", "path": "/centres-operations", "icon": "ConstructionOutlined", "order": 1, "roles": ["ADMIN", "DIRECTEUR", "AGENT", "INTENDANT"]},
                {"title": "Rations alimentaires", "path": "/preci", "icon": "RestaurantOutlined", "order": 2, "roles": ["ADMIN", "DIRECTEUR", "AGENT", "INTENDANT"]},
            ]
        },
        {
            "section": "Administration",
            "order": 11,
            "items": [
                {"title": "Utilisateurs & Rôles", "path": "/users", "icon": "PersonOutlined", "order": 1, "roles": ["ADMIN", "MINISTRE"]},
                {"title": "Permissions", "path": "/permissions", "icon": "SecurityOutlined", "order": 2, "roles": ["ADMIN", "MINISTRE"]},
                {"title": "Corbeille", "path": "/corbeille", "icon": "DeleteOutlineOutlined", "order": 3, "roles": ["ADMIN", "MINISTRE"]},
                {"title": "Aide & Support", "path": "/support", "icon": "HelpOutlineOutlined", "order": 4, "roles": ["ADMIN", "MINISTRE"]},
                {"title": "Intelligence ARN", "path": "/intelligence", "icon": "InsightsOutlined", "order": 5, "roles": ["ADMIN", "MINISTRE"]},
                {"title": "Dashboard Ministre", "path": "/dashministre", "icon": "DashboardOutlined", "order": 6, "roles": ["ADMIN", "MINISTRE"]},
                {"title": "Rapport IA Ministre", "path": "/rapport-ia-ministre", "icon": "DashboardOutlined", "order": 7, "roles": ["ADMIN", "MINISTRE"]},
                {"title": "Dashboard IA", "path": "/dashia", "icon": "DashboardOutlined", "order": 8, "roles": ["ADMIN", "MINISTRE"]},
                {"title": "Cartes & Géolocalisation", "path": "/geographie", "icon": "MapOutlined", "order": 9, "roles": ["ADMIN", "MINISTRE"]},
            ]
        },
        {
            "section": "Analyses",
            "order": 12,
            "items": [
                {"title": "Statistiques", "path": "/bar", "icon": "BarChartOutlined", "order": 1, "roles": ["ADMIN", "MINISTRE", "DIRECTEUR"]},
                {"title": "Répartition", "path": "/pie", "icon": "DonutLargeOutlined", "order": 2, "roles": ["ADMIN", "MINISTRE", "DIRECTEUR"]},
                {"title": "Flux (Entrées/Sorties)", "path": "/stream", "icon": "WavesOutlined", "order": 3, "roles": ["ADMIN", "MINISTRE", "DIRECTEUR"]},
            ]
        }
    ]

    total_sections = 0
    total_items = 0

    for section_data in menu_structure:
        section, section_created = MenuSection.objects.get_or_create(
            title=section_data["section"],
            defaults={
                "order": section_data["order"],
                "is_active": True,
            },
        )
        total_sections += int(section_created)

        for item_data in section_data["items"]:
            item, item_created = MenuItem.objects.get_or_create(
                section=section,
                title=item_data["title"],
                path=item_data["path"],
                defaults={
                    "icon": item_data["icon"],
                    "order": item_data["order"],
                    "is_active": True,
                },
            )
            total_items += int(item_created)

            # Association des rôles autorisés à cet élément de menu
            for role_code in item_data["roles"]:
                _, role_created = MenuItemRole.objects.get_or_create(
                    menu_item=item,
                    role=role_code
                )
                total_items += int(role_created)

            if item_data["path"] == "/detenus/liberation":
                MenuItemRole.objects.filter(menu_item=item).exclude(
                    role__in=item_data["roles"]
                ).delete()

    print("Initialisation terminée.")
    print(f"Résumé : {total_sections} sections et {total_items} éléments/permissions créés.")

if __name__ == "__main__":
    seed_menu()