#!/usr/bin/env python3
"""NF-01..NF-14 browser acceptance checks using Playwright.

Read-only by default. NF-09 (load) is only permitted against localhost when explicitly
opted in; see README.md. Browser interactions that could submit forms are intercepted.
"""
from __future__ import annotations

import argparse
import asyncio
import json
import os
import subprocess
import sys
import time
from pathlib import Path
from urllib.parse import urljoin, urlsplit

try:
    from playwright.async_api import async_playwright
    from playwright.sync_api import Browser, BrowserContext, Page, sync_playwright
except ImportError as exc:
    raise SystemExit("Playwright absent. Install: python -m pip install -e '.[browser-test]'") from exc

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_URL = os.environ.get("SAE_BASE_URL", "http://datamining.sae.fr/")
IGNORE_HTTPS_ERRORS = False
CASES = {
    1: "Chrome récent — rendu et navigation des pages principales",
    2: "Firefox récent — rendu et navigation des pages principales",
    3: "WebKit (proxy Safari) — rendu et navigation des pages principales",
    4: "Navigation clavier — éléments essentiels accessibles",
    5: "Contraste — texte essentiel WCAG AA",
    6: "Accessibilité — landmarks, titres, labels et alertes",
    7: "Chargement sous réseau contraint — contenu essentiel utilisable",
    8: "Temps de réponse — API sous le seuil de 2 secondes",
    9: "Charge modérée — 20 sessions navigateur isolées (localhost uniquement)",
    10: "Grandes listes — pagination et stabilité avec données de démonstration",
    11: "Dates/fuseaux — cohérence de format en limites de mois",
    12: "UTF-8 — saisie et conservation des accents",
    13: "Impression — facture/PDF et règles d’impression",
    14: "Sans JavaScript — contenu essentiel ou avertissement explicite",
}
MAIN_PAGES = ("", "offres.html", "serveurs.html", "domaines.html", "contact.html")


class SkipCase(Exception):
    """A deliberately guarded test that cannot safely run on this target."""


def check(label: str, condition: bool, detail: str = "") -> None:
    if not condition:
        raise AssertionError(f"{label}" + (f" — {detail}" if detail else ""))
    print(f"OK  {label}")


def safe_page(context: BrowserContext, path: str, *, wait: str = "domcontentloaded") -> Page:
    page = context.new_page()
    # Prevent all state-changing requests even if a page tries to submit a form.
    page.route("**/*", lambda route: route.abort() if route.request.method not in {"GET", "HEAD", "OPTIONS"} else route.continue_())
    response = page.goto(urljoin(DEFAULT_URL.rstrip("/") + "/", path), wait_until=wait, timeout=45_000)
    check(f"GET {path or '/'} répond", response is not None and response.status < 400,
          f"HTTP {response.status if response else 'aucune réponse'}")
    return page


def smoke(browser: Browser, engine_name: str) -> None:
    context = browser.new_context(viewport={"width": 1365, "height": 900}, locale="fr-FR", ignore_https_errors=IGNORE_HTTPS_ERRORS)
    try:
        for path in MAIN_PAGES:
            page = safe_page(context, path)
            check(f"{engine_name}: {path or 'accueil'} a un titre et du contenu", bool(page.title().strip()) and bool(page.locator("body").inner_text().strip()))
            check(f"{engine_name}: {path or 'accueil'} sans débordement horizontal",
                  page.evaluate("document.documentElement.scrollWidth <= innerWidth"))
            page.close()
    finally:
        context.close()


def nf04(page: Page) -> None:
    page.goto(DEFAULT_URL, wait_until="domcontentloaded", timeout=45_000)
    page.locator("main h1").wait_for(state="visible", timeout=15_000)
    main = page.locator("main").first
    main.focus()
    page.keyboard.press("Tab")
    focused = page.evaluate("({tag:document.activeElement.tagName, name:document.activeElement.getAttribute('aria-label')||document.activeElement.innerText||document.activeElement.name})")
    interactive = {"A", "BUTTON", "INPUT", "SELECT", "TEXTAREA"}
    check("Tab depuis le contenu rendu place le focus sur un élément interactif", focused["tag"] in interactive, repr(focused))
    page.evaluate("window.__nfFirstFocus = document.activeElement")
    page.keyboard.press("Tab")
    next_focus = page.evaluate("({tag:document.activeElement.tagName, name:document.activeElement.getAttribute('aria-label')||document.activeElement.innerText||document.activeElement.name, changed:window.__nfFirstFocus !== document.activeElement})")
    check("le focus clavier progresse vers un autre contrôle", next_focus["changed"] and next_focus["tag"] in interactive, repr(next_focus))
    check("éléments interactifs présents", page.locator("a[href],button,input,select,textarea,[tabindex]:not([tabindex='-1'])").count() > 0)


