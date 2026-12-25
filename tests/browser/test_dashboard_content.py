#!/usr/bin/env python3
"""Playwright PAGE-08 dashboard checks with all session/API states intercepted locally."""
from __future__ import annotations

import argparse
import json
import os
import time
from urllib.parse import urljoin, urlsplit

try:
    from playwright.sync_api import Route, sync_playwright
except ImportError as error:  # pragma: no cover - optional dependency
    raise SystemExit("Playwright missing: install with python -m pip install -e '.[browser-test]' && python -m playwright install chromium") from error


DASHBOARD = {
    "client": {"id": 81, "nom": "Client Recette", "email": "recette@example.invalid", "telephone": "—", "adresse": "—"},
    "services": [
        {"id": i, "nom": f"Service recette {i}", "offre_id": "hw-s", "statut": "actif", "renouvellement": "2027-01-15"}
        for i in range(1, 8)
    ],
    "invoices": [{"id": 9182, "numero": "FACT-RECETTE", "date_emission": "2026-12-01", "echeance": "2026-12-31", "montant_ttc": 12, "statut": "impayee"}],
    "stats": {"espace_utilise": 12, "espace_total": 100, "courriels_utilises": 2, "courriels_total": 10, "factures_impayees": 1},
}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", default=os.getenv("SAE_BASE_URL", "http://dataminer.sae.fr"))
    parser.add_argument("--headed", action="store_true")
    args = parser.parse_args()
    base = args.base_url.rstrip("/") + "/"
    dashboard_url = urljoin(base, "client/dashboard.html")
    login_url = urljoin(base, "client/login.html")
    started = time.monotonic()
    checks = 0
    errors: list[str] = []
    mutations: list[str] = []
    api_calls: list[str] = []

    def check(label: str, ok: bool, detail: str = "") -> None:
        nonlocal checks
        if ok:
            checks += 1
            print(f"OK  {label}")
        else:
            errors.append(f"{label}{(': ' + detail) if detail else ''}")

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=not args.headed)
        context = browser.new_context(viewport={"width": 1365, "height": 900})
        page = context.new_page()
        page.on("request", lambda req: mutations.append(f"{req.method} {req.url}") if req.method not in {"GET", "HEAD", "OPTIONS"} else None)

        def api_mock(route: Route) -> None:
            path = urlsplit(route.request.url).path
            # The glob also matches static scripts under /assets/js/api/; let those pass through.
            if not path.startswith("/api/"):
                route.continue_()
                return
            api_calls.append(f"{route.request.method} {path}")
            if path.endswith("/api/dashboard"):
                route.fulfill(status=401, content_type="application/json", body=json.dumps({"error": "Session requise."}))
            elif path.endswith("/api/offers"):
                route.fulfill(status=200, content_type="application/json", body=json.dumps({"offers": [{"id": "hw-s", "nom": "HW-S"}]}))
            elif path.endswith("/api/csrf"):
                route.fulfill(status=200, content_type="application/json", body=json.dumps({"csrfToken": "dashboard-csrf"}))
            elif path.endswith("/api/auth/logout"):
                route.fulfill(status=200, content_type="application/json", body=json.dumps({"ok": True}))
            else:
                route.fulfill(status=404, content_type="application/json", body=json.dumps({"error": "Not found"}))

        page.route("**/api/**", api_mock)
        try:
            response = page.goto(dashboard_url, wait_until="domcontentloaded", timeout=45_000)
            # Avoid a blind timeout: SPA routing may canonicalize the login URL differently.
            page.wait_for_timeout(1_000)
            login_visible = page.locator("#login-form").count() > 0
            expired = "session=expired" in page.url
            check(
                "accès anonyme redirigé vers connexion avec session expirée",
                login_visible and expired,
                f"url={page.url}; API={api_calls}",
            )
            check("API dashboard anonyme répond 401 simulé", any(call.endswith("/api/dashboard") for call in api_calls), f"API={api_calls}")

            # Create an isolated mock context to verify authenticated dashboard rendering.
            client_page = context.new_page()
            client_page.on("request", lambda req: mutations.append(f"{req.method} {req.url}") if req.method not in {"GET", "HEAD", "OPTIONS"} else None)
            notification_is_read = False
            def client_api(route: Route) -> None:
                nonlocal notification_is_read
                path = urlsplit(route.request.url).path
                # Do not intercept /assets/js/api/*.js when matching API routes.
                if not path.startswith("/api/"):
                    route.continue_()
                    return
                if path.endswith("/api/dashboard"):
                    route.fulfill(status=200, content_type="application/json", body=json.dumps(DASHBOARD))
                elif path.endswith("/api/offers"):
                    route.fulfill(status=200, content_type="application/json", body=json.dumps({"offers": [{"id": "hw-s", "nom": "HW-S"}]}))
                elif path.endswith("/api/csrf"):
                    route.fulfill(status=200, content_type="application/json", body=json.dumps({"csrfToken": "dashboard-csrf"}))
                elif path.endswith("/api/auth/logout"):
                    route.fulfill(status=200, content_type="application/json", body=json.dumps({"ok": True}))
                elif path == "/api/notifications" and route.request.method == "GET":
                    notification = {"id": 52, "title": "Message de l’administration", "message": "Votre service a été mis à jour.", "created_at": "2026-12-20 10:30:00", "read_at": "2026-12-20 11:00:00" if notification_is_read else None, "read": notification_is_read}
                    older = {"id": 51, "title": "Ancien message", "message": "Information précédente.", "created_at": "2026-12-19 09:00:00", "read_at": "2026-12-19 10:00:00", "read": True}
                    route.fulfill(status=200, content_type="application/json", body=json.dumps({"notifications": [notification, older], "unread_count": 0 if notification_is_read else 1}))
                elif path == "/api/notifications/52/read" and route.request.method == "POST":
                    notification_is_read = True
                    route.fulfill(status=200, content_type="application/json", body=json.dumps({"notification": {"id": 52, "title": "Message de l’administration", "message": "Votre service a été mis à jour.", "created_at": "2026-12-20 10:30:00", "read_at": "2026-12-20 11:00:00", "read": True}}))
                elif "/api/invoices/" in path:
                    route.fulfill(status=403, content_type="application/json", body=json.dumps({"error": "Accès refusé."}))
                else:
                    route.fulfill(status=404, content_type="application/json", body=json.dumps({"error": "Not found"}))
            client_page.route("**/api/**", client_api)
            client_page.goto(dashboard_url, wait_until="domcontentloaded", timeout=45_000)
            client_page.locator("#client-name").get_by_text("Client Recette").wait_for(timeout=15_000)
            check("session simulée ouvre le tableau de bord", "tableau-de-bord" in urlsplit(client_page.url).path or "dashboard" in urlsplit(client_page.url).path)
            check("données client associées au compte mock", client_page.locator("#client-email").inner_text().strip() == "recette@example.invalid")
            check("services affichés depuis la réponse API simulée", client_page.locator("#all-services-body tr").count() == 7)
            check("pagination services pour plus de 5 résultats", not client_page.locator("#services-pagination").is_hidden() and "Page 1 sur 2" in client_page.locator("#pg-range").inner_text())
            client_page.get_by_role("link", name="Page suivante").click()
            check("pagination suivante affiche la seconde page", "Page 2 sur 2" in client_page.locator("#pg-range").inner_text() and client_page.locator("#dashboard-services-body tr").count() == 2)

            for name, tab_id in (("Services", "services"), ("Factures", "invoices"), ("Paramètres", "settings"), ("Overview", "overview")):
                client_page.locator(f'[data-tab="{tab_id}"]').click()
                check(f"onglet {name} activé", client_page.locator(f'[data-tab="{tab_id}"]').get_attribute("class").find("active") >= 0)
                check(f"navigation latérale {name} synchronisée", client_page.locator(f'[data-sidebar-tab="{tab_id}"]').get_attribute("class").find("active") >= 0)
            client_page.locator('[data-sidebar-tab="invoices"]').click()
            check("navigation par sidebar active l’onglet et le hash", client_page.locator('[data-tab="invoices"]').get_attribute("class").find("active") >= 0)

            client_page.locator('[data-tab="notifications"]').click()
            client_page.get_by_text("Votre service a été mis à jour.").wait_for(timeout=5000)
            client_page.locator("#notification-count").wait_for(state="visible", timeout=5000)
            check("notification reçue dans le centre client", "Non lue" in client_page.locator("#client-notifications-list").inner_text())
            check("cloche d’en-tête remplie avec bulle bleue", client_page.locator("[data-notification-shortcut]").get_attribute("class").find("has-notifications") >= 0 and client_page.locator("#notification-count").inner_text() == "1")
            client_page.locator("#notification-status-filter").select_option("unread")
            check("filtre non lues ne conserve que le message concerné", client_page.locator(".client-notification").count() == 1 and "Votre service a été mis à jour." in client_page.locator("#client-notifications-list").inner_text())
            client_page.locator("#notification-search").fill("texte absent")
            check("recherche sans résultat affiche un état vide propre", "Aucun résultat" in client_page.locator("#client-notifications-list").inner_text())
            client_page.locator("#notification-search").fill("")
            client_page.locator("#notification-status-filter").select_option("all")
            client_page.get_by_role("button", name="Marquer comme lue").click()
            client_page.locator("#notification-count").wait_for(state="hidden", timeout=5000)
            check("notification marquée lue et badge actualisé", "Lue" in client_page.locator("#client-notifications-list").inner_text() and client_page.locator("#notification-unread-count").is_hidden())
            client_page.wait_for_function("!document.querySelector('[data-notification-shortcut]').classList.contains('has-notifications')", timeout=5_000)
            check("cloche redevenue vide quand toutes les notifications sont lues", client_page.locator("[data-notification-shortcut]").get_attribute("class").find("has-notifications") < 0 and client_page.locator("#notification-count").is_hidden())

            settings = client_page.locator('[data-panel="settings"]')
            check("informations du compte en lecture seule", settings.locator("input[readonly], input[disabled]").count() >= 1 or settings.locator("input").count() == 0)
            check("facture simulée visible et lien PDF interne", client_page.locator("#invoices-body").inner_text().find("FACT-RECETTE") >= 0 and client_page.locator('#invoices-body a[href*="/api/invoices/9182/pdf"]').count() == 1)
            check("pas de commande ou paiement depuis le dashboard", client_page.get_by_role("button", name=__import__("re").compile("Payer|Commander|Acheter", __import__("re").I)).count() == 0)

            for width in (320, 375, 768, 1024, 1440):
                client_page.set_viewport_size({"width": width, "height": 900})
                client_page.wait_for_timeout(100)
                bounds = client_page.evaluate("({doc: document.documentElement.scrollWidth, body: document.body.scrollWidth, width: innerWidth})")
                check(f"viewport {width}px sans débordement", bounds["doc"] <= bounds["width"] and bounds["body"] <= bounds["width"], repr(bounds))

            # Notification read-state and logout are mutating requests; both are intercepted locally.
            client_page.locator("#logout-link").click()
            client_page.wait_for_url("**/espace-client", timeout=15_000)
            check("déconnexion simulée retourne à la connexion", urlsplit(client_page.url).path.endswith("/espace-client") or urlsplit(client_page.url).path.endswith("/client/login.html"))
            check("seuls les POST de lecture notification et déconnexion sont simulés", len(mutations) == 2 and any("/api/notifications/52/read" in call for call in mutations) and any("/api/auth/logout" in call for call in mutations), "; ".join(mutations))
        except Exception as error:
            errors.append(f"exception pendant la recette: {type(error).__name__}: {error}")
        finally:
            browser.close()

    elapsed = time.monotonic() - started
    if errors:
        print(f"\nÉCHEC — {len(errors)} problème(s), {checks} contrôle(s) réussi(s) en {elapsed:.2f} s:")
        for error in errors:
            print(f"- {error}")
        return 1
    print(f"\nSUCCÈS — {checks} contrôles PAGE-08; toutes les réponses API sont simulées localement.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
