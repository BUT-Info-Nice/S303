<?php
/**
 * Auth.php — Authentification par session
 */
class Auth
{
    public static function start(): void
    {
        if (session_status() === PHP_SESSION_NONE) {
            $secure = (!empty($_SERVER['HTTPS']) && strtolower((string) $_SERVER['HTTPS']) !== 'off')
                || (int) ($_SERVER['SERVER_PORT'] ?? 0) === 443;

            session_set_cookie_params([
                'lifetime' => 0,
                'path' => '/',
                'secure' => $secure,
                'httponly' => true,
                'samesite' => 'Lax',
            ]);
            ini_set('session.use_strict_mode', '1');
            session_start();
        }
    }

    public static function client(): ?array
    {
        self::start();
        $sessionClient = $_SESSION['client'] ?? null;
        if (!is_array($sessionClient) || empty($sessionClient['id'])) {
            return null;
        }
        try {
            $query = Database::instance()->prepare('SELECT * FROM clients WHERE id = ? AND est_actif = 1');
            $query->execute([(int) $sessionClient['id']]);
            $client = $query->fetch(PDO::FETCH_ASSOC);
            if (!$client) {
                unset($_SESSION['client']);
                return null;
            }
            unset($client['mot_de_passe']);
            $_SESSION['client'] = $client;
            return $client;
        } catch (Throwable $error) {
            // Fail closed if account status cannot be verified against the source of truth.
            error_log('[auth] impossible de vérifier le statut du compte : ' . $error->getMessage());
            unset($_SESSION['client']);
            return null;
        }
    }

    public static function login(array $client): void
    {
        self::start();
        $_SESSION['client'] = $client;
    }

    public static function logout(): void
    {
        self::start();
        unset($_SESSION['client']);
        session_destroy();
    }

    public static function check(): bool
    {
        return self::client() !== null;
    }
}
