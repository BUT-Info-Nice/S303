# STACK.md — SAé S3.01 « Société de Data Mining »

> Document de référence de la **pile technologique** du projet, rédigé selon les
> pratiques d'ingénierie des grands bureaux informatiques (versionnage explicite,
> décisions traçables type *ADR*, séparation des préoccupations, automatisation
> et reproductibilité de l'infrastructure).

Ce document répond à la question **« avec quoi construisons-nous le système ? »**.
Pour le **« comment il est structuré »**, voir [`ARCHITECTURE.md`](./ARCHITECTURE.md).

---

## 1. Principes directeurs

| Principe | Application dans le projet |
| --- | --- |
| **Simplicité** | Pas de framework ; MVC écrit « à la main » (contrainte du sujet). |
| **Reproductibilité** | Infrastructure décrite en scripts (`install-vm.sh`, `config-vm.sh`) + preseed spécifiques au serveur et au client. |
| **Automatisation** | Provisioning des services déclenché par une commande payée, sans action manuelle. |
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
| Base de données | **MariaDB** (def.) / **PostgreSQL** | 10.11 / 16 | Persistance (clients, commandes, factures) |
| DNS | **BIND9** | 9.x | Résolution interne des noms de domaine clients |
| Messagerie | **Postfix** + **Dovecot** | 3.4 / 2.3 | SMTP (envoi) + IMAP/POP3 (boîtes `@webclient.fr`) |
| Sauvegarde | **rsync** | 3.x | Synchro quotidienne, rétention 6 mois |
| Admin BDD | **phpMyAdmin** | 5.x | Gestion des bases depuis le navigateur |
| OS (VM) | **Debian GNU/Linux** | 12 (Bookworm) | Base des deux machines virtuelles |
| Virtualisation | **VirtualBox** | 7.x | Hôte local des VM client & serveur |
| VCS | **Git** | 2.x | Gestion du code source |

---

## 3. Décisions techniques (ADR)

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

### ADR-004 — MariaDB par défaut, PostgreSQL supporté
- **Décision** : MariaDB par défaut ; abstraction permettant PostgreSQL (SGBD-PGSQL).
- **Raison** : le sujet cite MySQL *ou* PostgreSQL.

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
- **Couche données (SGBD)** : schéma normalisé (clients, commandes, lignes, factures,
  services, domaines, backups). Accès admin via phpMyAdmin.
- **Couche DNS (BIND9)** : zone maîtresse par domaine client ; mise à jour à la volée
  lors du provisioning.
- **Couche mail (Postfix/Dovecot)** : création des boîtes à la commande, quotas
  (5 Mo / envoi, 1 Go / boîte), blocage sur demande.
- **Provisioning** : scripts déclenchés par une commande **payée** → création compte,
  espace, SGBD, Apache, DNS, boîtes mail, espace backup.
- **Facturation** : génération PDF (lib PHP type `tcpdf`/`fpdf`), suivi paiement,
  relances, suspension à la 3ᵉ relance.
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
| Accès distants | SSH / SFTP (clé ou mot de passe), jamais de FTP clair |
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
- [`../scripts/install-vm.sh`](../scripts/install-vm.sh), [`../scripts/config-vm.sh`](../scripts/config-vm.sh), [`../scripts/preseed.cfg`](../scripts/preseed.cfg) — infrastructure.
- [`PRESEED_SERVER.md`](./PRESEED_SERVER.md) — installation automatisée du serveur Debian 12 et de la pile DataMining.
- Cahier des charges : [`../Cahier_des_charges_SAE_S3.01_DataMining.md`](../Cahier_des_charges_SAE_S3.01_DataMining.md).
