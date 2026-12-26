# Diagrammes UML de référence — SAÉ Société de Data Mining

> **Projet :** SAÉ (numéro actuel utilisé dans le rapport : S3.03) — Société de Data Mining<br>
> **Version de référence historique :** 11 décembre 2026; certaines vues de ce document décrivent l’état antérieur du dépôt et ne sont pas l’état de code courant.<br>
> **Périmètre :** document de conception historique à comparer au code actuel; les sources PlantUML as-built au format `.uml` sont dans [`projet/tests-manuels/uml/`](../../projet/tests-manuels/uml/).<br>
**Convention :** la vue « réalisé » décrit le dépôt observé ; toute fonction absente est explicitement marquée **cible / non implémentée**. Les blocs Mermaid sont rendus dans les visualiseurs compatibles Markdown. Mermaid fournit ici une notation dédiée pour les classes, séquences et états ; les vues de cas d’utilisation, d’objets, de communication, de packages, de composants et de déploiement sont représentées par des `flowchart` lisibles, pas par une notation UML formelle complète. Si le barème exige la notation UML stricte, les redessiner dans un outil UML avant remise.

## Important — écart entre cette conception historique et le dépôt courant

Le contenu détaillé ci-dessous a été écrit avant plusieurs changements de décembre 2026. Il contient des affirmations obsolètes (par exemple « pas de vues PHP », « pas d’inscription », « pas d’administration » et un contrat de panier `offerId`) qui ne décrivent plus le code du commit courant. Le code maintenant inclut des templates PHP côté serveur, une inscription, une console admin, un parcours panier/checkout, et le contrat d’ajout corrigé. Ne pas citer les tableaux et diagrammes historiques comme état livré sans les mettre à jour. Pour les figures as-built, utiliser les sources PlantUML `.uml` de [`projet/tests-manuels/uml/`](../../projet/tests-manuels/uml/) et la matrice de couverture. Générer les images avec Java et PlantUML, par exemple `java -jar plantuml.jar -tpng projet/tests-manuels/uml/*.uml`. Le contenu historique reste utile pour les intentions de conception, pas comme preuve de réalisation.

## Figures UML validées — exports PlantUML

Les onze images ci-dessous sont les PNG PlantUML régénérés sur les sources de la branche après correction des diagrammes 03, 06, 07 et 11. Elles sont prêtes à être réutilisées comme figures du rapport. Les vues présentent une synthèse as-built et leurs notes de réserve doivent rester avec les figures.

### Figure 1 — Contexte système

![Figure 1 — Contexte système DataMining](../../projet/tests-manuels/uml/png/01-contexte-systeme.png)

### Figure 2 — Déploiement logique de recette

![Figure 2 — Déploiement logique de recette](../../projet/tests-manuels/uml/png/02-deploiement.png)

### Figure 3 — Composants de l’application PHP

![Figure 3 — Composants de l’application PHP](../../projet/tests-manuels/uml/png/03-composants-mvc.png)

### Figure 4 — Cas d’utilisation

![Figure 4 — Cas d’utilisation](../../projet/tests-manuels/uml/png/04-cas-utilisation.png)

### Figure 5 — Séquence de commande

![Figure 5 — Séquence de commande](../../projet/tests-manuels/uml/png/05-sequence-commande.png)

### Figure 6 — Modèle de données et relations FK

![Figure 6 — Modèle de données et relations FK](../../projet/tests-manuels/uml/png/06-modele-donnees.png)

### Figure 7 — États métier indépendants

![Figure 7 — Cycles indépendants de commande, facture et service](../../projet/tests-manuels/uml/png/07-etats-metier.png)

### Figure 8 — Activité du parcours de commande

![Figure 8 — Activité du parcours de commande](../../projet/tests-manuels/uml/png/08-activite-commande.png)

### Figure 9 — Extensions du schéma

![Figure 9 — Extensions du schéma par migrations](../../projet/tests-manuels/uml/png/09-extensions-schema.png)

