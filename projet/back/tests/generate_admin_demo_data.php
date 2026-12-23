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
    ['demo-admin-echo@example.test', 'Démo Admin — Echo', '0600000105'],
    ['demo-admin-foxtrot@example.test', 'Démo Admin — Foxtrot', '0600000106'],
    ['demo-admin-golf@example.test', 'Démo Admin — Golf', '0600000107'],
    ['demo-admin-hotel@example.test', 'Démo Admin — Hotel', '0600000108'],
    ['demo-admin-india@example.test', 'Démo Admin — India', '0600000109'],
    ['demo-admin-juliet@example.test', 'Démo Admin — Juliet', '0600000110'],
    ['demo-admin-kilo@example.test', 'Démo Admin — Kilo', '0600000111'],
    ['demo-admin-lima@example.test', 'Démo Admin — Lima', '0600000112'],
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
    $sql[] = "INSERT INTO offres (id,type,nom,description,prix_ht,periode,espace_mo,courriels,bases,featured,actif) VALUES ('demo-admin-base','base','Base logique de démonstration','Offre synthétique pour les données de démonstration.',3.90,'mensuel',0,0,1,0,1) ON DUPLICATE KEY UPDATE type='base',nom=VALUES(nom),description=VALUES(description),prix_ht=VALUES(prix_ht),periode=VALUES(periode),bases=1,actif=1;";
    foreach ($clients as $index => [$email]) {
        $n = $index + 1;
        $name = 'Base logique démo ' . str_pad((string) $n, 2, '0', STR_PAD_LEFT);
        $status = ['actif', 'suspendu', 'en_attente'][$index % 3];
        $sql[] = 'INSERT INTO services (client_id,offre_id,nom,ressource,statut,renouvellement) SELECT '
            . $clientVariables[$email] . ",'demo-admin-base'," . $quote($name) . ",NULL," . $quote($status)
            . ',DATE_ADD(CURRENT_DATE, INTERVAL 30 DAY) WHERE NOT EXISTS (SELECT 1 FROM services WHERE client_id='
            . $clientVariables[$email] . " AND offre_id='demo-admin-base' AND nom=" . $quote($name) . ');';
    }
    $auditActions = ['offer_created','offer_activated','client_status_changed','service_suspended','invoice_viewed','notification_recorded'];
    foreach (range(1, 30) as $n) {
        $marker = 'DEMO-ADMIN-AUDIT-' . str_pad((string) $n, 3, '0', STR_PAD_LEFT);
        $action = $auditActions[($n - 1) % count($auditActions)];
        $target = ['offer','client','service','invoice','notification'][($n - 1) % 5];
        $sql[] = 'INSERT INTO admin_audit_log (actor,action,entity,entity_id,details,created_at) SELECT '
            . $quote('demo-admin') . ',' . $quote($action) . ',' . $quote($target) . ',' . $quote($marker)
            . ',' . $quote(json_encode(['demo' => true, 'sequence' => $n], JSON_THROW_ON_ERROR)) . ',DATE_SUB(UTC_TIMESTAMP(), INTERVAL ' . $n . ' HOUR) '
            . 'WHERE NOT EXISTS (SELECT 1 FROM admin_audit_log WHERE entity_id=' . $quote($marker) . ');';
    }
    $sql[] = 'COMMIT;';
    fwrite(STDOUT, implode("\n", $sql) . "\n");
    exit(0);
}
if (!$apply) {
    fwrite(STDOUT, "Simulation uniquement : " . count($clients) . " clients, " . count($invoicePlan) . " factures, " . count($clients) . " services logiques et 30 événements d’audit dans « " . REQUIRED_DATABASE . " ».\nRelance avec --apply pour effectuer ces écritures.\n");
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

    $offerStmt = $pdo->prepare("INSERT INTO offres (id,type,nom,description,prix_ht,periode,espace_mo,courriels,bases,featured,actif) VALUES ('demo-admin-base','base','Base logique de démonstration','Offre synthétique pour les données de démonstration.',3.90,'mensuel',0,0,1,0,1) ON DUPLICATE KEY UPDATE type='base',nom=VALUES(nom),description=VALUES(description),prix_ht=VALUES(prix_ht),periode=VALUES(periode),bases=1,actif=1");
    $offerStmt->execute();
    $serviceExists = $pdo->prepare('SELECT id FROM services WHERE client_id=? AND offre_id=? AND nom=? LIMIT 1');
    $serviceInsert = $pdo->prepare("INSERT INTO services (client_id,offre_id,nom,ressource,statut,renouvellement) VALUES (?, 'demo-admin-base', ?, NULL, ?, DATE_ADD(CURRENT_DATE, INTERVAL 30 DAY))");
    foreach ($clients as $index => [$email]) {
        $serviceName = 'Base logique démo ' . str_pad((string) ($index + 1), 2, '0', STR_PAD_LEFT);
        $serviceExists->execute([$clientIds[$email], 'demo-admin-base', $serviceName]);
        if (!$serviceExists->fetchColumn()) {
            $serviceInsert->execute([$clientIds[$email], $serviceName, ['actif', 'suspendu', 'en_attente'][$index % 3]]);
        }
    }

    $auditExists = $pdo->prepare('SELECT id FROM admin_audit_log WHERE entity_id=? LIMIT 1');
    $auditInsert = $pdo->prepare('INSERT INTO admin_audit_log (actor,action,entity,entity_id,details,created_at) VALUES (?,?,?,?,?,DATE_SUB(UTC_TIMESTAMP(), INTERVAL ? HOUR))');
    $auditActions = ['offer_created','offer_activated','client_status_changed','service_suspended','invoice_viewed','notification_recorded'];
    $auditEntities = ['offer','client','service','invoice','notification'];
    foreach (range(1, 30) as $n) {
        $marker = 'DEMO-ADMIN-AUDIT-' . str_pad((string) $n, 3, '0', STR_PAD_LEFT);
        $auditExists->execute([$marker]);
        if (!$auditExists->fetchColumn()) {
            $auditInsert->execute(['demo-admin', $auditActions[($n - 1) % count($auditActions)], $auditEntities[($n - 1) % count($auditEntities)], $marker, json_encode(['demo' => true, 'sequence' => $n], JSON_THROW_ON_ERROR), $n]);
        }
    }

    $pdo->commit();
    fwrite(STDOUT, "Jeu de données de démonstration enregistré dans « " . REQUIRED_DATABASE . " » : " . count($clients) . " clients, " . count($invoicePlan) . " factures, " . count($clients) . " services logiques et 30 événements d’audit.\n");
    fwrite(STDOUT, "Les comptes utilisent des adresses @example.test et des mots de passe aléatoires non communiqués; aucun courriel n'est envoyé.\n");
} catch (Throwable $error) {
    if (isset($pdo) && $pdo->inTransaction()) {
        $pdo->rollBack();
    }
    fwrite(STDERR, "Échec du générateur; transaction annulée. Vérifie la connexion et le schéma de sae_prov_test.\n");
    exit(1);
}
