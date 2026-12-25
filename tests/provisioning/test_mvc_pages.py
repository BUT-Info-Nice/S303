from __future__ import annotations

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


class ServerRenderedMvcPageTests(unittest.TestCase):
    def test_page_controller_allowlist_has_matching_php_templates(self):
        controller = (ROOT / "projet/back/app/Controllers/PageController.php").read_text(encoding="utf-8")
        templates = ROOT / "projet/back/app/Views/pages"
        views = re.findall(r"'view'\s*=>\s*'([a-z-]+)'", controller)
        self.assertEqual(len(views), 12)
        for view in views:
            source = templates / f"{view}.php"
            self.assertTrue(source.is_file(), f"missing backend template {source}")
            html = source.read_text(encoding="utf-8")
            self.assertIn("htmlspecialchars($pageTitle", html)
            self.assertIn("<!doctype html>", html.lower())
            self.assertIn('href="/assets/css/', html, f"absolute stylesheet URL missing in {view}")
            self.assertNotIn('href=\\"/assets/css/', html, f"malformed escaped stylesheet URL in {view}")
            if view not in {"admin", "admin-factures"}:
                self.assertIn('src="/assets/', html, f"absolute script URL missing in {view}")
                self.assertNotIn('src=\\"/assets/', html, f"malformed escaped script URL in {view}")

    def test_apache_routes_canonical_pages_to_backend_and_has_no_spa_fallback(self):
        rules = (ROOT / "projet/front/.htaccess").read_text(encoding="utf-8")
        self.assertIn("RewriteRule ^$ /api/pages/home [PT,L]", rules)
        for slug in ("offres", "serveurs", "domaines", "docs", "contact", "login", "dashboard", "checkout", "register", "admin"):
            self.assertIn(f"/api/pages/{slug}", rules)
        self.assertNotIn("index.html [END]", rules)
        self.assertIn("RewriteRule ^templates(?:/|$) - [F,END]", rules)

    def test_php_front_controller_registers_page_route(self):
        routes = (ROOT / "projet/back/public/index.php").read_text(encoding="utf-8")
        self.assertIn("$router->get('/pages/{page}', [PageController::class, 'show']);", routes)
        controller = (ROOT / "projet/back/app/Controllers/PageController.php").read_text(encoding="utf-8")
        self.assertIn("View::render('pages/' . $page['view']", controller)


if __name__ == "__main__":
    unittest.main()
