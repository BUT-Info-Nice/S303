# Audit complet de conformité au cahier des charges

**Projet :** SAÉ S3.01 — Société de Data Mining  
**Référentiel principal :** [`../cahier-des-charges/Cahier_des_charges_SAE_S3.01_DataMining.md`](../cahier-des-charges/Cahier_des_charges_SAE_S3.01_DataMining.md), version 1.0 du 3 décembre 2026  
**Date de l’audit :** 20 décembre 2026  
**Périmètre :** dépôt complet (application web, API PHP, base, administration, provisioning, CLI et outils VM/provisionnement, documentation, tests et preuves de recette).

> **Nature et limites.** Audit de conformité documentaire et de code, basé sur le dépôt courant, les tests locaux disponibles et les comptes-rendus explicitement consignés dans `projet/tests-manuels/`. Ce document n’est ni une validation du professeur ni une certification de sécurité. Un résultat de test rapporté est identifié comme tel; un test UI avec API simulée n’est jamais présenté comme E2E réel. Les tests mutateurs ne doivent être lancés que sur les bases temporaires prévues par les suites, jamais sur une base ou un compte de production.

## 1. Synthèse exécutive

### Verdict

Le dépôt est **riche et nettement avancé sur l’interface, l’API PHP, l’administration, les factures et l’outillage de déploiement**. La contrainte PHP sans framework est cohérente avec le code observé. Plusieurs points centraux du cahier des charges restent toutefois **absents, simulés, partiels ou non démontrés** : provisioning système réel (livré en mode labo opt-in), **sauvegarde par client livrée en code le 26/12/2026 mais non encore rejouée sur l’hôte**, six mois de rétention réellement écoulés et restauration de test, vraie livraison des notifications, gestion des boîtes mail, certaines fonctions de facturation et preuves E2E complètes. L’état ne permet donc pas de déclarer le cahier des charges entièrement satisfait.

**Mise à jour du 26/12/2026.** Les créations système ne sont plus seulement enregistrées en base : en mode `system` opt-in, elles sont mesurées sur l’hôte de labo (canaris `9096/7022`, quinze `PASS`) — compte et espace d’hébergement avec quota, vhosts HTTP→HTTPS et certificat par site, DNS local, base sur le moteur commandé, boîtes mail authentifiées en IMAP 993 et SMTP 587, espace de sauvegarde par client avec `rsync` quotidien, restauration du dump et restitution de fichiers. Les écarts qui restent sont nommés dans le rapport (§4.15.5 à §4.15.11) : durée réelle de six mois, copie hors site et signatures, quota cumulé par client, self-service client, supervision des échecs.

**Risque principal de soutenance :** confondre l’état cible/documenté avec les fonctionnalités réellement exécutées. Le paiement est simulé (ce qui est explicitement hors périmètre); `Provisionner.php` inscrit surtout un état dans la base ; les créations système (hébergement, email, DNS local, **et bases clientes MySQL comme PostgreSQL**) n’ont lieu qu’en mode labo opt-in (`SAE_PROVISIONING_MODE=system` + opt-in paiement simulé) via le helper privilégié, jamais en mode simulation. Depuis le correctif du 26/12/2026, la même commande réserve aussi l’**espace de sauvegarde du client** (`/var/backups/sae/clients/<compte>`, compte `…b` en lecture seule, `rsync` quotidien, rétention 180 j) et ses identifiants sont remis avec les autres ; les preuves hors hôte sont vertes, la preuve d’exécution sur `sae-server` reste à rejouer. Les notifications sont journalisées, sans transport courriel configuré ; la restauration client n’est pas self-service (le client lit son instantané, l’opérateur exécute la restauration).

**REG-01, REG-17 et REG-18 :** l’utilisateur a fourni des sorties concluantes : REG-01 parcours Playwright réel front → API PHP → schéma MySQL jetable, dashboard Services/Factures et PDF propriétaire; REG-17 nettoyage limité au client de campagne et sentinelle préservée; REG-18 migrations sur schéma legacy temporaire avec conservation des données client/commande/facture (2 migrations). Tous sont consignés comme **réussis selon résultats rapportés**, avec réserve : dates et commits exécutés sur `sae-server` non fournis.

### Résultat global par domaine

| Domaine | État prudent | Résumé |
|---|---|---|
| Architecture / technologies | **MVC côté serveur présent; validation d’intégration requise** | Routeur PHP, contrôleurs, modèles et templates PHP sous `back/app/Views/pages`; les routes navigateur sont réécrites vers `PageController`. Vérifier les routes Apache en déploiement et conserver la séparation des accès SQL. |
| Vitrine / navigation | **Majoritairement présent; preuves mixtes** | Pages publiques, catalogue, recherche, responsive et SPA documentés; plusieurs validations locales ou rapportées, à distinguer du backend réel. |
| Authentification / compte client | **Présent; recette réelle à consolider** | Inscription, connexion, session, protection de routes; le niveau complet de validation UI/backend doit être rattaché aux dernières sorties exécutées. |
| Offres / panier / devis / commande | **Partiel; REG-01 E2E réussi selon sortie rapportée** | Front réel, API PHP, schéma MySQL jetable, dashboard Services/Factures et PDF propriétaire vérifiés; date et commit du serveur non fournis. |
| Paiement | **Conforme à l’exclusion explicite** | Paiement simulé; pas de prestataire réel, explicitement hors périmètre du cahier. |
| Provisioning | **Livré et prouvé sur l’hôte de labo le 26/12/2026, en mode `system` opt-in** | En simulation (défaut), l’état en base reste la seule trace — c’est voulu. En mode `system`, le helper root crée réellement : compte d’hébergement (SFTP, quota), vhosts HTTP→HTTPS avec certificat par site, DNS local, base sur le moteur commandé, boîtes mail (`Maildir`, mot de passe haché, quota), espace de sauvegarde par client ; et la suspension d’un service a un effet mesuré (403 + SFTP fermé, puis rétablissement). Preuves : canaris `9096/7022` (labels `canari16-1616`, `canari18-1635`, `canari19-1715`), quinze `PASS` puis `LIVE CANARIES COMPLETED`. |
| Facturation / PDF | **Partiellement conforme** | Modèles, API, PDF, statuts, relances et avoirs existent; livraison email et conformité visuelle exacte du modèle doivent être prouvées; avertissements TCPDF déjà consignés. |
| Admin / comptabilité | **Partiellement conforme** | Console/API et métriques présentes; couverture des blocages, relances, avoirs, notifications et DB hétérogène; certaines actions sont des enregistrements locaux seulement. |
| Mail / quotas / sauvegardes | **Partiellement livré et prouvé** | Messagerie prouvée de bout en bout par canari (Maildir, hachage, IMAP 993, soumission 587, refus de dépassement de quota) ; espace de sauvegarde par client **livré et prouvé sur l’hôte** le 26/12/2026 (réservation, compte `…b` en lecture seule `0555`/`0440`, `rsync` quotidien relevé à `03:00:01`, rétention 180 j éprouvée sur instantanés synthétiques), restauration du dump mesurée (13 tables, sentinelle, copie identique), restitution de fichiers d’un client mesurée (empreintes du site identiques avant/après), et les deux plafonds de messagerie mesurés le même jour (message de 6 Mio refusé en `552 5.3.4` ; plugin Dovecot à `1048576` Kio vu refuser sous une limite de 2 Mio). Restent non prouvés : six mois de rétention réellement écoulés et la supervision des échecs. |
| Sécurité / déploiement | **Plusieurs contrôles présents; réserves de configuration** | CSRF/session/contrôle d’accès, HTTPS et CORS ont des preuves rapportées; certificats/alias et doublons d’en-têtes restent signalés. |
| Tests / traçabilité | **Infrastructure riche; couverture réelle variable** | REG-01/17 E2E et REG-18 migrations sont rapportés réussis sur schémas jetables; date/commit non fournis. Les résultats mock, fixture, DB isolée et recette distante restent distincts. |
| Outils VM / CLI | **Fonctionnalité d’outillage séparée de l’application métier** | Dépôt inclut des outils Python/SSH/VM; cela ne prouve pas que les services commerciaux sont provisionnés par la commande web. |

