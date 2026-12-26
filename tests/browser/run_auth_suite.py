#!/usr/bin/env python3
"""Run the individual AUTH-01..AUTH-20 checks and summarize pass/skip/not-delivered results."""
from __future__ import annotations

import argparse
import os
import socket
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
from test_card_isolated_db.terminal import orange, red


def free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def start_shared_browser():
    """Démarre un unique Chromium partagé par tous les cas navigateur.

    Sans navigateur partagé, chaque cas relançait Chromium (~1 s de démarrage par
    cas, soit une quinzaine de secondes sur la suite). Les cas s'y connectent via
    `AUTH_CDP_URL` et gardent un contexte isolé (cookies séparés).
    """
    if os.getenv("AUTH_NO_SHARED_BROWSER") == "1":
        return None, None, ""
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print(orange("INFO Playwright absent : chaque cas lancera son navigateur (ou échouera proprement)."))
        return None, None, ""

    playwright = browser = None
    try:
        import time

        playwright = sync_playwright().start()
        port = free_port()
        browser = playwright.chromium.launch(headless=True, args=[f"--remote-debugging-port={port}"])
        endpoint = f"http://127.0.0.1:{port}"
        # Ne transmettre l'URL CDP que si l'endpoint répond réellement : sinon les
        # cas retombent sur leur propre lancement plutôt que d'échouer en série.
        deadline = time.monotonic() + 8
        while time.monotonic() < deadline:
            try:
                with urllib.request.urlopen(endpoint + "/json/version", timeout=1) as response:
                    if response.status == 200:
                        return playwright, browser, endpoint
            except (urllib.error.URLError, OSError):
                time.sleep(0.1)
        print(orange("INFO endpoint CDP muet : lancement du navigateur par cas."), file=sys.stderr)
    except Exception as error:  # noqa: BLE001 — repli explicite, la suite reste exécutable
        print(orange(f"INFO navigateur partagé indisponible ({error}); lancement par cas."), file=sys.stderr)

    # Échec du partage : libérer ce qui a déjà été démarré avant le repli.
    try:
        if browser is not None:
            browser.close()
    except Exception:  # noqa: BLE001
        pass
    try:
        if playwright is not None:
            playwright.stop()
    except Exception:  # noqa: BLE001
        pass
    return None, None, ""


