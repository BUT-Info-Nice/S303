<?php
/**
 * DashboardController.php — Espace client (synthèse)
 */
class DashboardController extends Controller
{
    public function get(Request $request, array $params): void
    {
        $client = $this->requireAuth();
        $services = (new Service())->byClient($client['id']);
        $factures = (new Facture())->byClient($client['id']);

        // Calcule les stats de quota (simulation basée sur les services)
        $espaceUtilise = 0;
        $espaceTotal = 0;
        $courrielsUtilises = 0;
        $courrielsTotal = 0;
        $facturesImpayees = 0;

        foreach ($services as $s) {
            $res = json_decode($s['ressource'] ?? '{}', true);
            if (isset($res['espace_mo'])) {
                $espaceTotal += $res['espace_mo'];
                $espaceUtilise += (int) floor($res['espace_mo'] * 0.12); // simulation 12 %
            }
            if (isset($res['courriels'])) {
                $courrielsTotal += $res['courriels'];
                $courrielsUtilises += (int) floor($res['courriels'] * 0.43); // simulation 43 %
            }
        }
        foreach ($factures as $f) {
            if ($f['statut'] === 'impayee') {
                $facturesImpayees++;
            }
        }

        $this->json([
            'client' => $this->sanitize($client),
            'stats' => [
                'espace_utilise' => $espaceUtilise,
                'espace_total' => $espaceTotal,
                'courriels_utilises' => $courrielsUtilises,
                'courriels_total' => $courrielsTotal,
                'factures_impayees' => $facturesImpayees,
            ],
            'services' => $services,
            'invoices' => $factures,
        ]);
    }

    private function sanitize(array $client): array
    {
        unset($client['mot_de_passe']);
        return $client;
    }
}
