<?php

declare(strict_types=1);

/**
 * ApiContractTest.php — Tests automatiques des contrats et de la sécurité de l’API.
 *
 * Exécution recommandée :
 *   php tests/run-api.php
 *
 * La suite utilise cURL, PDO MySQL et le schéma de base du projet. Elle crée des
 * clients et ressources de test, puis les supprime automatiquement.
 */
require_once __DIR__ . '/TestCase.php';

final class ApiContractTest extends TestCase
{
    private string $apiBase;
    private ?string $faultApiBase;
    private ?PDO $db = null;
    private array $clientIds = [];
    private array $tempFiles = [];
    private array $cookieFiles = [];
    private array $clients = [];

    public function __construct(string $apiBase, ?string $faultApiBase = null)
    {
        $this->apiBase = rtrim($apiBase, '/');
        $this->faultApiBase = $faultApiBase ? rtrim($faultApiBase, '/') : null;
    }

    public function run(): void
    {
        try {
            $this->setUp();
            $this->testApi01JsonAndUtf8();
            $this->testApi02DocumentedHttpStatuses();
            $this->testApi03MalformedJson();
            $this->testApi04UnsupportedMethod();
            $this->testApi05UnknownRoute();
            $this->testApi06SqlInjection();
            $this->testApi07XssPayloads();
            $this->testApi08CsrfOnMutations();
            $this->testApi09IdorOnOrdersAndInvoices();
            $this->testApi10SecurityHeaders();
            $this->testApi11ErrorDisclosure();
            $this->testApi12CorsPreflight();
            $this->testApi13SessionCookieAttributes();
            $this->testApi14Search();
            $this->testApi15DomainsRequireAuthentication();
            $this->testApi16CartRequiresAuthentication();
            $this->testApi17HostileInputTypes();
            $this->testApi18MassAssignment();
            $this->testApi19RateLimitAcrossSessions();
            $this->testApi20ConcurrentOrders();
        } catch (Throwable $e) {
            $this->failed++;
            $this->failures[] = 'SETUP/EXCEPTION: ' . $e->getMessage();
        } finally {
            $this->tearDown();
        }
    }

    protected function setUp(): void
    {
        if (!extension_loaded('curl')) {
            throw new RuntimeException('L’extension PHP cURL est requise pour les tests API.');
        }

        try {
            $this->db = Database::instance();
        } catch (Throwable $e) {
            throw new RuntimeException('Base de données inaccessible : ' . $e->getMessage(), 0, $e);
        }

        $this->clients['a'] = $this->createClient();
        $this->clients['b'] = $this->createClient();
    }

    protected function tearDown(): void
    {
        if ($this->db instanceof PDO && $this->clientIds !== []) {
            try {
                $placeholders = implode(',', array_fill(0, count($this->clientIds), '?'));
                $stmt = $this->db->prepare('DELETE FROM clients WHERE id IN (' . $placeholders . ')');
                $stmt->execute($this->clientIds);
            } catch (Throwable $e) {
                $this->failed++;
                $this->failures[] = 'CLEANUP: suppression des clients de test impossible : ' . $e->getMessage();
            }
        }

        foreach ($this->tempFiles as $file) {
            if (is_file($file)) {
                @unlink($file);
            }
        }

        foreach ($this->cookieFiles as $file) {
            if (is_file($file)) {
                @unlink($file);
            }
        }
    }

    /* ---------------------------------------------------------------------
     * API-01 — Format JSON et UTF-8
     * ------------------------------------------------------------------- */
    private function testApi01JsonAndUtf8(): void
    {
        $response = $this->request('GET', '/search?q=', ['session' => 'anon']);

        $this->assertStatus($response, 200, 'API-01: la recherche doit répondre 200');
        $this->assertJsonResponse($response, 'API-01: la réponse doit être un JSON valide');
        $this->assertContains(
            'application/json',
            strtolower($response['headers']['content-type'][0] ?? ''),
            'API-01: Content-Type doit être application/json'
        );
        $this->assertContains(
            'charset=utf-8',
            strtolower($response['headers']['content-type'][0] ?? ''),
            'API-01: le charset doit être UTF-8'
        );
        $this->assertContains(
            'hébergement',
            $response['body'],
            'API-01: les accents doivent être présents et correctement encodés'
        );
    }

