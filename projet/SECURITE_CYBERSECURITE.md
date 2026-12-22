# Cybersécurité — contrôles présents, tests et preuves

> **Projet :** SAÉ S3.01 — Société de Data Mining
> **Périmètre :** backend PHP, front associé et observations de déploiement consignées
> **Inventaire du dépôt :** 11 décembre 2026
> **Sources de preuve :** code de `projet/back/`, suites de tests et campagne manuelle du 11 décembre 2026.

## Synthèse et règle de lecture

Cette note distingue quatre choses qui ne sont pas interchangeables :

1. un mécanisme **visible dans le code** ;
2. un scénario de test **écrit dans le dépôt** ;
3. un test **effectivement exécuté** avec son résultat ;
4. une observation **manuelle consignée** avec ses limites.

Les suites automatiques contiennent **23 méthodes** dans `SecurityTest.php`, **7 méthodes** dans `IntegrationTest.php` et **20 scénarios** dans `ApiContractTest.php`. Ce sont des méthodes présentes, pas des résultats de test. **Les suites PHP n’ont pas été exécutées dans cet audit** : la commande PHP est indisponible dans cet environnement (`php: command not found`). Aucune de ces suites n’est donc déclarée « passée » ou « approuvée » ici.

La campagne manuelle consignée le 11 décembre rapporte des observations positives partielles pour `DEP-02`, `DEP-06` et `DEP-07`. Elles ne valident pas à elles seules les contrôles CSRF, les permissions, les en-têtes sans doublon ou la confiance du certificat TLS. Les parcours manuels d’authentification, de CSRF, d’IDOR, d’injection et de path traversal restent notamment non exécutés.

> **Aucune certification OWASP ASVS, aucun audit d’intrusion exhaustif et aucune approbation globale de sécurité ne sont revendiqués.** OWASP ASVS fournit des exigences à vérifier ; la présence d’un contrôle ou d’un test ne constitue pas une preuve de conformité.

---

## 1. Périmètre et statut des preuves

### Échelle utilisée dans ce document

| Statut | Signification |
| --- | --- |
| **Code observé** | Le mécanisme a été repéré à l’emplacement indiqué. Cela ne démontre pas à lui seul qu’il est appelé dans tous les flux ni qu’il est correct. |
| **Test écrit — non exécuté ici** | Un scénario existe dans le dépôt, mais aucun résultat d’exécution n’est établi par cette revue. |
| **Observation manuelle consignée** | La fiche de campagne rapporte une commande ou un comportement réellement observé ; cette observation n’a pas été rejouée par l’agent. |
| **Non exécuté** | La matrice de campagne marque explicitement ce parcours `Non exécuté`. |
| **Écart / à vérifier** | Le code ou les preuves disponibles ne satisfont pas ou ne démontrent pas le résultat attendu. |

### Suites automatiques présentes

| Fichier | Méthodes/scénarios présents | Portée et conditions |
| --- | ---: | --- |
| [`back/tests/SecurityTest.php`](./back/tests/SecurityTest.php) | **23 méthodes** | Tests directs de fonctions/helpers : échappement, CSRF, redirections, validation, limiteur, session, erreurs et présence d’en-têtes dans le code. La majorité n’émet pas de vraie requête HTTP. |
| [`back/tests/IntegrationTest.php`](./back/tests/IntegrationTest.php) | **7 méthodes** | Six tests liés aux modèles et à la base ne sont appelés que si la connexion DB fonctionne ; `testValidationController()` est appelé dans les deux cas. `testIdorInvoice()` ne fait pas un appel HTTP au contrôleur. |
| [`back/tests/ApiContractTest.php`](./back/tests/ApiContractTest.php) | **20 scénarios** | Requêtes HTTP cURL, fixtures client/facture/commande et suppression de ces fixtures. Requiert PHP 8+, cURL, PDO MySQL/MariaDB et une base de test accessible. |

La note antérieure annonçait 33 tests unitaires dans `SecurityTest.php`. Le comptage direct des déclarations donne **23**, et non 33. Le lanceur `run.php` regroupe la suite de sécurité et l’intégration ; `run-api.php` exécute les 20 scénarios API. La présence de ces commandes ne signifie pas qu’elles ont été lancées.

