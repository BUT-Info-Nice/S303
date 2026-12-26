# DOC.md — Documentation de l'API

**Projet :** Société de Data Mining (SAE S3.01, IUT de Nice, 2026-2027)
**Back-end :** PHP MVC maison (sans framework) — `back/`
**Point d'entrée :** `back/public/index.php` — pages MVC via `/api/pages/{page}`; API JSON sous **`/api`**
**Format :** HTML rendu côté serveur pour les pages; JSON UTF-8 pour l’API REST
**Authentification :** cookie de session (httpOnly) + **token CSRF** pour les mutations

---

## 1. Vue d'ensemble

Les routes web (`/`, `/offres`, `/serveurs`, `/domaines`, `/docs`, `/contact`, les routes client et `/admin`) sont réécrites par Apache vers `/api/pages/{page}`. `PageController` sélectionne, par liste blanche, un template PHP sous `back/app/Views/pages/`, puis `Core/View.php` le rend. Le HTML initial est donc produit côté serveur; les assets JavaScript assurent l’interactivité et consomment l’API REST JSON via `fetch` sur `/api/*`. L’API couvre l’authentification, le catalogue, les services/domaines, le panier, les commandes, le tableau de bord et les factures PDF.

### 1.1 Configuration de la base URL

Le client JS lit `window.DATAMINING_CONFIG.apiBase` (défaut **`/api`**) :

```html
<script>
  window.DATAMINING_CONFIG = { apiBase: 'http://localhost:8080/api' };
</script>
```

En production (Apache sur `sae-server`), l'API est sur le même host : `/api`.

### 1.2 Pages HTML rendues côté serveur

| Route navigateur | Vue PHP |
|---|---|
| `/` | `back/app/Views/pages/home.php` |
| `/offres`, `/serveurs`, `/domaines`, `/docs`, `/contact` | Vue correspondante sous `back/app/Views/pages/` |
| `/espace-client`, `/espace-client/tableau-de-bord`, `/espace-client/commande`, `/inscription` | `login.php`, `dashboard.php`, `checkout.php`, `register.php` |
| `/admin`, `/admin/factures` | `admin.php`, `admin-factures.php` |

Apache transmet ces routes à `/api/pages/{page}`. Ce contrôleur ne permet que les identifiants de page prévus dans sa liste blanche.

### 1.3 Endpoints principaux

| Méthode | Route | Action | Auth | CSRF |
|---|---|---|---|---|
| GET | `/api/csrf` | Obtenir un token CSRF | — | — |
| POST | `/api/auth/login` | Connexion client | — | ✅ |
| GET | `/api/auth/me` | Client connecté | ✅ | — |
| POST | `/api/auth/logout` | Déconnexion | ✅ | ✅ |
| GET | `/api/offers` | Catalogue offres | — | — |
| GET | `/api/offers/{id}` | Détail offre | — | — |
| GET | `/api/services` | Services & domaines du client | ✅ | — |
| GET | `/api/services/domains` | Liste tous les domaines | ✅ | — |
| GET | `/api/services/domains/check?name=` | Vérifier la disponibilité | — | — |
| GET | `/api/cart` | Voir le panier | ✅ | — |
| POST | `/api/cart` | Ajouter au panier | ✅ | ✅ |
| DELETE | `/api/cart/{id}` | Retirer un article | ✅ | ✅ |
| DELETE | `/api/cart` | Vider le panier | ✅ | ✅ |
| POST | `/api/orders` | Créer une commande (provisionnement) | ✅ | ✅ |
| GET | `/api/orders` | Commandes du client | ✅ | — |
| GET | `/api/orders/{id}` | Détail commande | ✅ | — |
| GET | `/api/dashboard` | Synthèse espace client | ✅ | — |
| GET | `/api/notifications` | Notifications du client connecté | ✅ | — |
| POST | `/api/notifications/{id}/read` | Marquer une notification comme lue | ✅ | ✅ |
| GET | `/api/invoices` | Factures du client | ✅ | — |
| GET | `/api/invoices/{id}` | Détail facture | ✅ | — |
| GET | `/api/invoices/{id}/pdf` | Télécharger le PDF | ✅ | — |
| GET | `/api/search?q=` | Recherche globale | — | — |

---

## 2. Conventions

### 2.1 En-têtes de requête

| En-tête | Obligatoire | Description |
|---|---|---|
| `Accept` | recommandé | `application/json` |
| `Content-Type` | pour POST/PUT | `application/json` |
| `X-CSRF-Token` | **obligatoire pour les mutations** | Token obtenu via `GET /api/csrf` |
| `credentials` | côté client | `same-origin` (envoi des cookies de session) |

### 2.2 Codes de statut HTTP

