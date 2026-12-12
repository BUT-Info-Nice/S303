# Choix du backend : PHP sans framework tiers

> **Projet :** SAÉ S3.01 — Société de Data Mining<br>
> **Périmètre :** backend de `projet/back/`<br>
> **Date de l’analyse :** 11 décembre 2026<br>
> **Nature :** justification de choix et grille multicritère qualitative — **pas** un benchmark de performance.<br>
> **Rapport comparatif détaillé :** [`BENCHMARK_BACKEND_PHP.md`](BENCHMARK_BACKEND_PHP.md).

## Synthèse de décision

Le backend est écrit en PHP et n’intègre pas Laravel, Symfony ou un autre framework backend. La raison déterminante n’est pas un résultat de vitesse : **le cahier des charges interdit explicitement l’usage d’un framework et exige PHP**. Ce sont des contraintes d’acceptation du projet, non des préférences techniques déduites d’une mesure.

Le dépôt ne contient pas de framework PHP tiers dans `projet/back/`; il contient en revanche un petit socle maison : routeur, encapsulation de requête et réponse, contrôleur, modèle PDO, authentification, sécurité et autoloader. Le terme le plus précis est donc **PHP sans framework backend tiers, avec un socle applicatif maison inspiré de MVC** — et non « aucune infrastructure » ou « PHP brut sans abstractions ».

La conséquence est un compromis : le socle maison correspond au mandat pédagogique et permet de montrer les mécanismes, mais l’équipe doit elle-même construire, vérifier et maintenir des fonctions qu’un framework documente et fournit déjà. **Rien dans les documents du dépôt ne démontre que ce choix est plus rapide, plus sûr ou moins coûteux à long terme qu’un framework.**

---

## 1. Contraintes et faits observés

### Contraintes du sujet

La section 3.4 du [cahier des charges](../../Cahier_des_charges_SAE_S3.01_DataMining.md) précise que **« aucun framework n’est autorisé »** et impose PHP côté serveur. Tant que cette règle est en vigueur, Laravel et Symfony ne sont pas des options de réalisation admissibles pour ce rendu.

### Architecture mise en œuvre

Dans [`projet/back/`](../../../projet/back) :

- [`public/index.php`](../../../projet/back/public/index.php) initialise le backend et déclare les routes HTTP ;
- [`Core/Router.php`](../../../projet/back/app/Core/Router.php), `Request.php` et `Response.php` implémentent les frontières HTTP principales ;
- [`Core/Controller.php`](../../../projet/back/app/Core/Controller.php) regroupe des helpers de contrôleur ;
- [`Core/Database.php`](../../../projet/back/app/Core/Database.php) et `Model.php` donnent accès à PDO et aux requêtes ;
- `Core/Auth.php` et `Core/Security.php` portent des mécanismes de session et de sécurité ;
- des classes métier sont réparties entre contrôleurs, modèles et deux services ;
- `config/config.php` utilise `spl_autoload_register()` comme autoloader maison.

Le dépôt possède une API JSON consommée par les pages front-end statiques. `Core/View.php` existe, mais aucun appel de rendu de vue serveur n’a été repéré dans le backend. Le nombre de fichiers de classes ou de routes n’est pas en soi une preuve de qualité ou de conformité.

À la date de l’inventaire, `projet/back/` ne contient ni `composer.json`, ni répertoire `vendor/`, ni suite PHPUnit intégrée. Il existe un lanceur de tests PHP maison et une dépendance PDF optionnelle décrite dans le README ; cette dernière n’est pas un framework backend.

---

## 2. Alternatives considérées

| Option | Description pour ce projet | Admissibilité selon le cahier des charges |
| --- | --- | --- |
| **A — PHP avec socle maison** | Le code actuel : routes, requêtes/réponses, PDO, modèles, contrôleurs, auth et services construits dans le dépôt. | **Oui.** Respecte la contrainte de réaliser l’architecture sans framework. |
| **B — Symfony** | Framework PHP avec routage, conteneur de services/injection de dépendances, composants de sécurité et écosystème de tests. | **Non pour le rendu actuel.** Contraire à l’interdiction explicite. |
| **C — Laravel** | Framework PHP avec conteneur de services, intégration de tests et composants applicatifs tels que l’authentification et la protection CSRF. | **Non pour le rendu actuel.** Contraire à l’interdiction explicite. |

Les documentations de Symfony et Laravel servent ici à caractériser les capacités que ces outils proposent généralement. Aucun prototype Laravel ou Symfony n’a été développé, déployé ou testé contre cette application.

