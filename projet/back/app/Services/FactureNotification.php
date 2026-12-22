<?php
/** Append-only local notification journal for invoice mail/reminder events. */
class FactureNotification
{
    public function record(array $event): array
    {
        $directory = getenv('FACTURE_NOTIFICATION_DIR') ?: __DIR__ . '/../../storage/notifications';
        if (!is_dir($directory) && !mkdir($directory, 0700, true) && !is_dir($directory)) {
            throw new RuntimeException('Impossible de créer le journal des notifications.');
        }
        $event['event_id'] = bin2hex(random_bytes(12));
        $event['created_at'] = gmdate(DATE_ATOM);
        $path = rtrim($directory, DIRECTORY_SEPARATOR) . DIRECTORY_SEPARATOR . 'factures.jsonl';
        $line = json_encode($event, JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES | JSON_THROW_ON_ERROR) . PHP_EOL;
        if (file_put_contents($path, $line, FILE_APPEND | LOCK_EX) === false) {
            throw new RuntimeException('Impossible d’enregistrer la notification de facture.');
        }
        @chmod($path, 0600);
        return $event;
    }
}
