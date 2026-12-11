# ARCHITECTURE.md — SAé S3.01 « Société de Data Mining »

> Description de l'**architecture du système** selon les pratiques des grands bureaux
> informatiques (modèle **C4** : contexte → conteneurs → composants → code, décisions
> traçables, diagrammes de séquence). Complète [`STACK.md`](./STACK.md).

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
    DB[(SGBD\nMariaDB/PostgreSQL)]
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
- **VM Serveur** : héberge l'application MVC + tous les services (Apache, DNS, SGBD,
  mail, backup).

---

## 3. Composants de l'application (C4 — Niveau 3)

L'application MVC se décompose en modules :

| Composant | Responsabilité |
| --- | --- |
| **Routeur / Contrôleur** | Reçoit la requête HTTP, dispatch vers le contrôleur métier. |
| **Vues** | Rendu HTML (catalogue, espace client, admin, facture). |
| **Modèle** | Accès aux données (clients, commandes, factures, services). |
| **Auth** | Inscription, connexion, rôles `client` / `admin`. |
| **ProvisioningService** | Crée compte, espace, SGBD, Apache, DNS, boîtes, backup à la commande payée. |
| **BillingService** | Génère les factures PDF, suit les paiements, relance, suspend. |
| **AdminModule** | Supervision, blocages, prix, avoirs, notifications. |
| **BackupManager** | Planifie et exécute les `rsync` quotidiens. |

---

## 4. Flux principal — passer une commande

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

## 5. Provisioning automatique

Dès qu'une commande est **payée**, le `ProvisioningService` exécute (sans action
manuelle) :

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

## 7. Modèle de données (principales entités)

```mermaid
erDiagram
  CLIENT ||--o{ COMMANDE : passe
  COMMANDE ||--o{ LIGNE : contient
  LIGNE }o--|| SERVICE : reference
  CLIENT ||--o{ FACTURE : recoit
  FACTURE ||--o{ LIGNE_FACTURE : detaille
  CLIENT ||--o{ BOITE_MAIL : possede
  CLIENT ||--o{ DOMAINE : declare
  SERVICE ||--o{ SGBD : optionne
```

| Table | Contenu |
| --- | --- |
| `client` | identité, login/mot de passe, statut (actif/bloqué/rouge). |
| `commande` / `ligne` | panier, services souscrits, montants. |
| `facture` / `ligne_facture` | référence, dates, HT, TVA 20 %, TTC, statut paiement. |
| `service` / `sgbd` / `domaine` / `boite_mail` | catalogue et instances provisionnées. |
| `backup` | historique des sauvegardes (rétention 6 mois). |

---

## 8. Exigences non fonctionnelles

- **Conformité** : architecture MVC stricte, aucun framework.
- **Automatisation** : provisioning & facturation sans action manuelle.
- **Disponibilité** : services actifs dès paiement ; backup quotidien.
- **Quotas** : 5 Mo/mail, 1 Go/boîte, espace client borné.
- **Sécurité** : SSH/SFTP, mots de passe par boîte, `https://`, suspension des impayés.

---

## 9. Décisions d'architecture

Les choix technologiques sont justifiés dans [`STACK.md`](./STACK.md) (ADR-001 à ADR-008).

---

## 10. Références

- [`STACK.md`](./STACK.md) — pile technologique et ADR.
- [`../scripts/install-vm.sh`](../scripts/install-vm.sh), [`../scripts/config-vm.sh`](../scripts/config-vm.sh), [`../scripts/preseed.cfg`](../scripts/preseed.cfg).
- [`PRESEED_SERVER.md`](./PRESEED_SERVER.md) — preseed serveur, services configurés et procédure de déploiement.
- Cahier des charges : [`../Cahier_des_charges_SAE_S3.01_DataMining.md`](../Cahier_des_charges_SAE_S3.01_DataMining.md).
