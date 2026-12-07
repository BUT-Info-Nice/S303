<?php
/**
 * Auth.php — Authentification par session
 */
class Auth
{
    public static function start(): void
    {
        if (session_status() === PHP_SESSION_NONE) {
            session_start();
        }
    }

    public static function client(): ?array
    {
        self::start();
        return $_SESSION['client'] ?? null;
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
