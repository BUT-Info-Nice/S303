# Benchmark comparatif du backend : PHP sans framework, Symfony et Laravel

> **Projet :** SAÉ S3.01 — Société de Data Mining<br>
> **Date de l’analyse :** 11 décembre 2026<br>
> **Périmètre :** API de `projet/back/`, contrat HTTP consommé par `projet/front/` et décision de technologie pour ce rendu.<br>
> **Nature :** benchmark décisionnel multicritère fondé sur le projet et les documentations primaires ; **pas une mesure de performance**.<br>
> **Limite de conformité :** le cahier des charges interdit explicitement les frameworks ; Symfony et Laravel sont des variantes contrefactuelles, pas des options autorisées pour le livrable actuel.

## Synthèse

Le backend réellement livré est une API JSON en PHP, structurée avec un routeur, des requêtes/réponses, des contrôleurs, des modèles PDO, des classes d’authentification/sécurité et des services maison. Le front est statique et appelle l’API par `/api/*`. Le code ne comporte pas de framework backend Symfony ou Laravel.

La décision pour **ce projet** est PHP sans framework tiers, pour une raison éliminatoire : la section 3.4 du sujet impose PHP et dit qu’« aucun framework n’est autorisé ». Le score de la grille ne démontre donc ni que PHP maison est plus rapide, ni qu’il est plus sûr, ni qu’il coûte moins cher en heures de travail. Symfony et Laravel proposent des fonctionnalités intégrées qui peuvent réduire du code applicatif à écrire, mais elles ne contournent pas la règle du sujet et leur effet sur ce backend n’a pas été mesuré.

| Option | Score de décision sur les critères évalués | Admissible pour le rendu actuel ? | Performance de l’application mesurée ? |
| --- | ---: | --- | --- |
| PHP + socle MVC maison actuel | **73,6 / 97 = 75,9 / 100** | **Oui** | Non |
| Symfony 7.4 LTS, scénario hypothétique | **46,6 / 97 = 48,0 / 100** | **Non** — framework interdit | Non |
| Laravel 13, scénario hypothétique | **46,6 / 97 = 48,0 / 100** | **Non** — framework interdit | Non |

Les résultats sont des **notes qualitatives issues d’une grille déclarée plus bas**. Ils ne représentent ni débit, ni latence, ni mémoire consommée, ni heures de développement économisées. La performance reçoit `N/M` pour les trois options et ne contribue pas au dénominateur.

---

## 1. Question évaluée et périmètre du benchmark

### Question

> Pour les routes et le modèle de données de cette SAÉ, quel choix respecte le sujet et quel compromis qualitatif existe entre le PHP maison actuellement livré, Symfony et Laravel ? Quelles mesures faudrait-il réaliser avant d’affirmer une différence de performances, de sécurité, de coût ou de main-d’œuvre ?

### Inclus

- API PHP JSON dans `projet/back/`, sa connexion PDO/MariaDB et son usage depuis le front statique ;
- conformité au sujet, fonctionnalités de sécurité disponibles, intégration des tests, maintenabilité et dépendances ;
- un protocole reproductible pour comparer les implémentations si une expérimentation hors rendu est autorisée.

### Exclus

- réécriture réelle du backend en Symfony ou Laravel ;
- mesure de performances, comparaison de mémoire ou benchmark de charge entre implémentations ;
- audit de sécurité certifiant l’application ou la conformité ASVS ;
- chronométrage de tâches par plusieurs développeurs, coût salarial, devis d’hébergement ou estimation d’économies réelles.

**État de réalisation :** aucune version Symfony/Laravel de l’API n’a été créée. Aucune des trois variantes n’a fait l’objet d’un test de charge contrôlé dans ce travail. L’environnement d’inspection antérieur ne disposait pas de PHP (`php: command not found`) ; les suites PHP n’y ont donc pas été lancées. Cette limite d’exécution ne signifie pas que les tests échouent ou réussissent.

---

## 2. Référence réelle : ce qui est dans le dépôt

### Architecture et taille du périmètre observé

Dans l’état du dépôt vérifié le 11 décembre 2026, `projet/back/public/index.php` contient **21 appels d’enregistrement de route** (`get`, `post` ou `delete`). Les dossiers `app/Controllers/`, `app/Models/`, `app/Services/` et `app/Core/` contiennent respectivement **7, 6, 2 et 9 fichiers PHP** de premier niveau. Le SQL déclare huit tables MariaDB/MySQL. Ces nombres ont été recomptés dans les sources ; ils décrivent l’arborescence actuelle, mais ne constituent pas à eux seuls un indicateur de qualité ou de complexité. Les relations réelles sont détaillées dans [`BASE_DE_DONNEES.md`](../BASE_DE_DONNEES.md).

