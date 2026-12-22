<?php
/**
 * OrderController.php — Commande + provisionnement automatique
 */
class OrderController extends Controller
{
    public function create(Request $request, array $params): void
    {
        $client = $this->requireAuth();
        $this->requireCsrf();
        Auth::start();
        $panier = $_SESSION['panier'] ?? [];

        if (empty($panier)) {
            $this->error('Le panier est vide.', 400);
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
            $facture = $factureModel->createFromCommande($client['id'], $commande['id'], (float) $commande['total_ht'], 'ponctuelle');
            $factureModel->update($facture['id'], ['statut' => 'payee']);
            try {
                $pdf = (new FacturePdf())->generer($facture, $client, [
                    ['description' => 'Commande ' . $commande['reference'], 'qte' => 1, 'prix_ht' => (float) $commande['total_ht'], 'total_ht' => (float) $commande['total_ht']],
                ]);
                $factureModel->update($facture['id'], ['pdf_path' => $pdf]);
            } catch (Throwable $e) {
                // PDF facultatif en environnement sans TCPDF; la facture reste payée.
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
            'message' => 'Commande payée et services provisionnés automatiquement.',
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
