# 03 — Manuel utilisateur de l'État

## Principes communs

Utiliser un compte nominatif, ne jamais partager de session, verrouiller le poste lors d'une absence et signaler toute anomalie au responsable de sécurité. Les pages et données visibles dépendent du rôle et des habilitations attribuées.

## Agent de greffe

1. Ouvrir les dossiers et détenus auxquels le rôle donne accès.
2. Enregistrer les actes et mouvements en suivant les champs obligatoires de l'écran.
3. Vérifier les références et les dates avant validation.
4. Les créations et modifications couvertes par les modèles audités sont consignées avec les états disponibles avant/après. Les consultations API sont également horodatées.
5. Ouvrir « Vigie procédurale » pour traiter les pièces ODP non vérifiées et les échéances. Comparer les références et dates à la pièce officielle jointe; l'auteur de l'enregistrement ne peut pas valider sa propre pièce.
6. Pour une prolongation, enregistrer d'abord la nouvelle ODP avec son scan, puis la lier depuis l'alerte du titre vérifié. La nouvelle échéance reste en attente jusqu'à la validation de la prolongation par un autre agent habilité.
7. Créer ou prendre en charge les tâches de suivi, les attribuer à un greffier/directeur du même établissement et renseigner le résultat avant clôture.

## Directeur d'établissement

1. Se connecter avec son compte `DIRECTEUR`.
2. L'administrateur doit avoir associé ce compte à un établissement dans `AffectationUtilisateur`; sans cela, la génération locale est refusée.
3. Dans la page des rapports, sélectionner le rapport opérationnel et lancer la génération.
4. Contrôler les effectifs, la capacité, l'occupation, les mouvements, les alertes et les données sanitaires disponibles.
5. Utiliser l'impression du navigateur pour enregistrer/imprimer le document PDF, ou exporter les métriques au format CSV/Excel.
6. Dans « Vigie procédurale », suivre les alertes, attribuer les tâches aux agents autorisés et consulter les indicateurs locaux. Une validation de pièce doit rester fondée sur le document officiel.

## Inspecteur d'audit

1. Ouvrir « Audit » et filtrer le registre par agent, action, module, établissement et période (`date_debut`, `date_fin` dans l'API).
2. Ouvrir une ligne pour comparer `etat_ancien` et `etat_actuel`; consulter l'identifiant et les hachages de l'entrée.
3. Vérifier la chaîne via `/api/audit-logs/verify-chain/`. Toute réponse `valid: false` doit être escaladée et préservée avec les éléments de preuve.
4. Une entrée d'audit n'est pas modifiable depuis l'API ou l'administration applicative.
5. La « Vigie procédurale nationale » présente uniquement les comptes agrégés par province et établissement; elle n'expose pas les noms des détenus.

## Cabinet du Ministre

1. Utiliser un compte de rôle `MINISTRE` ou un compte explicitement habilité.
2. Lancer le rapport national. Il agrège les données accessibles dans la base et fournit les indicateurs calculés disponibles.
3. Le QR code pointe vers la vérification de la référence d'audit; l'empreinte SHA-256 du texte est imprimée afin de comparer le texte source.
4. Enregistrer le document avec l'impression PDF du navigateur, puis exporter les indicateurs en CSV ou Excel si une analyse est nécessaire.
5. La synthèse nationale de la Vigie ne contient que des indicateurs par établissement/province. Elle n'affiche pas de dossiers nominatifs et n'est pas une décision de libération.

## Vérification d'un rapport

Scanner le QR code avec un lecteur QR, ouvrir l'URL de vérification, puis vérifier `valid`, la référence, l'empreinte du rapport et l'empreinte de registre retournées. La vérification établit que l'entrée correspondante existe dans la chaîne courante; elle ne remplace ni une signature électronique légale ni l'ancrage indépendant recommandé pour la chaîne.

## Formats et portée des données

Le PDF est fourni par impression navigateur avec en-tête institutionnel et zones de signature/cachet prévues. Les exports CSV/Excel portent sur les métriques calculées du rapport, pas sur l'intégralité des dossiers nominaux. Les séries historiques de population, les cartes nationales, les recommandations validées par un responsable et certaines données logistiques ne sont pas encore des indicateurs de ce rapport; ne pas les présenter comme des chiffres certifiés.

### Interprétation des alertes de la Vigie

Les niveaux « critique », « urgent » et « à surveiller » organisent le travail autour des dates saisies dans les pièces; les fenêtres de 2, 7 et 30 jours ne sont pas des délais prévus par la loi. Une échéance passée ou une pièce absente doit être examinée et escaladée par les responsables compétents. La Vigie ne statue pas sur la validité juridique d'une détention, ne prédit pas de date de sortie et ne déclenche jamais une libération.