| Élément | Implémentation observée | Implication pour le benchmark |
| --- | --- | --- |
| HTTP | `public/index.php`, `Core/Router.php`, `Request.php`, `Response.php` | Symfony/Laravel devraient reproduire les mêmes méthodes, chemins, statuts et enveloppes JSON. |
| Métier | Contrôleurs, modèles PDO et services maison | Une variante ne doit pas gagner en supprimant une règle métier ou un effet de bord attendu. |
| Base | MariaDB/MySQL via PDO ; schéma local `config/database.sql` | Même version, schéma, indexes et fixtures pour chaque essai. |
| Front | HTML/CSS/JS statiques avec `fetch('/api/...')` | Pas de rendu PHP à mesurer pour le front ; le benchmark porte sur l’API. |
| Tests du dépôt | 23 méthodes `SecurityTest`, 7 `IntegrationTest`, 20 scénarios `ApiContractTest` recensés | La présence de tests écrits n’est pas un rapport de réussite. Aucun résultat d’exécution n’est fourni par cette analyse. |
| Dépendances | Aucun `composer.json`/`composer.lock` n’a été trouvé dans `projet/back/` lors de l’inspection ; le README décrit néanmoins l’installation optionnelle de TCPDF par Composer. | Le reproductible build et la maintenance de TCPDF sont une dette à traiter, y compris sans framework. |

Pour les faits de sécurité détaillés (code observé, tests écrits, campagne historique, exécutions réellement établies et scénarios non exécutés), voir [`projet/SECURITE_CYBERSECURITE.md`](../../../projet/SECURITE_CYBERSECURITE.md). Ce rapport signale notamment un en-tête CORS wildcard et que l’authentification ne vérifie pas le champ `est_actif` dans le chemin inspecté ; ces constats ne sont pas transformés ici en « vulnérabilités corrigées » ou en tests passés.

---

## 3. Variantes comparées et compatibilité des versions

| Variante | Définition dans cette comparaison | Version de référence documentée | Compatibilité/maintenance publiée au 12/12/2026 |
| --- | --- | --- | --- |
| **A — PHP sans framework tiers** | Le backend actuel : PHP, MVC maison, PDO, routeur/autoloader maison. | Version PHP exacte à verrouiller pour la recette ; le stack du dépôt indique actuellement « PHP 8.2+ ». | PHP 8.2 reçoit des correctifs de sécurité jusqu’au 31 décembre 2026 ; 8.3 jusqu’au 31 décembre 2027 ; 8.4 jusqu’au 31 décembre 2028 ; 8.5 jusqu’au 31 décembre 2029 ; 8.6 jusqu’au 31 décembre 2030. Le runtime du serveur et celui des tests doivent être maintenus. |
| **B — Symfony** | Réécriture hypothétique du même contrat HTTP dans le framework, avec accès MariaDB et sécurité/test adaptés. | **Symfony 7.4 LTS**, choisi plutôt que la branche courte 8.2 pour un horizon LTS ; PHP 8.2+. | Correctifs de bugs jusqu’en novembre 2028 et de sécurité jusqu’en novembre 2029 selon les dates publiées par Symfony. |
| **C — Laravel** | Réécriture hypothétique du même contrat HTTP dans Laravel, avec accès MariaDB et middleware/session adaptés. | **Laravel 13**, version majeure publiée le 17 mars 2026 ; PHP 8.3+ (la documentation 13.x indique PHP 8.3 à 8.6). | Correctifs de bugs jusqu’au troisième trimestre 2027 et de sécurité jusqu’au 17 mars 2028 selon la politique de support publiée. |

Pour un **essai expérimental équitable**, choisir ensuite une version PHP commune encore supportée par ces deux versions de framework et par la plateforme de test — par exemple PHP 8.5 après vérification de compatibilité — et appliquer strictement la même version à la variante maison. Cette recommandation ne constitue pas une validation de l’application actuelle sous PHP 8.5/8.6. Le déploiement sur `linserv-info-01` et les extensions disponibles restent des contraintes de recette.

La mention « PHP 8.2+ » n’est pas une stratégie de maintenance suffisante : elle couvre des branches ayant des calendriers de fin de support différents. Choisir et contrôler une branche précise, puis planifier l’upgrade avant la fin des correctifs de sécurité.

---

## 4. Capacités et compromis attendus — sans les confondre avec des résultats