---

## 3. Grille complète d’évaluation

### Méthode

Cette grille est un outil de décision **propre aux contraintes de cette SAÉ**, pas un classement universel des frameworks. Chaque critère reçoit une note de 0 à 5 :

- **0** : contraire à la contrainte ou absent ;
- **1** : très faible pour ce projet ;
- **2** : partiel ou coût élevé ;
- **3** : acceptable avec des limites ;
- **4** : bon appui pour le besoin ;
- **5** : adéquation directe et forte au critère.

Le calcul indicatif est `points = poids × note / 5`. La performance reçoit **N/M** (non mesurée) et est exclue du dénominateur. Les notes décrivent l’adéquation à ce projet et s’appuient sur les contraintes locales et les fonctions documentées par les mainteneurs ; elles ne constituent pas des résultats d’essais comparatifs.

| Critère | Poids | PHP + socle maison | Symfony | Laravel | Justification et preuve utilisée |
| --- | ---: | ---: | ---: | ---: | --- |
| **C1 — Conformité au cahier des charges** | **35** | **5** | **0** | **0** | Critère éliminatoire : le sujet exige PHP et exclut les frameworks. Un framework tiers échoue cette exigence, même s’il serait techniquement valable dans un autre contexte. Source : section 3.4 du sujet. |
| **C2 — Adéquation à l’objectif pédagogique MVC « à la main »** | **15** | **5** | **2** | **2** | Le socle maison rend directement visibles routage, contrôleurs, modèles et PDO. Un framework masquerait ou remplacerait une partie des mécanismes que le projet doit réaliser lui-même. |
| **C3 — Délai de livraison et fonctionnalités prêtes à l’emploi** | **10** | **2** | **5** | **5** | La solution maison demande d’écrire et maintenir les briques de base. Les frameworks documentent des composants et flux intégrés, par exemple le conteneur de services et les tests. Ce score décrit les capacités disponibles, pas un temps de développement mesuré sur ce projet. |
| **C4 — Disponibilité de primitives de sécurité intégrées** | **10** | **2** | **4** | **4** | Le socle maison porte explicitement ses contrôles ; les frameworks documentent des mécanismes de session, CSRF et authentification. Leur présence ne garantit pas une application sûre : la configuration et la vérification restent indispensables. |
| **C5 — Outils de test et intégration au cycle de développement** | **8** | **2** | **5** | **5** | Le dépôt dispose de lanceurs et tests maison, mais pas d’intégration PHPUnit/Pest standard du framework. Les documentations Laravel/Symfony décrivent leurs parcours de test dédiés. Les suites locales sont évaluées séparément dans la note cybersécurité. |
| **C6 — Maintenabilité et conventions éprouvées** | **7** | **2** | **5** | **5** | Le code maison reste petit, mais les règles, l’API et le socle sont à maintenir localement. Les frameworks fournissent conventions et documentation amont ; leur coût d’évolution et de mise à jour existe aussi. Pas de comparaison longitudinale réalisée. |
| **C7 — Compatibilité avec l’environnement cible PHP/Apache** | **7** | **4** | **4** | **4** | L’environnement de déploiement cible PHP/Apache, ce qui convient aux trois options. Le code maison réduit les prérequis framework ; Symfony/Laravel peuvent également être déployés sur PHP, avec leurs dépendances et leur configuration. |
| **C8 — Dépendances et complexité d’exploitation** | **5** | **4** | **2** | **2** | Le socle actuel n’installe pas de framework ou son graphe de dépendances ; les frameworks impliquent des composants, Composer et un suivi de versions. Il s’agit d’une comparaison de structure du dépôt, pas d’une mesure de mémoire/disque ou de coût d’exploitation. |
| **C9 — Performance de l’application réelle** | **3** | **N/M** | **N/M** | **N/M** | Aucune comparaison contrôlée de requêtes, latences ou ressources n’a été exécutée entre les trois options. Les scores ne sont pas remplacés par des chiffres de benchmarks externes. |

### Résultat indicatif de la grille

Avec le calcul défini ci-dessus et en excluant les 3 points de performance non mesurés :

| Option | Points pondérés | Score normalisé sur 97 points évalués | Statut décisionnel |
| --- | ---: | ---: | --- |
| PHP + socle maison | 73,6 / 97 | **75,9 / 100** | Admissible et conforme au sujet. |
| Symfony | 46,6 / 97 | **48,0 / 100** | Écarté par le critère éliminatoire C1. |
| Laravel | 46,6 / 97 | **48,0 / 100** | Écarté par le critère éliminatoire C1. |