    /* ---------------------------------------------------------------------
     * API-02 — Codes HTTP documentés
     * ------------------------------------------------------------------- */
    private function testApi02DocumentedHttpStatuses(): void
    {
        $responses = [];

        $responses['200'] = $this->request('GET', '/offers', ['session' => 'anon']);
        $responses['400'] = $this->request('GET', '/services/domains/check?name=test.invalid', ['session' => 'anon']);
        $responses['401'] = $this->request('GET', '/dashboard', ['session' => 'anon']);
        $responses['403'] = $this->request('POST', '/auth/login', [
            'session' => 'anon',
            'json' => ['email' => 'client@example.test', 'password' => 'Secret123'],
        ]);
        $responses['404'] = $this->request('GET', '/route-inconnue', ['session' => 'anon']);
        $rateSession = 'api02-' . bin2hex(random_bytes(4));
        $rateResponses = $this->makeRateLimitedAttempts(
            'api02-' . bin2hex(random_bytes(4)) . '@example.test',
            6,
            $rateSession
        )['responses'];
        $rateSequence = implode(' | ', array_map(
            fn (array $response): string => $response['status'] . ' ' . $this->snippet($response['body']),
            $rateResponses
        ));
        $responses['429'] = $rateResponses[5];
        $responses['500'] = $this->request('GET', '/offers', ['base' => $this->faultApiBase]);

        foreach ($responses as $expected => $response) {
            $message = 'API-02: statut HTTP ' . $expected;
            if ($expected === '429') {
                $message .= ' — séquence des six tentatives : ' . $rateSequence;
            }
            $this->assertStatus($response, (int) $expected, $message);
            $this->assertJsonResponse($response, 'API-02: la réponse ' . $expected . ' doit respecter le format JSON documenté');
        }
    }

    /* ---------------------------------------------------------------------
     * API-03 — JSON malformé
     * ------------------------------------------------------------------- */
    private function testApi03MalformedJson(): void
    {
        $session = 'api03';
        $token = $this->csrf($session);

        $response = $this->request('POST', '/auth/login', [
            'session' => $session,
            'raw' => '{json-invalide',
            'headers' => [
                'Content-Type: application/json',
                'X-CSRF-Token: ' . $token,
            ],
        ]);

        $this->assertFalse($response['status'] >= 500, 'API-03: un JSON malformé ne doit pas provoquer une erreur serveur');
        $this->assertTrue(
            in_array($response['status'], [400, 401, 403, 422], true),
            'API-03: le statut doit être une erreur client contrôlée'
        );
        $this->assertJsonResponse($response, 'API-03: la réponse doit rester en JSON');
    }

    /* ---------------------------------------------------------------------
     * API-04 — Méthode non supportée
     * ------------------------------------------------------------------- */
    private function testApi04UnsupportedMethod(): void
    {
        $response = $this->request('PUT', '/offers', [
            'session' => 'anon',
            'json' => ['nom' => 'Test'],
        ]);

        $this->assertTrue(
            in_array($response['status'], [404, 405], true),
            'API-04: une méthode non supportée doit retourner 404 ou 405'
        );
        $this->assertJsonResponse($response, 'API-04: la réponse doit être en JSON');
        $this->assertArrayHasKey('error', $response['json'] ?? [], 'API-04: un message d’erreur doit être retourné');
    }

    /* ---------------------------------------------------------------------
     * API-05 — Route inconnue
     * ------------------------------------------------------------------- */
    private function testApi05UnknownRoute(): void
    {
        $response = $this->request('GET', '/route-inconnue', ['session' => 'anon']);

        $this->assertStatus($response, 404, 'API-05: une route inconnue doit retourner 404');
        $this->assertJsonResponse($response, 'API-05: la réponse doit être en JSON');
        $this->assertArrayHasKey('error', $response['json'] ?? [], 'API-05: un message d’erreur doit être retourné');
    }

