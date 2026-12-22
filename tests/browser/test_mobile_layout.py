#!/usr/bin/env python3
"""Headless Playwright responsive-layout check for phone or tablet viewports."""
from __future__ import annotations

import argparse
import os
import sys
import time
from pathlib import Path
from urllib.parse import urljoin

from ssh_manager import transfer_files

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
SCREENSHOT_PAGES = (
    "home",
    "offres",
    "serveurs",
    "domaines",
    "docs",
    "contact",
    "espace-client",
    "dashboard",
)


def capture_full_page(page, output: Path, delay_ms: int = 120) -> int:
    """Scroll through a mobile page to trigger lazy content, then save a full-height image."""
    previous_height = 0
    stable_rounds = 0
    step = max(250, int(page.viewport_size["height"] * 0.8))
    while stable_rounds < 2:
        height = page.evaluate("document.documentElement.scrollHeight")
        for position in range(0, height + step, step):
            page.evaluate("position => window.scrollTo(0, position)", position)
            page.wait_for_timeout(delay_ms)
        page.wait_for_timeout(delay_ms)
        new_height = page.evaluate("document.documentElement.scrollHeight")
        stable_rounds = stable_rounds + 1 if new_height == previous_height else 0
        previous_height = new_height
    page.evaluate("window.scrollTo(0, 0)")
    page.wait_for_timeout(150)
    page.screenshot(path=str(output), full_page=True, animations="disabled")
    return page.evaluate("document.documentElement.scrollHeight")


