#!/usr/bin/env python3
"""Check key homepage content and save a full-page screenshot for review."""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path

from ssh_manager import transfer_file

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
        help="Page d’accueil à vérifier (ou définir SAE_BASE_URL).",
    )
    parser.add_argument(
        "--output",
        default="artifacts/homepage-full.png",
        help="Chemin du screenshot PNG à joindre au compte-rendu.",
    )
    transfer = parser.add_mutually_exclusive_group()
    transfer.add_argument(
        "--ssh-profile",
        default=os.getenv("SAE_SSH_PROFILE"),
        help="Profil défini par tests/browser/ssh_manager.py.",
    )
    transfer.add_argument(
        "--scp-destination",
        default=os.getenv("SAE_SCREENSHOT_DEST"),
        help="Destination SCP directe, ex. jojokes@100.64.0.1:/home/jojokes/.",
    )
    parser.add_argument(
        "--scp-port",
        type=int,
        default=int(os.getenv("SAE_SCREENSHOT_SSH_PORT", "22")),
        help="Port SSH pour la destination SCP directe (défaut : 22).",
    )
    parser.add_argument(
        "--no-transfer",
        action="store_true",
        help="Garder le screenshot local et terminer sans transfert SSH/SCP.",
    )
    parser.add_argument(
        "--no-screenshots",
        action="store_true",
        help="Vérifier le contenu sans créer ni transférer de screenshot.",
    )
    args = parser.parse_args()
    if not 1 <= args.scp_port <= 65535:
        parser.error("Le port SCP doit être compris entre 1 et 65535.")
    output = Path(args.output).expanduser().resolve()
    if not args.no_screenshots:
        output.parent.mkdir(parents=True, exist_ok=True)
    errors: list[str] = []
    checks = 0

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1440, "height": 900}, device_scale_factor=1)
        response = page.goto(args.url, wait_until="domcontentloaded", timeout=45_000)
        if response is None or response.status >= 400:
            browser.close()
            status = response.status if response else "aucune réponse HTTP"
            print(f"ÉCHEC — accueil inaccessible : HTTP {status}", file=sys.stderr)
            return 1

        page.locator("main h1").wait_for(timeout=15_000)
        page.wait_for_function(
            "!document.documentElement.hasAttribute('data-route-loading')", timeout=20_000
        )

        # Main title and hero actions.
        heading = page.locator("main h1").inner_text().strip()
        if not heading:
            errors.append("Titre principal absent ou vide.")
        else:
            checks += 1
            print(f"OK  titre principal : {heading}")

        for name in ("Voir les offres", "Serveurs dédiés"):
            action = page.get_by_role("link", name=name, exact=True).first
            try:
                action.wait_for(state="visible", timeout=5_000)
                if not action.get_attribute("href"):
                    errors.append(f"Appel à l’action « {name} » sans lien.")
                else:
                    checks += 1
                    print(f"OK  appel à l’action : {name}")
            except Exception:
                errors.append(f"Appel à l’action « {name} » absent ou invisible.")

        offers_title = page.locator("main .sec-title").filter(has_text="Offres")
        if offers_title.count() and offers_title.first.is_visible():
            try:
                page.wait_for_function(
                    "document.querySelectorAll('#offers-grid .offer-card').length > 0",
                    timeout=15_000,
                )
                checks += 1
                print(
                    "OK  offres affichées : "
                    f"{page.locator('#offers-grid .offer-card').count()} carte(s)"
                )
            except Exception:
                errors.append("La section Offres est présente, mais aucune offre n’a été rendue.")
        else:
            errors.append("Titre de section Offres absent ou invisible.")

        architecture = page.locator("main .sec-title").filter(has_text="Architecture & fiabilité")
        if architecture.count() and architecture.first.is_visible():
            cards = page.locator("main .card.card-with-icon")
            if cards.count() >= 4:
                checks += 1
                print(f"OK  architecture et fiabilité : {cards.count()} cartes")
            else:
                errors.append(f"Section architecture incomplète : {cards.count()} cartes visibles.")
        else:
            errors.append("Section Architecture & fiabilité absente ou invisible.")

        stats_title = page.locator("main .sec-title").filter(has_text="En chiffres")
        if stats_title.count() and stats_title.first.is_visible():
            stats = page.locator("main .stat")
            if stats.count() >= 3:
                checks += 1
                print(f"OK  statistiques : {stats.count()} indicateur(s)")
            else:
                errors.append(f"Section statistiques incomplète : {stats.count()} indicateur(s).")
        else:
            errors.append("Section En chiffres absente ou invisible.")

        page_height = page.evaluate("document.documentElement.scrollHeight")
        if not args.no_screenshots:
            # Visit the entire document to trigger lazy content before capturing evidence.
            stable = 0
            previous_height = 0
            while stable < 3:
                height = page.evaluate("document.documentElement.scrollHeight")
                step = 720
                for position in range(0, height + step, step):
                    page.evaluate("position => window.scrollTo(0, position)", position)
                    page.wait_for_timeout(120)
                page.wait_for_timeout(200)
                new_height = page.evaluate("document.documentElement.scrollHeight")
                stable = stable + 1 if new_height == previous_height else 0
                previous_height = new_height
            page.evaluate("window.scrollTo(0, 0)")
            page.wait_for_timeout(200)
            page.screenshot(path=str(output), full_page=True, animations="disabled")
            page_height = page.evaluate("document.documentElement.scrollHeight")
        browser.close()

    if args.no_screenshots:
        print("Captures ignorées (--no-screenshots).")
    else:
        print(f"Screenshot : {output} (1440 × {page_height} px)")
    if args.no_screenshots:
        pass
    elif args.no_transfer:
        print("Transfert SSH/SCP ignoré (--no-transfer); capture conservée localement.")
    elif args.ssh_profile:
        print(f"Transfert avec le profil SSH « {args.ssh_profile} » …")
        try:
            transfer_file(args.ssh_profile, output)
            print("Transfert SCP terminé.")
        except (ValueError, subprocess.CalledProcessError, FileNotFoundError) as error:
            print(f"ÉCHEC du transfert SCP : {error}", file=sys.stderr)
            return 1
    elif args.scp_destination:
        print(f"Transfert SCP vers {args.scp_destination} …")
        try:
            subprocess.run(
                ["scp", "-P", str(args.scp_port), str(output), args.scp_destination],
                check=True,
            )
            print("Transfert SCP terminé.")
        except (subprocess.CalledProcessError, FileNotFoundError) as error:
            print(f"ÉCHEC du transfert SCP : {error}", file=sys.stderr)
            return 1
    if errors:
        print(f"\nÉCHEC — {len(errors)} problème(s), {checks} contrôle(s) réussi(s):")
        for error in errors:
            print(f"- {error}", file=sys.stderr)
        return 1
    print(f"SUCCÈS — {checks} contrôles de la page d’accueil.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
