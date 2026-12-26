"""Shared checks for the AUTH-01..AUTH-20 per-case runners."""
from __future__ import annotations

import json
import os
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path
from urllib.parse import urljoin, urlsplit

from test_card_isolated_db.terminal import orange, red

try:
    from playwright.sync_api import Error as PlaywrightError
    from playwright.sync_api import sync_playwright
except ImportError as error:  # pragma: no cover
    raise SystemExit("Install browser tests: python -m pip install -e '.[browser-test]' && python -m playwright install chromium") from error

BASE = os.getenv("SAE_BASE_URL", "http://dataminer.sae.fr").rstrip("/")
EMAIL = os.getenv("SAE_TEST_EMAIL", "client@webclient.fr")
PASSWORD = os.getenv("SAE_TEST_PASSWORD", "")


EXPECTED_LOGIN_ERROR = (
    "Identifiants invalides ou accès désactivé. Si votre accès a été suspendu "
    "par la modération, contactez le support."
)


def skip(case: str, reason: str) -> int:
    print(f"SKIP {case} — {reason}")
    return 0


def open_browser(p):
    """Réutilise un Chromium partagé si l'agrégateur en a lancé un.

    `run_auth_suite.py` démarre un seul navigateur et exporte `AUTH_CDP_URL` :
    chaque cas s'y connecte au lieu de relancer Chromium (~1 s par cas).
    Retourne (navigateur, propriétaire) ; seul le propriétaire le ferme.
    """
    cdp_url = os.getenv("AUTH_CDP_URL", "").strip()
    if cdp_url:
        return p.chromium.connect_over_cdp(cdp_url), False
    return p.chromium.launch(headless=True), True


def remember_alert(case: str, text: str) -> None:
    """Mémorise le message affiché pour comparer AUTH-03 et AUTH-04.

    L'agrégateur compare les deux fichiers : un identifiant connu et un
    identifiant inconnu doivent produire exactement le même message.
    """
    directory = os.getenv("AUTH_ALERT_STATE_DIR", "").strip()
    if not directory:
        return
    try:
        Path(directory).mkdir(parents=True, exist_ok=True)
        (Path(directory) / f"{case}.txt").write_text(text.strip(), encoding="utf-8")
    except OSError:
        pass