def screenshot_name(path: str) -> str:
    return "home" if path == "/" else path.strip("/").replace("/", "-")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--base-url",
        default=os.getenv("SAE_BASE_URL", "http://datamining.sae.fr"),
        help="Site à tester (ou définir SAE_BASE_URL).",
    )
    parser.add_argument("--width", type=int, default=375, help="Largeur viewport mobile.")
    parser.add_argument("--height", type=int, default=812, help="Hauteur viewport mobile.")
    parser.add_argument(
        "--screenshot-dir",
        type=Path,
        default=None,
        help="Dossier des captures pleine hauteur (défaut : artifacts/mobile ou artifacts/tablet).",
    )
    parser.add_argument(
        "--capture-pages",
        nargs="+",
        choices=SCREENSHOT_PAGES,
        default=list(SCREENSHOT_PAGES),
        metavar="PAGE",
        help=(
            "Pages à capturer/transférer (tests effectués sur toutes les pages). "
            "Ex. --capture-pages home contact dashboard"
        ),
    )
    parser.add_argument(
        "--ssh-profile",
        default=os.getenv("SAE_SSH_PROFILE"),
        help="Profil SSH facultatif pour transférer toutes les captures en lot.",
    )
    parser.add_argument(
        "--no-transfer",
        action="store_true",
        help="Garder toutes les captures localement et terminer sans transfert SSH/SCP.",
    )
    parser.add_argument(
        "--no-screenshots",
        action="store_true",
        help="Vérifier les pages sans les faire défiler ni enregistrer d’images.",
    )
    args = parser.parse_args()
    if args.width < 320 or args.height < 480:
        parser.error("Le viewport mobile doit mesurer au moins 320 × 480 px.")

    base = args.base_url.rstrip("/") + "/"
    viewport_label = (
        "mobile" if args.width <= 480 else "tablette" if args.width <= 900 else "desktop"
    )
    if args.screenshot_dir is None:
        args.screenshot_dir = Path("artifacts/mobile" if args.width <= 480 else "artifacts/tablet")
    args.screenshot_dir = args.screenshot_dir.expanduser().resolve()
    if not args.no_screenshots:
        args.screenshot_dir.mkdir(parents=True, exist_ok=True)
    screenshots: list[Path] = []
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
                if args.width <= 480 and multi_column:
                    errors.append(
                        f"{path}: grille(s) non empilée(s) sur mobile : {multi_column}."
                    )

                if not args.no_screenshots and screenshot_name(path) in args.capture_pages:
                    image_path = args.screenshot_dir / f"{screenshot_name(path)}.png"
                    page_height = capture_full_page(page, image_path)
                    screenshots.append(image_path)
                    print(
                        f"CAPTURE {path}: {image_path} "
                        f"({args.width} × {page_height} px, "
                        f"viewport {args.width} × {args.height})"
                    )
                if not any(error.startswith(f"{path}:") for error in errors):
                    checks += 1
                    elapsed = time.perf_counter() - case_started
                    print(
                        f"OK  {viewport_label} {path} — "
                        f"{args.width}×{args.height} px — {elapsed:.2f} s"
                    )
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
                page.wait_for_function(
                    "!document.documentElement.hasAttribute('data-route-loading')",
                    timeout=12_000,
                )
                metrics = page.evaluate("""() => ({
                  width: document.documentElement.scrollWidth,
                  viewport: window.innerWidth,
                  main: document.querySelector('main')?.scrollWidth || 0,
                  mainClient: document.querySelector('main')?.clientWidth || 0,
                  tabs: document.querySelector('.client-shell .nav-tabs')?.scrollWidth || 0,
                  tabsClient: document.querySelector('.client-shell .nav-tabs')?.clientWidth || 0,
                  tableOverflow: Array.from(document.querySelectorAll(
                    '.client-shell .tab-panel:not([hidden]) .card > div[style*="overflow-x"]'
                  )).some(el => el.scrollWidth > el.clientWidth + 1),
                  emptyRowHasColumnLabel: Array.from(document.querySelectorAll(
                    '.client-shell .tab-panel:not([hidden]) td[colspan]'
                  )).some(el => !['none', 'normal', '""'].includes(
                    getComputedStyle(el, '::before').content
                  )),
                })""")
                if metrics["width"] > metrics["viewport"] + 1:
                    errors.append("Dashboard: débordement horizontal sur mobile.")
                if metrics["main"] > metrics["mainClient"] + 1:
                    errors.append("Dashboard: contenu principal trop large sur mobile.")
                if args.width <= 480:
                    if metrics["tabs"] > metrics["tabsClient"] + 1:
                        errors.append("Dashboard: onglets rognés horizontalement sur mobile.")
                    if metrics["tableOverflow"]:
                        errors.append("Dashboard: le tableau mobile dépasse encore sa carte.")
                    if metrics["emptyRowHasColumnLabel"]:
                        errors.append("Dashboard: ligne vide avec une étiquette de colonne parasite.")
                if not args.no_screenshots and "dashboard" in args.capture_pages:
                    image_path = args.screenshot_dir / "dashboard.png"
                    page_height = capture_full_page(page, image_path)
                    screenshots.append(image_path)
                    print(
                        f"CAPTURE dashboard: {image_path} "
                        f"({args.width} × {page_height} px, "
                        f"viewport {args.width} × {args.height})"
                    )
                if not any(error.startswith("Dashboard:") for error in errors):
                    checks += 1
                    elapsed = time.perf_counter() - case_started
                    print(f"OK  {viewport_label} dashboard authentifié — {elapsed:.2f} s")
            except Exception as error:
                errors.append(f"Dashboard mobile authentifié: {error}")
        else:
            skipped += 1
            print("SKIP dashboard mobile authentifié (définir SAE_TEST_EMAIL et SAE_TEST_PASSWORD)")
        browser.close()

    if args.no_screenshots:
        print("Captures ignorées (--no-screenshots).")
    elif args.no_transfer:
        print("Transfert SSH/SCP ignoré (--no-transfer); captures conservées localement.")
    elif args.ssh_profile and screenshots:
        try:
            print(f"Transfert de {len(screenshots)} capture(s) via le profil SSH « {args.ssh_profile} »…")
            transfer_files(args.ssh_profile, screenshots)
            print("Transfert des captures terminé.")
        except Exception as error:
            errors.append(f"Transfert des captures par SSH : {error}")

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
        f"\nSUCCÈS — {checks} page(s) vérifiée(s) en {viewport_label} "
        f"({args.width}×{args.height}), {skipped} scénario(s) ignoré(s) "
        f"en {elapsed:.2f} s."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