| Axe | PHP sans framework (référence actuelle) | Symfony 7.4 LTS (hypothèse) | Laravel 13 (hypothèse) |
| --- | --- | --- | --- |
| Routage / cycle HTTP | Routes et dispatch écrits dans le projet. | Routeur, middleware et composants de requête/réponse fournis par l’écosystème Symfony. | Routeur et middleware intégrés au framework. |
| Injection de dépendances | Instanciation et autoloading maison ; abstractions à faire évoluer localement. | Conteneur de services et injection de dépendances documentés. | Service container et résolution/injection documentés. |
| Authentification / autorisation | `Auth` et contrôleurs maison ; il faut maintenir manuellement les flux et leurs tests. | SecurityBundle fournit des mécanismes d’authentification/autorisation configurables ; users/providers, firewalls et contrôle d’accès sont à configurer. | Guards/providers et authentification de session documentés ; les rôles/permissions et routes doivent être configurés pour les besoins de l’application. |
| CSRF | Mécanisme maison à vérifier sur chaque mutation et chaque chemin. | Le composant CSRF doit être installé et activé ; les formulaires Symfony protègent par défaut, mais le contrat API JSON du projet doit être explicitement intégré/testé. | Le middleware du groupe `web` documente la vérification `Sec-Fetch-Site`, puis un repli sur token CSRF ; les routes API et SPA doivent être placées/configurées dans le bon mécanisme. |
| Tests | Lanceurs et classes maison existent ; résultat d’exécution non établi dans l’audit. | Parcours PHPUnit/unitaires, intégration et tests d’application documentés ; dépendances de test ajoutées par Composer. | PHPUnit/Pest et tests de fonctionnalités/HTTP intégrés à l’écosystème ; exécution et couverture restent à écrire. |
| Dépendances | Pas de graphe Composer complet enregistré dans le dépôt inspecté ; classes maison à maintenir. | Plusieurs composants Symfony et dépendances Composer ; `composer.lock`, revue et mises à jour requis. | Framework et dépendances Composer ; `composer.lock`, audit et mises à jour requis. |
| Déploiement | PHP + serveur web/Apache ; le code est relativement léger côté dépendances framework. | PHP, Composer, front controller/configuration Symfony et packages requis. | PHP, Composer, bootstrap/configuration Laravel et packages requis. |
| Performance | Non mesurée sur l’application. | Non mesurée sur l’application. | Non mesurée sur l’application. |

Un framework met à disposition des composants et des conventions ; cela ne protège pas automatiquement une route, ne garantit pas le bon middleware, n’assure pas l’absence de défaut métier et ne remplace pas un test. Inversement, l’absence de framework n’établit pas une supériorité en sécurité : elle transfère plus de responsabilités d’implémentation, de documentation et de vérification à l’équipe.

---

## 5. Sécurité du projet : évaluer des mécanismes, pas des noms de produits

### Éléments réels à conserver dans toute réécriture

Le benchmark d’application doit tester au minimum les mêmes exigences fonctionnelles et de sécurité pour les trois variantes :

1. connexion et déconnexion ; renouvellement de l’identifiant de session ; refus d’un compte inactif ;
2. routes client/admin, contrôle d’accès objet par objet et prévention de l’IDOR ;
3. rejet des mutations sans token CSRF valide ; `GET` sans changement d’état ;
4. requêtes PDO paramétrées pour les **valeurs** et liste blanche pour les identifiants SQL ;
5. encodage HTML en sortie, validation d’entrée et réponses d’erreur non détaillées ;
6. cookies `Secure`, `HttpOnly`, `SameSite` sur HTTPS ; politique CORS précise si l’application devient cross-origin ;
7. uploads/chemins de facture, limites, permissions, confidentialité des PDF ;
8. secret d’application et identifiants DB non codés en dur ni exposés aux images/journaux ;
9. journaux utiles sans mot de passe, token, session ID ou données personnelles inutiles.

Ce sont des contrôles à tester, pas des résultats présents dans ce document. L’OWASP ASVS 5.0.0 peut servir de catalogue de vérification versionné ; il ne faut pas annoncer une conformité ASVS sans matrice d’exigences, preuves et résultats.

### Comparaison de capacité de sécurité

