# ARCHITECTURE.md — SAé S3.01 « Société de Data Mining »

> Architecture de référence du cahier des charges, à lire avec la séparation **cible / code livré / validation** ci-dessous. Le modèle C4 organise contexte → conteneurs → composants → code. Complète [`STACK.md`](./STACK.md).

> [!IMPORTANT]
> Plusieurs sections de ce document décrivent la cible prévue, pas l’état effectivement livré. La version actuelle sert des pages par templates PHP et des routes API JSON; la commande crée des états applicatifs et le mode système du provisionneur est explicitement gardé/limité aux ressources locales supportées. Ne pas présenter comme actifs tous les effets système décrits plus bas (DNS/Apache, boîtes, backup) sans preuve de recette correspondante. Pour les diagrammes as-built, matrices de couverture et limites de preuve, utiliser [`projet/tests-manuels/uml/README.md`](../../projet/tests-manuels/uml/README.md), [`MATRICE_TRACABILITE_CAHIER_DES_CHARGES.csv`](../../projet/tests-manuels/MATRICE_TRACABILITE_CAHIER_DES_CHARGES.csv) et [`HISTORIQUE_PROBLEMES_GIT.md`](../../projet/tests-manuels/HISTORIQUE_PROBLEMES_GIT.md).

---

## 1. Contexte système (C4 — Niveau 1)

Acteurs en interaction avec le système :

| Acteur | Rôle |
| --- | --- |
| **Client** | Commande des services, paie, consulte ses factures et sa sauvegarde. |
| **Administrateur** | Supervise, contrôle les comptes, gère les prix, émet des avoirs. |
| **Serveur de la société** | Héberge l'application MVC, les services et les données. |
| **Registre / prestataire mail** (hors périmètre) | Dépôt réel de noms de domaine et routage externe (simulés en interne). |

---

## 2. Conteneurs (C4 — Niveau 2)

```mermaid
graph TD
  subgraph ClientVM["Machine virtuelle — Client"]
    BROWSER[Navigateur Web\nhttps://]
    PMA[phpMyAdmin]
    MAIL[Client mail\nThunderbird]
    SFTP[Client SFTP/SSH]
  end
  subgraph ServerVM["Machine virtuelle — Serveur"]
    APP[Application MVC\nPHP/Apache]
    DNS[BIND9]
    DB[(SGBD\nMariaDB actuel)]
    MAILSRV[Postfix + Dovecot]
    BACKUP[(Espace backup\nrsync 6 mois)]
  end
  Client -->|HTTPS| APP
  Client -->|HTTPS| PMA
  Client -->|IMAP/POP3| MAILSRV
  Client -->|SSH/SFTP| ServerVM
  APP --> DB
  APP -->|provisioning| DNS
  APP -->|provisioning| MAILSRV
  APP -->|provisioning| BACKUP
```

- **VM Client** : poste de travail de l'utilisateur (navigateur, phpMyAdmin, Thunderbird,
  client SFTP). Représente la machine du client de la société.
- **VM Serveur** : héberge l'application web et les services visés (Apache, DNS, SGBD,
  mail, backup). Le backend présent utilise MariaDB via PDO ; PostgreSQL n'est pas
  configuré comme moteur alternatif dans le code actuel.

---

## 3. Composants de l'application (C4 — Niveau 3)

L'application MVC se décompose en modules :

| Composant | Responsabilité |
| --- | --- |
| **Routeur / Contrôleur** | Reçoit la requête HTTP, dispatch vers le contrôleur métier. |
| **Vues** | Rendu HTML (catalogue, espace client, admin, facture). |
| **Modèle** | Accès aux données (clients, commandes, factures, services). |
| **Auth** | Inscription, connexion, rôles `client` / `admin`. |
| **Provisionner / SystemProvisioningGateway** | Crée les lignes de service applicatives; mode système de labo facultatif, contrôlé et limité aux ressources supportées par le helper. Ne pas confondre avec le provisioning cible complet. |
| **FacturePdf / FactureNotification / contrôleurs facture** | Génèrent/servent des PDF et enregistrent les événements de notification; le journal local ne prouve pas une livraison e-mail. Les rappels et suspensions dépendent des actions et tests documentés. |
| **AdminModule** | Supervision, blocages, prix, avoirs, notifications. |
| **BackupManager** | Planifie et exécute les `rsync` quotidiens. |

---

## 4. Flux principal — passer une commande (cible pédagogique)