## 2. Méthode, statuts et preuves

Les statuts ci-dessous signifient :

- **Conforme observé** : code présent et cohérent avec l’exigence; une preuve d’exécution peut encore manquer.
- **Partiellement conforme** : une partie fonctionne, mais une capacité ou une exigence importante manque.
- **Non conforme / non livré** : le comportement requis n’est pas présent dans l’application observée ou est explicitement désactivé.
- **Non démontré** : le dépôt suggère une capacité, mais aucune preuve suffisante d’exécution n’est disponible.
- **À clarifier** : l’exigence ou son interprétation est ambiguë; ne pas la déclarer satisfaite sans décision pédagogique.

Les preuves utilisées :

1. code et schéma présents dans le dépôt;
2. tests automatisés présents (leur présence ne signifie pas qu’ils ont réussi);
3. résultats enregistrés dans `projet/tests-manuels/MATRICE_EXECUTION.csv` et `SUIVI_CAMPAGNE_2026-12-11.md`;
4. sorties communiquées par l’utilisateur dans la conversation. Les résultats rapportent REG-01/17 réussis sur `sae-server` avec schéma MySQL jetable, puis REG-18 réussi avec deux migrations sur schéma legacy jetable; date et commit exacts non fournis. Ces preuves sont créditées comme exécutions rapportées, non reproduites indépendamment ici.

### Vérifications exécutées pendant cet audit

- `python3 -m unittest discover -s tests/cli -v` : **18 tests réussis**.
- `python3 -m compileall -q sae_cli sae_provision sae_vm tests` : réussite sans sortie.
- Tentative `python3 -m pytest ...` : **non exécutée**, car `pytest` n’est pas installé (`No module named pytest`).
- Aucun test PHP, aucune connexion DB, aucun navigateur E2E n’a été lancé pendant cet audit. Le contexte local de l’agent n’offre pas ici les dépendances et données nécessaires à une recette intégrée. Aucun accès de production n’a été utilisé.
- Les tests Playwright avec API simulée et les sorties serveur rapportées restent identifiés comme tels dans les sections concernées.

## 3. Matrice de traçabilité des exigences

### 3.1 Objectif, périmètre et contraintes générales

| Réf. cahier | Exigence | État | Constat et preuve / écart |
|---|---|---|---|
| §1–2 | Plateforme web d’hébergement, client + admin + services | **Partiel** | Vitrine, API client et console admin existent. Les opérations serveur sont largement simulées; la plateforme métier n’est pas un opérateur de services réel de bout en bout. |
| §2, §5, §9 | MVC, aucun framework | **Conforme sur le rendu des vues; intégration à retester** | Le front-controller Apache réécrit les routes de pages vers `/api/pages/{page}`; `PageController` sélectionne une vue dans la liste blanche et `Core/View.php` rend un template PHP de `back/app/Views/pages/`. Les assets JS/CSS restent côté navigateur pour l’interactivité; `/api/*` reste l’API JSON. Des accès SQL directs subsistent ailleurs. Aucun framework applicatif repéré. |
| §5 | PHP serveur, HTML/CSS vues, JS facultatif | **Conforme observé** | API PHP et pages HTML/CSS/JS natif. Le JavaScript est une technologie permise, sans framework front-end repéré. |
| §5 | Aucun framework | **Conforme observé, sous réserve d’inventaire dépendances** | Architecture cœur écrite dans le projet; l’utilisation de bibliothèques (ex. génération PDF) ne constitue pas à elle seule un framework. Valider que les dépendances de déploiement ne cachent pas de framework non recensé. |
| §3.3, §5 | Deux VM client/serveur, accès SSH/SFTP/phpMyAdmin | **Partiellement démontré** | Dépôt contient provisionnement VM, scripts et SSH. Matrice DEP rapporte une VM `sae-client` et `sae-server`; l’environnement cible de l’énoncé `linserv-info-01` et tous les livrables correspondants restent à confirmer selon l’environnement de remise final. |
| §5, §9 | Site visible en HTTPS | **Réussi dans l’environnement déclaré, avec réserves** | DEP-07 rapporte HTTPS strict HTTP 200 depuis `sae-client` après ajout du certificat interne à son magasin de confiance. Le certificat auto-signé n’est pas reconnu automatiquement par les autres postes. DEP-08 signale certificat/alias incohérents pour `webclient.fr`/`datamining.fr` et CA:TRUE. Preuve limitée à la machine cliente configurée. |
| §7.2 | URL et codes d’accès remis | **Non démontré comme livrable final** | DEP-01 rapporte `http://datamining.sae.fr/` opérationnel; l’URL exigée dans le cahier est `linserv-info-01/~user/R301/PROJET…`. Le document de livraison doit préciser l’URL réellement acceptée et fournir séparément les accès admin/client/BDD par canal approprié. Ne jamais committer des secrets. |