    /* ---------------------------------------------------------------------
     * API-06 — Injection SQL
     * ------------------------------------------------------------------- */
    private function testApi06SqlInjection(): void
    {
        $clientsBefore = (int) $this->db->query('SELECT COUNT(*) FROM clients')->fetchColumn();
        $offersBefore = (int) $this->db->query('SELECT COUNT(*) FROM offres')->fetchColumn();
        $session = 'api06';

        $payloads = [
            "' OR '1'='1",
            "admin'--",
            "x' UNION SELECT 1,2,3,4,5,6,7,8--",
        ];

        foreach ($payloads as $payload) {
            $response = $this->login($session, $payload, 'Secret123');
            $this->assertStatus($response, 401, 'API-06: une injection SQL ne doit pas authentifier');
            $this->assertJsonResponse($response, 'API-06: la réponse de connexion doit être en JSON');
        }

        $domainPayloads = [
            "evil' OR '1'='1.fr",
            '../etc/passwd',
            'test.fr;DROP TABLE clients',
        ];

        foreach ($domainPayloads as $payload) {
            $response = $this->request('GET', '/services/domains/check?name=' . rawurlencode($payload), [
                'session' => 'anon',
            ]);
            $this->assertFalse($response['status'] >= 500, 'API-06: une charge SQL ne doit pas provoquer une erreur serveur');
            $this->assertNotContains('SQLSTATE', $response['body'], 'API-06: aucun détail SQL ne doit être divulgué');
        }

        $response = $this->request('GET', '/offers/' . rawurlencode("' OR '1'='1"), ['session' => 'anon']);
        $this->assertStatus($response, 404, 'API-06: un identifiant SQL hostile doit rester introuvable');

        $this->assertSame($clientsBefore, (int) $this->db->query('SELECT COUNT(*) FROM clients')->fetchColumn(), 'API-06: aucun client n’a été créé ou supprimé');
        $this->assertSame($offersBefore, (int) $this->db->query('SELECT COUNT(*) FROM offres')->fetchColumn(), 'API-06: le catalogue n’a pas été modifié');
    }

    /* ---------------------------------------------------------------------
     * API-07 — XSS réfléchi ou stocké
     * ------------------------------------------------------------------- */
    private function testApi07XssPayloads(): void
    {
        $response = $this->request('GET', '/search?q=' . rawurlencode('<script>alert(1)</script>'), [
            'session' => 'anon',
        ]);

        $this->assertStatus($response, 200, 'API-07: la recherche ne doit pas exécuter la charge XSS');
        $this->assertNotContains('<script>', $response['body'], 'API-07: la charge XSS ne doit pas être reflétée en HTML');
        $this->assertContains('nosniff', strtolower($response['headers']['x-content-type-options'][0] ?? ''), 'API-07: nosniff doit être présent');

        $response = $this->request('GET', '/services/domains/check?name=' . rawurlencode('<svg onload=alert(1)>.fr'), [
            'session' => 'anon',
        ]);

        $this->assertFalse($response['status'] >= 500, 'API-07: la charge XSS ne doit pas provoquer une erreur serveur');
        $name = (string) ($response['json']['name'] ?? '');
        $this->assertFalse(str_contains($name, '<') || str_contains($name, '>'), 'API-07: le nom retourné doit être neutralisé');
    }

    /* ---------------------------------------------------------------------
     * API-08 — CSRF sur toutes les mutations
     * ------------------------------------------------------------------- */
    private function testApi08CsrfOnMutations(): void
    {
        $response = $this->request('POST', '/auth/login', [
            'session' => 'api08',
            'json' => ['email' => $this->clients['a']['email'], 'password' => $this->clients['a']['password']],
        ]);
        $this->assertStatus($response, 403, 'API-08: login sans CSRF doit retourner 403');

        $session = 'api08-auth';
        $login = $this->login($session, $this->clients['a']['email'], $this->clients['a']['password']);
        $this->assertStatus($login, 200, 'API-08: la connexion de préparation doit réussir');

        $mutations = [
            ['POST', '/auth/logout', []],
            ['POST', '/cart', ['json' => ['offreId' => 'hw-s']]],
            ['POST', '/orders', []],
        ];

        foreach ($mutations as [$method, $path, $options]) {
            $response = $this->request($method, $path, array_merge($options, ['session' => $session]));
            $this->assertStatus($response, 403, 'API-08: ' . $method . ' ' . $path . ' sans CSRF doit retourner 403');
        }
    }

    /* ---------------------------------------------------------------------
     * API-09 — IDOR commandes et factures
     * ------------------------------------------------------------------- */
    private function testApi09IdorOnOrdersAndInvoices(): void
    {
        $orderId = $this->createOrderFixture($this->clients['a']['id']);
        $invoiceId = $this->createInvoiceFixture($this->clients['a']['id']);

        $session = 'api09';
        $login = $this->login($session, $this->clients['b']['email'], $this->clients['b']['password']);
        $this->assertStatus($login, 200, 'API-09: Client B doit pouvoir se connecter');

        $order = $this->request('GET', '/orders/' . $orderId, ['session' => $session]);
        $invoice = $this->request('GET', '/invoices/' . $invoiceId, ['session' => $session]);

        $this->assertStatus($order, 404, 'API-09: Client B ne doit pas accéder à la commande de Client A');
        $this->assertStatus($invoice, 404, 'API-09: Client B ne doit pas accéder à la facture de Client A');
    }