| Sujet | PHP maison : constat et responsabilité | Symfony : capacité documentée, configuration encore requise | Laravel : capacité documentée, configuration encore requise |
| --- | --- | --- | --- |
| Sessions/authentification | Projet gère ses sessions et l’authentification ; la note sécurité décrit les limites détectées. | SecurityBundle, users/providers, firewalls, authentification et autorisation documentés. | Guards/providers, session et authentification documentés. |
| CSRF | Jeton et validation maison à couvrir par tests négatifs de chaque mutation. | Composant `symfony/security-csrf` à installer/activer ; les formulaires intégrés ont une protection automatique, ce qui n’implémente pas à lui seul notre API JSON. | Protection décrite dans le middleware `web`; les routes API peuvent avoir un autre groupe de middleware, donc leur couverture doit être vérifiée. |
| SQLi | `PDO::prepare()` lie des valeurs, pas des noms de colonnes ; le code générique doit aussi maîtriser les identifiants construits dynamiquement. | Doctrine/DBAL ou PDO et les paramètres restent à employer correctement ; aucune couche ORM ne neutralise un identifiant interpolé par erreur. | Query Builder/Eloquent donnent des méthodes structurées, mais SQL brut et identifiants dynamiques restent à contrôler. |
| XSS | Réponses JSON et front statique ; toute interpolation HTML dans le JavaScript doit être encodée selon le contexte. | Le moteur de template peut fournir un échappement automatique dans son usage normal ; l’API JSON et le code JavaScript doivent être traités à part. | Blade échappe par défaut certains rendus, mais sorties non échappées et injection côté JavaScript restent possibles. |
| Mise à jour de sécurité | Maintenir runtime PHP, code maison et chaque bibliothèque effectivement utilisée. | Maintenir le runtime et les paquets Symfony/Composer ; appliquer les mises à jour de la branche supportée. | Maintenir le runtime et les paquets Laravel/Composer ; suivre le cycle de la version majeure et les advisories. |
| Preuve de sécurité | Tests écrits présents, mais pas de résultat d’exécution attribuable à cet audit. | Aucun clone ou rapport de tests exécutés dans ce projet. | Aucun clone ou rapport de tests exécutés dans ce projet. |

**Conclusion sécurité :** les notes de C4 dans la grille mesurent la disponibilité de primitives documentées, pas le niveau de sécurité de l’application résultante. Une comparaison concluante exigerait la même matrice de tests, le même jeu de données, les mêmes critères OWASP et un résultat de chaque implémentation ; ce travail n’a pas été fait.

---

## 6. Maintenance, main-d’œuvre et coûts

### Nature du travail transféré

| Travail | PHP maison | Symfony/Laravel |
| --- | --- | --- |
| Livrer une route/feature courante | Implémenter et documenter les conventions, validation, erreurs, sécurité et tests maison. | Réutiliser routeur, middleware, services et outils documentés ; intégrer le domaine et suivre les conventions du framework. |
| Correction de sécurité générique | L’équipe repère, conçoit et corrige son propre mécanisme, puis teste les usages. | Le mainteneur peut publier une correction pour ses composants ; l’équipe doit mettre à jour les paquets et vérifier l’application/configuration. |
| Dépendances | Plus petit socle framework, mais pas nécessairement zéro dépendance : TCPDF est décrit comme dépendance Composer optionnelle et son verrouillage n’est pas commité dans le dépôt inspecté. | Plus grand inventaire Composer, fichier lock, audit d’advisories, revue des mises à jour et plan de montée de version. |
| Mise à niveau | PHP/serveur/extension et éventuellement bibliothèque ; tests d’intégration à conserver. | PHP + framework + composants/paquets ; versions de support publiées et migrations à valider. |
| Compétence de l’équipe | Maîtrise du code maison et de tous ses invariants. | Connaissance du framework et de ses conventions, mais réutilisation d’un écosystème plus large. |

Les deux frameworks principaux sont publiés sous licence MIT ; le coût de licence directe du cœur est donc **0 €** dans ce comparatif. Cela n’annule pas le coût des développeurs, de l’infrastructure, du support commercial éventuel, de la veille, des audits ou des mises à jour. PHP lui-même n’impose pas non plus de licence d’exécution payante. Aucun coût de main-d’œuvre n’est chiffré faute de journal d’heures et de coût horaire chargé fourni par l’équipe.

Pour mesurer plutôt que supposer une réduction de main-d’œuvre, chronométrer les mêmes tâches dans des prototypes isolés : ajout d’une route JSON avec validation, protection d’une mutation CSRF, ajout d’une règle d’autorisation, test de régression, correction d’un défaut, puis une mise à jour de sécurité. Enregistrer le temps d’implémentation, de revue, de test, de diagnostic et de mise à jour. Les lignes de code ou la durée d’une seule tâche ne suffisent pas à conclure au TCO.

Modèle de coût à renseigner :

