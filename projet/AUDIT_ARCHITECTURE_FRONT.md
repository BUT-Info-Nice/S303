# Note d’architecture du front-end

> **Mise à jour du 23 décembre 2026 — décision du professeur :** il a confirmé que, dans un MVC traditionnel, les vues/templates doivent se trouver dans le backend. L’implémentation a donc été modifiée : Apache route désormais les pages vers `PageController` et les templates PHP sous `projet/back/app/Views/pages/`. Le JavaScript reste pour l’interactivité et les appels API. Les passages ci-dessous décrivant les pages comme vues publiques uniquement statiques/SPA sont l’état historique antérieur à cette correction; la recette HTTP Apache reste à exécuter. Voir [`tests-manuels/RECETTE_MVC_TEMPLATES_SERVEUR.md`](./tests-manuels/RECETTE_MVC_TEMPLATES_SERVEUR.md).

**Projet :** DataMining — SAE S3.01  
**Périmètre :** `projet/front/`  
**But :** décrire le front réellement présent et proposer une organisation compréhensible, sans framework, adaptée au cahier des charges.

## Conclusion

Le cahier des charges demande des vues HTML/CSS, indique JavaScript/jQuery comme optionnel et interdit les frameworks. Il ne prescrit pas une arborescence précise ni une bibliothèque front-end obligatoire.

Le front livré est une application web en HTML, CSS et JavaScript natifs. Il est séparé du backend PHP et consomme son API REST JSON par `fetch`. Cette séparation est cohérente avec le sujet si la Vue est comprise au niveau de l’application complète : les vues sont affichées dans le navigateur, tandis que le PHP expose les données et les opérations. Ce n’est pas un rendu de vues HTML par PHP.

L’organisation actuelle est déjà modulaire. Il n’est pas nécessaire d’ajouter un framework ni de réécrire le front. Les priorités sont de préserver les responsabilités séparées, clarifier le rôle des dossiers `pages/` et `views/`, et vérifier que la documentation reflète bien le code réellement utilisé.

## Organisation observée

```text
projet/front/
├── index.html, offres.html, domaines.html, contact.html, docs.html, serveurs.html
├── client/                         # pages de connexion, inscription, commande, espace client
├── admin/                          # console d’administration
├── templates/                      # gabarits HTML (ex. accueil)
├── assets/
│   ├── css/
│   │   ├── design-system.css       # tokens et composants visuels partagés
│   │   └── pages.css               # styles des pages
│   └── js/
│       ├── api.js                  # client des routes de l’API
│       ├── api/validation.js       # validation liée aux échanges/API
│       ├── app.js                  # point d’entrée / interactions communes
│       ├── app/                    # démarrage, overlays, recherche, onglets, thème
│       ├── components/             # éléments d’interface réutilisables
│       ├── pages/                  # comportements de pages
│       ├── views/                  # rendu / construction des vues
│       └── router.js               # navigation côté navigateur
├── scripts/build-views.py          # outil de génération des vues
└── admin/                          # console séparée du parcours client
```

Les fichiers HTML chargent la présentation et les scripts nécessaires. Le JavaScript gère les interactions, certaines vues et les requêtes réseau. Le client API centralise les appels au backend, lequel renvoie des réponses JSON. Le front ne doit pas accéder directement à la base de données.

> Cette note décrit les dossiers/fichiers repérés dans le dépôt. Elle ne prétend pas que chaque fichier du répertoire est utilisé sur toutes les pages. Pour une soutenance, montrer une page et suivre ses scripts effectivement chargés dans le navigateur.

## Responsabilités conseillées

| Partie | Responsabilité | À éviter |
|---|---|---|
| HTML | Structure sémantique des pages et points d’ancrage de l’interface. | Dupliquer inutilement de gros blocs de navigation/pied de page. |
| CSS | Design system, composants communs et styles propres aux pages. | Styles globaux contradictoires ou règles répétées sans raison. |
| `api.js` | Encapsuler `fetch`, les chemins `/api`, les en-têtes, les erreurs et le décodage JSON. | Répartir des appels HTTP similaires dans chaque vue. |
| `pages/` | Écoute des événements et orchestration propre à une page (chargement, soumission, états). | Y recopier toutes les fonctions partagées ou les détails de rendu. |
| `views/` | Générer/mettre à jour la représentation DOM des données. | Y placer accès DB, logique d’autorisation ou règles métier serveur. |
| `components/` | Petits éléments d’interface réutilisables, si leur réutilisation est réelle. | Créer une abstraction pour un seul élément trivial. |
| `router.js` | Navigation navigateur entre les vues, si le front fonctionne en SPA. | Mélanger routage serveur PHP et navigation navigateur sans préciser leur rôle respectif. |
| `app/` | Initialisation et interactions transverses communes. | Accumuler toute la logique du site dans un fichier global unique. |
| `admin/` / `client/` | Regrouper les pages de zones fonctionnelles distinctes. | Considérer la séparation d’interface comme une protection d’accès : les droits doivent être contrôlés par l’API. |