def main() -> int:
    parser = argparse.ArgumentParser(description="Lance la suite AUTH et les cas isolés sur une base jetable.")
    admin = parser.add_mutually_exclusive_group()
    admin.add_argument("--admin", metavar="UTILISATEUR", help="Compte MySQL administrateur TCP pour les cas AUTH isolés (mot de passe demandé masqué).")
    admin.add_argument("--admin-via-sudo", action="store_true", help="Utiliser sudo mysql via socket local pour les cas AUTH isolés.")
    parser.add_argument("--from", "--start-at", dest="start_at", default="AUTH-01", metavar="AUTH-NN", help="Commencer à ce cas inclus (ex. --from AUTH-06).")
    parser.add_argument(
        "--no-shared-browser",
        action="store_true",
        help="Relancer Chromium pour chaque cas (plus lent) au lieu d'un navigateur partagé.",
    )
    parser.add_argument(
        "--base",
        metavar="URL",
        help="URL de l'application testée (prioritaire sur SAE_BASE_URL; défaut http://dataminer.sae.fr).",
    )
    args = parser.parse_args()
    try:
        start_number = int(args.start_at.upper().removeprefix("AUTH-"))
        if not 1 <= start_number <= 20:
            raise ValueError
    except ValueError:
        parser.error("--from doit être compris entre AUTH-01 et AUTH-20")
    env = os.environ.copy()
    if args.admin:
        env["CAT07_ADMIN_DB_USER"] = args.admin
    if args.admin_via_sudo:
        env["CAT07_ADMIN_VIA_SUDO"] = "1"
    if args.base:
        env["SAE_BASE_URL"] = args.base.rstrip("/")
    target = env.get("SAE_BASE_URL", "http://dataminer.sae.fr")
    print(f"Site ciblé : {target} — les cas navigateur exigent une instance qui répond", flush=True)
    try:
        with urllib.request.urlopen(target + "/", timeout=8) as response:
            response.read(1)
    except urllib.error.HTTPError:
        pass  # le serveur répond; les cas jugeront le statut
    except (urllib.error.URLError, OSError) as error:
        reason = getattr(error, "reason", error)
        print(
            orange(
                f"BLOQUÉ AUTH — site injoignable ({target}) : {reason}. "
                "Aucun cas exécuté : utilisez --base URL ou SAE_BASE_URL vers une instance "
                "qui répond (ex. --base http://127.0.0.1:8080).",
                sys.stderr,
            ),
            file=sys.stderr,
        )
        return 2

    # Valeur de démonstration explicite demandée pour les exécutions de recette.
    # Une variable d'environnement préexistante garde la priorité.
    env.setdefault("SAE_TEST_PASSWORD", "sae2026")
    if args.no_shared_browser:
        env["AUTH_NO_SHARED_BROWSER"] = "1"
    alert_dir = tempfile.mkdtemp(prefix="sae-auth-alerts-")
    env["AUTH_ALERT_STATE_DIR"] = alert_dir

    playwright = browser = None
    if args.no_shared_browser:
        print("Navigateur : un lancement par cas (--no-shared-browser).", flush=True)
    else:
        playwright, browser, cdp_url = start_shared_browser()
        if cdp_url:
            env["AUTH_CDP_URL"] = cdp_url
            print(f"Navigateur partagé : un seul Chromium pour tous les cas ({cdp_url}).", flush=True)

    passed: list[str] = []
    skipped: list[str] = []
    not_delivered: list[str] = []
    blocked: list[str] = []
    failed: list[tuple[str, int]] = []
    for number in range(start_number, 21):
        case = f"AUTH-{number:02d}"
        command = [sys.executable, str(HERE / f"test_auth{number:02d}.py")]
        print(f"\n===== {case} =====", flush=True)
        result = subprocess.run(command, cwd=HERE, env=env, capture_output=True, text=True, check=False)
        if result.stdout:
            print(result.stdout, end="" if result.stdout.endswith("\n") else "\n")
        if result.stderr:
            print(result.stderr, end="" if result.stderr.endswith("\n") else "\n", file=sys.stderr)
        if result.returncode == 2:
            blocked.append(case)
        elif result.returncode:
            failed.append((case, result.returncode))
        elif "SKIP " in result.stdout:
            skipped.append(case)
        elif "NON LIVRÉ" in result.stdout:
            not_delivered.append(case)
        else:
            passed.append(case)

    # Anti-énumération : identifiant connu et identifiant inconnu doivent afficher
    # exactement le même message d'erreur (les deux cas tournent sous API simulée).
    messages = {
        name: (Path(alert_dir) / f"{name}.txt").read_text(encoding="utf-8").strip()
        for name in ("AUTH-03", "AUTH-04")
        if (Path(alert_dir) / f"{name}.txt").is_file()
    }
    if len(messages) == 2:
        same = messages["AUTH-03"] == messages["AUTH-04"]
        label = "message identique pour identifiant connu et inconnu (anti-énumération)"
        if same:
            print(f"\nOK  suite AUTH — {label}")
        else:
            failed.append(("AUTH-03/04", 1))
            print(red(f"ÉCHEC suite AUTH — {label} : {messages!r}"), file=sys.stderr)
    if browser is not None:
        browser.close()
    if playwright is not None:
        playwright.stop()

    print("\n===== BILAN AUTH =====")
    print("Réussis : " + (", ".join(passed) if passed else "aucun"))
    print("Ignorés pour sécurité/prérequis : " + (", ".join(skipped) if skipped else "aucun"))
    print("Non livrés : " + (", ".join(not_delivered) if not_delivered else "aucun"))
    if failed:
        print(red("Échecs : " + ", ".join(f"{case} (code {code})" for case, code in failed)), file=sys.stderr)
    if blocked:
        print(
            orange(
                "Bloqués (site injoignable ou prérequis manquant) : "
                + ", ".join(blocked)
                + f"; définissez --base URL ou SAE_BASE_URL (site actuel : {target}).",
                sys.stderr,
            ),
            file=sys.stderr,
        )
    if failed:
        return 1
    if blocked:
        return 2
    print("Aucun cas exécuté n’a échoué.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
