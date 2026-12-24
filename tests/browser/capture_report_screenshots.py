#!/usr/bin/env python3
"""Capture full-page, scroll-triggered evidence for the SAE report.

This script captures the real application. It never submits an order unless
--place-order is explicitly supplied and the operator types the confirmation.
Credentials are requested interactively (hidden) or read from environment vars;
they are never written to the manifest.
"""
from __future__ import annotations

import argparse
import getpass
import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urljoin, urlsplit

try:
    from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
    from playwright.sync_api import sync_playwright
except ImportError as exc:
    raise SystemExit("Playwright absent. Installe-le avec: python -m pip install playwright && python -m playwright install chromium") from exc

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_OUTPUT = ROOT / "projet/tests-manuels/captures-rapport"
PUBLIC_ROUTES = {
    "accueil": "/",
    "offres": "/offres",
    "serveurs": "/serveurs",
    "domaines": "/domaines",
    "documentation": "/docs",
    "contact": "/contact",
    "connexion": "/espace-client",
    "inscription": "/inscription",
}
CLIENT_TABS = ("overview", "services", "invoices", "notifications", "settings")
ADMIN_SECTIONS = ("overview", "aging", "clients", "services", "catalog", "payments", "credits", "notifications", "campaigns", "databases", "audit")
MAX_FILES_PER_FOLDER = 20


def artifact_path(root: Path, category: str, filename: str) -> Path:
    """Allocate an output file in a category folder capped at 20 direct files."""
    category_dir = root / safe_filename(category)
    category_dir.mkdir(parents=True, exist_ok=True)
    target_dir = category_dir
    part = 1
    while sum(1 for item in target_dir.iterdir() if item.is_file()) >= MAX_FILES_PER_FOLDER:
        part += 1
        target_dir = category_dir / f"part-{part:02d}"
        target_dir.mkdir(exist_ok=True)
    return target_dir / filename


def safe_url(value: str) -> str:
    """Keep origin/path only; exclude query strings and fragments from evidence metadata."""
    parsed = urlsplit(value)
    return f"{parsed.scheme}://{parsed.netloc}{parsed.path}"


def safe_filename(value: str) -> str:
    value = re.sub(r"[^a-zA-Z0-9_-]+", "-", value).strip("-").lower()
    return value[:90] or "capture"


def scroll_to_load(page) -> None:
    """Walk down the document to trigger lazy-loaded content, then return top."""
    page.evaluate("""async () => {
      const step = Math.max(400, Math.floor(innerHeight * 0.8));
      for (let y = 0; y < document.documentElement.scrollHeight; y += step) {
        window.scrollTo(0, y);
        await new Promise(resolve => setTimeout(resolve, 90));
      }
      window.scrollTo(0, 0);
      await new Promise(resolve => setTimeout(resolve, 250));
    }""")


def capture(page, out: Path, name: str, manifest: list[dict], *, category: str, settle_ms: int = 350) -> None:
    page.wait_for_timeout(settle_ms)
    scroll_to_load(page)
    path = artifact_path(out, category, f"{safe_filename(name)}.png")
    page.screenshot(path=str(path), full_page=True, animations="disabled", caret="hide")
    relative_path = path.relative_to(out).as_posix()
    manifest.append({"file": relative_path, "url": safe_url(page.url), "title": page.title(), "captured_utc": datetime.now(timezone.utc).isoformat(), "full_page": True})
    print(f"CAPTURE {relative_path}  ← {safe_url(page.url)}")


def goto_capture(page, base: str, route: str, out: Path, name: str, manifest: list[dict]) -> bool:
    url = urljoin(base.rstrip("/") + "/", route.lstrip("/"))
    try:
        response = page.goto(url, wait_until="domcontentloaded", timeout=45_000)
        page.wait_for_timeout(900)
        if response is not None and response.status >= 400:
            manifest.append({"file": None, "url": page.url, "status": response.status, "note": "HTTP non-success; capture ignorée"})
            print(f"SKIP HTTP {response.status}: {url}")
            return False
        capture(page, out, name, manifest, category="01-site-public")
        return True
    except PlaywrightTimeoutError:
        manifest.append({"file": None, "url": url, "note": "timeout de navigation"})
        print(f"SKIP timeout: {url}")
        return False


