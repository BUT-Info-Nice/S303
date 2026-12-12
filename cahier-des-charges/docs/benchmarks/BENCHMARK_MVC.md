# Benchmark décisionnel de l’architecture MVC du projet

> **Projet :** SAÉ S3.01 — Société de Data Mining
> **Date d’évaluation :** 11 décembre 2026
> **Périmètre :** API PHP de `projet/back/` et son contrat avec le front statique
> **Nature :** benchmark architectural multicritère, et non mesure de charge ou certification

---

## Synthèse exécutive

Le choix d’une architecture **inspirée de MVC** est pertinent pour ce projet : le sujet impose PHP et l’absence de framework, et l’application dispose de rôles repérables pour les routes/contrôleurs, les modèles PDO et quelques services métier. Le code n’est toutefois **pas un MVC serveur classique complet** : le backend est une API REST JSON, le front est un ensemble de pages statiques séparées, et aucun template PHP de `app/Views/` n’est présent ou rendu. La classe `View` existe, mais elle n’est pas appelée dans le backend. La description la plus exacte est donc : **API PHP maison structurée autour de contrôleurs et modèles, avec représentation JSON** — ou **MVC adapté à une API REST**.

La grille de ce document donne à la version actuelle **67,4/100 sur les critères évaluables**. Ce chiffre est une appréciation argumentée, dépend de la grille définie ici et ne constitue ni une note officielle ni une mesure objective universelle. La dimension performance, pondérée à 8 %, est **non mesurée** et n’est pas incluse dans le dénominateur. Aucun gain de vitesse ne peut donc être attribué à MVC.

**Décision :** conserver la structure MVC sans framework, conformément au cadre du projet, mais l’améliorer par petites étapes : déplacer la recherche SQL hors du point d’entrée, alléger l’orchestration de `OrderController`, expliciter la représentation JSON et faciliter l’injection des dépendances pour les tests.

---

## 1. Question évaluée, périmètre et limites

### Question

> Pour cette application PHP sans framework, MVC est-il un choix adapté et la séparation est-elle effectivement respectée ? Quels compromis présente-t-il par rapport à des architectures voisines, selon une grille transparente ?

### Inclus

- le backend PHP dans `projet/back/` : routeur, contrôleurs, modèles, services, accès PDO, réponses JSON et tests présents dans le dépôt ;
- la frontière avec le front statique, qui appelle l’API par `fetch` ;
- le choix architectural actuel comparé à des scénarios alternatifs applicables au même projet.

Le dépôt contient aussi [`BENCHMARKS.md`](BENCHMARKS.md), consacré à la pile technologique générale ; ses chiffres ne sont pas repris ici comme preuves de l’effet MVC.

### Exclus

- la performance comparative mesurée de plusieurs implémentations MVC ;
- l’audit exhaustif de sécurité ou la certification ISO/OWASP ;
- le benchmark des VM, de QEMU, de VirtualBox, d’Apache ou du SGBD ;
- toute conclusion sur une architecture qui n’a pas été codée et exécutée dans des conditions contrôlées.

Le dépôt ne contient qu’une implémentation de l’API. Une comparaison de temps de réponse entre MVC, une architecture en couches et un monolithe procédural **n’a pas été exécutée**. Les scores d’alternatives plus loin sont des projections de conception, pas des résultats expérimentaux. Les dimensions de qualité sont inspirées du modèle de qualité ISO/IEC 25010:2023, puis adaptées aux contraintes et aux preuves disponibles dans ce projet [4].

---

## 2. Architecture effectivement observée dans le dépôt

### 2.1 Parcours d’une requête

```mermaid
flowchart LR
    U[Pages HTML et JavaScript] -->|fetch /api/*| E[public/index.php]
    E --> R[Router]
    R --> C[Controllers]
    C --> M[Models]
    C --> S[Services]
    S --> M
    M --> D[(Database / PDO)]
    C --> J[Response::json]
    J --> U
```

Ce diagramme décrit le chemin principal observé. Il ne signifie pas que toute la logique respecte strictement une direction unique : par exemple, la route `/search` exécute une requête SQL directement depuis une fermeture enregistrée dans `public/index.php`.

### 2.2 Inventaire factuel

