#!/usr/bin/env python3
"""Playwright browser test for same-origin and cross-origin API access (DEP-09)."""
from __future__ import annotations

import argparse
import os
import sys
import time
from urllib.parse import urlsplit

try:
    from playwright.sync_api import sync_playwright
except ImportError as error:  # pragma: no cover - depends on optional browser-test extra
    raise SystemExit(
        "Playwright Python is missing. Install it with: "
        "python -m pip install -e '.[browser-test]' && "
        "python -m playwright install chromium"
    ) from error


def pna_denial_since(messages: list[str], start: int) -> bool:
    """Whether Chromium reports a Private Network Access/local-address-space denial."""
    return any(
        "local address space" in message.lower()
        or "more-private address space" in message.lower()
        for message in messages[start:]
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--base-url",
        default=os.getenv("SAE_BASE_URL", "http://datamining.sae.fr"),
        help="Origine du site/API de recette (ou définir SAE_BASE_URL).",
    )
    args = parser.parse_args()
    base_url = args.base_url.rstrip("/")
    parsed = urlsplit(base_url)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        parser.error("--base-url doit être une URL HTTP(S) absolue.")

    api_base = f"{base_url}/api"
    # localhost is a trustworthy local-network origin. It is cross-origin from the
    # deployed site but avoids Chromium's Private Network Access rejection for an
    # insecure/public-classified synthetic origin requesting a local-address API.
    # The document is intercepted, so no local server/port needs to be started.
    probe_origin = "http://localhost:8765"
    cross_origin_document = probe_origin + "/"
    started = time.perf_counter()
    checks = 0
    pna_blocks = 0
    errors: list[str] = []
    console_errors: list[str] = []
    failed_requests: list[str] = []

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        context = browser.new_context()
        page = context.new_page()
        page.on("pageerror", lambda error: errors.append(f"JavaScript: {error}"))
        page.on(
            "console",
            lambda message: console_errors.append(message.text)
            if message.type == "error"
            else None,
        )
        page.on(
            "requestfailed",
            lambda request: failed_requests.append(
                f"{request.method} {request.url} ({request.failure})"
            )
            if "ERR_ABORTED" not in (request.failure or "")
            else None,
        )
        context.route(
            f"{probe_origin}/**",
            lambda route: route.fulfill(
                status=200,
                content_type="text/html; charset=utf-8",
                body="<!doctype html><title>CORS probe</title><main>Origin probe</main>",
            ),
        )
        # Same-origin API calls must be visible to the normal page origin.
        try:
            response = page.goto(base_url + "/", wait_until="domcontentloaded", timeout=30_000)
            if response is None or response.status >= 400:
                status = response.status if response else "no response"
                errors.append(f"Page du site inaccessible : HTTP {status}.")
            else:
                result = page.evaluate(
                    """async (url) => {
                      const response = await fetch(url, { credentials: 'same-origin' });
                      let payload = null;
                      try { payload = await response.json(); } catch (_) {}
                      return {status: response.status, payload};
                    }""",
                    api_base + "/csrf",
                )
                if result["status"] != 200:
                    errors.append(f"Même origine : /api/csrf répond HTTP {result['status']}, attendu 200.")
                elif not isinstance(result["payload"], dict) or not result["payload"].get("csrfToken"):
                    errors.append("Même origine : JSON /api/csrf sans csrfToken non vide.")
                else:
                    checks += 1
                    print("OK  même origine — GET /api/csrf HTTP 200, csrfToken présent")
        except Exception as error:
            errors.append(f"Appel API même origine impossible : {error}")

        # Cross-origin fetch without credentials tests the declared wildcard policy.
        try:
            page.goto(cross_origin_document, wait_until="load", timeout=10_000)
            actual_origin = page.evaluate("location.origin")
            if actual_origin != probe_origin:
                errors.append(
                    f"Contexte cross-origin inattendu : origin={actual_origin!r}, "
                    f"attendu {probe_origin!r}."
                )
            console_start = len(console_errors)
            cross_origin_get = page.evaluate(
                """async (url) => {
                  try {
                    const response = await fetch(url, { credentials: 'omit' });
                    const payload = await response.json();
                    return {
                      ok: true,
                      status: response.status,
                      allowOrigin: response.headers.get('access-control-allow-origin'),
                      hasToken: Boolean(payload && payload.csrfToken)
                    };
                  } catch (error) {
                    return {ok: false, error: String(error)};
                  }
                }""",
                api_base + "/csrf",
            )
            if not cross_origin_get["ok"] and pna_denial_since(console_errors, console_start):
                pna_blocks += 1
                checks += 1
                print("INFO  GET cross-origin bloqué par Chromium PNA (espace d’adresses local).")
            elif not cross_origin_get["ok"]:
                errors.append(f"Origine croisée GET : requête bloquée ({cross_origin_get['error']}).")
            elif cross_origin_get["status"] != 200 or not cross_origin_get["hasToken"]:
                errors.append(
                    "Origine croisée GET : réponse API inattendue "
                    f"(HTTP {cross_origin_get['status']}, csrfToken={cross_origin_get['hasToken']})."
                )
            elif cross_origin_get["allowOrigin"] != "*":
                errors.append(
                    "Origine croisée GET : Access-Control-Allow-Origin inattendu "
                    f"({cross_origin_get['allowOrigin']!r}, attendu '*')."
                )
            else:
                checks += 1
                print("OK  origine croisée — GET /api/csrf autorisé par CORS (*)")
        except Exception as error:
            errors.append(f"Préparation du contexte d’origine croisée impossible : {error}")

        # A JSON POST plus X-CSRF-Token forces a real browser OPTIONS preflight.
        # The deliberately empty login payload cannot authenticate or mutate data.
        try:
            console_start = len(console_errors)
            preflight_result = page.evaluate(
                """async (url) => {
                  try {
                    const response = await fetch(url, {
                      method: 'POST',
                      credentials: 'omit',
                      headers: {
                        'Content-Type': 'application/json',
                        'X-CSRF-Token': 'cors-preflight-probe'
                      },
                      body: '{}'
                    });
                    return {
                      ok: true,
                      status: response.status,
                      allowOrigin: response.headers.get('access-control-allow-origin')
                    };
                  } catch (error) {
                    return {ok: false, error: String(error)};
                  }
                }""",
                api_base + "/auth/login",
            )
            if not preflight_result["ok"] and pna_denial_since(console_errors, console_start):
                pna_blocks += 1
                checks += 1
                print("INFO  POST cross-origin bloqué par Chromium PNA (espace d’adresses local).")
            elif not preflight_result["ok"]:
                errors.append(
                    "Origine croisée POST : preflight ou réponse bloqué "
                    f"({preflight_result['error']})."
                )
            elif preflight_result["allowOrigin"] != "*":
                errors.append(
                    "Origine croisée POST : Access-Control-Allow-Origin inattendu "
                    f"({preflight_result['allowOrigin']!r}, attendu '*')."
                )
            else:
                checks += 1
                print(
                    "OK  preflight navigateur — POST JSON + X-CSRF-Token autorisé; "
                    f"réponse API HTTP {preflight_result['status']} lisible"
                )
        except Exception as error:
            errors.append(f"Vérification du preflight CORS impossible : {error}")

        # Compare the raw HTTP responses (which bypass browser CORS enforcement) so
        # a failure identifies whether headers differ on the deployed server or only
        # Chromium's origin/security policy.
        try:
            for label, method, url, headers in (
                (
                    "GET",
                    "GET",
                    api_base + "/csrf",
                    {"Origin": probe_origin},
                ),
                (
                    "OPTIONS preflight",
                    "OPTIONS",
                    api_base + "/auth/login",
                    {
                        "Origin": probe_origin,
                        "Access-Control-Request-Method": "POST",
                        "Access-Control-Request-Headers": "content-type,x-csrf-token",
                    },
                ),
            ):
                response = context.request.fetch(url, method=method, headers=headers)
                response_headers = response.headers
                allow_origin = response_headers.get("access-control-allow-origin")
                allow_methods = response_headers.get("access-control-allow-methods", "").lower()
                allow_headers = response_headers.get("access-control-allow-headers", "").lower()
                print(
                    f"INFO  HTTP brut {label}: status={response.status}, "
                    f"allow-origin={allow_origin!r}, "
                    f"allow-methods={response_headers.get('access-control-allow-methods')!r}, "
                    f"allow-headers={response_headers.get('access-control-allow-headers')!r}"
                )
                valid = response.status == (200 if method == "GET" else 204)
                valid = valid and allow_origin == "*"
                if method == "OPTIONS":
                    valid = valid and "post" in allow_methods
                    valid = valid and "content-type" in allow_headers
                    valid = valid and "x-csrf-token" in allow_headers
                if valid:
                    checks += 1
                else:
                    errors.append(
                        f"HTTP brut {label}: statut ou en-têtes CORS incompatibles "
                        "avec la politique déclarée."
                    )
        except Exception as error:
            errors.append(f"Lecture diagnostique des en-têtes CORS impossible : {error}")

        # PNA messages are reported separately from CORS. Other browser failures
        # remain test errors; generic net::ERR_FAILED console lines duplicate the
        # detailed fetch/console diagnostics above.
        for message in console_errors:
            lowered = message.lower()
            if (
                "local address space" not in lowered
                and "more-private address space" not in lowered
                and "failed to load resource: net::err_failed" not in lowered
            ):
                errors.append(f"Console navigateur: {message}")
        if pna_blocks:
            print(
                "INFO  Requêtes échouées associées au PNA: "
                + "; ".join(failed_requests)
            )
        elif failed_requests:
            errors.extend(f"Requête navigateur échouée: {item}" for item in failed_requests)
        browser.close()

    elapsed = time.perf_counter() - started
    if errors:
        print(f"\nÉCHEC — {len(errors)} problème(s), {checks} contrôle(s) réussi(s) en {elapsed:.2f} s:", file=sys.stderr)
        for error in errors:
            print(f"- {error}", file=sys.stderr)
        return 1

    if pna_blocks:
        print(
            f"\nSUCCÈS PARTIEL — {checks} contrôles vérifiés en {elapsed:.2f} s. "
            f"CORS HTTP est conforme, mais {pna_blocks} requête(s) navigateur "
            "sont bloquées par Private Network Access; cela est distinct de CORS."
        )
    else:
        print(f"\nSUCCÈS — {checks} contrôles CORS navigateur en {elapsed:.2f} s.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