```text
TCO sur N années = infrastructure + stockage/sauvegardes + coût des outils/support
                 + heures de réalisation × coût horaire chargé
                 + heures de maintenance/upgrade × coût horaire chargé
                 + migration/formation et recette
```

Dans ce dépôt, aucune mesure ne permet de conclure que la variante native ou un framework réduit le coût total ou le nombre de personnes. La grille donne seulement un jugement qualitatif sur les responsabilités et capacités documentées.

---

## 7. Grille de décision complète : règles, poids et scores

### 7.1 Échelle de notes

Chaque critère reçoit une note ordinale de 0 à 5 pour l’adéquation **à cette SAÉ** :

| Note | Règle d’attribution |
| ---: | --- |
| **0** | Option incompatible avec une contrainte obligatoire ou capacité absente pour le besoin observé. |
| **1** | Très faible adéquation ; lacune majeure ou beaucoup d’adaptations à construire. |
| **2** | Adéquation partielle ; travail spécifique substantiel ou limites importantes. |
| **3** | Réponse acceptable, avec adaptations et limites à documenter. |
| **4** | Bon appui pour le besoin ; adaptations limitées. |
| **5** | Adéquation directe, fortement soutenue par la contrainte ou les capacités documentées. |
| **N/M** | Non mesuré ou données insuffisantes ; ce n’est **pas** zéro et ce n’est pas un résultat à inférer. |

### 7.2 Formule et règle d’admissibilité

Pour une note numérique `s` et un poids `w` :

```text
points du critère = w × s / 5
score normalisé = 100 × somme(points numériques) / somme(poids numériques évalués)
```

Les poids totalisent 100. `C9` a un poids de 3, mais comme il est `N/M` pour les trois variantes, ses 3 points sont retirés du dénominateur : la somme réellement évaluée est **97**.

**Règle éliminatoire C1 :** toute option utilisant un framework PHP tiers a une note de 0 à « conformité au sujet » et est rejetée pour le rendu, quelle que soit sa somme pondérée. Les autres critères ne compensent pas une non-conformité obligatoire. Le score sert ensuite à expliquer les compromis ; il n’est ni une note officielle ni un classement universel.

### 7.3 Poids retenus et résultat détaillé

| Critère | Poids | PHP maison | Symfony 7.4 | Laravel 13 | Pourquoi ce poids / preuve de notation |
| --- | ---: | ---: | ---: | ---: | --- |
| **C1 — Conformité au cahier des charges** | **35** | **5** | **0** | **0** | Poids dominant et critère éliminatoire : le sujet impose PHP et interdit explicitement les frameworks. Le code maison est admissible ; Symfony/Laravel ne le sont pas pour ce rendu. |
| **C2 — Objectif pédagogique MVC « à la main »** | **15** | **5** | **2** | **2** | Le socle actuel rend directement observables routeur, contrôleurs, modèles PDO et réponses. Un framework garde des contrôleurs et modèles, mais remplace ou abstrait les mécanismes que la SAÉ demande de réaliser « à la main ». |
| **C3 — Livraison / fonctions prêtes à l’emploi** | **10** | **2** | **5** | **5** | Le socle maison doit développer/assembler ses propres conventions. Les frameworks documentent de nombreux composants déjà intégrés. Notes de capacité, pas des heures gagnées mesurées sur DataMining. |
| **C4 — Primitives de sécurité disponibles** | **10** | **2** | **4** | **4** | Le projet maison porte ses mécanismes dans le dépôt ; Symfony/Laravel documentent des outils d’authentification, de session, d’autorisation et CSRF. La note n’est pas un taux de vulnérabilités ; activation, configuration et code restent à auditer. |
| **C5 — Tests et intégration au développement** | **8** | **2** | **5** | **5** | Tests/lanceurs maison présents sans exécution validée ici ; PHPUnit et parcours de test intégrés sont documentés dans les deux écosystèmes. Aucun nombre de tests ou taux de couverture framework n’a été mesuré sur ce projet. |
| **C6 — Maintenabilité / conventions** | **7** | **2** | **5** | **5** | La solution maison doit maintenir localement son contrat, son routeur, sa sécurité et son outillage. Les frameworks ont des conventions, documentation et calendrier amont ; ils imposent aussi la maintenance et les migrations de dépendances. Aucun suivi longitudinal n’a été fait. |
| **C7 — Compatibilité PHP / serveur cible** | **7** | **4** | **4** | **4** | Les trois options peuvent fonctionner dans un environnement PHP compatible, mais le SAPI, versions PHP, extensions et contraintes de `linserv-info-01` doivent être vérifiés. Aucun prototype n’a été déployé sur la cible. |
| **C8 — Dépendances / complexité d’exploitation** | **5** | **4** | **2** | **2** | Le code actuel n’embarque pas de framework et son graphe de dépendances constaté est plus petit, avec une réserve sur TCPDF/Composer. Les frameworks ajoutent un ensemble de paquets et le cycle de gestion Composer. Ce n’est pas une mesure de RAM/disque. |
| **C9 — Performance du backend DataMining** | **3** | **N/M** | **N/M** | **N/M** | Aucun clone Symfony/Laravel ni essai contrôlé des mêmes routes n’a été réalisé. Exclu du score, pas imputé comme zéro. Aucun résultat TechEmpower externe ne remplace cette mesure. |
| **Total des poids évalués** | **97** |  |  |  | Les 3 points de C9 non mesuré sont omis. |
| **Points pondérés** | — | **73,6** | **46,6** | **46,6** | Somme de `poids × note / 5` pour C1 à C8. |
| **Score normalisé** | — | **75,9 / 100** | **48,0 / 100** | **48,0 / 100** | `73,6 / 97 × 100`; `46,6 / 97 × 100`. Arrondi à un chiffre après la virgule. |