def nf05(page: Page) -> None:
    page.goto(DEFAULT_URL, wait_until="domcontentloaded", timeout=45_000)
    page.locator("main h1").wait_for(timeout=15_000)
    for theme in ("light", "dark"):
        page.evaluate("theme => document.documentElement.setAttribute('data-theme', theme)", theme)
        results = page.evaluate("""() => {
          const color = value => {
            const canvas=document.createElement('canvas');
            canvas.width=canvas.height=1;
            const ctx=canvas.getContext('2d',{willReadFrequently:true});
            ctx.clearRect(0,0,1,1); ctx.fillStyle=value; ctx.fillRect(0,0,1,1);
            return Array.from(ctx.getImageData(0,0,1,1).data).map((channel,index)=>index===3?channel/255:channel);
          };
          const blend = (fg, bg) => fg.map((v,i) => i === 3 ? 1 : v*fg[3]+bg[i]*(1-fg[3]));
          const bgFor = el => {
            let bg=[255,255,255,1], chain=[];
            for(let n=el;n&&n.nodeType===1;n=n.parentElement) chain.unshift(n);
            for(const n of chain){const c=color(getComputedStyle(n).backgroundColor);if(c)bg=blend(c,bg)}
            return bg;
          };
          const luminance = c => {const v=c.slice(0,3).map(x=>{x/=255;return x<=.04045?x/12.92:((x+.055)/1.055)**2.4});return .2126*v[0]+.7152*v[1]+.0722*v[2]};
          const els=[...document.querySelectorAll('main h1,main h2,main p,main a,main button,main label,[role=alert]')]
            .filter(e=>e.getClientRects().length&&getComputedStyle(e).visibility!=='hidden'&&(e.innerText||e.getAttribute('aria-label')||'').trim());
          return els.slice(0,250).map(e=>{
            const style=getComputedStyle(e), fg=color(style.color), bg=bgFor(e);
            if(!fg)return null;
            const effective=blend(fg,bg), a=luminance(effective), b=luminance(bg);
            return {text:(e.innerText||e.getAttribute('aria-label')).trim().slice(0,70),ratio:(Math.max(a,b)+.05)/(Math.min(a,b)+.05),size:parseFloat(style.fontSize),weight:parseInt(style.fontWeight)||400};
          }).filter(Boolean);
        }""")
        check(f"échantillon de textes {theme} mesuré", bool(results), f"aucun texte essentiel trouvé dans main ({len(results)})")
        failures = [r for r in results if r["ratio"] < (3 if r["size"] >= 24 or (r["size"] >= 18.66 and r["weight"] >= 700) else 4.5)]
        check(f"contraste WCAG AA de l’échantillon {theme}", not failures, repr(failures[:5]))


def nf06(page: Page) -> None:
    page.goto(DEFAULT_URL, wait_until="domcontentloaded", timeout=45_000)
    check("landmark main", page.get_by_role("main").count() == 1)
    check("titre principal", page.get_by_role("heading", level=1).count() >= 1)
    unlabeled = page.locator("input:not([type=hidden]):not([aria-label]):not([aria-labelledby])").evaluate_all("els=>els.filter(e=>!e.labels||!e.labels.length).length")
    check("champs de formulaire avec libellé", unlabeled == 0, f"champs sans label={unlabeled}")
    alerts = page.locator("[role=alert]").count()
    print(f"INFO éléments d’alerte accessibles présents sur état nominal: {alerts}")


def nf07(page: Page) -> None:
    page.route("**/api/**", lambda route: (time.sleep(.25), route.continue_()))
    page.goto(DEFAULT_URL, wait_until="domcontentloaded", timeout=45_000)
    page.wait_for_timeout(1000)
    check("contenu de base visible sous latence API simulée", bool(page.locator("main").inner_text().strip()))
    check("pas de page bloquée sur un spinner", page.locator("main").evaluate("e=>!e.innerText.toLowerCase().includes('chargement…')"))


