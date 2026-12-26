# Projet DataMining — Société de Data Mining

Projet SAE S3.01 (IUT de Nice, 2026-2027). **Deux projets distincts**, construits de A à Z, sans Git (faits directement dans l'espace de travail) :

- **`front/`** — ressources statiques CSS/JavaScript et sources historiques de contenu; les routes HTML de pages redirigent vers les templates PHP côté serveur.
- **`back/`** — back-end PHP **MVC maison** (**pas de framework**), incluant le routeur, `PageController` et les templates serveur sous `app/Views/pages/`.

## Structure

```
projet/
├── front/                 # Front-end (DA complète)
│   ├── index.html         # Accueil
│   ├── offres.html        # Tarification
│   ├── serveurs.html      # Serveurs dédiés
│   ├── domaines.html      # Domaines & mail
│   ├── docs.html          # Documentation
│   ├── contact.html       # Contact
│   ├── client/
│   │   ├── login.html     # Connexion
│   │   └── dashboard.html # Espace client (tableau de bord)
│   ├── admin/
│   │   ├── admin.js       # Console admin (jeton, synthèse, clients, catalogue, bases)
│   │   ├── factures.js    # Factures et avoirs
│   │   ├── index.html     # Copie statique générée de Views/pages/admin.php (suite navigateur)
│   │   └── factures.html   # Copie statique générée de Views/pages/admin-factures.php
│   └── assets/
│       ├── css/
│       │   ├── design-system.css   # Le DA en CSS (tous les composants)
│       │   └── pages.css           # Styles de pages
│       └── js/
│           ├── api.js               # Client API (fetch)
│   ├── app.js               # Interactions globales (thème, recherche, onglets, pagination, modale, toast)
│           └── pages/home.js        # Chargement offres
└── back/                  # Back-end PHP MVC (pas de framework)
    ├── public/
    │   ├── index.php      # Point d'entrée + routeur
    │   └── .htaccess      # Apache
    ├── app/
    │   ├── Core/          # Router, Controller, Model, Database (PDO), Dialect + QueryBuilder (pseudo-ORM MySQL/PostgreSQL), Request, Response, View, Auth, Security
    │   ├── Controllers/   # Auth, Offer, Service, Cart, Order, Dashboard, Invoice
│   ├── Models/        # Client, Offre, Commande, Service, Domaine, Facture
│   ├── Views/pages/   # Templates PHP rendus côté serveur
│   └── Services/      # Provisionner (services enregistrés en base, système simulé), FacturePdf (TCPDF + fallback PDF minimal)
    └── config/
        ├── config.php             # Configuration (DB_DRIVER = mysql | pgsql)
        ├── database.sql           # Schéma MySQL/MariaDB + données de démo
        └── database.pgsql.sql     # Schéma PostgreSQL équivalent (13 mêmes tables)
```

## Routes MVC et relations front ↔ back

Les routes de pages (`/`, `/offres`, `/espace-client`, etc.) sont réécrites par Apache vers `/api/pages/{page}`. `PageController` choisit une vue dans sa liste blanche et `Core/View.php` rend les templates PHP de `back/app/Views/pages/`. Les fichiers CSS/JavaScript restent des assets statiques; JavaScript gère l’interactivité et communique par **fetch** avec `/api/*`, qui expose le REST JSON :

| Méthode | Route | Action |
|---|---|---|
| POST | `/api/auth/login` | Connexion client |
| GET | `/api/auth/me` | Client connecté |
| POST | `/api/auth/logout` | Déconnexion |
| GET | `/api/offers` | Catalogue offres |
| GET | `/api/services` | Services du client |
| GET | `/api/services/domains/check?name=` | Vérifier un domaine |
| GET/POST/DELETE | `/api/cart` | Panier (session) |
| POST | `/api/orders` | Commande (paiement simulé), services enregistrés en base, facture |
| GET | `/api/dashboard` | Synthèse espace client |
| GET | `/api/invoices` · `/api/invoices/{id}/pdf` | Factures + PDF |
| POST | `/api/invoices/{id}/send` | Enregistrer une notification de remise de facture |
| GET/POST/DELETE | `/api/admin/*` | Console admin bearer-token : indicateurs, clients/services, catalogue, paiements, notifications, blocage de campagne, supervision du schéma et audit |
| GET/POST | `/api/admin/invoices*` | Relances, statuts et avoirs protégés |
| GET | `/api/search?q=` | Recherche globale |

## Cas d’utilisation, scénarios et parcours réellement livrés

Ces documents décrivent le comportement constaté dans le code, en séparant les actions de l’interface, les routes disponibles uniquement par API, les fonctions non livrées et les cas testés/non testés :

- [`CAS_UTILISATION_GARANTIS.md`](CAS_UTILISATION_GARANTIS.md) — inventaire des cas d’utilisation pris en charge au niveau du code, avec limites et statut de vérification.
- [`SCENARIOS_UTILISATEURS.md`](SCENARIOS_UTILISATEURS.md) — scénarios détaillés pour le visiteur, le client existant et le consommateur direct de l’API.
- [`PARCOURS_UTILISATEURS.md`](PARCOURS_UTILISATEURS.md) — séquences de navigation possibles et points où les parcours s’arrêtent.
- [`GUIDE_COMPLET_DES_PAGES.md`](GUIDE_COMPLET_DES_PAGES.md) — description détaillée des huit pages livrées : contenu, interactions, sources de données, états d’erreur et limites.

La vue de l’architecture d’information dans [`DA.md`](../cahier-des-charges/docs/DA.md) § 5.1 reste un aperçu de conception; pour le rôle et le fonctionnement du front effectivement livré, consulter le guide complet ci-dessus.

## Modélisation, données personnelles et benchmarks

- [`RGPD_DONNEES_PERSONNELLES.md`](RGPD_DONNEES_PERSONNELLES.md) — inventaire des données, contrôles présents, limites, conservation et actions RGPD proposées. Il ne revendique pas de conformité juridique.
- [`DIAGRAMMES_UML.md`](../cahier-des-charges/docs/DIAGRAMMES_UML.md) — cas d’utilisation, classes, séquences, activités, états, packages, composants, communication et déploiement, en séparant l’existant des fonctions cibles.
- [`BENCHMARKS.md`](../cahier-des-charges/docs/benchmarks/BENCHMARKS.md) — comparaison de quelques composants de la pile et alternatives à partir de sources externes ; ce n’est **pas** un benchmark exhaustif de tous les logiciels ni une campagne contrôlée sur l’application.
- [`BENCHMARK_BACKEND_PHP.md`](../cahier-des-charges/docs/benchmarks/BENCHMARK_BACKEND_PHP.md) — grille qualitative PHP sans framework contre Symfony/Laravel ; l’interdiction du cahier des charges rend ces frameworks contrefactuels.
- [`BENCHMARK_MVC.md`](../cahier-des-charges/docs/benchmarks/BENCHMARK_MVC.md) — évaluation qualitative de scénarios MVC, pas une mesure de débit ou de latence.
- [`BENCHMARK_OUTILS_DEVELOPPEMENT.md`](../cahier-des-charges/docs/benchmarks/BENCHMARK_OUTILS_DEVELOPPEMENT.md) — Brave Browser, Neovim, VS Code + Codeium et Tailscale ; protocole comparatif sans résultats locaux à ce jour.

**Réponse sur l’exhaustivité :** nous avons déjà plusieurs comparaisons partielles et une grille de décision, mais pas un benchmark complet, contrôlé et mesuré de chaque logiciel et de toutes ses alternatives. Les chiffres externes des benchmarks existants ne mesurent pas cette application.

## Comportements réels et limites observées

- **MVC sans framework** : les pages HTML sont rendues par des templates PHP du backend (`PageController` → `View::render`); l’API JSON reste disponible sous `/api/*`.
- **Commande et paiement** : le parcours marque le paiement comme simulé ; il n'intègre aucun prestataire ni donnée de carte.
- **Provisionnement** : `Provisionner.php` enregistre des lignes de services en base, mais les commandes système sont commentées. Il ne crée pas réellement de comptes, boîtes mail, bases d'hébergement, zones DNS ou vhosts.
- **Factures** : données de facture en base, avec détail par service et par période dans `facture_lignes` (migration `back/config/migrations/2026-12-26-facture-lignes.sql` à appliquer aux bases existantes); PDF complet avec TCPDF, génération PDF minimal intégrée si TCPDF est absent. Le PDF reprend une ligne par service facturé (un mois d'hébergement, douze mois pour un domaine); les factures antérieures sans détail sont reconstruites depuis `commande_lignes`. Les statuts applicatifs ne prouvent pas un encaissement réel; le fallback minimal n'est pas le modèle graphique complet. L'envoi client consigne une notification dans `back/storage/notifications/factures.jsonl` (ce n'est pas un transport SMTP).
- **Console d’administration** : configurer `FACTURE_ADMIN_TOKEN` côté serveur avec un secret aléatoire (`openssl rand -hex 32`) et, facultativement, `FACTURE_ADMIN_ACTOR` pour nommer l’opérateur dans l’audit. Ouvrir `/admin` et saisir le jeton; le jeton reste en mémoire et est envoyé par Bearer à l’API. Ne jamais l’inclure dans le dépôt. Appliquer `back/migrations/20261222_facturation_avoirs.sql` (avoirs) et `back/migrations/20261220_admin_console.sql` (journal et blocage de campagnes) aux bases existantes. La console précise ses limites : les notifications administratives apparaissent dans le centre de notifications de l’Espace client (sans transport SMTP); le blocage de campagne ne pilote aucune passerelle externe, et la base client reste une ressource logique dans le schéma partagé. Appliquer aussi `back/migrations/20261220_client_notifications.sql` aux bases existantes.
- **Infrastructure** : le script d’installation prévoit une sauvegarde rsync quotidienne et une rétention d’environ 180 jours, ainsi que des quotas mail. Leur mise en œuvre effective doit être vérifiée sur la VM déployée ; le dépôt ne prouve pas qu’un serveur de production est actif.

## Déploiement

### VM VirtualBox automatisée

Le serveur Debian 12 peut être installé et configuré automatiquement avec
[`cahier-des-charges/docs/PRESEED_SERVER.md`](../cahier-des-charges/docs/PRESEED_SERVER.md) :
Apache/PHP, MariaDB, BIND9, Postfix/Dovecot, sauvegardes, quotas et pare-feu.
Le code source reste à déployer par SFTP/rsync après le premier démarrage. Apache sert les routes de pages via les templates PHP du backend et les fichiers CSS/JS comme ressources statiques; l’API est montée sur `/api`. La règle `.htaccess` du front doit être copiée au déploiement pour conserver ce routage.

Le benchmark décisionnel détaillé PHP sans framework/Symfony/Laravel, qui rappelle l’interdiction du sujet et distingue les critères qualitatifs des mesures non exécutées, est dans [`BENCHMARK_BACKEND_PHP.md`](../cahier-des-charges/docs/benchmarks/BENCHMARK_BACKEND_PHP.md).

Pour une installation complète et guidée dans la VM (Git, clone du projet,
pile serveur, déploiement, base, TCPDF et services), utiliser
[`cahier-des-charges/scripts/install_server.sh`](../cahier-des-charges/scripts/install_server.sh).

### Hôte physique prévu pour l’API

Le serveur prévu est un HP EliteDesk 805 G6 sous Debian 13, distinct des VM de laboratoire Debian 12. L’inventaire matériel, le benchmark décisionnel des logiciels et la connexion SSH d’administration via Tailscale sont documentés dans [`HARDWARE_BENCHMARK_SERVEUR_API.md`](../cahier-des-charges/docs/benchmarks/HARDWARE_BENCHMARK_SERVEUR_API.md). Les scripts de VM ne doivent pas être exécutés tels quels sur cet hôte.

### Déploiement manuel

1. **Base de données** : importer `back/config/database.sql` dans MariaDB/MySQL, ou `back/config/database.pgsql.sql` dans PostgreSQL puis lancer l'application avec `DB_DRIVER=pgsql` (voir [`DOC.md`](DOC.md) §9). Base existante : appliquer `back/config/migrations/2026-12-26-sgbd-offers.sql` — le catalogue vend désormais deux déclinaisons distinctes, `SGBD-MSQL` et `SGBD-PGSQL` (10 €/mois, une base et un compte SGBD par unité commandée), à la place de l'offre générique `base`.
2. **Back** : pointer le docroot d'Apache sur `back/public/`. Le fichier `.htaccess` redirige tout vers `index.php`.
3. **TCPDF** (factures PDF) : `composer require tecnickcom/tcpdf` dans `back/` (la génération de PDF est dégradée sans lui, la facture reste en base).
4. **Front** : servir le dossier `front/` (Apache ou un serveur statique). Le `apiBase` par défaut est `/api` (même host). En dev local, déclarer `window.DATAMINING_CONFIG = { apiBase: 'http://localhost:8080/api' }`.

## Compte de démo

- Email : `client@webclient.fr`
- Mot de passe : `sae2026`

(voir données de démo dans `database.sql`)

## Réseau privé entre les PC et les VM

Le guide complet [`TAILSCALE.md`](TAILSCALE.md) explique comment connecter `sae-client` et `sae-server` dans un Tailnet privé lorsque le réseau de l’IUT bloque les communications directes. Il couvre l’installation, MagicDNS, SSH/SFTP, HTTPS, MariaDB, BIND9, la messagerie, rsync, les règles d’accès et le dépannage.

## Tests manuels

Le plan de recette complet et la matrice d’exécution sont disponibles dans :

- [`tests-manuels/PLAN_TESTS_MANUELS.md`](tests-manuels/PLAN_TESTS_MANUELS.md)
- [`tests-manuels/MATRICE_EXECUTION.csv`](tests-manuels/MATRICE_EXECUTION.csv)
- [`SECURITE_CYBERSECURITE.md`](SECURITE_CYBERSECURITE.md) — contrôles observés, scénarios écrits, preuves d’exécution disponibles et limites/non-exécutions.

Ils couvrent le site, l’API, la sécurité, les commandes, le provisionnement, les factures, l’espace client, l’administration et l’infrastructure. Les modules prévus par le cahier des charges mais encore absents sont à marquer `Non livré`, et non `Réussi`.

## Tous les tests automatiques

Le script racine `test_all.sh` exécute le lint PHP, les tests unitaires/d’intégration et les tests API. Il continue même si une étape échoue et retourne un code non nul en cas d’échec :

```bash
./test_all.sh
```

Pour réimporter la base avant la recette :

```bash
./test_all.sh --init-db
```

Pour utiliser une API déjà démarrée :

```bash
./test_all.sh --api-url http://localhost:8080/api
```

## Tests automatiques de l’API

Les contrats et la sécurité de l’API sont vérifiés automatiquement par `back/tests/ApiContractTest.php` :

```bash
php projet/back/tests/run-api.php
```

Prérequis : PHP 8+, PDO MySQL, l’extension cURL et la base importée. Le lanceur démarre et arrête un serveur PHP de test, crée ses fixtures, exécute les 20 scénarios API, puis nettoie les données.

Pour tester une API déjà démarrée :

```bash
DATAMINING_TEST_API_URL="http://localhost:8080/api" php projet/back/tests/run-api.php
```
