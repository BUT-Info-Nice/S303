# Cybersécurité — Note de tests & durcissement

**Projet :** Société de Data Mining (SAE S3.01, IUT de Nice, 2026-2027)
**Back-end :** PHP MVC maison (sans framework) — `back/`
**Suites de tests :** `back/tests/` — `php tests/run.php` et `php tests/run-api.php`

Cette note recense **tous les tests de cybersécurité réalisés**, les **failles couvres**, les **fixes appliqués**, et les **liens officiels de documentation** pour chaque vulnérabilité testée.

---

## 1. Organisation de la suite de tests

| Fichier | Rôle |
|---|---|
| `back/tests/TestCase.php` | Framework de test maison (assertions : `assertTrue`, `assertSame`, `assertContains`, `assertThrows`...) |
| `back/tests/SecurityTest.php` | **33 tests** unitaires — toutes les failles PHP classiques (sans base de données) |
| `back/tests/IntegrationTest.php` | Tests d'intégration sur les modèles/contrôleurs réels (injection SQL, IDOR, hachage) |
| `back/tests/ApiContractTest.php` | **20 scénarios automatisés** sur l’API HTTP : JSON, codes HTTP, CSRF, IDOR, XSS/SQL injection, CORS, cookies, recherche, types hostiles, mass assignment, rate limiting et concurrence |
| `back/tests/run.php` | Lanceur des suites unitaires et d’intégration |
| `back/tests/run-api.php` | Lanceur automatique des tests API avec serveur PHP de test et nettoyage des fixtures |

**Lancement :**
```bash
# Après import de la base :
mysql ... < back/config/database.sql

# Suites unitaires et d’intégration
php back/tests/run.php

# Contrats et sécurité de l’API HTTP
php back/tests/run-api.php

# Toutes les suites + lint PHP
./test_all.sh
```
Les tests unitaires passent sans base ; les tests d'intégration s'activent dès que la base est disponible. Les tests API requièrent PHP 8+, PDO MySQL et l'extension cURL.

---

## 2. Failles testées & documentation officielle

### 2.1 Injection SQL (SQL Injection)

**Faille :** Construction de requêtes SQL avec des entrées utilisateur non neutralisées, permettant d'exécuter du SQL arbitraire (lecture/écriture/SUPPRESSION).
**Tests :**
- `testSqlInjectionClient` — payloads `' OR '1'='1`, `UNION SELECT`, `admin'--` sur `Client::findByEmail` → aucune injection ne retourne un client.
- `testSqlInjectionDomaine` — injection dans le nom de domaine neutralisée.
- `testIntCast` — `Security::toInt('1; DROP TABLE')` → `0` (cast entier).
**Fix appliqué :** Toutes les requêtes utilisent **PDO avec requêtes préparées** (`Model::query()` → `prepare()` + `execute()`). Les ID sont castés en entier strict.
**Documentation officielle :**
- OWASP — SQL Injection Prevention Cheat Sheet : https://cheatsheetseries.owasp.org/cheatsheets/SQL_Injection_Prevention_Cheat_Sheet.html
- CWE-89 — SQL Injection : https://cwe.mitre.org/data/definitions/89.html
- PHP — PDO (requêtes préparées) : https://www.php.net/manual/fr/pdo.prepared-statements.php
- PHP — `PDO::prepare` : https://www.php.net/manual/fr/pdo.prepare.php

---

### 2.2 Cross-Site Scripting (XSS)

