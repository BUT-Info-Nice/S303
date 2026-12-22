<?php
/**
 * FacturePdf.php — Génération de factures PDF avec TCPDF
 * Reprend la marque : logotype DM, palette, Inter, colonnes alignées.
 */
class FacturePdf
{
    /** Génère le PDF d'une facture et retourne le chemin. */
    public function generer(array $facture, array $client, array $lignes = []): string
    {
        if (!is_dir(INVOICE_DIR)) {
            mkdir(INVOICE_DIR, 0777, true);
        }

        // Test-only failure injection exercises the order-without-PDF degradation path.
        if (getenv('FACTURE_PDF_FORCE_FAILURE') === '1') {
            throw new RuntimeException('Échec PDF simulé (FACTURE_PDF_FORCE_FAILURE).');
        }
        // Charge TCPDF (fourni par composer ou vendor/). When it is absent,
        // keep PDF delivery available with a small built-in, valid PDF writer.
        try {
            $tcpdf = $this->chargerTcpdf();
        } catch (RuntimeException $error) {
            $path = INVOICE_DIR . '/' . $facture['numero'] . '.pdf';
            if (file_put_contents($path, $this->genererPdfMinimal($facture, $client, $lignes)) === false) {
                throw new RuntimeException('Impossible d’écrire le PDF de la facture.');
            }
            return $path;
        }

        $pdf = new $tcpdf(['orientation' => 'P', 'unit' => 'mm', 'format' => 'A4']);
        $pdf->SetCreator('DataMining');
        $pdf->SetTitle('Facture ' . $facture['numero']);
        $pdf->SetAuthor('Société de Data Mining');
        $pdf->SetMargins(15, 15, 15);
        $pdf->SetAutoPageBreak(true, 20);
        $pdf->AddPage();

        // En-tête : logotype DM + titre
        $pdf->SetFont('helvetica', 'B', 16);
        $pdf->SetTextColor(30, 58, 138); // bleu profond
        $pdf->Cell(0, 8, 'DM  DataMining', 0, 1, 'L');
        $pdf->SetFont('helvetica', '', 9);
        $pdf->SetTextColor(91, 100, 112);
        $pdf->Cell(0, 5, 'Société de Data Mining — Hébergement web', 0, 1, 'L');
        $pdf->Ln(4);

        // Facture n° et statut
        $pdf->SetFont('helvetica', 'B', 12);
        $pdf->SetTextColor(31, 36, 48);
        $pdf->Cell(0, 7, 'FACTURE  N° ' . $facture['numero'], 0, 1, 'L');
        $pdf->SetFont('helvetica', '', 9);
        $pdf->SetTextColor(22, 163, 74);
        $pdf->Cell(0, 5, strtoupper($facture['statut']), 0, 1, 'L');
        $pdf->Ln(4);

        // Colonnes client / émission
        $pdf->SetFont('helvetica', '', 9);
        $pdf->SetTextColor(91, 100, 112);
        $pdf->Cell(95, 5, 'CLIENT', 0, 0, 'L');
        $pdf->Cell(95, 5, 'FACTURE', 0, 1, 'L');
        $pdf->Cell(95, 5, $client['nom'], 0, 0, 'L');
        $pdf->Cell(95, 5, 'Émis le : ' . $facture['date_emission'], 0, 1, 'L');
        $pdf->Cell(95, 5, $client['email'], 0, 0, 'L');
        $pdf->Cell(95, 5, 'Échéance : ' . $facture['echeance'], 0, 1, 'L');
        $pdf->Ln(6);

        // Tableau des lignes
        $pdf->SetFillColor(243, 244, 246);
        $pdf->SetTextColor(31, 36, 48);
        $pdf->SetFont('helvetica', 'B', 9);
        $pdf->Cell(100, 7, 'Service', 1, 0, 'L', true);
        $pdf->Cell(20, 7, 'Qté', 1, 0, 'C', true);
        $pdf->Cell(30, 7, 'PU HT', 1, 0, 'R', true);
        $pdf->Cell(30, 7, 'Total HT', 1, 1, 'R', true);
        $pdf->SetFont('helvetica', '', 9);
        foreach ($lignes as $l) {
            $pdf->Cell(100, 7, $l['description'], 1, 0, 'L');
            $pdf->Cell(20, 7, (string) $l['qte'], 1, 0, 'C');
            $pdf->Cell(30, 7, number_format($l['prix_ht'], 2) . ' €', 1, 0, 'R');
            $pdf->Cell(30, 7, number_format($l['total_ht'], 2) . ' €', 1, 1, 'R');
        }
        $pdf->Ln(4);

        // Totals
        $pdf->SetFont('helvetica', '', 9);
        $pdf->Cell(150, 7, 'Sous-total HT', 1, 0, 'R');
        $pdf->Cell(40, 7, number_format($facture['montant_ht'], 2) . ' €', 1, 1, 'R');
        $pdf->Cell(150, 7, 'TVA 20 %', 1, 0, 'R');
        $pdf->Cell(40, 7, number_format($facture['montant_ttc'] - $facture['montant_ht'], 2) . ' €', 1, 1, 'R');
        $pdf->SetFont('helvetica', 'B', 11);
        $pdf->SetTextColor(30, 58, 138);
        $pdf->Cell(150, 8, 'Total TTC', 1, 0, 'R');
        $pdf->Cell(40, 8, number_format($facture['montant_ttc'], 2) . ' €', 1, 1, 'R');

        $pdf->Ln(8);
        $pdf->SetFont('helvetica', 'I', 8);
        $pdf->SetTextColor(138, 146, 158);
        $pdf->Cell(0, 5, 'Paiement à échéance — rappel 3 → suspension du service.', 0, 1, 'L');

        $path = INVOICE_DIR . '/' . $facture['numero'] . '.pdf';
        $pdf->Output($path, 'F');
        return $path;
    }

