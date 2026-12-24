"""Playwright checks for FACT-01..FACT-18; API responses are isolated fixtures."""
from __future__ import annotations
import json
import os
import subprocess
import sys
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

BROWSER_DIR = Path(__file__).resolve().parents[1]
if str(BROWSER_DIR) not in sys.path:
    sys.path.insert(0, str(BROWSER_DIR))
from test_card_isolated_db.terminal import orange, red

ROOT = Path(__file__).resolve().parents[3]
FRONT = ROOT / "projet/front"

class MissingUI(RuntimeError):
    pass

def check(ok: bool, message: str) -> None:
    if not ok:
        raise AssertionError(message)

class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(FRONT), **kwargs)
    def log_message(self, *_args):
        pass


def run(case: str) -> int:
    env = os.environ.copy()
    # Match the existing suite convention: use local sudo mysql instead of prompting
    # for TCP MySQL administrator credentials. Explicit env overrides remain honored.
    env.setdefault("CART_ADMIN_VIA_SUDO", "1")
    backend = subprocess.run(
        [sys.executable, str(ROOT / "tests/browser/test_cart_isolated_db.py"), "--case", case],
        cwd=ROOT, env=env, check=False,
    )
    backend_fixture_missing = backend.returncode == 3 and case in {"FACT-06", "FACT-08"}
    if backend.returncode and not backend_fixture_missing:
        return backend.returncode
    if backend_fixture_missing:
        print(orange(f"NON LIVRÉ {case} — pas de facture de référence dans la base réelle; contrôle UI/API simulé ci-dessous"), file=sys.stderr)
    # These cases have a real browser surface as well as backend integration assertions.
    if case not in {"FACT-01", "FACT-03", "FACT-05", "FACT-06", "FACT-08", "FACT-11", "FACT-13", "FACT-14", "FACT-15", "FACT-16", "FACT-17", "FACT-18"}:
        print(f"OK  {case} — contrôle backend terminé; scénario web correspondant absent ou non disponible")
        return 3 if backend_fixture_missing else 0
    try:
        from playwright.sync_api import Route, sync_playwright
    except ImportError:
        print("Playwright requis : pip install playwright && python -m playwright install chromium", file=sys.stderr)
        return 2
    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base = f"http://127.0.0.1:{server.server_port}"
    calls: list[tuple[str, str, dict]] = []
    cart = {}
    reminder_count = 0
    invoice = {"id": 9182, "client_id": 71, "type": "ponctuelle", "numero": "F-2026-9182", "statut": "payee", "montant_ht": "10.00",
               "montant_ttc": "12.00", "date_emission": "2026-12-20", "echeance": "2027-01-19",
               "pdf_path": None, "commande_id": 42}
    order_payload = {"order": {"id": 42, "reference": "DM-ABCD1234", "total_ht": "10.00",
                               "total_ttc": "12.00", "statut": "provisionnee"},
                     "services": [{"id": 17, "nom": "HW-S", "statut": "actif"}],
                     "invoice": invoice, "message": "Paiement simulé"}
    if case == "FACT-11":
        order_payload["pdf_error"] = "La facture est créée, mais son PDF n’a pas pu être généré."
    dashboard = {"client": {"id": 71, "nom": "FACT test", "email": "fact@example.invalid"},
                 "stats": {"factures_impayees": 0}, "services": [], "invoices": [invoice]}
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            context = browser.new_context(viewport={"width": 1365, "height": 900})
            page = context.new_page()
            def mock(route: Route):
                nonlocal reminder_count
                req = route.request
                path = urlsplit(req.url).path
                if not path.startswith("/api/"):
                    route.continue_(); return
                try: body = req.post_data_json or {}
                except Exception: body = {}
                calls.append((req.method, path, body))
                if path.startswith("/api/admin/") and req.headers.get("authorization") != "Bearer fact-fixture-admin":
                    route.fulfill(status=403, content_type="application/json", body='{"error":"Accès administrateur refusé."}')
                    return
                if path == "/api/csrf":
                    route.fulfill(status=200, content_type="application/json", body='{"csrfToken":"fact-fixture"}')
                elif path == "/api/offers":
                    route.fulfill(status=200, content_type="application/json", body=json.dumps({"offers":[{"id":"hw-s","nom":"HW-S","prix_ht":10}]}))
                elif path == "/api/cart" and req.method == "GET":
                    route.fulfill(status=200, content_type="application/json", body=json.dumps({"cart":cart}))
                elif path == "/api/cart" and req.method == "POST":
                    cart["hw-s"] = {"offre_id":"hw-s","qte":1,"prix_ht":10}
                    route.fulfill(status=200, content_type="application/json", body=json.dumps({"cart":cart}))
                elif path == "/api/orders/quote":
                    route.fulfill(status=200, content_type="application/json", body=json.dumps({"quote":{"items":[{"offre_id":"hw-s","qte":1,"total_ht":10}],"total_ht":10,"tva":2,"total_ttc":12,"message":"Estimation"}}))
                elif path == "/api/orders" and req.method == "POST":
                    cart.clear()
                    order_payload["invoice"]["type"] = body.get("invoice_type", "ponctuelle")
                    route.fulfill(status=201, content_type="application/json", body=json.dumps(order_payload))
                elif path == "/api/invoices/9182/send" and req.method == "POST":
                    route.fulfill(status=201, content_type="application/json", body=json.dumps({"notification":{"status":"recorded","recipient":"fact@example.invalid","event_id":"fixture-event"}}))
                elif path == "/api/admin/invoices":
                    second_invoice = {**invoice, "id": 9183, "numero": "F-2026-9183", "statut": "impayee", "montant_ttc": "48.00", "client_nom": "Autre client", "client_email": "autre@example.invalid", "rappel_count": 1}
                    route.fulfill(status=200, content_type="application/json", body=json.dumps({"invoices":[{**invoice,"client_nom":"FACT test","client_email":"fact@example.invalid","rappel_count":reminder_count}, second_invoice]}))
                elif path.endswith("/reminders") and path.startswith("/api/admin/invoices/"):
                    reminder_count += 1
                    route.fulfill(status=200, content_type="application/json", body=json.dumps({"invoice_id":9182,"rappel_count":reminder_count,"services_suspended":1 if reminder_count==3 else 0,"notification":"recorded"}))
                elif path.endswith("/status") and path.startswith("/api/admin/invoices/"):
                    invoice["statut"] = body.get("statut", "payee")
                    route.fulfill(status=200, content_type="application/json", body=json.dumps({"invoice":invoice,"pdf_regeneration_required":True}))
                elif path.endswith("/credits") and path.startswith("/api/admin/invoices/"):
                    route.fulfill(status=201, content_type="application/json", body=json.dumps({"credit":{"id":33,"facture_id":9182,"numero":"A-2026-0001","montant_ht":"5.00","montant_ttc":"6.00","motif":body.get("motif")}}))
                elif path == "/api/dashboard":
                    route.fulfill(status=200, content_type="application/json", body=json.dumps(dashboard))
                elif path == "/api/invoices":
                    route.fulfill(status=200, content_type="application/json", body=json.dumps({"invoices":[invoice]}))
                elif path == "/api/invoices/9182":
                    route.fulfill(status=200, content_type="application/json", body=json.dumps({"invoice":invoice}))
                elif path == "/api/invoices/9182/pdf":
                    route.fulfill(status=200, content_type="application/pdf", body=b"%PDF-1.4 FACT fixture\n%%EOF")
                else:
                    route.fulfill(status=404, content_type="application/json", body='{"error":"Not found"}')
            context.route("**/api/**", mock)
            if case in {"FACT-01", "FACT-03", "FACT-11", "FACT-16", "FACT-18"}:
                page.goto(base + "/client/checkout.html", wait_until="domcontentloaded")
                page.wait_for_function("document.querySelectorAll('#offer-select option').length > 0", timeout=8000)
                page.locator("#add-offer").click()
                page.locator("#cart-items").get_by_text("hw-s", exact=False).wait_for()
                if case == "FACT-03":
                    page.locator("#make-quote").click()
                    page.locator("#quote-panel").wait_for(state="visible")
                    quote = page.locator("#quote-details").inner_text()
                    check("10,00" in quote and "2,00" in quote and "12,00" in quote, "HT/TVA/TTC affichés incorrectement")
                    check(any(m == "POST" and path == "/api/orders/quote" for m,path,_ in calls), "clic devis sans requête API")
                elif case == "FACT-16":
                    for index, invoice_type in enumerate(("mensuelle", "ponctuelle", "annuelle")):
                        if index:
                            page.reload(wait_until="domcontentloaded")
                            page.wait_for_function("document.querySelectorAll('#offer-select option').length > 0", timeout=8000)
                            page.locator("#add-offer").click()
                            page.locator("#cart-items").get_by_text("hw-s", exact=False).wait_for()
                        page.locator("#invoice-type").select_option(invoice_type)
                        page.locator("#place-order").click()
                        page.locator("#confirmation").wait_for(state="visible", timeout=8000)
                        check(invoice_type in page.locator("#confirmation-details").inner_text(),
                              f"type facture {invoice_type} non affiché dans la confirmation")
                        order_calls = [call for call in calls if call[0] == "POST" and call[1] == "/api/orders"]
                        check(order_calls[-1][2].get("invoice_type") == invoice_type,
                              f"type facture {invoice_type} absent de la requête commande")
                else:
                    page.locator("#place-order").click()
                    page.locator("#confirmation").wait_for(state="visible", timeout=8000)
                    text = page.locator("#confirmation-details").inner_text()
                    check("DM-ABCD1234" in text and "F-2026-9182" in text and "payee" in text, "confirmation ne reflète pas commande/facture")
                    if case == "FACT-11":
                        check("PDF" in text and "Non généré" in text and "pas pu être généré" in text,
                              "l'échec PDF n'est pas explicitement présenté après création réussie")
                    check(any(m == "POST" and path == "/api/orders" for m,path,_ in calls), "confirmation sans POST commande")
                    if case == "FACT-18":
                        check("payee" in text and "F-2026-9182" in text, "réponse de création obsolète ou facture manquante")
            elif case == "FACT-05":
                page.goto(base + "/client/dashboard.html", wait_until="domcontentloaded")
                page.locator("#client-name").wait_for(timeout=8000)
                page.locator('[data-tab="invoices"]').click()
                row = page.locator("#invoices-body tr").first
                row.wait_for()
                check("F-2026-9182" in row.inner_text() and "12" in row.inner_text(), "liste facture différente de la réponse API")
                check(any(m == "GET" and path == "/api/dashboard" for m,path,_ in calls), "dashboard non chargé")
            elif case == "FACT-06":
                page.goto(base + "/client/dashboard.html", wait_until="domcontentloaded")
                page.locator("#client-name").wait_for(timeout=8000)
                detail = page.evaluate("fetch('/api/invoices/9182').then(async r => ({status:r.status, body:await r.json()}))")
                fields = {"id", "client_id", "numero", "montant_ht", "montant_ttc", "type", "statut", "date_emission", "echeance"}
                check(detail["status"] == 200 and fields.issubset(detail["body"].get("invoice", {})),
                      "réponse simulée du détail facture incomplète")
            elif case == "FACT-08":
                page.goto(base + "/client/dashboard.html", wait_until="domcontentloaded")
                page.locator("#client-name").wait_for(timeout=8000)
                page.locator('[data-tab="invoices"]').click()
                link = page.locator('#invoices-body a[href="/api/invoices/9182/pdf"]')
                if link.count() == 0: raise MissingUI("aucun lien PDF de facture dans l'interface")
                with page.expect_popup() as popup:
                    with context.expect_event("response", predicate=lambda r: "/api/invoices/9182/pdf" in r.url):
                        link.click()
                check(not popup.value.is_closed(), "visionneuse PDF fermée")
            elif case == "FACT-13":
                page.goto(base + "/client/dashboard.html", wait_until="domcontentloaded")
                page.locator("#client-name").wait_for(timeout=8000)
                page.locator('[data-tab="invoices"]').click()
                page.get_by_role("button", name="Envoyer par courriel").click()
                status = page.locator("#invoice-action-status")
                status.get_by_text("fact@example.invalid").wait_for(timeout=5000)
                check(any(m == "POST" and path == "/api/invoices/9182/send" for m,path,_ in calls),
                      "clic d'envoi facture absent de l'API")
            elif case in {"FACT-06", "FACT-14", "FACT-15", "FACT-17"}:
                page.goto(base + "/admin/factures.html", wait_until="domcontentloaded")
                page.locator("#admin-token").fill("fact-fixture-admin")
                page.locator("#load-invoices").click()
                page.locator("#admin-invoices tr").first.wait_for()
                if case == "FACT-06":
                    page.get_by_role("button", name="Voir le détail de la facture F-2026-9182").click()
                    dialog = page.get_by_role("dialog", name="Facture F-2026-9182")
                    dialog.wait_for(state="visible")
                    check("fact@example.invalid" in dialog.inner_text() and "12,00" in dialog.inner_text(),
                          "détail facture sans client ou montant TTC")
                    dialog.get_by_role("button", name="Fermer le détail").click()
                    check(not dialog.is_visible(), "dialogue de détail ne se ferme pas")
                elif case == "FACT-14":
                    page.locator("#invoice-status-filter").select_option("impayee")
                    check(page.locator("#admin-invoices tr").count() == 1 and "F-2026-9183" in page.locator("#admin-invoices").inner_text(),
                          "filtre statut impayée incorrect")
                    page.locator("#invoice-search").fill("FACT test")
                    check(page.locator("#admin-invoices").inner_text().strip() == "Aucune facture ne correspond à ces filtres.",
                          "recherche et statut combinés incorrectement")
                    page.get_by_role("button", name="Effacer").click()
                    check(page.locator("#admin-invoices tr").count() == 2, "réinitialisation des filtres incorrecte")
                    page.get_by_role("button", name="Relancer").first.click()
                    check(any(m == "POST" and path.endswith("/reminders") for m,path,_ in calls),
                          "bouton de relance sans POST admin")
                elif case == "FACT-15":
                    page.locator("#admin-invoices select").select_option("payee")
                    page.get_by_role("button", name="Mettre à jour").click()
                    check(any(m == "POST" and path.endswith("/status") and body.get("statut") == "payee" for m,path,body in calls),
                          "mise à jour de statut absente de l'API admin")
                else:
                    page.get_by_label("Motif de l’avoir").fill("Ajustement de test")
                    page.get_by_role("button", name="Émettre un avoir").click()
                    check(any(m == "POST" and path.endswith("/credits") and body.get("motif") == "Ajustement de test" for m,path,body in calls),
                          "formulaire d'avoir absent de l'API admin")
            else:
                unavailable = {
                    "FACT-02":"création de factures pour deux clients / formulaire multi-client absent",
                    "FACT-04":"échéance calculée automatiquement sans contrôle UI dédié",
                    "FACT-06":"écran de détail de facture absent",
                    "FACT-07":"formulaire de changement de client absent (contrôle API IDOR, pas interaction web)",
                    "FACT-09":"contrôle visuel/extraction du modèle PDF non exposé par l'interface",
                    "FACT-10":"action UI de régénération PDF absente",
                    "FACT-11":"aucun parcours UI de dégradation TCPDF absent",
                    "FACT-12":"champ pdf_path non exposé par l'interface",
                    "FACT-13":"formulaire/action d'envoi de facture absent",
                    "FACT-14":"écran de relance/suspension absent",
                    "FACT-15":"contrôle de statut paiement absent dans l'espace client",
                    "FACT-16":"sélecteur type/période de facture absent",
                    "FACT-17":"écran d'administration et formulaire d'avoir absent",
                }
                raise MissingUI(unavailable.get(case, "parcours non disponible"))
            browser.close()
        print(f"OK  {case} — interaction navigateur vérifiée avec réponses API simulées; aucune base créée")
        return 3 if backend_fixture_missing else 0
    except MissingUI as error:
        print(orange(f"NON LIVRÉ {case} — {error}", sys.stderr), file=sys.stderr)
        return 3
    except KeyboardInterrupt:
        print(f"INTERRUPTION {case} — arrêt demandé.", file=sys.stderr)
        return 130
    except Exception as error:
        print(red(f"ÉCHEC {case} — {type(error).__name__}: {error}", sys.stderr), file=sys.stderr)
        return 1
    finally:
        server.shutdown(); server.server_close(); thread.join(timeout=2)