**Faille :** Données non échappées intégrées au HTML, permettant l'exécution de JavaScript dans le contexte du site.
**Tests :**
- `testXssEscape` — `Security::escape('<script>alert("xss")</script>')` → neutralisé en entités.
- `testXssEscapeAttr` — payload attribut `" onmouseover="alert(1)` échappé.
- `testXssPayloadsBlocked` — payloads `<img onerror>`, `javascript:`, `<svg onload>`, `<iframe>` tous neutralisés.
**Fix appliqué :** `Security::escape()` / `Security::escapeAttr()` utilisent `htmlspecialchars(ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8')`.
**Documentation officielle :**
- OWASP — XSS Prevention Cheat Sheet : https://cheatsheetseries.owasp.org/cheatsheets/Cross_Site_Scripting_Prevention_Cheat_Sheet.html
- CWE-79 — Cross-site Scripting : https://cwe.mitre.org/data/definitions/79.html
- PHP — `htmlspecialchars` : https://www.php.net/manual/fr/function.htmlspecialchars.php

---

### 2.3 Cross-Site Request Forgery (CSRF)

**Faille :** Requête de state-changing forgée depuis un autre site, utilisant les cookies de session de l'utilisateur.
**Tests :**
- `testCsrfTokenGeneration` — token de 32+ hex généré.
- `testCsrfValidation` — token valide accepté (`hash_equals`).
- `testCsrfTokenTampered` / `testCsrfEmptyToken` — token modifié, invalide ou vide rejeté.
**Fix appliqué :**
- `Security::csrfToken()` / `Security::csrfOk()` (comparaison en temps constant via `hash_equals`).
- `Controller::requireCsrf()` appliqué sur toutes les **mutations** (POST/PUT/DELETE) : `auth/login`, `auth/logout`, `cart/*`, `orders/*`.
- Point d'accès `GET /api/csrf` ; le front (`api.js`) récupère le token et l'envoie en en-tête `X-CSRF-Token`.
**Documentation officielle :**
- OWASP — CSRF Prevention Cheat Sheet : https://cheatsheetseries.owasp.org/cheatsheets/Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.html
- CWE-352 — Cross-Site Request Forgery : https://cwe.mitre.org/data/definitions/352.html
- PHP — `hash_equals` (comparaison en temps constant) : https://www.php.net/manual/fr/function.hash-equals.php

---

### 2.4 Redirection ouverte (Open Redirect)

**Faille :** Redirection vers une URL utilisateur non validée, exploitable pour l'hameçonnage / envoi de l'utilisateur vers un site malveillant.
**Tests :**
- `testOpenRedirectBlocked` — `http://evil.com`, `//evil.com`, `https://evil.com`, `\\\\evil.com`, `javascript:alert(1)` tous rejetés.
- `testSafeRedirectAllowed` — chemins relatifs `/client/dashboard.html`, `/`, autorisés.
- `testSafeRedirectHelper` — fallback sur default si destination non sûre.
**Fix appliqué :** `Security::isSafeRedirect()` (pas de schéma, pas de protocol-relative, pas de backslash, chemin relatif) + `Security::safeRedirect()`.
**Documentation officielle :**
- OWASP — Open Redirect : https://cheatsheetseries.owasp.org/cheatsheets/CSV_Cheat_Sheet.html (voir Open Redirect)
- CWE-601 — URL Redirection to Untrusted Site : https://cwe.mitre.org/data/definitions/601.html
- OWASP — Secure Coding Practices : https://owasp.org/www-project-secure-coding-practices-quick-reference/

---

### 2.5 Traversée de chemins (Path Traversal)

**Faille :** Contrôle d'accès à des fichiers via des chemins relatifs (`../`), permettant la lecture de fichiers système.
**Tests / fix :**
- `InvoiceController::pdf` — vérification que le fichier PDF est **dans** `INVOICE_DIR` via `realpath()` + `str_starts_with()` → rejette `../`.
**Documentation officielle :**
- OWASP — Path Traversal : https://owasp.org/www-community/attacks/Path_Traversal
- CWE-22 — Improper Limitation of a Pathname : https://cwe.mitre.org/data/definitions/22.html
- PHP — `realpath` : https://www.php.net/manual/fr/function.realpath.php

---

### 2.6 Injection de commandes (Command Injection)