### Figure 10 — Classes métier

![Figure 10 — Classes métier](../../projet/tests-manuels/uml/png/10-classes-domaine.png)

### Figure 11 — Packages applicatifs

![Figure 11 — Packages applicatifs](../../projet/tests-manuels/uml/png/11-packages.png)

> Avant le rendu final, vérifier que le schéma et les statuts correspondent au commit réellement présenté. Les fichiers sources `.uml` sont conservés dans `projet/tests-manuels/uml/`; les PNG sont leurs exports validés fournis après génération locale avec PlantUML.

## Comment utiliser ce document

Ce document rassemble les diagrammes UML de base qu’on peut raisonnablement demander pour ce projet : **cas d’utilisation, classes, objets, séquences, activité, états/transitions, communication, packages, composants et déploiement**. Il propose d’abord les vues les plus utiles pour un rendu académique, puis les vues d’architecture.

- Les diagrammes décrivent le **code actuellement présent**, sauf lorsqu’une légende dit explicitement « cible ».
- Le schéma relationnel réel (tables, clés et contraintes) est déjà maintenu dans [`BASE_DE_DONNEES.md`](./BASE_DE_DONNEES.md). Un diagramme de classes UML est une vue des objets/données ; il ne remplace pas ce diagramme ERD/SQL.
- L’architecture conteneurisée Docker/Podman est une **proposition non déployée** décrite dans [`OPTIMISATION_INFRASTRUCTURE.md`](benchmarks/OPTIMISATION_INFRASTRUCTURE.md). Le diagramme de déploiement principal ci-dessous montre la topologie pédagogique Debian/Apache/PHP/MariaDB.
- Les scénarios d’administration, d’inscription, de paiement réel, de suppression de compte et de provisioning système ne sont pas déclarés comme livrés par ces diagrammes.
- Pour le détail des cas réellement exposés par l’interface, des capacités API seules, des scénarios et des parcours, voir [`CAS_UTILISATION_GARANTIS.md`](../../projet/CAS_UTILISATION_GARANTIS.md), [`SCENARIOS_UTILISATEURS.md`](../../projet/SCENARIOS_UTILISATEURS.md) et [`PARCOURS_UTILISATEURS.md`](../../projet/PARCOURS_UTILISATEURS.md). Ces documents indiquent également l’état des tests connus.

### Périmètre : implémenté vs cible

| Fonction | État confirmé dans le code |
| --- | --- |
| Front HTML/CSS/JavaScript et appels API same-origin `/api/*` | Présent |
| Catalogue, recherche, vérification de domaine, connexion/session | Routes présentes |
| Panier authentifié et commandes | Routes backend présentes seulement, sans parcours relié dans les pages du front; ajout incohérent entre le wrapper JS (`offerId`) et le contrôleur (`offreId`), cas panier/commande non exécutés |
| Factures en base et génération/lecture de PDF si TCPDF est disponible | Présent |
| Création réelle de comptes système, boîtes mail, bases clients, DNS ou vhosts depuis une commande | **Non livré** : `Provisionner.php` simule les commandes ; l’appel shell est commenté |
| Création de compte client, modification de profil, récupération de mot de passe | Pas de route backend repérée |
| Paiement par carte / prestataire de paiement | **Non livré** : état payé simulé |
| Interface/role d’administration, gestion des comptes et offres par administrateur | Pas de rôle/table/contrôleur admin dans l’API actuelle |
| Portail de droits RGPD (export, correction, effacement) | Pas de parcours applicatif repéré |

---

## 1. Cas d’utilisation (vue fonctionnelle)

Le diagramme sépare les actions réellement proposées dans l’interface des routes déclarées uniquement côté API. Les liens pointillés désignent des capacités backend non reliées à un parcours utilisateur du front; les fonctions administrateur et d’inscription ne sont pas dessinées comme acquises.

