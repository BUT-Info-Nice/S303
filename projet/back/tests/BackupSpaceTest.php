<?php

declare(strict_types=1);

require_once __DIR__ . '/TestCase.php';

/**
 * BackupController : l'espace de sauvegarde tel que le client le voit.
 *
 * Ces contrôles ne touchent ni la base, ni le helper, ni le disque : ils portent
 * sur les deux fonctions pures du contrôleur. C'est le seul moyen de vérifier ce
 * contrat hors de l'hôte de labo — et ce sont exactement les décisions qui
 * pouvaient mentir au client : un total incomplet présenté comme exact, une date
 * hors format, un espace annoncé disponible alors que le helper a échoué.
 */
final class BackupSpaceTest extends TestCase
{
    public function run(): void
    {
        $this->testSnapshotRejectsImpossibleValues();
        $this->testSnapshotAcceptsAWellFormedEntry();
        $this->testTruncatedInventoryIsFlagged();
        $this->testSummarizeKeepsOnlyValidSnapshots();
        $this->testFailedHelperIsReportedNotHidden();
        $this->testAbsentSpaceIsNotAnError();
        $this->testAccountIsNeverInvented();
        $this->testServiceIdentityAndStatusArePreserved();
    }

    private function testSnapshotAcceptsAWellFormedEntry(): void
    {
        $snapshot = BackupController::snapshot([
            'date' => '2026-12-26', 'files' => 1, 'bytes' => 8223, 'complete' => true,
        ]);
        $this->assertSame('2026-12-26', $snapshot['date'] ?? null, 'la date est reprise telle quelle');
        $this->assertSame(1, $snapshot['files'] ?? null, 'le nombre de fichiers reste un entier');
        $this->assertSame(8223, $snapshot['bytes'] ?? null, 'les octets restent un entier');
        $this->assertTrue($snapshot['complete'] ?? false, 'un inventaire complet est signalé comme tel');
    }

    private function testSnapshotRejectsImpossibleValues(): void
    {
        $rejected = [
            ['date' => '26/12/2026', 'files' => 1, 'bytes' => 1],
            ['date' => '2026-12-26T03:00:00', 'files' => 1, 'bytes' => 1],
            ['date' => '2026-12-26', 'files' => -1, 'bytes' => 1],
            ['date' => '2026-12-26', 'files' => 1, 'bytes' => -5],
            ['date' => '2026-12-26', 'files' => '1', 'bytes' => '1'],
            ['date' => '2026-12-26', 'files' => 1],
            ['date' => null, 'files' => 1, 'bytes' => 1],
        ];
        foreach ($rejected as $entry) {
            $this->assertTrue(BackupController::snapshot($entry) === null,
                'entrée écartée : ' . json_encode($entry));
        }
        $this->assertTrue(BackupController::snapshot('pas un tableau') === null,
            'une entrée qui n’est pas un tableau est écartée');
        $this->assertTrue(BackupController::snapshot(null) === null, 'une entrée nulle est écartée');
    }

    private function testTruncatedInventoryIsFlagged(): void
    {
        // Le helper borne son parcours : au-delà, le total est partiel et la page
        // doit le dire, sinon le client lit un chiffre faux comme une mesure.
        $snapshot = BackupController::snapshot([
            'date' => '2026-12-25', 'files' => 20000, 'bytes' => 900000000, 'complete' => false,
        ]);
        $this->assertFalse($snapshot['complete'] ?? true, 'un inventaire partiel est signalé comme partiel');
        $this->assertFalse(
            BackupController::snapshot(['date' => '2026-12-25', 'files' => 1, 'bytes' => 1])['complete'] ?? true,
            'sans indicateur, l’inventaire n’est pas annoncé complet',
        );
    }

