# STACK.md — SAé S3.01 « Société de Data Mining »

> Document de référence de la **pile technologique** du projet, rédigé selon les
> pratiques d'ingénierie des grands bureaux informatiques (versionnage explicite,
> décisions traçables type *ADR*, séparation des préoccupations, automatisation
> et reproductibilité de l'infrastructure).

Ce document répond à la question **« avec quoi construisons-nous le système ? »**.
Pour le **« comment il est structuré »**, voir [`ARCHITECTURE.md`](./ARCHITECTURE.md). Pour la cible de déploiement sans VM dédiée au front, voir [`OPTIMISATION_INFRASTRUCTURE.md`](benchmarks/OPTIMISATION_INFRASTRUCTURE.md) ; pour le comparatif qualitatif PHP maison/Symfony/Laravel, voir [`BENCHMARK_BACKEND_PHP.md`](benchmarks/BENCHMARK_BACKEND_PHP.md).

L’hôte physique prévu pour l’API est distinct des VM de TP : il s’agit du HP EliteDesk sous Debian 13 rapporté par le propriétaire. Son inventaire, l’accès SSH via Tailscale et les comparatifs propres à cette cible sont documentés dans [`HARDWARE_BENCHMARK_SERVEUR_API.md`](benchmarks/HARDWARE_BENCHMARK_SERVEUR_API.md). Les références Debian 12 ci-dessous restent celles du profil VM de laboratoire.

---

## 1. Principes directeurs

| Principe | Application dans le projet |
| --- | --- |
| **Simplicité** | Pas de framework ; MVC écrit « à la main » (contrainte du sujet). |
| **Reproductibilité** | Infrastructure décrite en scripts (`install-vm.sh`, `config-vm.sh`) + preseed spécifiques au serveur et au client. |
| **Automatisation** | Le provisioning système est une cible : le code actuel crée des lignes de services en base et laisse les commandes shell commentées. |
| **Déclaratif & versionné** | Toute la config (DNS, Apache, BDD, mail) est sous Git. |
| **Sécurité dès la conception** | SSH/SFTP, quotas, mots de passe par boîte, suspension à la 3ᵉ relance. |

---

## 2. Vue d'ensemble de la pile

| Couche | Technologie | Version cible | Rôle |
| --- | --- | --- | --- |
| Langage applicatif | **PHP** | 8.2+ | Logique métier MVC (modèle, contrôleur, vue) |
| Présentation | HTML5 / CSS3 | — | Vues (côté client & admin) |
| Interactivité | JavaScript / jQuery | 3.x (optionnel) | Renfort UX, non obligatoire |
| Serveur web | **Apache HTTP** | 2.4 | Hébergement de l'application, hôtes virtuels |
| Runtime | `mod_php` / `php-fpm` | 8.2+ | Exécution PHP |
| Base de données | **MariaDB** (implémentation actuelle) | 10.11 (cible VM) | Persistance du backend via PDO/MySQL ; PostgreSQL est cité dans le cadrage mais n’est pas configuré dans le code actuel |
| DNS | **BIND9** | 9.x | Résolution interne des noms de domaine clients |
| Messagerie | **Postfix** + **Dovecot** | 3.4 / 2.3 | SMTP (envoi) + IMAP/POP3 (boîtes `@webclient.fr`) |
| Sauvegarde | **rsync** | 3.x | Synchro quotidienne, rétention 6 mois |
| Admin BDD | **phpMyAdmin** | 5.x | Gestion des bases depuis le navigateur |
| OS (VM de laboratoire) | **Debian GNU/Linux** | 12 (Bookworm) | Base des deux VM pédagogiques, distincte de l’hôte physique |
| Hôte physique prévu pour l’API | **HP EliteDesk 805 G6** | Debian GNU/Linux 13 (Trixie), relevé fourni | Hôte bare metal ; configuration réelle à valider avant installation |
| Administration distante | **Tailscale + OpenSSH** | Versions installées à relever | SSH via Tailnet/MagicDNS ; pas de port SSH public |
| Virtualisation | **VirtualBox** | 7.x | Hôte local des VM client & serveur de laboratoire |
| VCS | **Git** | 2.x | Gestion du code source |

---

## 3. Décisions techniques (ADR)

Pour l'évaluation du MVC effectivement utilisé dans l'API PHP (grille pondérée, constats issus du code, limites et méthode de benchmark), voir [`BENCHMARK_MVC.md`](benchmarks/BENCHMARK_MVC.md). La justification distincte du backend PHP sans framework tiers est dans [`CHOIX_BACKEND_PHP.md`](benchmarks/CHOIX_BACKEND_PHP.md) ; le schéma DB réellement livré est décrit dans [`BASE_DE_DONNEES.md`](./BASE_DE_DONNEES.md).

> Format *Architecture Decision Record* : contexte → décision → alternatives rejetées.

