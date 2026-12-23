<?php
/**
 * Lightweight contract checks for the PHP-rendered MVC pages; no DB or web server required.
 */
require_once __DIR__ . '/../config/config.php';

$pages = [
    'home' => 'DataMining — Hébergement web, serveurs dédiés & noms de domaine',
    'offres' => 'Offres — DataMining',
    'serveurs' => 'Serveurs dédiés — DataMining',
    'domaines' => 'Noms de domaine — DataMining',
    'docs' => 'Documentation — DataMining',
    'contact' => 'Contact — DataMining',
    'login' => 'Espace client — Connexion',
    'dashboard' => 'Tableau de bord — DataMining',
    'checkout' => 'Commande — DataMining',
    'register' => 'Créer un compte — DataMining',
    'admin' => 'Administration — DataMining',
    'admin-factures' => 'Administration des factures — DataMining',
];

$failed = 0;
foreach ($pages as $view => $expectedTitle) {
    try {
        $html = View::render('pages/' . $view, ['pageTitle' => $expectedTitle]);
        foreach (['<!doctype html', '<html', '<head', '<title>', '<body'] as $required) {
            if (stripos($html, $required) === false) {
                throw new RuntimeException("missing {$required}");
            }
        }
        if (!str_contains($html, htmlspecialchars($expectedTitle, ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8'))) {
            throw new RuntimeException('server-provided title missing');
        }
        if (!str_contains($html, 'src="/assets/') && $view !== 'admin' && $view !== 'admin-factures') {
            throw new RuntimeException('absolute server asset reference missing');
        }
        echo "PASS {$view}\n";
    } catch (Throwable $error) {
        ++$failed;
        fwrite(STDERR, "FAIL {$view}: {$error->getMessage()}\n");
    }
}

if ($failed !== 0) {
    exit(1);
}
echo 'PASS all ' . count($pages) . " PHP page templates rendered.\n";