def nf08(page: Page, threshold_ms: float) -> None:
    page.goto(DEFAULT_URL, wait_until="domcontentloaded", timeout=45_000)
    result = page.evaluate("""async () => {
      const started=performance.now();
      try {
        const response=await fetch('/api/offers',{headers:{Accept:'application/json'},cache:'no-store'});
        const body=await response.text();
        return {status:response.status,elapsed:performance.now()-started,bytes:body.length};
      } catch(error) { return {status:0,elapsed:performance.now()-started,error:String(error)}; }
    }""")
    check("route GET /api/offers mesurée", result["status"] > 0, repr(result))
    check("GET /api/offers répond sans erreur HTTP", 200 <= result["status"] < 400, repr(result))
    check(f"GET /api/offers sous {threshold_ms:g} ms", result["elapsed"] <= threshold_ms, f"{result['elapsed']:.1f} ms")
    print(f"INFO réponse {result['status']}, {result['bytes']} octet(s), {result['elapsed']:.1f} ms")


async def nf09_async(args: argparse.Namespace) -> None:
    parsed = urlsplit(args.url)
    host = (parsed.hostname or "").lower()
    local = host in {"localhost", "127.0.0.1", "::1"}
    remote_allowed = args.allow_remote_load and host == "datamining.sae.fr"
    if not local and not remote_allowed:
        raise SkipCase(f"cible non locale ({host}); pour autoriser explicitement le serveur approuvé, utiliser --allow-remote-load")
    if local and os.environ.get("SAE_NF_ALLOW_LOCAL_LOAD") != "1":
        raise SkipCase("opt-in local absent; définir SAE_NF_ALLOW_LOCAL_LOAD=1 pour une cible localhost")
    if remote_allowed and parsed.scheme != "https":
        raise SkipCase("le run distant exige HTTPS; utiliser --url https://datamining.sae.fr/")
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        contexts = []
        try:
            async def read_only(route):
                request_host = (urlsplit(route.request.url).hostname or "").lower()
                if request_host != host or route.request.method not in {"GET", "HEAD", "OPTIONS"}:
                    await route.abort()
                else:
                    await route.continue_()
            for _ in range(args.users):
                context = await browser.new_context(ignore_https_errors=IGNORE_HTTPS_ERRORS)
                await context.route("**/*", read_only)
                contexts.append(context)
            pages = [await context.new_page() for context in contexts]
            server_errors: list[str] = []
            for page in pages:
                page.on("response", lambda response: server_errors.append(f"HTTP {response.status} {response.url}") if response.status >= 500 else None)
            started = time.monotonic()
            responses = await asyncio.gather(*(page.goto(args.url, wait_until="domcontentloaded", timeout=60_000) for page in pages))
            await asyncio.gather(*(page.wait_for_load_state("networkidle", timeout=20_000) for page in pages), return_exceptions=True)
            elapsed = time.monotonic() - started
            check("toutes les sessions autorisées ont chargé la page", all(response and response.status < 400 for response in responses))
            page_texts = await asyncio.gather(*(page.locator("body").inner_text() for page in pages))
            check("toutes les sessions ont du contenu", all(text.strip() for text in page_texts))
            check("aucune réponse HTTP 5xx observée", not server_errors, "; ".join(server_errors[:10]))
            print(f"INFO {args.users} navigations concurrentes en {elapsed:.2f}s; requêtes mutatives et hôtes tiers bloqués")
        finally:
            for context in contexts: await context.close()
            await browser.close()


def nf09(args: argparse.Namespace) -> None:
    asyncio.run(nf09_async(args))


def nf10(page: Page) -> None:
    # Isolated in-browser fixture: no database writes and no real session/API access.
    services = [{"id": i, "nom": f"Fixture service {i:02d}", "offre_id": "hw-s", "statut": "actif", "renouvellement": "2026-12-31"} for i in range(1, 37)]
    invoices = [{"id": i, "numero": f"NF-{i:04d}", "date_emission": "2026-12-01", "echeance": "2026-12-31", "montant_ttc": 6, "statut": "payee"} for i in range(1, 37)]
    payload = {"client":{"id":1,"nom":"Client NF Fixture","email":"nf@example.invalid"},"stats":{"espace_utilise":1,"espace_total":10,"courriels_utilises":0,"courriels_total":3,"factures_impayees":0,"montant_impaye":0},"services":services,"invoices":invoices}
    page.route("**/api/dashboard", lambda route: route.fulfill(status=200, content_type="application/json", body=json.dumps(payload)))
    page.route("**/api/offers", lambda route: route.fulfill(status=200, content_type="application/json", body='{"offers":[]}'))
    page.goto(urljoin(DEFAULT_URL.rstrip("/") + "/", "client/dashboard.html"), wait_until="domcontentloaded", timeout=45_000)
    page.locator("#dashboard-services-body").get_by_text("Fixture service 01", exact=True).wait_for(timeout=15_000)
    rows = page.locator("#dashboard-services-body tr")
    check("fixture grande liste visible", rows.count() == 5, f"lignes page 1={rows.count()}")
    check("pagination affichée pour 36 services", not page.locator("#services-pagination").is_hidden())
    page.get_by_role("link", name="Page suivante").click()
    check("pagination passe à la page 2", "Page 2 sur" in page.locator("#pg-range").inner_text())
    check("deuxième page contient cinq services", page.locator("#dashboard-services-body tr").count() == 5)
    page.get_by_role("link", name="Dernière page").click()
    check("dernière page contient un service et atteint page 8", page.locator("#dashboard-services-body tr").count() == 1 and "Page 8 sur 8" in page.locator("#pg-range").inner_text())
    check("toutes les 36 factures synthétiques rendues", page.locator("#invoices-body tr").count() == 36)


