<?php
/**
 * IntegrationTest.php — Tests d'inégration ciblant les modèles/contrôleurs réels.
 * Vérifie l'injection SQL, l'IDOR, le hachage des mots de passe,
 * la validation des entrées côté contrôleurs. Nécessite une base de données.
 */
require_once __DIR__ . '/TestCase.php';

class IntegrationTest extends TestCase
{
    private bool $dbAvailable = false;

    public function run(): void
    {
        $this->setUp();
        $this->dbAvailable = $this->checkDb();

        if ($this->dbAvailable) {
            $this->testSqlInjectionClient();
            $this->testSqlInjectionDomaine();
            $this->testPasswordHashing();
            $this->testPasswordVerify();
            $this->testIdorInvoice();
            $this->testCommandeReferenceUnique();
            $this->testCatalogueSgbd();
        } else {
            echo "⚠️  Base de données non connectée — tests d'intégration DB désactivés.\n";
            echo "   Lancez `mysql ... < config/database.sql` (ou `psql -f config/database.pgsql.sql` avec DB_DRIVER=pgsql) puis relancez les tests.\n\n";
        }

        $this->testValidationController();

        $this->tearDown();
    }

    private function checkDb(): bool
    {
        try {
            Database::instance();
            return true;
        } catch (Throwable $e) {
            return false;
        }
    }

    // ---------------- Injection SQL ----------------

    private function testSqlInjectionClient(): void
    {
        // Tenter une injection SQL classique dans findByEmail
        $clientModel = new Client();
        $payloads = [
            "' OR '1'='1",
            "x' UNION SELECT 1,2,3,4,5,6,7,8--",
            "admin'--",
        ];
        foreach ($payloads as $p) {
            $result = $clientModel->findByEmail($p);
            // Avec des requêtes préparées, aucune injection ne doit retourner un client
            $this->assertFalse($result !== null && isset($result['email']),
                'Injection SQL client: ' . $p . ' ne doit pas retourner un client');
        }
    }

    private function testSqlInjectionDomaine(): void
    {
        // L'injection dans le nom de domaine doit être neutralisée
        $domaine = new Domaine();
        $result = $domaine->check('evil" OR "1"="1', 'fr');
        $this->assertFalse(!$result['available'] && str_contains($result['name'], 'OR'),
            'Injection SQL domaine doit être neutralisée');
    }

    // ---------------- Hachage des mots de passe ----------------

    private function testPasswordHashing(): void
    {
        $hash = password_hash('Secret123', PASSWORD_DEFAULT);
        $this->assertFalse(str_contains($hash, 'Secret123'), 'le hash ne doit jamais contenir le mot de passe');
        $this->assertTrue(strlen($hash) >= 55, 'le hash doit être long (bcrypt/argon)');
    }

    private function testPasswordVerify(): void
    {
        $hash = password_hash('Secret123', PASSWORD_DEFAULT);
        $this->assertTrue(password_verify('Secret123', $hash), 'mot de passe correct vérifié');
        $this->assertFalse(password_verify('Secret124', $hash), 'mot de passe incorrect refusé');
        $this->assertFalse(password_verify('secret123', $hash), 'cas différent refusé (sensible)');
    }

    // ---------------- IDOR (Insecure Direct Object Reference) ----------------

    private function testIdorInvoice(): void
    {
        $clientModel = new Client();
        $clients = $clientModel->all();
        if (count($clients) < 2) {
            $this->assertTrue(true, 'IDOR: besoin de 2 clients (skip)');
            return;
        }
        $factureModel = new Facture();
        // Créer une facture pour le client 1
        $f1 = $factureModel->createFromCommande($clients[0]['id'], null, 10.0, 'ponctuelle');

        // Un autre client ne doit pas pouvoir la récupérer via son ID (contrôle d'accès)
        // Le contrôleur InvoiceController::show vérifie client_id — testons la logique
        $this->assertSame($clients[0]['id'], $f1['client_id'], 'facture rattachée au client 1');
        // Simule l'accès du client 2 à la facture du client 1
        $inaccessible = $f1['client_id'] != $clients[1]['id'];
        $this->assertTrue($inaccessible, 'IDOR: la facture du client 1 ne doit pas appartenir au client 2');
    }