| Statut | Signification |
|---|---|
| `200` | Succès |
| `201` | Ressource créée (commande/facture) |
| `400` | Paramètre invalide |
| `401` | Non authentifié (session absente/expiree) |
| `403` | CSRF invalide ou accès refusé (path traversal) |
| `404` | Ressource introuvable ou rattachée à un autre client (IDOR) |
| `429` | Trop de tentatives (brute-force) |
| `500` | Erreur serveur (message générique, pas de détails) |

### 2.3 Format de réponse

**Succès :**
```json
{
  "data": "...",
  "message": "optional"
}
```

**Erreur :**
```json
{
  "error": "Message d'erreur générique"
}
```

Les erreurs serveur **n'exposent jamais** les détails (SQLSTATE, chemins, stack traces) en production.

---

## 3. Sécurité

### 3.1 Authentification (cookie de session)

La connexion crée une session serveur (cookie `PHPSESSID`, httpOnly, SameSite=Lax). Les requêtes authentifiées doivent envoyer ce cookie (`credentials: 'same-origin'` côté client).

- **Fixation de session :** l'ID de session est **régénéré** à la connexion (`session_regenerate_id(true)`).
- **Hachage :** les mots de passe sont hachés avec `password_hash` (bcrypt/argon2).

### 3.2 CSRF (Cross-Site Request Forgery)

**Toute action qui modifie l'état (POST/PUT/DELETE) exige un token CSRF.**

1. Récupérez le token : `GET /api/csrf` → `{ "csrfToken": "..." }`
2. Envoyez-le dans l'en-tête `X-CSRF-Token` de vos mutations.

```bash
curl -X POST http://localhost/api/auth/login \
  -H "Content-Type: application/json" \
  -H "X-CSRF-Token: <TOKEN>" \
  -d '{"email":"client@webclient.fr","password":"sae2026"}'
```

### 3.3 Brute-force

La connexion est limitée à **5 tentatives** par e-mail (fenêtre 10 min). Au-delà, réponse `429`. Le compteur se reset après une connexion réussie.

### 3.4 En-têtes de sécurité

Le back-end répond avec : `X-Content-Type-Options: nosniff`, `X-Frame-Options: SAMEORIGIN`, `X-XSS-Protection: 1; mode=block`, `Referrer-Policy: strict-origin-when-cross-origin`, `Permissions-Policy: ...`.

> Pour le détail complet des tests de cybersécurité : **`SECURITE_CYBERSECURITE.md`**.

---

## 4. Endpoints détaillés

### 4.1 CSRF — `GET /api/csrf`

Retourne un token CSRF valide pour la session courante.

**Réponse :**
```json
{ "csrfToken": "9f2c...32 hex" }
```

---

### 4.2 Authentification

#### `POST /api/auth/login`

Authentifie un client. **CSRF obligatoire.**

**Corps :**
```json
{ "email": "client@webclient.fr", "password": "sae2026" }
```

**Réponse (200) :**
```json
{
  "client": {
    "id": 1,
    "nom": "Client Alpha",
    "email": "client@webclient.fr",
    "telephone": "0600000000",
    "est_actif": 1,
    "created_at": "2026-01-01 00:00:00"
  },
  "message": "Connexion réussie"
}
```

**Erreurs :** `401` (identifiants invalides / e-mail non valide), `429` (brute-force), `403` (CSRF invalide).

#### `GET /api/auth/me`

Retourne le client connecté (le mot de passe est **toujours retiré**).

**Réponse (200) :**
```json
{ "client": { "id": 1, "nom": "Client Alpha", "email": "client@webclient.fr", ... } }
```

**Erreur :** `401` si non connecté.

#### `POST /api/auth/logout`

Déconnecte le client. **CSRF obligatoire.**

**Réponse (200) :** `{ "message": "Déconnexion effectuée" }`

---

### 4.3 Offres — catalogue

#### `GET /api/offers`

Liste toutes les offres actives du catalogue.

**Réponse (200) :**
```json
{
  "offers": [
    {
      "id": "hw-s",
      "type": "espace",
      "nom": "HW-S",
      "description": "Espace web de base",
      "prix_ht": "5.00",
      "periode": "mensuel",
      "espace_mo": 10,
      "courriels": 3,
      "bases": 0,
      "cpus": null,
      "ram_go": null,
      "stockage_go": null,
      "featured": 0,
      "actif": 1
    }
  ]
}
```

#### `GET /api/offers/{id}`

Détail d'une offre (ex. `hw-s`, `hw-xxl`, `sd-s`).

**Réponse (200) :** `{ "offer": { ... } }`
**Erreur :** `404` si introuvable.

---

### 4.4 Services & domaines

#### `GET /api/services`

Services provisionnés et domaines du client connecté.

