#!/usr/bin/env python3
"""Capture a full-page screenshot after scrolling through the page (Playwright)."""
from __future__ import annotations

import argparse
import os
from pathlib import Path

try:
    from playwright.sync_api import sync_playwright
except ImportError as error:  # pragma: no cover - depends on optional browser-test extra
    raise SystemExit(
        "Playwright Python is missing. Install it with: "
        "python -m pip install -e '.[browser-test]' && "
        "python -m playwright install chromium"
    ) from error


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--url",
        default=os.getenv("SAE_BASE_URL", "http://datamining.sae.fr"),
        help="URL de la page à capturer (ou définir SAE_BASE_URL).",
    )
    parser.add_argument(
        "--output",
        default="artifacts/homepage-full.png",
        help="Fichier image de sortie (PNG).",
    )
    parser.add_argument("--width", type=int, default=1440, help="Largeur de la fenêtre.")
    parser.add_argument("--height", type=int, default=900, help="Hauteur de la fenêtre.")
    parser.add_argument(
        "--scroll-delay-ms",
        type=int,
        default=150,
        help="Pause après chaque défilement pour laisser la page se mettre à jour.",
    )
    args = parser.parse_args()

    if args.width < 320 or args.height < 320 or args.scroll_delay_ms < 0:
        parser.error("Largeur/hauteur doivent être >= 320 et le délai doit être >= 0.")

    output = Path(args.output).expanduser().resolve()
    output.parent.mkdir(parents=True, exist_ok=True)

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        page = browser.new_page(
            viewport={"width": args.width, "height": args.height},
            device_scale_factor=1,
        )
        response = page.goto(args.url, wait_until="domcontentloaded", timeout=45_000)
        if response is None or response.status >= 400:
            status = response.status if response else "aucune réponse HTTP"
            browser.close()
            raise SystemExit(f"Impossible de charger {args.url} : {status}")

        page.locator("main").wait_for(timeout=20_000)
        page.wait_for_function(
            "!document.documentElement.hasAttribute('data-route-loading')",
            timeout=20_000,
        )

        # Scroll in viewport-sized steps to trigger lazy rendering and image loading.
        previous_height = 0
        stable_rounds = 0
        while stable_rounds < 3:
            height = page.evaluate("document.documentElement.scrollHeight")
            step = max(250, int(args.height * 0.8))
            for position in range(0, height + step, step):
                page.evaluate("position => window.scrollTo(0, position)", position)
                page.wait_for_timeout(args.scroll_delay_ms)
            page.wait_for_timeout(args.scroll_delay_ms)
            new_height = page.evaluate("document.documentElement.scrollHeight")
            if new_height == previous_height:
                stable_rounds += 1
            else:
                stable_rounds = 0
            previous_height = new_height

        page.evaluate("window.scrollTo(0, 0)")
        page.wait_for_timeout(250)
        page.screenshot(path=str(output), full_page=True, animations="disabled")
        final_url = page.url
        final_height = page.evaluate("document.documentElement.scrollHeight")
        browser.close()

    print(f"Capture enregistrée : {output}")
    print(f"Page : {final_url}")
    print(f"Dimensions capturées : {args.width} × {final_height} px")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
