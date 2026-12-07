<?php
/**
 * OfferController.php — Catalogue d'offres
 */
class OfferController extends Controller
{
    public function index(Request $request, array $params): void
    {
        $offres = (new Offre())->allActifs();
        $this->json(['offers' => $offres]);
    }

    public function show(Request $request, array $params): void
    {
        $id = $params['id'] ?? null;
        $offre = (new Offre())->find($id);
        if (!$offre) {
            $this->error('Offre introuvable.', 404);
        }
        $this->json(['offer' => $offre]);
    }
}