### 3.2 Catalogue, tarifs et client

| Réf. cahier | Exigence | État | Constat et preuve / écart |
|---|---|---|---|
| §4.1 | Offres et prix HT | **Conforme au catalogue du sujet** | Catalogue API `/api/offers`, affichage front et administration présents. Le seed contient désormais 12 offres actives : les cinq espaces web du cahier (`hw-s`, `hw-l`, `hw-x`, `hw-xl`, `hw-xxl` avec 10/50/100/500/1000 Mo, 3/10/30/100/200 boîtes et 5/10/20/50/100 € HT), les deux déclinaisons SGBD (`sgbd-msql`, `sgbd-pgsql`, 10 €/mois), les trois serveurs (`sd-s`, `sd-l`, `sd-x`), le domaine (`domaine`, 10 €/an) et le mailing par lot de 1000 (`mail-lot`). Les identifiants historiques `m` et `xxl` sont repris par `hw-x` et `hw-xxl` (migration `2026-12-26-hw-offers`). Reste hors catalogue : le quota « 1 domaine inclus » n'est pas porté par une colonne, le domaine est une offre séparée. |
| §4.1 | HW-S à HW-XXL, SGBD, serveurs, domaines, mailing à 1000 | **À vérifier / écart connu** | Cas CAT-11 consigné : caractéristiques CPU/RAM/stockage `null` pour des offres serveur; ORD-06 bloqué sur les ressources. CAT-12 consigné échoué : période renvoyée pour l’offre `domaine` mensuelle alors que la recette attend annuelle. Confronter la source DB et le plan de recette à la règle du cahier (domaine annuel). Vérifier le mailing par lot et sa tarification. |
| §4.1 | TVA 20 %, HT et TTC cohérents | **Partiellement démontré** | `TVA_RATE`, calculs de commande/facture présents; les suites et tests contiennent des calculs. Faire une comparaison de bout en bout de tous les cas et éviter l’accumulation d’arrondis flottants. Le cahier exige un document conforme au modèle, pas seulement une valeur calculée par l’API. |
| §4.2 | Inscription / authentification | **Présent; validation à rattacher** | Routes register/login/me/logout, gestion session et mots de passe visibles. Tests AUTH et suites UI sont disponibles. Consigner la dernière exécution et distinguer tests sur DB temporaire, UI mock et recette serveur. |
| §4.2 | Panier, devis, commande | **Partiel; REG-01 E2E rapporté réussi** | L’utilisateur rapporte front réel → API PHP → schéma MySQL jetable, dashboard, facture et PDF propriétaire vérifiés. La date/commit serveur ne sont pas connus; les autres scénarios d’achat et périodicités restent à valider. |
| §4.2 | Première commande : périodicités adaptées (mensuelle et annuelle) | **Partiel / à corriger-valider** | API accepte `invoice_type` parmi mensuelle/ponctuelle/annuelle. Cohérence entre période de l’offre, ligne de commande, total, facture annuelle domaine et affichage n’est pas démontrée. Le défaut CAT-12 est un indice concret à traiter. |
| §4.2 | Gestion mot de passe boîte mail et blocage mail à la demande | **Partiel : mots de passe livrés et testés, blocage absent** | Constat d’audit initial : aucun contrôleur de boîte mail dédié dans l’inventaire de routes. **Mis à jour le 26/12/2026** : `projet/back/app/Controllers/MailboxController.php` liste les boîtes du client et réinitialise leur mot de passe (client authentifié, CSRF, opt-in `SAE_ALLOW_MAILBOX_PASSWORD_RESET`, secret renvoyé une seule fois et jamais persisté), verrouillé par `tests/provisioning/test_mailbox_management_contract.py`. La réinitialisation réelle n’a pas été exercée sur l’hôte. Le blocage du mail **à la demande du client** n’existe pas comme fonction : seule la suspension du service d’hébergement est outillée, et elle ne coupe pas la boîte. |
| §4.2 | Accès client à son espace de sauvegarde | **Livré et prouvé sur l’hôte (canari du 26/12/2026) ; interface cliente livrée, mesure d’interface à faire** | Corrigé le 26/12/2026 : l’espace `/var/backups/sae/clients/<compte>` est réservé au provisioning, hors racine web, et lu par un compte dédié `<compte>b` (sans shell, home = cet espace, chroot SFTP `ForceCommand internal-sftp -d /`) doté de son **propre mot de passe initial** (`backup_password`), distinct de celui de l’hébergement, remis une seule fois avec les autres identifiants (`backup_account`, `backup_path`, `backup_sftp_path`, `backup_retention_days`). `Provisionner::ressourcesSansSecrets` retire désormais **toute** clé contenant `password` (avant ce correctif, `backup_password` aurait été persisté). Preuves hors hôte : `tests/provisioning/test_hosting_credentials.py` (espace réservé, quota du compte `…b`, refus d’un homonyme, réutilisation sans nouveau secret), `tests/provisioning/test_client_backups.py` (copie par client, `0555/0440`, `latest`, rétention 180 j, aucune création implicite) et `HostingCredentialsTest` (PHP). La preuve d’exécution sur l’hôte est portée par `test-provisioning-live.py` (rsync réel + relecture SFTP de l’instantané) : **rejouée et verte** sur `sae-server` le 26/12/2026 (canari `9097/7023`, label `canari20-1701`). **Mis à jour le 26/12/2026** : l'espace client porte désormais une section « Mes sauvegardes » (onglet Services) — compte SFTP, hôte, port, dernière sauvegarde, rétention et liste datée des instantanés. L'application ne lit pas `/var/backups/sae/clients` : elle interroge le helper root, qui ne renvoie que des agrégats. Aucun bouton de restauration n'est affiché, la restauration reste un geste SFTP. Réserve : la page n'a pas encore été capturée dans un navigateur. **Relevé du 26/12/2026** : `relever-espace-sauvegarde.sh`, avec l'identité `www-data`, rend `"present": true` et `"snapshots": [{"date": "2026-12-26", "files": 1, "bytes": 31, "complete": true}]` pour le service du canari `9098/7024`, **après** remise au repos de la politique (`enabled=false`) : la lecture fonctionne donc alors que le provisioning est verrouillé. |

