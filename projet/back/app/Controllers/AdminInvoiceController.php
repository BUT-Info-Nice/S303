<?php
/** Internal billing operations. Every route requires the configured bearer token. */
class AdminInvoiceController extends Controller
{
    private function authorize(Request $request): void
    {
        AdminAccess::require($request);
    }

    private function audit(string $action, int $invoiceId, array $details = []): void
    {
        $query = Database::instance()->prepare('INSERT INTO admin_audit_log (actor, action, entity, entity_id, details) VALUES (?, ?, ?, ?, ?)');
        $query->execute([getenv('FACTURE_ADMIN_ACTOR') ?: 'admin-token', $action, 'invoice', (string) $invoiceId,
            json_encode($details, JSON_UNESCAPED_UNICODE | JSON_THROW_ON_ERROR)]);
    }

    public function index(Request $request, array $params): void
    {
        $this->authorize($request);
        $rows = Database::instance()->query(
            'SELECT f.*, c.nom AS client_nom, c.email AS client_email FROM factures f JOIN clients c ON c.id=f.client_id ORDER BY f.date_emission DESC, f.id DESC'
        )->fetchAll();
        $this->json(['invoices' => $rows]);
    }

    /** Stream a generated invoice PDF to an authenticated administrator. */
    public function pdf(Request $request, array $params): void
    {
        $this->authorize($request);
        $id = (int) ($params['id'] ?? 0);
        $invoice = (new Facture())->find($id);
        if (!$invoice) {
            $this->error('Facture introuvable.', 404);
        }
        $client = (new Client())->find((int) $invoice['client_id']);
        if (!$client) {
            $this->error('Client introuvable.', 404);
        }
        $pdfPath = (string) ($invoice['pdf_path'] ?? '');
        if ($pdfPath === '' || !is_file($pdfPath)) {
            $factureModel = new Facture();
            $pdfPath = (new FacturePdf())->generer($invoice, $client, $factureModel->lignesPourPdf($invoice));
            (new Facture())->update($id, ['pdf_path' => $pdfPath]);
        }
        $realDir = realpath(INVOICE_DIR);
        $realFile = realpath($pdfPath);
        if ($realDir === false || $realFile === false || !str_starts_with($realFile, $realDir . DIRECTORY_SEPARATOR)) {
            $this->error('Fichier PDF non autorisé.', 403);
        }
        $filename = preg_replace('/[^A-Za-z0-9._-]/', '_', (string) $invoice['numero']) . '.pdf';
        header('Content-Type: application/pdf');
        header('Content-Disposition: inline; filename="' . $filename . '"');
        header('X-Content-Type-Options: nosniff');
        readfile($realFile);
        exit;
    }

    public function remind(Request $request, array $params): void
    {
        $this->authorize($request);
        $id = (int) ($params['id'] ?? 0);
        $db = Database::instance();
        $db->beginTransaction();
        try {
            $query = $db->prepare('SELECT f.*, c.email AS client_email FROM factures f JOIN clients c ON c.id=f.client_id WHERE f.id=? FOR UPDATE');
            $query->execute([$id]);
            $invoice = $query->fetch();
            if (!$invoice) {
                $db->rollBack();
                $this->error('Facture introuvable.', 404);
            }
            if ($invoice['statut'] === 'payee') {
                $db->rollBack();
                $this->error('Une facture payée ne peut pas être relancée.', 409);
            }
            $count = (int) $invoice['rappel_count'];
            if ($count >= 3) {
                $db->rollBack();
                $this->error('Les trois relances ont déjà été effectuées.', 409);
            }
            $count++;
            $update = $db->prepare('UPDATE factures SET rappel_count=? WHERE id=?');
            $update->execute([$count, $id]);
            $suspended = 0;
            if ($count === 3) {
                // Troisième relance : suspension réelle. Le système est traité
                // AVANT l'écriture en base ; si le helper refuse, l'exception
                // annule la relance entière plutôt que de tracer une suspension
                // qui n'a pas eu lieu (le site resterait servi).
                $services = $db->prepare("SELECT id, client_id, ressource FROM services WHERE client_id=? AND statut='actif'");
                $services->execute([(int) $invoice['client_id']]);
                $actifs = $services->fetchAll();
                foreach ($actifs as $service) {
                    ServiceState::apply($service, 'suspendu');
                }
                $suspend = $db->prepare("UPDATE services SET statut='suspendu' WHERE client_id=? AND statut='actif'");
                $suspend->execute([(int) $invoice['client_id']]);
                $suspended = $suspend->rowCount();
            }
            (new FactureNotification())->record([
                'type' => 'invoice_reminder', 'invoice_id' => $id,
                'recipient' => $invoice['client_email'], 'reminder_number' => $count,
                'service_suspension_count' => $suspended,
            ]);
            $this->audit('invoice_reminded', $id, ['reminder_number' => $count, 'services_suspended' => $suspended]);
            $db->commit();
            $this->json(['invoice_id' => $id, 'rappel_count' => $count,
                'services_suspended' => $suspended, 'notification' => 'recorded']);
        } catch (Throwable $error) {
            if ($db->inTransaction()) $db->rollBack();
            throw $error;
        }
    }

