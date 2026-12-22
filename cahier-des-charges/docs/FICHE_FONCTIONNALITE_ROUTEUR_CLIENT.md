# Fiche de fonctionnalité — Navigation client avec URL propres

**Référence :** FEAT-FRONT-ROUTER  
**Statut :** implémentation initiale — à valider sur Apache/sae-client  
**Date :** 2026-12-20  
**Périmètre :** front-end statique `projet/front/` ; l’API PHP existante reste indépendante.

---

## 1. Résumé

Remplacer la navigation visible en `.html` par des URL lisibles (`/contact`, `/offres`, `/espace-client`) et conserver une navigation fluide côté navigateur. Le navigateur utilise l’API History pour changer d’URL, gérer précédent/suivant et charger les vues JavaScript correspondantes. Le serveur Apache ne génère pas les pages et ne transmet pas les routes de l’interface à PHP : il sert la coquille statique `index.html`, les actifs et les modules JavaScript de vue. PHP reste réservé aux endpoints de l’API sous `/api`.

Cette livraison adopte une migration progressive : le contenu des pages est empaqueté dans des modules JavaScript de vues qui construisent le DOM côté client; les anciennes URL `.html` restent accessibles comme compatibilité statique. Les nouvelles navigations internes utilisent les chemins propres.

## 2. Problème et objectifs

### Problème

Les liens et URL du site exposent les noms de fichiers (`contact.html`, `client/login.html`). Les navigations provoquent un chargement complet et les URL ne reflètent pas une structure de pages produit claire.

### Objectifs

- Exposer des chemins courts sans extension `.html`.
- Permettre les navigations internes sans rechargement complet.
- Garder fonctionnels l’accès direct, rechargement, précédent/suivant et les liens historiques.
- Maintenir PHP comme API uniquement; ne pas créer de rendu PHP des pages.
- Préserver les pages, leur contenu, leur logique métier, leurs styles et leurs scripts existants.

### Hors objectifs

- Reconcevoir le contenu ou les styles des pages; cette livraison le transporte dans des modules JavaScript sans refonte visuelle.
- Introduire un framework, une dépendance de routage, un bundler ou un nouveau runtime serveur.
- Modifier les routes métier de l’API, l’authentification, les autorisations ou le schéma de données.
- Supprimer immédiatement les fichiers `.html` historiques.

## 3. Contrat de routes

| URL canonique | Module JavaScript de vue (contenu source HTML conservé pour compatibilité) | Fonction |
| --- | --- | --- |
| `/` | `templates/home.html` → `assets/js/views/home.js` | Accueil |
| `/offres` | `offres.html` → `assets/js/views/offres.js` | Catalogue des offres |
| `/serveurs` | `serveurs.html` → `assets/js/views/serveurs.js` | Serveurs |
| `/domaines` | `domaines.html` → `assets/js/views/domaines.js` | Domaines |
| `/docs` | `docs.html` → `assets/js/views/docs.js` | Documentation |
| `/contact` | `contact.html` → `assets/js/views/contact.js` | Contact et support |
| `/espace-client` | `client/login.html` → `assets/js/views/login.js` | Connexion client |
| `/espace-client/tableau-de-bord` | `client/dashboard.html` → `assets/js/views/dashboard.js` | Tableau de bord |

Les liens historiques `.html` sont acceptés depuis une vue gérée et leur adresse est normalisée vers le chemin canonique. Les accès directs aux anciens chemins reçoivent une redirection HTTP vers l’URL propre. Les routes inconnues affichent un état « page introuvable » sans appel à l’API.

## 4. Parcours et comportement attendu

