<?php
/**
 * Facture.php — Modèle Facture
 */
class Facture extends Model
{
    protected static string $table = 'factures';

    public function byClient(int $clientId): array
    {
        return $this->query('SELECT * FROM factures WHERE client_id = ? ORDER BY date_emission DESC', [$clientId])->fetchAll();
    }

    public function nextNumero(): string
    {
        $year = (int) date('Y');
        // Invoice numbers are globally unique, not scoped to an individual client.
        // MAX (rather than COUNT) also avoids reusing a number after a deletion.
        $next = (int) $this->query(
            'SELECT COALESCE(MAX(CAST(SUBSTRING(numero, 8) AS UNSIGNED)), 0) + 1 AS n FROM factures WHERE numero LIKE ?',
            ['F-' . $year . '-%']
        )->fetch()['n'];
        return 'F-' . $year . '-' . str_pad((string) $next, 4, '0', STR_PAD_LEFT);
    }

    public function createFromCommande(int $clientId, ?int $commandeId, float $montantHt, string $type = 'ponctuelle'): array
    {
        $ht = $montantHt;
        $ttc = $ht * (1 + TVA_RATE / 100);
        $id = $this->create([
            'commande_id' => $commandeId,
            'client_id' => $clientId,
            'numero' => $this->nextNumero(),
            'montant_ht' => $ht,
            'montant_ttc' => $ttc,
            'type' => $type,
            'statut' => 'en_attente',
            'date_emission' => date('Y-m-d'),
            'echeance' => date('Y-m-d', strtotime('+30 days')),
        ]);
        return $this->find($id);
    }

    public function rappel(int $id): bool
    {
        return $this->update($id, ['rappel_count' => (int) $this->find($id)['rappel_count'] + 1]);
    }
}
