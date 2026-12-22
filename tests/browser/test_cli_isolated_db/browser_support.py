"""Local, API-mocked Playwright checks for dashboard UI cases CLI-02..CLI-08."""
from __future__ import annotations
import json
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit
import sys

BROWSER_DIR = Path(__file__).resolve().parents[1]
if str(BROWSER_DIR) not in sys.path:
    sys.path.insert(0, str(BROWSER_DIR))
from test_card_isolated_db.terminal import orange, red

try:
    from playwright.sync_api import Route, sync_playwright
except ImportError as error:
    raise SystemExit("Playwright requis : pip install playwright && python -m playwright install chromium") from error

class NotImplementedFeature(RuntimeError):
    """A matrix feature/entry point is not present in the interface."""


ROOT = Path(__file__).resolve().parents[3]
FRONT = ROOT / "projet/front"
CLIENT_ID = 817
DASHBOARD = {
    "client": {"id": CLIENT_ID, "nom": "Client CLI Test", "email": "cli-test@example.invalid",
               "telephone": "0601020304", "adresse": "12 rue du Test, Nice"},
    "stats": {"espace_utilise": 12, "espace_total": 100, "courriels_utilises": 2,
              "courriels_total": 10, "factures_impayees": 1},
    "services": [
        {"id": n, "client_id": CLIENT_ID, "nom": f"Service test {n}", "offre_id": "hw-s",
         "statut": "actif", "renouvellement": "2027-01-15"}
        for n in range(1, 8)
    ],
    "invoices": [{"id": 9182, "client_id": CLIENT_ID, "numero": "FACT-CLI-9182",
                  "date_emission": "2026-12-01", "echeance": "2026-12-31",
                  "montant_ttc": 12.0, "statut": "payee"}],
}
OFFERS = {"offers": [{"id": "hw-s", "nom": "HW-S"}]}


class QuietHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(FRONT), **kwargs)
    def translate_path(self, path):
        aliases = {
            "/espace-client": "client/login.html",
            "/espace-client/tableau-de-bord": "client/dashboard.html",
            "/espace-client/commande": "client/checkout.html",
            "/offres": "offres.html",
            "/contact": "contact.html",
        }
        mapped = aliases.get(urlsplit(path).path)
        return str(FRONT / mapped) if mapped else super().translate_path(path)
    def log_message(self, format, *args):
        pass


def check(ok: bool, message: str) -> None:
    if not ok:
        raise AssertionError(message)