### Lancer les tests dans un environnement approprié

```bash
# Après configuration PHP et de la base de test
php projet/back/tests/run.php
php projet/back/tests/run-api.php

# Lint et suites du dépôt selon le script racine
./test_all.sh
```

Les tests d’intégration et d’API écrivent des données. Les exécuter uniquement sur une **base jetable de test**, jamais sur une base de production. Le script API utilise une connexion DB issue de la configuration PHP ; confirmer que cette configuration pointe vers la base de test avant lancement.

---

## 2. Résultats manuels consignés le 11 décembre 2026

| ID | Ce qui a été observé selon la fiche | Limite — ce qui n’est pas approuvé par cette preuve |
| --- | --- | --- |
| `DEP-02` | `GET /api/csrf` depuis `sae-client` a répondu HTTP 200 avec un `csrfToken` non vide. Le cookie observé contenait `Secure`, `HttpOnly` et `SameSite=Lax`. | Confirme une réponse et des attributs de cookie sur ce parcours. Ne teste pas le rejet d’une mutation avec token absent, invalide ou d’une autre session. |
| `DEP-06` | Les en-têtes de sécurité attendus ont été observés sur le serveur. | La fiche signale des **en-têtes dupliqués** et `Access-Control-Allow-Origin: *`. La présence n’équivaut pas à une configuration approuvée. |
| `DEP-07` | Pages statiques et routes API testées ont répondu HTTP 200 en HTTPS avec `curl -k`. Le certificat Apache est auto-signé. | `-k` désactive la vérification du certificat. La confiance de chaîne/nom dans un navigateur n’a pas été testée ; la fiche la marque non vérifiée. |

Ces résultats sont recopiés depuis [`tests-manuels/SUIVI_CAMPAGNE_2026-12-11.md`](./tests-manuels/SUIVI_CAMPAGNE_2026-12-11.md) et [`MATRICE_EXECUTION.csv`](./tests-manuels/MATRICE_EXECUTION.csv). Ils n’ont pas été rejoués pendant l’audit du code.

### Contrôles de sécurité explicitement non exécutés dans la matrice

La matrice marque `Non exécuté` pour `DEP-09` (CORS et origine), `AUTH-01` à `AUTH-20`, `CART-06` (CSRF panier), `DOM-05` (injection/path traversal via domaine), `ORD-16` (IDOR commande), `ORD-18` (CSRF commande), `FACT-07` (IDOR facture), `FACT-12` (path traversal PDF), `REG-03` (régression de sécurité) et `REG-04` (isolation des clients). D’autres parcours fonctionnels peuvent également être non exécutés ; consulter le CSV pour le statut complet.

---

## 3. Contrôles et scénarios de test par thème