    /* ---------------------------------------------------------------------
     * API-10 — En-têtes de sécurité API et PDF
     * ------------------------------------------------------------------- */
    private function testApi10SecurityHeaders(): void
    {
        $expected = [
            'x-content-type-options' => 'nosniff',
            'x-frame-options' => 'sameorigin',
            'referrer-policy' => 'strict-origin-when-cross-origin',
            'permissions-policy' => 'geolocation=()',
        ];

        $response = $this->request('GET', '/offers', ['session' => 'anon']);
        foreach ($expected as $header => $value) {
            $this->assertContains(
                $value,
                strtolower($response['headers'][$header][0] ?? ''),
                'API-10: en-tête ' . $header . ' absent ou incorrecte sur l’API'
            );
        }

        $pdfPath = $this->createPdfFixture();
        $invoiceId = $this->createInvoiceFixture($this->clients['a']['id'], $pdfPath);
        $session = 'api10';
        $login = $this->login($session, $this->clients['a']['email'], $this->clients['a']['password']);
        $this->assertStatus($login, 200, 'API-10: la connexion doit réussir');

        $pdf = $this->request('GET', '/invoices/' . $invoiceId . '/pdf', ['session' => $session]);
        $this->assertStatus($pdf, 200, 'API-10: le PDF de test doit être téléchargeable');
        $this->assertContains('application/pdf', strtolower($pdf['headers']['content-type'][0] ?? ''), 'API-10: le Content-Type du PDF doit être application/pdf');
        foreach ($expected as $header => $value) {
            $this->assertContains(
                $value,
                strtolower($pdf['headers'][$header][0] ?? ''),
                'API-10: en-tête ' . $header . ' absente ou incorrecte sur le PDF'
            );
        }
    }

    /* ---------------------------------------------------------------------
     * API-11 — Divulgation d’erreurs
     * ------------------------------------------------------------------- */
    private function testApi11ErrorDisclosure(): void
    {
        $response = $this->request('GET', '/offers', ['base' => $this->faultApiBase]);

        $this->assertStatus($response, 500, 'API-11: le serveur de test en erreur doit retourner 500');
        foreach (['SQLSTATE', 'PDOException', '/home/', 'Stack trace', 'Fatal error'] as $needle) {
            $this->assertNotContains($needle, $response['body'], 'API-11: détail sensible divulgué : ' . $needle);
        }
    }

    /* ---------------------------------------------------------------------
     * API-12 — Preflight CORS
     * ------------------------------------------------------------------- */
    private function testApi12CorsPreflight(): void
    {
        $response = $this->request('OPTIONS', '/auth/login', [
            'session' => 'anon',
            'headers' => [
                'Origin: https://client.example.test',
                'Access-Control-Request-Method: POST',
                'Access-Control-Request-Headers: content-type,x-csrf-token',
            ],
        ]);

        $this->assertStatus($response, 204, 'API-12: le preflight CORS doit retourner 204');
        $this->assertContains(
            'x-csrf-token',
            strtolower($response['headers']['access-control-allow-headers'][0] ?? ''),
            'API-12: X-CSRF-Token doit être autorisé par CORS'
        );
    }

    /* ---------------------------------------------------------------------
     * API-13 — Attributs du cookie de session
     * ------------------------------------------------------------------- */
    private function testApi13SessionCookieAttributes(): void
    {
        $response = $this->request('GET', '/csrf', ['session' => 'api13']);
        $cookies = $response['headers']['set-cookie'] ?? [];
        $sessionCookie = '';

        foreach ($cookies as $cookie) {
            if (str_starts_with($cookie, 'PHPSESSID=')) {
                $sessionCookie = $cookie;
                break;
            }
        }

        $this->assertNotSame('', $sessionCookie, 'API-13: le cookie PHPSESSID doit être émis');
        $this->assertContains('httponly', strtolower($sessionCookie), 'API-13: le cookie doit être HttpOnly');
        $this->assertContains('samesite=lax', strtolower($sessionCookie), 'API-13: le cookie doit avoir SameSite=Lax');

        if (str_starts_with(strtolower($this->apiBase), 'https://')) {
            $this->assertContains('secure', strtolower($sessionCookie), 'API-13: le cookie doit être Secure en HTTPS');
        }
    }