    private function testSummarizeKeepsOnlyValidSnapshots(): void
    {
        $space = BackupController::summarize(
            ['id' => 12, 'nom' => 'Hébergement Pro', 'statut' => 'actif'],
            [
                'account' => 'saec34s12b',
                'present' => true,
                'read_only' => true,
                'retention_days' => 180,
                'snapshots' => [
                    ['date' => '2026-12-26', 'files' => 1, 'bytes' => 8223, 'complete' => true],
                    ['date' => 'bidon', 'files' => 1, 'bytes' => 1],
                    ['date' => '2026-12-25', 'files' => 0, 'bytes' => 0, 'complete' => true],
                ],
            ],
        );
        $this->assertSame(2, count($space['snapshots']), 'les entrées invalides sont écartées, pas corrigées');
        $this->assertSame('2026-12-26', $space['latest'], 'la plus récente est celle que le helper a classée en tête');
        $this->assertSame(180, $space['retention_days'], 'la rétention est celle de la politique');
        $this->assertTrue($space['read_only'], 'l’accès est toujours annoncé en lecture seule');
        $this->assertSame('saec34s12b', $space['account'], 'le compte de sauvegarde est celui du helper');
    }

    private function testFailedHelperIsReportedNotHidden(): void
    {
        $space = BackupController::summarize(
            ['id' => 7, 'nom' => 'Serveur dédié', 'statut' => 'actif'],
            null,
        );
        $this->assertFalse($space['available'], 'un helper en échec n’est pas un espace disponible');
        $this->assertSame([], $space['snapshots'], 'aucun instantané n’est inventé');
        $this->assertTrue($space['latest'] === null, 'aucune date n’est inventée');
        $this->assertTrue($space['present'] === false, 'un espace illisible n’est pas annoncé présent');
        $this->assertSame('Espace de sauvegarde momentanément indisponible.', $space['error'],
            'un motif est fourni au client, sans le détail du helper');
        $withReason = BackupController::summarize(
            ['id' => 7, 'nom' => 'X', 'statut' => 'actif'],
            null,
            'Service en cours de provisionnement.',
        );
        $this->assertSame('Service en cours de provisionnement.', $withReason['error'],
            'le motif transmis par l’appelant est repris tel quel');
        $available = BackupController::summarize(
            ['id' => 7, 'nom' => 'X', 'statut' => 'actif'],
            ['account' => 'saec1s7b', 'present' => true, 'snapshots' => []],
        );
        $this->assertTrue($available['error'] === null,
            'un espace lisible ne porte aucun message d’erreur');
    }

    private function testAbsentSpaceIsNotAnError(): void
    {
        $space = BackupController::summarize(
            ['id' => 7, 'nom' => 'Serveur dédié', 'statut' => 'actif'],
            ['account' => 'saec1s7b', 'present' => false, 'read_only' => true, 'snapshots' => []],
        );
        $this->assertTrue($space['available'], 'un espace pas encore rempli reste disponible');
        $this->assertFalse($space['present'], 'mais il est annoncé absent');
        $this->assertTrue($space['latest'] === null, 'sans instantané, pas de date');
        $this->assertTrue($space['retention_days'] === null, 'une rétention absente reste inconnue');
    }

    private function testAccountIsNeverInvented(): void
    {
        foreach ([null, '', 42, []] as $account) {
            $space = BackupController::summarize(
                ['id' => 7, 'nom' => 'X', 'statut' => 'actif'],
                ['account' => $account, 'present' => true, 'snapshots' => []],
            );
            $this->assertTrue($space['account'] === null,
                'un compte absent ou douteux n’est pas affiché : ' . json_encode($account));
        }
    }

    private function testServiceIdentityAndStatusArePreserved(): void
    {
        $space = BackupController::summarize(
            ['id' => '12', 'nom' => 'Hébergement', 'statut' => 'suspendu'],
            ['account' => 'saec34s12b', 'present' => true, 'snapshots' => []],
        );
        $this->assertSame(12, $space['service_id'], 'l’identifiant redevient un entier');
        $this->assertSame('Hébergement', $space['service_name'], 'le nom du service est repris');
        // Un service suspendu garde ses sauvegardes : la suspension coupe le service,
        // pas la conservation des données.
        $this->assertSame('suspendu', $space['status'], 'le statut est repris tel quel');
    }
}
