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

        // Les consommations ne sont jamais estimées : une valeur absente reste inconnue.
        $espaceUtilise = 0;
        $espaceTotal = 0;
        $espaceAllocations = 0;
        $espaceMesures = 0;
        $courrielsUtilises = 0;
        $courrielsTotal = 0;
        $courrielsAllocations = 0;
        $courrielsMesures = 0;
        $facturesImpayees = 0;

        foreach ($services as $s) {
            $res = json_decode($s['ressource'] ?? '{}', true);
            if (!is_array($res)) {
                continue;
            }
            if (isset($res['espace_mo']) && is_numeric($res['espace_mo'])) {
                $espaceTotal += (float) $res['espace_mo'];
                $espaceAllocations++;
                if (isset($res['espace_utilise_mo']) && is_numeric($res['espace_utilise_mo'])) {
                    $espaceUtilise += (float) $res['espace_utilise_mo'];
                    $espaceMesures++;
                }
            }
            if (isset($res['courriels']) && is_numeric($res['courriels'])) {
                $courrielsTotal += (int) $res['courriels'];
                $courrielsAllocations++;
                if (isset($res['courriels_utilises']) && is_numeric($res['courriels_utilises'])) {
                    $courrielsUtilises += (int) $res['courriels_utilises'];
                    $courrielsMesures++;
                }
            }
        }
        foreach ($factures as $f) {
            if ($f['statut'] === 'impayee') {
                $facturesImpayees++;
            }
        }

        $espaceUtilise = $espaceAllocations === 0 || $espaceMesures === $espaceAllocations
            ? $espaceUtilise
            : null;
        $courrielsUtilises = $courrielsAllocations === 0 || $courrielsMesures === $courrielsAllocations
            ? $courrielsUtilises
            : null;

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