| Élément | Constat dans le dépôt | Interprétation pour l’évaluation |
| --- | --- | --- |
| Point d’entrée | `projet/back/public/index.php` | Enregistre **21 routes**, prépare l’authentification et délègue le dispatch. |
| Routage | `projet/back/app/Core/Router.php` | Convertit les routes et appelle une méthode de contrôleur ou une fermeture. |
| Contrôleurs | **7** fichiers dans `app/Controllers/` | Organisés par cas fonctionnel : auth, offres, panier, commandes, etc. |
| Modèles | **6** fichiers dans `app/Models/` | Accès et opérations sur clients, offres, commandes, factures, services et domaines. |
| Services | **2** fichiers dans `app/Services/` | Provisionnement et génération PDF. |
| Noyau | **9** fichiers dans `app/Core/` | Requête, réponse, routeur, PDO, base `Model`/`Controller`, auth et sécurité. |
| Rendu PHP | `Core/View.php`, mais aucun `app/Views/` et aucun appel à `View::render()` dans `projet/back/` | Le rendu HTML serveur n’est pas utilisé. Les contrôleurs construisent des représentations JSON via `Response`. La documentation conceptuelle `cahier-des-charges/docs/ARCHITECTURE.md` décrit encore des vues HTML ; elle doit être alignée sur le code. |
| Front | `projet/front/`, appels `fetch` dans `assets/js/api.js` | Le navigateur constitue une couche de présentation distincte de l’API PHP. |
| Tests | 20 méthodes de contrat API, 23 méthodes de sécurité et 7 méthodes d’intégration présentes | La présence des tests est une preuve de vérifiabilité, pas une preuve qu’ils passent. Les suites n’ont pas été exécutées : l’environnement de rédaction ne fournit pas la commande `php` (`php: command not found`). Une partie des tests d’intégration dépend aussi d’une base disponible. |

Le projet se déclare lui-même comme un backend « PHP MVC maison, sans framework » et présente l’absence de framework comme une contrainte du sujet [preuves locales : `projet/README.md`, `projet/DOC.md`].

### 2.3 Exemple de séparation observée

- `Request` encapsule certaines données HTTP ; `Router` associe route et handler ; `Response::json()` centralise le statut et le type de contenu.
- Les contrôleurs délèguent de nombreuses lectures/écritures aux modèles et certains traitements à `Provisionner` ou `FacturePdf`.
- `Model::query()` utilise PDO préparé ; `Database` configure `PDO::ATTR_EMULATE_PREPARES` à `false`.
- `Controller` centralise des contrôles d’authentification et de CSRF, réutilisés par les actions concernées.
- À l’inverse, `/search` contient la requête SQL et son filtrage dans `public/index.php`. `OrderController::create()` coordonne panier, commande, paiement simulé, provisionnement, facture, génération PDF et vidage du panier. Plusieurs contrôleurs construisent directement leurs dépendances avec `new`, et les modèles récupèrent une connexion via un singleton `Database`.

Ces constats décrivent le code audité ; ils ne signifient pas à eux seuls qu’une vulnérabilité ou un défaut fonctionnel a été démontré.

---

## 3. Ce que signifie « MVC » dans ce benchmark

Le document originel de Trygve Reenskaug décrit les modèles comme une représentation du domaine, les vues comme une représentation de ce modèle, et les contrôleurs comme le lien qui traduit les actions de l’utilisateur en interactions avec le système [1]. Cette conception était liée à une interface interactive.

Pour les applications web, le terme MVC recouvre plusieurs variantes. Martin Fowler insiste sur cette diversité et sur la séparation entre présentation et logique métier ; son article précise lui-même qu’il s’agit d’un texte exploratoire, non exhaustif et non normatif [2]. La documentation Symfony illustre une variante web dans laquelle une route appelle un contrôleur recevant une requête et retournant une réponse, qui peut être du HTML, du JSON ou un autre contenu [3]. Cette référence explique le vocabulaire web ; elle ne signifie pas que le projet utilise Symfony. La PSR-7 définit des interfaces interopérables pour représenter les messages HTTP request/response [8] ; elle peut inspirer une frontière de transport, mais ne définit pas MVC et n’est pas une obligation pour ce projet.

Pour évaluer ce dépôt, les rôles sont donc interprétés ainsi :

| Rôle | Sens retenu pour l’API | Application constatée |
| --- | --- | --- |
| **Modèle** | Données, accès à la persistance et opérations du domaine | Classes `Models/*` et base `Core/Model.php`, reposant sur PDO. |
| **Contrôleur** | Adaptation de la requête HTTP au cas d’usage, puis choix du résultat HTTP | Classes `Controllers/*`, routeur et handlers déclarés dans `public/index.php`. |
| **Vue / représentation** | Forme présentée au consommateur | JSON produit par `Response::json()` et consommé par le JavaScript ; pas de template PHP serveur distinct. |
| **Services applicatifs** | Coordination d’une opération dépassant une lecture CRUD | `Provisionner` et `FacturePdf`, avec une partie de l’orchestration encore dans le contrôleur de commandes. |

