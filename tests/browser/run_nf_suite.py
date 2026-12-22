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
    9: "Charge modérée — 20 sessions navigateur concurrentes (cible autorisée)",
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


def wait_spa(page: Page) -> None:
    # SPA completion is independent of semantic-content assertions. Keeping the H1
    # out of this wait makes missing headings fail at the relevant assertion rather
    # than appearing as a generic navigation timeout.
    page.wait_for_function(
        "!document.documentElement.hasAttribute('data-route-loading') && "
        "!!document.querySelector('header.topbar') && !!document.querySelector('main')",
        timeout=20_000,
    )


def wait_main_content(page: Page) -> None:
    """Wait for route content without conflating readiness with an H1 audit."""
    page.locator("main").wait_for(state="visible", timeout=20_000)
    wait_spa(page)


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
            wait_spa(page)
            check(f"{engine_name}: {path or 'accueil'} expose un titre principal", page.locator("main h1").count() == 1)
            check(f"{engine_name}: {path or 'accueil'} a un titre et du contenu", bool(page.title().strip()) and bool(page.locator("body").inner_text().strip()))
            nav_links = page.locator("header.topbar nav a[href]")
            check(f"{engine_name}: navigation principale présente", nav_links.count() >= 5)
            if not path:
                offers = page.get_by_role("link", name="Offres", exact=True).first
                offers.click()
                page.wait_for_url("**/offres", timeout=15_000)
                wait_spa(page)
                check(f"{engine_name}: URL après clic accueil → offres", urlsplit(page.url).path.rstrip("/") == "/offres", page.url)
                check(f"{engine_name}: offres expose un titre principal après navigation", page.locator("main h1").count() == 1,
                      f"titre(s) trouvé(s): {page.locator('main h1').count()}; titre document: {page.title()!r}")
                page.go_back(wait_until="domcontentloaded")
                wait_spa(page)
            for width in (320, 768, 1440):
                page.set_viewport_size({"width": width, "height": 900})
                page.wait_for_timeout(100)
                check(f"{engine_name}: {path or 'accueil'} sans débordement à {width}px",
                      page.evaluate("document.documentElement.scrollWidth <= innerWidth"))
            page.close()
    finally:
        context.close()


def nf04(page: Page) -> None:
    interactive = {"A", "BUTTON", "INPUT", "SELECT", "TEXTAREA"}
    for path in MAIN_PAGES:
        page.goto(urljoin(DEFAULT_URL.rstrip("/") + "/", path), wait_until="domcontentloaded", timeout=45_000)
        wait_main_content(page)
        expected = page.evaluate("""() => {
          const selector='a[href],area[href],button,input:not([type=hidden]),select,textarea,iframe,object,embed,summary,audio[controls],video[controls],[contenteditable=true],[tabindex]:not([tabindex="-1"])';
          const nodes=[...document.querySelectorAll(selector)].filter(e=>e.tabIndex>=0&&e.getClientRects().length&&getComputedStyle(e).visibility==='visible'&&!e.disabled&&!e.closest('details:not([open])'));
          nodes.forEach((e,i)=>e.setAttribute('data-nf-tab-index',String(i)));
          window.__nfFocusIds=new WeakMap(); window.__nfNextFocusId=0;
          return nodes.length;
        }""")
        check(f"{path or 'accueil'} expose des contrôles clavier", expected > 0)
        # Start just before the first tabbable item so the natural Tab cycle traverses the whole document.
        page.locator('[data-nf-tab-index="0"]').focus()
        page.keyboard.press("Shift+Tab")
        reached: set[str] = set()
        seen_nodes: set[int] = set()
        for _ in range(expected * 2 + 10):
            page.keyboard.press("Tab")
            focus = page.evaluate("""() => {
              const node=document.activeElement;
              if(!window.__nfFocusIds.has(node)) window.__nfFocusIds.set(node,window.__nfNextFocusId++);
              return {index:node.getAttribute('data-nf-tab-index'),id:window.__nfFocusIds.get(node),tag:node.tagName,visible:!!node.getClientRects().length,focusVisible:node.matches(':focus-visible')};
            }""")
            if focus["id"] in seen_nodes:
                break
            seen_nodes.add(focus["id"])
            if focus["index"] is None:
                continue
            reached.add(focus["index"])
            check(f"{path or 'accueil'} focus visible sur {focus['tag']}", focus["visible"] and focus["focusVisible"])
        missing = sorted(set(map(str, range(expected))) - reached)
        check(f"{path or 'accueil'} tous les {expected} contrôles atteignables par Tab", not missing, f"non atteints={missing}")


