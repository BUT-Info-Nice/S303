#!/usr/bin/env python3
"""Run available automated regression components for the REG acceptance suite.

This runner reuses the isolated AUTH/CART/ORD/FACT suites and the API contract
suite. REG-01/17/18 use disposable schemas and an actual browser/API path, and ORD-26
replays the first-order journey in a browser; deployment checks remain outside this
local regression runner. `--headed` (et `--slow-mo MS`) est transmis aux composants
navigateur qui l'exposent (REG UI checkout, ORD-26, REG-01/17/18) : sans écran, chacun
se relance sous `xvfb-run -a`.
"""
from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BROWSER = ROOT / "tests" / "browser"
if str(BROWSER) not in sys.path:
    sys.path.insert(0, str(BROWSER))
from test_card_isolated_db.terminal import orange, red


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    auth = parser.add_mutually_exclusive_group(required=True)
    auth.add_argument("--admin", metavar="UTILISATEUR", help="Compte MySQL admin TCP; mot de passe demandé masqué.")
    auth.add_argument("--admin-via-sudo", action="store_true", help="Utiliser sudo mysql pour les schémas jetables.")
    parser.add_argument("--skip-api", action="store_true", help="Ne pas lancer php projet/back/tests/run-api.php.")
    parser.add_argument(
        "--headed",
        action="store_true",
        help=(
            "Afficher les navigateurs des composants qui exposent l'option (REG UI checkout, "
            "ORD-26, REG-01/17/18); sans écran, chacun se relance sous `xvfb-run -a`."
        ),
    )
    parser.add_argument(
        "--slow-mo",
        type=int,
        default=0,
        metavar="MS",
        help="Ralentir les actions Playwright des mêmes composants.",
    )
    parser.add_argument(
        "--base",
        metavar="URL",
        help=(
            "URL de l'application pour les cas AUTH navigateur (défaut SAE_BASE_URL ou "
            "http://dataminer.sae.fr); sans instance joignable, la suite AUTH est BLOQUÉE."
        ),
    )
    args = parser.parse_args()
    browser_args: list[str] = []
    if args.headed:
        browser_args.append("--headed")
    if args.slow_mo:
        browser_args += ["--slow-mo", str(args.slow_mo)]

    env = os.environ.copy()
    auth_args: list[str]
    if args.admin:
        env["CART_ADMIN_DB_USER"] = args.admin
        auth_args = ["--admin", args.admin]
    else:
        env["CART_ADMIN_VIA_SUDO"] = "1"
        auth_args = ["--admin-via-sudo"]

    commands: list[tuple[str, list[str], dict[str, str] | None]] = [
        ("REG-07 traceability index", [sys.executable, str(BROWSER / "test_reg_traceability.py")], None),
        ("REG-01/02/08/09/10/15/16 checkout UI fixtures", [
            sys.executable, str(BROWSER / "test_reg_checkout_ui.py"), *browser_args,
        ], None),
    ]
    if not args.skip_api:
        php = shutil.which("php")
        if not php:
            print(orange("BLOQUÉ — PHP introuvable; API contract tests non lancés."))
            return 2
        commands.append(("REG-06 API contract", [php, str(ROOT / "projet/back/tests/run-api.php")], None))

    commands.extend([
        ("REG-03/04/06 AUTH", [
            sys.executable, str(BROWSER / "run_auth_suite.py"), *auth_args, "--from", "AUTH-01",
            *(["--base", args.base] if args.base else []),
        ], env),
        ("REG-02/04/08 CART", [sys.executable, str(BROWSER / "run_cart_suite.py"), *auth_args, "--from", "CART-01"], env),
        ("REG-01/09/10/11 ORD", [sys.executable, str(BROWSER / "run_ord_suite.py"), *auth_args, "--from", "ORD-01"], env),
        (
            "ORD-26 première commande (navigateur, base jetable)",
            [
                sys.executable, str(BROWSER / "test_first_order_billing.py"),
                *auth_args, *browser_args,
            ],
            env,
        ),
        ("REG-01/17/18 isolated browser, cleanup and migration", [
            sys.executable, str(BROWSER / "test_reg_lifecycle.py"), *auth_args,
            "--tests", "REG-01", "REG-17", "REG-18", *browser_args,
        ], env),
        ("REG-01/03/12/13/15/16 FACT UI", [
            sys.executable, str(BROWSER / "run_fact_suite.py"), "--tests",
            "FACT-01", "FACT-02", "FACT-03", "FACT-07", "FACT-08", "FACT-09", "FACT-11", "FACT-16", "FACT-18",
        ], env),
    ])

    if args.headed:
        print(
            "Note --headed : REG UI checkout, ORD-26 et REG-01/17/18 s'exécutent en navigateur "
            "visible (relance automatique sous `xvfb-run -a` sans écran) ; les suites "
            "AUTH/CART/ORD/FACT restent headless (leurs runners n'exposent pas l'option).",
            flush=True,
        )

    failed: list[tuple[str, int]] = []
    blocked: list[str] = []
    passed: list[str] = []
    for label, command, command_env in commands:
        print(f"\n===== {label} =====", flush=True)
        try:
            result = subprocess.run(command, cwd=ROOT, env=command_env, check=False)
        except KeyboardInterrupt:
            print("\nREG interrompue; les sous-suites suivantes n’ont pas été lancées.", file=sys.stderr)
            return 130
        if result.returncode == 0:
            passed.append(label)
        elif result.returncode == 2:
            blocked.append(label)
        else:
            failed.append((label, result.returncode))

    print("\n===== BILAN REG (composants automatisés) =====")
    print("Sous-suites réussies : " + (", ".join(passed) if passed else "aucune"))
    fail_line = "ÉCHECS : " + (", ".join(f"{name} (code {code})" for name, code in failed) if failed else "aucun")
    print(red(fail_line) if failed else fail_line)
    block_line = "BLOQUÉES : " + (", ".join(blocked) if blocked else "aucune")
    print(orange(block_line) if blocked else block_line)
    if not failed and not blocked:
        print("REG-01 navigateur/API/base jetable, REG-17 nettoyage et REG-18 migration legacy sont couverts par test_reg_lifecycle.py.")
    print("Les tests FACT UI utilisent des réponses API simulées; les sous-suites isolées ne remplacent pas une recette de déploiement.")
    return 1 if failed else (2 if blocked else 0)


if __name__ == "__main__":
    raise SystemExit(main())
