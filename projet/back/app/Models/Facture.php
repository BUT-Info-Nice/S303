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

    /**
     * Crée la facture et, si fourni, son détail par service et par période.
     *
     * $lignes attend : offre_id, description, qte, prix_unitaire_ht, total_ht,
     * periode ('mensuel'|'annuel'), duree_mois, options (facultatif).
     */
    public function createFromCommande(int $clientId, ?int $commandeId, float $montantHt, string $type = 'ponctuelle', array $lignes = []): array
    {
        $ht = $montantHt;
        $ttc = $ht * (1 + TVA_RATE / 100);
        $ownsTransaction = !$this->db->inTransaction();
        if ($ownsTransaction) {
            $this->db->beginTransaction();
        }
        try {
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
            $this->enregistrerLignes($id, $lignes);
            if ($ownsTransaction) {
                $this->db->commit();
            }
        } catch (Throwable $e) {
            if ($ownsTransaction && $this->db->inTransaction()) {
                $this->db->rollBack();
            }
            throw $e;
        }
        return $this->find($id);
    }

    /**
     * Enregistre le détail facturé d'une facture (remplace un éventuel détail existant).
     *
     * Une base antérieure à la migration 2026-12-26 n'a pas la table : la commande et
     * la facture doivent rester valides, le détail est alors journalisé comme absent.
     */
    public function enregistrerLignes(int $factureId, array $lignes): void
    {
        if (!$lignes) {
            return;
        }
        try {
            $this->ecrireLignes($factureId, $lignes);
        } catch (Throwable $e) {
            error_log('[factures] détail de facture non enregistré (migration absente ?): ' . $e->getMessage());
        }
    }

    private function ecrireLignes(int $factureId, array $lignes): void
    {
        $this->query('DELETE FROM facture_lignes WHERE facture_id = ?', [$factureId]);
        foreach ($lignes as $ligne) {
            $options = $ligne['options'] ?? null;
            $this->query(
                'INSERT INTO facture_lignes (facture_id, offre_id, description, qte, prix_unitaire_ht, total_ht, periode, duree_mois, options)'
                . ' VALUES (?,?,?,?,?,?,?,?,?)',
                [
                    $factureId,
                    (string) ($ligne['offre_id'] ?? ''),
                    (string) ($ligne['description'] ?? 'Service facturé'),
                    max(1, (int) ($ligne['qte'] ?? 1)),
                    (float) ($ligne['prix_unitaire_ht'] ?? $ligne['prix_ht'] ?? 0),
                    (float) ($ligne['total_ht'] ?? 0),
                    ($ligne['periode'] ?? 'mensuel') === 'annuel' ? 'annuel' : 'mensuel',
                    max(1, (int) ($ligne['duree_mois'] ?? 1)),
                    is_array($options) ? json_encode($options, JSON_UNESCAPED_UNICODE) : null,
                ]
            );
        }
    }

    /**
     * Détail facturé enregistré, dans l'ordre de la facture.
     *
     * Renvoie un tableau vide si la table n'existe pas encore : le PDF est alors
     * reconstruit depuis la commande, ou présente une ligne de synthèse.
     */
    public function lignes(int $factureId): array
    {
        try {
            return $this->query(
                'SELECT * FROM facture_lignes WHERE facture_id = ? ORDER BY id',
                [$factureId]
            )->fetchAll();
        } catch (Throwable $e) {
            error_log('[factures] détail facture_lignes indisponible: ' . $e->getMessage());
            return [];
        }
    }

    /**
     * Lignes à imprimer sur le PDF.
     *
     * Priorité : détail enregistré → détail reconstruit depuis la commande →
     * ligne globale de secours (factures antérieures à la migration, fixtures).
     */
    public function lignesPourPdf(array $facture): array
    {
        $lignes = $this->lignes((int) $facture['id']);
        if (!$lignes && !empty($facture['commande_id'])) {
            $lignes = $this->lignesDepuisCommande((int) $facture['commande_id']);
        }
        if (!$lignes) {
            return [[
                'description' => 'Facture ' . (string) ($facture['numero'] ?? ''),
                'qte' => 1,
                'prix_ht' => (float) ($facture['montant_ht'] ?? 0),
                'total_ht' => (float) ($facture['montant_ht'] ?? 0),
            ]];
        }
        // Le libellé enregistré porte déjà la périodicité (« abonnement mensuel »,
        // « réservation annuelle ») : le PDF affiche exactement le détail facturé.
        return array_map(static fn(array $ligne): array => [
            'description' => (string) ($ligne['description'] ?? 'Service facturé'),
            'qte' => (int) ($ligne['qte'] ?? 1),
            'prix_ht' => (float) ($ligne['prix_unitaire_ht'] ?? 0),
            'total_ht' => (float) ($ligne['total_ht'] ?? 0),
            'periode' => (string) ($ligne['periode'] ?? 'mensuel'),
            'duree_mois' => (int) ($ligne['duree_mois'] ?? 1),
        ], $lignes);
    }

    /** Reconstruit un détail depuis les lignes de commande (factures sans détail enregistré). */
    private function lignesDepuisCommande(int $commandeId): array
    {
        try {
            $rows = $this->query(
                'SELECT cl.offre_id, cl.qte, cl.prix_ht, o.nom, o.periode'
                . ' FROM commande_lignes cl LEFT JOIN offres o ON o.id = cl.offre_id'
                . ' WHERE cl.commande_id = ? ORDER BY cl.id',
                [$commandeId]
            )->fetchAll();
        } catch (Throwable $e) {
            error_log('[factures] détail de commande indisponible: ' . $e->getMessage());
            return [];
        }
        $lignes = [];
        foreach ($rows as $row) {
            $annuel = ($row['periode'] ?? 'mensuel') === 'annuel';
            $lignes[] = [
                'offre_id' => (string) $row['offre_id'],
                'description' => $this->descriptionLigne($row),
                'qte' => (int) $row['qte'],
                'prix_unitaire_ht' => (float) $row['prix_ht'],
                'total_ht' => round((float) $row['prix_ht'] * (int) $row['qte'], 2),
                'periode' => $annuel ? 'annuel' : 'mensuel',
                'duree_mois' => $annuel ? 12 : 1,
            ];
        }
        return $lignes;
    }

    /** Libellé facturé d'une offre, périodicité comprise. */
    public function descriptionLigne(array $offre): string
    {
        $nom = trim((string) ($offre['nom'] ?? '')) ?: (string) ($offre['offre_id'] ?? $offre['id'] ?? 'Service');
        if (($offre['periode'] ?? 'mensuel') === 'annuel') {
            return $nom . ' — réservation annuelle';
        }
        return $nom . ' — abonnement mensuel';
    }

    public function rappel(int $id): bool
    {
        return $this->update($id, ['rappel_count' => (int) $this->find($id)['rappel_count'] + 1]);
    }
}