1. Une visite directe à `/contact` reçoit la coquille minimale `index.html` depuis Apache; elle ne contient aucun contenu de page métier.
2. Le script `router.js` reconnaît le chemin, charge le module JavaScript de vue, construit le DOM, exécute les scripts propres à cette vue dans leur ordre et met à jour le titre.
3. Un clic sur un lien interne connu appelle `history.pushState`, affiche la nouvelle vue et conserve une entrée d’historique.
4. Les événements `popstate` restaurent la vue correspondant à précédent/suivant.
5. Les liens externes, `mailto:`, téléchargements, ancres locales, ouverture dans un nouvel onglet et clics modifiés (Ctrl/Cmd/Shift) restent au comportement natif.
6. Le changement de vue replace le focus sur `<main>`, restaure une ancre si elle est présente et remonte en haut sinon.
7. L’API reste joignable sous `/api`; les fichiers statiques et les ressources ne sont pas réécrits vers `index.html`.

## 5. Architecture et limites assumées

- **Apache** sert une coquille HTML minimale, les feuilles CSS et les ressources JavaScript. Les chemins canoniques de l’interface retombent sur cette coquille.
- **JavaScript** possède la table de routes et les modules de vue; ces modules créent le contenu des pages dans le DOM, gèrent History et affichent les erreurs de route.
- **PHP** reste au point de montage `/api`; aucun contrôleur PHP ou gabarit PHP de page n’est ajouté. Les routes propres ne servent jamais une page métier produite par PHP.
- Les pages `.html` restent les sources de vue du build; `scripts/build-views.py` les transforme en modules `.js` générés. Apache redirige les anciennes URL vers les routes propres et interdit l’accès HTTP aux gabarits source de `templates/`. Le routeur télécharge du JavaScript, jamais des fragments HTML.
- Le routeur dépend du même domaine (same-origin), des scripts JavaScript statiques et de l’API History des navigateurs modernes.
- JavaScript est nécessaire aux chemins propres et à l’affichage des vues. Si JavaScript est désactivé, la coquille ne peut pas afficher les pages; les anciennes URL `.html` restent des accès de secours.

## 6. Exigences fonctionnelles

| ID | Exigence | Priorité |
| --- | --- | --- |
| ROUTE-01 | La table de routes associe chaque chemin canonique à un module JavaScript de vue et à un titre pertinent. | P0 |
| ROUTE-02 | Les URL canoniques listées ci-dessus rendent la bonne vue lors d’un accès direct et d’un rechargement. | P0 |
| ROUTE-03 | Les clics internes same-origin vers une route gérée changent d’URL avec `pushState` sans navigation complète. | P0 |
| ROUTE-04 | Les boutons précédent/suivant mettent à jour URL et vue de façon synchronisée. | P0 |
| ROUTE-05 | Les URL historiques `.html` demeurent accessibles; les liens internes historiques sont normalisés pendant une navigation SPA. | P1 |
| ROUTE-06 | Les routes inconnues affichent une page d’erreur utile, des options de reprise et `noindex, follow`; aucune page blanche. | P1 |
| ROUTE-07 | Les titres, attributs de page, styles partagés et initialisation JavaScript de la vue sont conservés. | P0 |
| ROUTE-08 | Les liens externes, `mailto`, ancres, `target`, `download` et clics avec modificateurs ne sont pas interceptés. | P0 |
| ROUTE-09 | Un échec de chargement d’une vue produit un état d’erreur compréhensible. | P1 |
| ROUTE-10 | Apache exclut `/api`, les fichiers existants et les ressources statiques de la règle de repli. | P0 |

## 7. Exigences non fonctionnelles

- **Sécurité :** n’accepter que les routes d’une table blanche; ne jamais transformer l’URL en chemin de fichier arbitraire. Le routeur ne construit pas les vues depuis les données API et ne touche pas aux règles d’authentification. Ne pas ajouter de données sensibles à l’URL ou à l’historique.
- **Accessibilité :** les ancres restent de vrais liens avec `href`; les changements de route déplacent le focus vers le contenu principal; le titre du document suit la vue; le message d’erreur expose `role="alert"`.
- **Compatibilité :** code JavaScript sans framework, cohérent avec le front existant; retour natif pour les liens non pris en charge.
- **Performance :** charger uniquement le module JavaScript de la vue demandée; utiliser le cache HTTP statique du serveur; éviter les requêtes API supplémentaires causées par le routeur.
- **Maintenabilité :** une table de routes explicite; le mapping route → module JavaScript de vue n’est pas construit depuis l’entrée utilisateur. Après toute modification d’un gabarit source, exécuter `python projet/front/scripts/build-views.py` et committer les modules générés.
- **Fiabilité :** ignorer la réponse d’une navigation lente si une navigation plus récente a déjà commencé.

