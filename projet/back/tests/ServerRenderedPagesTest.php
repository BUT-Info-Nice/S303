<?php
/**
 * Lightweight contract checks for the PHP-rendered MVC pages; no DB or web server required.
 * Buffer CLI output until rendering finishes: a few views set HTTP cache headers, and
 * printing PASS lines mid-test would make PHP report headers-already-sent warnings.
 */
ob_start();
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
        if (!in_array($view, ['admin', 'admin-factures'], true)
            && (!str_contains($html, '<nav class="primary-nav" aria-label="Navigation principale">')
                || !str_contains($html, 'data-cart-shortcut')
                || !str_contains($html, 'data-notification-shortcut')
                || !str_contains($html, 'class="footer-inner"'))) {
            throw new RuntimeException('shared PHP header/footer partial missing');
        }
        echo "PASS {$view}\n";
    } catch (Throwable $error) {
        ++$failed;
        fwrite(STDERR, "FAIL {$view}: {$error->getMessage()}\n");
    }
}

// Demo-token disclosure is opt-in and restricted to one exact Tailscale IPv4.
$previousToken = getenv('FACTURE_ADMIN_TOKEN');
$previousShow = getenv('ADMIN_DEMO_SHOW_TOKEN');
$previousAllowed = getenv('ADMIN_DEMO_ALLOWED_IP');
$previousCredentialsShow = getenv('ADMIN_DEMO_SHOW_CREDENTIALS');
$previousDemoEmail = getenv('ADMIN_DEMO_CLIENT_EMAIL');
$previousDemoPassword = getenv('ADMIN_DEMO_CLIENT_PASSWORD');
$previousRemote = $_SERVER['REMOTE_ADDR'] ?? null;
$previousHttps = $_SERVER['HTTPS'] ?? null;
try {
    putenv('FACTURE_ADMIN_TOKEN=server-only-demo-fixture');
    putenv('ADMIN_DEMO_SHOW_TOKEN=1');
    putenv('ADMIN_DEMO_ALLOWED_IP=100.64.0.3');
    $_SERVER['REMOTE_ADDR'] = '100.64.0.3';
    $_SERVER['HTTPS'] = 'on';
    $allowedHtml = View::render('pages/admin', ['pageTitle' => $pages['admin']]);
    $allowedInvoiceHtml = View::render('pages/admin-factures', ['pageTitle' => $pages['admin-factures']]);
    if (!str_contains($allowedHtml, 'server-only-demo-fixture') || !str_contains($allowedInvoiceHtml, 'server-only-demo-fixture')) {
        throw new RuntimeException('demo token not shown to the exact allowlisted Tailscale client on both admin pages');
    }
    $_SERVER['REMOTE_ADDR'] = '100.64.0.4';
    $blockedHtml = View::render('pages/admin', ['pageTitle' => $pages['admin']]);
    $blockedInvoiceHtml = View::render('pages/admin-factures', ['pageTitle' => $pages['admin-factures']]);
    if (str_contains($blockedHtml, 'server-only-demo-fixture') || str_contains($blockedInvoiceHtml, 'server-only-demo-fixture')) {
        throw new RuntimeException('demo token leaked to a non-allowlisted client');
    }
    $_SERVER['REMOTE_ADDR'] = '100.64.0.3';
    $_SERVER['HTTPS'] = 'off';
    $httpHtml = View::render('pages/admin', ['pageTitle' => $pages['admin']]);
    $httpInvoiceHtml = View::render('pages/admin-factures', ['pageTitle' => $pages['admin-factures']]);
    if (str_contains($httpHtml, 'server-only-demo-fixture') || str_contains($httpInvoiceHtml, 'server-only-demo-fixture')) {
        throw new RuntimeException('demo token leaked over non-HTTPS');
    }

    // Built-in demo credentials are displayed by default, but remain behind HTTPS + exact Tailscale IP.
    putenv('ADMIN_DEMO_SHOW_CREDENTIALS');
    putenv('ADMIN_DEMO_CLIENT_EMAIL');
    putenv('ADMIN_DEMO_CLIENT_PASSWORD');
    $_SERVER['REMOTE_ADDR'] = '100.64.0.3';
    $_SERVER['HTTPS'] = 'on';
    foreach (['login', 'register'] as $view) {
        $credentialsHtml = View::render('pages/' . $view, ['pageTitle' => $pages[$view]]);
        if (!str_contains($credentialsHtml, 'client@webclient.fr') || !str_contains($credentialsHtml, 'sae2026')) {
            throw new RuntimeException('built-in demo credentials missing on authorized ' . $view . ' page');
        }
    }
    putenv('ADMIN_DEMO_CLIENT_EMAIL=demo-user@example.test');
    putenv('ADMIN_DEMO_CLIENT_PASSWORD=demo-fixture-password');
    foreach (['login', 'register'] as $view) {
        $credentialsHtml = View::render('pages/' . $view, ['pageTitle' => $pages[$view]]);
        if (!str_contains($credentialsHtml, 'demo-user@example.test') || !str_contains($credentialsHtml, 'demo-fixture-password')) {
            throw new RuntimeException('configured demo credentials missing on authorized ' . $view . ' page');
        }
    }
    $_SERVER['REMOTE_ADDR'] = '100.64.0.4';
    foreach (['login', 'register'] as $view) {
        $credentialsHtml = View::render('pages/' . $view, ['pageTitle' => $pages[$view]]);
        if (str_contains($credentialsHtml, 'demo-fixture-password')) {
            throw new RuntimeException('demo credentials leaked to a non-allowlisted client');
        }
    }
    $_SERVER['REMOTE_ADDR'] = '100.64.0.3';
    $_SERVER['HTTPS'] = 'off';
    foreach (['login', 'register'] as $view) {
        $credentialsHtml = View::render('pages/' . $view, ['pageTitle' => $pages[$view]]);
        if (str_contains($credentialsHtml, 'demo-fixture-password')) {
            throw new RuntimeException('demo credentials leaked over non-HTTPS');
        }
    }
    echo "PASS admin token and demo credentials are separately opt-in and Tailscale-restricted\n";
} catch (Throwable $error) {
    ++$failed;
    fwrite(STDERR, "FAIL admin demo token guard: {$error->getMessage()}\n");
} finally {
    foreach ([
        'FACTURE_ADMIN_TOKEN' => $previousToken,
        'ADMIN_DEMO_SHOW_TOKEN' => $previousShow,
        'ADMIN_DEMO_ALLOWED_IP' => $previousAllowed,
        'ADMIN_DEMO_SHOW_CREDENTIALS' => $previousCredentialsShow,
        'ADMIN_DEMO_CLIENT_EMAIL' => $previousDemoEmail,
        'ADMIN_DEMO_CLIENT_PASSWORD' => $previousDemoPassword,
    ] as $name => $value) {
        putenv($value === false ? $name : $name . '=' . $value);
    }
    if ($previousRemote === null) {
        unset($_SERVER['REMOTE_ADDR']);
    } else {
        $_SERVER['REMOTE_ADDR'] = $previousRemote;
    }
    if ($previousHttps === null) {
        unset($_SERVER['HTTPS']);
    } else {
        $_SERVER['HTTPS'] = $previousHttps;
    }
}

if ($failed !== 0) {
    ob_end_flush();
    exit(1);
}
echo 'PASS all ' . count($pages) . " PHP page templates rendered.\n";
ob_end_flush();
