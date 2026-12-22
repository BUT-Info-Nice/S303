#!/usr/bin/env python3
"""Headless Playwright WEB-10 check for essential content on a phone viewport."""
from __future__ import annotations

import argparse
import os
import sys
import time
from urllib.parse import urljoin

try:
    from playwright.sync_api import sync_playwright
except ImportError as error:  # pragma: no cover - depends on optional browser-test extra
    raise SystemExit(
        "Playwright Python is missing. Install it with: "
        "python -m pip install -e '.[browser-test]' && "
        "python -m playwright install chromium"
    ) from error


ROUTES = (
    "/",
    "/offres",
    "/serveurs",
    "/domaines",
    "/docs",
    "/contact",
    "/espace-client",
)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--base-url",
        default=os.getenv("SAE_BASE_URL", "http://datamining.sae.fr"),
        help="Site à tester (ou définir SAE_BASE_URL).",
    )
    parser.add_argument("--width", type=int, default=375, help="Largeur viewport mobile.")
    parser.add_argument("--height", type=int, default=812, help="Hauteur viewport mobile.")
    args = parser.parse_args()
    if args.width < 320 or args.height < 480:
        parser.error("Le viewport mobile doit mesurer au moins 320 × 480 px.")

    base = args.base_url.rstrip("/") + "/"
    errors: list[str] = []
    checks = 0
    skipped = 0
    run_started = time.perf_counter()

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        page = browser.new_page(
            viewport={"width": args.width, "height": args.height}, device_scale_factor=1
        )
        for path in ROUTES:
            case_started = time.perf_counter()
            try:
                response = page.goto(
                    urljoin(base, path.lstrip("/")),
                    wait_until="domcontentloaded",
                    timeout=30_000,
                )
                if response is None or response.status >= 400:
                    status = response.status if response else "aucune réponse HTTP"
                    errors.append(f"{path}: réponse HTTP {status}.")
                    continue
                page.locator("main").wait_for(timeout=12_000)
                page.wait_for_function(
                    "!document.documentElement.hasAttribute('data-route-loading')",
                    timeout=15_000,
                )
                if page.locator("#not-found-title").count():
                    errors.append(f"{path}: page 404 affichée au lieu du contenu attendu.")
                    continue

                metrics = page.evaluate("""() => {
                  const grids = Array.from(document.querySelectorAll('main .grid2, main .grid3'))
                    .filter(el => getComputedStyle(el).display !== 'none')
                    .map(el => ({
                      className: el.className,
                      columns: getComputedStyle(el).gridTemplateColumns
                        .trim().split(' ').filter(Boolean).length,
                    }));
                  return {
                    viewportWidth: window.innerWidth,
                    documentWidth: document.documentElement.scrollWidth,
                    mainWidth: document.querySelector('main').scrollWidth,
                    mainClientWidth: document.querySelector('main').clientWidth,
                    hasHeading: Boolean(document.querySelector('main h1, main h2, main .sec-title')),
                    grids,
                  };
                }""")
                if metrics["documentWidth"] > metrics["viewportWidth"] + 1:
                    errors.append(
                        f"{path}: débordement horizontal du document "
                        f"({metrics['documentWidth']} > {metrics['viewportWidth']} px)."
                    )
                if metrics["mainWidth"] > metrics["mainClientWidth"] + 1:
                    errors.append(f"{path}: le contenu principal dépasse sa largeur mobile.")
                has_essential_content = metrics["hasHeading"] or (
                    path == "/espace-client" and page.locator("#login-form").is_visible()
                )
                if not has_essential_content:
                    errors.append(
                        f"{path}: aucun titre ou contenu essentiel visible dans le DOM."
                    )
                multi_column = [grid for grid in metrics["grids"] if grid["columns"] > 1]
                if multi_column:
                    errors.append(f"{path}: grille(s) non empilée(s) sur mobile : {multi_column}.")
                if not any(error.startswith(f"{path}:") for error in errors):
                    checks += 1
                    elapsed = time.perf_counter() - case_started
                    print(f"OK  mobile {path} — {args.width}×{args.height} px — {elapsed:.2f} s")
            except Exception as error:
                errors.append(f"{path}: {error}")

        email = os.getenv("SAE_TEST_EMAIL")
        password = os.getenv("SAE_TEST_PASSWORD")
        if email and password:
            case_started = time.perf_counter()
            try:
                page.goto(urljoin(base, "/espace-client"), wait_until="domcontentloaded")
                page.get_by_label("Adresse courriel", exact=True).fill(email)
                page.get_by_label("Mot de passe", exact=True).fill(password)
                page.get_by_role("button", name="Se connecter", exact=True).click()
                page.wait_for_url("**/espace-client/tableau-de-bord", timeout=15_000)
                page.locator(".client-shell").wait_for(timeout=12_000)
                metrics = page.evaluate("""() => ({
                  width: document.documentElement.scrollWidth,
                  viewport: window.innerWidth,
                  main: document.querySelector('main')?.scrollWidth || 0,
                  mainClient: document.querySelector('main')?.clientWidth || 0,
                })""")
                if metrics["width"] > metrics["viewport"] + 1:
                    errors.append("Dashboard: débordement horizontal sur mobile.")
                if metrics["main"] > metrics["mainClient"] + 1:
                    errors.append("Dashboard: contenu principal trop large sur mobile.")
                if not any(error.startswith("Dashboard:") for error in errors):
                    checks += 1
                    elapsed = time.perf_counter() - case_started
                    print(f"OK  mobile dashboard authentifié — {elapsed:.2f} s")
            except Exception as error:
                errors.append(f"Dashboard mobile authentifié: {error}")
        else:
            skipped += 1
            print("SKIP dashboard mobile authentifié (définir SAE_TEST_EMAIL et SAE_TEST_PASSWORD)")
        browser.close()

    elapsed = time.perf_counter() - run_started
    if errors:
        print(
            f"\nÉCHEC — {len(errors)} problème(s), {checks} page(s) vérifiée(s) "
            f"en {elapsed:.2f} s:",
            file=sys.stderr,
        )
        for error in errors:
            print(f"- {error}", file=sys.stderr)
        return 1
    print(
        f"\nSUCCÈS — {checks} page(s) mobile vérifiée(s), "
        f"{skipped} scénario(s) ignoré(s) en {elapsed:.2f} s."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
