<?php
/**
 * Offre.php — Modèle Offre (catalogue)
 */
class Offre extends Model
{
    protected static string $table = 'offres';

    public function allActifs(): array
    {
        return $this->query('SELECT * FROM offres WHERE actif = 1 ORDER BY type, prix_ht, id')->fetchAll();
    }

    public function byType(string $type): array
    {
        return $this->query('SELECT * FROM offres WHERE actif = 1 AND type = ? ORDER BY prix_ht', [$type])->fetchAll();
    }
}
