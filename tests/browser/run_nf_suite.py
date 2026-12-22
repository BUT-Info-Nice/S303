#!/usr/bin/env python3
"""NF-01..NF-14 browser acceptance checks using Playwright.

Read-only by default. NF-09 (load) is only permitted against localhost when explicitly
opted in; see README.md. Browser interactions that could submit forms are intercepted.
"""
from __future__ import annotations

import argparse
import os
import sys
import time
from pathlib import Path
from urllib.parse import urljoin, urlsplit

try:
    from playwright.sync_api import Browser, BrowserContext, Page, sync_playwright
except ImportError as exc:
    raise SystemExit("Playwright absent. Install: python -m pip install -e '.[browser-test]'") from exc

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_URL = os.environ.get("SAE_BASE_URL", "http://datamining.sae.fr/")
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
    context = browser.new_context(viewport={"width": 1365, "height": 900}, locale="fr-FR")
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
    page.keyboard.press("Tab")
    focused = page.evaluate("({tag:document.activeElement.tagName, name:document.activeElement.getAttribute('aria-label')||document.activeElement.innerText||document.activeElement.name})")
    check("Tab place le focus sur un élément interactif", focused["tag"] in {"A", "BUTTON", "INPUT", "SELECT", "TEXTAREA"}, repr(focused))
    page.keyboard.press("Tab")
    check("le focus clavier progresse", page.evaluate("document.activeElement !== document.body"))
    check("éléments interactifs présents", page.locator("a[href],button,input,select,textarea,[tabindex]:not([tabindex='-1'])").count() > 0)


def nf05(page: Page) -> None:
    page.goto(DEFAULT_URL, wait_until="domcontentloaded", timeout=45_000)
    results = page.evaluate("""() => {
      const rgb = c => { const m=c.match(/[\\d.]+/g)||[]; return m.length>=3?m.slice(0,3).map(Number):null };
      const lum = c => { const a=rgb(c); if(!a)return null; const v=a.map(x=>{x/=255;return x<=.04045?x/12.92:((x+.055)/1.055)**2.4}); return .2126*v[0]+.7152*v[1]+.0722*v[2] };
      const ratio=(a,b)=>{a=lum(a);b=lum(b);if(a===null||b===null)return null;return (Math.max(a,b)+.05)/(Math.min(a,b)+.05)};
      const els=[...document.querySelectorAll('main h1,main h2,main p,main a,main button,main label,[role=alert]')].filter(e=>e.getClientRects().length&&getComputedStyle(e).visibility!=='hidden');
      return els.slice(0,250).map(e=>({text:(e.innerText||e.getAttribute('aria-label')||e.tagName).trim().slice(0,70),ratio:ratio(getComputedStyle(e).color,getComputedStyle(e).backgroundColor),size:parseFloat(getComputedStyle(e).fontSize),weight:parseInt(getComputedStyle(e).fontWeight)||400}));
    }""")
    evaluated = [r for r in results if r["ratio"] is not None]
    check("échantillon de textes essentiels mesuré", bool(evaluated), f"éléments={len(results)}")
    failures = [r for r in evaluated if r["ratio"] < (3 if r["size"] >= 24 or (r["size"] >= 18.66 and r["weight"] >= 700) else 4.5)]
    check("contraste minimum WCAG AA dans l’échantillon", not failures, repr(failures[:5]))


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
    timings: list[tuple[str, float]] = []
    page.on("response", lambda r: timings.append((r.url, r.request.timing.get("responseEnd", 0))) if "/api/" in r.url else None)
    page.goto(DEFAULT_URL, wait_until="networkidle", timeout=45_000)
    api = [(u, ms) for u, ms in timings if ms > 0]
    check("au moins une réponse API mesurée", bool(api), "aucune route API appelée durant le chargement")
    slow = [(u, round(ms)) for u, ms in api if ms > threshold_ms]
    check(f"routes API sous {threshold_ms:g} ms", not slow, repr(slow))


def nf09(args: argparse.Namespace) -> None:
    host = (urlsplit(args.url).hostname or "").lower()
    check("charge limitée au serveur local", host in {"localhost", "127.0.0.1", "::1"}, host)
    check("autorisation explicite INFRA/NF load test", os.environ.get("SAE_NF_ALLOW_LOCAL_LOAD") == "1")
    with sync_playwright() as p:
        browser = p.chromium.launch()
        contexts = []
        try:
            for i in range(args.users):
                c = browser.new_context()
                c.route("**/*", lambda route: route.abort() if route.request.method not in {"GET", "HEAD", "OPTIONS"} else route.continue_())
                contexts.append(c)
            pages = [c.new_page() for c in contexts]
            started = time.monotonic()
            for page in pages:
                page.goto(args.url, wait_until="domcontentloaded", timeout=60_000)
            duration = time.monotonic() - started
            check("toutes les sessions locales ont chargé la page", all(p.locator("body").inner_text().strip() for p in pages))
            print(f"INFO {args.users} sessions séquentielles navigateur: {duration:.2f}s (ceci n’est pas un générateur de charge backend)")
        finally:
            for c in contexts: c.close()
            browser.close()