    public function updateStatus(Request $request, array $params): void
    {
        $this->authorize($request);
        $id = (int) ($params['id'] ?? 0);
        $status = (string) $request->input('statut', '');
        if (!in_array($status, ['payee', 'impayee', 'en_attente'], true)) {
            $this->error('Statut de facture invalide.', 422);
        }
        $invoice = (new Facture())->find($id);
        if (!$invoice) $this->error('Facture introuvable.', 404);
        $oldPdf = (string) ($invoice['pdf_path'] ?? '');
        (new Facture())->update($id, ['statut' => $status, 'pdf_path' => null]);
        $directory = realpath(INVOICE_DIR);
        $file = $oldPdf !== '' ? realpath($oldPdf) : false;
        if ($file !== false && $directory !== false && str_starts_with($file, $directory . DIRECTORY_SEPARATOR)) {
            @unlink($file);
        }
        $this->audit('invoice_status_changed', $id, ['from' => $invoice['statut'], 'to' => $status]);
        (new FactureNotification())->record([
            'type' => 'invoice_status_changed', 'invoice_id' => $id,
            'from' => $invoice['statut'], 'to' => $status,
        ]);
        $this->json(['invoice' => (new Facture())->find($id), 'pdf_regeneration_required' => true]);
    }

    public function credit(Request $request, array $params): void
    {
        $this->authorize($request);
        $id = (int) ($params['id'] ?? 0);
        $invoice = (new Facture())->find($id);
        if (!$invoice) $this->error('Facture introuvable.', 404);
        $amountTtc = round((float) $request->input('montant_ttc', $invoice['montant_ttc']), 2);
        $reason = trim((string) $request->input('motif', ''));
        if ($amountTtc <= 0 || $amountTtc > (float) $invoice['montant_ttc'] || $reason === '' || strlen($reason) > 500) {
            $this->error('Montant ou motif d’avoir invalide.', 422);
        }
        $model = new Avoir();
        $creditId = $model->create([
            'facture_id' => $id,
            'numero' => $model->nextNumero(),
            'montant_ht' => round($amountTtc / (1 + TVA_RATE / 100), 2),
            'montant_ttc' => $amountTtc,
            'motif' => $reason,
        ]);
        $credit = $model->find($creditId);
        $this->audit('credit_note_issued', $id, ['credit_id' => $creditId, 'number' => $credit['numero'], 'amount_ttc' => $credit['montant_ttc']]);
        (new FactureNotification())->record([
            'type' => 'credit_note_issued', 'invoice_id' => $id, 'credit_id' => $creditId,
            'recipient' => null, 'number' => $credit['numero'],
        ]);
        $this->json(['credit' => $credit], 201);
    }
}
