<?php
/**
 * PageController.php — Routes web MVC and server-side template rendering.
 * Public and client-facing HTML is rendered from back/app/Views, not served as static UI.
 */
class PageController extends Controller
{
    /** @var array<string, array{view:string,title:string}> */
    private const PAGES = [
        'home' => ['view' => 'home', 'title' => 'DataMining — Hébergement web, serveurs dédiés & noms de domaine'],
        'offres' => ['view' => 'offres', 'title' => 'Offres — DataMining'],
        'serveurs' => ['view' => 'serveurs', 'title' => 'Serveurs dédiés — DataMining'],
        'domaines' => ['view' => 'domaines', 'title' => 'Noms de domaine — DataMining'],
        'docs' => ['view' => 'docs', 'title' => 'Documentation — DataMining'],
        'contact' => ['view' => 'contact', 'title' => 'Contact — DataMining'],
        'login' => ['view' => 'login', 'title' => 'Espace client — Connexion'],
        'dashboard' => ['view' => 'dashboard', 'title' => 'Tableau de bord — DataMining'],
        'checkout' => ['view' => 'checkout', 'title' => 'Commande — DataMining'],
        'register' => ['view' => 'register', 'title' => 'Créer un compte — DataMining'],
        'admin' => ['view' => 'admin', 'title' => 'Administration — DataMining'],
        'admin-factures' => ['view' => 'admin-factures', 'title' => 'Administration des factures — DataMining'],
    ];

    public function show(Request $request, array $params): void
    {
        $slug = (string) ($params['page'] ?? '');
        $page = self::PAGES[$slug] ?? null;
        if ($page === null) {
            http_response_code(404);
            header('Content-Type: text/html; charset=utf-8');
            echo '<!doctype html><html lang="fr"><meta charset="utf-8"><title>Page introuvable</title>'
                . '<main><h1>Page introuvable</h1><p><a href="/">Retour à l’accueil</a></p></main></html>';
            return;
        }

        // Client/admin screens may contain session-specific shell state; do not cache them.
        header('Content-Type: text/html; charset=utf-8');
        header('Cache-Control: no-store, private');
        $pageTitle = $page['title'];
        echo View::render('pages/' . $page['view'], compact('pageTitle'));
    }
}