**Faille :** Entrée utilisateur injectée dans une exécution de commande shell.
**Tests :**
- `testShellInjectionBlocked` — payloads `; rm -rf /`, `$(whoami)`, `` `id` ``, `| cat /etc/passwd`, `&& ls` rejetés par `Security::isShellSafe()`.
**Fix appliqué :** `Security::isShellSafe()` (rejette les métacaracères shell). Le `Provisionner` ne passe **aucune donnée utilisateur** à l'exécution shell (simulation en démo, validation en prod).
**Documentation officielle :**
- OWASP — Command Injection : https://owasp.org/www-community/attacks/Command_Injection
- CWE-78 — OS Command Injection : https://cwe.mitre.org/data/definitions/78.html
- OWASP — Injection Prevention Cheat Sheet : https://cheatsheetseries.owasp.org/cheatsheets/Injection_Prevention_Cheat_Sheet.html

---

### 2.7 Injection d'en-têtes / HTTP Response Splitting (CRLF)

**Faille :** Caractères CR/LF dans une entrée injectée dans un en-tête HTTP, permettant l'injection d'en-têtes / splitting de réponse.
**Tests :**
- `testCrlfInjectionBlocked` — valeurs contenant `\r\n` / `\n` rejetées par `Security::noCrlf()`.
**Documentation officielle :**
- OWASP — HTTP Response Splitting : https://owasp.org/www-community/attacks/HTTP_Response_Splitting
- CWE-113 — Improper Neutralization of CRLF Sequences : https://cwe.mitre.org/data/definitions/113.html

---

### 2.8 Fixation de session (Session Fixation)

**Faille :** L'attaquant fixe l'ID de session de l'utilisateur avant la connexion, puis prend le contrôle de la session authentifiée.
**Tests :**
- `testSessionFixationGuard` — l'ID de session est régénéré après la connexion (`session_regenerate_id(true)`).
**Fix appliqué :** `AuthController::login()` appelle `session_regenerate_id(true)` avant d'authentifier.
**Documentation officielle :**
- OWASP — Session Management Cheat Sheet : https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet.html
- CWE-384 — Session Fixation : https://cwe.mitre.org/data/definitions/384.html
- PHP — `session_regenerate_id` : https://www.php.net/manual/fr/function.session-regenerate-id.php

---

### 2.9 Attaque par force brute (Brute Force)

**Faille :** Tentatives répétées de mots de passe sur un compte.
**Tests :**
- `testRateLimitBlocksAfterMax` — 5 tentatives autorisées, la 6ème bloquée (HTTP 429).
- `testRateLimitReset` — reset après succès.
**Fix appliqué :** `Security::rateLimit()` (limiteur en session) + `AuthController` bloque après 5 tentatives (`429 Too Many Requests`), reset après succès.
**Documentation officielle :**
- OWASP — Authentication Cheat Sheet : https://cheatsheetseries.owasp.org/cheatsheets/Authentication_Cheat_Sheet.html
- CWE-307 — Improper Restriction of Authentication Attempts : https://cwe.mitre.org/data/definitions/307.html

---

### 2.10 Référence à objet direct non sécurisée (IDOR)

**Faille :** Accès à une ressource (facture, commande) par son ID sans vérifier que l'utilisateur y a droit.
**Tests :**
- `testIdorInvoice` — une facture rattachée au client 1 n'appartient pas au client 2 ; le contrôleur vérifie `client_id`.
**Fix appliqué :** `InvoiceController::show` / `pdf` vérifient `facture['client_id'] == client['id']`, sinon 404. `OrderController::show` vérifie `commande['client_id']`.
**Documentation officielle :**
- OWASP — Access Control Cheat Sheet : https://cheatsheetseries.owasp.org/cheatsheets/Access_Control_Cheat_Sheet.html
- CWE-639 — Authorization Bypass Through User-Controlled Key : https://cwe.mitre.org/data/definitions/639.html

---

### 2.11 Divulgation d'informations (Error Disclosure / Information Exposure)

