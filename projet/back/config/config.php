<?php
/**
 * config.php — Configuration du back-end DataMining (PHP MVC, sans framework)
 */

// Base de données
define('DB_HOST', getenv('DB_HOST') ?: '127.0.0.1');
define('DB_NAME', getenv('DB_NAME') ?: 'datamining');
define('DB_USER', getenv('DB_USER') ?: 'sae');
define('DB_PASS', getenv('DB_PASS') ?: 'sae2026');
define('DB_PORT', getenv('DB_PORT') ?: '3306');

// App
define('APP_NAME', 'Société de Data Mining');
define('APP_URL', getenv('APP_URL') ?: 'http://localhost:8080');

// TVA
define('TVA_RATE', 20.0);

// Stockage des factures PDF
define('INVOICE_DIR', __DIR__ . '/../storage/invoices');

// Clé de session (à changer en prod)
define('APP_KEY', getenv('APP_KEY') ?: 'dm-secret-changer-en-production');

// Cors / API
header('Access-Control-Allow-Origin: *');
header('Access-Control-Allow-Methods: GET, POST, PUT, DELETE, OPTIONS');
header('Access-Control-Allow-Headers: Content-Type, Authorization, X-CSRF-Token');

// Chargement automatique des classes (pseudo-autoloader maison, sans framework)
// Cherche dans tous les sous-répertoires d'app/ : Core, Controllers, Models, Services.
spl_autoload_register(function (string $class): void {
    // ignore les classes du namespace PHP interne
    if (str_starts_with($class, '\\')) {
        $class = substr($class, 1);
    }
    $dirs = ['Core', 'Controllers', 'Models', 'Services'];
    foreach ($dirs as $dir) {
        $file = __DIR__ . '/../app/' . $dir . '/' . $class . '.php';
        if (is_file($file)) {
            require $file;
            return;
        }
    }
    // fallback : racine app/
    $file = __DIR__ . '/../app/' . $class . '.php';
    if (is_file($file)) {
        require $file;
    }
});
