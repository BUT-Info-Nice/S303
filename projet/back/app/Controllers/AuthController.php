<?php
/**
 * AuthController.php — Authentification
 */
class AuthController extends Controller
{
    public function register(Request $request, array $params): void
    {
        $this->requireCsrf();
        $name = trim((string) $request->input('nom', ''));
        $email = strtolower(trim((string) $request->input('email', '')));
        $password = (string) $request->input('password', '');
        $telephone = trim((string) $request->input('telephone', ''));
        $nameLength = preg_match_all('/./us', $name);

        if ($name === '' || $nameLength === false || $nameLength > 120 || !Security::noCrlf($name)
            || !Security::isValidEmail($email) || !Security::isStrongPassword($password)
            || strlen($telephone) > 30 || !Security::noCrlf($telephone)) {
            $this->error('Informations d’inscription invalides. Vérifiez votre nom, votre courriel et la politique du mot de passe.', 422);
        }

        $clientModel = new Client();
        if ($clientModel->findByEmail($email)) {
            $this->error('Cette adresse courriel est déjà utilisée.', 409);
        }

        try {
            $clientId = $clientModel->create([
                'nom' => $name,
                'email' => $email,
                'mot_de_passe' => password_hash($password, PASSWORD_DEFAULT),
                'telephone' => $telephone !== '' ? $telephone : null,
            ]);
        } catch (PDOException $error) {
            // UNIQUE(email) also protects simultaneous registration attempts.
            if ((string) $error->getCode() === '23000') {
                $this->error('Cette adresse courriel est déjà utilisée.', 409);
            }
            throw $error;
        }

        $client = $clientModel->find($clientId);
        if (!$client) {
            $this->error('Création du compte impossible.', 500);
        }
        session_regenerate_id(true);
        Auth::login($client);
        $this->json(['client' => $this->sanitize($client), 'message' => 'Compte créé et connexion réussie'], 201);
    }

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