**Faille :** Messages d'erreur détaillés exposés (chemins absolus, SQLSTATE, stack traces).
**Tests :**
- `testErrorDisclosureGuard` — vérifie qu'aucun `SQLSTATE`, `PDOException` ou chemin absolu n'est leaké dans la réponse JSON.
**Fix appliqué :** `public/index.php` — `display_errors=0` en production (sans `APP_DEBUG`), `error_reporting` restreint. Les réponses API renvoient un message générique.
**Documentation officielle :**
- OWASP — Error Handling Cheat Sheet : https://cheatsheetseries.owasp.org/cheatsheets/Error_Handling_Cheat_Sheet.html
- CWE-209 — Generation of Error Message Containing Sensitive Information : https://cwe.mitre.org/data/definitions/209.html
- CWE-200 — Exposure of Sensitive Information : https://cwe.mitre.org/data/definitions/200.html

---

### 2.12 Injection par assignment de masse (Mass Assignment)

**Faille :** Création/modification d'objets avec des champs non autorisés par l'utilisateur (ex. : `statut`, `prix`).
**Tests / fix :**
- Les `create()` des modèles et `Commande::createWithLignes()` ne reprennent **que les champs explicitement listés** (pas de passe-through de `$_POST` vers la base).
**Documentation officielle :**
- CWE-915 — Improperly Controlled Modification of Dynamically-Determined Object Attributes : https://cwe.mitre.org/data/definitions/915.html
- OWASP — Mass Assignment : https://owasp.org/www-community/vulnerabilities/Mass_assignment

---

### 2.13 Désynchronisation / Type Juggling (Type Confusion)

**Faille :** PHP convertit les types de façon implicite (ex. : `"0"` en `false`, `"1abc"` en `1`), exploitable pour contourner des contrôles.
**Tests :**
- `testIntCast` — `Security::toInt()` cast strict, neutralise `'1; DROP TABLE'` → `0`.
**Documentation officielle :**
- CWE-704 — Incorrect Type Conversion or Cast : https://cwe.mitre.org/data/definitions/704.html
- PHP — Typage strict / `filter_var` : https://www.php.net/manual/fr/function.filter-var.php

---

### 2.14 Désérialisation non sécurisée (Insecure Deserialization)

**Faille :** `unserialize()` sur des données non fiables permettant l'exécution de code (phénomène « PHP Object Injection »).
**Tests / fix :**
- **Aucun `unserialize()` n'est utilisé** sur des données utilisateur dans le projet (les sessions utilisent le handler natif sécurisé ; les options de panier sont encodées en JSON).
**Documentation officielle :**
- CWE-502 — Deserialization of Untrusted Data : https://cwe.mitre.org/data/definitions/502.html
- PHP — Vulnérabilités d'injection d'objets : https://www.php.net/manual/fr/security.errors.php (Object Injection)

---

### 2.15 Hachage non sécurisé des mots de passe

**Faille :** Mots de passe stockés en clair ou avec un hachage faible (MD5, SHA1, pas de sel).
**Tests :**
- `testPasswordHashing` — `password_hash()` ne contient jamais le mot de passe, longueur ≥ 55 (bcrypt/argon).
- `testPasswordVerify` — mot de passe correct vérifié, incorrect refusé, sensible au cas.
**Fix appliqué :** `Client::verifyPassword()` utilise `password_verify()` ; les créations utilisent `password_hash(PASSWORD_DEFAULT)` (bcrypt/argon2).
**Documentation officielle :**
- PHP — `password_hash` : https://www.php.net/manual/fr/function.password-hash.php
- PHP — `password_verify` : https://www.php.net/manual/fr/function.password-verify.php
- OWASP — Password Storage Cheat Sheet : https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html
- CWE-916 — Use of Password Hash With Insufficient Computational Effort : https://cwe.mitre.org/data/definitions/916.html

---

### 2.16 En-têtes de sécurité (Security Headers)

