<?php
/**
 * Domaine.php — Modèle Nom de domaine
 */
class Domaine extends Model
{
    protected static string $table = 'domaines';

    /** Vérifie le nom demandé et les domaines déjà enregistrés localement. */
    public function check(string $nom, string $extension): array
    {
        $clean = strtolower(preg_replace('/[^a-z0-9-]/', '', $nom));
        $valid = (bool) preg_match('/^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?$/', $clean);

        $existing = $this->query(
            'SELECT id FROM domaines WHERE nom = ? AND extension = ?',
            [$clean, $extension]
        )->fetch();

        return [
            'name' => $clean . '.' . $extension,
            'available' => $valid && !$existing,
        ];
    }

    public function byClient(int $clientId): array
    {
        return $this->query('SELECT * FROM domaines WHERE client_id = ? ORDER BY created_at DESC', [$clientId])->fetchAll();
    }
}
