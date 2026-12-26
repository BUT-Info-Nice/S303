<?php
/**
 * config.php — Configuration du back-end DataMining (PHP MVC, sans framework)
 */

// Base de données
// DB_DRIVER sélectionne le moteur : `mysql` (défaut) ou `pgsql` (PostgreSQL).
// Le port par défaut et le DSN suivent le moteur (3306 / 5432) ; DB_PORT reste prioritaire.
define('DB_DRIVER', strtolower(getenv('DB_DRIVER') ?: 'mysql'));
define('DB_HOST', getenv('DB_HOST') ?: '127.0.0.1');
define('DB_NAME', getenv('DB_NAME') ?: 'datamining');
define('DB_USER', getenv('DB_USER') ?: 'sae');
define('DB_PASS', getenv('DB_PASS') ?: 'sae2026');
define('DB_PORT', getenv('DB_PORT') ?: (DB_DRIVER === 'pgsql' ? '5432' : '3306'));

// App
define('APP_NAME', 'Société de Data Mining');
define('APP_URL', getenv('APP_URL') ?: 'http://localhost:8080');

// TVA
define('TVA_RATE', 20.0);

// Stockage des factures PDF
define('INVOICE_DIR', getenv('INVOICE_DIR') ?: __DIR__ . '/../storage/invoices');

// Clé de session (à changer en prod)
define('APP_KEY', getenv('APP_KEY') ?: 'dm-secret-changer-en-production');

// The front-end and API share one origin and use relative /api URLs.
// Do not emit permissive CORS headers: cross-origin browser access is not supported.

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