```mermaid
flowchart LR
    Visitor([Visiteur])
    Customer([Client connecté])
    ApiCaller([Consommateur direct de l'API])

    subgraph System["Site et API DataMining — version actuelle"]
      UC1([Consulter les offres])
      UC2([Rechercher une page])
      UC3([Vérifier la disponibilité locale d'un domaine])
      UC4([Se connecter à un compte existant])
      UC5([Consulter tableau de bord, services et factures])
      UC6([Gérer le panier — API seulement, ajout incohérent])
      UC7([Créer une commande — API seulement, paiement simulé])
      UC8([Consulter les commandes — API seulement])
      UC9([Demander le PDF d'une facture — dépend de TCPDF])
      UC10([Se déconnecter])
    end

    Visitor --> UC1
    Visitor --> UC2
    Visitor --> UC3
    Visitor --> UC4
    Customer --> UC1
    Customer --> UC2
    Customer --> UC3
    Customer --> UC5
    Customer --> UC9
    Customer --> UC10
    ApiCaller -.-> UC6
    ApiCaller -.-> UC7
    ApiCaller -.-> UC8
```

La vérification d’un domaine compare le nom demandé à la table locale `domaines` ; elle ne consulte pas de registre externe.

### Cas hors périmètre livré

À présenter comme **évolutions**, pas comme fonctions disponibles : créer un compte, modifier ses coordonnées, réinitialiser un mot de passe, gérer comptes/offres en administrateur, paiement réel, supprimer/anonymiser/exporter son compte, créer réellement une boîte mail ou un espace d’hébergement.

---

## 2. Diagramme de classes du domaine et des données

Cette vue reprend les tables réelles et leurs champs principaux (13 tables, dont `facture_lignes` pour le détail de facture). Elle montre en trait plein les relations de clé étrangère déclarées en SQL. Les références vers les offres et la commande d’une facture sont seulement des identifiants stockés : elles ne sont pas contraintes par une FK dans le DDL actuel.

```mermaid
classDiagram
    class Client {
      +id: int
      +nom: string
      +email: string
      +mot_de_passe: string
      +telephone: string
      +adresse: text
      +est_actif: boolean
      +created_at: datetime
    }
    class Offre {
      +id: string
      +type: enum
      +nom: string
      +description: text
      +prix_ht: decimal
      +periode: enum
      +espace_mo: int
      +courriels: int
      +bases: int
      +cpus: int
      +ram_go: int
      +stockage_go: int
      +featured: boolean
      +actif: boolean
    }
    class Commande {
      +id: int
      +client_id: int
      +total_ht: decimal
      +total_ttc: decimal
      +statut: enum
      +reference: string
      +created_at: datetime
    }
    class CommandeLigne {
      +id: int
      +commande_id: int
      +offre_id: string
      +qte: int
      +prix_ht: decimal
      +options: text
    }
    class Service {
      +id: int
      +client_id: int
      +offre_id: string
      +nom: string
      +ressource: json
      +statut: enum
      +renouvellement: date
      +created_at: datetime
    }
    class Domaine {
      +id: int
      +client_id: int
      +nom: string
      +extension: string
      +statut: enum
      +renouvellement: date
      +created_at: datetime
    }
    class Facture {
      +id: int
      +commande_id: int
      +client_id: int
      +numero: string
      +montant_ht: decimal
      +montant_ttc: decimal
      +type: enum
      +statut: enum
      +date_emission: date
      +echeance: date
      +rappel_count: int
      +pdf_path: string
      +created_at: datetime
    }
    class FactureLigne {
      +id: int
      +facture_id: int
      +offre_id: string
      +description: string
      +qte: int
      +prix_unitaire_ht: decimal
      +total_ht: decimal
      +periode: enum
      +duree_mois: int
      +options: text
      +created_at: datetime
    }
    class PageRecherche {
      +id: int
      +label: string
      +keywords: text
      +href: string
      +actif: boolean
    }

    Client "1" --> "0..*" Commande : client_id FK CASCADE
    Commande "1" --> "0..*" CommandeLigne : commande_id FK CASCADE
    Client "1" --> "0..*" Service : client_id FK CASCADE
    Client "1" --> "0..*" Domaine : client_id FK CASCADE
    Client "1" --> "0..*" Facture : client_id FK CASCADE
    Facture "1" --> "0..*" FactureLigne : facture_id FK CASCADE
    CommandeLigne ..> Offre : offre_id — référence sans FK
    Service ..> Offre : offre_id — référence sans FK
    Facture ..> Commande : commande_id nullable, sans FK
```