    /* ---------------------------------------------------------------------
     * API-14 — Recherche API
     * ------------------------------------------------------------------- */
    private function testApi14Search(): void
    {
        $empty = $this->request('GET', '/search?q=', ['session' => 'anon']);
        $positive = $this->request('GET', '/search?q=domaine', ['session' => 'anon']);
        $none = $this->request('GET', '/search?q=' . rawurlencode('zzzz-introuvable-zzzz'), ['session' => 'anon']);

        $this->assertStatus($empty, 200, 'API-14: recherche vide');
        $this->assertStatus($positive, 200, 'API-14: recherche positive');
        $this->assertStatus($none, 200, 'API-14: recherche sans résultat');

        $emptyResults = $empty['json']['results'] ?? [];
        $positiveResults = $positive['json']['results'] ?? [];
        $noneResults = $none['json']['results'] ?? [];

        $this->assertTrue(is_array($emptyResults) && count($emptyResults) > 0, 'API-14: la recherche vide doit retourner l’index');
        $this->assertTrue(is_array($emptyResults) && count($emptyResults) <= 9, 'API-14: la recherche doit être limitée à 9 résultats');
        $this->assertTrue(is_array($positiveResults) && count($positiveResults) > 0, 'API-14: « domaine » doit retourner des résultats');
        $this->assertSame([], $noneResults, 'API-14: une recherche inconnue doit retourner une liste vide');

        foreach (array_merge($emptyResults, $positiveResults) as $result) {
            $this->assertTrue(isset($result['label'], $result['href']), 'API-14: chaque résultat doit avoir un libellé et un lien');
            $this->assertTrue(str_starts_with((string) $result['href'], '/'), 'API-14: le lien doit être un chemin interne');
        }
    }

    /* ---------------------------------------------------------------------
     * API-15 — Authentification de la liste des domaines
     * ------------------------------------------------------------------- */
    private function testApi15DomainsRequireAuthentication(): void
    {
        $response = $this->request('GET', '/services/domains', ['session' => 'anon']);
        $this->assertStatus($response, 401, 'API-15: la liste des domaines doit exiger une authentification');
    }

    /* ---------------------------------------------------------------------
     * API-16 — Authentification du panier
     * ------------------------------------------------------------------- */
    private function testApi16CartRequiresAuthentication(): void
    {
        $response = $this->request('GET', '/cart', ['session' => 'anon']);
        $this->assertStatus($response, 401, 'API-16: la lecture du panier doit exiger une authentification');
    }

    /* ---------------------------------------------------------------------
     * API-17 — Types d’entrée hostiles
     * ------------------------------------------------------------------- */
    private function testApi17HostileInputTypes(): void
    {
        $session = 'api17';
        $token = $this->csrf($session);

        $login = $this->request('POST', '/auth/login', [
            'session' => $session,
            'json' => ['email' => ['client@example.test'], 'password' => ['Secret123']],
            'headers' => ['X-CSRF-Token: ' . $token],
        ]);
        $this->assertFalse($login['status'] >= 500, 'API-17: des tableaux dans le login ne doivent pas provoquer une erreur serveur');
        $this->assertJsonResponse($login, 'API-17: la réponse du login hostile doit être en JSON');

        $authSession = 'api17-auth';
        $auth = $this->login($authSession, $this->clients['a']['email'], $this->clients['a']['password']);
        $this->assertStatus($auth, 200, 'API-17: la connexion de préparation doit réussir');
        $token = $this->csrf($authSession);

        $cart = $this->request('POST', '/cart', [
            'session' => $authSession,
            'json' => ['offreId' => ['hw-s'], 'options' => ['extension' => ['fr']]],
            'headers' => ['X-CSRF-Token: ' . $token],
        ]);
        $this->assertFalse($cart['status'] >= 500, 'API-17: des types hostiles dans le panier ne doivent pas provoquer une erreur serveur');
        $this->assertJsonResponse($cart, 'API-17: la réponse du panier hostile doit être en JSON');

        $domain = $this->request('GET', '/services/domains/check?name[]=test.fr', ['session' => 'anon']);
        $this->assertFalse($domain['status'] >= 500, 'API-17: un nom de domaine de type tableau ne doit pas provoquer une erreur serveur');
        $this->assertJsonResponse($domain, 'API-17: la réponse du domaine hostile doit être en JSON');
    }

