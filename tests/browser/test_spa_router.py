#!/usr/bin/env python3
"""Browser smoke tests for canonical server-rendered PHP routes (deployment required).

Despite the historical filename, this suite intentionally verifies full document
navigation, not a client-side router. Set SAE_BASE_URL to the running PHP app.
"""
from __future__ import annotations
import argparse
import os
import sys
from urllib.parse import urljoin, urlsplit

try:
    from playwright.sync_api import sync_playwright
except ImportError as error:
    raise SystemExit("Playwright requis : pip install playwright && python -m playwright install chromium") from error

ROUTES = ("/", "/offres", "/serveurs", "/domaines", "/docs", "/contact",
          "/espace-client", "/espace-client/commande", "/inscription", "/admin")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", default=os.getenv("SAE_BASE_URL", "http://dataminer.sae.fr"))
    args = parser.parse_args()
    base = args.base_url.rstrip("/") + "/"
    failures = []
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        for path in ROUTES:
            response = page.goto(urljoin(base, path.lstrip("/")), wait_until="domcontentloaded")
            if response is None or response.status >= 400:
                failures.append(f"{path}: statut {response.status if response else 'absent'}")
                continue
            if urlsplit(page.url).path != path:
                failures.append(f"{path}: URL finale inattendue {page.url}")
            if not page.locator("html").get_attribute("lang"):
                failures.append(f"{path}: attribut lang absent")
            if not page.locator("main").count() and path not in ("/admin",):
                failures.append(f"{path}: contenu principal absent")
            content_type = response.headers.get("content-type", "")
            if "text/html" not in content_type:
                failures.append(f"{path}: content-type non HTML ({content_type})")
            # Explicitly reload to prove the server resolves the route independently.
            reload = page.reload(wait_until="domcontentloaded")
            if reload is None or reload.status >= 400:
                failures.append(f"{path}: rechargement serveur en échec")
        # API stays JSON; static assets remain separate resources.
        api = page.request.get(urljoin(base, "api/csrf"))
        if api.status != 200 or "application/json" not in api.headers.get("content-type", ""):
            failures.append("/api/csrf: API JSON indisponible ou mauvais content-type")
        browser.close()
    if failures:
        print("ÉCHECS:\n- " + "\n- ".join(failures), file=sys.stderr)
        return 1
    print(f"OK — {len(ROUTES)} routes HTML PHP, rechargements directs et API JSON")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