**Conclusion terminologique :** « MVC adapté à une API REST » est défendable si l’on considère JSON comme la représentation renvoyée. « MVC serveur strict avec vues PHP » ne décrit pas le dépôt actuel. Cette distinction évite de noter le projet sur la présence de templates qu’il n’a pas besoin d’utiliser.

---

## 4. Méthode et grille d’évaluation

### 4.1 Échelle commune

| Note | Ancrage observable |
| ---: | --- |
| **0** | Critère absent, contradictoire avec l’objectif, ou risque majeur constaté. |
| **1** | Très faible : responsabilité largement mélangée ou exigence principalement non satisfaite. |
| **2** | Partiel : quelques éléments existent, mais la séparation ou la preuve est insuffisante. |
| **3** | Acceptable : le critère est reconnaissable et utile, avec des limites concrètes. |
| **4** | Fort : séparation cohérente, contrôles ou tests substantiels, faibles exceptions. |
| **5** | Excellent pour le périmètre : séparation démontrée et vérifiée de façon reproductible. |
| **N/M** | Non mesuré : aucune donnée suffisante. Ce n’est pas un zéro et le critère est exclu du dénominateur. |

Les scores de conception ne sont pas des niveaux de conformité à ISO/IEC 25010 ou OWASP ASVS. Ils servent à comparer les choix selon le même barème. Les exigences de sécurité doivent être vérifiées séparément ; MVC n’apporte pas, par son seul nom, une garantie de sécurité [5].

### 4.2 Critères, poids et éléments à examiner

Les poids totalisent **100 points**. La pondération est spécifique à la SAÉ : respect des contraintes, séparation et vérifiabilité pèsent plus que la performance brute, qui n’est pas une promesse intrinsèque de MVC.

| ID | Critère | Poids | Question d’évaluation / preuve attendue | Pourquoi ce poids ? |
| --- | --- | ---: | --- | --- |
| C1 | Adéquation au sujet et aux contraintes | **12** | PHP requis ? Framework interdit ? Architecture déclarée cohérente avec le code ? | Les contraintes du sujet sont des critères d’acceptation décisifs ; une architecture non admissible ne convient pas, même si elle est élégante. |
| C2 | Séparation modèle, contrôleur et représentation | **14** | Chaque rôle a-t-il une responsabilité identifiable ? Les vues/représentations sont-elles isolées ? | C’est le cœur de l’évaluation du choix MVC demandé ; c’est le poids le plus élevé. |
| C3 | Cohésion, couplage et direction des dépendances | **12** | Les contrôleurs dépendent-ils d’abstractions ou instancient-ils directement les détails ? Le point d’entrée contient-il du métier ou du SQL ? | Mesure si la séparation évite réellement les dépendances croisées et permet de faire évoluer une responsabilité sans tout changer. |
| C4 | Testabilité et vérifiabilité | **12** | Peut-on tester les règles et cas d’usage séparément ? Existe-t-il des tests de contrat, d’intégration et de sécurité ? Les dépendances sont-elles remplaçables ? | Une séparation n’a de valeur pratique que si elle permet des vérifications répétables et des changements sûrs. |
| C5 | Maintenabilité et modifiabilité | **12** | Une évolution locale reste-t-elle localisée ? Les contrôleurs restent-ils lisibles ? Les contrats et conventions sont-ils explicites ? | La maintenance représente le bénéfice architectural durable le plus important après les frontières MVC. |
| C6 | Support de la sécurité | **12** | Authentification, autorisation, CSRF, validation, SQL paramétré et erreurs sont-ils placés à des frontières compréhensibles et testés ? Ce critère évalue le code, pas une vertu automatique de MVC. | Les données et sessions sont sensibles ; cette dimension reçoit un poids élevé, mais ne doit jamais être déduite du seul nom MVC. |
| C7 | Découplage API / interface | **10** | Le front peut-il évoluer séparément ? La représentation JSON est-elle cohérente et testable ? | Le système sépare déjà un front navigateur d’une API ; cette frontière est centrale, mais moins spécifique à MVC que C2–C6. |
| C8 | Performance et ressources | **8** | Latences, débit, erreurs, CPU/RAM et coût des accès DB sont-ils mesurés sous charge constante ? | Qualité opérationnelle importante, mais l’architecture seule ne permet pas de prédire le résultat ; poids conservé et mesure déclarée N/M. |
| C9 | Coût d’implémentation et d’exploitation | **4** | Quel volume de code spécifique, de dépendances et de conventions l’équipe doit-elle maintenir ? | Coût pertinent pour une petite équipe/SAÉ, mais secondaire face aux contraintes, à la séparation et à la vérifiabilité. |
| C10 | Évolutivité et interopérabilité | **4** | Peut-on ajouter des cas d’usage, remplacer la persistance ou réutiliser les contrats HTTP sans réécriture large ? | À prendre en compte pour éviter un cul-de-sac architectural, sans surpondérer des besoins futurs non démontrés à cette échelle. |

