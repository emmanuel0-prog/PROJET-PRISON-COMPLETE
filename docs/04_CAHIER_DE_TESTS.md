# 04 — Cahier de tests

## Exécution ciblée

Les tests backend peuvent être lancés sur une base SQLite isolée, sans toucher à la base locale PostgreSQL :

```powershell
Set-Location prison-biometrie-backend
.\env\Scripts\python.exe -c "import os; os.environ.setdefault('DJANGO_SETTINGS_MODULE','prison_biometrie.settings'); import django; django.setup(); from django.conf import settings; settings.DATABASES['default']={'ENGINE':'django.db.backends.sqlite3','NAME':':memory:'}; from django.core.management import call_command; settings.DATABASES['default']['ATOMIC_REQUESTS']=False; call_command('test','core','ai_reports','users','biometrie',verbosity=2)"
```

Construire le dashboard avec `npm run build` depuis `react-admin-dashboard-master`.

## Scénarios automatisés

| Domaine | Scénario | Résultat attendu |
|---|---|---|
| Audit | Création de deux entrées | Chaque empreinte SHA-256 est liée à la précédente et la chaîne est valide |
| Immutabilité | `save`, `delete`, `QuerySet.update` et `QuerySet.delete` sur une entrée | `ValidationError`, aucune modification persistée |
| Middleware | Lecture API répondant 403 | Entrée créée avec acteur, action de lecture et succès=false |
| RBAC audit | Rôle inspecteur puis rôle greffier | Inspecteur autorisé, greffier refusé |
| Rapport directeur | Directeur sans affectation | HTTP 403, aucun rapport généré |
| Rapport directeur | Directeur affecté | Le service reçoit l'identifiant de son établissement et l'export est journalisé |
| Cloisonnement biométrique | Directeur affecté à un site | La liste faciale ne retourne pas les détenus d'un autre site |
| Enrôlement biométrique | Détenu d'un autre établissement | Réponse 404 sans traitement de l'image ni création/modification biométrique |
| Affectation utilisateur | Création d'un profil local sans établissement | Requête rejetée ; avec établissement, l'affectation est persistée |
| Vigie locale | Greffier affecté à un établissement | Seuls les détenus de son établissement apparaissent dans les alertes |
| Priorités de la Vigie | Échéance passée, à 2 jours, 7 jours et 30 jours | Niveau critique/urgent/à surveiller selon les seuils opérationnels, sans interprétation légale |
| Vérification ODP | Auteur puis autre greffier habilité | L'auteur reçoit 403; l'autre agent peut vérifier la pièce officielle |
| Prolongation | Nouvelle ODP sans scan officiel | Création rejetée; une pièce non vérifiée ne remplace pas le titre actif |
| Décision automatique | Vérification d'une pièce ODP | Le statut juridique du détenu reste inchangé; aucune libération n'est créée |
| Synthèse nationale Vigie | Rôles nationaux habilités | Agrégats par province/établissement sans identités nominatives |

La migration `core.0009` attribue des UUID et hache les entrées d'audit préexistantes dans l'ordre de leur clé primaire avant d'imposer l'UUID unique. `core.0010` ajoute l'affectation d'établissement et `core.0011` les rattachements d'établissement des entités opérationnelles. Les migrations sont appliquées par le test runner.

## Contrôles de livraison

- `python manage.py check` et `python manage.py makemigrations --check` dans un environnement configuré.
- Tests Django ciblés ci-dessus.
- `npm run build` puis `npm run lint` pour le tableau de bord.
- Test manuel des autorisations, de la consultation d'un dossier sensible, des exports CSV/Excel, de l'impression PDF, du QR et de la vérification de chaîne sur un environnement de recette.
- Exécuter `core.test_vigie` pour les seuils d'alerte, le cloisonnement local, la vérification indépendante des pièces et le rejet d'une prolongation sans scan.
- Vérifier qu'une restauration de sauvegarde conserve les entrées et leur chaîne.

Les tests actuels ne certifient pas un déploiement national, une couverture exhaustive de tous les modèles/endpoints, la conformité légale des signatures, ni l'absence de vulnérabilité. Ces validations exigent une recette institutionnelle, une revue d'habilitations et un audit indépendant.