Le diagramme ci-dessous représente l’intention fonctionnelle du sujet. Ce n’est pas un journal d’exécution ni une affirmation que chaque étape appelle un service système réel. Le code à présenter est le diagramme séquence as-built `05-sequence-commande.png`; les suites ORD/REG et les captures de commande indiquent la portée réellement testée.

```mermaid
sequenceDiagram
  actor C as Client
  participant W as Site (MVC)
  participant P as ProvisioningService
  participant S as Serveur (Apache/DNS/SGBD/Mail)
  C->>W: Choisit offre + passe commande
  W->>W: Génère devis / facture (PDF)
  C->>W: Règle la commande (paiement simulé)
  W->>P: Déclenche le provisioning
  P->>S: Crée compte + espace hébergement
  P->>S: Crée compte SGBD (si demandé)
  P->>S: Ajoute domaine au DNS + vhost Apache
  P->>S: Crée les boîtes mail
  P->>S: Réserve l'espace backup (rsync)
  S-->>C: Services actifs (https://, SFTP, phpMyAdmin, mail)
```

---

## 5. Provisioning automatique — exigence cible, réalisation partielle/gardée

Le cahier des charges attend ces effets dès qu’une commande est **payée**. Dans le dépôt, le paiement est simulé; `Provisionner.php` enregistre d’abord les services applicatifs. Le mode système exige un opt-in explicite et un helper à privilèges limités; les types serveur, domaine et mailing sont refusés comme nécessitant un fournisseur non disponible. Les étapes ci-dessous sont donc la cible, et ne doivent pas être décrites comme toutes réalisées automatiquement :

1. création d'un **compte** + **espace d'hébergement** (login/mot de passe) ;
2. ajout d'un **compte SGBD** (si option demandée) ;
3. ajout du/des **noms de domaine** au DNS et configuration **Apache** associée ;
4. création des **boîtes mail** (`prenom.nom@webclient.fr`) ;
5. réservation de l'**espace de sauvegarde** (mis à jour chaque jour).

---

## 6. Modèle de déploiement — 2 VM VirtualBox

| VM | Rôle | RAM | vCPU | Disque | Réseau | SSH (localhost) |
| --- | --- | --- | --- | --- | --- | --- |
| `sae-server` | Serveur de la société | 2 Go | 2 | 20 Go | NAT + host-only (`vboxnet0`) | 127.0.0.1:2222 |
| `sae-client` | Poste client | 3 Go | 2 | 30 Go | NAT + host-only (`vboxnet0`) | 127.0.0.1:2232 |

Schéma réseau :

```text
 Hôte (étudiant)
   │  127.0.0.1:2222 ──SSH──▶ sae-server  (Apache/DNS/SGBD/Mail/Backup)
   │  127.0.0.1:2232 ──SSH──▶ sae-client  (Navigateur/Thunderbird/FileZilla)
   │
   └── host-only 192.168.56.0/24 (vboxnet0)
          ├── 192.168.56.10  sae-server
          └── 192.168.56.20  sae-client   ──HTTP/HTTPS──▶ 192.168.56.10
```

L'installation des VM est **automatisée** (aucune intervention) via
`preseed.cfg` pour le client, `preseed-server.cfg` et `setup-server.sh` pour le
serveur, ainsi que les scripts `install-vm.sh` / `config-vm.sh` (voir dossier
`../scripts/` et [`PRESEED_SERVER.md`](./PRESEED_SERVER.md)).

---

## 6.1 Extension réseau privée avec Tailscale

Lorsque les deux machines ne sont pas sur le même réseau local, ou lorsque les règles de l’IUT bloquent le trafic direct entre PC, un réseau privé Tailscale peut être ajouté par-dessus l’architecture VirtualBox.

Tailscale ne remplace pas le modèle MVC ni les services du serveur. Il fournit un transport chiffré entre :

- `sae-client` ;
- `sae-server` ;
- les postes d’administration autorisés.

Le guide opérationnel complet est disponible dans [`projet/TAILSCALE.md`](../../projet/TAILSCALE.md). Il décrit notamment MagicDNS, SSH/SFTP, Tailscale Serve pour HTTPS, MariaDB, BIND9, Postfix/Dovecot, rsync, les grants et le dépannage.

## 7. Modèle de données réellement livré

