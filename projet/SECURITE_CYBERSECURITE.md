# Note de cybersécurité — application DataMining

**Projet scolaire :** SAÉ S3.01 — Société de Data Mining

**Mise à jour :** 20 décembre 2026

**Périmètre :** application PHP/JavaScript, API, sessions, contrôles d’accès et résultats de recette disponibles dans le dépôt.

> Cette note est une synthèse de sécurité adaptée à un projet scolaire. Elle distingue les protections visibles dans le code des tests exécutés et de leurs limites. Elle ne constitue ni un audit d’intrusion exhaustif ni une certification OWASP.

## 1. Bilan en bref

Le projet possède une couverture de sécurité automatisée utile pour une recette scolaire. Dans le compte-rendu de `run_reg_suite.py` fourni par l’utilisateur, les résultats annoncés sont :

- **API : 128/128 tests réussis** ;
- **AUTH : 20 cas réussis** ;
- **CART : 14 cas réussis** ;
- **ORD : 25 cas réussis** ;
- **FACT : les cas sélectionnés FACT-01/02/03/07/09/11/16/18 réussis**.

Le compte-rendu signale des schémas et comptes SQL temporaires supprimés à la fin des scénarios. Une exécution antérieure de DEP-09 rapporte également cinq contrôles CORS réussis : même origine autorisée, origine externe refusée, sans `Access-Control-Allow-Origin`.

Ces résultats sont **rapportés par l’utilisateur**; ils n’ont pas été exécutés par l’agent dans cet environnement. Ils valident les scénarios précis présents dans les suites, pas l’absence générale de vulnérabilités.

### Statut de preuve

| Niveau | Signification |
|---|---|
| **Code** | Un contrôle est présent dans le dépôt; son fonctionnement réel n’est pas encore prouvé par cette seule observation. |
| **Test écrit** | Un scénario existe, mais aucun résultat récent n’est indiqué. |
| **Exécution rapportée** | Le compte-rendu utilisateur indique un résultat; le périmètre et les limites du test sont conservés. |
| **À vérifier** | Une observation signale un risque ou une couverture insuffisante. |

## 2. Protections couvertes par les tests

La suite HTTP `projet/back/tests/ApiContractTest.php` comprend des scénarios de contrats et de sécurité. Le dernier compte-rendu rapporte 128 assertions réussies, dont les contrôles portant notamment sur :

- injections SQL et charges XSS sur les interfaces API testées ;
- mutations sans CSRF et contrôle d’accès aux commandes/factures ;
- en-têtes HTTP, CORS et attributs du cookie de session ;
- routes authentifiées, données d’entrée mal formées et mass assignment ;
- limitation des tentatives et commandes concurrentes.

Les suites navigateur/API rapportées ajoutent notamment :

- AUTH-01 à AUTH-20 : connexion, session, déconnexion, refus d’accès anonyme, CSRF, limiteur et compte inactif ;
- CART-01 à CART-14 : panier, validation d’offre, prix non falsifiable, CSRF, isolation des clients et panier vide ;
- ORD-01 à ORD-25 : commande, provisionnement, atomicité, CSRF, double soumission et IDOR ;
- FACT-07 et d’autres scénarios FACT : contrôle d’accès facture, PDF et traitement de commande/facture.

Les cas API/backend utilisent des fixtures ou des schémas isolés selon le scénario. Les contrôles UI FACT indiqués dans les rapports utilisent des réponses API simulées : ils valident l’interface et ses interactions, mais pas à eux seuls une session navigateur connectée à la base de données réelle.

### Tests PHP distincts

`SecurityTest.php` contient des tests unitaires de helpers; `IntegrationTest.php` contient des contrôles liés aux modèles et à la base. **Le compte-rendu REG fourni ne montre pas le lancement de `php projet/back/tests/run.php`** (qui lance ces deux classes). Ils ne sont donc pas comptés comme exécutés ici.

Pour les lancer, configurer d’abord PHP et une base de test jetable. Le lanceur d’intégration utilise la configuration DB PHP; il ne faut jamais le diriger vers la base de production :

```bash
php projet/back/tests/run.php
```

