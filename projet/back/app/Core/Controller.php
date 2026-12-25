<?php
/**
 * Controller.php — Classe de base des contrôleurs
 */
abstract class Controller
{
    protected Request $request;

    public function __construct()
    {
        $this->request = new Request();
    }

    protected function json($data, int $status = 200): void
    {
        Response::json($data, $status);
    }

    protected function error(string $message, int $status = 400, $extra = null): void
    {
        Response::error($message, $status, $extra);
    }

    /**
     * Vérifie le token CSRF pour toute action modifiant l'état (POST/PUT/DELETE).
     * Défense contre les attaques CSRF.
     */
    protected function requireCsrf(): void
    {
        $headers = array_change_key_case($this->request->headers, CASE_LOWER);
        $token = $this->request->input('_csrf')
            ?? $headers['x-csrf-token'] ?? null;
        if (!Security::csrfOk($token)) {
            $this->error('Token CSRF invalide ou manquant.', 403);
        }
    }

    /** Vérifie que le client est authentifié, sinon 401. */
    protected function requireAuth(): array
    {
        $client = Auth::client();
        if (!$client) {
            $this->error('Non autorisé. Veuillez vous connecter.', 401);
        }
        return $client;
    }
}