**Contraintes SQL :** les clés primaires sont `offres.id` (texte) et `id` pour les autres tables. Les unicités déclarées portent sur `clients.email`, `commandes.reference`, `(domaines.nom, domaines.extension)`, `factures.numero` et `pages_recherche.label`. Les associations en trait plein sont des FK avec `ON DELETE CASCADE` ; `factures.commande_id` est nullable. `commande_lignes.offre_id`, `services.offre_id` et `facture_lignes.offre_id` n’ont pas de FK. `facture_lignes.duree_mois` vaut 1 pour un abonnement mensuel et 12 pour la réservation annuelle d’un domaine.

**Limites à retenir :** il n’existe pas de table `administrateurs`, `rôles`, `paiements`, `boîtes_mail` ou `sauvegardes` dans le schéma livré ; le détail de facture existe sous le nom `facture_lignes` (une ligne par service et par période). Le champ `mot_de_passe` est une chaîne de stockage ; le DDL ne garantit pas à lui seul qu’elle est toujours hachée. Voir l’analyse complète du DDL dans [`BASE_DE_DONNEES.md`](./BASE_DE_DONNEES.md).

---

## 3. Diagramme d’objets (instantané synthétique)

Exemple fictif destiné à montrer des instances et liens. Les valeurs ci-dessous sont inventées et n’appartiennent pas à un utilisateur réel.

```mermaid
flowchart LR
    C["c1 : Client<br/>id = 9001<br/>nom = Utilisateur de test<br/>email = test@example.invalid"]
    O["o1 : Commande<br/>id = 7001<br/>client_id = 9001<br/>statut = provisionnee"]
    L["l1 : CommandeLigne<br/>id = 8001<br/>commande_id = 7001<br/>offre_id = hw-s<br/>qte = 1"]
    S["s1 : Service<br/>id = 6001<br/>client_id = 9001<br/>offre_id = hw-s<br/>statut = actif"]
    F["f1 : Facture<br/>id = 5001<br/>client_id = 9001<br/>commande_id = 7001<br/>statut = payee"]

    C -->|client_id| O
    O -->|commande_id| L
    C -->|client_id| S
    C -->|client_id| F
    O -.->|id référencé sans FK| F
```

---

## 4. Séquence — connexion et session

Le front demande d’abord un jeton CSRF, puis envoie l’e-mail et le mot de passe par POST. Le mot de passe ne doit pas être journalisé. La note souligne un détail à corriger : le code place actuellement le tableau client complet (qui vient de `SELECT *`) dans la session, y compris le hash du mot de passe.

```mermaid
sequenceDiagram
    actor Client
    participant Front as Front HTML/JS
    participant API as API PHP
    participant Session as Session PHP
    participant Limiteur as Rate limiter
    participant DB as MariaDB

    Client->>Front: Saisit e-mail et mot de passe
    Front->>API: GET /api/csrf
    API->>Session: Démarre session, crée csrf_token si absent
    API-->>Front: Cookie session + csrfToken
    Front->>API: POST /api/auth/login + X-CSRF-Token
    API->>Session: Vérifie le jeton CSRF
    API->>Limiteur: rateLimit(hash de login:e-mail)
    Limiteur-->>API: Autorisé ou HTTP 429
    API->>DB: SELECT client par e-mail
    DB-->>API: Ligne client ou aucune ligne
    API->>API: password_verify(mot de passe, hash)
    alt Identifiants invalides
      API-->>Front: HTTP 401, message générique
    else Connexion valide
      API->>Session: session_regenerate_id(true)
      API->>Session: Enregistre actuellement le tableau client complet
      API->>Limiteur: Réinitialise le compteur
      API-->>Front: Client filtré (hash absent de la réponse)
    end
    Front-->>Client: Ouvre l'espace client
```

