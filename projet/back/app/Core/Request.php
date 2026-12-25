<?php
/**
 * Request.php — Encapsulation de la requête HTTP
 */
class Request
{
    public string $method;
    public string $uri;
    public array $query;
    public array $body;
    public array $headers;

    public function __construct()
    {
        $this->method = strtoupper($_SERVER['REQUEST_METHOD'] ?? 'GET');
        $uri = parse_url($_SERVER['REQUEST_URI'] ?? '/', PHP_URL_PATH) ?? '/';
        $uri = rtrim($uri, '/') ?: '/';

        // Apache conserve souvent l'URI publique originale dans REQUEST_URI après
        // une réécriture interne (.htaccess) vers /api/pages/{page}. Normaliser
        // ces routes ici évite que le routeur reçoive /offres ou / au lieu de
        // /pages/offres ou /pages/home.
        if ($uri === '/api' || str_starts_with($uri, '/api/')) {
            $uri = substr($uri, strlen('/api')) ?: '/';
        } else {
            $publicPages = [
                '/' => '/pages/home',
                '/offres' => '/pages/offres',
                '/serveurs' => '/pages/serveurs',
                '/domaines' => '/pages/domaines',
                '/docs' => '/pages/docs',
                '/contact' => '/pages/contact',
                '/espace-client' => '/pages/login',
                '/espace-client/tableau-de-bord' => '/pages/dashboard',
                '/espace-client/commande' => '/pages/checkout',
                '/inscription' => '/pages/register',
                '/admin' => '/pages/admin',
                '/admin/factures' => '/pages/admin-factures',
            ];
            $uri = $publicPages[$uri] ?? $uri;
        }
        $this->uri = rtrim($uri, '/') ?: '/';
        $this->query = $_GET;
        // getallheaders() n'est pas disponible dans tous les contextes CLI.
        $this->headers = function_exists('getallheaders') ? (getallheaders() ?: []) : [];
        $this->body = $this->parseBody();
    }

    private function parseBody(): array
    {
        $contentType = $_SERVER['CONTENT_TYPE'] ?? '';
        if ($this->method === 'POST' || $this->method === 'PUT' || $this->method === 'PATCH') {
            if (str_contains($contentType, 'application/json')) {
                $raw = file_get_contents('php://input');
                $data = json_decode($raw, true);
                return is_array($data) ? $data : [];
            }
            return $_POST;
        }
        return [];
    }

    public function input(string $key, $default = null)
    {
        return $this->body[$key] ?? $this->query[$key] ?? $default;
    }

    public function isJson(): bool
    {
        return str_contains($this->headers['Accept'] ?? '', 'application/json');
    }
}
