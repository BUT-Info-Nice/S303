#!/usr/bin/env python3
"""Complete Playwright PAGE-04 checks for domains/mail and the availability form."""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
from urllib.parse import parse_qs, urljoin, urlsplit

try:
    from playwright.sync_api import Page, Route, sync_playwright
except ImportError as error:  # pragma: no cover - depends on optional browser-test extra
    raise SystemExit(
        "Playwright Python is missing. Install it with: "
        "python -m pip install -e '.[browser-test]' && "
        "python -m playwright install chromium"
    ) from error


EXPECTED_CATEGORIES = {"espace", "serveur", "base", "domaine", "mail"}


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
    domain_requests: list[str] = []

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        context = browser.new_context(viewport={"width": 1440, "height": 900})
        # Make the button's pending/disabled state observable without sleeping the test runner.
        context.add_init_script(
            """(() => {
              const realFetch = window.fetch.bind(window);
              window.fetch = (input, init) => {
                const url = typeof input === 'string' ? input : input.url;
                const isAvailability = url.includes('/api/services/domains/check?');
                return isAvailability
                  ? new Promise(resolve => setTimeout(() => resolve(realFetch(input, init)), 300))
                  : realFetch(input, init);
              };
            })();"""
        )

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
                and urlsplit(response.url).path not in {
                    "/api/offers",
                    "/api/services/domains/check",
                }
                else None,
            )

        def domain_mock(route: Route) -> None:
            name = parse_qs(urlsplit(route.request.url).query).get("name", [""])[0]
            domain_requests.append(name)
            if name == "disponible.fr":
                payload = {"name": name, "available": True, "price": 10, "period": "mensuel"}
                route.fulfill(status=200, content_type="application/json", body=json.dumps(payload))
            elif name == "pris.fr":
                payload = {"name": name, "available": False, "price": 10, "period": "mensuel"}
                route.fulfill(status=200, content_type="application/json", body=json.dumps(payload))
            elif name == '<img src=x onerror="alert(1)">.fr':
                # Return an untrusted string in the API payload to ensure it is never inserted as HTML.
                route.fulfill(
                    status=200,
                    content_type="application/json",
                    body=json.dumps({
                        "name": '<img src=x onerror="alert(1)">.fr',
                        "available": True,
                        "price": 10,
                        "period": "mensuel",
                    }),
                )
            else:
                message = (
                    "Extension de domaine invalide."
                    if name.endswith(".toolongextension")
                    else "Nom de domaine invalide."
                )
                route.fulfill(
                    status=400,
                    content_type="application/json",
                    body=json.dumps({"error": message}),
                )

        page = context.new_page()
        observe(page)
        xss_dialogs: list[str] = []

        def dismiss_test_dialog(dialog) -> None:
            xss_dialogs.append(dialog.message)
            dialog.dismiss()

        page.on("dialog", dismiss_test_dialog)
        page.route("**/api/services/domains/check**", domain_mock)
        response = page.goto(urljoin(base_url, "domaines"), wait_until="domcontentloaded", timeout=45_000)
        if response is None or response.status >= 400:
            status = response.status if response else "no response"
            errors.append(f"Route /domaines inaccessible : HTTP {status}.")
        else:
            page.locator("#domain-form").wait_for(timeout=15_000)
            page.wait_for_function(
                "Array.from(document.querySelectorAll('[data-domain-price]')).every(n => n.textContent.trim() !== '—')",
                timeout=20_000,
            )
            if page.title() == "Domaines & mail — DataMining":
                checks += 1
                print("OK  accès direct /domaines, titre et contenu principal")
            else:
                errors.append(f"Titre /domaines inattendu : {page.title()!r}.")

            for selector, label in (("header.topbar", "en-tête"), ("footer.site", "pied de page")):
                if page.locator(selector).count() and page.locator(selector).first.is_visible():
                    checks += 1
                    print(f"OK  {label} visible")
                else:
                    errors.append(f"/domaines : {label} absent ou invisible.")
            nav = page.locator("nav.primary-nav")
            if nav.count() and nav.get_by_role("link").count() >= 7:
                checks += 1
                print("OK  navigation principale présente")
            else:
                errors.append("Navigation principale absente ou incomplète.")
            if page.locator(".breadcrumb .crumb-current").inner_text().strip() == "Domaines & mail":
                checks += 1
                print("OK  fil d’Ariane Domaines & mail")
            else:
                errors.append("Fil d’Ariane Domaines & mail absent ou incorrect.")

            page.reload(wait_until="domcontentloaded")
            page.locator("#domain-form").wait_for(timeout=10_000)
            page.wait_for_function(
                "Array.from(document.querySelectorAll('[data-domain-price]')).every(n => n.textContent.trim() !== '—')",
                timeout=15_000,
            )
            checks += 1
            print("OK  rechargement direct /domaines")

            # Validate the active domain tariff and its displayed unit against GET /api/offers.
            try:
                offers = page.evaluate("async () => await window.API.offers.list()")
                categories = {str(offer.get("type")) for offer in offers}
                if not EXPECTED_CATEGORIES.issubset(categories):
                    errors.append(f"API catalogue : catégories absentes {sorted(EXPECTED_CATEGORIES - categories)}.")
                domain_offer = next((offer for offer in offers if offer.get("id") == "domaine"), None)
                if not domain_offer:
                    errors.append("API catalogue : offre domaine absente.")
                else:
                    price = format_number(page, domain_offer.get("prix_ht"))
                    period = "HT/mois" if domain_offer.get("periode") == "mensuel" else "HT/an" if domain_offer.get("periode") == "annuel" else "HT"
                    expected_badge = f"{price} € {period}"
                    badges = page.locator("[data-domain-price]")
                    actual_badges = [clean(item) for item in badges.all_inner_texts()]
                    if badges.count() != 3 or any(item != expected_badge for item in actual_badges):
                        errors.append(
                            f"Prix domaine attendu {expected_badge!r}, reçus {actual_badges!r}."
                        )
                    else:
                        checks += 1
                        print(f"OK  tarif domaine aligné sur l’API : {expected_badge}")
            except Exception as error:
                errors.append(f"Lecture/vérification du tarif domaine impossible : {error}")

            # Mail services must remain descriptive; the page must not claim mail was sent.
            body_text = clean(page.locator("main").inner_text())
            for phrase in ("Postfix/Dovecot", "Quota : ≤ 1 Go / boîte", "Envoi par lots", "Quota : ≤ 5 Mo / envoi", "Liste validée"):
                if phrase not in body_text:
                    errors.append(f"Service mail : mention attendue absente ({phrase}).")
            if all(phrase in body_text for phrase in ("Postfix/Dovecot", "Quota : ≤ 1 Go / boîte", "Envoi par lots", "Quota : ≤ 5 Mo / envoi", "Liste validée")):
                checks += 1
                print("OK  services mail et quotas informatifs")

            form = page.locator("#domain-form")
            input_field = page.locator("#domain-input")
            button = form.locator('button[type="submit"]')
            result = page.locator("#domain-result")

            # Empty and whitespace-only input are rejected locally; no API request is made.
            calls_before = len(domain_requests)
            for value in ("", "   \t  "):
                input_field.fill(value)
                button.click()
                if "Saisissez un nom de domaine." in clean(result.inner_text()):
                    checks += 1
                    print("OK  saisie vide/espaces refusée sans appel API")
                else:
                    errors.append("Saisie vide/espaces : message de validation absent.")
            if len(domain_requests) != calls_before:
                errors.append("Une entrée vide ou composée d’espaces a déclenché un appel API.")

            # Deterministic, intercepted API outcomes: free / already registered / invalid extension.
            scenarios = (
                ("disponible.fr", "Disponible — 10 € HT/mois"),
                ("pris.fr", "Ce nom de domaine n’est pas disponible."),
                ("test.toolongextension", "Vérification impossible : Extension de domaine invalide."),
            )
            for value, expected_message in scenarios:
                input_field.fill(value)
                if value == "disponible.fr":
                    input_field.press("Enter")
                else:
                    button.click()
                if not button.is_disabled() or clean(button.inner_text()) != "Vérification…":
                    errors.append(f"{value}: bouton non désactivé pendant l’appel.")
                else:
                    checks += 1
                    print(f"OK  {value}: bouton désactivé pendant la requête")
                page.get_by_text(expected_message, exact=True).wait_for(timeout=10_000)
                if button.is_disabled() or clean(button.inner_text()) != "Vérifier":
                    errors.append(f"{value}: bouton non réactivé après la réponse.")
                else:
                    checks += 1
                    print(f"OK  {value}: résultat attendu et bouton réactivé")

            # Submit an actual XSS-shaped input; a mocked API echoes an untrusted value.
            # Native dialogs are auto-dismissed and recorded so an execution cannot hang the run.
            xss_value = '<img src=x onerror="alert(1)">.fr'
            input_field.fill(xss_value)
            button.click()
            page.get_by_text("Disponible — 10 € HT/mois", exact=True).wait_for(timeout=10_000)
            result_html = result.inner_html().lower()
            xss_was_submitted = bool(domain_requests and domain_requests[-1] == xss_value)
            if (
                xss_was_submitted
                and result.locator("img,script,svg[onload]").count() == 0
                and "<img" not in result_html
                and not xss_dialogs
            ):
                checks += 1
                print("OK  charge XSS de test et contenu API rendu inertes")
            else:
                errors.append(
                    "Charge XSS : entrée non transmise, balisage actif rendu ou dialogue exécuté "
                    f"(requête={xss_was_submitted}, dialogs={xss_dialogs}, HTML={result_html!r})."
                )

            sql_value = "test' OR '1'='1.fr"
            input_field.fill(sql_value)
            button.click()
            page.get_by_text("Vérification impossible : Nom de domaine invalide.", exact=True).wait_for(timeout=10_000)
            if "undefined" not in clean(result.inner_text()).lower():
                checks += 1
                print("OK  charge SQL de test rejetée sans fuite")
            else:
                errors.append("Charge SQL : valeur undefined/fuite visible.")

            special_value = "bad!name.fr"
            input_field.fill(special_value)
            button.click()
            page.get_by_text("Vérification impossible : Nom de domaine invalide.", exact=True).wait_for(timeout=10_000)
            if domain_requests and domain_requests[-1] == special_value:
                checks += 1
                print("OK  caractères spéciaux rejetés avec un message explicite")
            else:
                errors.append("Caractères spéciaux : la valeur n’a pas été transmise au contrôle simulé.")

            # No successful check implies registration or purchase; only informational availability is shown.
            if page.get_by_role("button", name=re.compile("Réserver|Acheter|Commander", re.I)).count() == 0:
                checks += 1
                print("OK  aucun bouton de réservation/achat fictif")
            else:
                errors.append("Un bouton de réservation/achat fictif est présent.")

            # Main-page common controls: theme persistence and responsive document bounds.
            original_theme = page.locator("html").get_attribute("data-theme") or "light"
            theme = page.locator("[data-theme-toggle]").first
            theme.click()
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

        # Missing tariff and unavailable API are mocked; they never mutate the database.
        missing_price_page = context.new_page()
        observe(missing_price_page)
        missing_price_page.route(
            "**/api/offers",
            lambda route: route.fulfill(
                status=200,
                content_type="application/json",
                body=json.dumps({"offers": [{"id": "hw-s", "type": "espace", "nom": "HW-S", "prix_ht": 5, "periode": "mensuel"}]}),
            ),
        )
        missing_price_page.goto(urljoin(base_url, "domaines"), wait_until="domcontentloaded", timeout=45_000)
        missing_price_page.locator("#domain-api-status").filter(
            has_text="Le tarif des noms de domaine n’est pas disponible dans l’API."
        ).wait_for(timeout=15_000)
        if all(clean(text) == "Indisponible" for text in missing_price_page.locator("[data-domain-price]").all_inner_texts()):
            checks += 1
            print("OK  tarif domaine absent — badges indisponibles et message explicite")
        else:
            errors.append("Tarif absent : badges de domaine non signalés indisponibles.")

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
        outage_page.route(
            "**/api/services/domains/check**",
            lambda route: route.fulfill(
                status=503,
                content_type="application/json",
                body=json.dumps({"error": "Service momentanément indisponible."}),
            ),
        )
        outage_page.goto(urljoin(base_url, "domaines"), wait_until="domcontentloaded", timeout=45_000)
        outage_page.locator("#domain-api-status").filter(
            has_text="Tarifs indisponibles : l’API n’a pas pu être chargée."
        ).wait_for(timeout=15_000)
        if all(clean(text) == "Indisponible" for text in outage_page.locator("[data-domain-price]").all_inner_texts()):
            checks += 1
            print("OK  panne API tarifs — message et badges explicites")
        else:
            errors.append("Panne API tarifs : badges non signalés indisponibles.")
        outage_page.locator("#domain-input").fill("panne.fr")
        outage_page.get_by_role("button", name="Vérifier", exact=True).click()
        outage_page.get_by_text("Vérification impossible : Service momentanément indisponible.", exact=True).wait_for(timeout=10_000)
        if not outage_page.get_by_role("button", name="Vérification…", exact=True).count():
            checks += 1
            print("OK  panne API vérification : message explicite, bouton réactivé")
        else:
            errors.append("Panne API vérification : bouton resté désactivé.")

        # Responsive viewport sweep; no screenshots are produced by this PAGE script.
        page.goto(urljoin(base_url, "domaines"), wait_until="domcontentloaded", timeout=45_000)
        for width in (320, 375, 768, 1024, 1440):
            page.set_viewport_size({"width": width, "height": 900})
            overflow = page.evaluate(
                "document.documentElement.scrollWidth > document.documentElement.clientWidth + 1"
            )
            if overflow:
                errors.append(f"/domaines : débordement document à {width}px.")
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
    print(f"SUCCÈS — {checks} contrôles PAGE-04 en {elapsed:.2f} s; aucune action mutative.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
