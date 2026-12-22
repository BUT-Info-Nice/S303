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
     * Limiteur de brute-force partagé entre toutes les sessions.
     *
     * Le compteur est conservé hors de la session, dans le stockage privé du
     * back-end. Un verrou fichier rend la lecture/incrémentation atomique entre
     * les processus du serveur web. La clé est hachée pour ne jamais écrire
     * l'adresse e-mail (ou toute autre donnée sensible) dans un nom de fichier.
     */
    public static function rateLimit(string $key, int $max = 5, int $window = 600): bool
    {
        $file = self::rateLimitFile($key);
        $handle = fopen($file, 'c+');
        if ($handle === false) {
            throw new RuntimeException('Impossible d’ouvrir le compteur de limitation.');
        }

        $locked = false;
        try {
            if (!flock($handle, LOCK_EX)) {
                throw new RuntimeException('Impossible de verrouiller le compteur de limitation.');
            }
            $locked = true;

            $now = time();
            $raw = stream_get_contents($handle);
            $attempts = is_string($raw) ? json_decode($raw, true) : null;
            if (!is_array($attempts)
                || !isset($attempts['count'], $attempts['start'])
                || !is_int($attempts['count'])
                || !is_int($attempts['start'])
                || $now - $attempts['start'] >= $window
            ) {
                $attempts = ['count' => 0, 'start' => $now];
            }

            $attempts['count']++;
            $payload = json_encode($attempts, JSON_THROW_ON_ERROR);
            rewind($handle);
            if (!ftruncate($handle, 0) || fwrite($handle, $payload) !== strlen($payload) || !fflush($handle)) {
                throw new RuntimeException('Impossible d’enregistrer le compteur de limitation.');
            }

            return $attempts['count'] <= $max;
        } finally {
            if ($locked) {
                flock($handle, LOCK_UN);
            }
            fclose($handle);
        }
    }

    /** Réinitialise le compteur de brute-force (après succès). */
    public static function resetRateLimit(string $key): void
    {
        $file = self::rateLimitFile($key);
        $handle = fopen($file, 'c+');
        if ($handle === false) {
            throw new RuntimeException('Impossible d’ouvrir le compteur de limitation.');
        }

        $locked = false;
        try {
            if (!flock($handle, LOCK_EX)) {
                throw new RuntimeException('Impossible de verrouiller le compteur de limitation.');
            }
            $locked = true;

            // Le fichier n'est pas supprimé : d'autres processus peuvent déjà
            // attendre son verrou et doivent réinitialiser le même compteur.
            $payload = json_encode(['count' => 0, 'start' => time()], JSON_THROW_ON_ERROR);
            rewind($handle);
            if (!ftruncate($handle, 0) || fwrite($handle, $payload) !== strlen($payload) || !fflush($handle)) {
                throw new RuntimeException('Impossible de réinitialiser le compteur de limitation.');
            }
        } finally {
            if ($locked) {
                flock($handle, LOCK_UN);
            }
            fclose($handle);
        }
    }

    /** Retourne le chemin privé du compteur pour une clé donnée. */
    private static function rateLimitFile(string $key): string
    {
        $directory = getenv('RATE_LIMIT_DIR') ?: __DIR__ . '/../../storage/rate-limits';
        if (!is_dir($directory) && !mkdir($directory, 0770, true) && !is_dir($directory)) {
            throw new RuntimeException('Impossible de créer le stockage de limitation.');
        }

        return $directory . '/' . hash('sha256', strtolower(trim($key))) . '.json';
    }
}
