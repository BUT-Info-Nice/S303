#!/usr/bin/env python3
"""Playwright DEP-09: same-origin API works and external origins are not authorized."""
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
    # The intercepted localhost page is a distinct browser origin. Chromium may
    # additionally block local-network access (PNA/LNA); the raw HTTP checks below
    # independently verify that the API does not grant an external CORS origin.
    probe_origin = "http://localhost:8765"
    started = time.perf_counter()
    checks = 0
    errors: list[str] = []
    console_errors: list[str] = []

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
        context.route(
            f"{probe_origin}/**",
            lambda route: route.fulfill(
                status=200,
                content_type="text/html; charset=utf-8",
                body="<!doctype html><title>CORS probe</title><main>Origin probe</main>",
            ),
        )

        # The deployed SPA and its API use the same origin and relative /api URLs.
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
                    errors.append(
                        f"Même origine : /api/csrf répond HTTP {result['status']}, attendu 200."
                    )
                elif not isinstance(result["payload"], dict) or not result["payload"].get("csrfToken"):
                    errors.append("Même origine : JSON /api/csrf sans csrfToken non vide.")
                else:
                    checks += 1
                    print("OK  même origine — GET /api/csrf HTTP 200, csrfToken présent")
        except Exception as error:
            errors.append(f"Appel API même origine impossible : {error}")

        # External origins must not receive CORS authorization. A browser fetch
        # rejection is expected; PNA/LNA may reject before ordinary CORS evaluation.
        try:
            page.goto(probe_origin + "/", wait_until="load", timeout=10_000)
            actual_origin = page.evaluate("location.origin")
            if actual_origin != probe_origin:
                errors.append(
                    f"Contexte externe inattendu : origin={actual_origin!r}, "
                    f"attendu {probe_origin!r}."
                )

            for label, url, options in (
                ("GET", api_base + "/csrf", {"credentials": "omit"}),
                (
                    "POST preflight",
                    api_base + "/auth/login",
                    {
                        "method": "POST",
                        "credentials": "omit",
                        "headers": {
                            "Content-Type": "application/json",
                            "X-CSRF-Token": "cors-preflight-probe",
                        },
                        "body": "{}",
                    },
                ),
            ):
                result = page.evaluate(
                    """async ({url, options}) => {
                      try {
                        const response = await fetch(url, options);
                        return {blocked: false, status: response.status};
                      } catch (error) {
                        return {blocked: true, error: String(error)};
                      }
                    }""",
                    {"url": url, "options": options},
                )
                if result["blocked"]:
                    checks += 1
                    print(f"OK  {label} cross-origin refusé par le navigateur")
                else:
                    errors.append(
                        f"{label} cross-origin inattendu : requête autorisée "
                        f"(HTTP {result['status']})."
                    )
        except Exception as error:
            errors.append(f"Préparation ou exécution du contexte externe impossible : {error}")

        # Verify actual wire policy independently of Chromium's PNA/LNA gate.
        try:
            wire_checks = (
                ("GET", "GET", api_base + "/csrf", {"Origin": probe_origin}, 200),
                (
                    "OPTIONS preflight",
                    "OPTIONS",
                    api_base + "/auth/login",
                    {
                        "Origin": probe_origin,
                        "Access-Control-Request-Method": "POST",
                        "Access-Control-Request-Headers": "content-type,x-csrf-token",
                    },
                    204,
                ),
            )
            for label, method, url, headers, expected_status in wire_checks:
                response = context.request.fetch(url, method=method, headers=headers)
                allow_origin = response.headers.get("access-control-allow-origin")
                print(
                    f"INFO  HTTP brut {label}: status={response.status}, "
                    f"allow-origin={allow_origin!r}"
                )
                if response.status != expected_status:
                    errors.append(
                        f"HTTP brut {label}: status {response.status}, attendu {expected_status}."
                    )
                elif allow_origin is not None:
                    errors.append(
                        f"HTTP brut {label}: origine externe autorisée "
                        f"par Access-Control-Allow-Origin={allow_origin!r}."
                    )
                else:
                    checks += 1
                    print(f"OK  politique HTTP — {label}: aucune autorisation CORS externe")
        except Exception as error:
            errors.append(f"Lecture des réponses CORS brutes impossible : {error}")

        # The failed fetches above should be explained by CORS or the browser's
        # private-network protection, not by an unrelated JavaScript/network error.
        page.wait_for_timeout(200)
        expected_block_messages = [
            message
            for message in console_errors
            if "blocked by cors policy" in message.lower()
            or "address space" in message.lower()
        ]
        if len(expected_block_messages) < 2:
            errors.append(
                "Le navigateur n’a pas fourni les deux motifs attendus de refus "
                "CORS/PNA pour les requêtes externes."
            )
        for message in console_errors:
            lowered = message.lower()
            if (
                "blocked by cors policy" not in lowered
                and "address space" not in lowered
                and "failed to load resource: net::err_failed" not in lowered
            ):
                errors.append(f"Console navigateur inattendue : {message}")

        browser.close()

    elapsed = time.perf_counter() - started
    if errors:
        print(
            f"\nÉCHEC — {len(errors)} problème(s), {checks} contrôle(s) réussi(s) "
            f"en {elapsed:.2f} s:",
            file=sys.stderr,
        )
        for error in errors:
            print(f"- {error}", file=sys.stderr)
        return 1

    print(
        f"\nSUCCÈS — {checks} contrôles navigateur/API en {elapsed:.2f} s. "
        "Même origine autorisée; les requêtes externes sont refusées conformément "
        "à la politique sans CORS."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