### 3.3 Provisioning et services

| Réf. cahier | Exigence | État | Constat et preuve / écart |
|---|---|---|---|
| §4.3 | Déclenchement après commande payée | **Partiellement conforme (données)** | `OrderController::create()` marque la commande `payee`, appelle `Provisionner`, crée facture et commit transactionnel. Le paiement est une simulation, conforme au hors-périmètre du sujet. L’E2E réel doit encore réussir. |
| §4.3 | Compte et espace d’hébergement réels | **Livré et prouvé sur l’hôte de labo (canari du 26/12/2026)** | Corrigé le 26/12/2026 : la commande d’un espace web crée le compte système `saec<client>s<service>` (sans shell), le répertoire publié `<web_root>/<compte>/public` avec quota `setquota` de l’offre, le vhost Apache, l’enregistrement DNS et un **accès SFTP chrooté** ; le **mot de passe aléatoire** est posé par `chpasswd` (entrée standard) et transmis une seule fois au client (`provisioning_credentials`), puis retiré de toute persistance. Preuves hors hôte : `tests/provisioning/test_hosting_credentials.py` (14 tests) et `HostingCredentialsTest` (PHP, 29 assertions). Preuve système obtenue le 26/12/2026 sur `sae-server` : canari `test-provisioning-live.py` complet (cas HOST-01), six `PASS` puis `LIVE CANARIES COMPLETED` — compte réel, mot de passe initial utilisable (connexion SFTP), chroot n’exposant que `public`, quota appliqué, vhost HTTP 200 et DNS. Le refus de dépassement de quota est désormais mesuré par le canari lui-même (1 Mio accepté, 60 Mio coupés) ; la boîte de messagerie est prouvée de bout en bout (création, mot de passe haché, session IMAP sur 993, soumission SMTP sur 587, quota). L’**espace de sauvegarde par client** est traité à la ligne §4.2 « Accès client à son espace de sauvegarde » ; restent hors périmètre de cette ligne les fournisseurs externes. |
| §4.3 | Base client sur SGBD | **Livré et prouvé en mode labo (canari du 26/12/2026)** | En simulation (défaut), le provisioning associe des métadonnées et l’admin déclare `physical_client_databases_supported=false`. En mode labo opt-in, le helper `sae_provision` crée réellement la base et le compte sur le moteur commandé : `mariadb`/`mysql` pour `SGBD-MSQL`, `psql` pour `SGBD-PGSQL` (rôle, base, `GRANT` sur la base et sur le schéma `public`, mot de passe conservé au rejeu). Couverture : SGBD-01 à SGBD-05 (exécutés le 26/12/2026 sur `sae-server`, schémas jetables, tous réussis : deux déclinaisons au catalogue, une base par service commandé, supervision admin par moteur, migration legacy rejouable), ORD-07 et tests unitaires de provisioning ; la preuve d’exécution système en mode `system` reste à joindre via `tests/provisioning/lab/verifier_sgbd.sh`. |
| §4.3 | Domaine, DNS et configuration Apache | **Partiel** | Table `domaines` et contrôle local de disponibilité existent; `Provisionner` écrit un domaine en base, sans registrar externe (hors périmètre) mais aussi sans preuve de configuration DNS/Apache réellement exécutée. Le seul stockage métier ne satisfait pas la partie configuration DNS interne demandée. |
| §4.3 | Création des boîtes mail | **Livré et prouvé sur l’hôte de labo (canari du 26/12/2026)** | Constat d’audit initial : aucune exécution de provisioning mail ni boîte réelle identifiée. **Mis à jour le 26/12/2026** : une commande d’espace web crée réellement ses boîtes en mode `system` (`Maildir`, mot de passe haché, quota) et le canari les authentifie — `PASS: live mailbox IMAP over TLS as … (port 993)`, `PASS: live mailbox SMTP submission auth (port 587 …)`, `PASS: live mailbox canary (Maildir, password hash, IMAP login and quota verified; credential withheld)` (run `9096/7022`, label `canari18-1635`). Le mot de passe initial n’est jamais journalisé. |
| §4.3 | Réservation d’espace backup + mise à jour quotidienne | **Livré et prouvé (canari, cron et restauration du 26/12/2026)** | Constat d’audit initial : aucune tâche cron/rsync reliée à une commande ni preuve de rétention. **Mis à jour le 26/12/2026** : le provisioning réserve `/var/backups/sae/clients/<compte>` avec un compte dédié `<compte>b` (chroot SFTP, instantanés `0555`/`0440`) ; le canari le prouve (`PASS: live client backup space …`, `PASS: live per-client backup (rsync … 0555/0440)`, `PASS: live client backup read …`) et la planification est relevée (`journalctl -u cron` : `03:00:01` les 24, 25 et 26/12/2026). Restauration du dump mesurée le 26/12/2026 (13 tables, sentinelle, copie identique). Limites : six mois réellement écoulés non prouvés, aucune supervision en cas d’échec (§4.15.11 du rapport). |
| §4.3 | Mise à jour du statut de commande | **Conforme dans le modèle de données** | Provisionner marque commande `provisionnee`; services `actif`. Cette mise à jour d’état ne doit pas être présentée comme preuve que les ressources physiques ont été créées. |

### 3.4 Facturation, comptabilité et administration

