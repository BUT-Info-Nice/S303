<?php
/**
 * Commande.php — Modèle Commande + lignes
 */
class Commande extends Model
{
    protected static string $table = 'commandes';

    public function createWithLignes(int $clientId, array $lignes): array
    {
        $totalHt = array_sum(array_map(
            static fn(array $ligne): float => (float) $ligne['prix_ht'] * max(1, (int) ($ligne['qte'] ?? 1)),
            $lignes
        ));
        $reference = 'DM-' . strtoupper(bin2hex(random_bytes(4)));

        $ownsTransaction = !$this->db->inTransaction();
        if ($ownsTransaction) {
            $this->db->beginTransaction();
        }
        try {
            $id = $this->create([
                'client_id' => $clientId,
                'total_ht' => $totalHt,
                'total_ttc' => $totalHt * (1 + TVA_RATE / 100),
                'reference' => $reference,
            ]);
            foreach ($lignes as $ligne) {
                $this->query(
                    'INSERT INTO commande_lignes (commande_id, offre_id, qte, prix_ht, options) VALUES (?,?,?,?,?)',
                    [$id, $ligne['offre_id'], $ligne['qte'], $ligne['prix_ht'], isset($ligne['options']) ? json_encode($ligne['options']) : null]
                );
            }
            if ($ownsTransaction) {
                $this->db->commit();
            }
            return $this->find($id);
        } catch (Throwable $e) {
            if ($ownsTransaction && $this->db->inTransaction()) {
                $this->db->rollBack();
            }
            throw $e;
        }
    }

    public function byClient(int $clientId): array
    {
        return $this->query('SELECT * FROM commandes WHERE client_id = ? ORDER BY created_at DESC', [$clientId])->fetchAll();
    }
}