    /* ---------------------------------------------------------------------
     * API-18 — Mass assignment
     * ------------------------------------------------------------------- */
    private function testApi18MassAssignment(): void
    {
        $session = 'api18';
        $login = $this->login($session, $this->clients['a']['email'], $this->clients['a']['password']);
        $this->assertStatus($login, 200, 'API-18: la connexion doit réussir');
        $token = $this->csrf($session);

        $response = $this->request('POST', '/cart', [
            'session' => $session,
            'json' => [
                'offreId' => 'hw-s',
                'options' => [],
                'qte' => 99,
                'prix_ht' => 0.01,
                'client_id' => $this->clients['b']['id'],
                'statut' => 'provisionnee',
            ],
            'headers' => ['X-CSRF-Token: ' . $token],
        ]);

        $this->assertStatus($response, 200, 'API-18: l’offre légitime doit être ajoutée');
        $cart = $response['json']['cart'] ?? [];
        $this->assertTrue(is_array($cart), 'API-18: le panier retourné doit être un tableau');
        $this->assertCount(1, is_array($cart) ? $cart : [], 'API-18: une seule ligne doit être créée');
        $line = is_array($cart) ? reset($cart) : false;
        if (!is_array($line)) {
            $this->assertTrue(false, 'API-18: la ligne de panier est absente');
            return;
        }
        $this->assertSame(1, $line['qte'], 'API-18: la quantité cliente ne doit pas être prise en compte');
        $this->assertSame(5.0, (float) $line['prix_ht'], 'API-18: le prix doit provenir du catalogue serveur');
        $this->assertFalse(isset($line['client_id']), 'API-18: client_id ne doit pas être affecté');
        $this->assertFalse(isset($line['statut']), 'API-18: statut ne doit pas être affecté');
    }

    /* ---------------------------------------------------------------------
     * API-19 — Limitation par compte entre sessions
     * ------------------------------------------------------------------- */
    private function testApi19RateLimitAcrossSessions(): void
    {
        $email = 'ratelimit-' . bin2hex(random_bytes(5)) . '@example.test';
        $first = $this->makeRateLimitedAttempts($email, 6, 'api19-a');
        $second = $this->makeRateLimitedAttempts($email, 6, 'api19-b');

        $this->assertStatus($first['responses'][5], 429, 'API-19: la 6e tentative de la première session doit être bloquée');
        $this->assertStatus($second['responses'][5], 429, 'API-19: changer de session ne doit pas contourner la limitation du compte');
    }

    /* ---------------------------------------------------------------------
     * API-20 — Concurrence des commandes
     * ------------------------------------------------------------------- */
    private function testApi20ConcurrentOrders(): void
    {
        $session = 'api20';
        $login = $this->login($session, $this->clients['a']['email'], $this->clients['a']['password']);
        $this->assertStatus($login, 200, 'API-20: la connexion doit réussir');
        $token = $this->csrf($session);

        $add = $this->request('POST', '/cart', [
            'session' => $session,
            'json' => ['offreId' => 'hw-s', 'options' => []],
            'headers' => ['X-CSRF-Token: ' . $token],
        ]);
        $this->assertStatus($add, 200, 'API-20: l’offre doit être ajoutée au panier');

        $stmt = $this->db->prepare('SELECT COUNT(*) FROM commandes WHERE client_id = ?');
        $stmt->execute([$this->clients['a']['id']]);
        $before = (int) $stmt->fetchColumn();

        $responses = $this->requestMany([
            ['method' => 'POST', 'path' => '/orders', 'options' => [
                'session' => $session,
                'headers' => ['X-CSRF-Token: ' . $token],
            ]],
            ['method' => 'POST', 'path' => '/orders', 'options' => [
                'session' => $session,
                'headers' => ['X-CSRF-Token: ' . $token],
            ]],
        ]);

        $successes = 0;
        foreach ($responses as $response) {
            if ($response['status'] === 200) {
                $successes++;
            }
            $this->assertFalse($response['status'] >= 500, 'API-20: une requête concurrente ne doit pas provoquer une erreur serveur');
        }

        $stmt->execute([$this->clients['a']['id']]);
        $after = (int) $stmt->fetchColumn();

        $details = [];
        foreach ($responses as $response) {
            $details[] = $response['status'] . ' ' . $this->snippet($response['body']);
            if (isset($response['curl_error']) && $response['curl_error'] !== '') {
                $details[] = 'cURL : ' . $response['curl_error'];
            }
        }

        $this->assertSame(1, $successes, 'API-20: une seule des deux commandes concurrentes doit réussir — réponses : ' . implode(' | ', $details));
        $this->assertSame($before + 1, $after, 'API-20: une seule commande doit être créée en base');
    }

    /* =====================================================================
     * Helpers HTTP
     * ================================================================== */