| Réf. cahier | Exigence | État | Constat et preuve / écart |
|---|---|---|---|
| §4.4, annexe A | Facture PDF avec coordonnées, références, colonnes et TVA | **Partiel / contrôle visuel requis** | `FacturePdf`, endpoints PDF, modèles facture et téléchargement existent. DEP-05 rapporte génération `%PDF` sous `www-data` avec avertissements TCPDF (conversion array→string, clé 0 manquante). Vérifier le PDF réel contre tous les champs/colonnes/mentions légales de l’annexe, les quantités multi-lignes, les totaux et l’ouverture authentifiée côté client. |
| §4.4 | Factures mensuelles / ponctuelles / annuelles | **Partiel** | Types sont acceptés à la création. La génération cyclique des factures de renouvellement et le calcul d’échéance périodique ne sont pas démontrés par cette seule API. Vérifier les factures annuelles domaine et les états. |
| §4.4 | Envoi réel PDF par email | **Non livré / journal seulement** | `InvoiceController::send` et `AdminManagementController::notify` enregistrent/consignent la notification; message de réponse indique aucun transport courriel configuré (`journal_only`). Ce n’est pas un envoi email. |
| §4.4 | Détection impayé après échéance, relances automatiques | **Partiel** | Admin peut enregistrer une relance manuelle et limite le nombre à trois; notification est journalisée. Aucun ordonnanceur automatique (cron/worker) ni transport d’email prouvé. « Au-delà d’un mois » et déclenchement automatique restent à implémenter/valider. |
| §4.4 | Suspension à la 3e relance | **Livré ; effet système mesuré le 26/12/2026** | Constat d’audit initial : la troisième relance n’était pas prouvée comme suspendant les services. **Mis à jour le 26/12/2026** : la troisième relance passe par `ServiceState::apply()` puis la passerelle et le helper (`kind: "suspension"`), dans l’ordre **système puis base**, avec annulation de la relance si le système refuse. Le canari mesure l’effet — `PASS: live hosting suspension (HTTPS refused in 403 with a reason, SFTP access closed)` puis `PASS: live hosting reactivation (site and SFTP access restored)` (label `canari18-1635`). Limites : le déclenchement part d’une action d’administration (aucun ordonnanceur temporel démontré) et le chemin complet « API → helper → site » n’a pas été exercé de bout en bout. |
| §4.5 | CA mensuel / annuel | **Partiellement conforme** | L’endpoint admin overview calcule des sommes sur factures `payee` (date d’émission); vérifier définition du CA attendue, date de paiement vs date d’émission, avoirs, remboursements et périodicité. |
| §4.5 | Impayés par tranche / clients « rouges » | **Présent en partie** | Endpoint overview fournit des tranches et clients avec factures impayées. La logique des tranches est à vérifier pour échéances futures et limites inclusives; les avoirs et suspensions ne sont pas nécessairement intégrés. |
| §4.6 | Supervision bases | **Partielle** | Vue `/admin/databases` affiche les métadonnées du schéma, les services de base logiques avec leur moteur (`SGBD-MSQL`/`SGBD-PGSQL`), leur nom de base et la capacité `sgbd_provisioning = {mysql: true, pgsql: true}`. `physical_client_databases_supported` reste `false` en mode simulation. Donc supervision applicative, pas administration de chaque SGBD client. |
| §4.6 | Blocage/déblocage comptes clients | **Présent en partie** | Endpoint admin client status modifie `est_actif`; vérifier que l’authentification refuse ensuite effectivement les clients inactifs et qu’un test d’intégration négatif le prouve. Suppression client doit aussi gérer les dépendances/traçabilité. |
| §4.6 | Blocage site / boîtes mail / mailing de masse | **Partiel** | Blocage campagne est un enregistrement local/audit et indique qu’aucune passerelle mailing n’est connectée. Statut de service suspendable existe; aucun blocage effectif d’un site ou d’une boîte mail réelle n’est démontré. |
| §4.6 | Gestion ajout/modif/suppression des offres et prix | **Partielle** | Création, modification, activation/désactivation d’offres disponibles; suppression explicite non identifiée dans les routes admin. Le cahier exige ajout/modification/suppression. Vérifier si désactivation est acceptée comme remplacement de suppression; le confirmer au référent. |
| §4.6 | Factures, paiements, statuts | **Présent en partie** | API admin liste factures/paiements et met à jour statut; contrat API/tests disponibles. Cohérence de statut commande/facture/service et traçabilité d’une « vérification du paiement » restent à valider, le paiement étant simulé. |
| §4.6 | Avoirs | **Présent en partie** | Endpoint `POST /admin/invoices/{id}/credits` et table `avoirs` existent (migration). Contrôler format du document d’avoir, montant maximal, idempotence, liens facture et effet comptable. |
| §4.6 | Notifications client | **Partiel** | Endpoint et audit enregistrent événement, sans livraison configurée. L’interface doit dire « notification enregistrée » et ne pas prétendre que le client a reçu un email. |

### 3.5 Limites, sécurité, données et qualité

