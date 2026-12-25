# Audit de l’architecture PHP — DataMining

**Audit initial :** 20 décembre 2026

**Mise à jour documentaire :** 24 décembre 2026, après les commits PHP templates/partiels du 24/12; vérifier le déploiement séparément.
**Référence du sujet :** `cahier-des-charges/Cahier_des_charges_SAE_S3.01_DataMining.md`  
**Périmètre :** architecture du dépôt `projet/back/` et son intégration avec `projet/front/`.

> Audit statique du code et des documents du dépôt, adapté à une SAÉ. Il vérifie l’adéquation visible avec les exigences écrites; ce n’est ni une note officielle du professeur ni une preuve de qualité d’exécution. Aucun test n’a été lancé spécialement pour cet audit.

## Verdict

**À la suite de la réponse du professeur, les pages principales sont maintenant rendues par des templates PHP côté serveur**, sans framework. `PageController` sélectionne les vues autorisées et `Core/View.php` les rend. Le JavaScript reste chargé pour l’interactivité et l’API REST JSON, mais il ne choisit plus ni ne génère les pages initiales.

La réponse du professeur reçue par courriel le 23 décembre 2026 précise : « Dans un modèle MVC traditionnel les vues/templates doivent être sur le serveur, soit le backend. » Cette implémentation répond à cette interprétation. La rewrite Apache et l’accès aux routes/pages doivent encore être vérifiés sur les environnements déployés.

**Conclusion courte :** MVC PHP avec templates serveur mis en place, sans framework; des requêtes SQL directes dans certains contrôleurs restent à améliorer séparément.

## Ce que demande explicitement le sujet

Le cahier des charges fixe notamment :

- architecture MVC et **aucun framework** (`Cahier_des_charges_SAE_S3.01_DataMining.md`, sections 1, 2 et 5) ;
- serveur Apache/PHP et base MySQL ou PostgreSQL ;
- application client, espace administrateur et provisioning des services ;
- cible SMART « 100 % MVC, 0 framework ».

Le sujet ne définit pas, dans les passages examinés, une obligation de vues `.php` rendues côté serveur. L’interprétation doit donc être expliquée au professeur plutôt que supposée.

## Architecture réellement observée

```text
Navigateur
  ├─ GET /, /offres, /espace-client/... → Apache rewrite → /api/pages/{page}
  │                                      → PageController → View::render()
  │                                      → back/app/Views/pages/*.php → HTML
  ├─ CSS/JS natifs servis comme ressources statiques
  └─ fetch same-origin /api/* → Router → contrôleurs API → modèles/services → PDO
```

Les templates PHP sont la source rendue pour les routes de pages; les anciennes pages HTML du front sont conservées comme références éditoriales mais leurs URL redirigent vers les routes MVC et elles ne constituent plus le fallback public.


| Rôle architectural | Éléments réellement livrés | Évaluation |
|---|---|---|
| **Vue** | Templates PHP `projet/back/app/Views/pages/*.php`, sélectionnés par `PageController`; CSS/JavaScript natifs servis depuis `projet/front/assets/`. | HTML initial rendu côté serveur; JS ajouté pour les interactions et les appels API. Les sources HTML historiques sont redirigées et ne sont plus le fallback des pages. |
| **Contrôleur** | `back/public/index.php` déclare les routes; `Core/Router.php` distribue les requêtes; `Controllers/*` traitent les entrées et produisent des réponses JSON. | La responsabilité de traitement HTTP est identifiable. |
| **Modèle / données** | `Models/*`, `Core/Model.php`, `Core/Database.php`, PDO et schéma MariaDB. | Accès DB principalement regroupé dans les modèles, avec des exceptions signalées plus bas. |
| **Services métier** | `Services/Provisionner.php`, `FacturePdf.php`, `FactureNotification.php`. | Des responsabilités réutilisables sont séparées, mais l’orchestration n’est pas entièrement déplacée hors des contrôleurs. |
| **Frameworks** | Routeur, autoloader, requête, réponse et base sont écrits dans le projet. JavaScript natif. Les outils Composer/npm sont essentiellement des outils de développement; TCPDF est une bibliothèque, pas un framework MVC. | La contrainte « sans framework » paraît respectée d’après les fichiers examinés. |