| Thème | Mécanisme repéré dans le code | Test présent / preuve | Statut et limites actuelles |
| --- | --- | --- | --- |
| **Injection SQL** | Les requêtes de modèles passent par `Model::query()` (`prepare()` puis `execute()`), avec `PDO::ATTR_EMULATE_PREPARES=false` dans `Database.php`. | `IntegrationTest::testSqlInjectionClient`, `testSqlInjectionDomaine`, `ApiContractTest::testApi06SqlInjection`. | **Test écrit — non exécuté ici.** La paramétrisation protège les valeurs SQL, pas les identifiants. `Model::create()`/`update()` concatènent des clés de colonnes fournies au modèle : les appelants doivent garder ces clés contrôlées par le code ou appliquer une liste d’autorisation. |
| **XSS / encodage de sortie** | `Security::escape()` et `escapeAttr()` utilisent `htmlspecialchars(ENT_QUOTES \| ENT_SUBSTITUTE, 'UTF-8')`. Dans le JavaScript relevé, les assignations `innerHTML` trouvées servent à vider des conteneurs ; les valeurs dynamiques sont principalement affectées comme texte. | Trois méthodes unitaires testent les helpers (`testXssEscape`, `testXssEscapeAttr`, `testXssPayloadsBlocked`) ; `API-07` vérifie des charges sur l’API de recherche et de domaine. | **Test écrit — non exécuté ici.** Les tests du helper ne couvrent pas tous les contextes d’affichage. L’API JSON et le DOM réel du navigateur ne sont pas testés de bout en bout par ces assertions ; pas de certification anti-XSS. |
| **CSRF** | `Security::csrfToken()` produit un token aléatoire de session ; `csrfOk()` le compare avec `hash_equals()`. `Controller::requireCsrf()` est utilisé pour login/logout, mutations du panier et création de commande. | Quatre tests helper (`testCsrfTokenGeneration`, `Validation`, `TokenTampered`, `EmptyToken`) ; `API-08` envoie des mutations sans jeton ; `DEP-02` observe seulement l’émission d’un token. | **Test écrit — non exécuté ici.** `DEP-02` ne prouve pas le rejet des mutations. La matrice manuelle marque les parcours AUTH/CART/ORD concernés non exécutés. |
| **Authentification et accès anonyme** | Les contrôleurs de dashboard, factures, commandes, domaines et panier appellent `requireAuth()` ou vérifient la session. `AuthController::login()` valide le format d’e-mail et vérifie le mot de passe par `password_verify()`. | `API-15` teste les domaines anonymes ; `API-16` teste le panier anonyme ; plusieurs parcours d’authentification sont prévus dans la matrice. | **Code observé ; tests écrits — non exécutés ici.** Aucun résultat de campagne n’approuve l’ensemble des routes protégées. |
| **Compte désactivé** | La table `clients` contient `est_actif`, mais `AuthController::login()` ne vérifie pas cette valeur avant de créer la session. | La matrice contient `AUTH-12` pour tenter une connexion d’un compte inactif. | **Écart à corriger et retester.** `AUTH-12` est `Non exécuté`. Le code actuel ne démontre pas le refus d’un compte où `est_actif = 0`. |
| **Autorisation / IDOR** | `OrderController::show()` vérifie le propriétaire de la commande ; `InvoiceController::show()` et `pdf()` vérifient `client_id`. Les listes filtrent par client. | `API-09` crée deux clients et teste les accès HTTP aux commandes/factures ; `IntegrationTest::testIdorInvoice` ne teste pas le contrôleur HTTP, il compare principalement les identifiants associés. | **Test écrit — non exécuté ici.** La vérification unitaire d’intégration est limitée. Les tests manuels `ORD-16` et `FACT-07` restent non exécutés. |
| **Path traversal de PDF** | `InvoiceController::pdf()` canonicalise dossier et fichier par `realpath()` et exige que le chemin résolu du PDF reste sous `INVOICE_DIR`. | Aucun scénario automatisé de path traversal PDF n’a été repéré dans les 20 méthodes API ou les 23 méthodes de `SecurityTest.php`. La matrice prévoit `FACT-12`. | **Code observé ; test manuel `FACT-12` non exécuté.** Ne pas présenter la protection comme éprouvée par une charge de traversal. |
| **Fixation de session et attributs de cookie** | `Auth::start()` configure `HttpOnly`, `SameSite=Lax`, le mode strict et `Secure` lorsque PHP voit HTTPS ou le port 443. `AuthController::login()` appelle `session_regenerate_id(true)` après vérification des identifiants. | `SecurityTest::testSessionFixationGuard` change l’ID directement dans le test après `Auth::login()` ; `API-13` inspecte les attributs du cookie ; `DEP-02` consigne les attributs sur le serveur distant. | **Preuves partielles.** Le test unitaire ne passe pas par `AuthController::login()`. `API-13` exige `Secure` uniquement lorsque l’URL de test est HTTPS ; le lancement local par défaut utilise HTTP. Le parcours manuel de régénération `AUTH-16` est non exécuté. |
| **Force brute** | `Security::rateLimit()` utilise un compteur fichier avec verrou `flock`, clé hachée, fenêtre par défaut de 600 secondes et limite login de cinq essais par e-mail ; la connexion réussie réinitialise le compteur. | `SecurityTest` a trois tests de limite/reset/partage ; `API-19` teste une sixième tentative et le changement de session. | **Test écrit — non exécuté ici.** Le stockage est local au serveur ; son partage entre plusieurs hôtes n’est pas démontré. La matrice manuelle `AUTH-06/07` reste non exécutée. |
| **Mots de passe** | `Client::verifyPassword()` appelle `password_verify()`. Le SQL de démonstration indique un hash bcrypt statique. | `IntegrationTest::testPasswordHashing` et `testPasswordVerify` testent directement les fonctions PHP. | **Test écrit — non exécuté ici.** Ces méthodes ne valident pas un flux de création de compte de production ; aucun chemin backend de création/inscription qui hache un nouveau mot de passe n’a été repéré dans les contrôleurs actuels. Le compte de démonstration est public et ne doit pas être conservé comme compte réel. |
| **Validation d’entrée et types hostiles** | Le login valide l’e-mail ; `ServiceController` valide les types/nom/extension de domaine ; `CartController` convertit les options en chaînes. | Tests helper e-mail/domaine/extension/entier/mot de passe ; `API-17` envoie des tableaux à plusieurs champs. | **Test écrit — non exécuté ici.** `Security::toInt('42abc')` renvoie `42` selon le test : le helper ne constitue pas une validation stricte d’une chaîne composée uniquement de chiffres. `isStrongPassword()` est testé comme helper mais aucun flux de création de compte ne l’appelle. |
| **Mass assignment** | `CartController::add()` n’utilise que `offreId` et `options`, puis construit lui-même une ligne avec quantité et prix issus du serveur. | `API-18` fournit `qte`, `prix_ht`, `client_id` et `statut` hostiles et vérifie qu’ils ne sont pas repris dans le panier. | **Test écrit — non exécuté ici.** Ce scénario couvre l’ajout au panier, pas chaque endpoint ou chaque modèle. |
| **Fuite d’erreurs** | `public/index.php` journalise les détails côté serveur et renvoie une erreur générique ; les erreurs PHP détaillées sont désactivées lorsque `APP_DEBUG` n’est pas défini. | `API-11` envoie une requête vers une API de test volontairement en échec et cherche des détails SQL/chemin ; `SecurityTest::testErrorDisclosureGuard` vérifie surtout une chaîne JSON construite dans le test et contient une assertion constante. | **Test écrit — non exécuté ici.** La méthode unitaire seule ne prouve pas le comportement HTTP ; le scénario API est plus pertinent mais reste non exécuté. |
| **En-têtes de sécurité** | `public/index.php` définit `X-Content-Type-Options`, `X-Frame-Options`, `X-XSS-Protection`, `Referrer-Policy` et `Permissions-Policy`. `.htaccess` redéfinit plusieurs en-têtes. | `SecurityTest::testSecurityHeaders` scanne le code source pour deux noms ; `API-10` inspecte des réponses API et PDF ; `DEP-06` est une observation réseau consignée. | **Présence observée, approbation non acquise.** Des doublons ont été signalés manuellement. L’API-10 ne vérifie qu’une liste limitée d’en-têtes ; l’absence de CSP/HSTS n’est pas évaluée par ce test. L’en-tête historique `X-XSS-Protection` ne remplace pas l’encodage contextuel et la prévention XSS. |
| **CORS** | Le front et l’API utilisent la même origine; `config/config.php` n’émet pas d’en-têtes CORS. | `API-12` vérifie le preflight d’une origine externe sans lui accorder `Access-Control-Allow-Origin`; `DEP-09` doit être rejoué après déploiement. La fiche `DEP-06` rapporte historiquement le wildcard avant ce correctif. | **Politique same-origin dans le code.** Le résultat serveur reste à confirmer après déploiement; une future intégration cross-origin devra définir explicitement ses origines et traiter cookies, CSRF et PNA. |
| **Redirections ouvertes** | `Security::isSafeRedirect()` et `safeRedirect()` existent, mais aucun appel à ces helpers ni redirection dynamique n’a été repéré dans les contrôleurs actuels. | Trois méthodes testent ces fonctions avec destinations locales et externes. | **Helper testé en théorie — non exécuté ici ; non intégré à un parcours de production identifié.** Ce n’est pas une preuve qu’un endpoint de redirection est protégé. |
| **Injection de commandes** | Le seul `shell_exec` repéré dans le backend est commenté dans `Provisionner.php`; aucune exécution réelle de commande n’a été relevée. `Security::isShellSafe()` existe mais aucun appel de production n’a été trouvé. | `testShellInjectionBlocked` teste le helper avec des charges shell. | **Test écrit — non exécuté ici.** À la date de l’inspection, aucun sink shell actif repéré ; le test du helper ne prouve pas la sûreté d’un futur provisionnement réel. |
| **Injection CR/LF** | `Security::noCrlf()` existe ; aucun appel de production n’a été repéré. | `testCrlfInjectionBlocked` teste la fonction utilitaire. | **Test écrit — non exécuté ici ; aucun flux réel d’en-tête alimenté par cette fonction n’a été identifié.** |
| **Désérialisation** | Aucun appel `unserialize()` n’a été repéré dans le backend parcouru. Les options de commande sont encodées avec `json_encode()`. | Pas de scénario dédié de test de désérialisation dans les suites. | **Observation statique seulement**, pas un test de sécurité ni une preuve exhaustive de l’absence de code dans tout composant de déploiement. |
| **HTTPS / confiance TLS** | La session marque le cookie `Secure` si PHP détecte une requête HTTPS ou le port 443 ; le serveur de campagne utilise un certificat auto-signé. | `DEP-07` réussit des appels `curl -k`, mais la fiche dit que la confiance dans le navigateur n’est pas vérifiée (`TLS-TRUST-01` non exécuté). | **Handshake et réponses observés ; validation du certificat non testée.** Ne pas conclure « certificat TLS approuvé ». |

