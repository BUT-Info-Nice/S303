# Projet DataMining — Société de Data Mining

Projet SAE S3.01 (IUT de Nice, 2026-2027). **Deux projets distincts**, construits de A à Z, sans Git (faits directement dans l'espace de travail) :

- **`front/`** — front-end (HTML5 + CSS3 + JS/jQuery), **suivant la Direction Artistique complète** (`docs/DA.md` / `DA.html`).
- **`back/`** — back-end PHP **MVC maison** (**pas de framework**, comme l'impose le sujet).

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
│   └── assets/
│       ├── css/
│       │   ├── design-system.css   # Le DA en CSS (tous les composants)
│       │   └── pages.css           # Styles de pages
│       └── js/
│           ├── api.js               # Client API (fetch)
│           ├── app.js               # Interactions globales (thème, recherche, onglets, pagination, modale, toast)
│           └── pages/home.js        # Chargement offres
└── back/                  # Back-end PHP MVC (pas de framework)
    ├── public/
    │   ├── index.php      # Point d'entrée + routeur
    │   └── .htaccess      # Apache
    ├── app/
    │   ├── Core/          # Router, Controller, Model, Database, Request, Response, View, Auth
    │   ├── Controllers/   # Auth, Offer, Service, Cart, Order, Dashboard, Invoice
    │   ├── Models/        # Client, Offre, Commande, Service, Domaine, Facture
    │   └── Services/      # Provisionner (provisionnement automatique), FacturePdf (TCPDF)
    └── config/
        ├── config.php     # Configuration
        └── database.sql   # Schéma base de données + données de démo
```

## Relations front ↔ back

Le front communique avec le back via **fetch** sur `/api/*` (défini dans `assets/js/api.js` via `DATAMINING_CONFIG.apiBase`). Le back expose un REST JSON :

| Méthode | Route | Action |
|---|---|---|
| POST | `/api/auth/login` | Connexion client |
| GET | `/api/auth/me` | Client connecté |
| POST | `/api/auth/logout` | Déconnexion |
| GET | `/api/offers` | Catalogue offres |
| GET | `/api/services` | Services du client |
| GET | `/api/services/domains/check?name=` | Vérifier un domaine |
| GET/POST/DELETE | `/api/cart` | Panier (session) |
| POST | `/api/orders` | Commande → **provisionnement automatique** + facture |
| GET | `/api/dashboard` | Synthèse espace client |
| GET | `/api/invoices` · `/api/invoices/{id}/pdf` | Factures + PDF |
| GET | `/api/search?q=` | Recherche globale |

## Comportement clé (sujet respecté)

- **MVC, aucun framework** (back PHP maison).
- **Provisionnement automatique** : dès qu'une commande est payée, les services (espace, base, domaine, serveur, mail) sont provisionnés **sans intervention manuelle** (`app/Services/Provisionner.php`).
- **Factures PDF** avec la marque (TCPDF), TVA 20 %, rappel 3 → suspension.
- **Sauvegarde rsync** quotidienne, conservation 6 mois.
- **Quotas** : mail ≤ 5 Mo/envoi, boîte ≤ 1 Go.

## Déploiement

1. **Base de données** : importer `back/config/database.sql` dans MariaDB/MySQL.
2. **Back** : pointer le docroot d'Apache sur `back/public/`. Le fichier `.htaccess` redirige tout vers `index.php`.
3. **TCPDF** (factures PDF) : `composer require tecnickcom/tcpdf` dans `back/` (la génération de PDF est dégradée sans lui, la facture reste en base).
4. **Front** : servir le dossier `front/` (Apache ou un serveur statique). Le `apiBase` par défaut est `/api` (même host). En dev local, déclarer `window.DATAMINING_CONFIG = { apiBase: 'http://localhost:8080/api' }`.

## Compte de démo

- Email : `client@webclient.fr`
- Mot de passe : `sae2026`

(voir données de démo dans `database.sql`)