### 7.4 Exemple de calcul vérifiable

Pour PHP maison :

```text
C1 35×5/5 = 35      C2 15×5/5 = 15       C3 10×2/5 = 4
C4 10×2/5 = 4       C5  8×2/5 = 3,2      C6  7×2/5 = 2,8
C7  7×4/5 = 5,6     C8  5×4/5 = 4
Total = 73,6 points sur 97 évalués ; normalisé = 75,9 / 100.
```

Pour Symfony et Laravel :

```text
C1 35×0/5 = 0       C2 15×2/5 = 6        C3 10×5/5 = 10
C4 10×4/5 = 8       C5  8×5/5 = 8        C6  7×5/5 = 7
C7  7×4/5 = 5,6     C8  5×2/5 = 2
Total = 46,6 points sur 97 évalués ; normalisé = 48,0 / 100.
```

**Pourquoi le score maison est plus élevé :** le critère obligatoire C1 pèse 35 % et les objectifs d’apprentissage à la main C2 pèsent 15 %. Ce sont des critères conçus pour cette SAÉ. Si l’interdiction des frameworks disparaissait, il faudrait refaire la pondération en fonction d’un objectif métier/production, pas conserver mécaniquement les mêmes scores.

**Pourquoi Symfony/Laravel ont les mêmes valeurs :** la grille attribue les mêmes notes ordinales à leurs familles de capacités, parce qu’aucun prototype local n’a départagé leurs coûts, sécurité ou performances. Cela ne signifie pas que leurs APIs, versions, cycles de support ou dépendances sont identiques ; leurs sources de versionnement sont distinctes et listées en fin de document.

---

## 8. Résultat de performance : aucune comparaison contrôlée n’est disponible

### Benchmarks existants dans le dépôt

- [`BENCHMARKS.md`](BENCHMARKS.md) compile des résultats publics de technologies et de frameworks. Ils n’exécutent pas l’API DataMining avec son schéma, son jeu de données, ses sessions, ses contrôleurs, son serveur web et sa configuration.
- [`BENCHMARK_MVC.md`](BENCHMARK_MVC.md) utilise une grille qualitative d’architectures. Ses scores ne sont pas des requêtes/seconde, des latences, des heures ni des mesures CPU/RAM ; les variantes décrites ne sont pas des implémentations framework exécutées.
- TechEmpower teste des implémentations sur des scénarios normalisés. Ses résultats ne permettent pas d’attribuer un chiffre à ce backend ou de prédire le résultat d’une réécriture de cette application.

En conséquence, la conclusion performance est : **PHP natif contre Symfony/Laravel pour l’application réelle — non mesuré**. Aucun score de la grille ne peut être cité comme preuve que « le PHP natif est plus rapide » ou qu’un framework serait plus lent.

### Protocole à suivre pour obtenir des résultats réels

Cette section est une procédure proposée. Elle n’a pas été exécutée et ses valeurs sont des variables à choisir avant le benchmark.