def nf11(page: Page) -> None:
    invoice = {"id":1,"numero":"NF-DATE-01","date_emission":"2026-01-31","echeance":"2026-02-01","montant_ttc":6,"statut":"payee"}
    service = {"id":1,"nom":"Service date limite","offre_id":"hw-s","statut":"actif","renouvellement":"2026-03-01"}
    payload = {"client":{"id":1,"nom":"Client NF Date","email":"date@example.invalid"},"stats":{"espace_utilise":0,"espace_total":10,"courriels_utilises":0,"courriels_total":3,"factures_impayees":0,"montant_impaye":0},"services":[service],"invoices":[invoice]}
    page.context.set_default_timeout(15_000)
    page.route("**/api/dashboard", lambda route: route.fulfill(status=200, content_type="application/json", body=json.dumps(payload)))
    page.route("**/api/offers", lambda route: route.fulfill(status=200, content_type="application/json", body='{"offers":[]}'))
    page.goto(urljoin(DEFAULT_URL.rstrip("/") + "/", "client/dashboard.html"), wait_until="domcontentloaded", timeout=45_000)
    page.locator("#client-name").wait_for(state="visible", timeout=15_000)
    page.wait_for_function("document.querySelector('#client-name')?.textContent === 'Client NF Date'", timeout=15_000)
    page.get_by_role("button", name="Factures").click()
    page.get_by_text("NF-DATE-01", exact=True).wait_for(timeout=15_000)
    invoice_row = page.locator("#invoices-body tr").first
    check("émission et échéance autour du changement de mois rendues sans décalage", "31/01/2026" in invoice_row.inner_text() and "01/02/2026" in invoice_row.inner_text(), invoice_row.inner_text())
    page.get_by_role("button", name="Overview").click()
    check("renouvellement au premier jour du mois suivant rendu correctement", "01/03/2026" in page.locator("#dashboard-services-body").inner_text(), page.locator("#dashboard-services-body").inner_text())


def nf12(page: Page) -> None:
    page.goto(urljoin(DEFAULT_URL.rstrip("/") + "/", "contact.html"), wait_until="domcontentloaded", timeout=45_000)
    field = page.get_by_role("searchbox", name="Rechercher un service")
    field.wait_for(state="visible", timeout=15_000)
    text = "Élodie Noël — Société déjà vu, cœur, façade, €"
    field.fill(text)
    check("saisie UTF-8 conservée dans le champ de recherche", field.input_value() == text)
    print("INFO saisie locale seulement; aucune action de commande/formulaire envoyée.")


def nf13(page: Page) -> None:
    # Reuse the existing isolated FACT-09 invoice fixture generator; it never touches the DB.
    helper = ROOT / "tests/browser/test_fact_isolated_db_pdf.py"
    result = subprocess.run([sys.executable, str(helper)], cwd=ROOT, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, check=False, timeout=60)
    if result.stdout:
        print(result.stdout.rstrip())
    check("PDF facture généré et contrôlé depuis la fixture FACT-09", result.returncode == 0, f"code retour {result.returncode}")
    print("INFO contrôle PDF isolé sans compte client, base partagée ni imprimante réelle.")


def nf14(args: argparse.Namespace) -> None:
    with sync_playwright() as p:
        browser = p.chromium.launch()
        context = browser.new_context(java_script_enabled=False, ignore_https_errors=IGNORE_HTTPS_ERRORS)
        try:
            page = context.new_page()
            response = page.goto(args.url, wait_until="domcontentloaded", timeout=45_000)
            check("site répond avec JavaScript désactivé", response is not None and response.status < 400)
            text = page.locator("body").inner_text().strip()
            check("avertissement explicite JavaScript requis", "javascript est désactivé" in text.lower(), f"texte={text[:180]!r}")
        finally:
            context.close(); browser.close()


