#!/usr/bin/env python3
"""Live AUTH-01 login smoke test for the configured demo account; no order/cart operations."""
from __future__ import annotations

import argparse
import getpass
import os
import time
from urllib.parse import urljoin, urlsplit

try:
    from playwright.sync_api import sync_playwright
except ImportError as error:  # pragma: no cover - optional dependency
    raise SystemExit(
        "Playwright Python is missing. Install with python -m pip install -e '.[browser-test]' "
        "&& python -m playwright install chromium"
    ) from error


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", default=os.getenv("SAE_BASE_URL", "http://datamining.sae.fr"))
    parser.add_argument("--email", default=os.getenv("SAE_TEST_EMAIL", "client@webclient.fr"))
    args = parser.parse_args()
    password = os.getenv("SAE_TEST_PASSWORD")
    if password is None:
        password = getpass.getpass(f"Mot de passe test pour {args.email} (saisie masquée) : ")
    if not password:
        print("ERREUR — mot de passe de test manquant.")
        return 2

    login_url = urljoin(args.base_url.rstrip("/") + "/", "client/login.html")
    started = time.monotonic()
    errors: list[str] = []
    checks = 0
    writes: list[str] = []

    def ok(label: str, condition: bool, detail: str = "") -> None:
        nonlocal checks
        if condition:
            checks += 1
            print(f"OK  {label}")
        else:
            errors.append(f"{label}{(': ' + detail) if detail else ''}")

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1365, "height": 900})
        page.on(
            "request",
            lambda request: writes.append(f"{request.method} {urlsplit(request.url).path}")
            if request.method not in {"GET", "HEAD", "OPTIONS"}
            else None,
        )
        try:
            response = page.goto(login_url, wait_until="domcontentloaded", timeout=45_000)
            page.locator("#login-form").wait_for(timeout=15_000)
            ok("page de connexion accessible", bool(response and response.ok))
            page.locator("#email").fill(args.email)
            page.locator("#password").fill(password)
            page.locator('#login-form button[type="submit"]').click()
            page.wait_for_url("**/espace-client/tableau-de-bord", timeout=20_000)
            page.locator("#client-name").wait_for(timeout=15_000)
            ok("connexion réussie et redirection vers tableau de bord", "tableau-de-bord" in urlsplit(page.url).path)
            ok("compte affiché dans le tableau de bord", page.locator("#client-email").inner_text().strip().lower() == args.email.lower())
            ok("aucun panier, commande ou paiement déclenché", not any("/api/cart" in item or "/api/orders" in item for item in writes), "; ".join(writes))

            # End the test session cleanly. The only expected non-GET requests are login/logout.
            page.locator("#logout-link").click()
            page.wait_for_function(
                "location.pathname === '/espace-client' || location.pathname.endsWith('/client/login.html')",
                timeout=20_000,
            )
            page.locator("#login-form").wait_for(timeout=10_000)
            ok("déconnexion terminée et retour à la connexion")
            allowed = {"/api/auth/login", "/api/auth/logout"}
            unexpected = [item for item in writes if item.split(" ", 1)[-1] not in allowed]
            ok("seules les requêtes d’authentification/déconnexion ont écrit", not unexpected, "; ".join(unexpected))
        except Exception as error:
            errors.append(f"exception pendant AUTH-01: {type(error).__name__}: {error}")
        finally:
            browser.close()

    elapsed = time.monotonic() - started
    if errors:
        print(f"\nÉCHEC — {len(errors)} problème(s), {checks} contrôle(s) réussi(s) en {elapsed:.2f} s:")
        for error in errors:
            print(f"- {error}")
        return 1
    print(f"\nSUCCÈS — AUTH-01 : {checks} contrôles en {elapsed:.2f} s; aucun panier/commande créé.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