def nf05(page: Page) -> None:
    page.goto(DEFAULT_URL, wait_until="domcontentloaded", timeout=45_000)
    page.locator("main h1").wait_for(timeout=15_000)
    wait_spa(page)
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
          return els.map(e=>{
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
    for index, path in enumerate(MAIN_PAGES):
        audit = page if index == 0 else page.context.new_page()
        try:
            audit.goto(urljoin(DEFAULT_URL.rstrip("/") + "/", path), wait_until="domcontentloaded", timeout=45_000)
            wait_main_content(audit)
            label_issues = audit.evaluate("""() => {
              const visible=e=>!!e.getClientRects().length&&getComputedStyle(e).visibility==='visible'&&!e.closest('details:not([open])');
              const controls=[...document.querySelectorAll('a[href],button,input:not([type=hidden]),select,textarea,[role=button]')].filter(visible);
              const name=e=>(e.getAttribute('aria-label')||(e.getAttribute('aria-labelledby')&&document.getElementById(e.getAttribute('aria-labelledby'))?.innerText)||e.getAttribute('title')||e.innerText||e.labels?.[0]?.innerText||'').trim();
              return {
                unnamed:controls.filter(e=>!name(e)).map(e=>e.outerHTML.slice(0,120)),
                unlabeled:[...document.querySelectorAll('input:not([type=hidden]),select,textarea')].filter(visible).filter(e=>!e.labels?.length&&!e.getAttribute('aria-label')&&!e.getAttribute('aria-labelledby')).map(e=>e.outerHTML.slice(0,120)),
                images:[...document.images].filter(visible).filter(e=>!e.hasAttribute('alt')).map(e=>e.outerHTML.slice(0,120))
              };
            }""")
            check(f"{path or 'accueil'} a un seul landmark main", audit.get_by_role("main").count() == 1)
            check(f"{path or 'accueil'} expose exactement un H1", audit.get_by_role("heading", level=1).count() == 1)
            check(f"{path or 'accueil'} contrôles ont un nom accessible", not label_issues["unnamed"], repr(label_issues["unnamed"][:5]))
            check(f"{path or 'accueil'} champs de formulaire étiquetés", not label_issues["unlabeled"], repr(label_issues["unlabeled"][:5]))
            check(f"{path or 'accueil'} images informatives ont un alt", not label_issues["images"], repr(label_issues["images"][:5]))
        finally:
            if index:
                audit.close()
    print("INFO audit DOM automatisé, ne remplace pas l’essai avec lecteur d’écran.")


def nf07(page: Page) -> None:
    def delayed_api(route):
        time.sleep(.25)
        route.continue_()
    for index, path in enumerate(MAIN_PAGES):
        current = page if index == 0 else page.context.new_page()
        current.route("**/api/**", delayed_api)
        try:
            current.goto(urljoin(DEFAULT_URL.rstrip("/") + "/", path), wait_until="domcontentloaded", timeout=45_000)
            wait_main_content(current)
            current.wait_for_timeout(700)
            content = current.locator("main").inner_text().strip()
            check(f"{path or 'accueil'} contenu essentiel visible sous latence API", bool(content))
            check(f"{path or 'accueil'} état de chargement terminé", "chargement…" not in content.lower())
        finally:
            if index:
                current.close()


def nf08(page: Page, threshold_ms: float) -> None:
    page.goto(DEFAULT_URL, wait_until="domcontentloaded", timeout=45_000)
    results = page.evaluate("""async () => {
      const routes=['/api/offers','/api/csrf','/api/search?q='+encodeURIComponent('domaine')];
      return await Promise.all(routes.map(async path=>{
        const start=performance.now();
        try {
          const response=await fetch(path,{headers:{Accept:'application/json'},cache:'no-store'});
          const body=await response.text();
          return {path,status:response.status,elapsed:performance.now()-start,bytes:body.length};
        } catch(error) { return {path,status:0,elapsed:performance.now()-start,error:String(error)}; }
      }));
    }""")
    check("trois routes GET/API mesurées", len(results) == 3, repr(results))
    for result in results:
        check(f"{result['path']} répond sans erreur HTTP", 200 <= result["status"] < 400, repr(result))
        check(f"{result['path']} sous {threshold_ms:g} ms", result["elapsed"] <= threshold_ms, f"{result['elapsed']:.1f} ms")
        print(f"INFO {result['path']}: HTTP {result['status']}, {result['bytes']} octet(s), {result['elapsed']:.1f} ms")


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
            async def virtual_user(page):
                outcomes = []
                for path in ("offres.html", "client/login.html"):
                    target = urljoin(args.url.rstrip("/") + "/", path)
                    response = await page.goto(target, wait_until="domcontentloaded", timeout=60_000)
                    await page.wait_for_load_state("networkidle", timeout=20_000)
                    body = await page.locator("body").inner_text()
                    outcomes.append((response is not None and response.status < 400, bool(body.strip())))
                return outcomes
            started = time.monotonic()
            journeys = await asyncio.gather(*(virtual_user(page) for page in pages))
            elapsed = time.monotonic() - started
            check("20 sessions ont chargé catalogue et connexion", len(journeys) == args.users and all(ok and has_content for journey in journeys for ok, has_content in journey))
            check("aucune réponse HTTP 5xx observée", not server_errors, "; ".join(server_errors[:10]))
            print(f"INFO {args.users} sessions concurrentes × catalogue + connexion en {elapsed:.2f}s; requêtes mutatives et hôtes tiers bloqués")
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
    text = "Élodie Noël — Société déjà vu, cœur, façade, €"
    requests: list[str] = []
    def search_fixture(route):
        requests.append(route.request.url)
        route.fulfill(status=200, content_type="application/json", body=json.dumps({"results":[{"label":text,"keywords":"accent UTF-8","href":"/contact.html"}]}))
    page.route("**/api/search**", search_fixture)
    page.goto(urljoin(DEFAULT_URL.rstrip("/") + "/", "contact.html"), wait_until="domcontentloaded", timeout=45_000)
    field = page.get_by_role("searchbox", name="Rechercher un service")
    field.wait_for(state="visible", timeout=15_000)
    field.fill(text)
    check("saisie UTF-8 conservée dans le champ", field.input_value() == text)
    page.get_by_text(text, exact=True).wait_for(state="visible", timeout=10_000)
    check("résultat UTF-8 rendu sans corruption", text in page.locator("#search-results").inner_text())
    query = page.evaluate("url => new URL(url).searchParams.get('q')", requests[0]) if requests else None
    check("requête API simulée conserve les caractères UTF-8 après décodage", query == text.lower(), repr(query))
    print("INFO réponses API simulées par fixture locale; aucune donnée utilisateur écrite en base.")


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