Le script `projet/back/config/database.sql` définit 13 tables dans l’état courant du dépôt (dont extensions admin, notifications, avoirs et détail de facture `facture_lignes`); les bases de recette déployées à des dates antérieures peuvent en avoir moins. Le schéma, clés, migrations, relations, limites transactionnelles et écarts sont détaillés dans [`BASE_DE_DONNEES.md`](./BASE_DE_DONNEES.md). Comparer la version de base au commit réellement déployé avant d’associer une recette au schéma courant.

```mermaid
erDiagram
  CLIENTS ||--o{ COMMANDES : "client_id"
  COMMANDES ||--o{ COMMANDE_LIGNES : "commande_id"
  CLIENTS ||--o{ SERVICES : "client_id"
  CLIENTS ||--o{ DOMAINES : "client_id"
  CLIENTS ||--o{ FACTURES : "client_id"
  FACTURES ||--o{ FACTURE_LIGNES : "facture_id"
```

| Table réelle | Contenu |
| --- | --- |
| `clients` | Comptes et coordonnées ; `mot_de_passe` est le champ de justificatif. Le SQL de démonstration y insère un hash bcrypt, mais le schéma ne force pas lui-même le hachage. |
| `offres` | Catalogue tarifaire, identifiants texte et caractéristiques d’offres. |
| `commandes` / `commande_lignes` | Commandes, totaux, quantités, prix et options. |
| `services` | Services provisionnés et ressources JSON. |
| `domaines` | Domaines, extension, état et échéance. |
| `factures` | Numéro, dates, montants, état, chemin PDF et compteur de relances. |
| `facture_lignes` | Détail facturé : service, quantité, prix unitaire, total, `periode` et `duree_mois` (domaine annuel / abonnement mensuel). |
| `avoirs` | Avoirs liés aux factures. |
| `client_notifications` | Notifications in-app (pas un transport e-mail). |
| `admin_audit_log` | Journal des actions d’administration. |
| `admin_campaign_controls` | Signalements/blocages locaux de campagnes (pas une passerelle mailing). |
| `pages_recherche` | Entrées de l’index de recherche du site. |

Le diagramme ne représente que les clés étrangères SQL déclarées. Les références aux offres et le lien `factures.commande_id` ne sont pas des FK. Le détail de facture est porté par `facture_lignes` (nom au pluriel, avec `periode` et `duree_mois`) ; les entités `ligne_facture`, `boite_mail`, `sgbd` et `backup` n’existent pas comme tables dans le schéma livré et relèvent de fonctionnalités de la cible ou de l’infrastructure.

---

## 8. Exigences non fonctionnelles (cible du sujet)

La liste ci-dessous vient du cahier des charges. Les résultats de recette montrent des niveaux de couverture différents; lire l’état mesuré dans la matrice plutôt que conclure que chaque cible est acquise.

- **Conformité** : architecture MVC stricte, aucun framework.
- **Automatisation** : provisioning & facturation sans action manuelle.
- **Disponibilité** : services actifs dès paiement ; backup quotidien.
- **Quotas** : 5 Mo/mail, 1 Go/boîte, espace client borné.
- **Sécurité** : SSH/SFTP, mots de passe par boîte, `https://`, suspension des impayés.

---

## 9. Décisions d'architecture

Les choix technologiques sont justifiés dans [`STACK.md`](./STACK.md) (ADR-001 à ADR-008). L'évaluation du choix MVC se trouve dans [`BENCHMARK_MVC.md`](benchmarks/BENCHMARK_MVC.md). Pour la réalisation actuelle, consulter aussi [`BASE_DE_DONNEES.md`](./BASE_DE_DONNEES.md) (schéma réellement livré) et [`CHOIX_BACKEND_PHP.md`](benchmarks/CHOIX_BACKEND_PHP.md) (PHP sans framework tiers, grille de décision et distinction avec un benchmark de performance).

---

## 10. Références

- [`STACK.md`](./STACK.md) — pile technologique et ADR.
- [`../scripts/install-vm.sh`](../scripts/install-vm.sh), [`../scripts/config-vm.sh`](../scripts/config-vm.sh), [`../scripts/preseed.cfg`](../scripts/preseed.cfg).
- [`PRESEED_SERVER.md`](./PRESEED_SERVER.md) — preseed serveur, services configurés et procédure de déploiement.
- Cahier des charges : [`../Cahier_des_charges_SAE_S3.01_DataMining.md`](../Cahier_des_charges_SAE_S3.01_DataMining.md).