**À améliorer :** en session, conserver uniquement l’identifiant client et les informations minimales requises. Régler les durées serveur, expirer explicitement le cookie au logout, et vérifier `Secure` derrière TLS/reverse proxy.

---

## 5. Séquence — panier, commande et provisionnement simulé

```mermaid
sequenceDiagram
    actor Client
    participant Front as Front /api.js
    participant API as Router et OrderController
    participant Session as Session panier
    participant Commande as Modèle Commande
    participant Offre as Modèle Offre
    participant Service as Modèle Service
    participant Facture as Modèle Facture
    participant DB as MariaDB
    participant Provisionner
    participant PDF as FacturePdf
    participant FS as INVOICE_DIR

    Client->>Front: Ajoute une offre au panier
    Front->>API: POST /api/cart + CSRF
    API->>Session: Sauvegarde panier en session
    Client->>Front: Confirme la commande
    Front->>API: POST /api/orders + session + CSRF
    API->>Session: Vérifie authentification, CSRF et panier non vide
    API->>Commande: createWithLignes()
    Commande->>DB: BEGIN; INSERT commande + lignes
    DB-->>Commande: COMMIT
    Commande-->>API: Commande initiale en_attente
    API->>Commande: UPDATE statut = payee (paiement simulé)
    loop Chaque ligne de commande
      API->>Provisionner: provisionnerLigne()
      Provisionner->>Offre: find(offre_id)
      Offre->>DB: SELECT offre
      DB-->>Offre: Offre trouvée
      Provisionner->>Service: create(service)
      Service->>DB: INSERT service
      Note over Provisionner: Les commandes système sont commentées ; aucun shell réel
    end
    Provisionner->>Commande: UPDATE commande = provisionnee
    Commande->>DB: UPDATE statut
    API->>Facture: createFromCommande()
    Facture->>DB: INSERT facture en_attente
    alt TCPDF disponible et génération réussie
      API->>PDF: Génère facture avec nom, e-mail et montants
      PDF->>FS: Écrit fichier PDF
      API->>Facture: UPDATE pdf_path et statut payee
      Facture->>DB: UPDATE facture
    else TCPDF absent ou génération en erreur
      API->>Facture: Conserve la facture sans PDF (statut initial en_attente)
    end
    API->>Session: Vide le panier
    API-->>Front: JSON commande, services, facture
    Front-->>Client: Affiche la confirmation
```

### Limite transactionnelle

La transaction SQL couvre la création de la commande et de ses lignes dans `Commande::createWithLignes()`. Le passage à `payee`, l’écriture des services, l’état `provisionnee`, la création de facture et le PDF sont des étapes séparées ; le parcours complet n’est donc pas atomique. La réponse JSON peut aussi contenir l’objet commande relu avant les mises à jour de statut. Le paiement est simulé et aucune donnée de carte n’est demandée.

---

## 6. Séquence — accès à une facture PDF

```mermaid
sequenceDiagram
    actor Client
    participant Front
    participant API as InvoiceController
    participant DB as MariaDB / modèles
    participant PDF as FacturePdf
    participant FS as INVOICE_DIR

    Client->>Front: Demande le PDF d'une facture
    Front->>API: GET /api/invoices/{id}/pdf + cookie session
    API->>API: Vérifie le client connecté
    API->>DB: Charge facture et client
    DB-->>API: Facture, client ou données absentes
    API->>API: Vérifie facture.client_id = client.id
    alt Facture non autorisée / introuvable
      API-->>Front: HTTP 404 générique
    else PDF absent
      API->>PDF: Génère facture avec données client
      PDF->>FS: Écrit sous INVOICE_DIR
      API->>DB: Enregistre pdf_path
    end
    API->>FS: Vérifie realpath sous INVOICE_DIR
    API-->>Front: application/pdf
    Front-->>Client: Affiche ou télécharge le document
```

