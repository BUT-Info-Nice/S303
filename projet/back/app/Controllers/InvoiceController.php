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

    public function send(Request $request, array $params): void
    {
        $client = $this->requireAuth();
        $id = (int) ($params['id'] ?? 0);
        $invoice = (new Facture())->find($id);
        if (!$invoice || (int) $invoice['client_id'] !== (int) $client['id']) {
            $this->error('Facture introuvable.', 404);
        }
        $email = (string) ($client['email'] ?? '');
        if (!filter_var($email, FILTER_VALIDATE_EMAIL)) {
            $this->error('Adresse courriel de facturation invalide.', 422);
        }
        $pdfPath = (string) ($invoice['pdf_path'] ?? '');
        if ($pdfPath === '' || !is_file($pdfPath)) {
            $pdfPath = (new FacturePdf())->generer($invoice, $client, [
                ['description' => 'Facture ' . $invoice['numero'], 'qte' => 1,
                 'prix_ht' => (float) $invoice['montant_ht'], 'total_ht' => (float) $invoice['montant_ht']],
            ]);
            (new Facture())->update($id, ['pdf_path' => $pdfPath]);
        }
        $event = (new FactureNotification())->record([
            'type' => 'invoice_delivery_requested', 'invoice_id' => $id,
            'recipient' => $email, 'pdf_path' => $pdfPath,
            'delivery' => 'notification_recorded',
        ]);
        $this->json(['notification' => ['status' => 'recorded', 'recipient' => $email,
            'event_id' => $event['event_id'], 'pdf_path' => $pdfPath]], 201);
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
