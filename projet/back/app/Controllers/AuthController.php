<?php
/**
 * AuthController.php — Authentification
 */
class AuthController extends Controller
{
    public function login(Request $request, array $params): void
    {
        // CSRF obligatoire pour la connexion
        $this->requireCsrf();

        $email = (string) $request->input('email', '');
        $password = (string) $request->input('password', '');

        // Validation de l'entrée
        if (!Security::isValidEmail($email) || $password === '') {
            $this->error('Identifiants invalides.', 401);
        }

        // Limite de brute-force (5 tentatives par e-mail)
        if (!Security::rateLimit('login:' . $email, 5)) {
            $this->error('Trop de tentatives de connexion. Réessayez plus tard.', 429);
        }

        $clientModel = new Client();
        $client = $clientModel->findByEmail($email);

        if (!$client || empty($client['est_actif']) || !$clientModel->verifyPassword($client, $password)) {
            $this->error('Identifiants invalides.', 401);
        }

        // Régénère l'ID de session (défense fixation de session)
        session_regenerate_id(true);
        Security::resetRateLimit('login:' . $email);

        Auth::login($client);
        $this->json(['client' => $this->sanitize($client), 'message' => 'Connexion réussie']);
    }

    public function me(Request $request, array $params): void
    {
        $client = Auth::client();
        if (!$client) {
            $this->error('Non connecté.', 401);
        }
        $this->json(['client' => $this->sanitize($client)]);
    }

    public function logout(Request $request, array $params): void
    {
        $this->requireCsrf();
        Auth::logout();
        $this->json(['message' => 'Déconnexion effectuée']);
    }

    private function sanitize(array $client): array
    {
        unset($client['mot_de_passe']);
        return $client;
    }
}
