#!/usr/bin/env python3
"""Complete Playwright PAGE-07 checks for client login; all auth API states are locally mocked."""
from __future__ import annotations

import argparse
import json
import os
import time
from urllib.parse import urljoin, urlsplit, parse_qs

try:
    from playwright.sync_api import Route, sync_playwright
except ImportError as error:  # pragma: no cover - optional dependency
    raise SystemExit(
        "Playwright Python is missing. Install it with: "
        "python -m pip install -e '.[browser-test]' && "
        "python -m playwright install chromium"
    ) from error


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", default=os.getenv("SAE_BASE_URL", "http://datamining.sae.fr"))
    parser.add_argument("--headed", action="store_true")
    args = parser.parse_args()
    base = args.base_url.rstrip("/") + "/"
    url = urljoin(base, "client/login.html")
    started = time.monotonic()
    checks = 0
    errors: list[str] = []
    post_requests: list[dict] = []
    other_mutations: list[str] = []
    http_errors: list[str] = []

    def check(label: str, condition: bool, detail: str = "") -> None:
        nonlocal checks
        if condition:
            checks += 1
            print(f"OK  {label}")
        else:
            errors.append(f"{label}{(': ' + detail) if detail else ''}")

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=not args.headed)
        context = browser.new_context(viewport={"width": 1365, "height": 900})
        page = context.new_page()
        page.on("response", lambda res: http_errors.append(f"HTTP {res.status}: {res.url}") if res.status >= 500 else None)

        def csrf_mock(route: Route) -> None:
            route.fulfill(status=200, content_type="application/json", body=json.dumps({"csrfToken": "csrf-test-token"}))

        def auth_mock(route: Route) -> None:
            post_requests.append({**json.loads(route.request.post_data or "{}"), "_csrf": route.request.headers.get("x-csrf-token")})
            route.fulfill(status=401, content_type="application/json", body=json.dumps({"error": "Identifiants invalides."}))

        page.route("**/api/csrf", csrf_mock)
        page.route("**/api/auth/login", auth_mock)
        page.add_init_script(
            """(() => { const originalFetch = window.fetch.bind(window); window.fetch = (input, init) => {
              const url = typeof input === 'string' ? input : input.url;
              if (url.includes('/api/auth/login')) return new Promise(resolve => setTimeout(() => resolve(originalFetch(input, init)), 350));
              return originalFetch(input, init);
            }; })();"""
        )
        page.on(
            "request",
            lambda req: other_mutations.append(f"{req.method} {req.url}")
            if req.method not in {"GET", "HEAD", "OPTIONS", "POST"} else None,
        )

        try:
            response = page.goto(url, wait_until="domcontentloaded", timeout=45_000)
            page.locator("#login-form").wait_for(timeout=15_000)
            page.locator("header.topbar .primary-nav").wait_for(timeout=15_000)
            page.locator("footer.site").wait_for(timeout=15_000)
            check("accès direct connexion, titre et formulaire principal", bool(response and response.ok) and "connexion" in page.title().lower() and page.locator("main h1").count() + page.locator("main .c-head").count() > 0)
            check("en-tête, pied de page et navigation visibles", page.locator("header.topbar").is_visible() and page.locator("footer.site").is_visible() and page.locator("header.topbar .primary-nav a").count() > 0)
            check("fil d’Ariane Espace client", "Espace client" in page.locator(".breadcrumb").inner_text())
            check("champs correctement étiquetés et mot de passe masqué", page.get_by_label("Adresse courriel").count() == 1 and page.get_by_label("Mot de passe").get_attribute("type") == "password")
            page.reload(wait_until="domcontentloaded")
            page.locator("#login-form").wait_for(timeout=15_000)
            check("rechargement direct de la connexion", page.locator("#login-form").is_visible())

            email = page.locator("#email")
            password = page.locator("#password")
            submit = page.get_by_role("button", name="Se connecter", exact=True)
            email.fill("")
            password.fill("")
            submit.click()
            check("champs vides refusés par validation native sans appel API", not page.locator("#login-form").evaluate("form => form.checkValidity()") and len(post_requests) == 0)
            email.fill("adresse-invalide")
            password.fill("test-pass")
            submit.click()
            check("adresse e-mail invalide refusée sans appel API", not page.locator("#login-form").evaluate("form => form.checkValidity()") and len(post_requests) == 0)

            # The sole POST is delayed by a browser-local fetch wrapper and intercepted by this page.
            email.fill("test@example.invalid")
            password.fill("mot-de-passe-de-test")
            page.locator("#login-form").evaluate("form => form.requestSubmit()")
            # The submit handler synchronously enters the pending state before fetch resolves.
            check("bouton désactivé pendant l’appel simulé", submit.is_disabled() and submit.inner_text().strip() == "Connexion…")
            alert = page.get_by_role("alert")
            alert.wait_for(state="visible", timeout=10_000)
            check("identifiants invalides affichés sans fuite", "Identifiants invalides." in alert.inner_text() and "mot-de-passe-de-test" not in alert.inner_text())
            check("bouton réactivé après réponse en erreur", not submit.is_disabled() and submit.inner_text().strip() == "Se connecter")
            check("mot de passe non affiché ni conservé après échec", password.get_attribute("type") == "password" and "mot-de-passe-de-test" not in page.locator("body").inner_text())
            check("soumission interceptée localement avec adresse et jeton CSRF", len(post_requests) == 1 and post_requests[0].get("email") == "test@example.invalid" and post_requests[0].get("_csrf") == "csrf-test-token")
            current_path = urlsplit(page.url).path
            check("aucune navigation authentifiée après rejet", "/tableau-de-bord" not in current_path, f"URL après rejet={page.url}")

            # Expired-session banner is a UI-only state; no API call is needed.
            page.goto(url + "?session=expired", wait_until="domcontentloaded")
            page.get_by_role("alert").wait_for(state="visible", timeout=10_000)
            check("session expirée signalée explicitement", "Votre session a expiré" in page.get_by_role("alert").inner_text())

            forgot = page.get_by_role("link", name="Mot de passe oublié ?")
            forgot_parsed = urlsplit(forgot.get_attribute("href") or "")
            check("mot de passe oublié mène au support mail sans prétendre réinitialiser", forgot_parsed.scheme == "mailto" and forgot_parsed.path == "support@datamining.fr" and parse_qs(forgot_parsed.query).get("subject") == ["Réinitialisation du mot de passe"])
            offers = page.get_by_role("link", name="Choisissez une offre")
            check("lien Choisissez une offre valide", (offers.get_attribute("href") or "").endswith("../offres.html"))

            for width in (320, 375, 768, 1024, 1440):
                page.set_viewport_size({"width": width, "height": 900})
                page.wait_for_timeout(100)
                bounds = page.evaluate("({doc: document.documentElement.scrollWidth, body: document.body.scrollWidth, width: innerWidth})")
                check(f"viewport {width}px sans débordement", bounds["doc"] <= bounds["width"] and bounds["body"] <= bounds["width"], repr(bounds))
            check("aucune écriture API réelle", not other_mutations, "; ".join(other_mutations))
            check("aucune erreur HTTP serveur", not http_errors, "; ".join(http_errors))
        except Exception as error:
            errors.append(f"exception pendant la recette: {type(error).__name__}: {error}")
        finally:
            browser.close()

    elapsed = time.monotonic() - started
    if errors:
        print(f"\nÉCHEC — {len(errors)} problème(s), {checks} contrôle(s) réussi(s) en {elapsed:.2f} s:")
        for error in errors:
            print(f"- {error}")
        return 1
    print(f"\nSUCCÈS — {checks} contrôles PAGE-07 en {elapsed:.2f} s; aucun appel d’authentification réel.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