### 4.3 Calcul

Pour un critère noté :

```text
points du critère = poids × note / 5
score normalisé = somme des points évalués / somme des poids évalués × 100
```

La grille contient 8 points de performance. Comme aucun test comparatif contrôlé n’a été exécuté, ces 8 points sont notés **N/M** et les totaux publiés sont normalisés sur les **92 points évaluables**. Cette convention est indiquée avec chaque résultat.

---

## 5. Résultat détaillé pour l’architecture actuelle

| ID | Poids | Note / 5 | Points | Justification fondée sur le dépôt |
| --- | ---: | ---: | ---: | --- |
| C1 — Adéquation | 12 | **5** | **12,0** | Backend PHP sans framework, cohérent avec la contrainte déclarée dans le README. Le découpage Controllers/Models/Services est lisible. |
| C2 — Séparation des rôles | 14 | **3** | **8,4** | Les répertoires et classes rendent les rôles visibles ; toutefois aucune vue PHP n’est effectivement rendue, le JSON est construit depuis les contrôleurs et la recherche SQL reste dans le point d’entrée. |
| C3 — Couplage | 12 | **3** | **7,2** | `Router` sépare le dispatch ; mais les contrôleurs construisent directement leurs modèles/services et ceux-ci obtiennent PDO via un singleton. Les contrôleurs appellent aussi les méthodes statiques de `Response`, dont `json()` termine le processus avec `exit`. Pas d’injection de dépendances visible. |
| C4 — Testabilité | 12 | **3** | **7,2** | Les fichiers contiennent 20 méthodes de test de contrat API, 23 méthodes de test de sécurité et 7 méthodes de test d’intégration. Les dépendances concrètes compliquent les tests unitaires isolés ; une partie des vérifications d’intégration requiert une base. Il s’agit de méthodes repérées dans le code, pas d’un rapport d’exécution ou du nombre de cas validés. |
| C5 — Maintenabilité | 12 | **3** | **7,2** | Classes fonctionnelles séparées et deux services réutilisables ; le cas de création de commande reste un workflow long dans `OrderController::create()`, et les fermetures du routeur peuvent accueillir trop de logique. |
| C6 — Support sécurité | 12 | **3** | **7,2** | Auth/CSRF partagés via `Controller`, PDO paramétré, `ATTR_EMULATE_PREPARES=false`, réponses d’erreur génériques et suites consacrées notamment à l’injection, CSRF, XSS et IDOR. Réserves : suites non exécutées, CORS configuré sur `*`, valeurs DB et `APP_KEY` de secours dans la configuration. Leur présence dans le code ne prouve pas qu’elles sont utilisées en production ; le déploiement doit les remplacer/restreindre. Ni audit de sécurité ni conformité ASVS ne sont revendiqués. |
| C7 — API / front | 10 | **4** | **8,0** | Le front statique appelle une API JSON via `fetch`, donc le navigateur et le backend sont séparables. La construction des représentations reste cependant dans les actions ; aucun presenter/serializer indépendant n’est identifié. |
| C8 — Performance | 8 | **N/M** | — | Pas de comparaison MVC/non-MVC, ni de mesures reproductibles de latence, débit ou ressources dans le dépôt. |
| C9 — Coût | 4 | **3** | **2,4** | Pas de framework à installer, mais routeur, parsing HTTP, autoloader, sécurité et conventions maison doivent être entretenus par l’équipe. |
| C10 — Évolutivité | 4 | **3** | **2,4** | Les domaines ont des classes dédiées et des services ; l’accès singleton et les instanciations concrètes rendent néanmoins les remplacements et doubles de test plus difficiles. |
| **Total évalué** | **92** |  | **62,0 / 92** | **Score normalisé : 67,4 / 100.** Les 8 points de performance restent N/M. |

### Lecture du score

- **Point fort principal :** très bonne adéquation au cadre pédagogique et une séparation assez visible pour un backend de cette taille.
- **Point faible principal :** l’architecture annoncée est plus stricte que l’architecture exécutée : pas de vue serveur distincte, de la logique dans le front controller, et des dépendances concrètes dans les contrôleurs.
- **Pas de conclusion de performance :** les contrôleurs/modèles peuvent rendre le code plus organisable, mais la grille ne prouve ni accélération ni ralentissement de l’exécution.

---

## 6. Comparaison des scénarios avec la même grille

Les scénarios B à D ne sont pas présents dans le dépôt. Leur note est une **projection raisonnée** de ce qu’ils apporteraient ou coûteraient dans ce contexte, pas le résultat d’un prototype mesuré.

