<?php
/**
 * View.php — Rendu de vues (templates simples)
 */
class View
{
    public static function render(string $template, array $data = []): string
    {
        $file = __DIR__ . '/../Views/' . $template . '.php';
        if (!is_file($file)) {
            throw new RuntimeException('Vue introuvable : ' . $template);
        }
        extract($data, EXTR_SKIP);
        ob_start();
        require $file;
        return (string) ob_get_clean();
    }
}
