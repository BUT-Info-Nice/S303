# Architecture réelle de la base de données

> **Projet :** SAÉ S3.01 — Société de Data Mining<br>
> **Périmètre :** schéma SQL et accès aux données présents dans `projet/back/`<br>
> **État décrit :** audit initial du 11 décembre 2026, mis à jour le 26 décembre 2026 depuis le code et les migrations du dépôt<br>
> **Source de vérité :** [`database.sql`](../../projet/back/config/database.sql), complété par les modèles PHP et le script de déploiement.

## Synthèse

Le backend utilise **MariaDB** via le protocole MySQL et PDO. Le `database.sql` courant définit **13 tables** : `clients`, `offres`, `commandes`, `commande_lignes`, `services`, `domaines`, `factures`, `facture_lignes`, `avoirs`, `client_notifications`, `admin_audit_log`, `admin_campaign_controls` et `pages_recherche`. Des bases déployées avant les migrations peuvent être plus anciennes; par exemple, la recette DEP-03 du 20/12 rapportait huit tables à cette date. Une base antérieure au 26/12 doit appliquer [`2026-12-26-facture-lignes.sql`](../../projet/back/config/migrations/2026-12-26-facture-lignes.sql) pour disposer du détail de facture.

Le schéma courant déclare huit relations de clé étrangère explicites, dont les cascades client→données métier, notification→client, facture→lignes de facture et avoir→facture. Il n’existe toujours pas de tables dédiées aux boîtes mail, sauvegardes ou bases clients physiques; certains de ces états restent des fichiers/services système ou ressources JSON. Les comptes administrateurs sont associés au modèle client/rôle et aux gardes de routes, pas à une table distincte d’identités admin.

**PostgreSQL n’est pas un moteur interchangeable dans l’implémentation actuelle.** Il est cité dans des documents de cadrage, mais `Database.php` construit un DSN `mysql:`, et le DDL utilise notamment les conventions MariaDB/MySQL (`ENUM`, `AUTO_INCREMENT`, `ENGINE=InnoDB`, `JSON`). Le support de PDO_PGSQL installé dans la VM ne suffit pas à rendre cette application compatible PostgreSQL.

---

## 1. Périmètre et distinction entre cible et réalisation

Cette description se fonde sur le schéma qui peut être importé, les requêtes des modèles, la configuration PDO et le script d’installation de MariaDB. Elle décrit **l’état du dépôt**, pas toutes les fonctionnalités envisagées dans le cahier des charges.

Le document d’architecture général comportait auparavant des entités comme `ligne_facture`, `boite_mail`, `sgbd` et `backup`, ainsi que des tables au singulier. Ces noms représentaient une vue conceptuelle de la cible et ne correspondaient pas au DDL. Ils sont remplacés ici par le schéma réellement livré. Les sauvegardes de la VM sont configurées dans un script système et les ressources provisionnées sont en partie représentées par un champ JSON ; cela ne crée pas pour autant des tables relationnelles supplémentaires.

### Vue des relations déclarées en SQL

```mermaid
erDiagram
    clients ||--o{ commandes : "client_id"
    commandes ||--o{ commande_lignes : "commande_id"
    clients ||--o{ services : "client_id"
    clients ||--o{ domaines : "client_id"
    clients ||--o{ factures : "client_id"
    clients ||--o{ client_notifications : "client_id"
    factures ||--o{ facture_lignes : "facture_id"
    factures ||--o{ avoirs : "facture_id"
```

Le diagramme ne dessine que les clés étrangères réellement déclarées. Des identifiants d’offre et une référence de commande de facture sont stockés, mais ne sont **pas** des relations de clé étrangère dans le schéma actuel.

---

## 2. Tables et responsabilités