**Réponse (200) :**
```json
{
  "services": [
    {
      "id": 1,
      "client_id": 1,
      "offre_id": "hw-s",
      "nom": "Espace web HW-S",
      "ressource": "{\"espace_mo\":10,\"courriels\":3}",
      "statut": "actif",
      "renouvellement": "2026-12-03",
      "created_at": "2026-12-03 00:00:00"
    }
  ],
  "domains": [ { "id": 1, "nom": "exemple", "extension": "fr", "statut": "enregistre" } ]
}
```

#### `GET /api/services/domains`

Liste tous les domaines.

#### `GET /api/services/domains/check?name=`

Vérifie le nom demandé et les domaines déjà enregistrés localement. Le nom est **nettoyé et validé** (injection/path traversal neutralisés). Le prix et la période proviennent de l'offre active `domaine`, sans valeur de repli codée en dur.

**Exemple :** `GET /api/services/domains/check?name=mondomaine.fr`

**Réponse (200) :**
```json
{ "name": "mondomaine.fr", "available": true, "price": 10.0, "period": "an" }
```

**Erreurs :** `400` si le nom ou l'extension est invalide, `503` si le tarif de l'offre `domaine` est indisponible.

---

### 4.5 Panier (en session)

Le panier est stocké côté serveur dans la session du client. Chaque ligne porte la
périodicité **de l'offre** (celle du catalogue), pas celle de la facture : la première
commande facture un mois d'hébergement et de boîtes mail, mais la réservation annuelle
du/des noms de domaine (cahier des charges §4.2). Les lignes enregistrées avant cette
évolution sont complétées à la lecture (`CartController::avecPeriodicite`).

#### `GET /api/cart`

**Réponse (200) :**
```json
{
  "cart": {
    "hw-s_": { "offre_id": "hw-s", "qte": 1, "prix_ht": 5.0, "periode": "mensuel", "duree_mois": 1, "options": [] },
    "domaine_[]": { "offre_id": "domaine", "qte": 1, "prix_ht": 10.0, "periode": "annuel", "duree_mois": 12, "options": [] }
  }
}
```

| Champ | Type | Rôle |
|---|---|---|
| `offre_id` | string | identifiant de l'offre du catalogue |
| `qte` | int | quantité commandée |
| `prix_ht` | float | prix unitaire HT de la période (mois ou année) |
| `periode` | `mensuel` \| `annuel` | périodicité de l'offre, affichée telle quelle dans le panier |
| `duree_mois` | int | 1 pour un abonnement mensuel, 12 pour une réservation annuelle |
| `options` | array | options de la ligne (extension du domaine…) |

#### `POST /api/cart`

Ajoute une offre au panier. **CSRF obligatoire.**

**Corps :**
```json
{ "offreId": "hw-s", "options": { "extension": "fr" } }
```

**Réponse (200) :** `{ "cart": { ... }, "message": "Ajouté au panier" }`
**Erreur :** `404` (offre introuvable), `403` (CSRF).

#### `DELETE /api/cart/{id}`