### Points positifs

- Le flux HTTP est lisible : route → contrôleur → modèle/service → réponse JSON.
- Les responsabilités de base sont nommées et séparées en dossiers `Core`, `Controllers`, `Models` et `Services`.
- L’API ne confond pas les requêtes HTTP avec les requêtes PDO; les classes `Request`, `Response`, `Router` et `Database` posent des frontières utiles.
- Le front et le backend communiquent par un contrat JSON explicite; ils partagent l’origine de déploiement et ne nécessitent pas un framework JavaScript.
- Le choix technique est cohérent avec une SAÉ imposant PHP et l’absence de framework. Il n’est pas nécessaire d’ajouter Laravel/Symfony pour « faire plus MVC »; cela contredirait la contrainte du sujet.

## Écarts de conception et risques de présentation

### 1. Rendu serveur conforme à l’interprétation reçue

`PageController` applique une liste blanche de pages et appelle `View::render()` sur des vues PHP dans `back/app/Views/pages/`. L’Apache front redirige les routes publiques vers cette action; l’API JSON est conservée sous `/api/*`. La vérification restante est une recette HTTP sur Apache de déploiement, notamment les routes profondes et les chemins d’assets.

### 2. Quelques contrôleurs dépassent le rôle de contrôleur

- `OrderController::create()` orchestre la transaction, la création de commande, le provisioning, la facture et le PDF. C’est beaucoup de logique métier dans un contrôleur; un `OrderService` ou `CheckoutService` isolerait mieux le cas d’usage.
- `AdminManagementController` et `AdminInvoiceController` contiennent des requêtes SQL directement, alors que la plupart des autres accès passent par les modèles.
- La route de recherche dans `back/public/index.php` exécute elle-même une requête SQL dans une closure de routage, au lieu de déléguer à un contrôleur et un modèle/service.

Pour une SAÉ, ce sont des **améliorations de séparation**, pas une preuve que le projet n’est pas du MVC.

### 3. Couplage direct et tests

Le routeur instancie les contrôleurs, et ceux-ci instancient directement les modèles/services; les modèles récupèrent la base via `Database::instance()`. Il n’y a pas de conteneur d’injection de dépendances. C’est simple et acceptable pour un petit projet, mais cela rend les tests unitaires fins et le remplacement de dépendances plus difficiles.

### 4. Le modèle générique est pratique mais peu contraint

`Core/Model.php` construit les noms de colonnes de `create()` et `update()` à partir des clés du tableau fourni. Les valeurs restent paramétrées, mais les identifiants SQL ne peuvent pas être traités comme des paramètres PDO; les clés doivent donc rester contrôlées par le code. Une liste autorisée de colonnes par modèle serait plus robuste.

### 5. La documentation cible parfois une architecture plus complète que le code livré

`cahier-des-charges/docs/ARCHITECTURE.md` décrit une cible et certains détails datent d’un état antérieur. Au commit actuel, les pages PHP sont rendues côté serveur; les routes API renvoient du JSON. `Provisionner.php` crée des services applicatifs en base, tandis que la portée d’exécution système doit être décrite selon les scripts/passerelles et recettes réellement utilisés. Le paiement est explicitement simulé. Les extensions admin, notifications et avoirs sont aussi introduites par migrations séparées.

Pour le rapport, distinguer **cible**, **code livré**, **test rapporté** et **effet effectivement observé dans l’environnement**. Le statut d’une fonctionnalité en base ne prouve pas automatiquement la création d’une ressource système externe.

## Est-ce ce que veut le professeur ?

