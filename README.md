# Système national de gestion pénitentiaire — RDC

Application de gestion des établissements pénitentiaires composée d'une API Django/DRF, d'un tableau de bord React/Vite et d'un client mobile Expo.

## Démarrage local

1. Installer PostgreSQL et créer la base `database_prison_biometrie`.
2. Créer un environnement virtuel dans `prison-biometrie-backend`, installer `requirements.txt`, puis renseigner le fichier `.env` local (ne pas le versionner).
3. Depuis `prison-biometrie-backend`, lancer `python manage.py migrate`, puis `python manage.py runserver`.
4. Depuis `react-admin-dashboard-master`, lancer `npm install` puis `npm run dev`.

Les paramètres sensibles sont lus depuis l'environnement : `SECRET_KEY`, `DB_PASSWORD`, `GEMINI_API_KEY`, `EMAIL_HOST_USER` et `EMAIL_HOST_PASSWORD`. En production, définir également `DJANGO_DEBUG=False`, `ALLOWED_HOSTS`, `CORS_ALLOWED_ORIGINS`, `DB_NAME`, `DB_USER`, `DB_HOST`, `DB_PORT` et `FRONTEND_URL`.

## Documentation

- [Architecture technique](docs/01_ARCHITECTURE_TECHNIQUE.md)
- [Installation et déploiement](docs/02_GUIDE_INSTALLATION_DEPLOIEMENT.md)
- [Manuel utilisateur](docs/03_MANUEL_UTILISATEUR_ETAT.md)
- [Cahier de tests](docs/04_CAHIER_DE_TESTS.md)

Les rapports générés sont horodatés, enregistrés dans le journal chaîné et munis d'un QR de vérification. La génération PDF s'effectue par l'impression du document officiel depuis le navigateur ; les métriques sont exportables en CSV ou Excel.

L'API applique un périmètre d'établissement aux principaux modules opérationnels. Les profils locaux doivent avoir une affectation ; les données historiques non rattachées à un établissement doivent faire l'objet d'un rapprochement avant d'être exposées à ces profils. À ce stade, un compte local ne peut être affecté qu'à un seul établissement.

La **Vigie des garanties procédurales** suit les ODP enregistrées, leurs pièces et leurs dates, et organise les alertes et tâches de vérification du greffe et de la direction. Les prolongations requièrent une pièce officielle et une validation par un autre agent habilité. Les seuils de 2, 7 et 30 jours sont des priorités de suivi, pas des délais légaux; aucune libération n'est calculée ou exécutée par la Vigie. Voir le [manuel utilisateur](docs/03_MANUEL_UTILISATEUR_ETAT.md) et le [cahier de tests](docs/04_CAHIER_DE_TESTS.md).

## Interface Gouv RDC

Le frontend partage désormais un shell institutionnel commun : navigation latérale, barre supérieure contextuelle, surfaces, tableaux, formulaires, alertes, couleurs nationales et styles responsive. Les écrans publics utilisent les visuels `gouvernement rdc.png` et `rdc.png`. Les modules restent adaptés à leurs métiers tout en héritant des mêmes standards d'accessibilité, de typographie et d'interaction.
