<?php
/**
 * ServiceController.php — Services, domaines, vérification
 */
class ServiceController extends Controller
{
    public function index(Request $request, array $params): void
    {
        $client = $this->requireAuth();
        $services = (new Service())->byClient($client['id']);
        $domaines = (new Domaine())->byClient($client['id']);
        $this->json(['services' => $services, 'domains' => $domaines]);
    }

    public function domains(Request $request, array $params): void
    {
        $client = $this->requireAuth();
        $this->json(['domains' => (new Domaine())->byClient($client['id'])]);
    }

    public function checkDomain(Request $request, array $params): void
    {
        $raw = $request->input('name') ?? $params['name'] ?? '';
        if (!is_string($raw)) {
            $this->error('Nom de domaine invalide.', 400);
        }
        $raw = strtolower(trim($raw));
        if ($raw === '' || !preg_match('/^[a-z0-9.-]+$/D', $raw)) {
            $this->error('Nom de domaine invalide.', 400);
        }
        $name = Security::sanitizeDomain($raw);
        if (substr_count($name, '.') > 1) {
            $this->error('Nom de domaine invalide.', 400);
        }
        // découpe nom + extension
        $parts = explode('.', $name);
        $nom = $parts[0] ?? $name;
        $ext = strtolower($parts[1] ?? 'fr');
        if (!Security::isValidExtension($ext)) {
            $this->error('Extension de domaine invalide.', 400);
        }
        $result = (new Domaine())->check($nom, $ext);
        $offre = (new Offre())->find('domaine');
        if (!$offre || (int) $offre['actif'] !== 1) {
            $this->error('Le tarif des noms de domaine est indisponible.', 503);
        }
        $result['price'] = (float) $offre['prix_ht'];
        $result['period'] = $offre['periode'] === 'annuel' ? 'an' : 'mensuel';
        $this->json($result);
    }
}
