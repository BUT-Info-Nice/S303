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

        // Crée la commande + lignes
        $commandeModel = new Commande();
        $lignes = array_map(function ($k, $ligne) {
            return [
                'offre_id' => $ligne['offre_id'],
                'qte' => $ligne['qte'],
                'prix_ht' => $ligne['prix_ht'],
                'options' => $ligne['options'] ?? null,
            ];
        }, array_keys($panier), $panier);

        $commande = $commandeModel->createWithLignes($client['id'], $lignes);

        // Simule le paiement et provisionne automatiquement
        $commandeModel->update($commande['id'], ['statut' => 'payee']);
        $provisionner = new Provisionner();
        $servicesCrees = $provisionner->provisionnerCommande($commande, $lignes);
        // createWithLignes() returned the initial state; reload the final provisioned state.
        $commande = $commandeModel->find($commande['id']);

        // Paiement simulé : le statut payé ne dépend pas de la disponibilité du générateur PDF.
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

        // Vide le panier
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