**Interprétation obligatoire :** l’écart numérique vient en grande partie du poids élevé accordé à la contrainte explicite. Il ne démontre pas que le PHP maison est intrinsèquement supérieur. Les scores Symfony/Laravel indiquent au contraire leurs avantages documentés en productivité, sécurité intégrée et tests, mais ceux-ci ne lèvent pas l’interdiction du sujet.

Cette grille est indépendante du [benchmark architectural MVC](BENCHMARK_MVC.md), qui applique un autre jeu de critères et présente des projections qualitatives. Les deux jeux de scores ne doivent pas être additionnés ou interprétés comme des mesures de performance.

---

## 4. Pourquoi le choix est cohérent ici

1. **Conformité obligatoire.** C’est le motif principal : l’usage d’un framework backend tiers invaliderait la contrainte écrite du sujet.
2. **Apprentissage visible.** Le backend met en œuvre son routage, son traitement de requête/réponse, la connexion PDO, ses contrôleurs et son autoloader. Cela correspond à un exercice d’architecture construit à la main.
3. **Périmètre de livraison académique.** Le projet fournit une API PHP, des pages front statiques et une base relativement limitée. Cette taille rend un socle maison envisageable pour l’exercice ; elle ne permet pas de conclure qu’il serait préférable à un framework dans une application de production plus vaste.
4. **Pas de framework retenu pour un gain de vitesse supposé.** Framework et application tournent tous deux sur PHP ; leur performance dépend notamment du code, du runtime, du serveur, de la base et de la charge. Aucune comparaison d’exécutions identiques n’est présente dans le dépôt.

### Ce que le projet doit prendre en charge lui-même

L’absence de framework transfère à l’équipe la responsabilité de concevoir et maintenir notamment :

- le routage et les réponses HTTP cohérentes ;
- la gestion des sessions, de l’authentification et des autorisations ;
- les protections CSRF et la configuration CORS ;
- la validation des entrées, la séparation SQL/valeurs et l’encodage en sortie ;
- la gestion uniforme des exceptions, journaux et erreurs publiques ;
- le cycle de vie des dépendances et la structure des tests ;
- les mises à jour de sécurité des composants tiers effectivement utilisés.

La note [`projet/SECURITE_CYBERSECURITE.md`](../../../projet/SECURITE_CYBERSECURITE.md) distingue le code présent, les méthodes de test écrites, les observations manuelles et les tests réellement exécutés. Cette séparation est nécessaire : une classe `Security.php` ou un fichier de test ne suffit pas à certifier la sécurité du backend.

---

## 5. Cadre de sécurité et de maintenance

Le socle maison ne doit pas être justifié par l’argument « sans framework, donc plus sécurisé ». Un framework peut fournir des bibliothèques et conventions utiles, mais il faut les configurer correctement ; à l’inverse, du PHP sans framework peut être sécurisé, mais exige des contrôles et tests explicites.

Les documentations officielles consultées montrent notamment :

- **Symfony** : un conteneur de services fournit l’injection de dépendances ; le guide Security décrit l’authentification, l’autorisation, les sessions et la CSRF ; le guide de tests s’appuie sur PHPUnit.
- **Laravel** : le conteneur prend en charge la résolution/injection des dépendances ; le framework documente les protections web et comprend un parcours de tests avec PHPUnit ou Pest.
- **PHP/PDO** : PDO permet le binding des valeurs de requête ; les identifiants SQL (noms de tables/colonnes) restent à fixer ou à choisir parmi des valeurs autorisées.

Le choix maison est acceptable pour la contrainte présente à condition de garder ses mécanismes petits, documentés et vérifiables. Les contrôles et anomalies relevés doivent être corrigés ou explicitement acceptés par l’équipe ; la grille ne vaut ni audit exhaustif ni certification.

---

## 6. Benchmark déjà disponible : ce qu’il mesure et ne mesure pas

Le dépôt contient deux documents intitulés benchmark, mais aucun ne constitue un benchmark de débit contrôlé du backend du projet contre un framework :

