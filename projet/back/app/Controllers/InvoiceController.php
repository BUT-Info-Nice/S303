<?php
/**
 * InvoiceController.php — Factures + PDF
 */
class InvoiceController extends Controller
{
    public function index(Request $request, array $params): void
    {
        $client = $this->requireAuth();
        $this->json(['invoices' => (new Facture())->byClient($client['id'])]);
    }

    public function show(Request $request, array $params): void
    {
        $client = $this->requireAuth();
        $id = (int) ($params['id'] ?? 0);
        $facture = (new Facture())->find($id);
        if (!$facture || $facture['client_id'] != $client['id']) {
            $this->error('Facture introuvable.', 404);
        }
        $this->json(['invoice' => $facture]);
    }

    public function pdf(Request $request, array $params): void
    {
        $client = $this->requireAuth();
        $id = (int) ($params['id'] ?? 0);
        $facture = (new Facture())->find($id);
        if (!$facture || $facture['client_id'] != $client['id']) {
            $this->error('Facture introuvable.', 404);
        }
        $clientModel = new Client();
        $clientData = $clientModel->find($facture['client_id']);

        // Si le PDF n'existe pas encore, on le génère
        if (!$facture['pdf_path'] || !is_file($facture['pdf_path'])) {
            $pdf = (new FacturePdf())->generer($facture, $clientData, [
                ['description' => 'Service facturé', 'qte' => 1, 'prix_ht' => (float) $facture['montant_ht'], 'total_ht' => (float) $facture['montant_ht']],
            ]);
            (new Facture())->update($facture['id'], ['pdf_path' => $pdf]);
            $facture['pdf_path'] = $pdf;
        }

        // Protection path traversal : le fichier doit rester dans INVOICE_DIR
        $realDir = realpath(INVOICE_DIR);
        $realFile = realpath($facture['pdf_path']);
        if ($realFile === false || $realDir === false || !str_starts_with($realFile, $realDir . DIRECTORY_SEPARATOR)) {
            $this->error('Fichier non autorisé.', 403);
        }

        header('Content-Type: application/pdf');
        header('Content-Disposition: inline; filename="' . $facture['numero'] . '.pdf"');
        readfile($facture['pdf_path']);
        exit;
    }
}