| Table | Rôle effectif | Clé primaire | Contraintes et données notables |
| --- | --- | --- | --- |
| `clients` | Comptes clients et coordonnées | `id INT AUTO_INCREMENT` | `email` est unique ; `nom`, `email` et `mot_de_passe` sont obligatoires ; `est_actif` est un indicateur `TINYINT(1)`. Le champ de mot de passe est `VARCHAR(255)`, mais le type SQL ne garantit pas à lui seul qu’une valeur a été hachée. |
| `offres` | Catalogue tarifaire | `id VARCHAR(30)` — identifiant textuel, pas auto-incrémenté | `type` et `periode` sont des `ENUM` ; `prix_ht` est `DECIMAL(10,2)` ; caractéristiques facultatives pour l’espace, les serveurs et autres offres ; indicateurs `featured` et `actif`. |
| `commandes` | Commande et totaux d’un client | `id INT AUTO_INCREMENT` | `client_id` référence `clients(id)` avec `ON DELETE CASCADE` ; `reference` est unique ; `total_ht` et `total_ttc` sont des `DECIMAL(10,2)` ; `statut` est un `ENUM`. |
| `commande_lignes` | Détail des offres d’une commande | `id INT AUTO_INCREMENT` | `commande_id` référence `commandes(id)` avec cascade ; contient `offre_id`, quantité, prix HT et `options TEXT`. `offre_id` n’a pas de clé étrangère. Le modèle encode les options en JSON, mais la colonne SQL est du texte et n’impose pas cette validation. |
| `services` | Services provisionnés pour un client | `id INT AUTO_INCREMENT` | `client_id` référence `clients(id)` avec cascade ; `offre_id` n’a pas de clé étrangère ; `ressource JSON` stocke les caractéristiques ou allocations ; statut `ENUM` et date de renouvellement. |
| `domaines` | Domaines associés à un client | `id INT AUTO_INCREMENT` | `client_id` référence `clients(id)` avec cascade ; contrainte unique sur `(nom, extension)` ; statut et échéance de renouvellement. |
| `factures` | Factures d’un client | `id INT AUTO_INCREMENT` | `client_id` référence `clients(id)` avec cascade ; `numero` est unique globalement ; montants en `DECIMAL(10,2)` ; `commande_id` nullable sans FK ; `rappel_count` et `pdf_path`. |
| `facture_lignes` | Détail facturé par service et par période | `id INT AUTO_INCREMENT` | `facture_id` référence `factures(id)` avec cascade ; `offre_id` est une référence logique sans FK ; `description`, `qte`, `prix_unitaire_ht`, `total_ht` en `DECIMAL(10,2)`, `periode ENUM('mensuel','annuel')` et `duree_mois` (1 pour un mois d’abonnement, 12 pour une réservation annuelle). |
| `avoirs` | Avoirs rattachés aux factures | `id INT AUTO_INCREMENT` | `facture_id` référence `factures(id)` avec cascade ; `numero` unique ; montants HT/TTC et motif. |
| `client_notifications` | Notifications dans l’application | `id BIGINT AUTO_INCREMENT` | FK `client_id` avec cascade; titre/message; dates de création/lecture. N’implique pas un envoi e-mail. |
| `admin_audit_log` | Journal des actions administrateur | `id BIGINT AUTO_INCREMENT` | Acteur/action/entité/détails JSON et index temporels; pas de FK vers l’acteur. |
| `admin_campaign_controls` | Contrôles locaux de campagnes | `id BIGINT AUTO_INCREMENT` | `campaign_id` unique, motif et état bloqué; pas de transport de mailing externe. |
| `pages_recherche` | Entrées de l’index de recherche servi par l’API | `id INT AUTO_INCREMENT` | `label` est unique ; `keywords` et `href` décrivent une cible du site ; indicateur `actif`. |

Douze tables ont une clé primaire numérique auto-incrémentée; `offres.id` est une chaîne (`hw-s`, `sd-s`, etc.).

### Relations avec intégrité référentielle

Le DDL courant déclare huit clés étrangères :

1. `commandes.client_id → clients.id`, `ON DELETE CASCADE` ;
2. `commande_lignes.commande_id → commandes.id`, `ON DELETE CASCADE` ;
3. `services.client_id → clients.id`, `ON DELETE CASCADE` ;
4. `domaines.client_id → clients.id`, `ON DELETE CASCADE` ;
5. `factures.client_id → clients.id`, `ON DELETE CASCADE` ;
6. `client_notifications.client_id → clients.id`, `ON DELETE CASCADE` ;
7. `avoirs.facture_id → factures.id`, `ON DELETE CASCADE` ;
8. `facture_lignes.facture_id → factures.id`, `ON DELETE CASCADE`.

Ainsi, supprimer un client entraîne aussi la suppression de ses données relationnelles liées, y compris ses factures, leurs lignes, avoirs et notifications. La conservation/archivage comptable doit être décidée avant un usage réel.

Aucune clé étrangère n’est déclarée pour :