| Critère | Poids | A. MVC maison actuel | B. MVC/API en couches sans framework | C. MVC avec framework | D. Monolithe procédural |
| --- | ---: | ---: | ---: | ---: | ---: |
| C1 Adéquation au sujet | 12 | 5 | 5 | 1 | 1 |
| C2 Séparation | 14 | 3 | 4 | 4 | 1 |
| C3 Couplage | 12 | 3 | 4 | 4 | 1 |
| C4 Testabilité | 12 | 3 | 4 | 4 | 1 |
| C5 Maintenabilité | 12 | 3 | 4 | 4 | 1 |
| C6 Support sécurité | 12 | 3 | 3 | 3 | 2 |
| C7 API / interface | 10 | 4 | 5 | 5 | 2 |
| C8 Performance | 8 | N/M | N/M | N/M | N/M |
| C9 Coût | 4 | 3 | 2 | 3 | 5 |
| C10 Évolutivité | 4 | 3 | 4 | 4 | 1 |
| **Score normalisé sur 92** |  | **67,4** | **80,4** | **70,9** | **28,3** |

**Lecture des scénarios :**

- Le critère C6 n’est pas amélioré par le seul ajout de couches ou d’un framework : B et C gardent donc la note 3 du cas actuel, faute de code et de vérification de sécurité propres à ces prototypes. D reçoit 2 dans cette projection, car le scénario monolithique prévoit moins de frontières de contrôles réutilisables.
- **A — MVC maison actuel :** meilleur compromis déjà réalisé avec les contraintes, mais ses limites sont visibles dans les frontières de présentation, d’injection et d’orchestration.
- **B — MVC/API en couches sans framework :** scénario d’évolution recommandé. Il conserve routeur, contrôleurs et modèles, mais ajoute des cas d’usage/services applicatifs, une frontière repository testable et une représentation JSON indépendante. Son coût de mise en place est plus élevé, d’où C9=2.
- **C — MVC avec framework :** les conventions et composants existants pourraient améliorer certaines dimensions, mais cette option reçoit C1=1 car elle contrevient à la contrainte « aucun framework ». Le score ne recommande donc pas son adoption.
- **D — monolithe procédural :** faible coût initial, mais séparation, testabilité, évolutivité et respect de l’exigence MVC nettement plus faibles ; scénario témoin, pas une recommandation.

Les notes de performance sont N/M pour tous les scénarios. Elles ne sont pas remplacées par des chiffres issus de benchmarks de frameworks, car ceux-ci mélangeraient langage, runtime, serveur, base et matériel au lieu d’isoler l’effet de l’architecture du projet.

---

## 7. Analyse qualitative des bénéfices et compromis de MVC

### Bénéfices effectivement obtenus

1. **Repérage du code.** Les responsabilités usuelles sont visibles dans `Core/`, `Controllers/`, `Models/` et `Services/`, ce qui facilite la navigation par rapport à un script monolithique.
2. **Routage identifiable.** Les déclarations d’URL sont regroupées dans `public/index.php`, puis le routeur délègue les routes métier aux contrôleurs.
3. **Accès DB mutualisé.** Les modèles partagent `Model::query()` et PDO plutôt que de recopier toute la connexion dans chaque action.
4. **Contrôles transversaux réutilisés.** Le contrôleur de base expose des méthodes pour l’authentification et le CSRF ; `Response` fixe un format d’erreur JSON partagé.
5. **Interface remplaçable.** Le front statique appelle des routes REST au lieu d’être inclus dans les templates PHP. Le contrat API peut ainsi servir d’interface entre les deux parties.
6. **Socle de vérification.** Les tests API, sécurité et intégration rendent des risques importants visibles plus tôt, sous réserve d’exécuter les suites et leur base de données.

### Coûts et limites constatés