| Réf. cahier | Exigence | État | Constat et preuve / écart |
|---|---|---|---|
| §4.7 | Taille email ≤ 5 Mo | **Conforme et mesuré sur l'hôte** | Constat d'audit initial : Postfix porte `message_size_limit = 5242880` (`sae_provision/setup_server/mail.py`, assertion unitaire dans `test_server_service_acceptance.py` : 5 × 1024 × 1024), et la limite est mesurée dans l'image mail jetable (cas MAIL-05), pas sur l'hôte avec un message de 6 Mio. **Mis à jour le 26/12/2026** : le canari `canari20-1701` (run `9097/7023`) lit la valeur que l'hôte applique — `PASS: live SMTP message size limit is 5242880 bytes on the host (postconf)` — puis soumet un message de 6 Mio au compte canari sur le port 587 : `PASS: live SMTP refuses a 6291456 byte message (552 5.3.4 Message size exceeds fixed limit)`. La limite n'est plus une ligne de configuration. |
| §4.7 | Espace boîte mail ≤ 1 Go | **Conforme et démontré par le mécanisme** | Constat d'audit initial : deux murs cohérents — plugin Dovecot `quota_rule = *:storage=1G` (quota runtime lu par MAIL-04 : `STORAGE 1 1048576`) et `setquota -u <compte> 1024 MiB` — et, le 26/12/2026, refus du quota système mesuré par le canari (1 Mio accepté, 60 Mio coupés). Le mur Dovecot, lui, n'avait jamais été vu refuser. **Mis à jour le 26/12/2026** : `PASS: live Dovecot mailbox quota is 1048576 KiB (1 GiB) for saec9097s7023m1` lit la limite appliquée, puis `PASS: live Dovecot quota plugin refuses 3 MiB under a 2 MiB limit (1 MiB accepted); the host applies storage=1G` la fait refuser sous la même règle ramenée à 2 Mio (`-o plugin/quota_rule`, configuration de l'hôte intacte). Limite assumée : le refus *pile à 1 Go* n'a pas été atteint — le mécanisme est mesuré, la valeur est lue. |
| §5 | Visibilité `https://` des sites hébergés | **Conforme (ajouté le 26/12/2026)** | Le vhost d'un site client ne sert plus en clair : `*:80` renvoie `Redirect permanent / https://<fqdn>/` et `*:443` sert le répertoire publié. Certificat **par site** (SAN = nom du site) sous `/etc/sae/tenant-tls/<compte>/`, clé privée `0600` root, répertoire `0700` ; régénéré si le SAN ne couvre plus le nom. Vérifié par les tests unitaires du helper **et mesuré sur l'hôte de labo le 26/12/2026** (canari `9093/7019`, commit `b0ebd0c`) : `301` vers `https://…/`, HTTPS 200 avec `--cacert` du certificat du site, marqueur présent, clé privée `0600` root. Réserves : certificat auto-signé (pas d'autorité publique dans un labo sans domaine), pas de HSTS, pas de renouvellement automatique avant expiration (365 jours). |
| §4.7 | Quota d’espace client selon offre | **Conforme et démontré** | Le provisioning applique le quota de l'offre : `setquota -u <compte> <espace_mo × 1024> <espace_mo × 1024>` plus un fichier `.quota` (0600) pour l'audit, vérifié par `test_hosting_credentials.py`. Sur l'hôte de labo (canari du 26/12/2026), `repquota -u /` affiche 51200 blocs de 1 Kio en limite souple et stricte pour un hébergement à 50 Mo. Le quota est appliqué **par uid** : il ne plafonne pas la consommation cumulée d'un client. |
| §4.7 | Sauvegarde quotidienne, rétention 6 mois | **Livré et prouvé, sauf la durée et la supervision** | Constat d’audit initial : aucune preuve exécutable de planification, rétention, restauration ni monitoring. **Mis à jour le 26/12/2026** : planification relevée (`03:00:01` les 24, 25 et 26/12), rétention de 180 jours éprouvée sur instantanés synthétiques (181 purgé / 179 conservé), restauration du dump en isolat mesurée (13 tables, sentinelle, copie identique) et restitution de fichiers d’un client mesurée (empreintes du site identiques avant/après). Restent non prouvés : six mois réellement écoulés, copie hors site et signatures d’intégrité, supervision des échecs (§4.15.11). |
| §5 | Authentification et contrôle d’accès | **Présent, tests à maintenir** | Contrôleurs utilisent session/auth et protections admin; API security tests existent. Vérifier systématiquement chaque route, contrôles anti-IDOR, sessions, CSRF sur mutations et comptes inactifs. |
| §5 | HTTPS | **Réussi dans environnement rapporté, configuration à corriger** | DEP-07/08; certificat interne approuvé sur client de test, mais alias incorrects/CA:TRUE signalés. Le test HTTPS en ignorant la validation (`curl -k`) ne suffit jamais à prouver TLS valide. |
| §5 | Protection CSRF/CORS | **Bonne preuve rapportée** | DEP-09 rapporte 128/128 tests API et contrôles Playwright same-origin/cross-origin; mutations sans CSRF doivent rester testées. CORS restrictif ne remplace pas CSRF pour les cookies. |
| §9 | Qualité, robustesse et messages erreurs | **Partiel** | Plusieurs tests négatifs UI/API existent; le cas réel REG-01 démontre un trou de diagnostic, désormais amélioré dans le test versionné. Inspecter journaux PHP, exceptions et réponses d’échec avant acceptation. |

## 4. État des tests et portée réelle

### 4.1 Tests lancés pendant cet audit

- **18 tests CLI** réussis (`tests/cli/test_cli.py`), dont tests des panneaux CLI et validations de configuration.
- Compilation syntaxique Python réussie pour `sae_cli`, `sae_provision`, `sae_vm`, `tests`.
- `pytest` indisponible; aucune suite `tests/provisioning` ou `tests/vm` n’a donc été exécutée pendant cet audit.
- Pas de `php`, `mysql` ni lancement Playwright E2E local effectué dans cette passe d’audit; pas de test mutateur sur environnement partagé.

### 4.2 Preuves rapportées dans la matrice du projet

La matrice `MATRICE_EXECUTION.csv` contient notamment des résultats rapportés : DEP-01/02 (site/API), DEP-03 (8 tables, 9 offres actives dans `datamining_test`), DEP-04 (routes directes/rechargements), DEP-05 (PDF valide mais warnings TCPDF), DEP-06 (headers présents en double), DEP-07/08 (HTTPS mais réserves de certificat), DEP-09 (CORS et API tests). WEB-01 à WEB-10 incluent contrôles d’interface/navigation/recherche/contact. Lire chaque observation avec sa colonne méthode, date et limites.

Le suivi manuel précise aussi des anomalies déjà consignées : **CAT-12 échoué** (domaine mensuel au lieu d’annuel selon règle de recette), **CAT-11 non exécuté** (ressources serveurs `null`), **ORD-06 bloqué**, cas auth/dashboard/cart/commande encore en attente dans le rapport, puis des sous-suites automatiques exécutées ultérieurement selon des sorties communiquées. Les résultats ultérieurs ne remplacent pas automatiquement chaque cas manuel ni ne valident toute la matrice.

### 4.3 Tests simulés, isolés et réels : ne pas mélanger

| Type | Ce que cela prouve | Ce que cela ne prouve pas |
|---|---|---|
| Playwright avec routes API simulées | DOM, interactions, messages, états chargement/erreur sur réponse contrôlée. | API PHP réelle, base, sessions serveur, transaction, provisioning ou déploiement. |
| Test API/contrat avec fixture | Contrat de réponse et comportement isolé testé par l’outil. | Disponibilité/configuration du serveur en production ou navigation navigateur complète. |
| Test avec schéma DB temporaire | Persistance/contraintes du backend dans le schéma jetable explicitement créé. | Provisioning OS, emails réels, DNS externe, base de production. |
| E2E Playwright + frontend + API PHP + DB jetable | Parcours intégré dans l’environnement réellement lancé et après vérification des artefacts. | À lui seul : conformité de l’infrastructure finale, délivrabilité email/backup ou fonctionnement sur toutes VM. |
| Test manuel distant | Fonctionnement du comportement testé sur la machine, URL et date indiquées. | Tous les navigateurs, tous les comptes, tests non inclus ou état d’un commit ultérieur. |

**REG-01, REG-17 et REG-18 : terminés selon les sorties fournies.** REG-01 a couvert le navigateur réel, l’API PHP et un schéma MySQL jetable, jusqu’au dashboard et au téléchargement du PDF propriétaire; REG-17 a vérifié le nettoyage de campagne et la sentinelle; REG-18 a appliqué deux migrations sur un schéma legacy non vide en conservant client/commande/facture. Dates et commits testés non fournis. REG-19 est supprimé et ne doit pas être réintroduit.

## 5. Audit transversal du dépôt

### Application web

- Le front contient pages publiques, pages client et console admin; HTML/CSS/JS natif, scripts de pages, client API et routeur navigateur.
- Le backend sert désormais les vues principales par templates PHP via `PageController`; les ressources CSS/JS restent statiques et l’API REST JSON continue sous `/api/*`. La rewrite Apache correspondante doit être validée sur la VM déployée.
- L’existence d’une route n’est pas la preuve que l’interface réelle l’appelle; établir un tableau **route ↔ client API ↔ écran ↔ test** pour chaque cas d’usage.
- Garder les mentions de fonctions non réelles directement visibles dans l’interface et la documentation (paiement simulé, notification non envoyée, provisioning non physique).

### Base de données et migrations

- Le schéma principal est `projet/back/config/database.sql`, migrations sous `projet/back/migrations/` et `config/migrations/`.
- Les rapports recensent 8 tables observées dans le schéma de recette DEP-03, alors que les guides de schéma générés auparavant mentionnent 11 tables selon leur version/source : **réconcilier explicitement le nombre** avec la base effectivement déployée, les migrations appliquées et le commit testé.
- Vérifier idempotence et ordre des migrations, cohérence schema fresh vs schema legacy, FK/cascade, index, `DECIMAL` monétaire, unicité des numéros de facture, valeurs enums/statuts et intégrité des données seed.
- Exécuter les migrations uniquement sur schéma temporaire avant tout environnement partagé. Le runner REG-18 est prévu pour schéma legacy jetable; ne pas le lancer sur une base de production.

### Sécurité et administration

- Les routes d’administration et la validation des privilèges doivent être vérifiées au backend; cacher le menu front ne sécurise pas une API.
- Tester admin/non-admin/anonyme, CSRF absent/invalide, compte suspendu, ID d’un autre client, suppression avec relations, accès au PDF d’un tiers, paramètres SQL et erreurs inattendues.
- Les requêtes paramétrées des valeurs sont positives; revue ciblée nécessaire pour identifiants dynamiques dans le modèle générique, SQL direct des contrôleurs, contenus de notifications, HTML rendu et chemins de PDF.
- Réduire les en-têtes HTTP dupliqués (DEP-06) en choisissant une source de configuration; corriger certificats pour tous noms servis, chaîne/usage, renouvellement et configuration de confiance.

### Facturation / cohérence comptable

- Définir l’autorité du montant (offre DB, session panier, prix figé sur ligne commande), afin qu’une modification de prix entre panier/devis/commande ne puisse pas faire payer un prix client.
- Tester multi-quantité, TVA, arrondis, offre annuelle, annulation/avoir, statut paiement, facture PDF, numéro concurrent et réémission.
- La génération de numéro par `MAX + 1` peut entrer en collision lors de créations concurrentes sans contrainte/réessai; vérifier contrainte unique et traitement de concurrence.
- Clarifier si le CA s’appuie sur date d’émission ou date réelle d’encaissement, et comment les avoirs réduisent les indicateurs.

### Système / VM / déploiement

- `sae_provision`, `sae_vm`, scripts `run_*`, `deploy_front.sh` et le dossier cahier des charges forment un deuxième produit (outillage de déploiement) à tester séparément de l’application cliente.
- Tests unitaires de ces outils non lancés faute de pytest pendant cet audit. Les succès applicatifs ne valident pas l’installation VM, réseau, service Apache/DNS/mail, quotas, sauvegardes ou restauration.
- Documenter les variables/secrets hors dépôt, reprise après erreur, idempotence, permissions, journaux, rollback et procédure de restauration. Ne pas publier clés SSH, certificats privés ou secrets de DB.

## 6. Principaux écarts classés par priorité

### P0 — À régler avant de revendiquer un parcours complet

1. **Tracer l’exécution REG-01/17** : la réussite est rapportée et les assertions annoncées couvrent le parcours, le dashboard et le PDF. Ajouter la date et le commit testé au suivi; ne relancer que si une preuve reproductible ou une validation après nouveau déploiement est requise.
2. **Provisioning réel absent/partiel** : soit implémenter et démontrer les actions système requises en VM isolée, soit réduire clairement la portée et présenter la simulation comme telle. Éviter toute exécution shell non sécurisée issue d’entrées utilisateur.
3. **Backup quotidien/rétention 6 mois/accès client** : fournir implémentation, planification, rotation, vérification restauration et test client, ou déclarer non livré.
4. **Mail/boîtes/quota** : fournir provisionnement et limites vérifiables pour 5 Mo et 1 Go, ou documenter explicitement la simulation/absence et le risque de conformité.
5. **Facture + état paiement** : contrôler le PDF selon annexe A et corriger les warnings; vérifier que statuts et totaux concordent avec la commande.

### P1 — À terminer avant recette finale

6. Corriger et retester le tarif/période annuelle des domaines (CAT-12) et compléter caractéristiques des offres serveur (CAT-11 / ORD-06).
7. Vérifier troisième relance ⇒ suspension effective; envoi email réel ou message UI explicitement « journalisé, non envoyé ».
8. Compléter comportements admin demandés : suppression d’offre (ou décision documentée), suppression espace client, blocage/déblocage de site/boîte, avoir et notifications réellement délivrées ou clairement simulées.
9. Vérifier le contrôle d’accès de chaque route et les données d’un autre client; exécuter les suites de sécurité sur environnement jetable.
10. Corriger TLS/alias/certificat et doublons de headers; documenter la confiance du certificat sur poste évaluateur.
11. Établir matrice de couverture API/front/tests et consigner les tests FACT/ORD/AUTH/CART/REG réellement exécutés, sans convertir mocks en succès backend.

### P2 — Qualité documentaire et maintenabilité

12. Réconcilier 8 vs 11 tables et les migrations appliquées sur la base recette.
13. Mettre à jour docs d’architecture cible pour marquer chaque capacité « cible / livré / simulé / non livré »; les audits architecture existants sont utiles mais restent des fichiers non suivis au moment de cette passe (`git status` les indique `??`). Les intégrer seulement après validation de leur contenu et décision de versionnage.
14. Déplacer requêtes SQL hors de route closure et contrôleurs lourds vers accès métier dédiés; limiter colonnes dynamiques dans modèle générique.
15. Tester les outils VM/provisionnement avec dépendances installées, inclure résultat/versions; pytest n’est pas installé dans environnement d’audit.

## 7. Plan de recette recommandé (sans production)

### Phase A — Préparation sûre

1. Sur `sae-server`, confirmer le dépôt/branche/commit : `git status --short`, `git rev-parse --short HEAD`, `git log -1 --oneline`.
2. Vérifier la configuration dédiée de tests avant toute mutation. Ne pas reprendre les identifiants clients réels; ne pas pointer vers la base live.
3. Créer/laisser le runner créer un schéma temporaire identifié; conserver l’output et vérifier que cleanup et sentinelle sont conformes à la suite.
4. Ne pas lancer REG-19 (supprimé).

### Phase B — Socle technique et sécurité

1. Schéma frais + migrations legacy sur DB jetable; assertions nombre de tables, FK et seeds.
2. API contrat/sécurité : routes publiques, 401/403, CSRF, CORS, session, accès inter-clients, ID invalide, limites de payload.
3. PDF sous le compte de service : absence de warnings, PDF parsable, champs et sommes vérifiés.
4. TLS depuis une VM cliente non modifiée si possible; validation du nom et de la chaîne sans `-k`.

### Phase C — Parcours de bout en bout

1. Navigateur réel → inscription/connexion → catalogue réel → panier → devis → commande simulée → enregistrements DB de test → provisioning (marqué simulation ou réel) → facture/PDF → espace client.
2. Capturer réponse POST, contenu JSON, statut des entités en DB temporaire, alertes UI, erreurs console/réseau, logs PHP et existence/téléchargement PDF.
3. Test négatif commande refusée; panier conservé, aucune facture/commande partielle; recommencer et contrôler atomicité.
4. Vérifier comportement de navigation/rechargement et autorisation PDF d’un autre compte.

### Phase D — Facturation/admin/opérations

1. Échéance dépassée → relances 1, 2, 3 → suspension attendue; puis tenter 4e relance.
2. Avoir partiel/total et cohérence CA/impayés.
3. Admin: statut client, service, offres, suppression, audit log, notification (vérifier canal réel ou noter journal-only).
4. Provisioning et limites email/espace; sauvegarde par client (livrée le 26/12/2026 : réservation, accès en lecture, `rsync` quotidien, rétention 180 j), rétention réellement écoulée et restauration de test (ou consigner clairement non livré).
5. Exécuter les suites UI avec API simulée **en colonne distincte** des tests d’intégration avec PHP/DB temporaires.

## 8. Décisions à obtenir du professeur / maître d’ouvrage

1. **Décision reçue du professeur (courriel à Johan, 23 décembre 2026) :** dans un modèle MVC traditionnel, les vues/templates doivent être sur le serveur, donc dans le backend. Le dépôt a été ajusté pour rendre les pages par PHP; il reste à valider le routage sur Apache.
2. La cible `linserv-info-01/~user/R301/PROJET…` est-elle obligatoire alors que l’environnement de recette rapporté utilise `datamining.sae.fr` sur VMs ?
3. Les services mail, quotas, sauvegarde et provisioning système doivent-ils être réellement opérationnels pour la démonstration, ou une simulation explicitement documentée est-elle acceptée ? Le cahier place la passerelle de paiement, le registrar et le mailing externe hors périmètre, mais pas l’ensemble du provisioning interne/backup.
4. La suppression d’offre peut-elle être remplacée par une désactivation pour préserver l’historique ?
5. La conformité facture est-elle visuelle à l’identique de l’annexe ou fonctionnelle (champs, TVA, références, PDF) ?

## 9. Conclusion de conformité

Le projet démontre un travail important et une architecture cohérente avec un **PHP sans framework**, une API, une interface web, un catalogue, des outils admin et des tests variés. Les preuves déposées montrent également des validations concrètes de déploiement et de navigateur, mais certaines sont spécifiques à un environnement ou à des réponses simulées.

À la date de cet audit, l’affirmation la plus juste est : **« Le socle applicatif et plusieurs parcours sont présents; certaines parties sont validées, d’autres restent non exécutées ou simulées. Le cahier des charges n’est pas intégralement démontré, notamment pour l’E2E commande actuel, le provisioning système, les emails/boîtes, les quotas et les sauvegardes. »**

Ne pas annoncer que tous les critères d’acceptation sont satisfaits avant d’avoir clos les écarts P0 et obtenu les décisions d’interprétation ci-dessus. La preuve finale doit associer chaque critère à un commit, un environnement, un scénario, un résultat et une limite.

## 10. Références locales

- `cahier-des-charges/Cahier_des_charges_SAE_S3.01_DataMining.md` — référentiel fonctionnel, technique, critères d’acceptation et annexe facture.
- `projet/README.md`, `projet/DOC.md` — application et API.
- `projet/AUDIT_ARCHITECTURE_PHP.md`, `projet/AUDIT_ARCHITECTURE_FRONT.md` — analyses d’architecture à lire avec leur portée statique.
- `projet/CAS_UTILISATION_GARANTIS.md`, `projet/GUIDE_COMPLET_DES_PAGES.md`, `projet/PARCOURS_UTILISATEURS.md` — état des cas fonctionnels et réserves.
- `projet/SECURITE_CYBERSECURITE.md` — sécurité et limites de preuve.
- `projet/tests-manuels/MATRICE_EXECUTION.csv`, `PLAN_TESTS_MANUELS.md`, `SUIVI_CAMPAGNE_2026-12-11.md` — exécutions rapportées, dont REG-01/17/18 réussis; d’autres cas restent en attente.
- `projet/back/public/index.php`, `projet/back/app/Controllers/`, `Models/`, `Services/`, `Core/` — implémentation serveur.
- `projet/back/config/database.sql`, `projet/back/migrations/`, `projet/back/config/migrations/` — schéma et migrations.
- `projet/front/` — pages, vues et interactions navigateur.
- `tests/browser/`, `projet/back/tests/`, `tests/provisioning/`, `tests/vm/` — suites présentes; leur existence n’équivaut pas à une exécution réussie.
