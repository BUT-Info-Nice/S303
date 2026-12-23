<?php
/**
 * Jeu de données synthétique, réservé à la base datamining sur autorisation explicite.
 * Aucun effacement global : seuls les enregistrements DEMO-ADMIN-* sont créés/mis à jour.
 * Par défaut, le script n'écrit rien. Il faut passer --apply explicitement.
 */
declare(strict_types=1);

const REQUIRED_DATABASE = 'datamining';

$options = getopt('', ['apply', 'sql']);
$apply = array_key_exists('apply', $options);
$sqlMode = array_key_exists('sql', $options);
if (!$sqlMode) {
    $dbName = getenv('DB_NAME') ?: '';
    if ($dbName !== REQUIRED_DATABASE) {
        fwrite(STDERR, "Refus : DB_NAME doit être exactement « " . REQUIRED_DATABASE . " ». Aucune donnée écrite.\n");
        exit(2);
    }
    $host = getenv('DB_HOST') ?: '';
    $user = getenv('DB_USER') ?: '';
    $password = getenv('DB_PASS');
    $port = getenv('DB_PORT') ?: '3306';
    if ($host === '' || $user === '' || $password === false || $password === '') {
        fwrite(STDERR, "Renseigne DB_HOST, DB_USER et DB_PASS dans l'environnement (le mot de passe ne doit pas être passé en argument).\n");
        exit(2);
    }
}

$clients = [
    ['demo-admin-alpha@example.test', 'Démo Admin — Alpha', '0600000101'],
    ['demo-admin-bravo@example.test', 'Démo Admin — Bravo', '0600000102'],
    ['demo-admin-charlie@example.test', 'Démo Admin — Charlie', '0600000103'],
    ['demo-admin-delta@example.test', 'Démo Admin — Delta', '0600000104'],
];
$invoicePlan = [
    ['DEMO-ADMIN-PAID-001', 49.00, 'payee', 0, 20],
    ['DEMO-ADMIN-OVERDUE-004', 19.90, 'impayee', 4, 11],
    ['DEMO-ADMIN-OVERDUE-020', 79.00, 'impayee', 20, 27],
    ['DEMO-ADMIN-OVERDUE-050', 129.00, 'impayee', 50, 57],
    ['DEMO-ADMIN-OVERDUE-085', 249.00, 'impayee', 85, 92],
];
if ($sqlMode) {
    $quote = static fn(string $value): string => "'" . str_replace("'", "''", $value) . "'";
    $sql = [
        '-- Generated synthetic fixtures. Target database is intentionally fixed.',
        'USE `' . REQUIRED_DATABASE . '`;',
        'START TRANSACTION;',
    ];
    $clientVariables = [];
    foreach ($clients as $index => [$email, $name, $phone]) {
        $variable = '@demo_admin_client_' . $index;
        $clientVariables[$email] = $variable;
        $hash = password_hash(bin2hex(random_bytes(24)), PASSWORD_DEFAULT);
        $sql[] = 'INSERT INTO clients (nom,email,mot_de_passe,telephone,adresse,est_actif) VALUES ('
            . implode(',', [$quote($name), $quote($email), $quote($hash), $quote($phone), $quote('Compte de démonstration synthétique')])
            . ',1) ON DUPLICATE KEY UPDATE nom=VALUES(nom),telephone=VALUES(telephone),est_actif=1;';
        $sql[] = 'SET ' . $variable . '=(SELECT id FROM clients WHERE email=' . $quote($email) . ');';
    }
    $invoiceOwners = [$clients[0][0], $clients[1][0], $clients[2][0], $clients[3][0], $clients[0][0]];
    foreach ($invoicePlan as $index => [$number, $amount, $status, $daysLate, $age]) {
        $sql[] = 'INSERT INTO factures (commande_id,client_id,numero,montant_ht,montant_ttc,type,statut,date_emission,echeance,rappel_count) VALUES '
            . '(NULL,' . $clientVariables[$invoiceOwners[$index]] . ',' . $quote($number) . ',' . number_format($amount, 2, '.', '') . ','
            . number_format(round($amount * 1.2, 2), 2, '.', '') . ", 'ponctuelle'," . $quote($status)
            . ',DATE_SUB(CURRENT_DATE, INTERVAL ' . (int) $age . ' DAY),DATE_SUB(CURRENT_DATE, INTERVAL ' . (int) $daysLate . ' DAY),0) '
            . 'ON DUPLICATE KEY UPDATE client_id=VALUES(client_id),montant_ht=VALUES(montant_ht),montant_ttc=VALUES(montant_ttc),'
            . 'statut=VALUES(statut),date_emission=VALUES(date_emission),echeance=VALUES(echeance);';
    }
    $sql[] = 'COMMIT;';
    fwrite(STDOUT, implode("\n", $sql) . "\n");
    exit(0);
}
if (!$apply) {
    fwrite(STDOUT, "Simulation uniquement : création/mise à jour de " . count($clients) . " clients de démonstration et " . count($invoicePlan) . " factures dans « " . REQUIRED_DATABASE . " ».\nRelance avec --apply pour effectuer ces écritures.\n");
    exit(0);
}