1. **Construire trois implémentations fonctionnellement équivalentes** : code actuel, Symfony 7.4 LTS et Laravel 13, chaque variante reproduisant les contrats et règles métier. La réécriture framework est interdite pour le rendu courant ; cette étape ne peut être faite que dans un cadre autorisé.
2. **Figer l’environnement** : même hôte/VM, OS, architecture CPU, PHP patch, extensions, SAPI/web server, OPcache, paramètres de workers, limites CPU/mémoire, TLS et niveau de logs ; même MariaDB, schéma, indexes et jeu de données. Consigner commit et digests d’image.
3. **Aligner les effets de bord** : utiliser un faux provisioning identique sur toutes les variantes ; avoir les mêmes résultats SQL et réponses HTTP. Ne pas inclure une attente réseau, commande shell ou rendu PDF dans une variante seulement.
4. **Scénarios minimaux** : `GET /api/offers`; login puis route authentifiée (`/api/dashboard`); mutation `/api/orders` avec session/CSRF valides et provisioning simulé ; téléchargement PDF mesuré dans un scénario séparé si TCPDF est installé partout.
5. **Charge** : smoke test, charge moyenne issue d’un trafic attendu, stress test et test prolongé. Les paliers (par ex. 1, 10 et 50 utilisateurs virtuels) ne sont que des propositions initiales ; les calibrer à partir d’un objectif documenté. Effectuer une chauffe identique, puis au moins cinq répétitions dans un ordre randomisé.
6. **Mesures** : latence p50/p95/p99, requêtes/seconde, taux d’erreurs HTTP, CPU, pic/moyenne mémoire du processus/conteneur, nombre/durée des requêtes SQL et occupation disque. Publier scripts k6, thresholds, données, logs et versions exactes.
7. **Règle d’interprétation** : un candidat ne gagne pas simplement parce que sa médiane d’un seul run est meilleure. Rapporter dispersion/variabilité, incertitudes, et les compromis fonctionnels/sécurité ; ne publier un classement qu’après répétitions et comparaison de la même réponse utile.

### Mesurer les heures plutôt que supposer une réduction de main-d’œuvre

Pour une comparaison de productivité, faire réaliser les mêmes tâches par développeurs de compétences comparables, dans un ordre alterné : création d’une route filtrée, mutation CSRF, contrôle d’accès client/admin, test de régression, diagnostic d’un incident simulé et mise à jour de sécurité. Chronométrer réalisation, revue, tests, correction et mise à jour d’un cycle, sans compter deux fois l’apprentissage initial.

Une comparaison honnête doit inclure l’effort d’implémentation initiale **et** l’entretien des dépendances/versions. Sans journaux d’heures ni prototypes, les affirmations « moins de développeurs », « moins de maintenance » ou « moins cher » restent des hypothèses.

---

## 9. Décision pour le rendu et recommandations

1. **Conserver PHP sans framework tiers** tant que la section 3.4 du sujet demeure en vigueur.
2. **Ne pas motiver ce choix par la performance.** Aucune mesure de cette API ne permet d’établir une supériorité de vitesse.
3. **Réduire la maintenance maison par des contrôles ciblés** : centraliser validation/réponses, corriger les défauts déjà relevés, exécuter les suites dans un environnement PHP équipé, enregistrer leurs résultats et assurer les mises à jour du runtime et des bibliothèques.
4. **Verrouiller une branche PHP maintenue** et vérifier la compatibilité avec la cible IUT avant d’upgrader ; l’étiquette générique « 8.2+ » masque les fins de support différentes.
5. **Rendre les dépendances reproductibles**, notamment TCPDF : ajouter un manifeste/lockfile contrôlé si la dépendance est conservée et utiliser l’audit Composer en CI ou avant livraison.
6. **Si le cadre change**, réaliser des prototypes Symfony/Laravel séparés et refaire la grille sans les poids d’interdiction/pédagogie, puis lancer les protocoles de performance, sécurité, heures et TCO ci-dessus.

La grille actuelle choisit la solution **conforme** au sujet, pas la meilleure technologie toutes situations confondues. Pour le périmètre imposé, la décision est nette ; pour la performance, la sécurité comparée, les économies de temps et le coût total, le résultat demeure **non mesuré**.

---

## 10. Sources détaillées

### Sources du projet

