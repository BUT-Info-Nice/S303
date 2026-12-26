#!/usr/bin/env python3
"""Complete Playwright PAGE-02 checks for Offers/Tarification and API states."""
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


EXPECTED_OFFERS = {
    "hw-s": ("espace", "HW-S", 5, 10, 3, 0),
    "hw-l": ("espace", "HW-L", 10, 50, 10, 0),
    "hw-x": ("espace", "HW-X", 20, 100, 30, 0),
    "hw-xl": ("espace", "HW-XL", 50, 500, 100, 0),
    "hw-xxl": ("espace", "HW-XXL", 100, 1000, 200, 0),
    "sd-s": ("serveur", "SD-S", 200, 0, 0, 0),
    "sd-l": ("serveur", "SD-L", 300, 0, 0, 0),
    "sd-x": ("serveur", "SD-X", 400, 0, 0, 0),
    "sgbd-msql": ("base", "SGBD-MSQL", 10, 0, 0, 1),
    "sgbd-pgsql": ("base", "SGBD-PGSQL", 10, 0, 0, 1),
    "domaine": ("domaine", "Nom de domaine", 10, 0, 0, 0),
    "mail-lot": ("mail", "Envoi mails par lots", 5, 0, 0, 0),
}
FEATURED_IDS = ("hw-s", "hw-xxl", "sd-x")
EXPECTED_PERIODS = {offer_id: ("annuel" if offer_id == "domaine" else "mensuel") for offer_id in EXPECTED_OFFERS}


def period_suffix(offer_id: str) -> str:
    return "an" if EXPECTED_PERIODS[offer_id] == "annuel" else "mois"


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
    href = locator.get_attribute("href") or ""
    return urlsplit(urljoin(page.url, href)).path


