# Recette MVC — templates rendus côté serveur

**Motif :** clarification reçue par courriel du professeur le 23 décembre 2026 : « Dans un modèle MVC traditionnel les vues/templates doivent être sur le serveur, soit le backend. »  
**Implémentation :** `PageController` → `View::render()` → `back/app/Views/pages/*.php`; Apache réécrit les routes navigateur vers `/api/pages/{page}`. Les ressources CSS/JS restent côté navigateur; l’API métier demeure JSON sous `/api/*`.  
**Statut initial :** non exécuté sur Apache/VM. Les tests PHP de rendu peuvent être lancés localement sans DB.

## Prérequis de campagne

- PHP CLI, Apache avec `mod_rewrite`, `mod_alias` et PHP activés;
- le `DocumentRoot` pointe sur `projet/front/` et l’Alias `/api` pointe sur `projet/back/public/`;
- `AllowOverride All` est actif pour les deux répertoires;
- déploiement de `projet/front/.htaccess`, `projet/back/public/.htaccess` et du code backend à tester;
- environnement de test isolé; aucune modification de la DB n’est nécessaire pour les routes de pages.

## Tests automatisés locaux

Depuis la racine du dépôt :

```bash
php -l projet/back/app/Controllers/PageController.php
php projet/back/tests/ServerRenderedPagesTest.php
```

Le second test rend les 12 vues avec `View::render()` et vérifie squelette HTML, titres fournis par le contrôleur et chemins d’assets. Cela ne remplace pas la recette HTTP Apache.

## Cas de recette HTTP

| ID | Priorité | Étapes | Résultat attendu | Statut |
|---|---|---|---|---|
| MVC-01 | P0 | GET `/` | 200, `Content-Type: text/html`, HTML de la page d’accueil provenant du template PHP. | Non exécuté |
| MVC-02 | P0 | GET `/offres`, `/serveurs`, `/domaines`, `/docs`, `/contact` | 200 pour chaque route; title et contenu propres à la vue, pas de shell SPA/loading-only. | Non exécuté |
| MVC-03 | P0 | GET `/espace-client`, `/espace-client/tableau-de-bord`, `/espace-client/commande`, `/inscription` | 200, bonnes vues PHP, assets CSS/JS chargés en 200. | Non exécuté |
| MVC-04 | P1 | GET `/admin`, `/admin/factures` | Les vues PHP sont servies; les opérations d’administration restent protégées côté API. | Non exécuté |
| MVC-05 | P0 | Ouvrir chaque URL canonique sans JavaScript | Le HTML principal, navigation, titres et contenu essentiels sont présents dans la réponse HTTP. | Non exécuté |
| MVC-06 | P0 | GET des anciennes URL `.html` | Redirection 301 vers la route canonique; aucune copie HTML statique ne sert le document. | Non exécuté |
| MVC-07 | P0 | GET `/assets/css/pages.css` et un script page | Fichiers statiques servis normalement, sans réécriture vers le contrôleur HTML. | Non exécuté |
| MVC-08 | P1 | GET `/templates/home.html` | Refus (403), sources historiques masquées. | Non exécuté |
| MVC-09 | P1 | GET `/api/offers` et `/api/csrf` | Réponses JSON inchangées; les routes de pages ne détournent pas l’API. | Non exécuté |
| MVC-10 | P1 | GET `/api/pages/inconnu` et `/api/pages/../../config/config` | 404; aucun chemin de fichier fourni par l’URL n’est inclus. | Non exécuté |
| MVC-11 | P1 | Inspecter titres et contenu HTML des pages | Les valeurs de titre sont échappées par `htmlspecialchars`; les routes ne créent pas d’injection HTML. | Non exécuté |
| MVC-12 | P1 | Soumettre login, inscription, panier et commande; ouvrir dashboard après authentification | JS conserve les interactions; appels same-origin `/api/*`, CSRF/session et contrôles d’accès fonctionnent comme avant. | Non exécuté |
| MVC-13 | P0 | Recharger directement chaque route profonde et utiliser précédent/suivant | Apache transmet chaque URL au bon template; pas de 404 ni de retour au shell SPA. | Non exécuté |
| MVC-14 | P1 | Vérifier les logs Apache/PHP pendant les pages | Aucune erreur de rewrite, include PHP, asset 404, warning ou fuite de détail en réponse. | Non exécuté |

## Limites connues / critères de validation

- Le fait que les templates soient servis par PHP satisfait le point précisé par le professeur, mais ne prouve pas à lui seul que toute la logique de présentation dynamique est transférée côté serveur : plusieurs données de compte/catalogue sont encore chargées par JavaScript via l’API.
- Les pages de console ne remplacent pas l’autorisation serveur; l’API admin reste le contrôle de sécurité effectif.
- L’échec des tests PHP/Apache dans l’environnement de développement faute de dépendance ou de configuration doit être noté **Bloqué**, jamais **Réussi**.
- Critère de sortie : MVC-01 à MVC-03, MVC-05 à MVC-09 et MVC-13 réussis en HTTP sur l’Apache cible; MVC-12 régression fonctionnelle réussie.