## 8. Critères d’acceptation

La fonctionnalité est acceptée lorsque les tests suivants réussissent sur Apache (idéalement depuis `sae-client`) :

1. `GET /`, `/contact`, `/docs`, `/offres`, `/serveurs`, `/domaines`, `/espace-client` et `/espace-client/tableau-de-bord` renvoient la coquille HTML sans erreur serveur.
2. Une visite directe puis un rechargement de chaque route affichent la vue correspondante, sans 404 ni ressource CSS/JS manquante.
3. Cliquer sur chacun des sept liens du menu conserve le chemin propre; la vue et le lien actif correspondent à la page affichée.
4. Cliquer précédent/suivant restaure la bonne page et l’URL associée.
5. Les liens API `/api/...` répondent toujours comme avant; aucune règle SPA ne détourne l’API.
6. Connexion, tableau de bord, catalogue dynamique, vérification de domaine, modal serveur, recherche, thème, ancres Docs, liens e-mail et footer sont retestés après navigation SPA.
7. Une ressource de vue en erreur affiche un message; un chemin inconnu affiche la page de récupération (message clair, recherche locale dans les destinations, accès rapides et contact support) et porte `noindex, follow`.
8. La console ne contient pas d’exception non gérée et les navigations n’ajoutent pas de 404 d’actifs.
9. Les URL `.html` historiques répondent par une redirection vers leur URL canonique; aucune page métier HTML n’est renvoyée par ces chemins.
10. Aucun PHP de rendu de page ni framework n’a été ajouté.

## 9. Plan de tests

- **Unitaires/automatisés :** normalisation des alias; correspondance routes; route inconnue; décision d’intercepter ou non les liens; génération/chargement de chemins source.
- **Navigateur :** accès initial, clic, deux navigations, back/forward, rechargement sur route imbriquée, ancre, lien externe, Cmd/Ctrl-clic, route inexistante et chargement interrompu.
- **Régression fonctionnelle :** accueil/offres, serveurs/modal, domaines/API, Docs/sommaire, Contact/FAQ, connexion et tableau de bord après transitions SPA, et états thème clair/sombre.
- **Serveur :** configuration Apache `configtest`; statut HTTP et type de contenu pour les routes propres, `/api` et les ressources réelles; réponse 404 pour une ressource statique réellement absente.
- **Responsive/accessibilité :** largeurs mobile et desktop, ordre de tabulation, focus après route, titre et annonces de page.

Un smoke test Playwright terminal est fourni dans `tests/browser/test_spa_router.py`; il vérifie les accès directs, les sept liens du menu un par un (WEB-02), les titres, l’historique SPA, l’accès dashboard sans session et, si `SAE_TEST_EMAIL` et `SAE_TEST_PASSWORD` sont définis localement, la conservation d’une session après rechargement (WEB-16), les anciennes URL, les erreurs console/réseau, le refus du gabarit source, `/api/csrf` et WEB-15 : message « Page introuvable », absence de contenu d’accueil et de fuite de chemins internes, recherche de reprise, footer partagé et bouton de recherche lisible. Le test accepte le statut 200 du fallback SPA ou 404 si le serveur le fournit. Ne pas inscrire ni partager les identifiants de recette. Installation et exécution :