---

## 7. Activité — parcours de commande

Le flux d’activité décrit les décisions prises par le code et les sorties de son chemin PDF facultatif.

```mermaid
flowchart TD
    A([Début]) --> B[POST /api/orders]
    B --> C{Session client valide ?}
    C -- Non --> E401[Réponse 401]
    C -- Oui --> D{Jeton CSRF valide ?}
    D -- Non --> E403[Réponse 403]
    D -- Oui --> E{Panier vide ?}
    E -- Oui --> E400[Réponse 400]
    E -- Non --> F[BEGIN transaction]
    F --> G[Créer commande et lignes]
    G --> H{Écriture SQL réussie ?}
    H -- Non --> I[ROLLBACK puis erreur]
    H -- Oui --> J[COMMIT commande + lignes]
    J --> K[Marquer payée — simulation]
    K --> L[Créer services en base, sans commandes système]
    L --> M[Marquer commande provisionnée]
    M --> N[Créer facture en_attente]
    N --> O{TCPDF disponible ?}
    O -- Oui --> P[Générer PDF et enregistrer chemin]
    P --> Q[Mettre à jour facture payée]
    O -- Non / erreur --> R[Conserver facture sans PDF]
    Q --> S[Vider panier]
    R --> S
    S --> T[Réponse JSON]
    T --> U([Fin])
```

Si une erreur survient après le `COMMIT` de commande, le rollback initial ne peut pas annuler les étapes déjà réalisées. Le comportement d’échec partiel doit être testé et éventuellement traité par compensation/workflow transactionnel.

---

## 8. Machines à états

### 8.1 Commande

```mermaid
stateDiagram-v2
    [*] --> EnAttente : createWithLignes()
    EnAttente --> Payee : statut mis à jour, paiement simulé
    Payee --> Provisionnee : services enregistrés, état mis à jour
    Provisionnee --> [*]
```

Le DDL autorise aussi l’état `annulee`, mais aucune transition/API d’annulation n’a été repérée. Le changement `en_attente → payee` ne constitue pas une preuve d’encaissement : le code simule le paiement.

### 8.2 Facture

```mermaid
stateDiagram-v2
    [*] --> EnAttente : createFromCommande()
    EnAttente --> Payee : PDF généré et update réussi
    EnAttente --> EnAttente : erreur TCPDF, catch sans PDF
    Payee --> [*]
```

`impayee` existe dans l’ENUM SQL, mais aucun parcours qui place la facture dans cet état n’a été repéré. L’état `payee` actuel est affecté après la génération du PDF, alors que le paiement de la commande est simulé ailleurs ; cette sémantique mérite d’être clarifiée.

---

## 9. Communication — objets du parcours commande

Cette vue de communication complète la séquence en mettant l’accent sur les objets en relation. Les numéros expriment l’ordre du scénario principal.

```mermaid
flowchart LR
    C["1 : Client"]
    F["2 : Front statique"]
    A["3 : API / OrderController"]
    S["4 : Session"]
    M["5 : Modèle Commande / PDO"]
    P["6 : Provisionner"]
    I["7 : Modèle Facture"]
    D["8 : FacturePdf"]

    C -->|1.1 confirmer panier| F
    F -->|1.2 POST /api/orders + CSRF| A
    A -->|1.3 vérifier client, CSRF, panier| S
    A -->|1.4 créer commande + lignes transaction| M
    A -->|1.5 statut payee simulé| M
    A -->|1.6 provisionner chaque ligne| P
    P -->|1.7 créer un service en base| M
    A -->|1.8 créer facture| I
    A -->|1.9 générer PDF si TCPDF présent| D
    D -->|1.10 écrire PDF privé| I
    A -->|1.11 vider panier + réponse JSON| S
    A -->|1.12 réponse commande/services/facture| F
```