### ADR-001 — Pas de framework, MVC maison
- **Contexte** : le sujet interdit explicitement tout framework.
- **Décision** : implémenter le modèle MVC avec le routeur/contôleur/vue écrits en PHP.
- **Alternatives rejetées** : Symfony/Laravel (interdits), micro-framework (trop proche d'un framework).

### ADR-002 — PHP 8.2+ côté serveur
- **Décision** : PHP comme unique langage serveur (contrainte sujet).
- **Raison** : déploiement sur `linserv-info-01` (environnement pédagogique PHP/Apache).

### ADR-003 — Debian 12 comme base des VM
- **Décision** : Debian 12 (stable, légère, préseedable) pour les deux VM.
- **Raison** : installation 100 % automatisée via `preseed.cfg` (zéro intervention).

### ADR-004 — MariaDB comme moteur effectivement utilisé
- **Décision** : le backend livré utilise MariaDB via PDO avec un DSN `mysql:` et le schéma `projet/back/config/database.sql`.
- **Cadrage** : le cahier des charges cite MySQL ou PostgreSQL, mais cela ne signifie pas que le code actuel prend en charge les deux moteurs.
- **Limite** : le `Database` actuel ne choisit pas de driver PostgreSQL ; le DDL utilise `ENUM`, `AUTO_INCREMENT`, `ENGINE=InnoDB` et `JSON` selon les conventions MariaDB/MySQL. Il faudrait ajouter et tester un chemin PDO_PGSQL et un schéma adapté avant de déclarer PostgreSQL supporté.

### ADR-005 — BIND9 pour le DNS interne
- **Décision** : BIND9 maître pour la zone `webclient.fr`.
- **Raison** : standard de l'industrie, configuration texte versionnable.

### ADR-006 — Postfix + Dovecot pour la messagerie
- **Décision** : Postfix (SMTP) + Dovecot (IMAP/POP3) pour les boîtes clients.
- **Raison** : couple standard, séparation envoi/réception, compatible Thunderbird.

### ADR-007 — VirtualBox pour l'infrastructure locale
- **Décision** : 2 VM VirtualBox (client + serveur) décrites en scripts.
- **Raison** : environnement reproductible, isolé, gratuit et pédagogique.

### ADR-008 — rsync pour les sauvegardes
- **Décision** : `rsync` quotidien compte client → compte backup, rétention 6 mois.
- **Raison** : incrémental, léger, sans dépendance propriétaire.

---

## 4. Composants détaillés

- **Couche web (Apache + PHP)** : un `VirtualHost` par application, réécriture d'URL
  (`mod_rewrite`) pour le routage MVC propre.
- **Couche données (SGBD)** : schéma MariaDB/MySQL réellement livré avec treize tables (`clients`, `offres`, `commandes`, `commande_lignes`, `services`, `domaines`, `factures`, `facture_lignes`, `avoirs`, `client_notifications`, `admin_audit_log`, `admin_campaign_controls`, `pages_recherche`). Les backups sont gérés par des fichiers et scripts système, pas par une table `backups`. Voir [`BASE_DE_DONNEES.md`](./BASE_DE_DONNEES.md). Accès admin via phpMyAdmin.
- **DNS (BIND9)** : service prévu par le profil d’infrastructure. La création ou modification de zones depuis une commande n’est pas effectuée par le `Provisionner` PHP actuel.
- **Messagerie (Postfix/Dovecot)** : services prévus dans la VM de laboratoire. La commande API ne crée pas réellement de boîtes mail ; quotas et exploitation doivent être vérifiés sur le serveur utilisé.
- **Provisioning** : le code livré enregistre des services en base ; les appels shell de `Provisionner.php` sont commentés. La création de comptes système, espaces web, bases, entrées DNS et boîtes mail est une cible non activée.
- **Facturation** : données en base et génération de PDF par TCPDF si la dépendance est installée. Le paiement est simulé dans le parcours actuel ; les relances et la suspension automatique ne sont pas établies par le code inspecté.
- **Sauvegarde** : `rsync` planifié (cron), rétention 6 mois, accès client en lecture.

---

## 5. Qualité & observabilité

- **Logs** : `journald` + fichiers Apache (`sae_access.log`, `sae_error.log`).
- **Tests** : tests de parcours (commande → paiement → provisioning) et tests de
  conformité facture (colonnes, HT/TVA 20 %/TTC).
- **Lint/format** : `phpcs`/`php-cs-fixer` optionnels en pre-commit Git.
- **Revue** : pull-request obligatoire avant fusion sur `main`.

---

## 6. Sécurité

| Mesure | Implémentation |
| --- | --- |
| Administration distante | OpenSSH / SFTP via Tailscale, clés préférées, SSH non exposé publiquement |
| Mots de passe boîtes | Génération et blocage côté admin |
| Quotas | Espace client, 5 Mo/mail, 1 Go/boîte |
| Transport | `https://` côté client (certificat auto-signé en démo) |
| Durcissement | comptes sans root direct, `sudo`, pare-feu VM |

---

## 7. Outils de développement

- Éditeur : VS Code / PHPStorm.
- Base de données : phpMyAdmin (`http://linserv-info-01/phpmyadmin/`).
- Mail client de test : Thunderbird (ou webmail).
- Transfert de fichiers : FileZilla (SFTP).
- Versioning : Git (dépôt du groupe).

---

## 8. Références

- Sujet SAé S3.01 — IUT de Nice, BUT Informatique S3, 2026-2027.
- [`ARCHITECTURE.md`](./ARCHITECTURE.md) — structure du système.
- [`BASE_DE_DONNEES.md`](./BASE_DE_DONNEES.md) — schéma et accès aux données réellement livrés.
- [`CHOIX_BACKEND_PHP.md`](benchmarks/CHOIX_BACKEND_PHP.md) — choix sans framework tiers et grille d’évaluation.
- [`../scripts/install-vm.sh`](../scripts/install-vm.sh), [`../scripts/config-vm.sh`](../scripts/config-vm.sh), [`../scripts/preseed.cfg`](../scripts/preseed.cfg) — infrastructure.
- [`PRESEED_SERVER.md`](./PRESEED_SERVER.md) — installation automatisée du serveur Debian 12 et de la pile DataMining.
- Cahier des charges : [`../Cahier_des_charges_SAE_S3.01_DataMining.md`](../Cahier_des_charges_SAE_S3.01_DataMining.md).