- `commande_lignes.offre_id → offres.id` ;
- `services.offre_id → offres.id` ;
- `factures.commande_id → commandes.id`.

La base ne garantit donc pas, à elle seule, que ces trois références pointent toujours vers une offre ou commande existante.

---

## 3. Types, encodage et contraintes

### Moteur et encodage

Le script SQL crée la base `datamining` avec le jeu de caractères `utf8mb4` et la collation `utf8mb4_unicode_ci`. Chaque table demande le moteur InnoDB et le jeu `utf8mb4`. InnoDB est choisi pour les transactions et les clés étrangères ; la documentation MariaDB décrit ces fonctions [3].

### Montants et états

- Les montants sont stockés en `DECIMAL(10,2)`, un type décimal fixe adapté aux valeurs monétaires et évitant d’utiliser un flottant SQL pour la représentation du montant [4].
- Les états métier limités utilisent `ENUM`, par exemple les statuts de commande, de service, de facture ou de domaine [5]. L’ajout d’un nouvel état implique donc de modifier le schéma et de vérifier les valeurs prises en charge par le code.
- `VARCHAR`, `TEXT`, `DATE` et `DATETIME` sont utilisés pour les noms, descriptions, options, chemins et dates.
- `services.ressource` est déclaré `JSON`. **Dans MariaDB**, `JSON` est un alias de `LONGTEXT` avec une validation JSON ; ce n’est pas la représentation binaire du type JSON natif de MySQL [2]. Le comportement et la portabilité doivent donc être vérifiés selon le serveur réellement installé.

### Index uniques déclarés

Le schéma déclare les unicités suivantes :

- `clients.email` ;
- `commandes.reference` ;
- `domaines(nom, extension)` ;
- `factures.numero` ;
- `pages_recherche.label`.

Il n’y a pas de contrainte unique explicite pour les lignes de commande, les services ni pour les identifiants d’offre stockés dans les tables enfants au-delà de la clé primaire de `offres`.

---

## 4. Connexion PHP et accès aux données

### Configuration PDO

[`Database.php`](../../projet/back/app/Core/Database.php) expose `Database::instance()`, un singleton de connexion PDO. Le DSN construit dans le code est de la forme `mysql:host=…;port=…;dbname=…;charset=utf8mb4`. Les options configurées sont :

- `PDO::ATTR_ERRMODE => PDO::ERRMODE_EXCEPTION` ;
- `PDO::ATTR_DEFAULT_FETCH_MODE => PDO::FETCH_ASSOC` ;
- `PDO::ATTR_EMULATE_PREPARES => false`.

Les paramètres de connexion sont configurables par variables d’environnement dans [`config.php`](../../projet/back/config/config.php). Le fichier contient également des valeurs de repli de développement. Elles doivent être remplacées par une configuration et des secrets de déploiement adaptés ; ne pas considérer un fallback dans le dépôt comme un secret de production.

### Modèles et requêtes préparées

[`Model.php`](../../projet/back/app/Core/Model.php) centralise `prepare()` puis `execute()` dans `query()`. Les modèles utilisent principalement des paramètres PDO pour les **valeurs** : recherche d’un client par adresse, filtre par client, lecture d’un domaine, etc. Les requêtes préparées séparent les valeurs de la syntaxe SQL, mais les marqueurs PDO ne peuvent pas représenter un nom de table ou de colonne [6].

Précaution de maintenance : `Model::create()` et `Model::update()` insèrent les noms de colonnes issus des clés de `$data` dans la chaîne SQL ; le nom de table vient de `static::$table`. Les valeurs sont liées par paramètres, mais les noms de table/colonnes ne le sont pas. Les appels doivent donc continuer à fournir des clés contrôlées par le code, ou être restreints par une liste blanche propre au modèle. Cela ne démontre pas qu’une entrée HTTP peut actuellement contrôler ces identifiants ; c’est une limite importante de l’API générique.

### Transactions observées

`OrderController::create()` ouvre une transaction PDO englobant la création de la commande/lignes, les statuts applicatifs, les lignes de service, la facture et le chemin PDF lorsqu’il est généré. `Commande::createWithLignes()` respecte la transaction déjà ouverte; une exception déclenche le rollback DB. La suite ORD-20 est marquée réussie dans la matrice sur un schéma isolé.