Retire un article du panier (clé de l'article). **CSRF obligatoire.**

#### `DELETE /api/cart`

Vide le panier. **CSRF obligatoire.**

---

### 4.6 Commandes & provisionnement automatique

#### `POST /api/orders`

Crée une commande à partir du panier, **provisionne automatiquement** tous les services, et génère la facture PDF. **CSRF obligatoire.**

**Comportement :**
1. Crée la commande (statut `en_attente`) + ses lignes.
2. Simule le paiement → statut `payee`.
3. **Provisionne automatiquement** chaque ligne (espace, serveur, base, domaine, mail) sans intervention manuelle.
   Pour les offres SGBD (`sgbd-msql` / `sgbd-pgsql`), la ressource du service porte le moteur
   (`{"type":"mysql","sgbd":"mysql"}` ou `{"type":"pgsql","sgbd":"pgsql"}`) et un nom de base
   `sae_c<client>_s<service>` : une base par unité commandée, pas une base par client.
4. Crée la facture et son **détail** dans `facture_lignes` : une ligne par service, avec
   `periode` et `duree_mois` (un mois d'abonnement, douze mois pour un domaine), puis
   génère le PDF (TCPDF, TVA 20 %) à partir de ce détail, rattaché à la commande.
5. Vide le panier.

**Réponse (200) :**
```json
{
  "order": {
    "id": 1,
    "client_id": 1,
    "total_ht": "10.00",
    "total_ttc": "12.00",
    "statut": "payee",
    "reference": "DM-A1B2C3D4",
    "created_at": "2026-12-03 00:00:00"
  },
  "services": [ { "id": 1, "nom": "Espace web HW-S", "statut": "actif" } ],
  "invoice": { "id": 1, "numero": "F-2026-0001", "montant_ttc": "12.00", "statut": "payee" },
  "message": "Commande payée et services provisionnés automatiquement."
}
```

**Erreurs :** `401` (non connecté), `400` (panier vide), `403` (CSRF).

#### `GET /api/orders`

Liste les commandes du client connecté.

#### `GET /api/orders/{id}`

Détail d'une commande. **Erreur `404` si rattachée à un autre client (IDOR protégé).**

---

### 4.7 Tableau de bord — `GET /api/dashboard`

Synthèse de l'espace client : allocations et consommations connues, services, factures. Une consommation absente des ressources reste `null` : elle n'est jamais estimée.

**Réponse (200) :**
```json
{
  "client": { "id": 1, "nom": "Marie Martin", "email": "marie@example.test" },
  "stats": {
    "espace_utilise": null,
    "espace_total": 10,
    "courriels_utilises": null,
    "courriels_total": 3,
    "factures_impayees": 0
  },
  "services": [ ... ],
  "invoices": [ ... ]
}
```

---

### 4.8 Factures

#### `GET /api/invoices`

Liste les factures du client connecté.

**Réponse (200) :**
```json
{
  "invoices": [
    {
      "id": 1,
      "numero": "F-2026-0001",
      "montant_ht": "10.00",
      "montant_ttc": "12.00",
      "type": "ponctuelle",
      "statut": "payee",
      "date_emission": "2026-12-03",
      "echeance": "2026-12-33",
      "rappel_count": 0,
      "pdf_path": "/.../storage/invoices/F-2026-0001.pdf"
    }
  ]
}
```

#### `GET /api/invoices/{id}`

Détail d'une facture et de ses lignes. **Erreur `404` si rattachée à un autre client.**

```json
{
  "invoice": { "id": 1, "numero": "F-2026-0001", "montant_ht": "25.00", "montant_ttc": "30.00", "type": "mensuelle" },
  "lignes": [
    { "offre_id": "hw-s", "description": "HW-S — abonnement mensuel", "qte": 1, "prix_unitaire_ht": 5.0, "total_ht": 5.0, "periode": "mensuel", "duree_mois": 1 },
    { "offre_id": "base", "description": "Base de données — abonnement mensuel", "qte": 1, "prix_unitaire_ht": 10.0, "total_ht": 10.0, "periode": "mensuel", "duree_mois": 1 },
    { "offre_id": "domaine", "description": "Nom de domaine — réservation annuelle", "qte": 1, "prix_unitaire_ht": 10.0, "total_ht": 10.0, "periode": "annuel", "duree_mois": 12 }
  ]
}
```

#### `GET /api/invoices/{id}/pdf`

Renvoie le **PDF** de la facture (`Content-Type: application/pdf`). **Protection path traversal** : le fichier est vérifié pour rester dans `INVOICE_DIR`. Si le PDF n'existe pas encore, il est généré à la demande (TCPDF).

**Réponse :** binaire PDF (ou `404` / `403`).

---

### 4.9 Recherche globale — `GET /api/search?q=`

Recherche dans l'index des pages du site (recherche du front).

**Exemple :** `GET /api/search?q=domaine`

**Réponse (200) :**
```json
{
  "results": [
    { "label": "Noms de domaine", "keywords": "domaine fr com eu dd", "href": "/domaines.html" }
  ]
}
```

---

## 5. Client JS — `front/assets/js/api.js`

Le client expose un objet `window.API` centralisé. Il gère **automatiquement** `fetch`, le token CSRF, les erreurs réseau/HTTP et la validation des réponses. Chaque méthode métier renvoie directement la donnée normalisée (tableau, objet ou payload), ce qui évite aux pages de revalider et reconditionner les réponses. Les pages ne utilisent aucune donnée de fallback : en cas d'échec, elles affichent une erreur explicite.

Formes de retour :

| Méthode | Retour |
|---|---|
| `auth.login`, `auth.me` | objet client |
| `offers.list`, `offers.byType` | tableau d’offres |
| `offers.get` | offre |
| `offers.find` | offre ou `null` |
| `services.list` | `{ services, domains }` |
| `services.domains` | tableau de domaines |
| `services.checkDomain` | payload de disponibilité validé |
| `cart.get/add/remove/clear` | panier |
| `orders.list` | tableau de commandes |
| `orders.get` | commande |
| `orders.create` | `{ order, services, invoice, message }` |
| `dashboard.get` | `{ client, stats, services, invoices }` |
| `invoices.list` | tableau de factures |
| `invoices.get` | facture |
| `search.list` | tableau de résultats |

Les helpers génériques `request/get/post/put/patch/delete` renvoient le JSON brut et servent uniquement aux routes non encore encapsulées. Les pages doivent privilégier les méthodes métier ci-dessus.

### 5.1 Structure

```js
window.API = {
  base: '/api',
  request, get, post, put, patch, delete,
  error: { message, report, isUnauthorized, isUnavailable },
  auth:      { login, me, logout },
  offers:    { list, get, find, byType },
  services:  { list, domains, checkDomain },
  cart:      { get, add, remove, clear },
  orders:    { create, list, get },
  dashboard: { get },
  invoices:  { list, get, pdfUrl },
  search:    { list }
};
```

### 5.2 Exemples d'usage

```js
// Connexion (CSRF géré automatiquement)
API.auth.login('client@webclient.fr', 'sae2026')
  .then(() => location.href = '/client/dashboard.html');

// Catalogue offres : la méthode renvoie déjà un tableau
API.offers.list().then(offers => console.log(offers));
API.offers.byType('serveur').then(servers => console.log(servers));
API.offers.find('domaine').then(offer => console.log(offer));

// Vérifier un domaine
API.services.checkDomain('mondomaine.fr')
  .then(result => console.log(result.available ? 'disponible' : 'pris'));

// Panier → commande (provisionnement automatique)
API.cart.add('hw-s').then(cart => API.orders.create()
  .then(order => console.log('Commande', order.order.reference, '— services provisionnés')));

// URL du PDF d'une facture
API.invoices.pdfUrl(1); // '/api/invoices/1/pdf'
```

### 5.3 Gestion des erreurs

```js
API.auth.login(email, pass).catch(err => {
  API.error.report(err); // erreur centralisée dans la console
  alert(API.error.message(err, 'Connexion impossible.'));
  // err.status = 0 (réseau), 400, 401, 403, 429, 500...
});
```

---

### 5.4 Console d'administration et pages statiques de recette

La console réelle est rendue par PHP (`back/app/Views/pages/admin.php` et `admin-factures.php`). La suite
navigateur ADMIN l'exerce sans serveur PHP : elle sert `projet/front/admin/index.html` et `factures.html`, deux
copies HTML **générées** depuis ces vues par `python3 tests/browser/generer_admin_statique.py`. Le générateur
supprime les blocs PHP, retire le bloc de jeton de démonstration, réécrit les liens `/admin` → `/admin/index.html`
et `/admin/factures` → `/admin/factures.html`, et vérifie que chaque identifiant DOM utilisé par `admin.js` et
`factures.js` existe dans la page. Après toute modification d'une vue, régénérer puis vérifier :

```bash
python3 tests/browser/generer_admin_statique.py
python3 tests/browser/generer_admin_statique.py --check   # rejoué par ./test_all.sh et run_admin_suite.py --self-check
```

Ces pages ne remplacent pas la console : elles ne contiennent aucun jeton et n'ont de sens qu'avec l'API simulée
de la suite (`tests/browser/test_admin_isolated_ui/`).

## 6. Données de référence

### 6.1 Offres du catalogue

| ID | Type | Nom | Prix HT | Ressources |
|---|---|---|---|---|
| `hw-s` | espace | HW-S | 5 €/mois | 10 Mo, 3 boîtes mail |
| `hw-l` | espace | HW-L | 10 €/mois | 50 Mo, 10 boîtes mail |
| `hw-x` | espace | HW-X | 20 €/mois | 100 Mo, 30 boîtes mail |
| `hw-xl` | espace | HW-XL | 50 €/mois | 500 Mo, 100 boîtes mail |
| `hw-xxl` | espace | HW-XXL | 100 €/mois | 1000 Mo, 200 boîtes mail |
| `sd-s` | serveur | SD-S | 200 €/mois | 2 cœurs, 8 Go RAM, 100 Go SSD |
| `sd-l` | serveur | SD-L | 300 €/mois | 4 cœurs, 16 Go RAM, 200 Go SSD |
| `sd-x` | serveur | SD-X | 400 €/mois | 8 cœurs, 64 Go RAM, 500 Go SSD |
| `sgbd-msql` | base | SGBD-MSQL | 10 €/mois | MySQL, une base et un compte SGBD par unité |
| `sgbd-pgsql` | base | SGBD-PGSQL | 10 €/mois | PostgreSQL, une base et un compte SGBD par unité |
| `domaine` | domaine | Nom de domaine | 10 €/an | .fr / .com / .eu |
| `mail-lot` | mail | Envoi mails par lots | 5 € | par 1000 |

### 6.2 Statuts

- **Commande :** `en_attente`, `payee`, `provisionnee`, `annulee`
- **Service :** `actif`, `suspendu`, `en_attente`
- **Domaine :** `disponible`, `enregistre`, `expire`
- **Facture :** `payee`, `impayee`, `en_attente`

### 6.3 Compte de démo

- **E-mail :** `client@webclient.fr`
- **Mot de passe :** `sae2026`

---

## 7. Déploiement & dépannage

### 7.1 Prérequis

- PHP 8+ avec PDO (extension `pdo_mysql` ou `pdo_pgsql` selon le moteur retenu)
- Base MariaDB/MySQL — `./test_all.sh --init-db` importe `back/config/database.sql`
  (option PostgreSQL : `DB_DRIVER=pgsql ./test_all.sh --init-db` importe `back/config/database.pgsql.sql`, voir §9)
- `--init-db` applique ensuite **toutes** les migrations de `back/config/migrations/`
  (bon dialecte, ordre des noms, rejouables)
- Base déjà initialisée à mettre à niveau : `./test_all.sh --migrate` (migrations seules).
  C'est ce qu'il faut lancer si un test d'intégration signale « offre SGBD-MSQL absente »
  ou « l'offre générique `base` doit avoir été supprimée » : la base porte encore l'ancien
  catalogue, le seed du dépôt est à jour mais n'efface rien de lui-même
- Apache pointant le docroot sur `back/public/` (le `.htaccess` redirige tout vers `index.php`)
- **TCPDF** pour les PDF de factures : `composer require tecnickcom/tcpdf` (sinon la facture reste en base sans PDF)

### 7.2 Tester l'API en ligne de commande

```bash
# 1. Obtenir un token CSRF
TOKEN=$(curl -s -c cookies.txt http://localhost/api/csrf | grep -o '"csrfToken":"[^"]*"' | cut -d'"' -f4)

# 2. Se connecter (le cookie est sauvegardé)
curl -s -b cookies.txt -c cookies.txt -X POST http://localhost/api/auth/login \
  -H "Content-Type: application/json" -H "X-CSRF-Token: $TOKEN" \
  -d '{"email":"client@webclient.fr","password":"sae2026"}'

# 3. Accéder au dashboard (cookie authentifié)
curl -s -b cookies.txt http://localhost/api/dashboard
```

La suite automatique de contrats et de sécurité de l’API se lance avec :

```bash
php projet/back/tests/run-api.php
```

Elle couvre notamment les codes HTTP, le JSON/UTF-8, le CSRF, l’IDOR, les injections, les en-têtes, CORS, les cookies, la recherche, les types hostiles, le mass assignment, la limitation de tentatives et la concurrence.

### 7.3 Erreurs courantes

| Erreur | Cause |
|---|---|
| `403 CSRF` | Token `X-CSRF-Token` manquant/obsolète → récupérer un nouveau via `/api/csrf` |
| `401` | Session absente/expiree → se reconnecter |
| `429` | Trop de tentatives de connexion → attendre la fin de la fenêtre |
| `404` sur `/api/orders/{id}` | Commande rattachée à un autre client (IDOR protégé) |
| PDF indisponible | Le générateur utilise un fallback PDF minimal si TCPDF manque; installer `composer require tecnickcom/tcpdf` pour retrouver le modèle graphique complet. |

---

## 8. Références

- **Sujet du projet :** `uploads/ProjetSocieteDataMining-2026-2027.pdf`
- **Sécurité :** `SECURITE_CYBERSECURITE.md` (tests + durcissement)
- **Architecture :** `cahier-des-charges/docs/ARCHITECTURE.md`
- **Stack :** `cahier-des-charges/docs/STACK.md`
- **Code source back :** `back/public/index.php` (routage), `back/app/Controllers/*` (contrôleurs)
- **Client JS :** `front/assets/js/api.js`

---

## 9. Pseudo-ORM & choix du SGBD (MySQL ou PostgreSQL)

L'application n'utilise aucun framework : un « pseudo-ORM » maison isole les
différences de syntaxe entre **MySQL/MariaDB** (défaut) et **PostgreSQL**.

### 9.1 Changer de moteur

Le moteur se choisit **sans modifier le code**, avec la variable
d'environnement `DB_DRIVER` (lue par `back/config/config.php`) :

```bash
# MySQL / MariaDB (défaut)
DB_DRIVER=mysql DB_HOST=127.0.0.1 DB_NAME=datamining DB_USER=sae DB_PASS=sae2026 php -S 0.0.0.0:8080 -t back/public

# PostgreSQL
DB_DRIVER=pgsql DB_PORT=5432 DB_HOST=127.0.0.1 DB_NAME=datamining DB_USER=sae DB_PASS=sae2026 php -S 0.0.0.0:8080 -t back/public
```

- valeurs acceptées : `mysql` (alias `mariadb`, `pdo_mysql`) et `pgsql`
  (alias `postgres`, `postgresql`, `pdo_pgsql`) ; toute autre valeur lève
  une exception explicite ;
- `DB_PORT` reste prioritaire ; à défaut le port du moteur s'applique
  (``3306`` en MySQL, ``5432`` en PostgreSQL) ;
- variables de connexion inchangées : `DB_HOST`, `DB_NAME`, `DB_USER`, `DB_PASS`.

### 9.2 Pièces du pseudo-ORM

| Fichier | Rôle |
|---|---|
| `back/app/Core/Dialect.php` | tout ce qui dépend du moteur : échappement des identifiants (`\`col\`` ou `"col"`), port par défaut, `LIMIT/OFFSET`, `RETURNING`, base courante, bornes du mois, différence de dates, catalogue des tables |
| `back/app/Core/QueryBuilder.php` | génération de `SELECT/INSERT/UPDATE/DELETE` avec paramètres liés ; refus d'un `UPDATE`/`DELETE` sans condition et de tout identifiant hors `[A-Za-z_][A-Za-z0-9_]*` |
| `back/app/Core/Database.php` | connexion PDO unique, DSN construit depuis `DB_DRIVER`, `quote()`, `insertGetId()` (RETURNING en PostgreSQL, `lastInsertId()` en MySQL), `upsert()` portable |
| `back/app/Core/Model.php` | base des modèles : `find()`, `all()`, `where()`, `create()`, `update()`, `delete()` passent par le constructeur de requêtes |

Les colonnes et tables ne sont **jamais** concaténées depuis une entrée
utilisateur : `Dialect::quoteIdentifier()` refuse tout identifiant non simple.

### 9.3 Schémas

| Moteur | Fichier | Import |
|---|---|---|
| MySQL / MariaDB | `back/config/database.sql` | `mysql < back/config/database.sql` |
| PostgreSQL | `back/config/database.pgsql.sql` | `createdb datamining && psql -d datamining -f back/config/database.pgsql.sql` |

Les deux scripts créent les **13 mêmes tables** avec les mêmes colonnes et les
mêmes données de démonstration : `SERIAL`/`BIGSERIAL` remplacent
`AUTO_INCREMENT`, `SMALLINT` remplace `TINYINT(1)`, les `ENUM` deviennent des
`VARCHAR` + `CHECK`, `JSON` devient `JSONB`, et `ON UPDATE CURRENT_TIMESTAMP`
est remplacé par le trigger `set_updated_at()`. La parité est vérifiée
automatiquement par `back/tests/SchemaParityTest.php` : ajouter une colonne d'un
seul côté fait échouer la suite.

### 9.4 Vérifier

```bash
php back/tests/run.php   # SecurityTest, ProvisioningGatewayTest, QueryBuilderTest, SchemaParityTest
```

`QueryBuilderTest` (58 assertions) et `SchemaParityTest` (26 assertions) ne se
connectent à aucune base : ils valident le SQL produit pour les deux moteurs et
la cohérence des schémas. Les tests marqués « avec base » (`IntegrationTest`)
nécessitent une base accessible avec le moteur choisi.

### 9.5 Limites connues

- `deploy.sh --seed-sql` reste **MySQL uniquement** : il exécute
  `back/config/database.sql` et le générateur `generate_admin_demo_data.php`,
  tous deux écrits pour MySQL. Sur PostgreSQL, importer
  `database.pgsql.sql` puis alimenter les données de démonstration à la main.
- Le provisionnement physique (`SAE_PROVISIONING_MODE=system`) crée les bases
  clientes sur le moteur commandé : MySQL/MariaDB pour `SGBD-MSQL`, PostgreSQL
  pour `SGBD-PGSQL` (client `mariadb`/`mysql` d'un côté, `psql` de l'autre) ;
  l'option `DB_DRIVER=pgsql` concerne, elle, la base de l'application.
- Le type `JSONB` renvoie du texte JSON : les colonnes `ressource` et `details`
  sont décodées avec `json_decode()` dans les deux moteurs, sans changement.
- `back/tests/sql/run.sh` (36 contrôles SQL) s'appuie sur le client MariaDB et
  reste réservé au schéma MySQL ; les tests unitaires du pseudo-ORM et de parité
  des schémas, eux, ne demandent aucune base.
- `./test_all.sh --init-db` importe le bon schéma selon `DB_DRIVER`
  (`database.sql` ou `database.pgsql.sql`, `PSQL_BIN` en PostgreSQL), puis applique
  `back/config/migrations/` ; `./test_all.sh --migrate` rejoue les seules migrations
  sur une base existante.
- Les bases **clientes** vendues (`SGBD-MSQL` / `SGBD-PGSQL`) sont un autre sujet que le
  moteur de l'application : une unité commandée crée un service `type = base` dont la
  ressource porte `{"type":"mysql"}` ou `{"type":"pgsql"}` et un nom `sae_c<client>_s<service>`.
  En mode labo, les deux moteurs sont réellement provisionnés : la commande porte
  `engine: "mysql"` ou `engine: "pgsql"` dans le plan envoyé au helper `sae_provision`,
  qui crée la base et le compte avec le client adapté (`mariadb`/`mysql` ou `psql`).
  L'API d'administration expose `sgbd_provisioning = {mysql: true, pgsql: true}`.
- **Compte et espace d'hébergement (cahier des charges §4.3, §3.3).** Une commande
  d'espace web (`HW-*`) crée, en mode `system`, un compte système `saec<client>s<service>`
  avec un mot de passe aléatoire de 32 caractères, un répertoire
  `<web_root>/<compte>/public` (DocumentRoot, quota disque de l'offre via `setquota`),
  un vhost Apache, un enregistrement DNS local **et un accès SFTP chrooté**.
  - Le mot de passe n'est écrit nulle part : le helper l'envoie par l'entrée standard de
    `chpasswd`, et l'application ne le renvoie qu'une seule fois, dans la réponse de la
    commande (`provisioning_credentials`), affichée sur la confirmation de commande.
    Il n'est jamais persisté dans `services.ressource` (`Provisionner::ressourcesSansSecrets`).
  - Accès : `sftp://<compte>@<hôte local>:/public` — shell `/usr/sbin/nologin`, région managée
    `# BEGIN/END SAE managed tenant SFTP accounts` en fin de `sshd_config` (clé
    `ssh_config` du fichier de configuration du helper, `/etc/ssh/sshd_config` par défaut),
    avec `ChrootDirectory` sur `<web_root>/<compte>` (obligatoirement `root:root 0755`,
    sinon le helper refuse), `ForceCommand internal-sftp -d /public`, `PermitTTY no`,
    `AllowTcpForwarding no` et `PermitTunnel no`. Le helper valide par `sshd -t` puis
    recharge `ssh`.
  - Preuve réelle sur machine de labo (root) : `sudo python3
    projet/tests-manuels/test-provisioning-live.py` vérifie le mot de passe
    (`passwd -S` → `P`), l'absence de shell, le bloc `sshd`, la racine `root:root 0755`,
    le vhost HTTP par `curl`, puis une connexion SFTP réelle (listing de `/public`).
- **Espace de sauvegarde par client (cahier des charges §3.1, §4.2, §4.3, §4.7).**
  La même requête `hosting` réserve, **avant** toute création de site,
  `<backup_root>/<compte>` (`/var/backups/sae/clients/<compte>` par défaut, clé
  `backup_root`), en `root:root 0755` et **hors racine web** — Apache ne le sert pas et
  le compte d'hébergement ne peut pas l'atteindre.
  - Un compte système `<compte>b` (`saec<client>s<service>b`), sans shell, dont le home
    est cet espace, en est propriétaire : le quota de l'offre (`setquota`, mêmes blocs que
    le compte d'hébergement) s'applique donc réellement aux copies. Son accès SFTP est un
    chroot dédié (`ForceCommand internal-sftp -d /`) avec un **mot de passe initial
    distinct** (`backup_password`).
  - La réponse de commande porte, en plus des identifiants d'hébergement,
    `backup_account`, `backup_path`, `backup_sftp_host`, `backup_sftp_path` (`/`),
    `backup_retention_days` (`180`, clé `backup_retention_days`) et `backup_password`
    à la création. `Provisionner::ressourcesSansSecrets` retire **toute** clé contenant
    `password` avant persistance ; un client existant dont seul l'espace de sauvegarde est
    neuf reçoit quand même ses identifiants (`credentialsInitiales`).
  - Sauvegarde quotidienne : `python3 -m sae_provision.setup_server.client_backups`
    (cron `03:30`, shim `/usr/local/sbin/sae-client-backup.sh`, journal
    `/var/log/sae-client-backup.log`) copie
    `/var/www/sae/tenants/<compte>/` par `rsync -a --delete --chown=<compte>b:<compte>b` dans
    `<backup_root>/<compte>/<AAAA-MM-JJ>/`, verrouille l'instantané en lecture seule
    (répertoires `0555`, fichiers `0440`) et met à jour le lien `latest`. La rétention ne
    purge que les instantanés du client concerné, et aucun espace n'est créé implicitement
    pour un compte qui n'en a pas reçu au provisioning.
  - Preuve hors hôte : `python3 -m unittest tests.provisioning.test_hosting_credentials
    tests.provisioning.test_client_backups` ; preuve réelle : le canari
    `test-provisioning-live.py` exécute un `rsync` réel, vérifie `0555/0440`, puis se
    connecte en SFTP **avec le compte `…b`** pour lister l'instantané du jour.
- Configuration du helper (`/etc/sae/customer-provisioning.json`, root, 0600) : `ssh_config`
  (chemin du `sshd_config`, facultatif),
  `database_cli` (`mariadb` ou `mysql`), `pgsql_cli` (`psql`), `pgsql_runas`
  (compte système qui exécute `psql`, `postgres` par défaut, car Debian
  authentifie ce rôle en `peer` sur la socket locale). Preuve d'exécution des deux
  moteurs sur une machine de labo :
  `sudo tests/provisioning/lab/verifier_sgbd.sh --activer-config`.