**Faille :** Absence d'en-têtes de sécurité augmentant la surface d'attaque (XSS, clickjacking, MIME sniffing).
**Tests :**
- `testSecurityHeaders` — vérifie la présence de `X-Content-Type-Options` et `X-Frame-Options` dans le code source.
**Fix appliqué :** `public/index.php` et `public/.htaccess` envoient :
- `X-Content-Type-Options: nosniff`
- `X-Frame-Options: SAMEORIGIN`
- `X-XSS-Protection: 1; mode=block`
- `Referrer-Policy: strict-origin-when-cross-origin`
- `Permissions-Policy: geolocation=(), microphone=(), camera=()`
**Documentation officielle :**
- OWASP — Secure Headers Cheat Sheet : https://cheatsheetseries.owasp.org/cheatsheets/Secure_Headers_Cheat_Sheet.html
- MDN — Security headers : https://developer.mozilla.org/fr/docs/Web/HTTP/Security

---

## 3. Récapitulatif des fixes par fichier

| Fichier | Durcissement appliqué |
|---|---|
| `app/Core/Security.php` **(nouveau)** | CSRF (`hash_equals`), échappement XSS, validation e-mail/domaine/extension, `isShellSafe` (injection cmd), `noCrlf` (injection en-têtes), `isSafeRedirect`, `toInt`, `isStrongPassword`, **limiteur brute-force** |
| `app/Core/Controller.php` | `requireCsrf()` sur toutes les mutations |
| `app/Controllers/AuthController.php` | validation e-mail, brute-force (429), **régénération de session**, hachage |
| `app/Controllers/CartController.php` | CSRF + nettoyage entrées |
| `app/Controllers/OrderController.php` | CSRF + validation |
| `app/Controllers/ServiceController.php` | domaine nettoyé + extension validée |
| `app/Controllers/InvoiceController.php` | **protection path traversal** sur le PDF |
| `app/Core/Model.php` | requêtes **préparées** (PDO) |
| `public/index.php` | en-têtes de sécurité + `display_errors=0` en prod |
| `public/.htaccess` | en-têtes serveur + blocage répertoires `app/`, `config/`, `storage/` + fichiers sensibles |
| `assets/js/api.js` (front) | token CSRF récupéré (`/api/csrf`) et envoyé en `X-CSRF-Token` sur les mutations |

---

## 4. Checklist cybersécurité (référence OWASP Top 10)

L'ensemble des tests couvre les catégories OWASP Top 10 pertinentes pour une application PHP MVC :

| OWASP Top 10 (2021) | Failles couvertes |
|---|---|
| **A03 Injection** | Injection SQL, injection de commandes, injection d'en-têtes |
| **A02 Cryptographic Failures** | Hachage des mots de passe (bcrypt/argon) |
| **A01 Broken Access Control** | IDOR, contrôle d'accès sur factures/commandes |
| **A05 Security Misconfiguration** | En-têtes de sécurité, `display_errors=0`, protection `.htaccess` |
| **A07 Identification & Authentication Failures** | Brute-force, fixation de session, validation mots de passe |
| **A08 Software & Data Integrity Failures** | Désérialisation (absence d'`unserialize`), CSRF (confiance dans les données de session) |
| **A09 Security Logging & Monitoring** | Détections de brute-force (limiteur) |

**Référence OWASP Top 10 :** https://owasp.org/Top10/

---

## 5. Liens de référence généraux

- **OWASP Cheat Sheet Series :** https://cheatsheetseries.owasp.org/cheatsheets.html
- **OWASP Top 10 :** https://owasp.org/Top10/
- **CWE (Common Weakness Enumeration) :** https://cwe.mitre.org/
- **PHP Security (manual) :** https://www.php.net/manual/fr/security.php
- **PHP — PDO (requêtes préparées) :** https://www.php.net/manual/fr/pdo.prepared-statements.php
- **APHP / PHP: The Right Way — Security :** https://thephp.cc/guide