1. **« Vue » implicite.** Il n’y a pas de template serveur utilisé ; JSON joue le rôle de représentation, mais les contrôleurs composent eux-mêmes plusieurs payloads. `View.php` seul ne prouve pas l’existence d’une couche View opérationnelle.
2. **Contrôleurs dépendants des détails.** Les `new Client()`, `new Facture()`, `new Service()` et appels semblables rendent le remplacement d’une dépendance ou d’un faux de test moins direct.
3. **Point d’entrée non totalement mince.** La recherche globale effectue la requête et le filtrage dans une fermeture de `index.php`, ce qui mêle déclaration de route et accès aux données.
4. **Workflow de commande concentré.** `OrderController::create()` coordonne plusieurs opérations. Un service applicatif de cas d’usage rendrait les transactions, les erreurs partielles et les tests plus faciles à isoler.
5. **Séparation logique ≠ sécurité automatique.** La séparation MVC aide à placer les contrôles, mais les autorisations, validations, encodages, requêtes préparées et règles d’erreur doivent être implémentés et testés explicitement [5]. La configuration `config/config.php` envoie aussi `Access-Control-Allow-Origin: *` et contient des valeurs de secours pour la base et `APP_KEY`. Ce sont des points à vérifier en déploiement : leur présence dans le dépôt ne prouve pas qu’ils sont utilisés en production ni, à elle seule, qu’une vulnérabilité est exploitable ; il faut remplacer les secrets de démonstration et restreindre les origines selon le modèle d’accès attendu.
6. **Identifiants SQL dynamiques.** Le modèle générique concatène le nom de table et les clés de colonnes dans certaines requêtes, alors que les valeurs sont paramétrées. Les paramètres PDO ne remplacent que des valeurs, pas les identifiants SQL ; ces derniers doivent rester fixes ou être sélectionnés par liste autorisée [6][7]. Les appels actuellement observés transmettent des tableaux construits dans le code ; ce constat est une **mesure de prudence**, pas la déclaration d’une vulnérabilité exploitée.
7. **Pas de mesure de performance.** Des objets et couches supplémentaires peuvent avoir un coût ; des accès DB et effets réseau peuvent dominer. Seul un test contrôlé du même cas d’usage permettrait de mesurer leur effet ici.

---

## 8. Protocole proposé pour un véritable benchmark de performance

Cette section définit comment produire des résultats crédibles si une comparaison d’exécution est demandée. **Aucune valeur ci-dessous n’est un résultat obtenu.**

### 8.1 Variantes à comparer

- **A — implémentation actuelle** du dépôt ;
- **B — prototype en couches** (contrôleur fin → service applicatif → repository → réponse JSON) reproduisant exactement les mêmes contrats HTTP et règles métier.

Ne pas comparer des versions qui ont des règles, jeux de données, index ou fonctionnalités différents. Pour attribuer un effet à l’architecture, les mêmes traitements métier et la même base doivent être utilisés.

### 8.2 Contrôles expérimentaux

1. Même hôte, même OS, même PHP, même serveur web, même configuration OPcache et même version MariaDB.
2. Même image et mêmes limites CPU/RAM. Ne pas comparer QEMU en TCG à VirtualBox accéléré : l’hyperviseur devient un facteur confondant, pas une propriété MVC.
3. Même schéma, index, données de test et taux de cache ; documenter les commandes de préparation et le commit testé.
4. Même stratégie de journalisation, même niveau de debug, mêmes paramètres HTTP et mêmes dépendances.
5. Pour le provisionnement, substituer les actions système par un faux identique dans les deux variantes afin de mesurer l’application sans effets d’installation externes.

### 8.3 Scénarios représentatifs

| Scénario | Route à solliciter | Ce qu’il couvre |
| --- | --- | --- |
| Lecture simple | `GET /api/offers` | Routeur, contrôleur, requête DB, sérialisation JSON. |
| Lecture authentifiée | `GET /api/dashboard` | Session, autorisation et lectures liées au client. |
| Écriture transactionnelle | `POST /api/orders` avec session et CSRF valides | Validation, transaction, orchestration et réponse ; provisionnement système simulé. |

Préparer un jeu de données documenté, avec assez de clients, services, factures et offres pour éviter qu’un micro-échantillon fasse paraître les deux variantes équivalentes. Les tailles exactes doivent être fixées avant le lancement, pas ajustées après lecture des résultats.

### 8.4 Exécution et métriques

- préchauffage : **60 secondes** par variante ;
- mesure : **5 répétitions de 120 secondes** à chacun des niveaux de concurrence **1, 5 et 10** ; garder les mêmes pauses et le même ordre, ou alterner l’ordre A/B ;
- outil HTTP : k6, `wrk` ou équivalent, avec le script de session/CSRF conservé dans le dépôt ;
- métriques : requêtes/s, latences p50/p95/p99, taux d’erreurs/timeouts, CPU, RSS mémoire, nombre de requêtes SQL et temps DB par requête ;
- publier les résultats de chaque essai, la médiane et l’étendue ; toute différence doit être interprétée avec la variabilité des essais.

| Variante | Route | Concurrence | p50 | p95 | p99 | req/s | erreurs | CPU/RSS | Résultat |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- |
| A — actuelle | à mesurer | 1/5/10 | — | — | — | — | — | — | **Non exécuté** |
| B — en couches | à mesurer | 1/5/10 | — | — | — | — | — | — | **Prototype absent** |

Un changement de performance ne doit être attribué à MVC que si la fonctionnalité, la base, le runtime et l’environnement sont comparables. Sans la variante B et sans mesures, la conclusion correcte est **« effet de MVC sur les performances non déterminé »**.