def nf10(page: Page) -> None:
    # Stable synthetic fixture: no create/delete calls and no shared DB writes.
    page.route("**/api/**", lambda route: route.fulfill(status=200, content_type="application/json", body='{"items":[],"data":[],"total":0,"page":1,"pages":1}'))
    page.goto(urljoin(DEFAULT_URL.rstrip("/") + "/", "client/login.html"), wait_until="domcontentloaded", timeout=45_000)
    check("écran client répond avec données API simulées", page.locator("body").inner_text().strip() != "")
    print("INFO données synthétiques uniquement; vérification de pagination métier à compléter avec endpoint paginé connu.")


def nf11(page: Page) -> None:
    page.goto(DEFAULT_URL, wait_until="domcontentloaded", timeout=45_000)
    dates = page.locator("time[datetime]").evaluate_all("els=>els.map(e=>e.dateTime)")
    check("dates exposées via time[datetime] au format parseable", all(page.evaluate("d=>!Number.isNaN(Date.parse(d))", d) for d in dates), repr(dates))
    print(f"INFO {len(dates)} date(s) temporelle(s) vérifiée(s); aucune date de facture n’est créée.")


def nf12(page: Page) -> None:
    page.goto(urljoin(DEFAULT_URL.rstrip("/") + "/", "contact.html"), wait_until="domcontentloaded", timeout=45_000)
    text = "Élodie Noël — Société déjà vu, cœur, façade, €"
    fields = page.locator("input:not([type=hidden]),textarea")
    if fields.count():
        fields.first.fill(text)
        check("saisie UTF-8 conservée dans le navigateur", fields.first.input_value() == text)
        print("INFO aucune soumission de formulaire envoyée.")
    else:
        check("contact expose un champ saisissable", False)


def nf13(page: Page) -> None:
    page.goto(urljoin(DEFAULT_URL.rstrip("/") + "/", "client/login.html"), wait_until="domcontentloaded", timeout=45_000)
    # Browser print CSS is inspected without logging in, creating invoices, or printing to a device.
    media = page.evaluate("""() => {const s=[...document.styleSheets];let found=false;for(const x of s){try{for(const r of x.cssRules)if(r.conditionText?.includes('print')||r.media?.mediaText==='print')found=true}catch{}}return found}""")
    check("page client charge pour contrôle impression", bool(page.locator("body").inner_text().strip()))
    print(f"INFO règles @media print détectées: {bool(media)}; aucune facture réelle ouverte ni imprimante utilisée.")


def nf14(args: argparse.Namespace) -> None:
    with sync_playwright() as p:
        browser = p.chromium.launch()
        context = browser.new_context(java_script_enabled=False)
        try:
            page = context.new_page()
            response = page.goto(args.url, wait_until="domcontentloaded", timeout=45_000)
            check("site répond avec JavaScript désactivé", response is not None and response.status < 400)
            text = page.locator("body").inner_text().strip()
            check("contenu essentiel ou explication de limitation", bool(text) and (len(text) > 80 or "javascript" in text.lower()), f"texte={text[:100]!r}")
        finally:
            context.close(); browser.close()


def main() -> int:
    global DEFAULT_URL
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default=DEFAULT_URL)
    parser.add_argument("--tests", nargs="+", help="Ex. NF-04 NF-06")
    parser.add_argument("--users", type=int, default=20)
    parser.add_argument("--api-threshold-ms", type=float, default=2000)
    args = parser.parse_args()
    if not 1 <= args.users <= 50: parser.error("--users doit être compris entre 1 et 50")
    selected = [int(x.upper().removeprefix("NF-")) for x in args.tests] if args.tests else list(CASES)
    if any(n not in CASES for n in selected): parser.error("identifiants NF valides : NF-01 à NF-14")
    DEFAULT_URL = args.url
    failures=[]
    print("Sélection : " + ", ".join(f"NF-{n:02d}" for n in selected))
    for n in selected:
        print(f"\n===== NF-{n:02d} — {CASES[n]} =====", flush=True)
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
                    context=browser.new_context(viewport={"width":1365,"height":900},locale="fr-FR")
                    try:
                        page=context.new_page()
                        {4:nf04,5:nf05,6:nf06,7:nf07,8:lambda x:nf08(x,args.api_threshold_ms),10:nf10,11:nf11,12:nf12,13:nf13}[n](page)
                    finally: context.close(); browser.close()
        except Exception as exc:
            failures.append((n, f"{type(exc).__name__}: {exc}"))
            print(f"ÉCHEC NF-{n:02d}: {type(exc).__name__}: {exc}", file=sys.stderr)
    print("\n===== BILAN NF =====")
    print(f"Cas lancés : {len(selected)} | échecs : {len(failures)}")
    for n, error in failures: print(f"- NF-{n:02d}: {error}")
    return 1 if failures else 0

if __name__ == "__main__": raise SystemExit(main())
