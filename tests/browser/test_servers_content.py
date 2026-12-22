#!/usr/bin/env python3
"""Complete Playwright PAGE-03 checks for dedicated servers and config modals."""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
from urllib.parse import urljoin, urlsplit

try:
    from playwright.sync_api import Page, sync_playwright
except ImportError as error:  # pragma: no cover - depends on optional browser-test extra
    raise SystemExit(
        "Playwright Python is missing. Install it with: "
        "python -m pip install -e '.[browser-test]' && "
        "python -m playwright install chromium"
    ) from error

EXPECTED_SERVERS = {
    "sd-s": ("SD-S", 200),
    "sd-l": ("SD-L", 300),
    "sd-x": ("SD-X", 400),
}


def clean(text: str) -> str:
    return " ".join(text.split())


def compact_digits(text: str) -> str:
    return re.sub(r"(?<=\d)\s+(?=\d)", "", clean(text))


def format_number(page: Page, value: int | float) -> str:
    return page.evaluate(
        "value => Number(value).toLocaleString('fr-FR', {maximumFractionDigits: 2})",
        value,
    )


def resolved_path(page: Page, locator) -> str:
    return urlsplit(urljoin(page.url, locator.get_attribute("href") or "")).path


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--base-url",
        default=os.getenv("SAE_BASE_URL", "http://datamining.sae.fr"),
        help="Origine du site de recette (ou définir SAE_BASE_URL).",
    )
    args = parser.parse_args()
    base_url = args.base_url.rstrip("/") + "/"
    started = time.perf_counter()
    checks = 0
    errors: list[str] = []
    mutations: list[str] = []

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        context = browser.new_context(viewport={"width": 1440, "height": 900})

        def observe(page: Page) -> None:
            page.on("pageerror", lambda error: errors.append(f"JavaScript : {error}"))
            page.on(
                "request",
                lambda request: mutations.append(f"{request.method} {request.url}")
                if request.method not in {"GET", "HEAD", "OPTIONS"}
                else None,
            )
            page.on(
                "requestfailed",
                lambda request: errors.append(
                    f"Ressource échouée : {request.method} {request.url} ({request.failure})."
                )
                if "ERR_ABORTED" not in (request.failure or "")
                else None,
            )
            page.on(
                "response",
                lambda response: errors.append(
                    f"Ressource HTTP {response.status} : {response.url}"
                )
                if response.status >= 400 and urlsplit(response.url).path != "/api/offers"
                else None,
            )

        page = context.new_page()
        observe(page)
        response = page.goto(urljoin(base_url, "serveurs"), wait_until="domcontentloaded", timeout=45_000)
        if response is None or response.status >= 400:
            status = response.status if response else "no response"
            errors.append(f"Route /serveurs inaccessible : HTTP {status}.")
        else:
            page.locator("main .sec-title").filter(has_text="Serveurs dédiés").first.wait_for(timeout=15_000)
            page.wait_for_function(
                "document.querySelectorAll('#servers-grid .offer-card').length === 3",
                timeout=20_000,
            )
            if page.title() == "Serveurs dédiés — DataMining":
                checks += 1
                print("OK  accès direct /serveurs, titre et contenu principal")
            else:
                errors.append(f"Titre /serveurs inattendu : {page.title()!r}.")

            for selector, label in (("header.topbar", "en-tête"), ("footer.site", "pied de page")):
                if page.locator(selector).count() and page.locator(selector).first.is_visible():
                    checks += 1
                    print(f"OK  {label} visible")
                else:
                    errors.append(f"/serveurs : {label} absent ou invisible.")
            nav = page.locator("nav.primary-nav")
            if nav.count() and nav.get_by_role("link").count() >= 7:
                checks += 1
                print("OK  navigation principale présente")
            else:
                errors.append("Navigation principale absente ou incomplète.")
            if page.locator(".breadcrumb .crumb-current").inner_text().strip() == "Serveurs dédiés":
                checks += 1
                print("OK  fil d’Ariane Serveurs dédiés")
            else:
                errors.append("Fil d’Ariane Serveurs dédiés absent ou incorrect.")

            page.reload(wait_until="domcontentloaded")
            page.locator("#servers-grid .offer-card").first.wait_for(timeout=15_000)
            if page.title() == "Serveurs dédiés — DataMining":
                checks += 1
                print("OK  rechargement direct /serveurs")

            # Verify the rendered list against the active offers API.
            try:
                all_offers = page.evaluate("async () => await window.API.offers.list()")
                servers = [offer for offer in all_offers if offer.get("type") == "serveur"]
                by_id = {str(offer.get("id")): offer for offer in servers}
                if len(servers) != len(by_id):
                    errors.append("API : identifiants d’offre serveur dupliqués.")
                if set(by_id) != set(EXPECTED_SERVERS):
                    errors.append(
                        f"API serveurs {sorted(by_id)}, attendus {sorted(EXPECTED_SERVERS)}."
                    )
                if any(offer.get("type") != "serveur" for offer in servers):
                    errors.append("API serveurs : une offre d’un autre type est présente.")
                for offer_id, (name, price) in EXPECTED_SERVERS.items():
                    offer = by_id.get(offer_id)
                    if not offer:
                        continue
                    if (
                        offer.get("nom") != name
                        or str(offer.get("periode")) != "mensuel"
                        or float(offer.get("prix_ht", -1)) != price
                    ):
                        errors.append(f"API {offer_id}: nom, prix ou période incorrect.")
                    else:
                        checks += 1
                        print(f"OK  API {offer_id} — {price} € HT/mois")

                cards = page.locator("#servers-grid .offer-card")
                rendered_ids: set[str] = set()
                for card in cards.all():
                    name = clean(card.locator(".name").inner_text())
                    offer_id = next(
                        (oid for oid, spec in EXPECTED_SERVERS.items() if spec[0] == name),
                        None,
                    )
                    if not offer_id or offer_id not in by_id:
                        errors.append(f"Carte serveur inattendue ou absente de l’API : {name!r}.")
                        continue
                    rendered_ids.add(offer_id)
                    offer = by_id[offer_id]
                    card_text = clean(card.inner_text())
                    expected_price = f"{format_number(page, offer['prix_ht'])} € HT/mois"
                    if expected_price not in card_text:
                        errors.append(f"Carte {offer_id}: prix/période affiché incorrect.")
                    featured = offer.get("featured") in (1, "1", True)
                    has_featured_class = "featured" in (card.get_attribute("class") or "").split()
                    if featured != has_featured_class:
                        errors.append(f"Carte {offer_id}: badge recommandé incohérent avec l’API.")
                    spec_rows = card.locator(".server-spec > div")
                    spec_values: dict[str, str] = {}
                    for item in spec_rows.all():
                        labels = item.locator("span").all_inner_texts()
                        if len(labels) >= 2:
                            spec_values[clean(labels[0])] = clean(labels[1])
                    for field, label, suffix in (
                        ("cpus", "Cœurs", ""),
                        ("ram_go", "RAM", " Go"),
                        ("stockage_go", "Stockage", " Go SSD"),
                    ):
                        raw_value = offer.get(field)
                        expected_value = (
                            format_number(page, raw_value) + suffix
                            if raw_value not in (None, "") and float(raw_value) > 0
                            else "Non renseigné"
                        )
                        if compact_digits(spec_values.get(label, "")) != compact_digits(expected_value):
                            errors.append(
                                f"Carte {offer_id}: ressource {label}={spec_values.get(label)!r}, "
                                f"attendu {expected_value!r}."
                            )
                    button = card.get_by_role("button", name="Configurer", exact=True)
                    if button.count() != 1 or button.get_attribute("data-server-config") != offer_id:
                        errors.append(f"Carte {offer_id}: bouton Configurer incorrect.")
                    else:
                        checks += 1
                        print(f"OK  carte {offer_id}: prix, ressources et CTA")
                if rendered_ids != set(EXPECTED_SERVERS):
                    errors.append(
                        f"Cartes rendues {sorted(rendered_ids)}, attendues {sorted(EXPECTED_SERVERS)}."
                    )

                # Exercise each card's modal and each dismissal path; do not continue to checkout.
                for index, offer_id in enumerate(EXPECTED_SERVERS):
                    card = page.locator("#servers-grid .offer-card").filter(
                        has=page.get_by_text(EXPECTED_SERVERS[offer_id][0], exact=True)
                    )
                    card.get_by_role("button", name="Configurer", exact=True).click()
                    modal = page.locator("#server-config-modal")
                    modal.wait_for(state="visible", timeout=5_000)
                    if all(
                        clean(value) == EXPECTED_SERVERS[offer_id][0]
                        for value in modal.locator("[data-server-name]").all_inner_texts()
                    ):
                        checks += 1
                        print(f"OK  modale {offer_id}: nom du serveur exact")
                    else:
                        errors.append(f"Modale {offer_id}: nom affiché incorrect.")
                    if index == 0:
                        modal.get_by_role("button", name="Annuler", exact=True).click()
                        modal.wait_for(state="hidden", timeout=3_000)
                        checks += 1
                        print(f"OK  Annuler ferme la modale {offer_id}")
                    elif index == 1:
                        modal.click(position={"x": 5, "y": 5})
                        modal.wait_for(state="hidden", timeout=3_000)
                        checks += 1
                        print(f"OK  clic sur le fond ferme la modale {offer_id}")
                    else:
                        page.keyboard.press("Escape")
                        modal.wait_for(state="hidden", timeout=3_000)
                        checks += 1
                        print(f"OK  Échap ferme la modale {offer_id}")

                # Test keyboard activation and history on a representative modal CTA.
                first_card = page.locator("#servers-grid .offer-card").filter(
                    has=page.get_by_text("SD-S", exact=True)
                )
                first_card.get_by_role("button", name="Configurer", exact=True).focus()
                page.keyboard.press("Enter")
                modal = page.locator("#server-config-modal")
                modal.wait_for(state="visible", timeout=5_000)
                proceed = modal.get_by_role("link", name="Continuer", exact=True)
                if resolved_path(page, proceed) != "/client/login.html":
                    errors.append("Modale : le lien Continuer ne cible pas la connexion.")
                else:
                    checks += 1
                    print("OK  Continuer cible Connexion")
                proceed.click()
                page.wait_for_url("**/espace-client", timeout=10_000)
                page.locator("#login-form").wait_for(timeout=10_000)
                if page.title() == "Espace client — Connexion — DataMining":
                    checks += 1
                    print("OK  Continuer mène à Connexion")
                else:
                    errors.append("Continuer n’a pas chargé la page Connexion.")
                page.go_back(wait_until="domcontentloaded")
                page.wait_for_url("**/serveurs")
                page.locator("#servers-grid .offer-card").first.wait_for(timeout=10_000)
                page.go_forward(wait_until="domcontentloaded")
                page.wait_for_url("**/espace-client")
                page.locator("#login-form").wait_for(timeout=10_000)
                page.go_back(wait_until="domcontentloaded")
                page.wait_for_url("**/serveurs")
                checks += 1
                print("OK  historique précédent/suivant après Continuer")
            except Exception as error:
                errors.append(f"Vérification des serveurs/modales impossible : {error}")

            # Theme preference persists through a reload.
            original_theme = page.locator("html").get_attribute("data-theme") or "light"
            theme_toggle = page.locator("[data-theme-toggle]").first
            theme_toggle.click()
            expected_theme = "dark" if original_theme == "light" else "light"
            page.wait_for_function(
                "expected => document.documentElement.getAttribute('data-theme') === expected",
                arg=expected_theme,
            )
            page.reload(wait_until="domcontentloaded")
            page.wait_for_function(
                "expected => document.documentElement.getAttribute('data-theme') === expected",
                arg=expected_theme,
            )
            checks += 1
            print("OK  thème basculé et conservé après rechargement")

        # API empty and API failure are intercepted; no backend state is modified.
        empty_page = context.new_page()
        observe(empty_page)
        empty_page.route(
            "**/api/offers",
            lambda route: route.fulfill(
                status=200,
                content_type="application/json",
                body=json.dumps({"offers": []}),
            ),
        )
        empty_page.goto(urljoin(base_url, "serveurs"), wait_until="domcontentloaded", timeout=45_000)
        empty_page.get_by_text("Aucun serveur dédié disponible actuellement.", exact=True).wait_for(timeout=15_000)
        checks += 1
        print("OK  catalogue serveur vide — message explicite")

        error_page = context.new_page()
        observe(error_page)
        error_page.route(
            "**/api/offers",
            lambda route: route.fulfill(
                status=503,
                content_type="application/json",
                body=json.dumps({"error": "API simulée indisponible"}),
            ),
        )
        error_page.goto(urljoin(base_url, "serveurs"), wait_until="domcontentloaded", timeout=45_000)
        error_page.locator("#servers-grid [role='alert']").filter(
            has_text="Impossible de charger les serveurs dédiés depuis l’API."
        ).wait_for(timeout=15_000)
        checks += 1
        print("OK  panne API — message explicite et aucun serveur simulé")

        # Responsive smoke across required widths; permitted inner overflow is not document overflow.
        page.goto(urljoin(base_url, "serveurs"), wait_until="domcontentloaded", timeout=45_000)
        for width in (320, 375, 768, 1024, 1440):
            page.set_viewport_size({"width": width, "height": 900})
            page.wait_for_function(
                "document.querySelectorAll('#servers-grid .offer-card').length === 3",
                timeout=15_000,
            )
            overflow = page.evaluate(
                "document.documentElement.scrollWidth > document.documentElement.clientWidth + 1"
            )
            if overflow:
                errors.append(f"/serveurs : débordement document à {width}px.")
            else:
                checks += 1
                print(f"OK  viewport {width}px sans débordement document")

        if mutations:
            errors.append("Requête mutative inattendue : " + "; ".join(mutations))
        browser.close()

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
    print(f"SUCCÈS — {checks} contrôles PAGE-03 en {elapsed:.2f} s; aucune action mutative.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
