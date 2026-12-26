<?php
/**
 * CartController.php — Panier (stocké en session)
 */
class CartController extends Controller
{
    private function panier(): array
    {
        Auth::start();
        return $_SESSION['panier'] ?? [];
    }

    private function sauvegarder(array $panier): void
    {
        Auth::start();
        $_SESSION['panier'] = $panier;
    }

    public function get(Request $request, array $params): void
    {
        $this->requireAuth();
        $panier = $this->avecPeriodicite($this->panier());
        $this->sauvegarder($panier);
        $this->json(['cart' => (object) $panier]);
    }

    /**
     * Ajoute la périodicité réelle de chaque offre (celle du catalogue, pas celle
     * de la future facture) aux lignes du panier.
     *
     * Le cahier des charges (§4.2) facture un mois d'hébergement et de boîtes mail,
     * mais la réservation annuelle des noms de domaine : chaque ligne doit donc
     * porter sa propre périodicité. Les paniers ouverts avant cette évolution n'ont
     * pas la clé `periode`; elle est reconstituée depuis le catalogue.
     */
    private function avecPeriodicite(array $panier): array
    {
        $offreModel = new Offre();
        foreach ($panier as $key => $item) {
            if (isset($item['periode'])) {
                continue;
            }
            $offre = $offreModel->find((string) ($item['offre_id'] ?? ''));
            $annuel = ($offre['periode'] ?? 'mensuel') === 'annuel';
            $panier[$key]['periode'] = $annuel ? 'annuel' : 'mensuel';
            $panier[$key]['duree_mois'] = $annuel ? 12 : 1;
        }
        return $panier;
    }

    public function add(Request $request, array $params): void
    {
        $client = $this->requireAuth();
        $this->requireCsrf();
        $offreId = (string) $request->input('offreId');
        $options = $request->input('options', []);

        // Validation : offre existante, options nettoyées
        $offreId = Security::sanitizeDomain($offreId);
        $offre = (new Offre())->find($offreId);
        if (!$offre) {
            $this->error('Offre introuvable.', 404);
        }
        $options = is_array($options) ? array_map('strval', $options) : [];

        $panier = $this->avecPeriodicite($this->panier());
        $key = $offreId . '_' . json_encode($options);
        $annuel = ($offre['periode'] ?? 'mensuel') === 'annuel';
        if (!isset($panier[$key])) {
            $panier[$key] = [
                'offre_id' => $offreId,
                'qte' => 1,
                'prix_ht' => (float) $offre['prix_ht'],
                'periode' => $annuel ? 'annuel' : 'mensuel',
                'duree_mois' => $annuel ? 12 : 1,
                'options' => $options,
            ];
        } else {
            $panier[$key]['qte'] += 1;
            $panier[$key]['periode'] = $annuel ? 'annuel' : 'mensuel';
            $panier[$key]['duree_mois'] = $annuel ? 12 : 1;
        }
        $this->sauvegarder($panier);
        $this->json(['cart' => (object) $panier, 'message' => 'Ajouté au panier']);
    }

    public function remove(Request $request, array $params): void
    {
        $this->requireAuth();
        $this->requireCsrf();
        $itemId = (string) $params['id'];
        $panier = $this->avecPeriodicite($this->panier());
        unset($panier[$itemId]);
        $this->sauvegarder($panier);
        $this->json(['cart' => (object) $panier]);
    }

    public function clear(Request $request, array $params): void
    {
        $this->requireAuth();
        $this->requireCsrf();
        $this->sauvegarder([]);
        $this->json(['cart' => (object) []]);
    }
}
