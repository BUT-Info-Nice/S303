#!/usr/bin/env python3
"""Complete Playwright PAGE-01 checks for the homepage and its API states."""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path
from urllib.parse import urljoin, urlsplit

from ssh_manager import transfer_file

try:
    from playwright.sync_api import Page, sync_playwright
except ImportError as error:  # pragma: no cover - depends on optional browser-test extra
    raise SystemExit(
        "Playwright Python is missing. Install it with: "
        "python -m pip install -e '.[browser-test]' && "
        "python -m playwright install chromium"
    ) from error


HOME_OFFERS = {
    "hw-s": {
        "name": "HW-S",
        "type": "espace",
        "price": 5,
        "period": "mensuel",
        "espace_mo": 10,
        "courriels": 3,
        "bases": 0,
        "featured": False,
        "description": "Espace web de base",
    },
    "xxl": {
        "name": "XXL",
        "type": "espace",
        "price": 100,
        "period": "mensuel",
        "espace_mo": 1000,
        "courriels": 200,
        "bases": 5,
        "featured": True,
        "description": "Espace web haute capacité",
    },
    "sd-x": {
        "name": "SD-X",
        "type": "serveur",
        "price": 400,
        "period": "mensuel",
        "description": "Serveur dédié puissant",
    },
}


def clean(text: str) -> str:
    return " ".join(text.split())


def page_path(page: Page, locator) -> str:
    href = locator.get_attribute("href")
    return urlsplit(urljoin(page.url, href or "")).path


