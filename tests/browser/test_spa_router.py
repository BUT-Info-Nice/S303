#!/usr/bin/env python3
"""Terminal smoke test for the deployed client-side router (requires Playwright)."""
from __future__ import annotations

import argparse
import os
import re
import sys
import time
from urllib.parse import urljoin, urlsplit

try:
    from playwright.sync_api import sync_playwright
except ImportError as error:  # pragma: no cover - depends on optional browser-test extra
    raise SystemExit(
        "Playwright Python is missing. Install it with: "
        "python -m pip install -e '.[browser-test]' && "
        "python -m playwright install chromium"
    ) from error


ROUTES = {
    "/": "DataMining — Hébergement web, serveurs dédiés & noms de domaine",
    "/offres": "Tarification — DataMining",
    "/serveurs": "Serveurs dédiés — DataMining",
    "/domaines": "Domaines & mail — DataMining",
    "/docs": "Documentation — DataMining",
    "/contact": "Contact & support — DataMining",
    "/espace-client": "Espace client — Connexion — DataMining",
    "/inscription": "Espace client — Inscription — DataMining",
}
LEGACY_ROUTES = {
    "index.html": "/",
    "offres.html": "/offres",
    "serveurs.html": "/serveurs",
    "domaines.html": "/domaines",
    "docs.html": "/docs",
    "contact.html": "/contact",
    "client/login.html": "/espace-client",
    "client/register.html": "/inscription",
}


def report_ok(message: str, started_at: float) -> None:
    elapsed = time.perf_counter() - started_at
    print(f"{message} — {elapsed:.2f} s")


