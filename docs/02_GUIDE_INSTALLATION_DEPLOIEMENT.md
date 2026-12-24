# 02 — Installation et déploiement

## Prérequis

- Python 3.10 (version du dépôt), PostgreSQL, Node.js/npm.
- Redis pour Channels et le cache, si ces fonctions sont activées.
- Un serveur souverain maîtrisé par l'autorité, derrière un proxy TLS configuré et supervisé.
- En production, stockage de sauvegarde chiffré et accès d'administration séparés.

## Configuration des secrets

Créer `prison-biometrie-backend/.env` sur l'hôte, avec permissions restreintes et sans le committer. Définir les noms suivants :

```dotenv
SECRET_KEY=<clé Django aléatoire et privée>
DJANGO_DEBUG=False
ALLOWED_HOSTS=<nom DNS du serveur>
CORS_ALLOWED_ORIGINS=<origine HTTPS du tableau de bord>
DB_NAME=database_prison_biometrie
DB_USER=<compte PostgreSQL à privilèges minimaux>
DB_PASSWORD=<secret du compte PostgreSQL>
DB_HOST=<hôte PostgreSQL>
DB_PORT=5432
FRONTEND_URL=<origine HTTPS du tableau de bord>
GEMINI_API_KEY=<clé externe si la génération IA est autorisée>
EMAIL_HOST=<serveur SMTP autorisé>
EMAIL_PORT=587
EMAIL_USE_TLS=True
EMAIL_HOST_USER=<compte SMTP>
EMAIL_HOST_PASSWORD=<secret SMTP>
```

Ne pas copier les secrets du poste de développement en production. Les secrets précédemment codés en dur doivent être révoqués/renouvelés auprès des fournisseurs concernés. En environnement sans service IA ou courriel, laisser les clés absentes et désactiver les fonctions correspondantes dans l'exploitation.

## Installation

```powershell
Set-Location prison-biometrie-backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python manage.py check --deploy
python manage.py migrate
python manage.py collectstatic --noinput
```

La reconnaissance faciale dépend de `dlib`, qui peut être compilé depuis ses sources sur Linux. Effectuer cette installation sur un staging ou après redimensionnement du serveur à au moins 4 Go de mémoire, avec `build-essential`, `cmake` et `python3-dev`; limiter la compilation avec `CMAKE_BUILD_PARALLEL_LEVEL=1`. Vérifier l'import de `face_recognition` et `dlib` avant de redémarrer Gunicorn.

Installer le tableau de bord séparément :

```powershell
Set-Location react-admin-dashboard-master
npm ci
npm run build
```

Configurer le serveur WSGI/ASGI et le proxy selon l'infrastructure retenue. Ne pas exposer Redis ou PostgreSQL au réseau public. Le service Django ne doit pas tourner en mode `runserver` en production.

## Habilitations et rapports locaux

Créer les comptes par l'administration sécurisée. Pour chaque directeur, créer une affectation `AffectationUtilisateur` vers son établissement. Sans cette affectation, l'API refuse le rapport local. Les rôles administrateur, inspecteur et ministre habilités peuvent demander le rapport national.

Un profil utilisateur local n'est affecté qu'à un seul établissement par le modèle actuel. Avant l'ouverture du site, rapprocher les anciennes activités, rations, stocks, agents et pavillons laissés sans établissement après la migration ; ne pas leur attribuer un établissement par défaut. Les dossiers biométriques des détenus héritent du périmètre de leur prison.

## Sauvegarde et maintenance

- Sauvegarder PostgreSQL avec `pg_dump` (format custom), chiffrer et transférer vers un stockage séparé.
- Sauvegarder également les médias (`MEDIA_ROOT`) et la configuration secrète, via un gestionnaire de secrets.
- Tester régulièrement une restauration sur un environnement isolé.
- Après déploiement d'une version, appliquer les migrations puis contrôler `/api/audit-logs/verify-chain/`.
- Surveiller les erreurs 5xx, les refus d'accès, les retards Redis et la disponibilité des sauvegardes.
- Ancrer les empreintes de tête d'audit dans un stockage indépendant pour une assurance supérieure au contrôle ORM.
