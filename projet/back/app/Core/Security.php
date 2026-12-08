<?php
/**
 * Security.php — Couche de cybersécurité (PHP maison, sans framework)
 * Couvre : CSRF, échappement XSS, redirections ouvertes, validation des entrées,
 * injection de commandes, injection d'en-têtes, limiteur de brute-force, tokens.
 */
class Security
{
    /** Token CSRF associé à la session courante. */
    public static function csrfToken(): string
    {
        Auth::start();
        if (empty($_SESSION['csrf_token'])) {
            $_SESSION['csrf_token'] = bin2hex(random_bytes(32));
        }
        return $_SESSION['csrf_token'];
    }

    /** Vérifie un token CSRF fourni (compare en temps constant). */
    public static function csrfOk(?string $token): bool
    {
        Auth::start();
        $expected = $_SESSION['csrf_token'] ?? null;
        if (!$expected || !is_string($token) || $token === '') {
            return false;
        }
        return hash_equals($expected, $token);
    }

    /** Champ caché CSRF pour les formulaires. */
    public static function csrfField(): string
    {
        return '<input type="hidden" name="_csrf" value="' . self::escape(self::csrfToken()) . '">';
    }

    /** Échappement HTML (défense XSS). */
    public static function escape(string $value): string
    {
        return htmlspecialchars($value, ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8');
    }

    /** Échappement pour attributs. */
    public static function escapeAttr(string $value): string
    {
        return htmlspecialchars($value, ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8');
    }

    /**
     * Vérifie qu'une redirection est sécurisée (chemins relatifs uniquement).
     * Bloque les redirections ouvertes (//evil.com, http://, \\, etc.).
     */
    public static function isSafeRedirect(string $url): bool
    {
        if ($url === '') {
            return false;
        }
        // pas de schéma, pas de protocol-relative, pas de backslash
        if (preg_match('#^[a-z][a-z0-9+.-]*:#i', $url)) {
            return false;
        }
        if (str_starts_with($url, '//') || str_starts_with($url, '\\\\')) {
            return false;
        }
        if (str_contains($url, '\\')) {
            return false;
        }
        // doit être un chemin relatif sur le même host
        return str_starts_with($url, '/') && !str_starts_with($url, '//');
    }

    /** Redirige en sécurisant la destination (pas de redirection ouverte). */
    public static function safeRedirect(string $default, string $requested): string
    {
        return self::isSafeRedirect($requested) ? $requested : $default;
    }

    /** Cast entier strict (type juggling / injection d'entiers). */
    public static function toInt($value): int
    {
        if (!is_scalar($value) && $value !== null) {
            return 0;
        }

        $value = trim((string) $value);
        // Seuls un signe éventuel, des chiffres puis d'éventuelles lettres
        // sont tolérés. Toute ponctuation ou espace rend la valeur invalide.
        if (!preg_match('/^([+-]?\d+)[a-z]*$/i', $value, $matches)) {
            return 0;
        }

        return (int) $matches[1];
    }

    /** Validate un e-mail (RFC simplifié). */
    public static function isValidEmail(string $email): bool
    {
        return (bool) filter_var($email, FILTER_VALIDATE_EMAIL) && strlen($email) <= 160;
    }

    /**
     * Ssanitize un nom de domaine : autorise [a-z0-9-] et ., longueur valide.
     * Défense contre l'injection de commandes / path traversal dans les noms.
     */
    public static function sanitizeDomain(string $name): string
    {
        $name = strtolower(trim($name));
        // Coupe avant tout séparateur de commande ou espace, puis retire les
        // caractères non autorisés restants (par exemple « ! »).
        $name = preg_replace('/[\s;&|`$<>\\\\].*$/', '', $name);
        $name = preg_replace('/[^a-z0-9.-]/', '', $name);
        return $name;
    }

    /** Valide une extension de domaine. */
    public static function isValidExtension(string $ext): bool
    {
        return (bool) preg_match('/^[a-z]{2,6}$/i', $ext);
    }

    /**
     * Protège contre l'injection d'en-têtes (CRLF).
     * Rejette toute valeur contenant CR/LF.
     */
    public static function noCrlf(string $value): bool
    {
        return !preg_match("/[\r\n]/", $value);
    }

    /**
     * Défense contre l'injection de commandes : rejette les métacaracères shell.
     * À appliquer sur toute donnée qui pourrait atteindre une exécution shell.
     */
    public static function isShellSafe(string $value): bool
    {
        return !preg_match("/[;&|`$\\\\<>!\n\r]/", $value);
    }

    /** Génère un token aléatoire (CSRF, reset de session, etc.). */
    public static function randomToken(int $bytes = 32): string
    {
        return bin2hex(random_bytes($bytes));
    }

    /** Politique de mot de passe (min 8, majuscule, minuscule, chiffre). */
    public static function isStrongPassword(string $password): bool
    {
        return strlen($password) >= 8
            && (bool) preg_match('/[A-Z]/', $password)
            && (bool) preg_match('/[a-z]/', $password)
            && (bool) preg_match('/[0-9]/', $password);
    }

    /**
     * Limiteur de brute-force : bloque un identifiant après N tentatives.
     * Stocké en session (sur un serveur réel : Redis / base partagée).
     */
    public static function rateLimit(string $key, int $max = 5, int $window = 600): bool
    {
        Auth::start();
        $now = time();
        $attempts = $_SESSION['ratelimit'][$key] ?? ['count' => 0, 'start' => $now];
        if ($now - $attempts['start'] > $window) {
            $attempts = ['count' => 0, 'start' => $now];
        }
        $attempts['count']++;
        $_SESSION['ratelimit'][$key] = $attempts;
        return $attempts['count'] <= $max;
    }

    /** Réinitialise le compteur de brute-force (après succès). */
    public static function resetRateLimit(string $key): void
    {
        Auth::start();
        unset($_SESSION['ratelimit'][$key]);
    }
}
