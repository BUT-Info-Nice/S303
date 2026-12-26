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
// Fixtures supplémentaires pour que le compte client de démonstration affiche un tableau de bord réaliste.
$dashboardServices = [
    ['hw-s', 'Hébergement web — site principal', ['espace_mo' => 102400, 'espace_utilise_mo' => 68420, 'courriels' => 20, 'courriels_utilises' => 13], 'actif'],
    ['hw-x', 'Hébergement web — portfolio', ['espace_mo' => 51200, 'espace_utilise_mo' => 32800, 'courriels' => 10, 'courriels_utilises' => 8], 'actif'],
    ['sd-s', 'Serveur dédié — production', ['cpus' => 2, 'ram_go' => 8, 'stockage_go' => 100], 'actif'],
    ['domaine', 'Domaine client-demo.fr', null, 'actif'],
    ['mail-lot', 'Lot de courriels — campagne printemps', null, 'suspendu'],
    ['sgbd-msql', 'Base de données MySQL — boutique', ['type' => 'mysql', 'sgbd' => 'mysql', 'nom_base' => 'sae_c1_s6'], 'en_attente'],
];
$dashboardInvoices = [
    ['DEMO-CLIENT-2026-001', 49.00, 'payee', 0, 55, 0],
    ['DEMO-CLIENT-2026-002', 19.90, 'impayee', 12, 42, 1],
    ['DEMO-CLIENT-2026-003', 79.00, 'en_attente', -8, 22, 0],
    ['DEMO-CLIENT-2026-004', 129.00, 'payee', 0, 18, 0],
    ['DEMO-CLIENT-2026-005', 34.90, 'impayee', 35, 65, 2],
    ['DEMO-CLIENT-2026-006', 89.00, 'payee', 0, 12, 0],
    ['DEMO-CLIENT-2026-007', 15.50, 'impayee', 4, 9, 0],
    ['DEMO-CLIENT-2026-008', 199.00, 'en_attente', -5, 5, 0],
    ['DEMO-CLIENT-2026-009', 57.80, 'payee', 0, 30, 0],
    ['DEMO-CLIENT-2026-010', 42.00, 'impayee', 21, 50, 1],
    ['DEMO-CLIENT-2026-011', 118.90, 'payee', 0, 24, 0],
    ['DEMO-CLIENT-2026-012', 24.00, 'en_attente', -3, 3, 0],
];
$invoicePlan = [
    ['DEMO-ADMIN-PAID-001', 49.00, 'payee', 0, 20, 0],
    ['DEMO-ADMIN-OVERDUE-004', 19.90, 'impayee', 4, 11, 0],
    ['DEMO-ADMIN-OVERDUE-020', 79.00, 'impayee', 20, 27, 1],
    ['DEMO-ADMIN-OVERDUE-050', 129.00, 'impayee', 50, 57, 2],
    ['DEMO-ADMIN-OVERDUE-085', 249.00, 'impayee', 85, 92, 3],
    ['DEMO-ADMIN-BILL-006', 34.90, 'en_attente', -5, 2, 0],
    ['DEMO-ADMIN-BILL-007', 89.00, 'payee', 0, 8, 0],
    ['DEMO-ADMIN-BILL-008', 15.50, 'impayee', 1, 9, 0],
    ['DEMO-ADMIN-BILL-009', 199.00, 'en_attente', -12, 1, 0],
    ['DEMO-ADMIN-BILL-010', 57.80, 'impayee', 9, 18, 1],
    ['DEMO-ADMIN-BILL-011', 420.00, 'payee', 0, 35, 0],
    ['DEMO-ADMIN-BILL-012', 28.00, 'impayee', 31, 40, 2],
    ['DEMO-ADMIN-BILL-013', 76.40, 'en_attente', -3, 4, 0],
    ['DEMO-ADMIN-BILL-014', 310.00, 'impayee', 63, 70, 3],
    ['DEMO-ADMIN-BILL-015', 42.00, 'payee', 0, 14, 0],
    ['DEMO-ADMIN-BILL-016', 118.90, 'impayee', 16, 25, 1],
    ['DEMO-ADMIN-BILL-017', 24.00, 'en_attente', -7, 3, 0],
    ['DEMO-ADMIN-BILL-018', 560.00, 'impayee', 92, 99, 3],
    ['DEMO-ADMIN-BILL-019', 67.00, 'payee', 0, 45, 0],
    ['DEMO-ADMIN-BILL-020', 135.00, 'impayee', 27, 34, 2],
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
    $sql[] = 'SET @demo_dashboard_client=(SELECT id FROM clients WHERE email=' . $quote('client@webclient.fr') . ');';
    foreach ($dashboardInvoices as [$number, $amount, $status, $daysLate, $age, $reminders]) {
        $sql[] = 'INSERT INTO factures (commande_id,client_id,numero,montant_ht,montant_ttc,type,statut,date_emission,echeance,rappel_count) SELECT NULL,@demo_dashboard_client,'
            . $quote($number) . ',' . number_format($amount, 2, '.', '') . ',' . number_format(round($amount * 1.2, 2), 2, '.', '')
            . ",'ponctuelle'," . $quote($status) . ',DATE_SUB(CURRENT_DATE, INTERVAL ' . (int) $age . ' DAY),DATE_SUB(CURRENT_DATE, INTERVAL '
            . (int) $daysLate . ' DAY),' . (int) $reminders . ' WHERE @demo_dashboard_client IS NOT NULL ON DUPLICATE KEY UPDATE '
            . 'client_id=VALUES(client_id),montant_ht=VALUES(montant_ht),montant_ttc=VALUES(montant_ttc),statut=VALUES(statut),'
            . 'date_emission=VALUES(date_emission),echeance=VALUES(echeance),rappel_count=VALUES(rappel_count);';
    }
    foreach ($dashboardServices as [$offerId, $serviceName, $resource, $status]) {
        $resourceSql = $resource === null ? 'NULL' : $quote(json_encode($resource, JSON_THROW_ON_ERROR));
        $sql[] = 'INSERT INTO services (client_id,offre_id,nom,ressource,statut,renouvellement) SELECT @demo_dashboard_client,'
            . $quote($offerId) . ',' . $quote($serviceName) . ',' . $resourceSql . ',' . $quote($status)
            . ',DATE_ADD(CURRENT_DATE, INTERVAL 30 DAY) WHERE @demo_dashboard_client IS NOT NULL AND NOT EXISTS '
            . '(SELECT 1 FROM services WHERE client_id=@demo_dashboard_client AND offre_id=' . $quote($offerId)
            . ' AND nom=' . $quote($serviceName) . ');';
    }
    foreach ($invoicePlan as $index => [$number, $amount, $status, $daysLate, $age, $reminders]) {
        $invoiceOwner = $clients[$index % count($clients)][0];
        $sql[] = 'INSERT INTO factures (commande_id,client_id,numero,montant_ht,montant_ttc,type,statut,date_emission,echeance,rappel_count) VALUES '
            . '(NULL,' . $clientVariables[$invoiceOwner] . ',' . $quote($number) . ',' . number_format($amount, 2, '.', '') . ','
            . number_format(round($amount * 1.2, 2), 2, '.', '') . ", 'ponctuelle'," . $quote($status)
            . ',DATE_SUB(CURRENT_DATE, INTERVAL ' . (int) $age . ' DAY),DATE_SUB(CURRENT_DATE, INTERVAL ' . (int) $daysLate . ' DAY),' . (int) $reminders . ') '
            . 'ON DUPLICATE KEY UPDATE client_id=VALUES(client_id),montant_ht=VALUES(montant_ht),montant_ttc=VALUES(montant_ttc),'
            . 'statut=VALUES(statut),date_emission=VALUES(date_emission),echeance=VALUES(echeance),rappel_count=VALUES(rappel_count);';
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
    fwrite(STDOUT, "Simulation uniquement : " . count($clients) . " comptes synthétiques, " . count($invoicePlan) . " factures admin, " . count($dashboardInvoices) . " factures et " . count($dashboardServices) . " services pour client@webclient.fr, " . count($clients) . " services logiques et 30 événements d’audit dans « " . REQUIRED_DATABASE . " ».\nPour MySQL local : php generate_admin_demo_data.php --sql | sudo mysql (les données sont idempotentes et marquées DEMO-*).\n");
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

    $selectDashboardClient = $pdo->prepare('SELECT id FROM clients WHERE email=?');
    $selectDashboardClient->execute(['client@webclient.fr']);
    $dashboardClientId = (int) $selectDashboardClient->fetchColumn();
    if ($dashboardClientId <= 0) {
        throw new RuntimeException('Le compte client@webclient.fr est absent; applique d’abord config/database.sql.');
    }

    $invoiceStmt = $pdo->prepare(
        'INSERT INTO factures (commande_id,client_id,numero,montant_ht,montant_ttc,type,statut,date_emission,echeance,rappel_count) '
        . "VALUES (NULL,?,?,?,? ,'ponctuelle',?,DATE_SUB(CURRENT_DATE, INTERVAL ? DAY),DATE_SUB(CURRENT_DATE, INTERVAL ? DAY),?) "
        . 'ON DUPLICATE KEY UPDATE client_id=VALUES(client_id),montant_ht=VALUES(montant_ht),montant_ttc=VALUES(montant_ttc),'
        . 'statut=VALUES(statut),date_emission=VALUES(date_emission),echeance=VALUES(echeance),rappel_count=VALUES(rappel_count)'
    );
    foreach ($dashboardInvoices as [$number, $amount, $status, $daysLate, $age, $reminders]) {
        $invoiceStmt->execute([$dashboardClientId, $number, $amount, round($amount * 1.2, 2), $status, $age, $daysLate, $reminders]);
    }
    foreach ($invoicePlan as $index => [$number, $amount, $status, $daysLate, $age, $reminders]) {
        $invoiceOwner = $clients[$index % count($clients)][0];
        $invoiceStmt->execute([$clientIds[$invoiceOwner], $number, $amount, round($amount * 1.2, 2), $status, $age, $daysLate, $reminders]);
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

    $dashboardServiceExists = $pdo->prepare('SELECT id FROM services WHERE client_id=? AND offre_id=? AND nom=? LIMIT 1');
    $dashboardServiceInsert = $pdo->prepare('INSERT INTO services (client_id,offre_id,nom,ressource,statut,renouvellement) VALUES (?,?,?,?,?,DATE_ADD(CURRENT_DATE, INTERVAL 30 DAY))');
    foreach ($dashboardServices as [$offerId, $serviceName, $resource, $status]) {
        $dashboardServiceExists->execute([$dashboardClientId, $offerId, $serviceName]);
        if (!$dashboardServiceExists->fetchColumn()) {
            $dashboardServiceInsert->execute([$dashboardClientId, $offerId, $serviceName, $resource === null ? null : json_encode($resource, JSON_THROW_ON_ERROR), $status]);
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
    fwrite(STDOUT, "Jeu de données de démonstration enregistré dans « " . REQUIRED_DATABASE . " » : " . count($clients) . " comptes synthétiques, " . count($invoicePlan) . " factures admin, " . count($dashboardInvoices) . " factures et " . count($dashboardServices) . " services pour client@webclient.fr, " . count($clients) . " services logiques et 30 événements d’audit.\n");
    fwrite(STDOUT, "Les comptes utilisent des adresses @example.test et des mots de passe aléatoires non communiqués; aucun courriel n'est envoyé.\n");
} catch (Throwable $error) {
    if (isset($pdo) && $pdo->inTransaction()) {
        $pdo->rollBack();
    }
    fwrite(STDERR, "Échec du générateur; transaction annulée. Vérifie que la base « " . REQUIRED_DATABASE . " » et son schéma sont prêts.\n");
    exit(1);
}
