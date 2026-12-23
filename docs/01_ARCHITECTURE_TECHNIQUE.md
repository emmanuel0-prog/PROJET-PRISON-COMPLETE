# 01 — Architecture technique

## Stack observée

- Backend : Python 3.10, Django 5, Django REST Framework, SimpleJWT et PostgreSQL.
- Temps réel : Django Channels et Redis.
- Frontend d'administration : React 18, Vite et Material UI.
- Client complémentaire : Expo / React Native.
- Heure applicative : `Africa/Kinshasa`, avec stockage des `DateTimeField` en UTC (`USE_TZ=True`).

## Architecture

Le backend est organisé par domaines : `core` (établissements, dossiers et mouvements), `users` (comptes et habilitations), `authentication_audit` (événements d'authentification), `ai_reports` (rapports) et `biometrie`. Les routes REST sont regroupées sous `/api/`. Le frontend consomme ces routes via son client Axios.

## Schéma de données — éléments centraux

- `Province` 1—N `Ville` 1—N `Prison`.
- `Prison` 1—N `Detenu`; les dossiers, mouvements, consultations et libérations référencent les détenus.
- `User` 1—0..1 `AffectationUtilisateur` N—1 `Prison` : un profil local n'a qu'un établissement affecté dans le modèle actuel. Le ministre et les inspecteurs habilités disposent de périmètres nationaux selon le module ; un directeur ou agent sans affectation n'accède à aucune donnée locale.
- Les données opérationnelles nouvellement rattachables (activités, agents, articles et stocks, pavillons, rations, corvées) possèdent une clé étrangère nullable vers `Prison`. Les lignes historiques restées sans établissement ne sont volontairement pas attribuées automatiquement.
- `TraceurAudit` conserve l'action, la cible, l'agent, le rôle, l'établissement, les valeurs avant/après, l'adresse IP, l'agent utilisateur, le résultat, un UUID public, le hachage précédent et le hachage courant.
- `AuditChainState` conserve le hachage de tête et sérialise l'ajout des entrées au moyen d'un verrou transactionnel.
- `AuthAuditLog` reste dédié aux événements de connexion et aux alertes d'authentification.
- La Vigie réutilise `DocumentEcrou` pour les ODP et ajoute les champs de vérification humaine; `ProlongationDetention` relie le titre initial à une nouvelle pièce et conserve son statut de validation; `TacheVigie` porte les tâches attribuées, échéances et résolutions. Les créations et validations sont limitées aux agents locaux habilités.

## Vigie des garanties procédurales

`/api/vigie-procedurale/` retourne les alertes, tâches, ODP et prolongations du seul établissement affecté au compte local. `/api/vigie-procedurale/nationale/` retourne des compteurs agrégés par établissement et province sans identité nominative. Les habilitations dédiées sont `view_vigie_local`, `manage_vigie`, `validate_vigie` et `view_vigie_national`.

Une ODP est considérée vérifiée uniquement après action d'un agent différent de son auteur. Pour lier une prolongation, la pièce initiale et la prolongation doivent concerner la même personne, être actives, avoir leurs dates, et la nouvelle pièce doit être jointe. La prolongation est vérifiée séparément; elle ne remplace le titre actif qu'après validation humaine de la prolongation et de sa pièce. Les fenêtres de 2, 7 et 30 jours servent à prioriser la file de travail. Aucune durée légale n'est supposée, aucune décision de légalité n'est rendue et aucune libération n'est autorisée ou déclenchée automatiquement.

## Traçabilité et sécurité

Les écritures métier existantes via `BaseAuditModel` enregistrent leurs valeurs avant/après. Le middleware journalise les requêtes `/api/` et `/admin/`, leurs routes, méthodes, acteurs et résultats ; les endpoints de consultation du registre sont exclus pour éviter une récursion. Les actions de génération de rapport sont journalisées explicitement.

Chaque entrée reçoit un UUID, puis son empreinte SHA-256 est calculée sur les métadonnées et le hachage précédent. Une migration initialise une chaîne pour les entrées historiques. Les opérations `save`, `delete`, `QuerySet.update`, `QuerySet.delete` et `bulk_create` ne permettent pas de modifier ou contourner l'écriture du journal depuis l'ORM courant ; API et administration sont en lecture seule.

Les dossiers et enregistrements de reconnaissance faciale sont filtrés selon l'établissement de l'utilisateur connecté ; l'enrôlement contrôle aussi le site du détenu avant de traiter l'image.

L'API expose `/api/audit-logs/verify-chain/`. La vérification publique d'un rapport ne retourne que sa référence, sa date et ses empreintes. L'identifiant `audit_id` du rapport est référencé dans son QR ; son texte source est associé à une empreinte SHA-256.

**Limite de sécurité à connaître :** une chaîne SHA-256 dans la même base protège contre les modifications applicatives ordinaires, mais ne rend pas les données mathématiquement infalsifiables face à un administrateur de base de données capable de réécrire toute la chaîne. Pour une preuve réglementaire forte, ancrer périodiquement le hachage de tête dans un stockage WORM ou un service de signature/horodatage indépendant, avec clés gérées hors de la base.

**Reprise multi-établissements :** avant ouverture aux utilisateurs locaux, attribuer explicitement un établissement aux données opérationnelles historiques qui en sont dépourvues, après rapprochement et validation métier. La migration ne déduit pas le site à partir du nom ou d'autres valeurs non fiables.

## Identité visuelle

Le thème MUI utilise le bleu institutionnel (`#003366`, `#0055A4`), l'or (`#D4AF37`, `#F7D117`), le rouge d'alerte (`#CE1021`) et des fonds clairs. Les images `rdc.png` et `gouvernement rdc.png` sont utilisées dans les écrans de supervision et de rapport.

## Rapports

Le rapport mensuel existant calcule les effectifs, prévenus/condamnés, sexes, mineurs, capacité, occupation, écrous, libérations, mouvements, consultations et décès disponibles dans les modèles. Le rapport d'un directeur est filtré par son `AffectationUtilisateur`; le rapport national est réservé aux rôles habilités. Les données tabulaires peuvent être exportées en CSV/Excel et le document peut être imprimé/enregistré en PDF depuis le navigateur.
