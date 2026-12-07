<?php
/**
 * Response.php — Construction de réponses JSON / HTML
 */
class Response
{
    public static function json($data, int $status = 200): void
    {
        http_response_code($status);
        header('Content-Type: application/json; charset=utf-8');
        echo json_encode($data, JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES);
        exit;
    }

    public static function error(string $message, int $status = 400, $extra = null): void
    {
        $payload = ['error' => $message];
        if ($extra !== null) {
            $payload = array_merge($payload, $extra);
        }
        self::json($payload, $status);
    }

    public static function redirect(string $url): void
    {
        header('Location: ' . $url);
        exit;
    }
}