---

## 9. Recommandations priorisées

| Priorité | Action | Gain attendu | Critère de validation |
| --- | --- | --- | --- |
| **P0 — documentation** | Dans `README.md` et `cahier-des-charges/docs/ARCHITECTURE.md`, employer « API REST PHP structurée en MVC adapté » ; retirer/nuancer la description des vues HTML serveur non présentes dans le code. | Terminologie exacte, moins de confusion sur la View et cohérence entre documentation et dépôt. | Le README et la documentation décrivent le même flux que le code. |
| **P1 — frontière du point d’entrée** | Déplacer `/search` dans un contrôleur et la requête dans un modèle/repository de recherche ; garder dans `index.php` les déclarations de routes et le bootstrap. | Point d’entrée plus déclaratif, cas de recherche testable sans le dispatcher complet. | Tests du contrôleur/repository couvrant recherche vide, correspondance et résultats inactifs. |
| **P1 — orchestration** | Extraire le flux de création de commande dans un service applicatif `CreateOrder` (ou équivalent), sans changer le contrat REST. | Contrôleur plus mince, transaction et erreurs partielles testables. | Tests qui vérifient commande, provisionnement, facture et vidage du panier ; mêmes tests API. |
| **P1 — dépendances** | Fournir modèles/services/PDO par constructeur ou factory dédiée pour les cas d’usage critiques ; éviter d’ajouter un conteneur complet si la taille du projet ne le justifie pas. | Tests isolés et changements de persistance moins couplés. | Une suite de tests de service peut tourner avec une fausse dépendance sans base de production. |
| **P2 — représentation JSON** | Soit documenter `Response::json()` comme couche de représentation de l’API, soit introduire un presenter/serializer seulement si les transformations se multiplient. | Sémantique MVC REST explicite et payloads homogènes. | Tests de contrat valident schéma, statut, erreurs et encodage JSON. |
| **P2 — identifiants SQL** | Restreindre les clés de colonnes acceptées par `Model::create()` et `update()` à des noms définis dans le modèle ; garder les valeurs en paramètres PDO. | Défense claire contre l’introduction future d’identifiants issus d’entrées non fiables. | Tests refusant toute colonne hors liste autorisée. |
| **P2 — vérification** | Distinguer tests sans DB, tests d’intégration et tests API ; publier le résultat réellement exécuté et les prérequis. | Le nombre de tests devient une preuve reproductible, non une simple présence de fichiers. | Rapport de CI ou de recette avec tests passés/échoués/ignorés et cause. |
| **P3 — performance** | N’exécuter le protocole de la section 8 qu’en cas de besoin de capacité ; ne pas optimiser l’architecture sur des chiffres d’un autre framework. | Décision appuyée par des mesures comparables. | Résultats bruts, environnement et script de test archivés. |

Les priorités P1 à P2 sont compatibles avec la contrainte « sans framework » : elles renforcent l’architecture sans remplacer le routeur maison par Symfony ou Laravel.

---

## 10. Conclusion

**MVC était un choix pertinent** pour séparer le flux HTTP, l’accès aux données et les fonctionnalités du backend, surtout avec l’exigence de ne pas utiliser de framework. La structure réelle montre une base fonctionnelle : routes regroupées, contrôleurs par domaine, modèles PDO, services pour quelques responsabilités et suites de tests dédiées.

L’appellation doit cependant rester précise : le backend est une **API REST JSON avec architecture MVC adaptée**, pas une application serveur qui rend des vues PHP classiques. Les limites prioritaires ne sont pas un manque de framework ; elles sont la logique SQL dans le bootstrap, le couplage par `new`/singleton et l’orchestration trop large de la création de commande.

Le score **67,4/100** est une synthèse multicritère normalisée sur les 92 points évaluables. Il ne conclut rien sur la vitesse de MVC : cette partie reste **non mesurée**. La meilleure trajectoire est de conserver MVC sans framework et de renforcer graduellement les couches applicatives, la testabilité et les frontières de présentation.

---

## 11. Références externes utilisées

Toutes les pages ont été consultées le **11 décembre 2026**. Les références sont choisies pour leur proximité avec les affirmations : source historique primaire pour les termes MVC, documentation officielle pour les API PHP/HTTP, standard de qualité et standard OWASP pour définir les critères. Aucune source ne sert à prétendre qu’un motif architectural améliore automatiquement le débit.