## Architecture recommandée pour ce projet

Pour ce projet de taille étudiante, garder une structure légère et explicite :

```text
front/
├── pages HTML (ou points d’entrée existants)
├── admin/
├── client/
└── assets/
    ├── css/
    │   ├── design-system.css
    │   └── pages.css
    └── js/
        ├── api.js                 # transport et gestion des erreurs API
        ├── app.js                 # initialisation partagée
        ├── router.js              # seulement si navigation SPA nécessaire
        ├── components/            # interface partagée
        ├── pages/                 # contrôleurs d’interaction côté navigateur
        ├── views/                 # rendu DOM
        └── utils/                 # helpers réellement partagés
```

Le flux de données recommandé est :

```text
Interaction utilisateur
  → script de page
  → api.js (fetch)
  → API PHP /api/*
  → réponse JSON
  → script de page
  → fonction de vue et DOM
```

Le navigateur ne remplace pas les contrôles du serveur : validation, authentification, autorisations et règles sensibles doivent être vérifiées côté PHP même si une vérification ergonomique est faite côté front.

### Choix SPA ou pages HTML multiples

Les deux choix sont possibles avec HTML/CSS/JS natifs :

- **Pages HTML multiples** : simples à comprendre et à servir; bon choix si la navigation est principalement traditionnelle.
- **SPA avec routeur JS** : navigation sans rechargement et vues générées côté navigateur; justifiée si c’est le fonctionnement actuel et si les routes directes/rechargements sont correctement gérés.

Le dépôt combine des fichiers HTML d’entrée et un routeur/vues JavaScript. Ce n’est pas en soi une erreur, mais il faut documenter clairement le rôle de chacun et éviter qu’une même page ait deux systèmes de rendu concurrents.

## Évaluation par rapport au cahier des charges

| Exigence | Observation | Conclusion |
|---|---|---|
| HTML/CSS pour les vues | Pages HTML et feuilles CSS présentes. | Conforme à la technologie indiquée. |
| JavaScript | JavaScript natif utilisé pour interactions et API. Le sujet le présente comme optionnel/utile. | Autorisé; aucun framework nécessaire. |
| Aucun framework | Organisation en fichiers et modules du projet; pas de framework front-end applicatif repéré. | Semble conforme au dépôt examiné. |
| Architecture MVC | Vue dans le navigateur, contrôleurs et modèles dans le backend PHP, API JSON entre les deux. | Défendable comme MVC au niveau du système; pas comme MVC serveur avec templates PHP. À faire confirmer si le professeur entend une définition stricte. |
| Structure des dossiers | Le cahier des charges n’impose pas de noms de dossiers. | La structure actuelle est un choix d’implémentation, pas une exigence scolaire explicite. |

## Conseils avant présentation

1. Expliquer que **la Vue correspond au front HTML/CSS/JS**, et que celui-ci consomme l’API PHP en JSON.
2. Montrer un parcours réel et court : page HTML → script de page → `api.js` → route `/api/...` → mise à jour de la vue avec la réponse.
3. Préciser que JavaScript est utilisé sans framework; ne pas appeler la Vue « template PHP ».
4. Vérifier pour une page donnée quels scripts sont effectivement inclus et chargés; cette note ne remplace pas un test d’exécution navigateur.
5. Garder `api.js` comme point central des appels HTTP, et ne pas stocker les règles d’accès uniquement côté client.
6. Ne pas réorganiser tous les fichiers juste pour suivre un modèle générique : améliorer uniquement les doublons ou responsabilités confuses identifiés dans le code.

## Références du dépôt

- `cahier-des-charges/Cahier_des_charges_SAE_S3.01_DataMining.md` — sections technologies, architecture, livrables et critères d’acceptation.
- `projet/README.md` — aperçu du front, relations front/back et parcours.
- `projet/front/` — implémentation HTML/CSS/JavaScript.
- `projet/AUDIT_ARCHITECTURE_PHP.md` — audit du backend PHP et interprétation MVC du système complet.
