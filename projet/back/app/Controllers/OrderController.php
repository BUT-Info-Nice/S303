<?php
/**
 * OrderController.php — Commande + provisionnement automatique
 */
class OrderController extends Controller
{
    /** Prépare un récapitulatif sans écrire en base et sans vider le panier. */
    public function quote(Request $request, array $params): void
    {
        $this->requireAuth();
        $this->requireCsrf();
        Auth::start();
        $cart = $_SESSION['panier'] ?? [];
        if (!$cart) {
            $this->error('Le panier est vide.', 400);
        }

        $items = [];
        $totalHt = 0.0;
        foreach ($cart as $line) {
            $quantity = max(1, (int) ($line['qte'] ?? 1));
            $unitHt = (float) ($line['prix_ht'] ?? 0);
            $lineHt = round($unitHt * $quantity, 2);
            $totalHt += $lineHt;
            $items[] = [
                'offre_id' => (string) $line['offre_id'],
                'qte' => $quantity,
                'prix_unitaire_ht' => $unitHt,
                'total_ht' => $lineHt,
                'options' => $line['options'] ?? [],
            ];
        }
        $tva = round($totalHt * TVA_RATE / 100, 2);
        $this->json(['quote' => [
            'items' => $items,
            'total_ht' => round($totalHt, 2),
            'tva' => $tva,
            'total_ttc' => round($totalHt + $tva, 2),
            'currency' => 'EUR',
            'issued_at' => date(DATE_ATOM),
            'message' => 'Devis estimatif généré avant la commande.',
        ]]);
    }

    public function create(Request $request, array $params): void
    {
        $client = $this->requireAuth();
        $this->requireCsrf();
        Auth::start();
        $panier = $_SESSION['panier'] ?? [];

        if (empty($panier)) {
            $this->error('Le panier est vide.', 400);
        }

        $invoiceType = (string) $request->input('invoice_type', 'ponctuelle');
        if (!in_array($invoiceType, ['mensuelle', 'ponctuelle', 'annuelle'], true)) {
            $this->error('Type de facture invalide.', 422);
        }

        $lignes = array_map(static function ($ligne) {
            return [
                'offre_id' => $ligne['offre_id'],
                'qte' => $ligne['qte'],
                'prix_ht' => $ligne['prix_ht'],
                'options' => $ligne['options'] ?? null,
            ];
        }, array_values($panier));

        // Atomicité: commande, provisioning (services/domaines) et facture sont validés ensemble.
        $db = Database::instance();
        $db->beginTransaction();
        try {
            $commandeModel = new Commande();
            $commande = $commandeModel->createWithLignes($client['id'], $lignes);
            $commandeModel->update($commande['id'], ['statut' => 'payee']);

            $servicesCrees = (new Provisionner())->provisionnerCommande($commande, $lignes);
            $commande = $commandeModel->find($commande['id']);

            $factureModel = new Facture();
            $facture = $factureModel->createFromCommande($client['id'], $commande['id'], (float) $commande['total_ht'], $invoiceType);
            $factureModel->update($facture['id'], ['statut' => 'payee']);
            $pdfError = null;
            try {
                $pdf = (new FacturePdf())->generer($facture, $client, [
                    ['description' => 'Commande ' . $commande['reference'], 'qte' => 1, 'prix_ht' => (float) $commande['total_ht'], 'total_ht' => (float) $commande['total_ht']],
                ]);
                $factureModel->update($facture['id'], ['pdf_path' => $pdf]);
            } catch (Throwable $e) {
                // The order and invoice remain committed, but report PDF failure explicitly.
                $pdfError = 'La facture est créée, mais son PDF n’a pas pu être généré.';
                error_log('[orders] génération PDF impossible: ' . $e->getMessage());
            }
            $facture = $factureModel->find($facture['id']);
            $db->commit();
        } catch (Throwable $e) {
            if ($db->inTransaction()) {
                $db->rollBack();
            }
            error_log('[orders] transaction annulée: ' . $e->getMessage());
            $this->error('Commande annulée; le panier est conservé.', 500);
        }

        // Ne vider la session qu'après le commit réussi.
        $_SESSION['panier'] = [];

        $this->json([
            'order' => $commande,
            'services' => $servicesCrees,
            'invoice' => $facture,
            'pdf_error' => $pdfError,
            'message' => 'Paiement simulé : commande payée et services provisionnés automatiquement.',
        ]);
    }

    public function index(Request $request, array $params): void
    {
        $client = $this->requireAuth();
        $this->json(['orders' => (new Commande())->byClient($client['id'])]);
    }

    public function show(Request $request, array $params): void
    {
        $client = $this->requireAuth();
        $id = (int) ($params['id'] ?? 0);
        $order = (new Commande())->find($id);
        if (!$order || $order['client_id'] != $client['id']) {
            $this->error('Commande introuvable.', 404);
        }
        $this->json(['order' => $order]);
    }
}
