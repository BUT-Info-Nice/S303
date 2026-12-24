#!/usr/bin/env python3
"""Read-only Playwright regression tests for the checkout UI (API responses are fixtures).

This validates the real shipped HTML/JS but does not replace ORD/FACT tests against
an isolated backend or the full end-to-end test against a disposable application DB.
"""
from __future__ import annotations

import argparse
import json
import socket
import sys
import threading
import time
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from functools import partial

try:
    from playwright.sync_api import Route, sync_playwright
except ImportError as error:  # pragma: no cover
    raise SystemExit("Install: python -m pip install -e '.[browser-test]' && python -m playwright install chromium") from error

ROOT = Path(__file__).resolve().parents[2]
FRONT = ROOT / "projet/front"
CASES = ("REG-01", "REG-02", "REG-08", "REG-09", "REG-10", "REG-15", "REG-16")
OFFERS = [{"id": "hw-s", "nom": "HW-S", "prix_ht": 5.0, "type": "web", "actif": 1}]


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *_args) -> None:
        pass


def serve_front() -> tuple[ThreadingHTTPServer, str]:
    handler = partial(QuietHandler, directory=str(FRONT))
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, f"http://127.0.0.1:{server.server_port}"


def run_case(case: str, base: str) -> None:
    cart: dict[str, dict] = {}
    calls: list[tuple[str, str]] = []
    def api(route: Route) -> None:
        request = route.request
        path = request.url.split("?", 1)[0].removeprefix(base)
        if not path.startswith("/api/"):
            route.continue_()
            return
        calls.append((request.method, path))
        try:
            data = request.post_data_json or {}
        except Exception:
            data = {}
        if path == "/api/csrf":
            route.fulfill(status=200, content_type="application/json", body='{"csrfToken":"reg-fixture"}')
        elif path == "/api/offers":
            route.fulfill(status=200, content_type="application/json", body=json.dumps({"offers": OFFERS}))
        elif path == "/api/cart" and request.method == "GET":
            route.fulfill(status=200, content_type="application/json", body=json.dumps({"cart": cart}))
        elif path == "/api/cart" and request.method == "POST":
            if data.get("offreId") != "hw-s":
                route.fulfill(status=400, content_type="application/json", body='{"error":"Le client API doit envoyer offreId au format attendu."}')
                return
            cart["hw-s_fixture"] = {"offre_id": "hw-s", "qte": 1, "prix_ht": 5.0, "options": {}}
            route.fulfill(status=200, content_type="application/json", body=json.dumps({"cart": cart}))
        elif path == "/api/orders/quote":
            if not cart:
                route.fulfill(status=400, content_type="application/json", body='{"error":"Le panier est vide."}')
            else:
                route.fulfill(status=200, content_type="application/json", body=json.dumps({"quote": {
                    "items": [{"offre_id": "hw-s", "qte": 1, "total_ht": 5}],
                    "total_ht": 5, "tva": 1, "total_ttc": 6, "message": "Devis estimatif généré."}}))
        elif path == "/api/orders" and request.method == "POST":
            if not cart:
                route.fulfill(status=400, content_type="application/json", body='{"error":"Le panier est vide."}')
            elif case == "REG-10":
                route.fulfill(status=503, content_type="application/json", body='{"error":"Paiement simulé refusé."}')
            elif case == "REG-15":
                route.fulfill(status=409, content_type="application/json", body='{"error":"Le catalogue a changé; vérifiez votre panier."}')
            else:
                if case == "REG-09":
                    time.sleep(0.15)
                payload = {
                    "order": {"id": 42, "reference": "DM-REG00042", "total_ht": 5, "total_ttc": 6, "statut": "provisionnee"},
                    "services": [{"nom": "HW-S", "statut": "actif"}],
                    "invoice": {"numero": "F-2026-00042", "statut": "payee", "type": data.get("invoice_type", "ponctuelle")},
                    "message": "Paiement simulé : commande payée et services provisionnés automatiquement.",
                    "pdf_error": None,
                }
                cart.clear()
                route.fulfill(status=201, content_type="application/json", body=json.dumps(payload))
        else:
            route.fulfill(status=404, content_type="application/json", body='{"error":"Route fixture inconnue."}')

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        context = browser.new_context()
        context.route("**/api/**", api)
        page = context.new_page()
        try:
            page.goto(base + "/", wait_until="domcontentloaded", timeout=15_000)
            page.wait_for_function("!!window.SAERouter", timeout=8_000)
            page.evaluate("window.SAERouter.navigate('/espace-client/commande')")
            page.locator("#place-order").wait_for(state="visible", timeout=8_000)
            for selector in ("#add-offer", "#make-quote", "#place-order"):
                styles = page.locator(selector).evaluate("el => ({height: getComputedStyle(el).minHeight, display: getComputedStyle(el).display, radius: getComputedStyle(el).borderRadius})")
                assert styles["height"] == "42px" and styles["display"] == "inline-flex" and styles["radius"] == "10px", (selector, styles)
            # Exercise the generated SPA view, not only its standalone HTML source.
            page.locator("#invoice-type").wait_for(state="attached", timeout=3_000)
            # <option> elements are natively considered hidden by Playwright even
            # when present and selectable; wait for population, not visibility.
            page.wait_for_function("document.querySelectorAll('#offer-select option').length > 0", timeout=8_000)
            if case == "REG-01":
                page.locator("#add-offer").click()
                page.locator("#make-quote").click()
                page.locator("#quote-panel").wait_for(state="visible")
                quote = page.locator("#quote-details").inner_text()
                assert all(value in quote for value in ("5,00", "1,00", "6,00")), quote
                page.locator("#place-order").click()
                page.locator("#confirmation").wait_for(state="visible")
                summary = page.locator("#confirmation-details").inner_text()
                assert "DM-REG00042" in summary and "F-2026-00042" in summary and "actif" in summary, summary
                assert ("POST", "/api/orders/quote") in calls and ("POST", "/api/orders") in calls
            elif case == "REG-02":
                page.locator("#place-order").click()
                page.get_by_role("alert").wait_for(state="visible")
                assert "panier est vide" in page.get_by_role("alert").inner_text().lower()
                assert not page.locator("#confirmation").is_visible()
                assert sum(1 for method, path in calls if method == "POST" and path == "/api/orders") == 1
            elif case == "REG-08":
                page.locator("#add-offer").click()
                page.locator("#cart-items").get_by_text("hw-s", exact=False).wait_for()
                page.reload(wait_until="domcontentloaded")
                page.locator("#cart-items").get_by_text("hw-s", exact=False).wait_for()
                assert len(cart) == 1
            elif case == "REG-09":
                page.locator("#add-offer").click()
                page.locator("#cart-items").get_by_text("hw-s", exact=False).wait_for()
                page.evaluate("""() => { const b=document.querySelector('#place-order'); b.click(); b.click(); }""")
                page.locator("#confirmation").wait_for(state="visible")
                assert sum(1 for method, path in calls if method == "POST" and path == "/api/orders") == 1
            elif case == "REG-10":
                page.locator("#add-offer").click()
                page.locator("#cart-items").get_by_text("hw-s", exact=False).wait_for()
                page.locator("#place-order").click()
                page.get_by_role("alert").wait_for(state="visible")
                assert not page.locator("#confirmation").is_visible()
                assert page.locator("#place-order").is_enabled()
                assert len(cart) == 1
            elif case == "REG-15":
                # The order API reports a conflict if the catalogue changed after
                # the item entered the cart; the UI must show the error, not success.
                cart["hw-s_fixture"] = {"offre_id": "hw-s", "qte": 1, "prix_ht": 5.0}
                page.locator("#place-order").click()
                page.get_by_role("alert").wait_for(state="visible")
                assert "catalogue a changé" in page.get_by_role("alert").inner_text().lower()
                assert not page.locator("#confirmation").is_visible()
            elif case == "REG-16":
                page.locator("#add-offer").click()
                page.locator("#cart-items").get_by_text("hw-s", exact=False).wait_for()
                page.goto(base + "/offres.html", wait_until="domcontentloaded")
                page.go_back(wait_until="domcontentloaded")
                page.go_forward(wait_until="domcontentloaded")
                page.go_back(wait_until="domcontentloaded")
                page.locator("#cart-items").get_by_text("hw-s", exact=False).wait_for()
                assert len(cart) == 1 and not any(path == "/api/orders" for _, path in calls)
        finally:
            context.close()
            browser.close()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tests", nargs="+", choices=CASES, default=list(CASES))
    args = parser.parse_args()
    server, base = serve_front()
    failures: list[str] = []
    try:
        for case in args.tests:
            print(f"\n===== {case} UI fixture =====", flush=True)
            try:
                run_case(case, base)
                print(f"OK {case} — interface checkout / état d’erreur contrôlé")
            except Exception as error:
                failures.append(case)
                print(f"ÉCHEC {case} — {type(error).__name__}: {error}", file=sys.stderr)
    finally:
        server.shutdown()
        server.server_close()
    print("\nÉchecs REG UI : " + (", ".join(failures) if failures else "aucun"))
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
