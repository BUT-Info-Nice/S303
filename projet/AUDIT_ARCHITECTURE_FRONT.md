# Architecture du front et rendu MVC

## Décision appliquée

Dans le MVC demandé, les vues/templates de pages résident dans le backend et sont rendus côté serveur. Les templates PHP sont sous `projet/back/app/Views/pages/`; les partials partagés d’en-tête et de pied de page sont sous `projet/back/app/Views/partials/`. `PageController` sélectionne les pages par liste blanche et `View::render()` les exécute. Apache réécrit les routes de navigation vers le contrôleur de pages PHP.

Le répertoire `projet/front/` ne conserve que les ressources publiques statiques (CSS, JavaScript et configuration Apache). Les anciens documents HTML de page, les vues JavaScript générées, le routeur SPA et le générateur de ces vues ont été retirés pour éviter de maintenir un second jeu de templates côté front. Les anciennes URL `.html` peuvent être redirigées par les règles Apache vers les routes canoniques; elles ne correspondent plus à des fichiers de vue.

## Parcours d’une page

1. Le navigateur demande une URL canonique telle que `/offres`.
2. `projet/front/.htaccess` la réécrit vers `/api/pages/offres`.
3. La route déclarée dans `projet/back/public/index.php` appelle `PageController::show()`.
4. `PageController` valide le nom de page avec sa liste blanche et passe le titre à `View::render()`.
5. `View` exécute `projet/back/app/Views/pages/offres.php` et renvoie le HTML complet.
6. CSS et JavaScript statiques chargés par la vue assurent styles et interactions. Les appels dynamiques continuent d’utiliser l’API JSON.

Ainsi, le document/la structure de la page est une vue backend. Le JavaScript côté navigateur n’est pas un moteur de templates de pages et ne remplace pas le rendu PHP.

## Responsabilités

| Élément | Rôle |
|---|---|
| `projet/back/app/Views/pages/*.php` | Templates HTML exécutés par PHP côté serveur. |
| `PageController` et `View` | Routage/choix de page, puis rendu des templates. |
| `projet/front/assets/css/` | Présentation visuelle partagée et styles de pages. |
| `projet/front/assets/js/` | Interactions côté navigateur et appels à l’API, sans copies de templates complets. |
| Contrôleurs API / modèles / services | Traitement des données, règles serveur et réponses JSON. |
| `projet/front/.htaccess` | Redirections historiques et réécriture des URL canoniques vers le point d’entrée MVC. |

## Vérifications et limite

Le contrat PHP `projet/back/tests/ServerRenderedPagesTest.php` vérifie que les templates serveur peuvent être rendus et que les documents nécessaires sont présents. Les tests de syntaxe et de contrat n’établissent pas à eux seuls que la configuration Apache en production applique correctement les réécritures. La recette HTTP Apache doit être faite sur l’environnement déployé; aucune validation de serveur réel n’est revendiquée ici.