```bash
python -m pip install -e '.[browser-test]'
python -m playwright install chromium
SAE_BASE_URL=http://datamining.sae.fr python tests/browser/test_spa_router.py
# Pour voir le navigateur : ajouter --headed
```

Les tests locaux ne valent pas preuve du déploiement distant. Consigner séparément navigateur, VM, date, résultat API simulé/réel et sortie console dans `projet/tests-manuels/MATRICE_EXECUTION.csv`.

## 10. Déploiement, retour arrière et exploitation

1. Sauvegarder la configuration Apache actuelle et vérifier qu’`mod_rewrite` est actif (`a2enmod rewrite`).
2. Déployer les fichiers front avec la procédure existante.
3. Exécuter `apache2ctl configtest`; ne recharger Apache que si la validation réussit.
4. Tester une route directe, un actif, une ancienne URL `.html` et `/api` depuis le client.
5. En cas d’échec, restaurer l’ancienne `index.html` et retirer les règles de redirection/fallback ainsi que le script d’entrée; les pages source `.html` permettent de revenir au fonctionnement multipage.

Exemple de vérification après déploiement :

```bash
curl -sS -o /dev/null -w '%{http_code} %{content_type}\n' http://datamining.sae.fr/contact
curl -sS -o /dev/null -w '%{http_code} %{content_type}\n' http://datamining.sae.fr/assets/js/router.js
curl -sS -o /dev/null -w '%{http_code} %{content_type}\n' http://datamining.sae.fr/api/csrf
```

## 11. Risques et mesures

| Risque | Mesure |
| --- | --- |
| Route directe renvoie 404 | Réécriture Apache ciblée vers la coquille, test de toutes les routes. |
| `/api` ou fichiers CSS/JS capturés par le fallback | Exclusions explicites et tests HTTP. |
| Scripts d’une vue non initialisés ou doublés | Réexécution ordonnée des scripts de la source, tests de régression et écouteurs limités aux éléments de vue. |
| Navigation précédente/suivante désynchronisée | Gestion dédiée de `popstate` et tests navigateur. |
| URL relative cassée sous `/espace-client` | Employer des chemins absolus pour les actifs et utiliser uniquement les chemins de modules déclarés dans la table blanche. |
| Soft 404 : la coquille SPA inconnue peut être servie en HTTP 200 | Le routeur ajoute `noindex, follow` à l’état inconnu. Retourner un vrai 404 au niveau HTTP reste une amélioration serveur à planifier si l’indexation publique devient un objectif. |
| Fausse impression de rendu sans HTML serveur | Documenter que le serveur sert toujours une coquille et des ressources statiques; seul PHP demeure API. |
| Contenu inaccessible sans JavaScript / SEO limité | Conserver les fichiers HTML historiques et réévaluer pré-rendu/SSR seulement si une exigence le demande. |

## 12. Sources publiques consultées

- MDN, **Working with the History API** — usage de `pushState`, état de navigation et `popstate` : https://developer.mozilla.org/en-US/docs/Web/API/History_API/Working_with_the_History_API
- MDN, **Hash routing** — distinction entre routes hash et History API, et limites du mode hash : https://developer.mozilla.org/en-US/docs/Glossary/Hash_routing
- Apache HTTP Server, **mod_rewrite** — réécriture côté serveur : https://httpd.apache.org/docs/2.4/mod/mod_rewrite.html
- Google Search Central, **Custom 404 pages** — message explicite, cohérence visuelle, recherche et liens de récupération : https://developers.google.com/search/docs/crawling-indexing/custom-404-pages
- Google Search Central, **JavaScript SEO basics** — stratégies pour éviter les soft 404 dans une SPA, dont `noindex` côté client : https://developers.google.com/search/docs/crawling-indexing/javascript/javascript-seo-basics

Ces références définissent les primitives du navigateur, les responsabilités du serveur et les principes appliqués à la page d’erreur. La spécification reste adaptée au projet (Apache, front statique et API PHP séparée) et n’est pas une copie d’un guide tiers.