    private function request(string $method, string $path, array $options = []): array
    {
        $headers = [];
        $ch = $this->createCurlHandle($method, $path, $options, $headers);
        $body = curl_exec($ch);

        if ($body === false) {
            $error = curl_error($ch);
            curl_close($ch);
            throw new RuntimeException('Erreur cURL : ' . $error);
        }

        $status = (int) curl_getinfo($ch, CURLINFO_RESPONSE_CODE);
        curl_close($ch);

        return $this->buildResponse($status, $headers, (string) $body);
    }

    private function requestMany(array $requests): array
    {
        $multi = curl_multi_init();
        $handles = [];
        $headerBags = [];

        foreach ($requests as $index => $request) {
            $headerBags[$index] = [];
            $ch = $this->createCurlHandle($request['method'], $request['path'], $request['options'] ?? [], $headerBags[$index]);
            curl_multi_add_handle($multi, $ch);
            $handles[$index] = $ch;
        }

        do {
            $status = curl_multi_exec($multi, $active);
            if ($status !== CURLM_OK) {
                throw new RuntimeException('Erreur cURL multi : ' . curl_multi_strerror($status));
            }
            if ($active && curl_multi_select($multi, 1.0) === -1) {
                usleep(10000);
            }
        } while ($active);

        $responses = [];
        foreach ($handles as $index => $ch) {
            $body = curl_multi_getcontent($ch);
            $code = (int) curl_getinfo($ch, CURLINFO_RESPONSE_CODE);
            $error = curl_error($ch);
            curl_multi_remove_handle($multi, $ch);
            curl_close($ch);
            $responses[$index] = $this->buildResponse($code, $headerBags[$index], $body === false ? '' : (string) $body);

            if ($body === false) {
                $responses[$index]['curl_error'] = $error;
            }
        }

        curl_multi_close($multi);
        return $responses;
    }

    private function createCurlHandle(string $method, string $path, array $options, array &$headers)
    {
        $base = $options['base'] ?? $this->apiBase;
        if ($base === null || $base === '') {
            throw new RuntimeException('Aucune URL d’API de test configurée.');
        }

        $ch = curl_init(rtrim($base, '/') . '/' . ltrim($path, '/'));
        $requestHeaders = ['Accept: application/json'];

        if (array_key_exists('json', $options)) {
            $requestHeaders[] = 'Content-Type: application/json';
            curl_setopt($ch, CURLOPT_POSTFIELDS, json_encode($options['json'], JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES));
        } elseif (array_key_exists('raw', $options)) {
            curl_setopt($ch, CURLOPT_POSTFIELDS, (string) $options['raw']);
        }

        foreach (($options['headers'] ?? []) as $header) {
            $requestHeaders[] = $header;
        }

        curl_setopt_array($ch, [
            CURLOPT_CUSTOMREQUEST => strtoupper($method),
            CURLOPT_RETURNTRANSFER => true,
            CURLOPT_HTTPHEADER => $requestHeaders,
            CURLOPT_CONNECTTIMEOUT => 5,
            CURLOPT_TIMEOUT => 30,
            CURLOPT_FOLLOWLOCATION => false,
            CURLOPT_HEADERFUNCTION => function ($curl, string $line) use (&$headers): int {
                // cURL exige que le callback retourne le nombre exact d'octets
                // reçus, même si la ligne est ensuite nettoyée pour l'analyse.
                $receivedLength = strlen($line);
                $line = trim($line);
                if ($line === '' || !str_contains($line, ':')) {
                    return $receivedLength;
                }
                [$name, $value] = explode(':', $line, 2);
                $headers[strtolower(trim($name))][] = trim($value);
                return $receivedLength;
            },
        ]);

        $session = $options['session'] ?? null;
        if ($session !== null && $session !== '') {
            $cookieFile = $this->cookieFile($session);
            curl_setopt($ch, CURLOPT_COOKIEFILE, $cookieFile);
            curl_setopt($ch, CURLOPT_COOKIEJAR, $cookieFile);
        }

        return $ch;
    }

    private function buildResponse(int $status, array $headers, string $body): array
    {
        $json = null;
        if ($body !== '') {
            $decoded = json_decode($body, true);
            if (json_last_error() === JSON_ERROR_NONE) {
                $json = $decoded;
            }
        }

        return [
            'status' => $status,
            'headers' => $headers,
            'body' => $body,
            'json' => $json,
        ];
    }

    private function cookieFile(string $session): string
    {
        if (!isset($this->cookieFiles[$session])) {
            $file = tempnam(sys_get_temp_dir(), 'dm-api-cookie-');
            if ($file === false) {
                throw new RuntimeException('Impossible de créer le cookie jar de test.');
            }
            $this->cookieFiles[$session] = $file;
        }

        return $this->cookieFiles[$session];
    }