def visible_text(page: Page) -> str:
    return clean(page.locator("body").inner_text())


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--base-url",
        default=os.getenv("SAE_BASE_URL", "http://dataminer.sae.fr"),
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
                if response.status >= 400
                and urlsplit(response.url).path != "/api/offers"
                and not (urlsplit(response.url).path == "/api/auth/me" and response.status == 401)
                else None,
            )

        page = context.new_page()
        observe(page)
        response = page.goto(urljoin(base_url, "offres"), wait_until="domcontentloaded", timeout=45_000)
        if response is None or response.status >= 400:
            status = response.status if response else "no response"
            errors.append(f"Route /offres inaccessible : HTTP {status}.")
        else:
            page.locator("main .sec-title").filter(has_text="Tarification").wait_for(timeout=15_000)
            page.wait_for_function(
                "document.querySelectorAll('#tariff-body tr[data-offer]').length >= 6 "
                "&& document.querySelectorAll('#offers-grid .offer-card').length >= 3",
                timeout=20_000,
            )
            if page.title() == "Tarification — DataMining":
                checks += 1
                print("OK  accès direct /offres, titre et contenu principal")
            else:
                errors.append(f"Titre /offres inattendu : {page.title()!r}.")

            # Shared shell, route reload, history, and local resources.
            for selector, label in (("header.topbar", "en-tête"), ("footer.site", "pied de page")):
                if page.locator(selector).count() and page.locator(selector).first.is_visible():
                    checks += 1
                    print(f"OK  {label} visible")
                else:
                    errors.append(f"/offres : {label} absent ou invisible.")
            cart_shortcut = page.locator("[data-cart-shortcut]")
            if cart_shortcut.count() == 1 and cart_shortcut.is_visible() and page.locator(".top-actions > [data-cart-shortcut] + .top-search").count() == 1:
                checks += 1
                print("OK  icône Panier visible immédiatement à gauche de la recherche")
            else:
                errors.append("Icône Panier absente, masquée ou mal positionnée dans l’en-tête.")
            page.reload(wait_until="domcontentloaded")
            page.locator("#tariff-body tr[data-offer]").first.wait_for(timeout=15_000)
            if page.title() == "Tarification — DataMining":
                checks += 1
                print("OK  rechargement direct /offres")

            primary_nav = page.locator("nav.primary-nav")
            if primary_nav.count() and primary_nav.get_by_role("link").count() >= 7:
                checks += 1
                print("OK  navigation principale et destinations présentes")
            else:
                errors.append("Navigation principale incomplète sur /offres.")
            if page.locator(".breadcrumb a").count() and page.locator(".breadcrumb .crumb-current").inner_text().strip() == "Tarification":
                checks += 1
                print("OK  fil d’Ariane Tarification")
            else:
                errors.append("Fil d’Ariane Tarification absent ou incorrect.")

            # Theme preference must toggle and persist on reload.
            original_theme = page.locator("html").get_attribute("data-theme") or "light"
            theme_button = page.locator("[data-theme-toggle]").first
            theme_button.click()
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
            theme_button = page.locator("[data-theme-toggle]").first
            theme_button.click()
            page.wait_for_function(
                "expected => document.documentElement.getAttribute('data-theme') === expected",
                arg=original_theme,
            )

            # The full active API catalogue is the source of truth for all categories,
            # card values, table rows, unit labels, and service-price badges.
            try:
                offers = page.evaluate("async () => await window.API.offers.list()")
                by_id = {str(offer.get("id")): offer for offer in offers}
                if len(offers) != len(by_id):
                    errors.append("API /offers : identifiants dupliqués dans le catalogue.")
                if set(by_id) != set(EXPECTED_OFFERS):
                    errors.append(
                        f"API /offers : IDs {sorted(by_id)}, attendus {sorted(EXPECTED_OFFERS)}."
                    )
                expected_categories = {item[0] for item in EXPECTED_OFFERS.values()}
                actual_categories = {str(offer.get("type")) for offer in offers}
                if actual_categories != expected_categories:
                    errors.append(
                        f"Catégories API {sorted(actual_categories)}, "
                        f"attendues {sorted(expected_categories)}."
                    )

                for offer_id, (kind, name, price, space, emails, databases) in EXPECTED_OFFERS.items():
                    offer = by_id.get(offer_id)
                    if not offer:
                        continue
                    values_ok = (
                        offer.get("type") == kind
                        and str(offer.get("nom")) == name
                        and str(offer.get("periode")) == EXPECTED_PERIODS[offer_id]
                        and float(offer.get("prix_ht", -1)) == price
                        and int(offer.get("espace_mo") or 0) == space
                        and int(offer.get("courriels") or 0) == emails
                        and int(offer.get("bases") or 0) == databases
                    )
                    if not values_ok:
                        errors.append(f"API offre {offer_id}: valeurs/catégorie/période inattendues.")
                    else:
                        checks += 1
                        print(f"OK  API {offer_id} — {kind}, {price} € HT/{period_suffix(offer_id)}")

                # Featured cards are a deliberate subset; verify exact data and CTA.
                cards = page.locator("#offers-grid .offer-card")
                card_ids_seen: set[str] = set()
                for card in cards.all():
                    name = clean(card.locator(".name").inner_text())
                    offer_id = next(
                        (oid for oid in FEATURED_IDS if by_id.get(oid, {}).get("nom") == name),
                        None,
                    )
                    if not offer_id:
                        errors.append(f"Carte d’offre inattendue ou sans référence API : {name!r}.")
                        continue
                    card_ids_seen.add(offer_id)
                    raw = by_id[offer_id]
                    text = clean(card.inner_text())
                    is_featured = "featured" in (card.get_attribute("class") or "").split()
                    expected_featured = raw.get("featured") in (1, "1", True)
                    if is_featured != expected_featured:
                        errors.append(f"Carte {offer_id}: badge recommandé incohérent avec l’API.")
                    price_text = f"{format_number(page, raw['prix_ht'])} € HT/{period_suffix(offer_id)}"
                    if price_text not in text:
                        errors.append(f"Carte {offer_id}: prix/période affiché incorrect.")
                    for feature in (str(raw.get("description") or ""),):
                        if feature and feature not in text:
                            errors.append(f"Carte {offer_id}: caractéristique {feature!r} absente.")
                    if offer_id in {"hw-s", "hw-xxl"}:
                        required = [
                            f"{format_number(page, raw['espace_mo'])} Mo d'espace web",
                            f"{format_number(page, raw['courriels'])} adresses courriel",
                        ]
                        if int(raw.get("bases") or 0) > 0:
                            required.append(
                                f"{format_number(page, raw['bases'])} bases MySQL/PostgreSQL"
                            )
                        for feature in required:
                            if not any(clean(feature) in clean(item) for item in card.locator("li span").all_inner_texts()):
                                errors.append(f"Carte {offer_id}: caractéristique absente: {feature}.")
                    expected_cta = "Configurer" if raw["type"] == "serveur" else "Choisir"
                    expected_path = "/serveurs.html" if raw["type"] == "serveur" else "/client/login.html"
                    action = card.get_by_role("link", name=expected_cta, exact=True)
                    if action.count() != 1 or resolved_path(page, action) != expected_path:
                        errors.append(f"Carte {offer_id}: CTA ou destination incorrecte.")
                    else:
                        checks += 1
                        print(f"OK  carte {offer_id}: prix, période, caractéristiques, CTA")
                if card_ids_seen != set(FEATURED_IDS):
                    errors.append(f"Cartes mises en avant {sorted(card_ids_seen)}, attendues {sorted(FEATURED_IDS)}.")

                # All comparable offers appear once in the table and match their API rows.
                expected_table_ids = {
                    oid for oid, offer in by_id.items() if offer.get("type") in {"espace", "serveur"}
                }
                table_rows = page.locator("#tariff-body tr[data-offer]")
                actual_table_ids = [row.get_attribute("data-offer") for row in table_rows.all()]
                if len(actual_table_ids) != len(set(actual_table_ids)) or set(actual_table_ids) != expected_table_ids:
                    errors.append(
                        f"Tableau comparatif IDs {actual_table_ids}, attendus {sorted(expected_table_ids)}."
                    )
                for row in table_rows.all():
                    offer_id = row.get_attribute("data-offer") or ""
                    raw = by_id.get(offer_id)
                    if not raw:
                        continue
                    cells = [clean(cell) for cell in row.locator("td").all_inner_texts()]
                    row_featured = "current" in (row.get_attribute("class") or "").split()
                    expected_featured = raw.get("featured") in (1, "1", True)
                    if row_featured != expected_featured:
                        errors.append(f"Ligne {offer_id}: badge recommandé incohérent avec l’API.")
                    if len(cells) != 6 or str(raw.get("nom")) not in cells[0]:
                        errors.append(f"Ligne {offer_id}: nombre de cellules ou nom incorrect.")
                        continue
                    if raw["type"] == "espace":
                        expected_cells = [
                            f"{format_number(page, raw.get('espace_mo') or 0)} Mo" if int(raw.get("espace_mo") or 0) > 0 else "—",
                            format_number(page, raw.get("courriels") or 0),
                            format_number(page, raw.get("bases") or 0),
                        ]
                    else:
                        expected_cells = ["Serveur dédié", "—", "—"]
                    if [compact_digits(cell) for cell in cells[1:4]] != [
                        compact_digits(cell) for cell in expected_cells
                    ]:
                        errors.append(f"Ligne {offer_id}: caractéristiques comparatives incorrectes.")
                    if f"{format_number(page, raw['prix_ht'])} € HT/{period_suffix(offer_id)}" not in cells[4]:
                        errors.append(f"Ligne {offer_id}: tarif/période incorrect.")
                    target = "/serveurs.html" if raw["type"] == "serveur" else "/client/login.html"
                    cta = row.get_by_role("link")
                    expected_label = "Configurer" if raw["type"] == "serveur" else "Choisir"
                    if cta.count() != 1 or clean(cta.inner_text()) != expected_label or resolved_path(page, cta) != target:
                        errors.append(f"Ligne {offer_id}: CTA/destination incorrecte.")
                if not any(error.startswith("Ligne ") or error.startswith("Tableau comparatif") for error in errors):
                    checks += 1
                    print(f"OK  tableau comparatif : {len(actual_table_ids)} lignes alignées avec l’API")

                # Page-level service categories and API-backed prices.
                subtitle = clean(page.locator("main .sec-sub").first.inner_text())
                if "TVA 20 % en sus" not in subtitle:
                    errors.append("Mention des prix HT et de la TVA 20 % absente.")
                else:
                    checks += 1
                    print("OK  mention tarifs HT et TVA 20 % en sus")
                for service_id in ("sgbd-msql", "sgbd-pgsql", "domaine"):
                    raw = by_id[service_id]
                    badge = page.locator(f"[data-offer-price='{service_id}']")
                    expected_badge = f"{format_number(page, raw['prix_ht'])} € HT/{period_suffix(service_id)}"
                    if badge.count() != 1 or clean(badge.inner_text()) != expected_badge:
                        errors.append(f"Service {service_id}: badge prix/période incorrect.")
                    else:
                        checks += 1
                        print(f"OK  prix du service {service_id}: {expected_badge}")
                if page.get_by_text("Par 1000", exact=True).count() == 0:
                    errors.append("Catégorie mail par lots absente.")
                elif not any(offer.get("id") == "mail-lot" for offer in offers):
                    errors.append("L’offre mail-lot attendue est absente de l’API.")
                else:
                    checks += 1
                    print("OK  catégorie mail par lots présente")

                visible = visible_text(page).lower()
                if "undefined" in visible or "nan" in visible:
                    errors.append("Valeur undefined/NaN visible dans la page Offres.")
                else:
                    checks += 1
                    print("OK  aucune valeur undefined/NaN visible")

                # Anonymous CTA still requests login; authenticated CTA adds one offer to the session cart.
                choose = page.locator("#offers-grid .offer-card").filter(
                    has=page.get_by_text("HW-S", exact=True)
                ).get_by_role("link", name="Choisir", exact=True)
                choose.focus()
                page.keyboard.press("Enter")
                page.wait_for_url("**/espace-client", timeout=10_000)
                page.locator("#login-form").wait_for(timeout=10_000)
                if page.title() == "Espace client — Connexion — DataMining":
                    checks += 1
                    print("OK  CTA Choisir au clavier → connexion, sans panier/commande")
                else:
                    errors.append("CTA Choisir ne mène pas à la connexion.")
                page.go_back(wait_until="domcontentloaded")
                page.wait_for_url("**/offres")
                page.locator("#offers-grid .offer-card").first.wait_for(timeout=10_000)
                page.go_forward(wait_until="domcontentloaded")
                page.wait_for_url("**/espace-client")
                page.locator("#login-form").wait_for(timeout=10_000)
                page.go_back(wait_until="domcontentloaded")
                page.wait_for_url("**/offres")
                page.locator("#offers-grid .offer-card").first.wait_for(timeout=10_000)
                checks += 1
                print("OK  historique précédent/suivant après CTA")

                authenticated_cart_posts: list[dict] = []
                page.route("**/api/auth/me", lambda route: route.fulfill(
                    status=200, content_type="application/json",
                    body=json.dumps({"client": {"id": 71, "nom": "Client test", "email": "client@example.test"}}),
                ))
                page.route("**/api/csrf", lambda route: route.fulfill(
                    status=200, content_type="application/json", body=json.dumps({"csrfToken": "test-csrf-token"}),
                ))
                def mock_cart_add(route):
                    if route.request.method == "POST":
                        authenticated_cart_posts.append(route.request.post_data_json)
                    route.fulfill(status=200, content_type="application/json", body=json.dumps({"cart": {"hw-s": {"offre_id": "hw-s", "qte": 1}}}))
                page.route("**/api/cart", mock_cart_add)
                choose = page.locator("#offers-grid .offer-card").filter(
                    has=page.get_by_text("HW-S", exact=True)
                ).get_by_role("link", name="Choisir", exact=True)
                choose.click()
                page.wait_for_url("**/espace-client/commande", timeout=10_000)
                page.locator("#cart-items").wait_for(timeout=10_000)
                badge = page.locator("[data-cart-count]")
                badge.wait_for(state="visible", timeout=10_000)
                if badge.inner_text().strip() == "1":
                    checks += 1
                    print("OK  badge panier affiche le nombre d’articles après ajout")
                else:
                    errors.append("Le badge panier n’affiche pas le nombre d’articles ajouté.")
                if len(authenticated_cart_posts) == 1 and authenticated_cart_posts[0].get("offreId") == "hw-s":
                    checks += 1
                    print("OK  client connecté : Choisir ajoute HW-S au panier et ouvre la commande")
                else:
                    errors.append(f"Choisir n’a pas ajouté l’offre attendue au panier: {authenticated_cart_posts!r}")
                page.go_back(wait_until="domcontentloaded")
                page.wait_for_url("**/offres")
                page.locator("#offers-grid .offer-card").first.wait_for(timeout=10_000)
                configure = page.locator("#offers-grid .offer-card").filter(
                    has=page.get_by_text("SD-X", exact=True)
                ).get_by_role("link", name="Configurer", exact=True)
                configure.click()
                page.wait_for_url("**/serveurs", timeout=10_000)
                page.locator("#servers-grid").wait_for(timeout=10_000)
                if page.title() == "Serveurs dédiés — DataMining":
                    checks += 1
                    print("OK  CTA Configurer → Serveurs dédiés, sans commande")
                else:
                    errors.append("CTA Configurer ne mène pas aux Serveurs dédiés.")
            except Exception as error:
                errors.append(f"Vérification du catalogue /offres impossible : {error}")

        # Missing/inactive case: the API's active-list contract omits inactive records.
        missing_page = context.new_page()
        observe(missing_page)
        # Build a deterministic active-list response that omits one unavailable offer.
        mock_payload = [
            {
                "id": oid,
                "type": spec[0],
                "nom": spec[1],
                "prix_ht": spec[2],
                "espace_mo": spec[3],
                "courriels": spec[4],
                "bases": spec[5],
                "periode": EXPECTED_PERIODS[oid],
                "featured": 1 if oid in {"hw-xxl", "sd-l"} else 0,
                "description": {
                    "hw-s": "Espace web 10 Mo · 3 boîtes mail · 1 domaine",
                    "hw-l": "Espace web 50 Mo · 10 boîtes mail · 1 domaine",
                    "hw-x": "Espace web 100 Mo · 30 boîtes mail · 1 domaine",
                    "hw-xl": "Espace web 500 Mo · 100 boîtes mail · 1 domaine",
                    "hw-xxl": "Espace web 1000 Mo · 200 boîtes mail · 1 domaine",
                    "sd-s": "Serveur dédié petit",
                    "sd-l": "Serveur dédié moyen", "sd-x": "Serveur dédié puissant",
                    "sgbd-msql": "Base de données MySQL — compte SGBD et accès phpMyAdmin",
                    "sgbd-pgsql": "Base de données PostgreSQL — compte SGBD dédié",
                    "domaine": ".fr / .com / .eu",
                    "mail-lot": "Par bloc de 1000",
                }[oid],
            }
            for oid, spec in EXPECTED_OFFERS.items()
            if oid != "hw-s"
        ]
        missing_page.route(
            "**/api/offers",
            lambda route: route.fulfill(
                status=200,
                content_type="application/json",
                body=json.dumps({"offers": mock_payload}),
            ),
        )
        missing_page.goto(urljoin(base_url, "offres"), wait_until="domcontentloaded", timeout=45_000)
        missing_page.locator("#tariff-body tr[data-offer]").first.wait_for(timeout=15_000)
        if missing_page.locator("#offers-grid .offer-card").filter(
            has=missing_page.get_by_text("HW-S", exact=True)
        ).count() == 0 and missing_page.locator("#tariff-body tr[data-offer='hw-s']").count() == 0:
            checks += 1
            print("OK  offre absente/inactive omise des cartes et du tableau")
        else:
            errors.append("Offre absente/inactive encore affichée.")
        if "undefined" in visible_text(missing_page).lower():
            errors.append("État offre absente/inactive : valeur undefined visible.")

        # API outage and empty API list are controlled browser mocks, never changes to DB.
        outage_page = context.new_page()
        observe(outage_page)
        outage_page.route(
            "**/api/offers",
            lambda route: route.fulfill(
                status=503,
                content_type="application/json",
                body=json.dumps({"error": "API simulée indisponible"}),
            ),
        )
        outage_page.goto(urljoin(base_url, "offres"), wait_until="domcontentloaded", timeout=45_000)
        outage_page.locator("#offers-grid [role='alert']").filter(
            has_text="Impossible de charger les offres depuis l’API."
        ).wait_for(timeout=15_000)
        table_error = "Impossible de charger le tableau comparatif depuis l’API."
        if table_error in clean(outage_page.locator("#tariff-body").inner_text()):
            checks += 1
            print("OK  panne API — cartes et tableau affichent des erreurs explicites")
        else:
            errors.append("Panne API : message d’erreur du tableau absent.")
        for service_id in ("sgbd-msql", "sgbd-pgsql", "domaine"):
            if clean(outage_page.locator(f"[data-offer-price='{service_id}']").inner_text()) != "Indisponible":
                errors.append(f"Panne API : prix du service {service_id} non signalé indisponible.")
        if all(
            clean(outage_page.locator(f"[data-offer-price='{service_id}']").inner_text()) == "Indisponible"
            for service_id in ("sgbd-msql", "sgbd-pgsql", "domaine")
        ):
            checks += 1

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
        empty_page.goto(urljoin(base_url, "offres"), wait_until="domcontentloaded", timeout=45_000)
        empty_page.get_by_text("Aucune offre mise en avant disponible.", exact=True).wait_for(timeout=15_000)
        if "Aucune offre comparable disponible." in clean(empty_page.locator("#tariff-body").inner_text()):
            checks += 1
            print("OK  catalogue vide — cartes et tableau ont des états explicites")
        else:
            errors.append("Catalogue vide : message du tableau absent.")
        if all(
            clean(empty_page.locator(f"[data-offer-price='{service_id}']").inner_text()) == "Indisponible"
            for service_id in ("sgbd-msql", "sgbd-pgsql", "domaine")
        ):
            checks += 1
        else:
            errors.append("Catalogue vide : services dépendants de l’API non signalés indisponibles.")

        # Responsive viewport sweep and common navigation focus checks on the real page.
        for width in (320, 375, 768, 1024, 1440):
            page.set_viewport_size({"width": width, "height": 900})
            page.goto(urljoin(base_url, "offres"), wait_until="domcontentloaded", timeout=45_000)
            page.wait_for_function(
                "document.querySelectorAll('#tariff-body tr[data-offer]').length >= 6",
                timeout=15_000,
            )
            overflow = page.evaluate(
                "document.documentElement.scrollWidth > document.documentElement.clientWidth + 1"
            )
            if overflow:
                errors.append(f"/offres : débordement document à {width}px.")
            else:
                checks += 1
                print(f"OK  viewport {width}px sans débordement document")

        unexpected_mutations = [entry for entry in mutations if "/api/cart" not in entry]
        if unexpected_mutations:
            errors.append("Requête mutative inattendue : " + "; ".join(unexpected_mutations))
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
    print(f"SUCCÈS — {checks} contrôles PAGE-02 en {elapsed:.2f} s; seul l’ajout panier simulé a été intercepté.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