try {
    $dsn = sprintf('mysql:host=%s;port=%s;dbname=%s;charset=utf8mb4', $host, $port, REQUIRED_DATABASE);
    $pdo = new PDO($dsn, $user, $password, [
        PDO::ATTR_ERRMODE => PDO::ERRMODE_EXCEPTION,
        PDO::ATTR_DEFAULT_FETCH_MODE => PDO::FETCH_ASSOC,
        PDO::ATTR_EMULATE_PREPARES => false,
    ]);
    $pdo->beginTransaction();

    $clientStmt = $pdo->prepare(
        'INSERT INTO clients (nom,email,mot_de_passe,telephone,adresse,est_actif) VALUES (?,?,?,?,?,1) '
        . 'ON DUPLICATE KEY UPDATE nom=VALUES(nom),telephone=VALUES(telephone),est_actif=1'
    );
    $selectClient = $pdo->prepare('SELECT id FROM clients WHERE email=?');
    $clientIds = [];
    foreach ($clients as [$email, $name, $phone]) {
        $clientStmt->execute([$name, $email, password_hash(bin2hex(random_bytes(24)), PASSWORD_DEFAULT), $phone, 'Compte de démonstration synthétique']);
        $selectClient->execute([$email]);
        $clientIds[$email] = (int) $selectClient->fetchColumn();
    }

    $invoiceStmt = $pdo->prepare(
        'INSERT INTO factures (commande_id,client_id,numero,montant_ht,montant_ttc,type,statut,date_emission,echeance,rappel_count) '
        . "VALUES (NULL,?,?,?,? ,'ponctuelle',?,DATE_SUB(CURRENT_DATE, INTERVAL ? DAY),DATE_SUB(CURRENT_DATE, INTERVAL ? DAY),0) "
        . 'ON DUPLICATE KEY UPDATE client_id=VALUES(client_id),montant_ht=VALUES(montant_ht),montant_ttc=VALUES(montant_ttc),'
        . 'statut=VALUES(statut),date_emission=VALUES(date_emission),echeance=VALUES(echeance)'
    );
    $invoiceOwners = [$clients[0][0], $clients[1][0], $clients[2][0], $clients[3][0], $clients[0][0]];
    foreach ($invoicePlan as $index => [$number, $amount, $status, $daysLate, $age]) {
        $invoiceStmt->execute([$clientIds[$invoiceOwners[$index]], $number, $amount, round($amount * 1.2, 2), $status, $age, $daysLate]);
    }

    $pdo->commit();
    fwrite(STDOUT, "Jeu de données de démonstration enregistré dans « " . REQUIRED_DATABASE . " » : " . count($clients) . " clients, " . count($invoicePlan) . " factures.\n");
    fwrite(STDOUT, "Les comptes utilisent des adresses @example.test et des mots de passe aléatoires non communiqués; aucun courriel n'est envoyé.\n");
} catch (Throwable $error) {
    if (isset($pdo) && $pdo->inTransaction()) {
        $pdo->rollBack();
    }
    fwrite(STDERR, "Échec du générateur; transaction annulée. Vérifie la connexion et le schéma de sae_prov_test.\n");
    exit(1);
}
