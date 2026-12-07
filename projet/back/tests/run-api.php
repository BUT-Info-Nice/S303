<?php

declare(strict_types=1);

/**
 * run-api.php — Lanceur automatique des tests de contrat et de sécurité de l’API.
 *
 * Usage :
 *   php tests/run-api.php
 *
 * Variables d’environnement facultatives :
 *   DATAMINING_TEST_API_URL       URL déjà démarrée, incluant /api
 *   DATAMINING_TEST_FAULT_API_URL  URL d’un serveur volontairement en erreur
 *
 * Sans URL, le lanceur démarre un serveur PHP intégré, attend sa disponibilité,
 * exécute les tests puis arrête proprement le serveur.
 */

error_reporting(E_ALL);
ini_set('display_errors', '1');
date_default_timezone_set('UTC');

require_once __DIR__ . '/../config/config.php';
require_once __DIR__ . '/TestCase.php';
require_once __DIR__ . '/ApiContractTest.php';

/** Retourne un port TCP local libre. */
function dataminingFreePort(): int
{
    $socket = stream_socket_server('tcp://127.0.0.1:0', $errno, $errstr);
    if ($socket === false) {
        throw new RuntimeException('Impossible de réserver un port local : ' . $errstr, $errno);
    }

    $name = stream_socket_get_name($socket, false);
    fclose($socket);

    if ($name === false || !str_contains($name, ':')) {
        throw new RuntimeException('Impossible de déterminer le port local libre.');
    }

    return (int) substr($name, strrpos($name, ':') + 1);
}

/** Démarre un serveur PHP intégré dédié aux tests. */
function dataminingStartServer(array $envOverrides = []): array
{
    $port = dataminingFreePort();
    $publicDir = realpath(__DIR__ . '/../public');

    if ($publicDir === false) {
        throw new RuntimeException('Le dossier public du back-end est introuvable.');
    }

    $logFile = tempnam(sys_get_temp_dir(), 'dm-api-server-');
    if ($logFile === false) {
        throw new RuntimeException('Impossible de créer le journal du serveur de test.');
    }

    $env = getenv();
    if (!is_array($env)) {
        $env = [];
    }

    // Aucun détail d’erreur ne doit être affiché par le serveur de test.
    $env['APP_DEBUG'] = '';
    // Permet de tester la concurrence avec le serveur PHP intégré sous Linux.
    $env['PHP_CLI_SERVER_WORKERS'] = '4';
    $env = array_merge($env, $envOverrides);

    $command = [
        PHP_BINARY,
        '-S',
        '127.0.0.1:' . $port,
        '-t',
        $publicDir,
        $publicDir . '/index.php',
    ];

    $process = proc_open(
        $command,
        [
            0 => ['pipe', 'r'],
            1 => ['file', $logFile, 'a'],
            2 => ['file', $logFile, 'a'],
        ],
        $pipes,
        dirname($publicDir),
        $env
    );

    if (!is_resource($process)) {
        @unlink($logFile);
        throw new RuntimeException('Impossible de démarrer le serveur PHP de test.');
    }

    if (isset($pipes[0]) && is_resource($pipes[0])) {
        fclose($pipes[0]);
    }

    return [
        'process' => $process,
        'port' => $port,
        'log' => $logFile,
        'url' => 'http://127.0.0.1:' . $port . '/api',
    ];
}

/** Attend qu’une URL de test réponde. */
function dataminingWaitForServer(string $url): void
{
    $deadline = microtime(true) + 10.0;

    while (microtime(true) < $deadline) {
        $ch = curl_init($url);
        curl_setopt_array($ch, [
            CURLOPT_RETURNTRANSFER => true,
            CURLOPT_CONNECTTIMEOUT => 1,
            CURLOPT_TIMEOUT => 2,
            CURLOPT_HTTPHEADER => ['Accept: application/json'],
        ]);
        $body = curl_exec($ch);
        $status = (int) curl_getinfo($ch, CURLINFO_RESPONSE_CODE);
        curl_close($ch);

        if ($body !== false && $status === 200) {
            return;
        }

        usleep(100000);
    }

    throw new RuntimeException('Le serveur de test n’a pas répondu à temps : ' . $url);
}

/** Arrête un serveur de test et libère son journal. */
function dataminingStopServer(array $server): void
{
    if (isset($server['process']) && is_resource($server['process'])) {
        proc_terminate($server['process']);
        for ($i = 0; $i < 20; $i++) {
            $status = proc_get_status($server['process']);
            if (!($status['running'] ?? false)) {
                break;
            }
            usleep(50000);
        }
        if (($status['running'] ?? false)) {
            proc_terminate($server['process'], 9);
        }
        proc_close($server['process']);
    }

    if (isset($server['log']) && is_file($server['log'])) {
        @unlink($server['log']);
    }
}

$servers = [];
$exitCode = 0;

try {
    if (!extension_loaded('curl')) {
        throw new RuntimeException('L’extension PHP cURL est requise : php tests/run-api.php.');
    }

    $apiBase = getenv('DATAMINING_TEST_API_URL') ?: null;
    $faultApiBase = getenv('DATAMINING_TEST_FAULT_API_URL') ?: null;

    if (!$apiBase) {
        $server = dataminingStartServer();
        $servers[] = $server;
        $apiBase = $server['url'];
        dataminingWaitForServer($apiBase . '/csrf');
    }

    if (!$faultApiBase) {
        // Le port 1 est volontairement invalide pour provoquer une erreur PDO contrôlée.
        $faultServer = dataminingStartServer(['DB_PORT' => '1']);
        $servers[] = $faultServer;
        $faultApiBase = $faultServer['url'];
        dataminingWaitForServer($faultApiBase . '/csrf');
    }

    echo "==================================================\n";
    echo "  TESTS API — CONTRATS & SÉCURITÉ — DataMining\n";
    echo "==================================================\n\n";
    echo "API      : {$apiBase}\n";
    echo "API test : {$faultApiBase}\n\n";

    $suite = new ApiContractTest($apiBase, $faultApiBase);
    $suite->run();

    echo "▶ ApiContractTest\n";
    echo $suite->summary() . "\n";

    if ($suite->failed > 0) {
        $exitCode = 1;
        echo "Détail des échecs :\n";
        foreach ($suite->failures as $failure) {
            echo '  - ' . $failure . "\n";
        }
    }
} catch (Throwable $e) {
    $exitCode = 1;
    echo "\n❌ ERREUR D’EXÉCUTION : " . $e->getMessage() . "\n";
    if (getenv('DATAMINING_TEST_DEBUG')) {
        echo $e->getTraceAsString() . "\n";
    }
} finally {
    foreach (array_reverse($servers) as $server) {
        dataminingStopServer($server);
    }
}

exit($exitCode);