---

## 10. Packages (organisation du code)

```mermaid
flowchart LR
    subgraph Front["projet/front — fichiers statiques"]
      Pages["Pages HTML"]
      Assets["assets/css + assets/js"]
      ApiClient["assets/js/api.js"]
      Pages --> Assets
      Assets --> ApiClient
    end

    subgraph Backend["projet/back — PHP sans framework"]
      subgraph Public["public/"]
        Index["index.php — déclaration des routes"]
        Htaccess[".htaccess — réécriture Apache"]
      end
      subgraph Core["app/Core/"]
        Router[Router]
        Request[Request]
        Response[Response]
        BaseController[Controller]
        BaseModel[Model]
        Auth[Auth]
        Security[Security]
        Database[Database]
        View[View — présente, non appelée dans l'API observée]
      end
      subgraph Controllers["app/Controllers/"]
        AuthC[AuthController]
        CartC[CartController]
        OfferC[OfferController]
        OrderC[OrderController]
        DashboardC[DashboardController]
        ServiceC[ServiceController]
        InvoiceC[InvoiceController]
      end
      subgraph Models["app/Models/"]
        ClientM[Client]
        OfferM[Offre]
        CommandeM[Commande]
        ServiceM[Service]
        DomaineM[Domaine]
        FactureM[Facture]
      end
      subgraph Services["app/Services/"]
        Provisionner[Provisionner — simulation]
        FacturePdf[FacturePdf — TCPDF optionnel]
      end
      subgraph Config["config/"]
        ConfigPhp[config.php]
        DDL[database.sql]
      end
      Tests["tests/ — Security, Integration, API contract"]
    end

    ApiClient -->|HTTP JSON| Index
    Index --> Router
    Router --> Controllers
    Controllers --> Core
    Controllers --> Models
    Controllers --> Services
    Models --> Database
    Database --> DDL
    ConfigPhp --> Core
    Tests -. vérifient .-> Backend
```

---

## 11. Composants logiques

```mermaid
flowchart LR
    Browser["Navigateur"] -->|HTTPS same-origin| Web["Apache : front statique"]
    Web -->|/api/*| Entry["PHP front controller : public/index.php"]

    subgraph API["Composants backend PHP"]
      Entry --> Routing["Router + Request + Response"]
      Routing --> AuthSec["Auth + Security : session, CSRF, validation"]
      Routing --> Ctrls["Contrôleurs métier"]
      Ctrls --> Models["Modèles PDO"]
      Ctrls --> Services["Services métier"]
      Services --> PDF["FacturePdf / TCPDF facultatif"]
      Services --> Provision["Provisionner — écrit l'état en DB"]
    end

    Models -->|PDO MySQL| DB[(MariaDB)]
    PDF -->|fichiers PDF privés| Files[(INVOICE_DIR)]
    AuthSec -->|session + limiteur| Private[(Stockage privé)]
    Provision -.->|non exécuté : appels shell commentés| Host["Services système BIND / mail / comptes"]
```

La séparation `Services` / `Host` dans ce diagramme est volontaire : la base et la couche logicielle existent, mais le code de provisioning réel n’est pas activé. Aucun service de paiement externe ou d’analyse d’audience n’est représenté, car aucun appel correspondant n’a été repéré.

---

## 12. Déploiement documenté (VM de TP)

