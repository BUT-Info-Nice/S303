<?php
/**
 * index.php — Front controller du back-end DataMining (PHP MVC, sans framework)
 * Routes des pages serveur et routes API déclarées ici.
 */

require __DIR__ . '/../config/config.php';

// Les classes (Request, Router, Auth, Controller...) sont dans le namespace global,
// chargées automatiquement par l'autoloader de config.php.

// --- En-têtes de sécurité (données/confiance) ---
header('X-Content-Type-Options: nosniff');
header('X-Frame-Options: SAMEORIGIN');
header('X-XSS-Protection: 1; mode=block');
header('Referrer-Policy: strict-origin-when-cross-origin');
header('Permissions-Policy: geolocation=(), microphone=(), camera=()');

// En production, on ne diffuse jamais les erreurs détaillées
if (!getenv('APP_DEBUG')) {
    ini_set('display_errors', '0');
    error_reporting(E_ALL & ~E_DEPRECATED);
}

try {
    Auth::start();

    $router = new Router();

    // ---------- Pages MVC (vues PHP rendues côté serveur) ----------
    $router->get('/pages/{page}', [PageController::class, 'show']);

    // ---------- CSRF ----------
    $router->get('/csrf', function (Request $request, array $params) {
        Response::json(['csrfToken' => Security::csrfToken()]);
    });

    // ---------- Auth ----------
    $router->post('/auth/register', [AuthController::class, 'register']);
    $router->post('/auth/login', [AuthController::class, 'login']);
    $router->get('/auth/me', [AuthController::class, 'me']);
    $router->post('/auth/logout', [AuthController::class, 'logout']);

    // ---------- Offres ----------
    $router->get('/offers', [OfferController::class, 'index']);
    $router->get('/offers/{id}', [OfferController::class, 'show']);

    // ---------- Services & domaines ----------
    $router->get('/services', [ServiceController::class, 'index']);
    $router->get('/services/domains', [ServiceController::class, 'domains']);
    $router->get('/services/domains/check', [ServiceController::class, 'checkDomain']);
    $router->get('/mailboxes', [MailboxController::class, 'index']);
    $router->post('/mailboxes/{service_id}/{mailbox_index}/reset-password', [MailboxController::class, 'resetPassword']);
    $router->get('/backups', [BackupController::class, 'index']);

    // ---------- Panier ----------
    $router->get('/cart', [CartController::class, 'get']);
    $router->post('/cart', [CartController::class, 'add']);
    $router->delete('/cart/{id}', [CartController::class, 'remove']);
    $router->delete('/cart', [CartController::class, 'clear']);

    // ---------- Commandes (provisionnement automatique) ----------
    $router->post('/orders/quote', [OrderController::class, 'quote']);
    $router->post('/orders', [OrderController::class, 'create']);
    $router->get('/orders', [OrderController::class, 'index']);
    $router->get('/orders/{id}', [OrderController::class, 'show']);

    // ---------- Espace client ----------
    $router->get('/dashboard', [DashboardController::class, 'get']);
    $router->get('/notifications', [ClientNotificationController::class, 'index']);
    $router->post('/notifications/{id}/read', [ClientNotificationController::class, 'markRead']);

    // ---------- Factures ----------
    $router->get('/invoices', [InvoiceController::class, 'index']);
    $router->get('/invoices/{id}', [InvoiceController::class, 'show']);
    $router->get('/invoices/{id}/pdf', [InvoiceController::class, 'pdf']);
    $router->post('/invoices/{id}/send', [InvoiceController::class, 'send']);
    $router->get('/admin/overview', [AdminManagementController::class, 'overview']);
    $router->get('/admin/clients', [AdminManagementController::class, 'clients']);
    $router->post('/admin/clients/{id}/status', [AdminManagementController::class, 'clientStatus']);
    $router->delete('/admin/clients/{id}', [AdminManagementController::class, 'deleteClient']);
    $router->get('/admin/services', [AdminManagementController::class, 'services']);
    $router->post('/admin/services/{id}/status', [AdminManagementController::class, 'serviceStatus']);
    $router->get('/admin/offers', [AdminManagementController::class, 'offers']);
    $router->post('/admin/offers', [AdminManagementController::class, 'createOffer']);
    $router->post('/admin/offers/{id}', [AdminManagementController::class, 'updateOffer']);
    $router->post('/admin/offers/{id}/status', [AdminManagementController::class, 'offerActive']);
    $router->get('/admin/payments', [AdminManagementController::class, 'payments']);
    $router->post('/admin/notifications', [AdminManagementController::class, 'notify']);
    $router->post('/admin/campaigns/block', [AdminManagementController::class, 'reportCampaign']);
    $router->get('/admin/databases', [AdminManagementController::class, 'databases']);
    $router->get('/admin/audit', [AdminManagementController::class, 'auditLog']);
    $router->get('/admin/invoices', [AdminInvoiceController::class, 'index']);
    $router->get('/admin/invoices/{id}/pdf', [AdminInvoiceController::class, 'pdf']);
    $router->post('/admin/invoices/{id}/reminders', [AdminInvoiceController::class, 'remind']);
    $router->post('/admin/invoices/{id}/status', [AdminInvoiceController::class, 'updateStatus']);
    $router->post('/admin/invoices/{id}/credits', [AdminInvoiceController::class, 'credit']);

    // ---------- Recherche globale ----------
    $router->get('/search', function (Request $request, array $params) {
        $q = trim((string) ($request->input('q') ?? ''));
        $fold = static function (string $value): string {
            if (function_exists('iconv')) {
                $ascii = iconv('UTF-8', 'ASCII//TRANSLIT//IGNORE', $value);
                if ($ascii !== false) {
                    $value = $ascii;
                }
            }
            return strtolower($value);
        };
        $needle = $fold($q);
        $rows = Database::instance()->prepare('SELECT label, keywords, href FROM pages_recherche WHERE actif = 1');
        $rows->execute();
        $results = [];
        foreach ($rows->fetchAll() as $row) {
            if ($needle === '' || str_contains($fold($row['label'] . ' ' . $row['keywords']), $needle)) {
                $results[] = $row;
            }
        }

        // Add only the signed-in client's own services; never expose another client's data.
        $serviceResults = [];
        $client = Auth::client();
        if ($client && $needle !== '') {
            $services = Database::instance()->prepare(
                'SELECT nom, statut FROM services WHERE client_id = ? ORDER BY created_at DESC'
            );
            $services->execute([(int) $client['id']]);
            foreach ($services->fetchAll(PDO::FETCH_ASSOC) as $service) {
                if (str_contains($fold((string) $service['nom'] . ' ' . (string) $service['statut']), $needle)) {
                    $serviceResults[] = [
                        'label' => 'Service : ' . $service['nom'],
                        'keywords' => (string) $service['statut'],
                        'href' => '/espace-client/tableau-de-bord#services',
                    ];
                }
            }
        }

        Response::json(['results' => array_slice(array_merge($serviceResults, $results), 0, 9)]);
    });

    // ---------- Exécution ----------
    $router->dispatch(new Request());
} catch (Throwable $e) {
    // Les détails restent dans le journal du serveur, jamais dans la réponse API.
    error_log('[DataMining] ' . get_class($e) . ': ' . $e->getMessage());
    Response::error('Erreur interne du serveur.', 500);
}
