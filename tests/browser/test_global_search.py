#!/usr/bin/env python3
"""Headless Playwright smoke test for positive global-search queries."""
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


SEARCH_CASES = {
    "domaine": ("Noms de domaine", "/domaines"),
    "serveur": ("Serveurs dédiés", "/serveurs"),
}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--base-url",
        default=os.getenv("SAE_BASE_URL", "http://datamining.sae.fr"),
        help="Site à tester (ou définir SAE_BASE_URL).",
    )
    args = parser.parse_args()
    base = args.base_url.rstrip("/") + "/"
    errors: list[str] = []
    checks = 0
    run_started = time.perf_counter()

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        page = browser.new_page()
        for query, (expected_label, expected_path) in SEARCH_CASES.items():
            case_started = time.perf_counter()
            try:
                page.goto(urljoin(base, "/"), wait_until="domcontentloaded", timeout=30_000)
                page.locator("#global-search").wait_for(state="visible", timeout=12_000)
                page.wait_for_function(
                    "!document.documentElement.hasAttribute('data-route-loading')",
                    timeout=12_000,
                )
                search = page.locator("#global-search")
                search.fill(query)
                page.wait_for_function(
                    "document.querySelectorAll('#search-results button.search-result').length > 0",
                    timeout=10_000,
                )
                results = page.locator("#search-results button.search-result")
                count = results.count()
                if count > 9:
                    errors.append(f"Recherche « {query} » : {count} résultats, maximum 9.")
                    continue

                first_label = results.first.locator("span").inner_text().strip()
                if first_label != expected_label:
                    errors.append(
                        f"Recherche « {query} » : premier résultat {first_label!r}, "
                        f"attendu {expected_label!r}."
                    )
                results.first.click()
                page.wait_for_url(f"**{expected_path}", timeout=12_000)
                page.wait_for_function(
                    "!document.documentElement.hasAttribute('data-route-loading')",
                    timeout=12_000,
                )
                if page.locator("#not-found-title").count():
                    errors.append(f"Recherche « {query} » : ouverture de la page 404.")
                else:
                    checks += 1
                    elapsed = time.perf_counter() - case_started
                    print(
                        f"OK  recherche « {query} » → {expected_label} → "
                        f"{expected_path} ({count} résultat(s)) — {elapsed:.2f} s"
                    )
            except Exception as error:
                errors.append(f"Recherche « {query} » : {error}")

        negative_query = "qzxv-introuvable-92741"
        negative_started = time.perf_counter()
        try:
            page.goto(urljoin(base, "/"), wait_until="domcontentloaded", timeout=30_000)
            search = page.locator("#global-search")
            search.wait_for(state="visible", timeout=12_000)
            search.fill(negative_query)
            empty_message = page.locator("#search-results .search-empty")
            empty_message.wait_for(state="visible", timeout=10_000)
            message = empty_message.inner_text()
            result_count = page.locator("#search-results button.search-result").count()
            if negative_query not in message or result_count:
                errors.append(
                    "Recherche sans résultat : message vide incorrect ou des résultats sont affichés."
                )
            else:
                checks += 1
                elapsed = time.perf_counter() - negative_started
                print(
                    f"OK  recherche sans résultat « {negative_query} » — {elapsed:.2f} s"
                )
        except Exception as error:
            errors.append(f"Recherche sans résultat « {negative_query} » : {error}")

        keyboard_started = time.perf_counter()
        try:
            page.goto(urljoin(base, "/"), wait_until="domcontentloaded", timeout=30_000)
            search = page.locator("#global-search")
            search.wait_for(state="visible", timeout=12_000)
            search.fill("domaine")
            page.wait_for_function(
                "document.querySelectorAll('#search-results button.search-result').length > 0",
                timeout=10_000,
            )
            search.press("ArrowDown")
            focused_result = page.evaluate(
                "document.activeElement.matches('#search-results button.search-result')"
            )
            if not focused_result:
                errors.append("WEB-06: Flèche bas ne place pas le focus sur le premier résultat.")
            page.keyboard.press("Enter")
            page.wait_for_url("**/domaines", timeout=12_000)
            page.wait_for_function(
                "!document.documentElement.hasAttribute('data-route-loading')",
                timeout=12_000,
            )
            checks += 1
            elapsed = time.perf_counter() - keyboard_started
            print(f"OK  recherche clavier Flèche bas + Entrée → /domaines — {elapsed:.2f} s")
        except Exception as error:
            errors.append(f"WEB-06, navigation au clavier: {error}")

        outside_started = time.perf_counter()
        try:
            page.goto(urljoin(base, "/"), wait_until="domcontentloaded", timeout=30_000)
            search = page.locator("#global-search")
            search.wait_for(state="visible", timeout=12_000)
            search.fill("serveur")
            page.wait_for_function(
                "document.querySelectorAll('#search-results button.search-result').length > 0",
                timeout=10_000,
            )
            page.locator("main h1").click()
            page.wait_for_function("document.querySelector('#search-results').hidden")
            checks += 1
            elapsed = time.perf_counter() - outside_started
            print(f"OK  fermeture des résultats au clic extérieur — {elapsed:.2f} s")
        except Exception as error:
            errors.append(f"WEB-06, fermeture au clic extérieur: {error}")
        browser.close()

    total = time.perf_counter() - run_started
    if errors:
        print(
            f"\nÉCHEC — {len(errors)} problème(s), {checks} contrôle(s) réussi(s) "
            f"en {total:.2f} s:",
            file=sys.stderr,
        )
        for error in errors:
            print(f"- {error}", file=sys.stderr)
        return 1
    print(f"\nSUCCÈS — {checks} contrôles de recherche en {total:.2f} s.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