La transaction ne peut pas rendre atomiques les effets fichiers ou système externes. Le PDF est un fichier sur disque; en mode système, l’appel au helper se produit après le commit, et un échec laisse la commande/facture et le service en attente. Le panier ne se vide qu’après le commit. Écrire que la partie **base de données** du scénario est transactionnelle, mais décrire séparément les effets hors base et la compensation/limites.

---

## 5. Cycle de commande et points de cohérence

Le panier est conservé en session PHP, pas dans une table. Chaque ligne du panier porte la périodicité de son offre (`periode`, `duree_mois`) : un domaine est ajouté en annuel, l’hébergement et la base en mensuel. Lors de la création de commande, `OrderController` transforme les lignes du panier, puis `Commande::createWithLignes()` écrit une commande et ses lignes. Le provisionnement ajoute des lignes dans `services`; la facture est ensuite créée dans `factures` avec son détail `facture_lignes` (même transaction), et le PDF est généré à partir de ce détail. Les ressources d’un service sont enregistrées en JSON dans `services.ressource`.

Les corrections de fin décembre ont levé plusieurs défauts relevés dans les commits précédents :

1. **Quantité et totaux — corrigé.** `Commande::createWithLignes()` multiplie le prix par la quantité; ORD-04 est consigné réussi. Le contrôle final du rapport doit garder le reçu d’exécution comme source, pas présenter l’ancien calcul comme défaut actuel.
2. **Numérotation — corrigée, concurrence à considérer.** `Facture::nextNumero()` utilise le maximum global de l’année plutôt qu’un décompte par client; le commit `6eb3f9c` corrige la collision entre clients et FACT-02 est rapporté réussi. Deux créations simultanées peuvent encore calculer le même prochain numéro avant l’index unique: la contrainte protège l’unicité, mais une stratégie de retry/sequence serait plus robuste.
3. **Références sans clé étrangère.** `commande_lignes.offre_id`, `services.offre_id` et `factures.commande_id` restent sans FK dans le DDL.
4. **Transaction DB et effets hors base.** La transaction couvre les écritures métier DB du checkout; PDF (fichier) et opérations système post-commit ne sont pas transactionnels avec MariaDB. L’échec du helper peut laisser le provisionnement en attente, explicitement remonté dans la réponse.
5. **Suppression client.** Les cascades couvrent les factures, avoirs et données liées. Une conservation comptable durable exige une politique d’archivage avant usage réel.

La matrice d’exécution et l’historique des commits distinguent les constats corrigés des réserves encore présentes; ne pas recopier une ancienne anomalie comme si elle était toujours actuelle.

---

## 6. Déploiement, initialisation et sauvegarde

### Initialisation

`database.sql` crée la base et les tables avec `IF NOT EXISTS`, puis insère les données de démonstration avec `INSERT IGNORE`. C’est un script d’initialisation, pas un système de migrations : un schéma déjà créé n’est pas automatiquement transformé lorsqu’un champ ou une contrainte change dans le fichier SQL. Les migrations versionnées sont dans `projet/back/config/migrations/` (variantes `.sql` et `.pgsql.sql` pour le catalogue SGBD et la gamme HW, migration `facture_lignes`) et dans `projet/back/migrations/` pour les extensions antérieures (console admin, notifications, avoirs). `./test_all.sh --init-db` les applique après l'import du seed ; `--migrate` les rejoue seul sur une base existante.

Les données de démonstration comprennent un client dont le hash est décrit dans le SQL comme un hash bcrypt, des offres et des entrées de recherche. Elles sont prévues pour le développement/démonstration et ne doivent pas être reprises telles quelles comme comptes ou données de production.

### MariaDB côté serveur

[`setup-server.sh`](../scripts/setup-server.sh) configure MariaDB pour écouter sur `0.0.0.0`, désactive `local-infile`, définit `utf8mb4`, initialise la base et crée des comptes locaux et clients. Le même script configure UFW pour refuser les connexions entrantes par défaut, puis autorise le port 3306 depuis les sous-réseaux définis par le script. Les comptes de base déclarés par ce script disposent de privilèges étendus sur `datamining.*` et le script contient des identifiants de démonstration codés en dur : en production, restreindre le réseau, remplacer les secrets et accorder uniquement les privilèges nécessaires.

Le script de sauvegarde système réalise un dump MariaDB quotidien en parallèle de la sauvegarde des fichiers. Les snapshots sont conservés hors de la base, dans `/var/backups/sae`; il n’existe pas de table `backup` dans `database.sql`.

---