La suite de contrats API a déjà été rapportée réussie via le runner REG. Elle peut aussi être lancée indépendamment :

```bash
php projet/back/tests/run-api.php
```

## 3. Résultats de déploiement consignés

Les éléments suivants sont repris de la matrice d’exécution et des comptes-rendus utilisateur :

| Contrôle | Résultat rapporté | Limite ou suite |
|---|---|---|
| DEP-02 — jeton CSRF | `GET /api/csrf` répond avec un jeton non vide. | Ne prouve pas seul le rejet de toute mutation sans jeton; les suites CART/ORD/AUTH complètent ce contrôle. |
| DEP-06 — en-têtes | Les en-têtes attendus sont présents sur la réponse API. | **Des en-têtes apparaissent en double** (notamment `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`) dans le rapport de déploiement. À nettoyer puis à vérifier sur réponses normales, erreurs et PDF. |
| DEP-07 — HTTPS | Depuis `sae-client`, un appel HTTPS strict a réussi après installation du certificat interne dans son magasin de confiance. | Cette confiance est propre à cette machine; les autres clients doivent configurer leur confiance séparément. |
| DEP-09 — CORS | Cinq contrôles navigateur rapportés réussis; les origines externes n’obtiennent pas de droit CORS. API contract 128/128 inclut aussi le contrôle CORS. | Refaire après toute modification de l’origine ou du proxy. |

## 4. Points à vérifier avant une conclusion de sécurité

### Configuration des secrets

`projet/back/config/config.php` contient des valeurs de repli de démonstration pour la base (`DB_USER`, `DB_PASS`) et `APP_KEY`. Leur présence dans le code ne prouve pas qu’elles sont utilisées par le serveur; il faut vérifier que le déploiement fournit ses propres variables d’environnement et ne tombe pas silencieusement sur ces valeurs. Ne pas publier de vrais secrets dans le dépôt ou les rapports.

### En-têtes

Les doublons constatés par DEP-06 sont le défaut de configuration le plus concret restant dans les preuves fournies. Les réponses sont composées par PHP et `.htaccess`; choisir une source d’autorité pour éviter la duplication. La politique CSP/HSTS doit être décidée selon le déploiement HTTPS et vérifiée au niveau du serveur, pas déduite de la seule suite API.

### Couverture qui ne vaut pas pentest

- FACT-12 (path traversal du PDF) n’était pas dans la sélection FACT du dernier run REG fourni. La matrice contient toutefois un résultat FACT-12 antérieur; rejouer ce cas après tout changement du contrôle de chemin.
- Les tests XSS API ne couvrent pas tous les contextes HTML/DOM du navigateur.
- Les scénarios de tests ne remplacent pas une vérification des dépendances, une analyse statique complète, un test d’intrusion ou une revue de configuration serveur.
- Les tests automatisés ne prouvent pas la sécurité de composants tiers, de l’hôte Linux, de TLS pour tous les clients ni de secrets non visibles dans le dépôt.

## 5. Commandes de recette recommandées

Suite REG de composants isolés, depuis la racine du dépôt :

```bash
python -m pip install -e '.[browser-test]'  # une fois par environnement
python tests/browser/run_reg_suite.py --admin-via-sudo
```

Tests PHP unitaires/intégration, **uniquement avec DB de test configurée** :

```bash
php projet/back/tests/run.php
```

Les résultats doivent être conservés avec la date, le commit testé, l’environnement, les cas exécutés et les limites (fixtures simulées, base isolée, HTTPS/TLS, etc.). Le statut `Réussi` s’applique au cas effectivement vérifié; il ne signifie pas « application certifiée ».

## Conclusion adaptée au projet

Pour un projet scolaire, les tests rapportés constituent une **bonne base de recette de sécurité** : ils couvrent plusieurs risques importants et ont été exécutés sur des fixtures/schémas isolés. Avant de présenter la note finale, les améliorations proportionnées sont : (1) lancer la suite PHP `run.php` en environnement jetable, (2) corriger les en-têtes dupliqués, et (3) confirmer que les secrets de démonstration ne sont pas utilisés en production. Aucune conformité formelle ou absence générale de vulnérabilité n’est revendiquée.