1. **Reenskaug, Trygve.** “MODELS-VIEWS-CONTROLLERS”, note technique Xerox PARC, 10 décembre 1979. Source primaire, version PDF archivée par l’Université d’Oslo : <https://folk.universitetetioslo.no/trygver/1979/mvc-2/1979-12-MVC.pdf>. Enregistrement d’archive supplémentaire : <https://zenodo.org/records/3676092>. Utilisée pour les rôles historiques des trois composants, pas comme norme imposant un web MVC particulier.
2. **Fowler, Martin.** “GUI Architectures”, 18 juillet 2006, sections d’introduction et Model View Controller : <https://martinfowler.com/eaaDev/uiArchs.html>. Référence professionnelle sur la diversité des variantes MVC et la séparation présentation/domaine. L’auteur précise que son essai est exploratoire, non exhaustif et non normatif ; il est utilisé avec cette réserve.
3. **Symfony Documentation.** “Controller”, documentation courante, version 8.2 indiquée par la page d’édition : <https://symfony.com/doc/current/controller.html>. Documentation éditeur PHP illustrant un contrôleur web qui consomme une Request et produit une Response pouvant être JSON ; utilisée comme exemple web, pas comme dépendance recommandée au projet.
4. **ISO/IEC.** *ISO/IEC 25010:2023 — Systems and software engineering — SQuaRE — Product quality model*, édition 2, publiée en novembre 2023, référence standard 78176 : <https://www.iso.org/standard/78176.html>. Utilisée comme modèle de vocabulaire pour l’évaluation qualité. Le présent document n’affirme pas que le projet est conforme à la norme ; la page ISO est un résumé public, le texte complet est distribué par ISO.
5. **OWASP.** *Application Security Verification Standard (ASVS) 5.0.0*, publication stable du 30 mai 2025 : <https://asvs.owasp.org/> et téléchargement officiel versionné <https://github.com/OWASP/ASVS/tree/v5.0.0>. Utilisé pour distinguer une revue de contrôles de sécurité d’une simple revendication « MVC sécurisé » ; aucune conformité ASVS n’est revendiquée.
6. **PHP Documentation Group.** “PDO::prepare”, manuel PHP : <https://www.php.net/manual/en/pdo.prepare.php>. Source officielle pour l’usage des paramètres PDO et leur limite : les paramètres lient des valeurs, pas des noms de table/colonne ou d’autres fragments SQL.
7. **OWASP.** “SQL Injection Prevention Cheat Sheet”, OWASP Cheat Sheet Series : <https://cheatsheetseries.owasp.org/cheatsheets/SQL_Injection_Prevention_Cheat_Sheet.html>. Utilisée pour recommander des requêtes paramétrées et des listes autorisées pour les identifiants SQL dynamiques.
8. **PHP-FIG.** *PSR-7: HTTP message interfaces* : <https://www.php-fig.org/psr/psr-7/>. Référence d’interopérabilité pour représenter requêtes et réponses HTTP ; son adoption est une piste, pas une obligation pour ce projet.

## 12. Preuves locales auditées

- [`projet/README.md`](../../../projet/README.md) et [`projet/DOC.md`](../../../projet/DOC.md) — contrainte déclarée PHP MVC sans framework et contrat API.
- [`projet/back/public/index.php`](../../../projet/back/public/index.php) — bootstrap, déclarations des 21 routes, recherche, dispatch et gestion d’exception.
- [`projet/back/app/Core/Router.php`](../../../projet/back/app/Core/Router.php), [`Controller.php`](../../../projet/back/app/Core/Controller.php), [`Model.php`](../../../projet/back/app/Core/Model.php), [`View.php`](../../../projet/back/app/Core/View.php), [`Request.php`](../../../projet/back/app/Core/Request.php), [`Response.php`](../../../projet/back/app/Core/Response.php), [`Database.php`](../../../projet/back/app/Core/Database.php) — noyau MVC/API.
- [`projet/back/app/Controllers/`](../../../projet/back/app/Controllers) et [`Models/`](../../../projet/back/app/Models) — actions HTTP et accès métier/données.
- [`projet/back/app/Services/Provisionner.php`](../../../projet/back/app/Services/Provisionner.php) et [`FacturePdf.php`](../../../projet/back/app/Services/FacturePdf.php) — services présents.
- [`projet/back/tests/ApiContractTest.php`](../../../projet/back/tests/ApiContractTest.php), [`SecurityTest.php`](../../../projet/back/tests/SecurityTest.php) et [`IntegrationTest.php`](../../../projet/back/tests/IntegrationTest.php) — scénarios disponibles dans les suites automatiques.
- [`projet/front/assets/js/api.js`](../../../projet/front/assets/js/api.js) — accès du navigateur à l’API avec `fetch`.
- [`projet/tests-manuels/PLAN_TESTS_MANUELS.md`](../../../projet/tests-manuels/PLAN_TESTS_MANUELS.md) — tests de recette, dont les vérifications de déploiement/MVC.