1. [`BENCHMARKS.md`](BENCHMARKS.md) compile des résultats **externes** de technologies et cite TechEmpower ainsi que des comparaisons de versions PHP. Ces chiffres ne font pas tourner cette application et ne maintiennent pas identiques son API, son schéma, ses données, sa configuration PHP et son matériel.
2. [`BENCHMARK_MVC.md`](BENCHMARK_MVC.md) évalue des architectures avec une grille pondérée **qualitative**. Ses valeurs (`67,4/100` pour l’état actuel, `80,4` pour un scénario en couches sans framework, `70,9` pour un scénario framework et `28,3` pour le procédural) ne sont ni des requêtes/seconde ni des temps de réponse. Les scénarios alternatifs n’ont pas été implémentés et exécutés.

La page officielle TechEmpower décrit des tests de frameworks sur des tâches normalisées [12]. C’est utile pour comprendre un paysage de frameworks, mais cela ne répond pas à la question « ce backend précis serait-il plus rapide réécrit avec Symfony ou Laravel ? ».

**Conclusion sur la performance :** aucun benchmark contrôlé PHP maison contre Symfony/Laravel pour ce projet n’est actuellement établi. Ne pas annoncer une supériorité de performance comme motif du choix.

### Protocole minimal si une mesure réelle est décidée

Pour isoler la comparaison, implémenter les mêmes routes métier dans chaque variante et conserver : PHP, versions et extensions, serveur web, matériel, base, schéma, index, jeu de données, logique métier, niveau de journalisation, cache et outil de charge. Exécuter le même scénario, préchauffer, répéter les essais, puis publier au minimum la latence p50/p95/p99, le débit, le taux d’erreur, le CPU et la mémoire, avec les configurations et scripts utilisés.

Le protocole plus détaillé de [`BENCHMARK_MVC.md`](BENCHMARK_MVC.md) peut servir de base. Tant que ces variantes et mesures n’existent pas, la valeur correcte est **non mesurée**.

---

## 7. Références

### Sources primaires du projet

- [Cahier des charges — section 3.4 « Contraintes »](../../Cahier_des_charges_SAE_S3.01_DataMining.md) — PHP imposé, frameworks interdits.
- [README du projet](../../../projet/README.md) — backend PHP MVC maison sans framework et structure générale.
- [Code backend](../../../projet/back) — `public/index.php`, `app/Core/`, `app/Controllers/`, `app/Models/`, `app/Services/`.
- [STACK.md](../STACK.md) et [ARCHITECTURE.md](../ARCHITECTURE.md) — décisions et description système à lire en distinguant architecture cible et réalisation.
- [BENCHMARKS.md](BENCHMARKS.md) et [BENCHMARK_MVC.md](BENCHMARK_MVC.md) — benchmarks existants et grille architecturale qualitative.

### Références officielles externes

1. PHP, [PDO::prepare](https://www.php.net/manual/en/pdo.prepare.php) — préparation de requêtes et limites des marqueurs pour valeurs/identifiants.
2. PHP, [PDO Transactions](https://www.php.net/manual/en/pdo.transactions.php) — modèle de transactions PDO.
3. Symfony, [Service Container](https://symfony.com/doc/current/service_container.html) — injection et résolution des services.
4. Symfony, [Security](https://symfony.com/doc/current/security.html) — authentification et autorisation documentées par Symfony.
5. Symfony, [How to Implement CSRF Protection](https://symfony.com/doc/current/security/csrf.html) — fonctionnalités de protection CSRF ; leur activation et configuration restent nécessaires.
6. Symfony, [Testing](https://symfony.com/doc/current/testing.html) — tests unitaires, d’intégration et application avec PHPUnit.
7. Laravel, [Service Container, 13.x](https://laravel.com/php/docs/13.x/container) — injection et résolution des dépendances.
8. Laravel, [Testing, 13.x](https://laravel.com/php/docs/13.x/testing) — outils de test fournis et commandes d’exécution.
9. Laravel, [Authentication, 13.x](https://laravel.com/php/docs/13.x/authentication) — guards, providers, sessions et authentification.
10. Laravel, [CSRF Protection, 13.x](https://laravel.com/php/docs/13.x/csrf) — vérification d’origine et tokens CSRF documentés.
11. Composer, [Introduction](https://getcomposer.org/doc/00-intro.md) — gestion des dépendances PHP et installation par projet.
12. TechEmpower, [Framework Benchmarks](https://www.techempower.com/benchmarks/) — résultats externes sur des tests normalisés, sans exécution du code de ce projet.

Les documentations framework listent des capacités des produits, pas les résultats d’un prototype de cette SAÉ. Pour établir les contraintes du rendu et la structure réellement utilisée, les fichiers locaux du projet sont prioritaires.
