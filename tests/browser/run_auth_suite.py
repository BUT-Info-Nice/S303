#!/usr/bin/env python3
"""Run the individual AUTH-01..AUTH-20 checks and summarize pass/skip/not-delivered results."""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
from test_card_isolated_db.terminal import orange, red


def main() -> int:
    parser = argparse.ArgumentParser(description="Lance la suite AUTH et les cas isolés sur une base jetable.")
    admin = parser.add_mutually_exclusive_group()
    admin.add_argument("--admin", metavar="UTILISATEUR", help="Compte MySQL administrateur TCP pour les cas AUTH isolés (mot de passe demandé masqué).")
    admin.add_argument("--admin-via-sudo", action="store_true", help="Utiliser sudo mysql via socket local pour les cas AUTH isolés.")
    parser.add_argument("--from", "--start-at", dest="start_at", default="AUTH-01", metavar="AUTH-NN", help="Commencer à ce cas inclus (ex. --from AUTH-06).")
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
