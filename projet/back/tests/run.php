<?php
/**
 * run.php — Lanceur de la suite de cybersécurité PHP maison
 * Exécution : php tests/run.php
 */

// Environnement de test (ne jamais exposer les erreurs en prod)
error_reporting(E_ALL);
ini_set('display_errors', '1');
date_default_timezone_set('UTC');

require __DIR__ . '/../config/config.php';

// Tests unitaires (sans base de données)
require __DIR__ . '/SecurityTest.php';
// Tests d'intégration (avec base de données si disponible)
require __DIR__ . '/IntegrationTest.php';

echo "==================================================\n";
echo "  SUITE DE CYBERSÉCURITÉ — DataMining (PHP MVC)\n";
echo "==================================================\n\n";

$suites = [
    new SecurityTest(),
    new IntegrationTest(),
];

$totalPassed = 0;
$totalFailed = 0;
$totalFailures = [];

foreach ($suites as $suite) {
    echo "▶ " . get_class($suite) . "\n";
    $suite->run();
    $totalPassed += $suite->passed;
    $totalFailed += $suite->failed;
    foreach ($suite->failures as $f) {
        $totalFailures[] = get_class($suite) . ' — ' . $f;
    }
    echo $suite->summary();
    echo "\n";
}

echo "==================================================\n";
echo "  RÉSULTAT GÉNÉRAL\n";
echo "==================================================\n";
echo "Passés : {$totalPassed} | Échoués : {$totalFailed} | Total : " . ($totalPassed + $totalFailed) . "\n\n";

if ($totalFailed > 0) {
    echo "Détail des échecs :\n";
    foreach ($totalFailures as $f) {
        echo "  - {$f}\n";
    }
    exit(1);
}

echo "✅ Tous les tests de cybersécurité sont passés.\n";
exit(0);