```mermaid
flowchart TB
    subgraph ClientVM["VM sae-client — poste navigateur, 2 vCPU / 3 Go / 30 Go"]
      Browser["Navigateur"]
      MailClient["Thunderbird, si utilisé"]
      Sftp["Client SSH/SFTP"]
    end

    subgraph ServerVM["VM sae-server — Debian 12, 2 vCPU / 2 Go / 20 Go"]
      subgraph ApachePHP["Apache 2.4 + PHP — TLS / front / API"]
        Static["DocumentRoot : /var/www/sae/front"]
        Alias["Alias /api → back/public"]
        Pma["phpMyAdmin — outil d'administration web"]
      end
      DB[(MariaDB / datamining)]
      BIND["BIND9 — service système installé"]
      MailSrv["Postfix + Dovecot — si configurés/utilisés"]
      Invoice[(storage/invoices — PDF)]
      Backups[(backups rsync + dump SQL, ~180 jours)]
      Logs[(journaux Apache/PHP/backup)]
    end

    Browser -->|HTTPS| Static
    Browser -->|HTTPS, accès limité| Pma
    Browser -->|HTTPS /api/*| Alias
    Alias -->|PHP / PDO| DB
    Alias --> Invoice
    Alias --> Logs
    DB -->|mariadb-dump| Backups
    Invoice -->|rsync quotidien| Backups
    Sftp -->|SSH/SFTP, accès restreint| ServerVM
    MailClient -. IMAP/SMTP si activés .-> MailSrv
    Alias -. provisionnement réel non activé .-> BIND
```

Il s’agit de la topologie documentée dans `ARCHITECTURE.md` et `setup-server.sh`, pas d’une mesure d’un serveur actuellement actif. Le serveur de TP utilise un certificat auto-signé dans la configuration d’installation. Les règles réseau, accès phpMyAdmin, TLS, état des services et versions en production doivent être vérifiés sur la VM utilisée.

### Déploiement conteneurisé (alternative proposée)

Le diagramme de déploiement cible avec un seul hôte, un point d’entrée statique et une API en conteneur est conservé dans [`OPTIMISATION_INFRASTRUCTURE.md`](benchmarks/OPTIMISATION_INFRASTRUCTURE.md). Il n’est pas répété ici et n’a pas été implémenté.

---

## 13. Liste pratique pour un rendu

Pour une présentation courte de cette SAÉ, le jeu minimal le plus pertinent est :

1. **Cas d’utilisation** — périmètre fonctionnel et acteurs ;
2. **Classes** — entités et associations, en distinguant FK et références sans FK ;
3. **Séquence** — connexion et/ou passage de commande ;
4. **Activité** — branchements et erreurs du flux de commande ;
5. **États** — cycle commande/facture ;
6. **Composants** — frontière front/API/DB/stockage ;
7. **Déploiement** — VM cliente et serveur (ou proposition conteneurisée si elle est demandée).

Les diagrammes d’objet et de communication sont des compléments utiles. Les diagrammes UML de timing, de structure composite, de vue d’interaction et de profil ne sont pas prioritaires pour le code actuel : aucune contrainte temps réel, architecture interne complexe ou profil UML spécifique n’est définie. Ils peuvent être ajoutés si le sujet les demande explicitement.

### Références internes

- [`ARCHITECTURE.md`](./ARCHITECTURE.md) — contexte, VM et composants, avec certaines vues de cible à distinguer du code livré.
- [`BASE_DE_DONNEES.md`](./BASE_DE_DONNEES.md) — ERD et description complète du schéma réel.
- [`BENCHMARK_MVC.md`](benchmarks/BENCHMARK_MVC.md) — comparaison qualitative des scénarios d’architecture ; pas une mesure de charge.
- [`../projet/RGPD_DONNEES_PERSONNELLES.md`](../../projet/RGPD_DONNEES_PERSONNELLES.md) — inventaire et recommandations RGPD.
- [`../../projet/back/public/index.php`](../../projet/back/public/index.php) — routes réellement déclarées.
- [`../../projet/back/app/Controllers/OrderController.php`](../../projet/back/app/Controllers/OrderController.php) — création de commande.
- [`../../projet/back/app/Services/Provisionner.php`](../../projet/back/app/Services/Provisionner.php) — provisioning simulé.