- [Cahier des charges, section 3.4 — « Aucun framework n’est autorisé »](../../Cahier_des_charges_SAE_S3.01_DataMining.md#34-contraintes) — contrainte éliminatoire et PHP imposé.
- [`projet/back/`](../../../projet/back) — code PHP, routes, modèles PDO, services et tests effectivement présents.
- [`projet/front/`](../../../projet/front) — pages statiques et appels `fetch('/api/...')`.
- [`BASE_DE_DONNEES.md`](../BASE_DE_DONNEES.md) — schéma MariaDB/MySQL réellement livré.
- [`SECURITE_CYBERSECURITE.md`](../../../projet/SECURITE_CYBERSECURITE.md) — code sécurité observé, tests écrits, observations et scénarios non exécutés.
- [`BENCHMARKS.md`](BENCHMARKS.md) et [`BENCHMARK_MVC.md`](BENCHMARK_MVC.md) — résultats externes et grilles qualitatives à ne pas présenter comme mesures comparatives de cette API.

### PHP, versions et Composer

1. PHP, [Supported Versions](https://www.php.net/supported-versions.php) — durée de support par branche ; source à revérifier avant un upgrade.
2. PHP, [PDO::prepare](https://www.php.net/manual/en/pdo.prepare.php) — marqueurs pour les valeurs et limites pour les noms d’identifiants.
3. PHP, [PDO transactions](https://www.php.net/manual/en/pdo.transactions.php) — interface de transaction.
4. PHP, [password_hash](https://www.php.net/manual/en/function.password-hash.php) et [password_verify](https://www.php.net/manual/en/function.password-verify.php) — primitives de hachage et vérification, pas preuve d’application correcte dans tous les flux.
5. Composer, [Introduction](https://getcomposer.org/doc/00-intro.md) — manifeste, dépendances et installation.
6. Composer, [CLI — install/update/audit](https://getcomposer.org/doc/03-cli.md#audit) — verrouillage via `composer.lock`, mise à jour et audit des advisories.

### Symfony

7. Symfony, [Release 7.4](https://symfony.com/releases/7.4) — branche LTS, version PHP minimale et dates de maintenance.
8. Symfony 7.4, [Service Container](https://symfony.com/doc/7.4/service_container.html) — injection de dépendances.
9. Symfony 7.4, [Security](https://symfony.com/doc/7.4/security.html) — SecurityBundle, users/providers, firewalls et contrôle d’accès.
10. Symfony 7.4, [CSRF Protection](https://symfony.com/doc/7.4/security/csrf.html) — composant à installer/activer et comportement des formulaires.
11. Symfony 7.4, [Testing](https://symfony.com/doc/7.4/testing.html) — PHPUnit, tests unitaires, intégration et application.
12. Symfony, [Licence du framework](https://github.com/symfony/symfony/blob/7.4/LICENSE) — MIT pour le code de ce dépôt.

### Laravel

13. Laravel 13, [Release Notes / Support Policy](https://laravel.com/php/docs/13.x/releases) — compatibilité PHP, calendrier annuel et support de versions.
14. Laravel 13, [Service Container](https://laravel.com/php/docs/13.x/container) — injection et résolution de dépendances.
15. Laravel 13, [Authentication](https://laravel.com/php/docs/13.x/authentication) — guards, providers et sessions.
16. Laravel 13, [CSRF Protection](https://laravel.com/php/docs/13.x/csrf) — middleware documenté, vérification d’origine et token de repli ; la route/middleware API doit être vérifiée.
17. Laravel 13, [Testing](https://laravel.com/php/docs/13.x/testing) — PHPUnit/Pest et tests de fonctionnalité.
18. Laravel Framework, [LICENSE 13.x](https://github.com/laravel/framework/blob/13.x/LICENSE.md) — MIT pour le code de ce dépôt.

### Sécurité et méthode de mesure

19. OWASP, [Application Security Verification Standard (ASVS) 5.0.0](https://asvs.owasp.org/) — exigences versionnées pour concevoir et tester des contrôles ; cette référence ne signifie pas que le projet est conforme.
20. OWASP, [CSRF Prevention](https://cheatsheetseries.owasp.org/cheatsheets/Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.html) — tokens, cookies SameSite et défense en profondeur ; CORS ne remplace pas la protection CSRF.
21. OWASP, [SQL Injection Prevention](https://cheatsheetseries.owasp.org/cheatsheets/SQL_Injection_Prevention_Cheat_Sheet.html) ; [XSS Prevention](https://cheatsheetseries.owasp.org/cheatsheets/Cross_Site_Scripting_Prevention_Cheat_Sheet.html) ; [Password Storage](https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html) ; [Session Management](https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet.html) ; [Authorization](https://cheatsheetseries.owasp.org/cheatsheets/Authorization_Cheat_Sheet.html) — familles de contrôles pertinentes pour les mêmes scénarios.
22. Grafana k6, [API load testing](https://grafana.com/docs/k6/latest/testing-guides/api-load-testing/) — scénarios de charge API ; [Thresholds](https://grafana.com/docs/k6/latest/using-k6/thresholds/) — seuils de réussite définis avant le test.
23. TechEmpower, [Framework Benchmarks](https://www.techempower.com/benchmarks/) — benchmark externe de tests standardisés ; cité seulement pour délimiter sa portée, aucune valeur externe ne sert à noter le backend DataMining.