---

## 4. Lecture précise des tests existants

### `SecurityTest.php` — 23 méthodes de helper

Les méthodes sont regroupées dans le code ainsi :

- XSS : `testXssEscape`, `testXssEscapeAttr`, `testXssPayloadsBlocked` ;
- CSRF : `testCsrfTokenGeneration`, `testCsrfValidation`, `testCsrfTokenTampered`, `testCsrfEmptyToken` ;
- redirections : `testOpenRedirectBlocked`, `testSafeRedirectAllowed`, `testSafeRedirectHelper` ;
- commandes/CRLF : `testShellInjectionBlocked`, `testCrlfInjectionBlocked` ;
- validations : `testEmailValidation`, `testDomainSanitization`, `testDomainExtensionValidation`, `testIntCast`, `testStrongPassword` ;
- session/force brute : `testRateLimitBlocksAfterMax`, `testRateLimitAcrossSessions`, `testRateLimitReset`, `testSessionFixationGuard` ;
- erreurs/en-têtes : `testErrorDisclosureGuard`, `testSecurityHeaders`.

Ces tests vérifient plusieurs fonctions directement. Ils ne démontrent pas que chaque helper est branché sur un endpoint. En particulier, les helpers de redirection, d’échappement général, d’entier, de mot de passe fort, de shell, de CRLF et `randomToken()` n’ont pas d’appel de production identifié dans le backend actuel ; `Security::escape()` est également utilisé par la construction du champ CSRF. `randomToken()` n’a pas de test dédié dans les 23 méthodes comptées.