def sign_in(page, base: str, out: Path, manifest: list[dict]) -> bool:
    email = os.getenv("SAE_REPORT_EMAIL", "")
    password = os.getenv("SAE_REPORT_PASSWORD")
    if not email:
        email = input("Compte client de démonstration (e-mail) : ").strip()
    if password is None:
        password = getpass.getpass("Mot de passe de démonstration (saisie masquée) : ")
    if not email or not password:
        print("Compte client non fourni : captures authentifiées ignorées.")
        return False
    login_url = urljoin(base.rstrip("/") + "/", "espace-client")
    page.goto(login_url, wait_until="domcontentloaded", timeout=45_000)
    page.locator("#login-form").wait_for(timeout=15_000)
    page.locator("#email").fill(email)
    page.locator("#password").fill(password)
    page.locator('#login-form button[type="submit"]').click()
    try:
        page.wait_for_url("**/espace-client/tableau-de-bord", timeout=25_000)
        page.locator("#client-name").wait_for(timeout=15_000)
    except PlaywrightTimeoutError:
        print("Connexion client non confirmée; vérifie le compte de démo et l'environnement.")
        return False
    capture(page, out, "espace-client-tableau-de-bord", manifest, category="02-espace-client")
    for tab in CLIENT_TABS:
        selector = f'[data-tab="{tab}"]'
        if page.locator(selector).count() == 0:
            continue
        page.locator(selector).click()
        page.wait_for_timeout(450)
        capture(page, out, f"espace-client-{tab}", manifest, category="02-espace-client")
    # Save an available invoice PDF as a distinct report artifact; never log query strings.
    links = page.locator('#invoices-body a[href*="/api/invoices/"][href*="/pdf"]')
    try:
        if links.count():
            href = links.first.get_attribute("href")
            response = page.request.get(urljoin(base.rstrip("/") + "/", href.lstrip("/")), timeout=20_000)
            if response.ok and "pdf" in response.headers.get("content-type", "").lower():
                pdf_path = artifact_path(out, "02-espace-client", "exemple-facture.pdf")
                pdf_path.write_bytes(response.body())
                relative_path = pdf_path.relative_to(out).as_posix()
                manifest.append({"file": relative_path, "url": "(lien PDF depuis l’espace client)", "note": "Téléchargé avec la session de démonstration"})
                print(f"PDF {relative_path}")
    except Exception as exc:
        print(f"PDF non téléchargé ({type(exc).__name__}); le lien reste à vérifier manuellement.")
    return True


def capture_post_order(page, base: str, out: Path, manifest: list[dict]) -> None:
    """Capture the persisted customer-side evidence after a confirmed order."""
    dashboard_url = urljoin(base.rstrip("/") + "/", "espace-client/tableau-de-bord")
    page.goto(dashboard_url, wait_until="domcontentloaded", timeout=45_000)
    page.locator("#client-name").wait_for(timeout=15_000)
    capture(page, out, "apres-commande-tableau-de-bord", manifest, category="02-espace-client")

    for tab, screenshot_name in (("services", "apres-commande-services"), ("invoices", "apres-commande-factures")):
        selector = f'[data-tab="{tab}"]'
        if page.locator(selector).count() == 0:
            continue
        page.locator(selector).click()
        page.wait_for_timeout(600)
        capture(page, out, screenshot_name, manifest, category="02-espace-client")
        if tab == "invoices":
            links = page.locator('#invoices-body a[href*="/api/invoices/"][href*="/pdf"]')
            try:
                if links.count():
                    href = links.first.get_attribute("href")
                    response = page.request.get(urljoin(base.rstrip("/") + "/", href.lstrip("/")), timeout=20_000)
                    if response.ok and "pdf" in response.headers.get("content-type", "").lower():
                        pdf_path = artifact_path(out, "02-espace-client", "facture-apres-commande.pdf")
                        pdf_path.write_bytes(response.body())
                        relative_path = pdf_path.relative_to(out).as_posix()
                        manifest.append({"file": relative_path, "url": "(PDF depuis Factures après commande)", "note": "Téléchargé après confirmation du parcours de commande"})
                        print(f"PDF {relative_path}")
            except Exception as exc:
                print(f"PDF après commande non téléchargé ({type(exc).__name__}); vérifier manuellement.")