def main() -> int:
    run_started = time.perf_counter()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--base-url",
        default=os.getenv("SAE_BASE_URL", "http://datamining.sae.fr"),
        help="Site à tester (ou définir SAE_BASE_URL).",
    )
    parser.add_argument("--headed", action="store_true", help="Afficher Chromium pendant le test.")
    args = parser.parse_args()
    base = args.base_url.rstrip("/") + "/"
    errors: list[str] = []
    checks = 0
    skipped = 0

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=not args.headed)
        page = browser.new_page()
        expecting_unauth_dashboard = False
        page.on("pageerror", lambda error: errors.append(f"JavaScript: {error}"))
        def record_console_error(message) -> None:
            expected_unauthorized = (
                expecting_unauth_dashboard
                and message.type == "error"
                and "status of 401 (Unauthorized)" in message.text
            )
            if message.type == "error" and not expected_unauthorized:
                errors.append(f"Console: {message.text}")

        page.on("console", record_console_error)
        page.on(
            "requestfailed",
            lambda request: errors.append(
                f"Requête échouée: {request.method} {request.url} ({request.failure})"
            )
            if "ERR_ABORTED" not in (request.failure or "")
            else None,
        )

        def record_bad_response(response) -> None:
            response_path = urlsplit(response.url).path
            expected_spa_404 = response.status == 404 and response_path == "/page-inexistante"
            expected_unauthorized = (
                expecting_unauth_dashboard
                and response.status == 401
                and response_path.startswith("/api/")
            )
            if response.status >= 400 and not (expected_spa_404 or expected_unauthorized):
                errors.append(f"HTTP {response.status}: {response.url}")

        page.on("response", record_bad_response)

        for path, expected_title in ROUTES.items():
            test_started = time.perf_counter()
            response = page.goto(urljoin(base, path.lstrip("/")), wait_until="domcontentloaded")
            if response is None or response.status >= 400:
                status = response.status if response else "-"
                errors.append(f"Route {path}: réponse absente ou HTTP {status}")
            try:
                page.locator("header.topbar").wait_for(timeout=12_000)
                page.locator("main").wait_for(timeout=2_000)
                page.wait_for_function(
                    "document.title !== 'DataMining' && "
                    "!document.body.innerText.includes('Chargement de DataMining') && "
                    "!document.documentElement.hasAttribute('data-route-loading')",
                    timeout=12_000,
                )
                actual_title = page.title()
                main_outline = page.locator("main").evaluate(
                    "el => getComputedStyle(el).outlineStyle"
                )
                if main_outline != "none":
                    errors.append(f"Route {path}: contour de focus inattendu sur main.")
                if actual_title != expected_title:
                    errors.append(
                        f"Route {path}: titre attendu {expected_title!r}, reçu {actual_title!r}"
                    )
                checks += 1
                report_ok(f"OK  accès direct {path} — {actual_title}", test_started)

                # DEP-04: the server fallback must also work on a hard reload.
                reload_started = time.perf_counter()
                reload_response = page.reload(wait_until="domcontentloaded")
                if reload_response is None or reload_response.status >= 400:
                    status = reload_response.status if reload_response else "-"
                    errors.append(f"Reload {path}: réponse absente ou HTTP {status}")
                page.wait_for_function(
                    "document.title !== 'DataMining' && "
                    "!document.documentElement.hasAttribute('data-route-loading')",
                    timeout=12_000,
                )
                if page.title() != expected_title:
                    errors.append(f"Reload {path}: titre incorrect après rechargement.")
                checks += 1
                report_ok(f"OK  rechargement direct {path}", reload_started)
            except Exception as error:
                errors.append(f"Route {path}: rendu bloqué ou incomplet ({error})")

        # WEB-15: unknown paths must recover helpfully without leaking server details.
        test_started = time.perf_counter()
        try:
            js_errors_before = sum(
                item.startswith(("JavaScript:", "Console:")) for item in errors
            )
            response = page.goto(
                urljoin(base, "page-inexistante"), wait_until="domcontentloaded"
            )
            if response is None or response.status not in (200, 404):
                status = response.status if response else "-"
                errors.append(f"Page inexistante: statut HTTP inattendu ({status}).")
            page.locator("#not-found-title").wait_for(timeout=8_000)
            if page.locator("#not-found-title").inner_text() != "Page introuvable":
                errors.append("Page inexistante: le message « Page introuvable » est absent.")
            if page.title() != "Page introuvable — DataMining":
                errors.append("Page inexistante: titre incorrect.")
            home_content = (
                page.locator("#offers-grid").count()
                or "Architecture & fiabilité" in page.locator("body").inner_text()
            )
            if home_content:
                errors.append(
                    "Page inexistante: l’accueil est affiché à la place du 404."
                )
            body_text = page.locator("body").inner_text()
            server_path = re.search(
                r"/var/www/|/home/[\w.-]+/|/etc/(?:apache|php)|Fatal error|Stack trace|Traceback",
                body_text,
                re.IGNORECASE,
            )
            if server_path:
                errors.append(
                    "Page inexistante: un chemin serveur ou une trace interne est exposé."
                )
            if not page.locator('meta[name="robots"][content="noindex, follow"]').count():
                errors.append("Page inexistante: balise robots noindex absente.")
            page.locator("#not-found-query").fill("domaine")
            page.locator('#not-found-results a[href="/domaines"]').wait_for(timeout=3_000)
            page.locator("footer.site").wait_for(timeout=5_000)
            search_button = page.locator(".not-found-search-controls button")
            min_width = float(
                search_button.evaluate("el => getComputedStyle(el).minWidth.replace('px', '')")
            )
            if min_width < 120:
                errors.append("Page inexistante: le bouton Rechercher est trop étroit.")
            js_errors_after = sum(
                item.startswith(("JavaScript:", "Console:")) for item in errors
            )
            if js_errors_after != js_errors_before:
                errors.append("Page inexistante: une erreur JavaScript/console a été détectée.")
            checks += 1
            report_ok("OK  404, aucune fuite, recherche, accès rapides et footer", test_started)
        except Exception as error:
            errors.append(f"WEB-15, page inexistante: {error}")

        # WEB-02: click each of the seven primary-nav links and check its clean route.
        menu_routes = [
            ("Accueil", "/"),
            ("Offres", "/offres"),
            ("Serveurs", "/serveurs"),
            ("Domaines", "/domaines"),
            ("Docs", "/docs"),
            ("Contact", "/contact"),
            ("Espace client", "/espace-client"),
        ]
        try:
            page.goto(urljoin(base, "/"), wait_until="domcontentloaded")
            page.locator("header.topbar").wait_for(timeout=12_000)
            document_time = page.evaluate("performance.timeOrigin")
            for label, expected_path in menu_routes:
                test_started = time.perf_counter()
                page.locator("nav.primary-nav").get_by_role(
                    "link", name=label, exact=True
                ).click()
                page.wait_for_function(
                    "(expected) => window.location.pathname === expected",
                    arg=expected_path,
                    timeout=8_000,
                )
                page.wait_for_function(
                    "!document.documentElement.hasAttribute('data-route-loading')",
                    timeout=12_000,
                )
                if page.title() != ROUTES[expected_path]:
                    errors.append(
                        f"Menu {label}: titre incorrect après navigation vers {expected_path}."
                    )
                if page.evaluate("performance.timeOrigin") != document_time:
                    errors.append(
                        f"Menu {label}: navigation complète au lieu d’une transition SPA."
                    )
                checks += 1
                report_ok(
                    f"OK  menu {label} → {expected_path} sans rechargement", test_started
                )
        except Exception as error:
            errors.append(f"WEB-02, liens du menu: {error}")

        # History API back/forward must restore both the URL and the previous view.
        test_started = time.perf_counter()
        try:
            page.goto(urljoin(base, "/"), wait_until="domcontentloaded")
            page.locator("header.topbar").wait_for(timeout=12_000)
            page.get_by_role("link", name="Contact", exact=True).click()
            page.wait_for_url("**/contact")
            page.locator("#contact-support-title").wait_for(timeout=8_000)
            page.go_back()
            page.wait_for_url("**/")
            page.locator("#offers-grid").wait_for(timeout=8_000)
            page.go_forward()
            page.wait_for_url("**/contact")
            page.locator("#contact-support-title").wait_for(timeout=8_000)
            checks += 1
            report_ok("OK  historique précédent/suivant", test_started)
        except Exception as error:
            errors.append(f"Historique SPA: {error}")

        # WEB-16: nested dashboard route reloads and enforces authentication.
        test_started = time.perf_counter()
        try:
            page.context.clear_cookies()
            expecting_unauth_dashboard = True
            page.goto(
                urljoin(base, "espace-client/tableau-de-bord"),
                wait_until="domcontentloaded",
            )
            page.wait_for_url(
                re.compile(r".*/espace-client\?session=expired$"), timeout=15_000
            )
            page.locator("#login-form").wait_for(timeout=8_000)
            expired_message = page.get_by_text(
                "Votre session a expiré. Veuillez vous reconnecter.", exact=True
            )
            expired_message.wait_for(timeout=3_000)
            expecting_unauth_dashboard = False
            checks += 1
            report_ok(
                "OK  dashboard sans session → connexion avec message explicite", test_started
            )
        except Exception as error:
            expecting_unauth_dashboard = False
            errors.append(f"WEB-16, accès dashboard sans session: {error}")

        test_email = os.getenv("SAE_TEST_EMAIL")
        test_password = os.getenv("SAE_TEST_PASSWORD")
        if test_email and test_password:
            test_started = time.perf_counter()
            try:
                page.get_by_label("Adresse courriel", exact=True).fill(test_email)
                page.get_by_label("Mot de passe", exact=True).fill(test_password)
                page.get_by_role("button", name="Se connecter", exact=True).click()
                page.wait_for_url("**/espace-client/tableau-de-bord", timeout=15_000)
                page.locator(".client-shell").wait_for(timeout=12_000)
                page.wait_for_function(
                    "!document.documentElement.hasAttribute('data-route-loading')",
                    timeout=12_000,
                )
                page.reload(wait_until="domcontentloaded")
                page.wait_for_url("**/espace-client/tableau-de-bord")
                page.locator(".client-shell").wait_for(timeout=12_000)
                page.wait_for_function(
                    "document.querySelector('#client-email') && "
                    "document.querySelector('#client-email').textContent.trim() !== '—'",
                    timeout=12_000,
                )
                checks += 1
                report_ok(
                    "OK  dashboard avec session active après rechargement", test_started
                )
            except Exception as error:
                errors.append(f"WEB-16, dashboard avec session active: {error}")
        else:
            skipped += 1
            print(
                "SKIP dashboard avec session active "
                "(définir SAE_TEST_EMAIL et SAE_TEST_PASSWORD)"
            )

        # WEB-17: native links (anchors, mailto, external URLs, modified clicks).
        test_started = time.perf_counter()
        try:
            page.goto(urljoin(base, "/docs"), wait_until="domcontentloaded")
            page.locator("#doc-start").wait_for(timeout=8_000)
            page.get_by_role("link", name="Offres et services", exact=True).click()
            page.wait_for_function("location.hash === '#doc-catalog'")
            page.wait_for_function(
                "Math.abs(document.querySelector('#doc-catalog').getBoundingClientRect().top) < 120"
            )

            page.goto(urljoin(base, "/contact"), wait_until="domcontentloaded")
            mail_link = page.locator('a[href^="mailto:"]').first
            mailto = mail_link.get_attribute("href")
            if not mailto or not mailto.startswith("mailto:"):
                errors.append("WEB-17: lien mailto absent ou invalide.")
            page.evaluate("""() => {
              document.addEventListener('click', event => {
                const link = event.target.closest('a[data-spa-native-test]');
                if (!link) return;
                link.dataset.routerPrevented = String(event.defaultPrevented);
                event.preventDefault(); // Keep the test in-page; don't launch external apps/tabs.
              });
              document.querySelector('a[href^="mailto:"]').dataset.spaNativeTest = 'mailto';
            }""")
            mail_link.click()
            if mail_link.get_attribute("data-router-prevented") != "false":
                errors.append("WEB-17: le routeur intercepte le lien mailto.")

            page.evaluate("""() => {
              const link = document.createElement('a');
              link.href = 'https://example.org/';
              link.target = '_blank';
              link.dataset.spaNativeTest = 'external';
              link.textContent = 'Lien externe de test';
              document.body.append(link);
            }""")
            external_link = page.get_by_role("link", name="Lien externe de test")
            if external_link.get_attribute("target") != "_blank":
                errors.append("WEB-17: le lien externe n’a pas son target natif attendu.")
            external_link.click()
            if external_link.get_attribute("data-router-prevented") != "false":
                errors.append("WEB-17: le routeur intercepte le lien externe.")

            internal_link = page.get_by_role("link", name="Docs", exact=True)
            internal_link.evaluate("el => el.dataset.spaNativeTest = 'modified-click'")
            canonical_internal_path = internal_link.evaluate(
                "el => window.SAERouter.canonicalPath(new URL(el.href).pathname)"
            )
            if canonical_internal_path != "/docs":
                errors.append(
                    "WEB-17: href du lien interne incorrect "
                    f"({canonical_internal_path!r}, attendu '/docs')."
                )
            internal_link.click(modifiers=["ControlOrMeta"])
            if internal_link.get_attribute("data-router-prevented") != "false":
                errors.append("WEB-17: le routeur intercepte le Ctrl-clic interne.")

            internal_link.evaluate("el => el.target = '_blank'")
            internal_link.click()
            if internal_link.get_attribute("data-router-prevented") != "false":
                errors.append("WEB-17: le routeur intercepte l’ouverture en nouvel onglet.")
            checks += 1
            report_ok(
                "OK  WEB-17 ancres, mailto, lien externe et Ctrl-clic interne", test_started
            )
        except Exception as error:
            errors.append(f"WEB-17, liens non interceptés: {error}")

        # DEP-04: every public legacy HTML entry point redirects to its clean route.
        for legacy_path, canonical_path in LEGACY_ROUTES.items():
            test_started = time.perf_counter()
            try:
                response = page.goto(
                    urljoin(base, legacy_path), wait_until="domcontentloaded"
                )
                page.wait_for_url(f"**{canonical_path}", timeout=8_000)
                page.locator("header.topbar").wait_for(timeout=8_000)
                page.locator("main").wait_for(timeout=2_000)
                if response is None or response.status >= 400:
                    status = response.status if response else "-"
                    errors.append(
                        f"URL historique /{legacy_path}: réponse absente ou HTTP {status}."
                    )
                expected_title = ROUTES[canonical_path]
                if page.title() != expected_title:
                    errors.append(
                        f"URL historique /{legacy_path}: titre {page.title()!r}, "
                        f"attendu {expected_title!r}."
                    )
                checks += 1
                report_ok(
                    f"OK  /{legacy_path} → {canonical_path}", test_started
                )
            except Exception as error:
                errors.append(
                    f"Redirection URL historique /{legacy_path}: {error}"
                )

        # Source templates are build-only; PHP API remains separate.
        for path, expected_status in (("templates/home.html", 403), ("api/csrf", 200)):
            test_started = time.perf_counter()
            try:
                response = page.request.get(urljoin(base, path))
                if response.status != expected_status:
                    errors.append(f"/{path}: HTTP {response.status}, attendu {expected_status}")
                else:
                    checks += 1
                    report_ok(f"OK  /{path} — HTTP {response.status}", test_started)
                if path == "api/csrf" and response.ok:
                    payload = response.json()
                    if not payload.get("csrfToken"):
                        errors.append("/api/csrf: csrfToken absent de la réponse JSON.")
            except Exception as error:
                errors.append(f"/{path}: {error}")
        browser.close()

    if errors:
        total_elapsed = time.perf_counter() - run_started
        print(
            f"\nÉCHEC — {len(errors)} problème(s), {checks} contrôle(s) réussi(s) "
            f"en {total_elapsed:.2f} s:",
            file=sys.stderr,
        )
        for error in errors:
            print(f"- {error}", file=sys.stderr)
        return 1
    total_elapsed = time.perf_counter() - run_started
    if skipped:
        print(
            f"\nSUCCÈS PARTIEL — {checks} contrôles navigateur; "
            f"{skipped} scénario(s) ignoré(s), sans erreur JS, console ou réseau "
            f"en {total_elapsed:.2f} s."
        )
    else:
        print(
            f"\nSUCCÈS — {checks} contrôles navigateur; aucune erreur JS, console ou réseau "
            f"en {total_elapsed:.2f} s."
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