### `IntegrationTest.php` — 7 méthodes

Les méthodes déclarées sont `testSqlInjectionClient`, `testSqlInjectionDomaine`, `testPasswordHashing`, `testPasswordVerify`, `testIdorInvoice`, `testCommandeReferenceUnique` et `testValidationController`.

Deux limites à signaler :

- `testIdorInvoice()` ne sollicite pas `InvoiceController`; il compare surtout le `client_id` enregistré et celui d’un second client. Le scénario HTTP `API-09` est plus pertinent pour le contrôle d’accès effectif.
- `testCommandeReferenceUnique()` vérifie le préfixe d’une référence et le statut initial d’une commande, mais ne crée pas deux commandes afin de vérifier que leurs références sont uniques.

Quand la connexion DB est absente, six méthodes DB sont sautées par le lanceur ; la méthode de validation du contrôleur est appelée séparément.

### `ApiContractTest.php` — 20 scénarios HTTP

Les noms sont `API-01` JSON/UTF-8, `API-02` statuts HTTP, `API-03` JSON malformé, `API-04` méthode non supportée, `API-05` route inconnue, `API-06` injection SQL, `API-07` charges XSS, `API-08` CSRF mutations, `API-09` IDOR commandes/factures, `API-10` en-têtes, `API-11` divulgation d’erreurs, `API-12` CORS preflight, `API-13` attributs du cookie, `API-14` recherche, `API-15` domaines protégés, `API-16` panier protégé, `API-17` types d’entrée hostiles, `API-18` mass assignment, `API-19` limiteur inter-sessions et `API-20` commandes concurrentes.