def main() -> int:
    global DEFAULT_URL, IGNORE_HTTPS_ERRORS
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default=DEFAULT_URL)
    parser.add_argument("--tests", nargs="+", help="Ex. NF-04 NF-06")
    parser.add_argument("--users", type=int, default=20)
    parser.add_argument("--allow-remote-load", action="store_true", help="Autorise NF-09 uniquement vers https://datamining.sae.fr/; toute autre cible distante reste interdite.")
    parser.add_argument("--ignore-https-errors", action="store_true", help="Ignore le certificat TLS non approuvé pour les tests fonctionnels uniquement. Ne valide pas TLS.")
    parser.add_argument("--api-threshold-ms", type=float, default=2000)
    args = parser.parse_args()
    if not 1 <= args.users <= 50: parser.error("--users doit être compris entre 1 et 50")
    if args.ignore_https_errors and (urlsplit(args.url).hostname or "").lower() not in {"datamining.sae.fr", "localhost", "127.0.0.1", "::1"}:
        parser.error("--ignore-https-errors est limité à datamining.sae.fr ou localhost")
    selected = [int(x.upper().removeprefix("NF-")) for x in args.tests] if args.tests else list(CASES)
    if any(n not in CASES for n in selected): parser.error("identifiants NF valides : NF-01 à NF-14")
    DEFAULT_URL = args.url
    IGNORE_HTTPS_ERRORS = args.ignore_https_errors
    if IGNORE_HTTPS_ERRORS:
        print("ATTENTION — validation du certificat TLS désactivée pour les contrôles fonctionnels; cela ne valide pas HTTPS/TLS.")
    failures=[]
    skipped=[]
    print("Sélection : " + ", ".join(f"NF-{n:02d}" for n in selected))
    durations: list[tuple[int, float]] = []
    for n in selected:
        print(f"\n===== NF-{n:02d} — {CASES[n]} =====", flush=True)
        case_started = time.monotonic()
        try:
            if n in (1,2,3):
                with sync_playwright() as p:
                    engine={1:p.chromium,2:p.firefox,3:p.webkit}[n]
                    browser=engine.launch()
                    try: smoke(browser, {1:"Chromium",2:"Firefox",3:"WebKit"}[n])
                    finally: browser.close()
            elif n == 9: nf09(args)
            elif n == 14: nf14(args)
            else:
                with sync_playwright() as p:
                    browser=p.chromium.launch()
                    context=browser.new_context(viewport={"width":1365,"height":900},locale="fr-FR",timezone_id="Europe/Paris",ignore_https_errors=IGNORE_HTTPS_ERRORS)
                    try:
                        page=context.new_page()
                        {4:nf04,5:nf05,6:nf06,7:nf07,8:lambda x:nf08(x,args.api_threshold_ms),10:nf10,11:nf11,12:nf12,13:nf13}[n](page)
                    finally: context.close(); browser.close()
        except SkipCase as exc:
            skipped.append((n, str(exc)))
            print(f"ATTENTION NF-{n:02d} — non exécuté: {exc}")
        except Exception as exc:
            failures.append((n, f"{type(exc).__name__}: {exc}"))
            print(f"ÉCHEC NF-{n:02d}: {type(exc).__name__}: {exc}", file=sys.stderr)
        finally:
            elapsed = time.monotonic() - case_started
            durations.append((n, elapsed))
            print(f"TEMPS NF-{n:02d}: {elapsed:.2f} s")
    print("\n===== BILAN NF =====")
    print(f"Cas lancés : {len(selected)} | échecs : {len(failures)} | non exécutés (garde-fou/fixture): {len(skipped)}")
    print(f"Temps total : {sum(duration for _, duration in durations):.2f} s")
    for n, duration in durations: print(f"Durée NF-{n:02d}: {duration:.2f} s")
    for n, reason in skipped: print(f"- NF-{n:02d}: BLOQUÉ — {reason}")
    for n, error in failures: print(f"- NF-{n:02d}: ÉCHEC — {error}")
    return 1 if failures else 0

if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        print("\nINTERRUPTION — suite stoppée par l’utilisateur; cas en cours non validé.", file=sys.stderr)
        raise SystemExit(130)