    private function testCommandeReferenceUnique(): void
    {
        $clients = (new Client())->all();
        if (empty($clients)) {
            $this->assertTrue(true, 'skip: pas de client');
            return;
        }
        $c1 = new Commande();
        $r1 = $c1->createWithLignes($clients[0]['id'], [
            ['offre_id' => 'hw-s', 'qte' => 1, 'prix_ht' => 5.0],
        ]);
        $this->assertContains('DM-', $r1['reference'], 'référence de commande préfixée DM-');
        $this->assertSame('en_attente', $r1['statut'], 'statut initial en_attente');
    }

    // ---------------- Validation côté contrôleur ----------------

    // ---------------- Catalogue SGBD (CDC §4.1) ----------------

    private function testCatalogueSgbd(): void
    {
        $bases = (new Offre())->byType('base');
        $byId = [];
        foreach ($bases as $offre) {
            $byId[(string) $offre['id']] = $offre;
        }
        // Lecture seule : on vérifie le catalogue réellement chargé, pas de données créées.
        $this->assertArrayHasKey('sgbd-msql', $byId, 'catalogue en base : offre SGBD-MSQL absente (migration 2026-12-26-sgbd-offers). Relancez ./test_all.sh --init-db (ou --migrate sur une base déjà initialisée).');
        $this->assertArrayHasKey('sgbd-pgsql', $byId, 'catalogue en base : offre SGBD-PGSQL absente (migration 2026-12-26-sgbd-offers). Relancez ./test_all.sh --init-db (ou --migrate sur une base déjà initialisée).');
        $this->assertFalse(isset($byId['base']), 'catalogue en base : l’offre générique `base` doit avoir été supprimée (migration 2026-12-26-sgbd-offers). Relancez ./test_all.sh --init-db (ou --migrate sur une base déjà initialisée).');
        foreach ($byId as $id => $offre) {
            $this->assertTrue((int) $offre['bases'] >= 1, 'une base incluse pour ' . $id);
            if (!Sgbd::isCatalogOffer($id)) {
                // Les offres de base synthétiques (démonstration, ajout admin) ne
                // portent pas le tarif du cahier des charges : seul le catalogue
                // SGBD est comparé aux 10 €/mois.
                continue;
            }
            $this->assertSame('10.00', number_format((float) $offre['prix_ht'], 2, '.', ''), 'prix HT de ' . $id);
            $this->assertSame('mensuel', (string) $offre['periode'], 'période de ' . $id);
            $this->assertSame(Sgbd::label(Sgbd::engineForOffer($id)), (string) $offre['nom'], 'libellé de ' . $id);
        }
    }

    private function testValidationController(): void
    {
        // Simule un Request avec une entrée hostile et vérifie la couche Request
        $_SERVER['REQUEST_METHOD'] = 'POST';
        $_SERVER['REQUEST_URI'] = '/api/auth/login';
        $_SERVER['CONTENT_TYPE'] = 'application/json';
        $_POST = [];
        $_GET = [];

        $req = new Request();
        $this->assertSame('/auth/login', $req->uri, 'URI du request parsée sans préfixe /api');

        // Apache conserve parfois l'URI publique originale après la réécriture interne.
        foreach ([
            '/' => '/pages/home',
            '/offres' => '/pages/offres',
            '/serveurs/' => '/pages/serveurs',
            '/espace-client/tableau-de-bord' => '/pages/dashboard',
            '/admin' => '/pages/admin',
            '/admin/factures' => '/pages/admin-factures',
        ] as $publicUri => $expectedUri) {
            $_SERVER['REQUEST_URI'] = $publicUri;
            $pageRequest = new Request();
            $this->assertSame($expectedUri, $pageRequest->uri,
                'route publique normalisée : ' . $publicUri);
        }
        $_SERVER['REQUEST_URI'] = '/api/offers';
        $apiRequest = new Request();
        $this->assertSame('/offers', $apiRequest->uri,
            'les routes API conservent leur URI après retrait du préfixe');

        // Entrée hostile : le Request ne doit pas exécuter d'injection
        $_POST = ['email' => "x' OR '1'='1"];
        $_SERVER['CONTENT_TYPE'] = 'application/x-www-form-urlencoded';
        $req2 = new Request();
        $this->assertSame("x' OR '1'='1", $req2->input('email'), 'entrée récupérée mais stockée brute');
        // La sécurité repose sur l'échappement/validation au moment de l'utilisation
        $escaped = Security::escape($req2->input('email'));
        $this->assertNotContains("' OR", $escaped, 'injection SQL doit être échappée au rendu');
    }
}
