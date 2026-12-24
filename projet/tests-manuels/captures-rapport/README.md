# Captures du rapport SAE — sortie Playwright

Ce dossier parent est réservé aux preuves d’interface du rapport. Chaque exécution crée un dossier horodaté (`AAAA-MM-JJ_HHMMSS`) avec un manifeste racine et des sous-dossiers par catégorie : `01-site-public/`, `02-espace-client/`, `03-commande/` et `04-administration/`. Chaque dossier de catégorie contient au plus 20 fichiers; si une catégorie dépasse cette limite, le script ajoute des sous-dossiers `part-02/`, `part-03/`, etc. Les chemins du manifeste sont relatifs au dossier horodaté.

Le script est `tests/browser/capture_report_screenshots.py` à la racine du dépôt. Les sorties générées sont ignorées par Git car elles peuvent contenir des données d’écran; ne versionner que les preuves expurgées que tu as décidé d’inclure dans le rapport.

## Installer Playwright

À la racine du dépôt :

```bash
python3 -m venv .venv
. .venv/bin/activate
python -m pip install playwright
python -m playwright install chromium
```

## Captures publiques (lecture seule)

```bash
python tests/browser/capture_report_screenshots.py \
  --base-url 'https://URL-DE-RECETTE' \
  --headed
```

Comme les autres outils Playwright du dépôt, l’URL par défaut est `http://dataminer.sae.fr`; elle peut être remplacée par `SAE_BASE_URL` ou par `--base-url`. Vérifie que cette URL correspond bien à l’environnement que tu veux documenter. Les pages accueil, offres, serveurs, domaines, documentation, contact, connexion et inscription sont capturées si elles répondent. Le script fait défiler la page pour déclencher les contenus différés puis enregistre une capture pleine page.

## Espace client et parcours de devis

Les identifiants doivent appartenir à un **compte de démonstration** de l’environnement de recette. Ils sont demandés sans écho au terminal ou peuvent être fournis avec `SAE_REPORT_EMAIL` et `SAE_REPORT_PASSWORD` (évite de mettre un secret dans l’historique shell). Le manifeste n’enregistre jamais ces valeurs.

```bash
. .venv/bin/activate
python tests/browser/capture_report_screenshots.py \
  --base-url 'https://URL-DE-RECETTE' --client --checkout --headed
```

Le script se connecte, capture les vues du tableau de bord, prépare un panier de démonstration avec une offre existante, demande un devis et s’arrête **avant la soumission de la commande**. Le panier/devis peut modifier des données de session; lance-le uniquement sur une base de démonstration/réinitialisable.

### Soumettre explicitement une commande de test (facultatif)

Cette option crée des données réelles dans la base ciblée. Ne l’utilise pas sur la production. Le script demande une confirmation littérale avant de cliquer sur « Confirmer et commander » :

```bash
python tests/browser/capture_report_screenshots.py \
  --base-url 'URL-ENVIRONNEMENT-ISOLÉ' --client --checkout --place-order
```

Au prompt, saisir `CREATE-TEST-ORDER` uniquement si tu acceptes qu’une commande soit créée dans la base ciblée; même si le paiement est simulé, la commande, le service et la facture créent des enregistrements. Après une confirmation reconnue, le script capture aussi le tableau de bord client, les onglets Services et Factures, et télécharge le PDF affiché. Si l’écran ne confirme pas le résultat, vérifie d’abord dans l’application et ne relance pas immédiatement.

## Console d’administration (lecture)

```bash
python tests/browser/capture_report_screenshots.py \
  --base-url 'URL-DE-RECETTE' --admin --headed
```

Le jeton admin est demandé sans écho et reste en mémoire dans l’onglet; il n’est pas écrit dans le manifeste ni dans une URL. La console est une longue page unique : le script capture désormais **l’élément de section seulement** pour chaque preuve d’administration (`overview`, `clients`, `services`, etc.), au lieu de répéter toute la page dans chaque fichier. Les captures publiques et les vues du client restent en pleine page. N’utilise qu’un jeu de données de démonstration et contrôle les captures avant partage : les tableaux peuvent présenter des coordonnées ou des données réelles.

## Tests Playwright qui préparent une base SQL isolée

Le script de captures ci-dessus ne se connecte pas directement à SQL. Les suites d’intégration qui créent et nettoient des schémas temporaires proposent déjà l’option `--admin-via-sudo` pour les installations MariaDB locales configurées en authentification socket, par exemple :

```bash
python tests/browser/run_reg_suite.py --admin-via-sudo
python tests/browser/run_dom_suite.py --admin-via-sudo
python tests/browser/run_cart_suite.py --admin-via-sudo
```

Cette option utilise `sudo mysql` localement; sudo peut demander le mot de passe système dans le terminal. Elle n’est pas nécessaire pour les captures Playwright et ne doit pas être ajoutée à leur commande. Les suites n’utilisent cette voie que lorsqu’elles doivent créer/supprimer leurs schémas de test jetables.

## Résultat et vérification avant insertion dans le rapport

- Dossier horodaté par défaut : `projet/tests-manuels/captures-rapport/AAAA-MM-JJ_HHMMSS/`.
- `manifest.json` conserve les URL et titres de page, jamais les mots de passe ni le jeton admin.
- Les captures pleine page ne contiennent pas l’interface du navigateur (barre d’adresse/onglets); l’URL exacte est indiquée dans le manifeste. Ajoute au besoin une légende avec la route et la date dans le rapport.
- Le script ne prétend pas qu’une fonctionnalité fonctionne si une page échoue à charger. Vérifie les journaux du terminal et les captures avant de citer une preuve.
- Masque noms, e-mails, adresses, identifiants, domaines non publics et toute donnée personnelle avant remise. Ne partage jamais de mots de passe, secrets, cookies, jetons ni fichiers `.env`.
