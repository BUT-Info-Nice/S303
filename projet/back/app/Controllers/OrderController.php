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

        // Données métier atomiques; les effets système sont appliqués uniquement après commit.
        $db = Database::instance();
        $provisionner = new Provisionner();
        if ($provisionner->isSystemMode() && getenv('SAE_ALLOW_SIMULATED_PAYMENT_PROVISIONING') !== '1') {
            $this->error('Provisionnement réel bloqué : paiement simulé, opt-in labo absent.', 409);
        }
        $db->beginTransaction();
        try {
            $commandeModel = new Commande();
            $commande = $commandeModel->createWithLignes($client['id'], $lignes);
            $commandeModel->update($commande['id'], ['statut' => 'payee']);

            $servicesCrees = $provisionner->provisionnerCommande($commande, $lignes);
            if (!$provisionner->isSystemMode()) {
                $commande = $commandeModel->find($commande['id']);
            }

            $factureModel = new Facture();
            $lignesFacture = $this->lignesFacture($lignes);
            $facture = $factureModel->createFromCommande(
                $client['id'],
                $commande['id'],
                (float) $commande['total_ht'],
                $invoiceType,
                $lignesFacture
            );
            $factureModel->update($facture['id'], ['statut' => 'payee']);
            $facture = $factureModel->find($facture['id']);
            $pdfError = null;
            try {
                $pdf = (new FacturePdf())->generer($facture, $client, $factureModel->lignesPourPdf($facture));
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

        // Ne vider la session qu'après le commit réussi, avant tout appel système.
        $_SESSION['panier'] = [];

        $provisioningPending = false;
        if ($provisionner->isSystemMode()) {
            try {
                $servicesCrees = $provisionner->activerCommande($commande, $servicesCrees);
                $commande = $commandeModel->find($commande['id']);
            } catch (Throwable $e) {
                // The paid order and pending service rows stay committed; never pretend
                // that a privileged host operation succeeded or roll back external effects.
                $provisioningPending = true;
                error_log('[orders] provisionnement local en attente pour commande ' . (int) $commande['id'] . ': ' . $e->getMessage());
            }
        }

        $response = [
            'order' => $commande,
            'services' => $servicesCrees,
            'invoice' => $facture,
            'pdf_error' => $pdfError,
            'provisioning_pending' => $provisioningPending,
            'provisioning_mode' => $provisionner->isSystemMode() ? 'system' : 'simulation',
            'message' => $provisioningPending
                ? 'Commande enregistrée; le provisionnement système est en attente de correction.'
                : 'Paiement simulé : commande et services traités selon le mode de provisionnement configuré.',
        ];
        $this->json($response, $provisioningPending ? 202 : 200);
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

    /**
     * Détail facturé d'une commande : une ligne par offre, avec sa périodicité.
     *
     * Le cahier des charges (§4.2) impose « un mois d'hébergement, un mois de boîtes
     * mail, la réservation annuelle du/des noms de domaine » : la facture doit donc
     * distinguer les abonnements mensuels des domaines facturés pour douze mois.
     */
    private function lignesFacture(array $lignes): array
    {
        $offreModel = new Offre();
        $factureModel = new Facture();
        $detail = [];
        foreach ($lignes as $ligne) {
            $offre = $offreModel->find((string) $ligne['offre_id']);
            if (!$offre) {
                continue;
            }
            $qte = max(1, (int) ($ligne['qte'] ?? 1));
            $prix = (float) $ligne['prix_ht'];
            $annuel = ($offre['periode'] ?? 'mensuel') === 'annuel';
            $detail[] = [
                'offre_id' => (string) $offre['id'],
                'description' => $factureModel->descriptionLigne($offre),
                'qte' => $qte,
                'prix_unitaire_ht' => $prix,
                'total_ht' => round($prix * $qte, 2),
                'periode' => $annuel ? 'annuel' : 'mensuel',
                'duree_mois' => $annuel ? 12 : 1,
                'options' => is_array($ligne['options'] ?? null) ? $ligne['options'] : null,
            ];
        }
        return $detail;
    }
}