    /** Minimal one-page PDF fallback for installations without TCPDF. */
    private function genererPdfMinimal(array $facture, array $client, array $lignes): string
    {
        $rows = [
            'DM DataMining',
            'Societe de Data Mining - Hebergement web',
            'FACTURE N ' . ($facture['numero'] ?? ''),
            'Statut: ' . strtoupper((string) ($facture['statut'] ?? '')),
            'CLIENT',
            (string) ($client['nom'] ?? ''),
            (string) ($client['email'] ?? ''),
            'FACTURE',
            'Emis le: ' . (string) ($facture['date_emission'] ?? ''),
            'Echeance: ' . (string) ($facture['echeance'] ?? ''),
            'Service | Qte | PU HT | Total HT',
        ];
        foreach ($lignes as $line) {
            $rows[] = (string) ($line['description'] ?? 'Service facture') . ' | '
                . (string) ($line['qte'] ?? 1) . ' | '
                . number_format((float) ($line['prix_ht'] ?? 0), 2, '.', '') . ' | '
                . number_format((float) ($line['total_ht'] ?? 0), 2, '.', '');
        }
        $ht = (float) ($facture['montant_ht'] ?? 0);
        $ttc = (float) ($facture['montant_ttc'] ?? 0);
        $rows[] = 'Sous-total HT: ' . number_format($ht, 2, '.', '') . ' EUR';
        $rows[] = 'TVA 20 %: ' . number_format($ttc - $ht, 2, '.', '') . ' EUR';
        $rows[] = 'Total TTC: ' . number_format($ttc, 2, '.', '') . ' EUR';

        $commands = ['BT', '/F1 10 Tf'];
        foreach ($rows as $index => $row) {
            $text = function_exists('iconv') ? iconv('UTF-8', 'Windows-1252//TRANSLIT', $row) : $row;
            if ($text === false) {
                $text = preg_replace('/[^\x20-\x7E]/', '?', $row) ?? '';
            }
            $text = str_replace(["\\", '(', ')'], ["\\\\", "\\(", "\\)"], $text);
            $commands[] = '1 0 0 1 48 ' . (790 - $index * 22) . ' Tm (' . $text . ') Tj';
        }
        $commands[] = 'ET';
        $nl = "\n";
        $stream = implode($nl, $commands) . $nl;
        $objects = [
            '<< /Type /Catalog /Pages 2 0 R >>',
            '<< /Type /Pages /Kids [3 0 R] /Count 1 >>',
            '<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Resources << /Font << /F1 5 0 R >> >> /Contents 4 0 R >>',
            '<< /Length ' . strlen($stream) . ' >>' . $nl . 'stream' . $nl . $stream . 'endstream',
            '<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>',
        ];
        $pdf = '%PDF-1.4' . $nl . '%' . chr(226) . chr(227) . chr(207) . chr(211) . $nl;
        $offsets = [0];
        foreach ($objects as $index => $object) {
            $offsets[] = strlen($pdf);
            $pdf .= ($index + 1) . ' 0 obj' . $nl . $object . $nl . 'endobj' . $nl;
        }
        $xref = strlen($pdf);
        $pdf .= 'xref' . $nl . '0 ' . (count($objects) + 1) . $nl . '0000000000 65535 f ' . $nl;
        foreach (array_slice($offsets, 1) as $offset) {
            $pdf .= sprintf('%010d 00000 n ', $offset) . $nl;
        }
        $pdf .= 'trailer' . $nl . '<< /Size ' . (count($objects) + 1) . ' /Root 1 0 R >>' . $nl
            . 'startxref' . $nl . $xref . $nl . '%%EOF' . $nl;
        return $pdf;
    }

    private function chargerTcpdf(): string
    {
        $candidats = [
            __DIR__ . '/../../vendor/autoload.php',
            __DIR__ . '/../../vendor/tcpdf/tcpdf/tcpdf.php',
        ];
        foreach ($candidats as $c) {
            if (is_file($c)) {
                if (str_ends_with($c, 'autoload.php')) {
                    require_once $c;
                    if (class_exists('TCPDF')) {
                        return 'TCPDF';
                    }
                } else {
                    require_once $c;
                    return 'TCPDF';
                }
            }
        }
        throw new RuntimeException('TCPDF n\'est pas installé. Exécutez : composer require tecnickcom/tcpdf');
    }
}
