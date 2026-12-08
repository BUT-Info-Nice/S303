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
        $raw = (string) ($request->input('name') ?? $params['name'] ?? '');
        // Nettoie et valide l'entrée (défense injection/path traversal)
        $name = Security::sanitizeDomain($raw);
        // découpe nom + extension
        $parts = explode('.', $name);
        $nom = $parts[0] ?? $name;
        $ext = strtolower($parts[1] ?? 'fr');
        if (!Security::isValidExtension($ext)) {
            $this->error('Extension de domaine invalide.', 400);
        }
        $result = (new Domaine())->check($nom, $ext);
        $this->json($result);
    }
}