Leur présence montre qu’il existe un plan de vérification HTTP ; **elle ne donne pas le résultat attendu**. La vérification de l’implémentation réelle et les résultats d’exécution doivent être ajoutés après lancement sur une base de test.

---

## 5. Écarts prioritaires à traiter avant une approbation

| Priorité | Écart / risque à traiter | Vérification recommandée |
| --- | --- | --- |
| **P0** | `AuthController::login()` ne contrôle pas `clients.est_actif`, malgré l’attendu `AUTH-12`. | Refuser un compte inactif côté serveur et exécuter un test d’intégration de la route login avec `est_actif=0`. |
| **P0** | Valeurs de repli de connexion DB et de clé d’application présentes dans `config.php`; le script d’installation contient aussi des identifiants de démonstration. | Injecter des secrets propres au déploiement, remplacer les valeurs d’exemple et vérifier qu’aucune valeur par défaut n’est utilisée en production. |
| **P0** | CORS autorise `*` tandis que l’authentification repose sur session/cookie ; la fiche relève aussi des en-têtes dupliqués. | Définir une liste d’origines selon le déploiement, tester les réponses réelles par origine et centraliser les en-têtes pour éliminer les doublons. |
| **P1** | Authentification, CSRF, IDOR et path traversal des parcours manuels n’ont pas été exécutés. | Rejouer les IDs listés dans la matrice sur une base isolée ; conserver commandes, réponses HTTP et données de test. |
| **P1** | La transaction ne couvre que la commande et ses lignes, alors que le parcours complet enchaîne provisionnement et facture. | Ajouter un test d’échec au milieu du workflow ; définir transaction, compensation ou état récupérable explicite. |
| **P1** | Le numéro de facture est calculé par client, mais soumis à une unicité globale ; le calcul est vulnérable aux créations concurrentes. | Utiliser une séquence globale atomique ou une règle de numérotation/contrainte cohérente, puis tester deux clients et deux écritures concurrentes. |
| **P1** | Des clés de colonnes SQL sont concaténées dans les méthodes génériques `Model::create()` et `update()`. | Réduire les méthodes génériques ou imposer une liste de colonnes par modèle ; ajouter des tests de refus d’identifiants inattendus. |
| **P2** | Tests unitaires de helpers présentés historiquement comme preuves de protections d’endpoints. | Pour chaque contrôle, ajouter un test d’intégration/HTTP du flux effectivement exposé ; conserver séparément les tests de fonctions. |
| **P2** | En-têtes testés de façon limitée ; absence de contrôle visible dans ces tests pour CSP/HSTS et pour les doublons. | Décider de la politique d’en-têtes adaptée au serveur et l’inspecter sur des réponses déployées, y compris erreurs et PDF. |
| **P2** | `curl -k` contourne la validation TLS et aucun contrôle navigateur de certificat n’est consigné. | Installer/configurer une chaîne de confiance appropriée et valider le nom et la chaîne depuis le client. |

---

## 6. Conclusion

À ce stade, le dépôt contient plusieurs mécanismes de sécurité et une suite de scénarios substantielle. **Les suites automatiques ne disposent pas d’un résultat d’exécution établi dans cet audit**, et la campagne manuelle confirme seulement quelques observations partielles. Les tests critiques d’authentification, CSRF, IDOR et traversal listés plus haut restent à exécuter.

Le statut prudent est donc : **contrôles partiellement implémentés ; tests présents ; exécution automatique non confirmée ici ; observations manuelles limitées ; aucune approbation globale**. Les termes « corrigé », « protégé », « réussi » ou « approuvé » ne doivent être utilisés pour un contrôle donné qu’avec une preuve qui le teste réellement et une trace d’exécution.

---

## 7. Références

### Sources primaires du projet

