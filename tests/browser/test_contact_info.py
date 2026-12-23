#!/usr/bin/env python3
"""Headless Playwright check for public contact details and unsupported contact methods."""
from __future__ import annotations

import argparse
import os
import re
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


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--base-url",
        default=os.getenv("SAE_BASE_URL", "http://datamining.sae.fr"),
        help="Site à tester (ou définir SAE_BASE_URL).",
    )
    args = parser.parse_args()
    base = args.base_url.rstrip("/") + "/"
    started = time.perf_counter()
    errors: list[str] = []
    checks = 0

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        page = browser.new_page()
        response = page.goto(urljoin(base, "/contact"), wait_until="domcontentloaded", timeout=30_000)
        if response is None or response.status >= 400:
            status = response.status if response else "aucune réponse HTTP"
            browser.close()
            print(f"ÉCHEC — page Contact inaccessible : {status}", file=sys.stderr)
            return 1

        page.locator("#contact-support-title").wait_for(timeout=12_000)
        page.wait_for_function(
            "!document.documentElement.hasAttribute('data-route-loading')", timeout=12_000
        )

        email_link = page.locator('a[href^="mailto:"]').filter(has_text="support@dataminer.sae.fr")
        if email_link.count() and email_link.first.is_visible():
            href = email_link.first.get_attribute("href") or ""
            if not href.startswith("mailto:support@dataminer.sae.fr"):
                errors.append(f"Adresse e-mail de support incorrecte : {href!r}.")
            else:
                checks += 1
                print("OK  adresse de support visible et lien mailto valide")
        else:
            errors.append("Adresse support@dataminer.sae.fr absente ou invisible.")

        weekday = page.locator(".contact-hours-label")
        hours = page.locator(".contact-hours")
        if weekday.count() and hours.count() and weekday.is_visible() and hours.is_visible():
            if weekday.inner_text().strip() != "Du lundi au vendredi":
                errors.append(f"Jours d’accueil inattendus : {weekday.inner_text()!r}.")
            elif hours.inner_text().strip() != "9 h – 18 h":
                errors.append(f"Horaires d’accueil inattendus : {hours.inner_text()!r}.")
            else:
                checks += 1
                print("OK  horaires lisibles : du lundi au vendredi, 9 h – 18 h")
        else:
            errors.append("Jours ou horaires d’accueil absents ou invisibles.")

        if page.locator('a[href^="tel:"]').count():
            errors.append("Un lien téléphonique non prévu est affiché sur Contact.")
        else:
            checks += 1
            print("OK  aucun lien téléphonique fictif")

        body_text = page.locator("body").inner_text()
        phone_pattern = re.compile(r"(?:\+33|0)[1-9](?:[ .-]?\d{2}){4}\b")
        if phone_pattern.search(body_text):
            errors.append("Un numéro de téléphone au format français est affiché sur Contact.")
        else:
            checks += 1
            print("OK  aucun numéro de téléphone fictif détecté")

        if page.locator("main form").count():
            errors.append("Un formulaire de contact simulé est affiché.")
        else:
            checks += 1
            print("OK  aucun formulaire de contact simulé")
        browser.close()

    elapsed = time.perf_counter() - started
    if errors:
        print(f"\nÉCHEC — {len(errors)} anomalie(s), {checks} contrôle(s) réussi(s) en {elapsed:.2f} s:")
        for error in errors:
            print(f"- {error}", file=sys.stderr)
        return 1
    print(f"\nSUCCÈS — {checks} contrôles Contact en {elapsed:.2f} s.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
