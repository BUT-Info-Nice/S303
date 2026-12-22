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
        $this->json(['cart' => (object) $this->panier()]);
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

        $panier = $this->panier();
        $key = $offreId . '_' . json_encode($options);
        if (!isset($panier[$key])) {
            $panier[$key] = [
                'offre_id' => $offreId,
                'qte' => 1,
                'prix_ht' => (float) $offre['prix_ht'],
                'options' => $options,
            ];
        } else {
            $panier[$key]['qte'] += 1;
        }
        $this->sauvegarder($panier);
        $this->json(['cart' => (object) $panier, 'message' => 'Ajouté au panier']);
    }

    public function remove(Request $request, array $params): void
    {
        $this->requireAuth();
        $this->requireCsrf();
        $itemId = (string) $params['id'];
        $panier = $this->panier();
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