def capture_checkout(page, base: str, out: Path, manifest: list[dict], place_order: bool) -> None:
    url = urljoin(base.rstrip("/") + "/", "espace-client/commande")
    page.goto(url, wait_until="domcontentloaded", timeout=45_000)
    page.locator("#offer-select").wait_for(timeout=15_000)
    page.wait_for_function("document.querySelectorAll('#offer-select option').length > 0", timeout=15_000)
    capture(page, out, "commande-panier-vide", manifest, category="03-commande")
    options = page.locator("#offer-select option").evaluate_all("els => els.map(e => ({v:e.value, t:e.textContent.trim(), disabled:e.disabled})).filter(e => e.v && !e.disabled)")
    if not options:
        print("Aucune offre sélectionnable; panier non préparé.")
        return
    page.locator("#offer-select").select_option(options[0]["v"])
    page.locator("#add-offer").click()
    page.locator("#cart-items").wait_for()
    page.wait_for_timeout(500)
    capture(page, out, "commande-panier-rempli", manifest, category="03-commande")
    page.locator("#make-quote").click()
    try:
        page.locator("#quote-panel").wait_for(state="visible", timeout=10_000)
        capture(page, out, "commande-devis", manifest, category="03-commande")
    except PlaywrightTimeoutError:
        print("Devis non affiché; consulte l'alerte visible avant de poursuivre.")
        return
    if not place_order:
        print("Commande non envoyée (mode sûr). Pour créer une commande de test, relance avec --place-order et confirme au prompt.")
        return
    phrase = input("ATTENTION: ceci créera une commande dans la base ciblée. Tape CREATE-TEST-ORDER pour continuer : ").strip()
    if phrase != "CREATE-TEST-ORDER":
        print("Confirmation absente : aucune commande soumise.")
        return
    page.locator("#place-order").click()
    try:
        page.locator("#confirmation").wait_for(state="visible", timeout=30_000)
        capture(page, out, "commande-confirmee", manifest, category="03-commande")
        capture_post_order(page, base, out, manifest)
    except PlaywrightTimeoutError:
        capture(page, out, "commande-resultat-a-verifier", manifest, category="03-commande")
        print("Pas de confirmation certaine; vérifie l'état dans l'application, sans relancer immédiatement.")