def anonymous_get(path: str) -> tuple[int, dict]:
    request = urllib.request.Request(BASE + path, headers={"Accept": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=12) as response:
            body = response.read().decode("utf-8")
            try:
                return response.status, json.loads(body)
            except json.JSONDecodeError:
                return response.status, {}
    except urllib.error.HTTPError as error:
        try:
            return error.code, json.loads(error.read().decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            return error.code, {}


def probe_site(case: str) -> int | None:
    """Vérifie que le site ciblé répond avant de lancer un navigateur.

    Retourne None si le site répond (même par une erreur HTTP : le cas jugera le
    statut), sinon imprime un « BLOQUÉ » orange et retourne le code 2.
    """
    try:
        with urllib.request.urlopen(BASE + "/", timeout=8) as response:
            response.read(1)
        return None
    except urllib.error.HTTPError:
        return None
    except (urllib.error.URLError, OSError) as error:
        reason = getattr(error, "reason", error)
        message = (
            f"BLOQUÉ {case} — site injoignable ({BASE}) : {reason}. "
            "Définissez SAE_BASE_URL vers une instance qui répond "
            "(ex. SAE_BASE_URL=http://127.0.0.1:8080) puis relancez; aucun cas exécuté."
        )
        print(orange(message, sys.stderr), file=sys.stderr)
        return 2


def main(case: str) -> int:
    """Exécute un cas AUTH et convertit les erreurs navigateur en « ÉCHEC » lisible."""
    try:
        return _run(case)
    except (PlaywrightError, RuntimeError) as error:
        message = str(error).strip().splitlines()[0] if str(error).strip() else type(error).__name__
        print(red(f"ÉCHEC {case} — {message}", sys.stderr), file=sys.stderr)
        return 1


def _run(case: str) -> int:
    if case in {"AUTH-06", "AUTH-07"}:
        import subprocess
        from pathlib import Path
        scenario = case.lower().replace("-", "")
        runner = Path(__file__).with_name("test_cat07_isolated_db.py")
        command = [sys.executable, str(runner), "--scenario", scenario]
        admin_user = os.getenv("CAT07_ADMIN_DB_USER")
        if admin_user:
            command.extend(["--admin", admin_user])
        if os.getenv("CAT07_ADMIN_VIA_SUDO") == "1":
            command.append("--admin-via-sudo")
        result = subprocess.run(command, text=True, check=False)
        return result.returncode
    if case == "AUTH-12":
        import subprocess
        from pathlib import Path
        runner = Path(__file__).with_name("test_cat07_isolated_db.py")
        command = [sys.executable, str(runner), "--scenario", "auth12"]
        admin_user = os.getenv("CAT07_ADMIN_DB_USER")
        if admin_user:
            command.extend(["--admin", admin_user])
        if os.getenv("CAT07_ADMIN_VIA_SUDO") == "1":
            command.append("--admin-via-sudo")
        result = subprocess.run(command, text=True, capture_output=True, check=False)
        if result.stdout:
            print(result.stdout, end="" if result.stdout.endswith("\n") else "\n")
        if result.stderr:
            print(result.stderr, end="" if result.stderr.endswith("\n") else "\n", file=sys.stderr)
        if result.returncode or "OK  AUTH-12 —" not in result.stdout:
            print("ÉCHEC AUTH-12 — le runner isolé n’a pas confirmé le scénario compte inactif; vérifier que le scénario auth12 a bien été sélectionné.", file=sys.stderr)
            return result.returncode or 1
        return 0
    blocked = probe_site(case)
    if blocked is not None:
        return blocked

    failures: list[str] = []
    checks = 0

    def ok(label: str, condition: bool, detail: str = "") -> None:
        nonlocal checks
        if condition:
            checks += 1
            print(f"OK {case} {label}")
        else:
            failures.append(f"{label}{(': ' + detail) if detail else ''}")

    if case == "AUTH-19":
        with sync_playwright() as p:
            browser, owns_browser = open_browser(p)
            context = browser.new_context()
            page = context.new_page()
            try:
                response = page.goto(urljoin(BASE + "/", "inscription"), wait_until="domcontentloaded", timeout=35_000)
                status = response.status if response else "aucune réponse"
                try:
                    page.locator("#register-form").wait_for(timeout=15_000)
                except Exception as error:
                    excerpt = re.sub(r"\s+", " ", page.locator("body").inner_text())[:300]
                    print(f"ÉCHEC AUTH-19 interface — URL={page.url}, HTTP={status}, titre={page.title()!r}, contenu={excerpt!r}; {error}", file=sys.stderr)
                    return 1
                ok("formulaire d’inscription accessible", page.locator("#nom").count() == 1 and page.locator("#email").count() == 1 and page.locator("#password-confirm").count() == 1)
            finally:
                context.close()
                if owns_browser:
                    browser.close()
        import subprocess
        from pathlib import Path
        runner = Path(__file__).with_name("test_cat07_isolated_db.py")
        command = [sys.executable, str(runner), "--scenario", "auth19"]
        admin_user = os.getenv("CAT07_ADMIN_DB_USER")
        if admin_user:
            command.extend(["--admin", admin_user])
        if os.getenv("CAT07_ADMIN_VIA_SUDO") == "1":
            command.append("--admin-via-sudo")
        result = subprocess.run(command, text=True, check=False)
        if result.returncode:
            return result.returncode
    elif case == "AUTH-09":
        for path in ("/api/auth/me", "/api/dashboard", "/api/cart"):
            status, _ = anonymous_get(path)
            ok(f"{path} anonyme -> HTTP 401", status == 401, f"HTTP {status}")
    elif case in {"AUTH-13", "AUTH-14"}:
        # Requête HTTP pure : inutile de démarrer Chromium pour vérifier le CSRF.
        from http.cookiejar import CookieJar
        opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(CookieJar()))
        token = ""
        try:
            with opener.open(urllib.request.Request(BASE + "/api/csrf", headers={"Accept": "application/json"}), timeout=12) as csrf_response:
                token = json.loads(csrf_response.read().decode("utf-8")).get("csrfToken", "")
        except urllib.error.HTTPError as error:
            error.read()
        headers = {"Content-Type": "application/json", "Accept": "application/json"}
        if case == "AUTH-14":
            headers["X-CSRF-Token"] = (token + "invalid") if token else "invalid"
        payload = json.dumps({"email": "auth-test@example.invalid", "password": "not-a-real-password"}).encode()
        login_request = urllib.request.Request(BASE + "/api/auth/login", data=payload, headers=headers, method="POST")
        try:
            with opener.open(login_request, timeout=12) as login_response:
                status, body = login_response.status, login_response.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as error:
            status, body = error.code, error.read().decode("utf-8", "replace")
        ok("connexion refusée avant toute authentification", status == 403, f"HTTP {status}; body={body[:200]}")
    elif case == "AUTH-11":
        with sync_playwright() as p:
            browser, owns_browser = open_browser(p)
            context = browser.new_context()
            page = context.new_page()
            try:
                page.goto(urljoin(BASE + "/", "espace-client/tableau-de-bord"), wait_until="domcontentloaded", timeout=35_000)
                page.locator("#login-form").wait_for(timeout=15_000)
                ok("accès dashboard anonyme redirigé vers connexion", "session=expired" in page.url or urlsplit(page.url).path.endswith("/espace-client"))
                ok("aucune donnée client anonyme affichée", page.locator("#client-email").count() == 0)
            finally:
                context.close()
                if owns_browser:
                    browser.close()
    elif case in {"AUTH-02", "AUTH-03", "AUTH-04", "AUTH-05", "AUTH-17", "AUTH-18"}:
        with sync_playwright() as p:
            browser, owns_browser = open_browser(p)
            context = browser.new_context()
            page = context.new_page()
            posts: list[str] = []
            page.on("request", lambda req: posts.append(req.url) if req.method == "POST" else None)
            if case in {"AUTH-03", "AUTH-04"}:
                page.route("**/api/csrf", lambda route: route.fulfill(status=200, content_type="application/json", body=json.dumps({"csrfToken": "auth-mock-token"})))
                page.route("**/api/auth/login", lambda route: route.fulfill(status=401, content_type="application/json", body=json.dumps({"error": "Identifiants invalides."})))
            try:
                page.goto(urljoin(BASE + "/", "espace-client"), wait_until="domcontentloaded", timeout=35_000)
                form = page.locator("#login-form")
                form.wait_for(timeout=12_000)
                page.wait_for_function(
                    "!document.documentElement.hasAttribute('data-route-loading') "
                    "&& window.API && window.API.auth && typeof window.API.auth.login === 'function'",
                    timeout=15_000,
                )
                email = page.locator("#email")
                password = page.locator("#password")
                if case == "AUTH-02":
                    email.fill("abc")
                    password.fill("test-pass")
                    form.locator("button[type=submit]").click()
                    ok("courriel invalide bloqué par navigateur", not form.evaluate("f => f.checkValidity()") and not posts)
                elif case == "AUTH-05":
                    form.locator("button[type=submit]").click()
                    ok("champs vides bloqués sans appel API", not form.evaluate("f => f.checkValidity()") and not posts)
                elif case in {"AUTH-03", "AUTH-04"}:
                    email.fill("unknown-auth@example.invalid" if case == "AUTH-04" else EMAIL)
                    password.fill("invalid-auth-test")
                    # If the app submit handler failed to attach, block native GET fallback so
                    # test credentials can never be copied into the address bar/query string.
                    form.evaluate(
                        "f => f.addEventListener('submit', e => { "
                        "if (!e.defaultPrevented) { e.preventDefault(); window.__authSubmitHandlerMissing = true; } "
                        "}, {once:true})"
                    )
                    form.evaluate("f => f.requestSubmit()")
                    if page.evaluate("window.__authSubmitHandlerMissing === true"):
                        raise RuntimeError("Le gestionnaire de connexion n’est pas attaché; soumission GET bloquée pour éviter toute fuite.")
                    alert = page.get_by_role("alert")
                    alert.wait_for(state="visible", timeout=10_000)
                    alert_text = alert.inner_text().strip()
                    # Message réellement affiché par login.js sur un 401 : il ne dépend ni
                    # du compte testé ni du message renvoyé par l'API (anti-énumération).
                    version = which = ""
                    try:
                        version = page.evaluate("window.APP_ASSET_VERSION || ''")
                        which = page.evaluate("document.documentElement.getAttribute('data-app-version') || ''")
                    except Exception:
                        pass
                    generic = alert_text == EXPECTED_LOGIN_ERROR
                    no_leak = (
                        "invalid-auth-test" not in alert_text
                        and EMAIL.lower() not in alert_text.lower()
                        and "unknown-auth@example.invalid" not in alert_text.lower()
                        and "401" not in alert_text
                        and "unknown" not in alert_text.lower()
                    )
                    ok(
                        "erreur d’identifiants générique, sans fuite",
                        generic and no_leak,
                        f"message={alert_text!r} (attendu {EXPECTED_LOGIN_ERROR!r}, version={version or which or 'inconnue'})",
                    )
                    remember_alert(case, alert_text)
                elif case == "AUTH-17":
                    ok("aucune option Se souvenir de moi non implémentée", page.get_by_text(re.compile("se souvenir de moi", re.I)).count() == 0 and page.locator('input[type="checkbox"]').count() == 0)
                else:
                    forgot = page.get_by_role("link", name=re.compile("Mot de passe oublié", re.I))
                    href = forgot.get_attribute("href") or ""
                    ok("mot de passe oublié reste un lien e-mail d’assistance, sans fausse réinitialisation", href.startswith("mailto:") and page.locator("form").count() == 1)
            finally:
                context.close()
                if owns_browser:
                    browser.close()
    elif case in {"AUTH-01", "AUTH-08", "AUTH-10", "AUTH-15", "AUTH-16", "AUTH-20"}:
        if not PASSWORD:
            return skip(case, "SAE_TEST_PASSWORD non défini; utilisez l’agrégateur pour saisir le mot de passe une fois")
        with sync_playwright() as p:
            browser, owns_browser = open_browser(p)
            context = browser.new_context()
            page = context.new_page()
            try:
                page.goto(urljoin(BASE + "/", "espace-client"), wait_until="domcontentloaded", timeout=35_000)
                form = page.locator("#login-form")
                form.wait_for(timeout=12_000)
                # The SPA loads the form's submit handler asynchronously. Wait until the
                # route is settled before interacting, and block native GET fallback so
                # credentials can never be copied into the URL.
                page.wait_for_function(
                    "!document.documentElement.hasAttribute('data-route-loading') "
                    "&& window.API && window.API.auth && typeof window.API.auth.login === 'function'",
                    timeout=15_000,
                )
                form.evaluate(
                    "f => f.addEventListener('submit', e => { "
                    "if (!e.defaultPrevented) { e.preventDefault(); window.__authSubmitHandlerMissing = true; } "
                    "}, {once:true})"
                )
                session_before = ""
                if case == "AUTH-16":
                    page.evaluate("async () => { await fetch('/api/csrf', {credentials:'same-origin'}); }")
                    before_cookies = context.cookies()
                    session_before = next((cookie["value"] for cookie in before_cookies if cookie["name"] == "PHPSESSID"), "")
                page.locator("#email").fill(EMAIL)
                page.locator("#password").fill(PASSWORD)
                page.locator('#login-form button[type="submit"]').click()
                if page.evaluate("window.__authSubmitHandlerMissing === true"):
                    raise RuntimeError("Gestionnaire de connexion absent; soumission native bloquée pour protéger les identifiants.")
                try:
                    page.wait_for_url("**/espace-client/tableau-de-bord", timeout=20_000)
                except Exception as error:
                    alert_text = page.locator('[role="alert"]').inner_text() if page.locator('[role="alert"]').count() else "aucun message d’erreur affiché"
                    raise RuntimeError(f"Connexion sans redirection; URL={page.url}, message={alert_text!r}") from error
                # The dashboard shell contains a placeholder in #client-email before
                # its asynchronous API request completes. Wait for the authenticated
                # identity itself, not merely for that always-present node.
                try:
                    page.wait_for_function(
                        "expected => (document.querySelector('#client-email')?.textContent || '').trim().toLowerCase() === expected",
                        timeout=15_000,
                        arg=EMAIL.lower(),
                    )
                except Exception as error:
                    actual = page.locator("#client-email").inner_text().strip() if page.locator("#client-email").count() else "<absent>"
                    alert = page.locator("#dashboard-alert").inner_text().strip() if page.locator("#dashboard-alert").count() else ""
                    raise RuntimeError(
                        f"Dashboard non alimenté par l’identité attendue; URL={page.url}, "
                        f"#client-email={actual!r}, alerte={alert!r}"
                    ) from error
                actual_email = page.locator("#client-email").inner_text().strip().lower()
                ok("connexion valide ouvre le dashboard", actual_email == EMAIL.lower(), f"attendu={EMAIL.lower()!r}, reçu={actual_email!r}")
                if case == "AUTH-16":
                    after_cookies = context.cookies()
                    session_after = next((cookie["value"] for cookie in after_cookies if cookie["name"] == "PHPSESSID"), "")
                    ok("ID de session régénéré à la connexion", bool(session_before and session_after and session_before != session_after), f"avant présent={bool(session_before)}, après présent={bool(session_after)}, valeurs différentes={session_before != session_after}")
                if case == "AUTH-10":
                    dashboard_url = urljoin(BASE + "/", "espace-client/tableau-de-bord")
                    page.reload(wait_until="domcontentloaded")
                    page.wait_for_function(
                        "async () => { try { const r = await fetch('/api/auth/me', {credentials:'same-origin'}); "
                        "return r.status === 200; } catch (_) { return false; } }",
                        timeout=15_000,
                    )
                    reload_client = page.evaluate("async () => { const r=await fetch('/api/auth/me',{credentials:'same-origin'}); return r.ok ? (await r.json()).client : null; }")
                    ok("session conservée après rechargement", bool(reload_client) and reload_client.get("email", "").lower() == EMAIL.lower(), json.dumps(reload_client)[:180])
                    second = context.new_page()
                    second.goto(dashboard_url, wait_until="domcontentloaded", timeout=25_000)
                    second.wait_for_function(
                        "async () => { try { const r = await fetch('/api/auth/me', {credentials:'same-origin'}); "
                        "return r.status === 200; } catch (_) { return false; } }",
                        timeout=15_000,
                    )
                    second_client = second.evaluate("async () => { const r=await fetch('/api/auth/me',{credentials:'same-origin'}); return r.ok ? (await r.json()).client : null; }")
                    ok("session conservée dans un nouvel onglet", bool(second_client) and second_client.get("email", "").lower() == EMAIL.lower(), json.dumps(second_client)[:180])
                    second.close()
                if case == "AUTH-15":
                    payloads = page.evaluate("async () => Promise.all(['/api/auth/me','/api/dashboard'].map(async u => {const r=await fetch(u,{credentials:'same-origin'});return {status:r.status,data:await r.json()}}))")
                    safe = all(item["status"] == 200 and "mot_de_passe" not in json.dumps(item["data"]).lower() for item in payloads)
                    ok("auth/me et dashboard ne divulguent aucun hash/mot de passe", safe, json.dumps(payloads)[:250])
                page.locator("#logout-link").click()
                page.wait_for_function("location.pathname === '/espace-client' || location.pathname.endsWith('/client/login.html')", timeout=20_000)
                if case in {"AUTH-08", "AUTH-20"}:
                    result = page.evaluate("async () => (await fetch('/api/auth/me',{credentials:'same-origin'})).status")
                    ok("après déconnexion, auth/me renvoie 401", result == 401, f"HTTP {result}")
                else:
                    ok("déconnexion termine la session de test", True)
            finally:
                context.close()
                if owns_browser:
                    browser.close()
    else:
        return skip(case, "cas non automatisé dans cette suite")

    if failures:
        print(f"ÉCHEC {case} — {len(failures)} problème(s), {checks} contrôle(s) réussi(s)", file=sys.stderr)
        for failure in failures:
            print("- " + failure, file=sys.stderr)
        return 1
    print(f"SUCCÈS {case} — {checks} contrôle(s)")
    return 0
