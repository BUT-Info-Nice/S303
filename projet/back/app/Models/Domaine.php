<?php
/**
 * Domaine.php — Modèle Nom de domaine
 */
class Domaine extends Model
{
    protected static string $table = 'domaines';

    /** Vérifie la disponibilité d'un nom de domaine (simulation simple). */
    public function check(string $nom, string $extension): array
    {
        $clean = strtolower(preg_replace('/[^a-z0-9-]/', '', $nom));
        $taken = ['google', 'apple', 'microsoft', 'orange', 'free', 'web', 'datamining'];
        $available = $clean !== '' && strlen($clean) >= 2 && !in_array($clean, $taken, true);

        $existing = $this->query(
            'SELECT id FROM domaines WHERE nom = ? AND extension = ?',
            [$clean, $extension]
        )->fetch();

        $available = $available && !$existing;

        return [
            'name' => $clean . '.' . $extension,
            'available' => $available,
            'price' => 10.00,
            'period' => 'an',
        ];
    }

    public function byClient(int $clientId): array
    {
        return $this->query('SELECT * FROM domaines WHERE client_id = ? ORDER BY created_at DESC', [$clientId])->fetchAll();
    }
}