def capture_admin(page, base: str, out: Path, manifest: list[dict]) -> None:
    token = os.getenv("SAE_REPORT_ADMIN_TOKEN")
    if token is None:
        token = getpass.getpass("Jeton admin (saisie masquée; non sauvegardé) : ")
    if not token:
        print("Jeton admin absent : captures admin ignorées.")
        return
    page.goto(urljoin(base.rstrip("/") + "/", "admin"), wait_until="domcontentloaded", timeout=45_000)
    page.locator("#admin-token").fill(token)
    page.locator("#admin-unlock").click()
    try:
        page.locator("#admin-content").wait_for(state="visible", timeout=20_000)
    except PlaywrightTimeoutError:
        print("Console admin non déverrouillée; capture de la page de connexion sans jeton.")
        page.locator("#admin-token").fill("")
        capture(page, out, "administration-acces", manifest, category="04-administration")
        return
    for section in ADMIN_SECTIONS:
        target = page.locator(f"#{section}")
        if target.count() == 0:
            continue
        target.scroll_into_view_if_needed()
        page.wait_for_timeout(500)
        # The admin console is a single long page with many independent sections.
        # Crop each proof to the active section instead of saving the whole console
        # once per section (which produced oversized, near-duplicate screenshots).
        path = artifact_path(out, "04-administration", f"{safe_filename(f'administration-{section}')}.png")
        target.screenshot(path=str(path), animations="disabled", caret="hide")
        manifest.append({
            "file": path.relative_to(out).as_posix(),
            "url": safe_url(page.url),
            "title": page.title(),
            "captured_utc": datetime.now(timezone.utc).isoformat(),
            "scope": f"admin-section:{section}",
            "full_page": False,
        })
        print(f"CAPTURE {path.name} (section seule)  ← {safe_url(page.url)}")
    # Lock before context shutdown; do not leave the privileged console open.
    if page.locator("#admin-lock").count():
        page.locator("#admin-lock").click()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", default=os.getenv("SAE_BASE_URL", "http://dataminer.sae.fr"), help="URL de base (défaut SAE_BASE_URL ou http://dataminer.sae.fr)")
    parser.add_argument("--output", type=Path, default=None, help="Dossier de sortie; par défaut captures-rapport/AAAA-MM-JJ_HHMMSS")
    parser.add_argument("--no-public", action="store_true", help="Ne pas capturer les pages publiques")
    parser.add_argument("--client", action="store_true", help="Se connecter au compte client de démonstration et capturer l'espace client")
    parser.add_argument("--checkout", action="store_true", help="Ajouter une offre au panier de la session de démo et préparer un devis (n'envoie pas de commande)")
    parser.add_argument("--place-order", action="store_true", help="Soumettre réellement une commande de démonstration après confirmation interactive")
    parser.add_argument("--admin", action="store_true", help="Ouvrir l'interface admin en lecture pour capturer ses sections")
    parser.add_argument("--headed", action="store_true", help="Afficher le navigateur pendant la capture")
    args = parser.parse_args()
    if args.place_order and not args.checkout:
        parser.error("--place-order nécessite --checkout")
    base = (args.base_url or "").strip()
    if not base:
        parser.error("URL vide : indique --base-url ou configure SAE_BASE_URL.")
    parsed = urlsplit(base)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc or parsed.username or parsed.password:
        parser.error("URL invalide; fournis une URL http(s) sans identifiants intégrés.")
    stamp = datetime.now().strftime("%Y-%m-%d_%H%M%S")
    out = args.output or (DEFAULT_OUTPUT / stamp)
    out.mkdir(parents=True, exist_ok=False)
    manifest: list[dict] = []
    errors: list[str] = []
    print(f"Destination des preuves : {out.resolve()}")
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=not args.headed)
        context = browser.new_context(viewport={"width": 1440, "height": 1000}, device_scale_factor=1, accept_downloads=True)
        public = context.new_page()
        if not args.no_public:
            for key, route in PUBLIC_ROUTES.items():
                if not goto_capture(public, base, route, out, key, manifest):
                    errors.append(f"Page publique non capturée: {route}")
        if args.client or args.checkout:
            if sign_in(public, base, out, manifest) and args.checkout:
                capture_checkout(public, base, out, manifest, args.place_order)
        if args.admin:
            admin_page = context.new_page()
            capture_admin(admin_page, base, out, manifest)
        context.close()
        browser.close()
    metadata = {
        "project": "SAE S3.01 — Société de Data Mining",
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "base_url": safe_url(base).rstrip("/"),
        "viewport": {"width": 1440, "height": 1000},
        "full_page_scroll_triggered": True,
        "screenshots": manifest,
        "notes": ["Les identifiants et le jeton ne sont jamais écrits dans ce manifeste.", "Vérifier et masquer les données personnelles visibles avant insertion dans le rapport."],
    }
    (out / "manifest.json").write_text(json.dumps(metadata, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Manifeste : {out / 'manifest.json'}")
    print(f"Terminé : {len([x for x in manifest if x.get('file')])} fichiers de preuve, {len(errors)} page(s) publique(s) à vérifier.")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
