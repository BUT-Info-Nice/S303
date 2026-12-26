<?php
/**
 * BackupController.php — Accès du client à son espace de sauvegarde (§4.2).
 *
 * Ce que le client obtient ici : ses espaces réservés, service par service, avec
 * les instantanés datés, la rétention et les paramètres de connexion SFTP en
 * lecture seule. Ce qu'il n'obtient pas : un écran de restauration. La
 * restauration se fait par SFTP, dans le compte `<compte>b`, et l'interface le dit
 * au lieu de promettre un bouton qui n'existe pas.
 *
 * Pourquoi passer par le helper root : `/var/backups/sae/clients` est en
 * `0700 root`. L'application (www-data) ne peut pas — et ne doit pas pouvoir —
 * parcourir les sauvegardes de tous les clients ; le helper dérive le compte du
 * couple (client, service) reçu du serveur et ne publie que des agrégats (date,
 * nombre de fichiers, octets), jamais un nom de fichier ni un chemin.
 */
class BackupController extends Controller
{
    /** Protocole et port exposés au client : l'accès est un compte SFTP, pas une API. */
    private const PROTOCOL = 'sftp';
    private const PORT = 22;

    public function index(Request $request, array $params): void
    {
        $client = $this->requireAuth();
        $system = SystemProvisioningGateway::enabled();
        $spaces = [];
        foreach ((new Service())->byClient((int) $client['id']) as $service) {
            $described = $system ? $this->describe($client, $service) : null;
            $spaces[] = self::summarize($service, $described['space'] ?? null,
                $described['error'] ?? null);
        }

        // Un espace est une donnée personnelle : jamais de cache partagé.
        header('Cache-Control: no-store, private');
        $this->json([
            'mode' => $system ? 'system' : 'simulation',
            'protocol' => self::PROTOCOL,
            'host' => self::sftpHost(),
            'port' => self::PORT,
            'read_only' => true,
            'spaces' => $spaces,
            'message' => $system
                ? 'Vos sauvegardes sont lisibles par SFTP avec le compte de sauvegarde de chaque service.'
                : 'Le mode simulation ne crée aucune sauvegarde : aucun espace n’est à montrer.',
        ]);
    }

    /**
     * Interroge le helper pour un service. Un échec est signalé service par
     * service : une sauvegarde illisible ne doit pas vider l'écran du client.
     *
     * @return array{space:?array,error:?string}
     */
    private function describe(array $client, array $service): array
    {
        try {
            $space = SystemProvisioningGateway::backupSpace([
                'version' => 1,
                'kind' => 'backup-space',
                'client_id' => (int) $client['id'],
                'service_id' => (int) $service['id'],
            ]);
            return ['space' => $space, 'error' => null];
        } catch (RuntimeException $error) {
            error_log('[backups] space unavailable for service ' . (int) ($service['id'] ?? 0)
                . ': ' . $error->getMessage());
            return ['space' => null, 'error' => 'Espace de sauvegarde momentanément indisponible.'];
        }
    }

    /**
     * Met en forme un espace pour l'API. Fonction pure : testable sans base, sans
     * root et sans helper, ce qui est le seul moyen de vérifier le contrat de
     * cette page hors de l'hôte de labo.
     */
    public static function summarize(array $service, ?array $described,
        ?string $error = null): array
    {
        $snapshots = [];
        foreach ((array) ($described['snapshots'] ?? []) as $entry) {
            $snapshot = self::snapshot($entry);
            if ($snapshot !== null) {
                $snapshots[] = $snapshot;
            }
        }
        $retention = isset($described['retention_days']) ? (int) $described['retention_days'] : 0;
        $account = $described['account'] ?? null;

        return [
            'service_id' => (int) ($service['id'] ?? 0),
            'service_name' => (string) ($service['nom'] ?? 'Service'),
            'status' => (string) ($service['statut'] ?? 'actif'),
            'available' => $described !== null,
            'error' => $described === null ? ($error ?? 'Espace de sauvegarde momentanément indisponible.') : null,
            'account' => is_string($account) && $account !== '' ? $account : null,
            'present' => ($described['present'] ?? false) === true,
            'read_only' => true,
            'retention_days' => $retention > 0 ? $retention : null,
            'latest' => $snapshots[0]['date'] ?? null,
            'snapshots' => $snapshots,
        ];
    }

    /**
     * Valide un instantané venu du helper : date au format strict, entiers positifs.
     * Toute entrée douteuse est écartée plutôt que corrigée — un total faux affiché
     * au client serait pire qu'une ligne manquante.
     */
    public static function snapshot($entry): ?array
    {
        if (!is_array($entry)) {
            return null;
        }
        $date = $entry['date'] ?? null;
        if (!is_string($date) || preg_match('/^[0-9]{4}-[0-9]{2}-[0-9]{2}$/D', $date) !== 1) {
            return null;
        }
        // `filter_var(..., FILTER_VALIDATE_INT)` accepterait la chaîne « 1 » : le
        // helper envoie des entiers JSON, donc un type inattendu est un signal, pas
        // une valeur à convertir.
        $files = $entry['files'] ?? null;
        $bytes = $entry['bytes'] ?? null;
        if (!is_int($files) || $files < 0 || !is_int($bytes) || $bytes < 0) {
            return null;
        }
        return [
            'date' => $date,
            'files' => (int) $files,
            'bytes' => (int) $bytes,
            'complete' => ($entry['complete'] ?? false) === true,
        ];
    }

    /** Hôte SFTP annoncé au client : celui depuis lequel il consulte cette page. */
    private static function sftpHost(): string
    {
        $configured = getenv('SAE_SFTP_HOST');
        if (is_string($configured) && $configured !== '') {
            return $configured;
        }
        $host = $_SERVER['SERVER_NAME'] ?? '';
        return is_string($host) ? $host : '';
    }
}