    private function csrf(string $session): string
    {
        $response = $this->request('GET', '/csrf', ['session' => $session]);
        $token = $response['json']['csrfToken'] ?? null;

        if (!is_string($token) || $token === '') {
            throw new RuntimeException('Impossible de récupérer le token CSRF pour la session ' . $session);
        }

        return $token;
    }

    private function login(string $session, string $email, string $password): array
    {
        $token = $this->csrf($session);

        return $this->request('POST', '/auth/login', [
            'session' => $session,
            'json' => ['email' => $email, 'password' => $password],
            'headers' => ['X-CSRF-Token: ' . $token],
        ]);
    }

    private function makeRateLimitedAttempts(string $email, int $count, string $session = 'ratelimit'): array
    {
        $token = $this->csrf($session);
        $responses = [];

        for ($i = 0; $i < $count; $i++) {
            $responses[] = $this->request('POST', '/auth/login', [
                'session' => $session,
                'json' => ['email' => $email, 'password' => 'WrongPassword123'],
                'headers' => ['X-CSRF-Token: ' . $token],
            ]);
        }

        return ['responses' => $responses];
    }

    /* =====================================================================
     * Helpers fixtures et assertions
     * ================================================================== */

    private function createClient(): array
    {
        $suffix = bin2hex(random_bytes(5));
        $client = [
            'id' => 0,
            'nom' => 'Client API ' . $suffix,
            'email' => 'api-' . $suffix . '@example.test',
            'password' => 'Secret123',
        ];

        $stmt = $this->db->prepare(
            'INSERT INTO clients (nom, email, mot_de_passe, telephone, est_actif) VALUES (?, ?, ?, ?, 1)'
        );
        $stmt->execute([
            $client['nom'],
            $client['email'],
            password_hash($client['password'], PASSWORD_DEFAULT),
            '0600000000',
        ]);

        $client['id'] = (int) $this->db->lastInsertId();
        $this->clientIds[] = $client['id'];

        return $client;
    }

    private function createOrderFixture(int $clientId): int
    {
        $reference = 'DM-TEST-' . strtoupper(bin2hex(random_bytes(4)));
        $stmt = $this->db->prepare(
            'INSERT INTO commandes (client_id, total_ht, total_ttc, statut, reference) VALUES (?, 5.00, 6.00, ?, ?)'
        );
        $stmt->execute([$clientId, 'en_attente', $reference]);
        $id = (int) $this->db->lastInsertId();

        $stmt = $this->db->prepare(
            'INSERT INTO commande_lignes (commande_id, offre_id, qte, prix_ht, options) VALUES (?, ?, 1, 5.00, ?)'
        );
        $stmt->execute([$id, 'hw-s', json_encode([])]);

        return $id;
    }

    private function createInvoiceFixture(int $clientId, ?string $pdfPath = null): int
    {
        $numero = 'F-TEST-' . strtoupper(bin2hex(random_bytes(4)));
        $stmt = $this->db->prepare(
            'INSERT INTO factures (client_id, numero, montant_ht, montant_ttc, type, statut, date_emission, echeance, pdf_path)
             VALUES (?, ?, 5.00, 6.00, \'ponctuelle\', \'payee\', CURDATE(), DATE_ADD(CURDATE(), INTERVAL 30 DAY), ?)'
        );
        $stmt->execute([$clientId, $numero, $pdfPath]);

        return (int) $this->db->lastInsertId();
    }

    private function createPdfFixture(): string
    {
        if (!is_dir(INVOICE_DIR)) {
            mkdir(INVOICE_DIR, 0777, true);
        }

        $path = INVOICE_DIR . '/TEST-' . bin2hex(random_bytes(6)) . '.pdf';
        $content = "%PDF-1.4\n1 0 obj\n<< /Type /Catalog >>\nendobj\ntrailer\n<< /Root 1 0 R >>\n%%EOF\n";
        file_put_contents($path, $content);
        $this->tempFiles[] = $path;

        return $path;
    }

    private function assertStatus(array $response, int $expected, string $message): void
    {
        $this->assertSame($expected, $response['status'], $message . ' — corps : ' . $this->snippet($response['body']));
    }

    private function assertJsonResponse(array $response, string $message): void
    {
        $this->assertTrue(is_array($response['json']), $message . ' — corps : ' . $this->snippet($response['body']));
    }

    private function snippet(string $body): string
    {
        $body = preg_replace('/\s+/', ' ', trim($body)) ?? '';
        return substr($body, 0, 240);
    }
}