## 7. Écarts de documentation à retenir

| Affirmation rencontrée dans des descriptions générales | État du dépôt |
| --- | --- |
| PostgreSQL 16 est pris en charge par le backend | **Non établi.** Le DSN et le schéma sont MySQL/MariaDB ; aucune sélection de driver PostgreSQL dans `Database.php`. |
| Une table de lignes de facture existe | **Oui depuis le 26/12/2026.** `facture_lignes` conserve une ligne par service facturé (`periode`, `duree_mois`) ; le PDF est généré à partir de ce détail. Les factures antérieures sans détail gardent une ligne de synthèse de secours. |
| Les sauvegardes sont enregistrées dans une table `backup` | **Non.** Elles sont des fichiers/dumps gérés par des scripts système. |
| Les boîtes mail et bases des clients sont stockées comme tables du backend | **Non.** Les services provisionnés sont partiellement représentés par `services` et son champ JSON ; les comptes et bases réels relèvent de l’infrastructure, pas d’entités SQL visibles ici. |
| Toutes les relations métier sont protégées par des FK | **Non.** Seules les huit relations listées plus haut sont déclarées. |

---

## 8. Sources

### Sources primaires du dépôt

- [`projet/back/config/database.sql`](../../projet/back/config/database.sql) — DDL et données de démonstration, source primaire de la structure déclarée.
- [`projet/back/app/Core/Database.php`](../../projet/back/app/Core/Database.php) — DSN PDO et options de connexion.
- [`projet/back/app/Core/Model.php`](../../projet/back/app/Core/Model.php) — requêtes génériques et construction de `create()`/`update()`.
- [`projet/back/app/Models/`](../../projet/back/app/Models/) — requêtes propres aux entités et transactions de commande.
- [`projet/back/app/Controllers/OrderController.php`](../../projet/back/app/Controllers/OrderController.php) — orchestration HTTP du parcours de commande.
- [`projet/back/app/Models/Facture.php`](../../projet/back/app/Models/Facture.php) — calcul actuel du numéro de facture.
- [`projet/back/config/config.php`](../../projet/back/config/config.php) — paramètres de connexion de repli.
- [`cahier-des-charges/scripts/setup-server.sh`](../scripts/setup-server.sh) — configuration MariaDB, grants, pare-feu et sauvegarde.
- [`cahier-des-charges/Cahier_des_charges_SAE_S3.01_DataMining.md`](../Cahier_des_charges_SAE_S3.01_DataMining.md) — contraintes fonctionnelles et pédagogiques.

### Documentation technique de référence

1. MariaDB, [Foreign Keys](https://mariadb.com/docs/server/ha-and-performance/optimization-and-tuning/optimization-and-indexes/foreign-keys) — sémantique et exigences des contraintes FK.
2. MariaDB, [JSON Data Type](https://mariadb.com/docs/server/reference/data-types/string-data-types/json) — nature du type JSON de MariaDB et validation.
3. MariaDB, [InnoDB](https://mariadb.com/docs/server/server-usage/storage-engines/innodb) — moteur de stockage, transactions et prise en charge des FK.
4. MariaDB, [DECIMAL](https://mariadb.com/docs/server/reference/data-types/numeric-data-types/decimal) — nombre décimal à précision fixe.
5. MariaDB, [ENUM](https://mariadb.com/docs/server/reference/data-types/string-data-types/enum) — type énuméré et valeurs possibles.
6. PHP, [PDO::prepare](https://www.php.net/manual/en/pdo.prepare.php) — paramètres liés et limites pour les identifiants SQL.
7. PHP, [PDO Transactions](https://www.php.net/manual/en/pdo.transactions.php) — transactions PDO, commit et rollback.
8. OWASP, [SQL Injection Prevention Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/SQL_Injection_Prevention_Cheat_Sheet.html) — séparation des valeurs et de la structure SQL.
9. MariaDB, [CREATE TABLE](https://mariadb.com/docs/server/reference/sql-statements/data-definition/create/create-table) — `IF NOT EXISTS`, définition de tables et limites des opérations DDL.
10. PHP, [PDO::__construct](https://www.php.net/manual/en/pdo.construct.php) — création d’une connexion PDO et DSN du driver.

Les références externes expliquent les comportements des technologies. Pour savoir ce que ce projet déclare ou exécute réellement, les fichiers de code source locaux ci-dessus restent la preuve prioritaire.