def format_number(page: Page, value: int | float) -> str:
    return page.evaluate(
        "value => Number(value).toLocaleString('fr-FR', {maximumFractionDigits: 2})",
        value,
    )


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
        help="Chemin de la capture pleine page.",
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
        help="Destination SCP directe.",
    )
    parser.add_argument(
        "--scp-port",
        type=int,
        default=int(os.getenv("SAE_SCREENSHOT_SSH_PORT", "22")),
        help="Port SSH pour la destination SCP (défaut : 22).",
    )
    parser.add_argument(
        "--no-transfer",
        action="store_true",
        help="Garder la capture localement sans transfert SSH/SCP.",
    )
    parser.add_argument(
        "--no-screenshots",
        action="store_true",
        help="N’effectuer aucune capture.",
    )
    args = parser.parse_args()
    if not 1 <= args.scp_port <= 65535:
        parser.error("Le port SCP doit être compris entre 1 et 65535.")

    output = Path(args.output).expanduser().resolve()
    if not args.no_screenshots:
        output.parent.mkdir(parents=True, exist_ok=True)

    started = time.perf_counter()
    errors: list[str] = []
    checks = 0
    mutations: list[str] = []

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        context = browser.new_context(viewport={"width": 1440, "height": 900})

        def watch_mutations(page: Page) -> None:
            page.on("pageerror", lambda error: errors.append(f"JavaScript : {error}"))
            page.on(
                "request",
                lambda request: mutations.append(
                    f"{request.method} {request.url}"
                )
                if request.method not in {"GET", "HEAD", "OPTIONS"}
                else None,
            )

        # Nominal state: live API, exact home-page offer records, display and CTAs.
        page = context.new_page()
        watch_mutations(page)
        response = page.goto(args.url, wait_until="domcontentloaded", timeout=45_000)
        if response is None or response.status >= 400:
            status = response.status if response else "no response"
            errors.append(f"Accueil inaccessible : HTTP {status}.")
        else:
            page.locator("main h1").wait_for(timeout=15_000)
            try:
                page.wait_for_function(
                    "document.querySelectorAll('#offers-grid .offer-card').length >= 3 "
                    "&& document.querySelector('#home-stats-status')?.hidden",
                    timeout=20_000,
                )
            except Exception:
                errors.append("Le catalogue nominal ou les statistiques ne terminent pas leur chargement.")

            heading = clean(page.locator("main h1").inner_text())
            if heading:
                checks += 1
                print(f"OK  titre principal : {heading}")
            else:
                errors.append("Titre principal absent ou vide.")

            for label, expected_path in (
                ("Voir les offres", "/offres.html"),
                ("Serveurs dédiés", "/serveurs.html"),
            ):
                link = page.get_by_role("link", name=label, exact=True).first
                if link.count() and link.is_visible() and page_path(page, link) == expected_path:
                    checks += 1
                    print(f"OK  CTA {label} → {expected_path}")
                else:
                    errors.append(f"CTA « {label} » absent, invisible ou cible incorrecte.")

            architecture = page.locator("main .sec-title").filter(has_text="Architecture & fiabilité")
            architecture_cards = page.locator("main .card.card-with-icon")
            if architecture.count() and architecture.first.is_visible() and architecture_cards.count() >= 4:
                checks += 1
                print(f"OK  architecture et fiabilité : {architecture_cards.count()} cartes")
            else:
                errors.append("Section Architecture & fiabilité incomplète (4 cartes attendues).")

            # Read the live GET response payload through the application's own API client.
            try:
                offers = page.evaluate("async () => await window.API.offers.list()")
                by_id = {str(offer.get("id")): offer for offer in offers}
                for offer_id, expected in HOME_OFFERS.items():
                    actual = by_id.get(offer_id)
                    if not actual:
                        errors.append(f"API nominale : offre attendue {offer_id!r} absente.")
                        continue
                    for field in ("type", "periode"):
                        if actual.get(field) != expected[field]:
                            errors.append(
                                f"Offre {offer_id}: {field}={actual.get(field)!r}, "
                                f"attendu {expected[field]!r}."
                            )
                    try:
                        if float(actual.get("prix_ht")) != expected["price"]:
                            errors.append(f"Offre {offer_id}: prix HT inattendu {actual.get('prix_ht')!r}.")
                    except (TypeError, ValueError):
                        errors.append(f"Offre {offer_id}: prix HT absent ou invalide.")
                    for field in ("name", "description"):
                        actual_value = actual.get("nom" if field == "name" else field)
                        if actual_value != expected[field]:
                            errors.append(
                                f"Offre {offer_id}: {field}={actual_value!r}, "
                                f"attendu {expected[field]!r}."
                            )
                    for field in ("espace_mo", "courriels", "bases"):
                        if field in expected and int(actual.get(field, -1)) != expected[field]:
                            errors.append(
                                f"Offre {offer_id}: {field}={actual.get(field)!r}, "
                                f"attendu {expected[field]}.")
                    if "featured" in expected:
                        featured = actual.get("featured") in (1, "1", True)
                        if featured != expected["featured"]:
                            errors.append(f"Offre {offer_id}: indicateur recommandée inattendu.")
                    if not any(error.startswith(f"Offre {offer_id}:") for error in errors):
                        checks += 1
                        print(
                            f"OK  API offre {offer_id} — {expected['price']} € HT/mois, "
                            f"{expected['description']}"
                        )

                    # Exact visible card lookup avoids relying on catalog order.
                    card = page.locator("#offers-grid .offer-card").filter(
                        has=page.get_by_text(expected["name"], exact=True)
                    )
                    if card.count() != 1:
                        errors.append(f"Accueil : carte visible pour {offer_id} absente ou dupliquée.")
                        continue
                    card_text = clean(card.inner_text())
                    if expected["description"] not in card_text:
                        errors.append(f"Carte {offer_id}: caractéristique/description absente.")
                    if "€ HT/mois" not in card_text:
                        errors.append(f"Carte {offer_id}: période mensuelle absente.")
                    shown_price = format_number(page, expected["price"])
                    if f"{shown_price} € HT/mois" not in card_text:
                        errors.append(f"Carte {offer_id}: prix/période affichés incorrects.")
                    is_featured = "featured" in (card.get_attribute("class") or "").split()
                    if is_featured != expected["featured"]:
                        errors.append(f"Carte {offer_id}: badge recommandation incorrect.")
                    features = [clean(text) for text in card.locator("li span").all_inner_texts()]
                    if expected["type"] == "espace":
                        required = [
                            f"{format_number(page, expected['espace_mo'])} Mo d'espace web",
                            f"{format_number(page, expected['courriels'])} adresses courriel",
                        ]
                        if expected["bases"]:
                            required.append(
                                f"{format_number(page, expected['bases'])} bases MySQL/PostgreSQL"
                            )
                        for feature in required:
                            if not any(feature in item for item in features):
                                errors.append(f"Carte {offer_id}: caractéristique manquante: {feature}.")
                    expected_cta = "Configurer" if expected["type"] == "serveur" else "Choisir"
                    expected_target = "/serveurs.html" if expected["type"] == "serveur" else "/client/login.html"
                    action = card.get_by_role("link", name=expected_cta, exact=True)
                    if action.count() != 1 or page_path(page, action) != expected_target:
                        errors.append(f"Carte {offer_id}: CTA « {expected_cta} » ou cible incorrecte.")
                    else:
                        checks += 1
                        print(f"OK  carte {offer_id} : prix, période, caractéristiques et CTA")

                # Stats must be derived from the complete active catalogue, not only the 3 home cards.
                spaces = [offer for offer in offers if offer.get("type") == "espace"]
                servers = [offer for offer in offers if offer.get("type") == "serveur"]
                sizes = [int(offer["espace_mo"]) for offer in spaces if int(offer.get("espace_mo") or 0) > 0]
                expected_stats = {
                    "stat-space-count": str(len(spaces)),
                    "stat-server-count": str(len(servers)),
                    "stat-space-range": (
                        f"De {format_number(page, min(sizes))} Mo à "
                        f"{format_number(page, max(sizes))} Mo" if sizes else "—"
                    ),
                    "stat-server-names": " · ".join(
                        str(offer.get("nom") or offer.get("name") or offer["id"])
                        for offer in servers
                    ) or "—",
                }
                for element_id, expected_text in expected_stats.items():
                    actual_text = clean(page.locator(f"#{element_id}").inner_text())
                    if actual_text != expected_text:
                        errors.append(
                            f"Statistique #{element_id}: {actual_text!r}, attendu {expected_text!r}."
                        )
                if not any(error.startswith("Statistique #") for error in errors):
                    checks += 1
                    print("OK  statistiques calculées depuis le catalogue API complet")
            except Exception as error:
                errors.append(f"Lecture ou vérification du catalogue API nominal impossible : {error}")

            # The backup mentions are informative/static, not a checkout or order action.
            backup = page.get_by_text("Sauvegarde quotidienne", exact=True)
            months = page.get_by_text("6 mois", exact=True)
            if backup.count() and months.count():
                backup_container = backup.first.locator("xpath=ancestor::*[self::div or self::section][1]")
                if backup_container.locator("a, button, form").count() == 0:
                    checks += 1
                    print("OK  sauvegarde présentée à titre informatif, sans action de commande")
                else:
                    errors.append("La mention de sauvegarde contient une action ou un formulaire inattendu.")
            else:
                errors.append("Mention de sauvegarde quotidienne ou de rétention de 6 mois absente.")

            # The tariff comparison table must agree with the same API records.
            for offer_id, expected in HOME_OFFERS.items():
                row = page.locator(f"#tariff-body tr[data-offer='{offer_id}']")
                if row.count() != 1:
                    errors.append(f"Tableau comparatif : ligne {offer_id} absente ou dupliquée.")
                    continue
                cells = [clean(value) for value in row.locator("td").all_inner_texts()]
                if not cells or expected["name"] not in cells[0]:
                    errors.append(f"Tableau comparatif {offer_id}: nom/formule incorrect.")
                if f"{expected['price']} €" not in clean(" ".join(cells)):
                    errors.append(f"Tableau comparatif {offer_id}: prix absent ou incorrect.")
                if "€ HT/mois" not in clean(" ".join(cells)):
                    errors.append(f"Tableau comparatif {offer_id}: période incorrecte.")
                checks += 1
                print(f"OK  tableau comparatif {offer_id}")

            page_height = page.evaluate("document.documentElement.scrollHeight")
            if not args.no_screenshots:
                page.screenshot(path=str(output), full_page=True, animations="disabled")
                print(f"Screenshot : {output} (1440 × {page_height} px)")

        # Failure state: mock only GET /api/offers; no production data is changed.
        error_page = context.new_page()
        watch_mutations(error_page)
        error_page.route(
            "**/api/offers",
            lambda route: route.fulfill(
                status=503,
                content_type="application/json",
                body=json.dumps({"error": "API simulée indisponible"}),
            ),
        )
        error_page.goto(args.url, wait_until="domcontentloaded", timeout=45_000)
        error_page.locator("#offers-grid [role='alert']").filter(
            has_text="Impossible de charger les offres depuis l’API."
        ).wait_for(timeout=15_000)
        if error_page.locator("#tariff-body").inner_text().find(
            "Impossible de charger le tableau comparatif depuis l’API."
        ) >= 0:
            checks += 1
            print("OK  état API en erreur — offres, tableau et statistiques signalés")
        else:
            errors.append("État API en erreur : message du tableau comparatif absent.")
        if "Statistiques indisponibles : l’API n’a pas pu être chargée." not in clean(
            error_page.locator("#home-stats-status").inner_text()
        ):
            errors.append("État API en erreur : message explicite pour les statistiques absent.")
        else:
            checks += 1

        # Empty catalog state: mock an empty but valid offers response.
        empty_page = context.new_page()
        watch_mutations(empty_page)
        empty_page.route(
            "**/api/offers",
            lambda route: route.fulfill(
                status=200,
                content_type="application/json",
                body=json.dumps({"offers": []}),
            ),
        )
        empty_page.goto(args.url, wait_until="domcontentloaded", timeout=45_000)
        empty_page.get_by_text("Aucune offre mise en avant disponible.", exact=True).wait_for(
            timeout=15_000
        )
        if "Aucune offre comparable disponible." in clean(empty_page.locator("#tariff-body").inner_text()):
            checks += 1
            print("OK  catalogue vide — messages explicites pour cartes et tableau")
        else:
            errors.append("Catalogue vide : message du tableau comparatif absent.")
        if clean(empty_page.locator("#stat-space-count").inner_text()) == "0" and clean(
            empty_page.locator("#stat-server-count").inner_text()
        ) == "0":
            checks += 1
        else:
            errors.append("Catalogue vide : statistiques d’espaces/serveurs non nulles.")

        browser.close()

    if mutations:
        errors.append(
            "Le parcours a émis des requêtes mutatives inattendues : " + "; ".join(mutations)
        )

    if args.no_screenshots:
        print("Captures ignorées (--no-screenshots).")
    elif args.no_transfer:
        print("Transfert SSH/SCP ignoré (--no-transfer); capture conservée localement.")
    elif args.ssh_profile:
        print(f"Transfert avec le profil SSH « {args.ssh_profile} » …")
        try:
            transfer_file(args.ssh_profile, output)
            print("Transfert SCP terminé.")
        except (ValueError, subprocess.CalledProcessError, FileNotFoundError) as error:
            errors.append(f"ÉCHEC du transfert SCP : {error}")
    elif args.scp_destination:
        print(f"Transfert SCP vers {args.scp_destination} …")
        try:
            subprocess.run(
                ["scp", "-P", str(args.scp_port), str(output), args.scp_destination],
                check=True,
            )
            print("Transfert SCP terminé.")
        except (subprocess.CalledProcessError, FileNotFoundError) as error:
            errors.append(f"ÉCHEC du transfert SCP : {error}")

    elapsed = time.perf_counter() - started
    if errors:
        print(
            f"\nÉCHEC — {len(errors)} problème(s), {checks} contrôle(s) réussi(s) "
            f"en {elapsed:.2f} s:",
            file=sys.stderr,
        )
        for error in errors:
            print(f"- {error}", file=sys.stderr)
        return 1
    print(f"SUCCÈS — {checks} contrôles PAGE-01 en {elapsed:.2f} s.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
