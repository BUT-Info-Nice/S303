#!/usr/bin/env python3
"""Read-only Playwright regression tests for the checkout UI (API responses are fixtures).

La page de commande est rendue côté serveur (`PageController` → `back/app/Views/pages/
checkout.php`) : elle n'existe pas comme fichier statique dans `projet/front`. Le test
lance donc un serveur PHP CLI sur un document root temporaire (assets du front copiés,
front controller en routeur), sans base de données : toutes les réponses `/api/**` sont
des fixtures interceptées par Playwright. Aucun schéma n'est créé ni modifié.

This validates the real shipped HTML/JS but does not replace ORD/FACT tests against
an isolated backend or the full end-to-end test against a disposable application DB.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import secrets
import shutil
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from urllib.error import URLError
from urllib.request import Request, urlopen

from headed_display import DisplayUnavailable, ensure_display
from test_card_isolated_db.terminal import orange

try:
    from playwright.sync_api import Route, sync_playwright
except ImportError as error:  # pragma: no cover
    raise SystemExit("Install: python -m pip install -e '.[browser-test]' && python -m playwright install chromium") from error

ROOT = Path(__file__).resolve().parents[2]
FRONT = ROOT / "projet/front"
BACK = ROOT / "projet/back"
FRONT_CONTROLLER = BACK / "public/index.php"
CASES = ("REG-01", "REG-02", "REG-08", "REG-09", "REG-10", "REG-15", "REG-16")
OFFERS = [{"id": "hw-s", "nom": "HW-S", "prix_ht": 5.0, "type": "web", "actif": 1}]
# Session simulée : le shell PHP interroge /api/auth/me et le compteur de notifications.
FIXTURE_CLIENT = {"id": 1, "nom": "Fixture REG", "email": "reg@example.invalid", "role": "client"}

ROUTER_PHP = """<?php
// Routeur du serveur PHP de test REG UI : assets du front, puis front controller.
$path = parse_url($_SERVER['REQUEST_URI'] ?? '/', PHP_URL_PATH) ?: '/';
if ($path !== '/' && is_file(__DIR__ . $path)) {
    return false; // le serveur CLI sert directement le fichier demandé
}
require __FRONT_CONTROLLER__;
"""


def free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def build_docroot(runtime: Path) -> Path:
    """Document root temporaire : assets du front copiés, front controller PHP en routeur."""
    docroot = runtime / "docroot"
    docroot.mkdir()
    for name in ("assets", "admin"):
        source = FRONT / name
        if source.is_dir():
            shutil.copytree(source, docroot / name, dirs_exist_ok=True)
    router = docroot / "router.php"
    router.write_text(
        ROUTER_PHP.replace("__FRONT_CONTROLLER__", repr(str(FRONT_CONTROLLER))),
        encoding="utf-8",
    )
    return docroot


def serve_front(php: str, runtime: Path) -> tuple[subprocess.Popen, str]:
    """Sert la page de commande réelle via PHP CLI, sans base de données."""
    port = free_port()
    sessions = runtime / "sessions"
    sessions.mkdir()
    docroot = build_docroot(runtime)
    env = {
        **os.environ,
        "APP_DEBUG": "0",
        "APP_KEY": secrets.token_hex(32),
        "INVOICE_DIR": str(runtime / "invoices"),
        "FACTURE_NOTIFICATION_DIR": str(runtime / "notifications"),
        "RATE_LIMIT_DIR": str(runtime / "rate-limits"),
        "PHP_CLI_SERVER_WORKERS": "4",
    }
    process = subprocess.Popen(
        [
            php,
            "-d",
            f"session.save_path={sessions}",
            "-d",
            f"error_log={runtime / 'php-error.log'}",
            "-d",
            "log_errors=1",
            "-S",
            f"127.0.0.1:{port}",
            "-t",
            str(docroot),
            str(docroot / "router.php"),
        ],
        cwd=str(BACK),
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    base = f"http://127.0.0.1:{port}"
    deadline = time.monotonic() + 20
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise RuntimeError(
                f"Le serveur PHP s'est arrêté au démarrage (code {process.returncode})."
            )
        try:
            with urlopen(Request(base + "/espace-client/commande"), timeout=2) as response:
                if response.status == 200:
                    return process, base
        except (URLError, OSError, TimeoutError):
            time.sleep(0.15)
    process.kill()
    log = runtime / "php-error.log"
    detail = log.read_text(encoding="utf-8", errors="replace")[-2000:] if log.exists() else ""
    raise RuntimeError("Page de commande indisponible après 20 s. Journal PHP: " + detail)


def stop_front(process: subprocess.Popen | None) -> None:
    if process is None or process.poll() is not None:
        return
    process.terminate()
    try:
        process.wait(timeout=5)
    except subprocess.TimeoutExpired:
        process.kill()
        process.wait(timeout=5)


def served_btn_display(base: str) -> str:
    """`display` de `.btn` dans la feuille réellement servie (chaîne vide si inconnu)."""
    try:
        with urlopen(Request(base + "/assets/css/design-system.css"), timeout=10) as response:
            css = response.read().decode("utf-8", errors="replace")
    except (URLError, OSError):
        return ""
    match = re.search(r"\.btn\s*\{[^}]*?display\s*:\s*([a-z-]+)", css)
    return match.group(1) if match else ""


def run_case(
    case: str,
    base: str,
    headless: bool = True,
    slow_mo: int = 0,
    css_btn_display: str = "",
) -> None:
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
        elif path == "/api/auth/me":
            body = json.dumps({"client": FIXTURE_CLIENT})
            route.fulfill(status=200, content_type="application/json", body=body)
        elif path == "/api/notifications":
            body = '{"notifications":[],"unread_count":0}'
            route.fulfill(status=200, content_type="application/json", body=body)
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
        browser = playwright.chromium.launch(headless=headless, slow_mo=slow_mo)
        context = browser.new_context()
        context.route("**/api/**", api)
        page = context.new_page()
        try:
            page.goto(base + "/espace-client/commande", wait_until="domcontentloaded", timeout=15_000)
            page.locator("#place-order").wait_for(state="visible", timeout=8_000)
            for selector in ("#add-offer", "#make-quote", "#place-order"):
                styles = page.locator(selector).evaluate("el => ({height: getComputedStyle(el).minHeight, display: getComputedStyle(el).display, radius: getComputedStyle(el).borderRadius})")
                # Contrat : taille et forme des actions du panier. `#add-offer` est un
                # élément de `.form-inline` (display:flex) : un élément flex est
                # « blockifié », donc `display: inline-flex` du design system est calculé
                # en `flex` par le navigateur. Les deux valeurs restent des conteneurs
                # flex, seul le mot-clé exact diffère : on ne l'impose pas.
                assert (
                    styles["height"] == "42px"
                    and styles["display"] in {"inline-flex", "flex"}
                    and styles["radius"] == "10px"
                ), (selector, styles, f"design-system.css .btn display={css_btn_display or 'inconnu'}")
            # Exercise the server-rendered checkout template and its page interactions.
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
                page.goto(base + "/offres", wait_until="domcontentloaded")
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
    parser.add_argument(
        "--headed",
        action="store_true",
        help="Afficher le navigateur (démonstration). Sans DISPLAY, relance sous `xvfb-run -a`.",
    )
    parser.add_argument(
        "--slow-mo", type=int, default=0, metavar="MS", help="Ralentir les actions Playwright."
    )
    args = parser.parse_args()
    try:
        wrapped = ensure_display(
            args.headed, echo=lambda message: print(f"    {message}", flush=True)
        )
    except DisplayUnavailable as error:
        message = (
            f"BLOQUÉ REG UI — --headed sans serveur graphique ({error}) : installez `xvfb` "
            "(`sudo apt install -y xvfb`) ou retirez --headed; aucune ressource créée."
        )
        print(orange(message, sys.stderr), file=sys.stderr)
        return 2
    if wrapped is not None:
        return wrapped
    php = shutil.which("php")
    if not php:
        message = (
            "BLOQUÉ REG UI — PHP CLI introuvable : la page de commande est rendue côté "
            "serveur (back/app/Views/pages/checkout.php), aucun schéma n'est créé."
        )
        print(orange(message, sys.stderr), file=sys.stderr)
        return 2
    runtime = Path(tempfile.mkdtemp(prefix="sae-reg-ui-"))
    process: subprocess.Popen | None = None
    failures: list[str] = []
    try:
        process, base = serve_front(php, runtime)
        css_btn_display = served_btn_display(base)
        for case in args.tests:
            print(f"\n===== {case} UI fixture =====", flush=True)
            try:
                run_case(
                    case,
                    base,
                    headless=not args.headed,
                    slow_mo=args.slow_mo,
                    css_btn_display=css_btn_display,
                )
                print(f"OK {case} — interface checkout / état d’erreur contrôlé")
            except Exception as error:
                failures.append(case)
                print(f"ÉCHEC {case} — {type(error).__name__}: {error}", file=sys.stderr)
    finally:
        stop_front(process)
        shutil.rmtree(runtime, ignore_errors=True)
    print("\nÉchecs REG UI : " + (", ".join(failures) if failures else "aucun"))
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
