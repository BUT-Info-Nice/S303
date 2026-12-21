# Note de choix du nom de domaine — projet DataMining

## Recommandation

Pour le site de démonstration, le nom le plus cohérent avec l’identité actuellement présentée dans le projet est **`datamining.fr`**.

Le site et ses pages se présentent sous le nom « DataMining » et utilisent déjà des adresses de contact en `@datamining.fr` (par exemple `support@datamining.fr`). Réutiliser le même nom pour le site, les adresses de contact et les services DNS rend l’identité plus facile à comprendre et à retenir. L’extension `.fr` convient au contexte français de l’IUT de Nice et fait partie des extensions proposées dans le cahier des charges.

## À distinguer : recommandation et configuration actuelle

Le cahier des charges ne fixe pas un nom de domaine obligatoire. `webclient.fr` y apparaît dans les exemples d’adresses mail; le script serveur utilise aussi `webclient.fr` comme zone DNS de démonstration. Le projet n’est donc pas tenu de conserver ce nom, mais **la configuration actuelle n’est pas encore alignée** sur la recommandation `datamining.fr`.

Le choix de `datamining.fr` est une recommandation de cohérence pour l’environnement de démonstration, **pas une affirmation que ce domaine est libre ou enregistré par le projet**. Aucune vérification de disponibilité, de marque ni aucun enregistrement public n’a été effectué. L’enregistrement auprès d’un registre officiel est par ailleurs explicitement hors périmètre du cahier des charges; la configuration DNS interne reste dans son périmètre.

## Critères utilisés

- **Identité reconnaissable** : reprend le nom sous lequel le site se présente.
- **Cohérence** : correspond aux adresses de contact déjà affichées.
- **Simplicité** : nom court, lisible, facile à saisir et à communiquer.
- **Extension adaptée** : `.fr` est pertinente pour le contexte français et figure parmi les extensions prévues au catalogue (`.fr`, `.com`, `.eu`).
- **Prudence** : la disponibilité et les droits antérieurs doivent être vérifiés avant tout enregistrement réel.

## Règles de nommage consultées

Pour un nom ASCII en `.fr`, la charte de l’Afnic prévoit notamment des lettres, des chiffres et des tirets; le nom ne doit pas commencer ni finir par un tiret et un label ne peut pas dépasser 63 caractères. La charte rappelle aussi de respecter les droits de propriété intellectuelle et les autres droits applicables. Le nom proposé `datamining.fr` est composé uniquement de lettres et son label est court; cela ne garantit toutefois ni sa disponibilité ni l’absence de droits antérieurs.

Ces règles générales ne remplacent pas les conditions propres à chaque extension ni une vérification auprès d’un bureau d’enregistrement.

## Sources

- Cahier des charges du projet : `cahier-des-charges/Cahier_des_charges_SAE_S3.01_DataMining.md` — exemples `@webclient.fr`, extensions prévues et enregistrement public hors périmètre.
- Afnic, **Charte de nommage**, version du 6 juillet 2026, en particulier l’article 2.2 (contraintes syntaxiques) : https://www.afnic.fr/wp-media/uploads/2026/07/afnic-charte-de-nommage-06-07-2026.pdf