def run_case(case: str) -> int:
    server = ThreadingHTTPServer(("127.0.0.1", 0), QuietHandler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base = f"http://127.0.0.1:{server.server_port}/"
    api_calls: list[str] = []
    pdf_requests: list[str] = []
    search_queries: list[str] = []
    dashboard_data = json.loads(json.dumps(DASHBOARD))
    if case == "CLI-13":
        dashboard_data["services"] = []
        dashboard_data["invoices"] = []
        dashboard_data["stats"] = {"espace_utilise": 0, "espace_total": 0,
                                    "courriels_utilises": 0, "courriels_total": 0,
                                    "factures_impayees": 0}
    elif case == "CLI-14":
        dashboard_data["services"] = [
            {"id": n, "client_id": CLIENT_ID, "nom": f"Espace {n}", "offre_id": "hw-s",
             "statut": "actif", "renouvellement": "2027-01-15",
             "ressource": json.dumps({"espace_mo": 10, "espace_utilise_mo": 0,
                                       "courriels": 3, "courriels_utilises": 0})}
            for n in (1, 2)
        ]
        dashboard_data["stats"].update({"espace_utilise": 0, "espace_total": 20,
                                        "courriels_utilises": 0, "courriels_total": 6})
    elif case == "CLI-15":
        dashboard_data["stats"]["factures_impayees"] = 2
        dashboard_data["invoices"] = [
            {"id": n, "client_id": CLIENT_ID, "numero": f"FACT-UNPAID-{n}",
             "date_emission": "2026-12-01", "echeance": "2026-12-31",
             "montant_ttc": 12, "statut": "impayee"}
            for n in (1, 2)
        ]
    elif case == "CLI-17":
        dashboard_data["stats"].update({"espace_utilise": None, "courriels_utilises": None})
    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(headless=True)
            context = browser.new_context(viewport={"width": 1365, "height": 900})
            page = context.new_page()

            def mock(route: Route) -> None:
                request = route.request
                path = urlsplit(request.url).path
                if not path.startswith("/api/"):
                    route.continue_()
                    return
                api_calls.append(request.method + " " + path)
                if path == "/api/dashboard":
                    if case == "CLI-16":
                        route.fulfill(status=401, content_type="application/json", body='{"error":"Session requise"}')
                    else:
                        route.fulfill(status=200, content_type="application/json", body=json.dumps(dashboard_data))
                elif path == "/api/offers":
                    route.fulfill(status=200, content_type="application/json", body=json.dumps(OFFERS))
                elif path == "/api/invoices":
                    route.fulfill(status=200, content_type="application/json", body=json.dumps({"invoices": dashboard_data["invoices"]}))
                elif path == "/api/search":
                    search_queries.append(request.url)
                    route.fulfill(status=200, content_type="application/json", body=json.dumps({"results": [{"label": "Service test 1", "keywords": "hosting espace", "href": "/offres"}]}))
                elif path == "/api/csrf":
                    route.fulfill(status=200, content_type="application/json", body='{"csrfToken":"cli-test-token"}')
                elif path == "/api/auth/logout":
                    route.fulfill(status=200, content_type="application/json", body='{"message":"ok"}')
                elif path == "/api/invoices/9182/pdf":
                    pdf_requests.append(request.method + " " + path)
                    route.fulfill(status=200, content_type="application/pdf", body=b"%PDF-1.4 isolated fixture")
                else:
                    route.fulfill(status=404, content_type="application/json", body='{"error":"Not found"}')

            context.route("**/api/**", mock)
            page.goto(base + "client/dashboard.html", wait_until="domcontentloaded")
            if case == "CLI-16":
                page.wait_for_url("**/espace-client*", timeout=10000)
                check("session=expired" in page.url, "la redirection n'indique pas l'expiration de session")
                check(page.locator("#login-form").count() == 1, "session expirée non redirigée vers la connexion")
                check(any(call == "GET /api/dashboard" for call in api_calls), "aucun appel dashboard n'a déclenché la protection")
                check("Client CLI Test" not in page.locator("body").inner_text(), "données client visibles sans session")
                browser.close()
                print("OK  CLI-16 — dashboard protégé, redirection 401 sans données client")
                return 0
            page.locator("#client-name").get_by_text("Client CLI Test").wait_for(timeout=10000)

            if case == "CLI-02":
                check(any(call == "GET /api/dashboard" for call in api_calls), "dashboard n'a pas appelé son API")
                check(page.locator("#client-email").inner_text().strip() == "cli-test@example.invalid", "e-mail client différent des données API")
                check("12" in page.locator("#storage-usage").inner_text() and "100" in page.locator("#storage-usage").inner_text(), "statistiques d'espace non liées à la réponse API")
                check("1" in page.locator("#unpaid-count").inner_text(), "statistique de factures impayées incorrecte")
            elif case == "CLI-03":
                if page.locator("[data-tab]").count() < 4:
                    raise NotImplementedFeature("un ou plusieurs onglets requis sont absents")
                for tab in ("overview", "services", "invoices", "settings"):
                    page.locator(f'[data-tab="{tab}"]').click()
                    check(page.locator(f'[data-tab="{tab}"]').get_attribute("class").find("active") >= 0, f"onglet {tab} non actif")
                    check(page.locator(f'[data-panel="{tab}"]').is_visible(), f"panneau {tab} masqué")
                    check(page.locator(".tab-panel:visible").count() == 1, "plusieurs panneaux visibles")
            elif case == "CLI-04":
                if page.locator("[data-sidebar-tab]").count() < 4:
                    raise NotImplementedFeature("navigation latérale incomplète")
                for tab in ("overview", "services", "invoices", "settings"):
                    page.locator(f'[data-sidebar-tab="{tab}"]').click()
                    check(page.locator(f'[data-sidebar-tab="{tab}"]').get_attribute("class").find("active") >= 0, f"lien latéral {tab} non actif")
                    check(page.locator(f'[data-tab="{tab}"]').get_attribute("class").find("active") >= 0, f"onglet {tab} non synchronisé")
            elif case == "CLI-05":
                rows = page.locator("#all-services-body tr")
                check(rows.count() == len(DASHBOARD["services"]), "nombre de services affichés incorrect")
                first = rows.nth(0).inner_text()
                check("Service test 1" in first and "HW-S" in first and "Actif" in first and "15/01/2027" in first, f"ligne service incorrecte: {first}")
            elif case == "CLI-06":
                catalogue_link = page.get_by_role("link", name="Nouveau service")
                if catalogue_link.count() == 0:
                    raise NotImplementedFeature("CTA « Nouveau service » absent")
                if not catalogue_link.get_attribute("href", timeout=3000).endswith("offres.html"):
                    raise NotImplementedFeature("CTA « Nouveau service » ne pointe pas vers le catalogue")
                catalogue_link.click()
                page.wait_for_url("**/offres.html", timeout=10000)
                check(urlsplit(page.url).path.endswith("/offres.html"), "le CTA ne conduit pas au catalogue")
                check(not any(call.split(" ", 1)[0] in {"POST", "PUT", "DELETE"} for call in api_calls), "le parcours a simulé une mutation")
            elif case == "CLI-07":
                if page.locator("#invoices-body").count() == 0:
                    raise NotImplementedFeature("panneau de factures absent")
                page.locator('[data-tab="invoices"]').click()
                row = page.locator("#invoices-body tr").first
                row.wait_for()
                visible = row.inner_text()
                invoices = page.evaluate("fetch('/api/invoices').then(r => r.json())")
                invoice = invoices["invoices"][0]
                status_label = {"payee": "payée", "impayee": "impayée", "en_attente": "en attente"}.get(invoice["statut"], invoice["statut"])
                check(invoice["numero"] in visible and "12" in visible and status_label in visible.lower(), f"facture affichée différente de l'API: {visible}")
            elif case == "CLI-08":
                if page.locator('#invoices-body a[href="/api/invoices/9182/pdf"]').count() == 0:
                    raise NotImplementedFeature("lien PDF de la facture absent")
                page.locator('[data-tab="invoices"]').click()
                with page.expect_popup() as popup_info:
                    with context.expect_event(
                        "response",
                        predicate=lambda response: "/api/invoices/9182/pdf" in response.url,
                        timeout=10000,
                    ) as pdf_response:
                        page.locator('#invoices-body a[href="/api/invoices/9182/pdf"]').click()
                popup = popup_info.value
                response_path = urlsplit(pdf_response.value.url).path
                check(response_path == "/api/invoices/9182/pdf", "requête du PDF envoyée vers une URL inattendue")
                check(not popup.is_closed(), "la fenêtre du PDF s'est fermée immédiatement")
                check(pdf_response.value.status == 200 and pdf_response.value.headers.get("content-type", "").startswith("application/pdf"), "réponse PDF incorrecte")
                check(pdf_requests == ["GET /api/invoices/9182/pdf"], "le bon PDF n'a pas été demandé")
            elif case == "CLI-09":
                page.locator('[data-tab="settings"]').click()
                expected = {"#set-name": DASHBOARD["client"]["nom"],
                            "#set-email": DASHBOARD["client"]["email"],
                            "#set-phone": DASHBOARD["client"]["telephone"],
                            "#set-address": DASHBOARD["client"]["adresse"]}
                for selector, value in expected.items():
                    field = page.locator(selector)
                    check(field.input_value() == value and field.get_attribute("readonly") is not None, f"coordonnée incorrecte ou modifiable: {selector}")
                support_link = page.locator('[data-panel="settings"] a[href*="contact.html"]')
                check(support_link.count() == 1 and "contactez le support" in support_link.inner_text().lower(), "lien de support absent")
            elif case == "CLI-10":
                page.locator("#logout-link").click()
                page.wait_for_url("**/espace-client", timeout=10000)
                check(page.locator("#login-form").count() == 1, "déconnexion sans retour à l'écran de connexion")
                check("POST /api/auth/logout" in api_calls, "requête de fermeture de session absente")
            elif case == "CLI-11":
                rows = page.locator("#dashboard-services-body tr")
                check(rows.count() == 5 and "Page 1 sur 2" in page.locator("#pg-range").inner_text(), "pagination initiale incorrecte")
                page.get_by_role("link", name="Page suivante").click()
                check(rows.count() == 2 and "Service test 6" in rows.nth(0).inner_text(), "page suivante incorrecte")
                page.get_by_role("link", name="Page précédente").click()
                check("Page 1 sur 2" in page.locator("#pg-range").inner_text(), "bouton page précédente incorrect")
                page.get_by_role("link", name="Dernière page").click()
                check("Page 2 sur 2" in page.locator("#pg-range").inner_text(), "bouton dernière page incorrect")
                page.get_by_role("link", name="Première page").click()
                check("Page 1 sur 2" in page.locator("#pg-range").inner_text(), "bouton première page incorrect")
            elif case == "CLI-12":
                search = page.locator("#global-search")
                if search.count() == 0:
                    raise NotImplementedFeature("champ de recherche globale absent")
                search.fill("service test")
                result = page.locator("#search-results .search-result")
                result.wait_for(timeout=5000)
                check(result.first.inner_text().startswith("Service test 1"), "résultat n'émane pas de l'API mockée")
                check(bool(search_queries) and "q=service%20test" in search_queries[-1], "requête globale /api/search manquante")
            elif case == "CLI-13":
                services_text = page.locator("#all-services-body").inner_text()
                invoices_text = page.locator("#invoices-body").inner_text()
                check("Aucun service rattaché" in services_text and "Service test" not in services_text, "état vide services incorrect")
                check("Aucune facture disponible" in invoices_text, "état vide factures absent")
            elif case == "CLI-14":
                check(page.locator("#all-services-body tr").count() == 2, "nombre d'espaces incorrect")
                check("0 / 20" in page.locator("#storage-usage").inner_text(), "allocation totale espace différente de l'API")
                check("0 / 6" in page.locator("#mail-usage").inner_text(), "allocation totale courriels différente de l'API")
            elif case == "CLI-15":
                warning = page.locator("#unpaid-warning")
                check(not warning.is_hidden(), "alerte impayés masquée")
                check("2 factures impayées" in warning.inner_text(), "compteur/alerte différent du nombre d'impayées API")
            elif case == "CLI-17":
                for selector in ("#storage-usage", "#mail-usage"):
                    check("Non disponible" in page.locator(selector).inner_text(), f"consommation absente pas signalée: {selector}")
                check("Consommation non communiquée par l’API" in page.locator("#storage-note").inner_text(), "note d'incertitude absente")
                check(page.locator("#storage-note .progress").count() == 0, "pourcentage de consommation inventé")
            else:
                raise ValueError("Cas CLI navigateur inconnu: " + case)
            browser.close()
        print(f"OK  {case} — contrôle navigateur exécuté avec API simulée et sans écriture DB")
        return 0
    except KeyboardInterrupt:
        print(f"INTERRUPTION {case} — arrêt demandé.", file=sys.stderr)
        return 130
    except NotImplementedFeature as error:
        print(orange(f"NON IMPLÉMENTÉ {case} — {error}", sys.stderr), file=sys.stderr)
        return 3
    except Exception as error:
        print(red(f"ÉCHEC {case} — {type(error).__name__}: {error}", sys.stderr), file=sys.stderr)
        return 1
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)