| Critère du sujet | État dans le dépôt | Avis |
|---|---|---|
| PHP côté serveur | API PHP avec routeur et contrôleurs maison. | **Oui.** |
| Aucun framework applicatif | Pas de framework PHP ou JS repéré; structure maison. | **Oui, d’après le dépôt examiné.** |
| Séparation Modèle / Contrôleur | Classes dédiées et flux HTTP identifiable, avec quelques accès SQL directement dans les contrôleurs/routeur. | **Oui dans l’ensemble; séparation perfectible.** |
| Présence d’une Vue | Templates PHP sous `back/app/Views/pages/`, plus CSS/JavaScript natifs sous `front/`. | **Oui, les vues initiales sont rendues par PHP; le JS assure les interactions.** |
| MVC PHP avec templates côté serveur | `PageController` sélectionne les vues autorisées et `Core/View.php` les rend; les routes API restent JSON. | **Présent dans l’état courant du dépôt. La séparation demeure perfectible dans quelques contrôleurs/routes.** |
| « 100 % MVC » comme indicateur | Le dépôt a une séparation MVC adaptée, mais des exceptions existent. | **Défendable comme MVC orienté API; ne pas affirmer « MVC strict parfait ».** |

Mon estimation prudente : **le cœur de l’exigence est probablement satisfait**, surtout le « PHP sans framework » et les responsabilités distinctes. Le risque académique principal est une différence d’interprétation sur le mot « MVC », puis l’écart entre l’architecture cible et le provisioning réellement livré. Je ne peux pas garantir la note ou l’interprétation personnelle du professeur sans son barème détaillé.

## Recommandations avant la soutenance

1. **Présenter un schéma réel**, pas seulement le schéma cible : navigateur/vue → API PHP → routeur → contrôleur → modèle/service → MariaDB.
2. Dire explicitement : « Les pages sont des templates PHP rendus côté serveur; JavaScript natif gère les interactions et appelle l’API REST JSON; le backend suit une architecture MVC maison sans framework. »
3. Montrer un parcours de code concret, par exemple `POST /api/cart` : route dans `public/index.php`, dispatch par `Router`, validation/authentification dans `CartController`, lecture `Offre`, écriture de session, réponse JSON consommée par `front/assets/js/api.js`.
4. Présenter `PageController` et `Core/View.php` comme composants actifs des routes de pages PHP. Le rendu initial vient du serveur; les interactions riches sont côté navigateur.
5. Corriger ou annoter `cahier-des-charges/docs/ARCHITECTURE.md` pour séparer « cible du cahier des charges » et « état livré ».
6. Comme petite amélioration de code, déplacer les requêtes d’administration et la logique de commande hors des contrôleurs vers des modèles/services dédiés, sans ajouter de framework.
7. Garder les limites fonctionnelles visibles : paiement simulé, provisioning système partiellement simulé, transports mail/backup à valider sur l’infrastructure. Ne pas confondre conformité MVC et réalisation complète du cahier des charges.

## Références locales examinées

- `cahier-des-charges/Cahier_des_charges_SAE_S3.01_DataMining.md` — exigences MVC, PHP, absence de framework et critères d’acceptation.
- `cahier-des-charges/docs/ARCHITECTURE.md` — architecture cible, à distinguer de l’état livré.
- `cahier-des-charges/docs/benchmarks/BENCHMARK_MVC.md` — analyse qualitative qui décrit déjà l’application comme une API PHP maison structurée autour de contrôleurs et modèles, avec représentation JSON.
- `projet/README.md` et `projet/DOC.md` — structure, API et limites réelles.
- `projet/back/public/index.php`, `app/Core/*`, `app/Controllers/*`, `app/Models/*`, `app/Services/*` — implémentation observée.
- `projet/front/` — assets CSS/JavaScript natifs; les templates PHP actifs résident sous `projet/back/app/Views/pages/`.