- [`back/config/database.sql`](./back/config/database.sql) — compte de démonstration et schéma de données.
- [`back/config/config.php`](./back/config/config.php) — variables DB, fallback de configuration et en-têtes CORS.
- [`back/app/Core/Security.php`](./back/app/Core/Security.php) — fonctions de sécurité.
- [`back/app/Core/Auth.php`](./back/app/Core/Auth.php) — session et paramètres du cookie.
- [`back/app/Core/Controller.php`](./back/app/Core/Controller.php) — vérifications CSRF et authentification partagées.
- [`back/app/Controllers/AuthController.php`](./back/app/Controllers/AuthController.php) — connexion et limiteur ; contrôle d’état de compte à compléter.
- [`back/app/Controllers/InvoiceController.php`](./back/app/Controllers/InvoiceController.php) — autorisation facture et garde de chemin PDF.
- [`back/app/Controllers/OrderController.php`](./back/app/Controllers/OrderController.php) — création de commande, autorisation et workflow.
- [`back/app/Core/Model.php`](./back/app/Core/Model.php) — requêtes PDO et identifiants construits dynamiquement.
- [`back/tests/SecurityTest.php`](./back/tests/SecurityTest.php), [`IntegrationTest.php`](./back/tests/IntegrationTest.php), [`ApiContractTest.php`](./back/tests/ApiContractTest.php) — scénarios présents dans le dépôt.
- [`tests-manuels/SUIVI_CAMPAGNE_2026-12-11.md`](./tests-manuels/SUIVI_CAMPAGNE_2026-12-11.md) et [`MATRICE_EXECUTION.csv`](./tests-manuels/MATRICE_EXECUTION.csv) — observations et statuts déclarés de la campagne manuelle.

### Standards et documentations publiques

1. OWASP, [Application Security Verification Standard (ASVS) 5.0.0](https://asvs.owasp.org/) — standard de vérification ; aucune conformité n’est revendiquée ici.
2. OWASP, [SQL Injection Prevention Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/SQL_Injection_Prevention_Cheat_Sheet.html).
3. OWASP, [Cross-Site Scripting Prevention Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Cross_Site_Scripting_Prevention_Cheat_Sheet.html).
4. OWASP, [Cross-Site Request Forgery Prevention Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.html).
5. OWASP, [Authorization Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Authorization_Cheat_Sheet.html).
6. OWASP, [Session Management Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet.html).
7. OWASP, [Password Storage Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html).
8. OWASP, [Unvalidated Redirects and Forwards Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Unvalidated_Redirects_and_Forwards_Cheat_Sheet.html) — référence pertinente pour les redirections, à la place de l’ancienne référence CSV sans rapport.
9. OWASP, [OS Command Injection Defense Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/OS_Command_Injection_Defense_Cheat_Sheet.html).
10. OWASP, [Path Traversal](https://owasp.org/www-community/attacks/Path_Traversal) ; PHP, [`realpath()`](https://www.php.net/manual/en/function.realpath.php).
11. OWASP, [Error Handling Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Error_Handling_Cheat_Sheet.html).
12. OWASP, [HTTP Headers Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/HTTP_Headers_Cheat_Sheet.html) et MDN, [Cross-Origin Resource Sharing (CORS)](https://developer.mozilla.org/en-US/docs/Web/HTTP/Guides/CORS).
13. PHP, [`hash_equals()`](https://www.php.net/manual/en/function.hash-equals.php), [`session_regenerate_id()`](https://www.php.net/manual/en/function.session-regenerate-id.php), [`session_set_cookie_params()`](https://www.php.net/manual/en/function.session-set-cookie-params.php), [`htmlspecialchars()`](https://www.php.net/manual/en/function.htmlspecialchars.php), [`password_hash()`](https://www.php.net/manual/en/function.password-hash.php) et [`password_verify()`](https://www.php.net/manual/en/function.password-verify.php).
14. PHP, [`PDO::prepare()`](https://www.php.net/manual/en/pdo.prepare.php) ; OWASP, [SQL Injection Prevention Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/SQL_Injection_Prevention_Cheat_Sheet.html).
15. OWASP, [Top 10:2025](https://top10.owasp.org/2025/) — document de sensibilisation ; cette note ne revendique pas de couverture exhaustive des catégories.
