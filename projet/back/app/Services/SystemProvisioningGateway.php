<?php
/**
 * Narrow PHP-to-root boundary for the local lab provisioner.
 * The sudoers rule permits only this argument-free wrapper; payload is validated again in Python.
 */
final class SystemProvisioningGateway
{
    public static function enabled(): bool
    {
        return getenv('SAE_PROVISIONING_MODE') === 'system';
    }

    /**
     * Suspend ou rétablit un service déjà provisionné (site + accès SFTP).
     *
     * Ce n'est pas un provisionnement : aucune ressource n'est créée, aucun secret
     * n'est produit. La passerelle reste néanmoins fail-closed et exige le même
     * opt-in de labo que le provisioning, pour qu'aucune action système ne parte
     * sans opt-in explicite.
     */
    public static function changeState(array $payload): array
    {
        if (!self::enabled()) {
            throw new RuntimeException('Le provisionnement système est désactivé.');
        }
        if (($payload['kind'] ?? null) !== 'suspension') {
            throw new RuntimeException('Seule la suspension de service est acceptée par ce point d\'entrée.');
        }
        if (getenv('SAE_ALLOW_SIMULATED_PAYMENT_PROVISIONING') !== '1') {
            throw new RuntimeException('La suspension système est bloquée tant que le paiement est simulé.');
        }
        return self::call($payload);
    }

    /**
     * Décrit l'espace de sauvegarde d'un service — lecture seule, aucun secret.
     *
     * Ce n'est pas un provisionnement : rien n'est créé, rien n'est modifié, et le
     * helper ne renvoie que des agrégats (dates, nombre de fichiers, octets). La
     * passerelle reste néanmoins fail-closed : hors mode système, elle refuse au
     * lieu de laisser croire à un espace qui n'existe pas. Le verrou de paiement
     * simulé ne s'applique pas ici, puisque aucune ressource n'est créée.
     */
    public static function backupSpace(array $payload): array
    {
        if (!self::enabled()) {
            throw new RuntimeException('La description des sauvegardes exige le mode système.');
        }
        if (($payload['kind'] ?? null) !== 'backup-space') {
            throw new RuntimeException('Seule la description de l\'espace de sauvegarde est acceptée par ce point d\'entrée.');
        }
        return self::call($payload);
    }

    public static function provision(array $payload, bool $passwordReset = false): array
    {
        if (!self::enabled()) {
            throw new RuntimeException('Le provisionnement système est désactivé.');
        }
        if ($passwordReset) {
            if (($payload['kind'] ?? null) !== 'mailbox-password-reset'
                || getenv('SAE_ALLOW_MAILBOX_PASSWORD_RESET') !== '1') {
                throw new RuntimeException('La réinitialisation des mots de passe de boîte est désactivée.');
            }
        } elseif (getenv('SAE_ALLOW_SIMULATED_PAYMENT_PROVISIONING') !== '1') {
            throw new RuntimeException('Le provisionnement est bloqué tant que le paiement est simulé.');
        }
        return self::call($payload);
    }

    /** Dialogue avec le helper root (entrée standard uniquement). */
    private static function call(array $payload): array
    {
        if (!function_exists('proc_open')) {
            throw new RuntimeException('proc_open doit être disponible pour le provisionneur isolé.');
        }

        $command = ['/usr/bin/sudo', '-n', '/usr/local/sbin/sae-provision-customer'];
        $descriptors = [
            0 => ['pipe', 'r'],
            1 => ['pipe', 'w'],
            2 => ['pipe', 'w'],
        ];
        $process = proc_open($command, $descriptors, $pipes, null, ['PATH' => '/usr/sbin:/usr/bin:/sbin:/bin']);
        if (!is_resource($process)) {
            throw new RuntimeException('Impossible de démarrer le provisionneur privilégié.');
        }

        $input = json_encode($payload, JSON_UNESCAPED_SLASHES | JSON_UNESCAPED_UNICODE);
        if (!is_string($input) || strlen($input) > 16384) {
            fclose($pipes[0]);
            fclose($pipes[1]);
            fclose($pipes[2]);
            proc_close($process);
            throw new RuntimeException('Requête de provisionnement invalide ou trop volumineuse.');
        }
        fwrite($pipes[0], $input . "\n");
        fclose($pipes[0]);
        $stdout = stream_get_contents($pipes[1], 65537);
        fclose($pipes[1]);
        $stderr = stream_get_contents($pipes[2], 4097);
        fclose($pipes[2]);
        $status = proc_close($process);

        if ($status !== 0 || strlen((string) $stdout) > 65536) {
            // Never echo the request or any generated secret into the server log.
            error_log('[provisioning] helper failed (exit ' . $status . '): ' . substr((string) $stderr, 0, 1000));
            throw new RuntimeException('Le provisionnement local a échoué; les ressources restent en attente.');
        }
        $result = json_decode((string) $stdout, true);
        if (!is_array($result) || ($result['ok'] ?? false) !== true || !is_array($result['resource'] ?? null)) {
            error_log('[provisioning] helper returned an invalid response.');
            throw new RuntimeException('Réponse invalide du provisionneur local.');
        }
        return $result['resource'];
    }
}
