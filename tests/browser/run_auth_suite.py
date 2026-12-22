#!/usr/bin/env python3
"""Run the individual AUTH-01..AUTH-20 checks and summarize pass/skip/not-delivered results."""
from __future__ import annotations

import getpass
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
LIVE = {"AUTH-01", "AUTH-08", "AUTH-10", "AUTH-15", "AUTH-20"}


def main() -> int:
    env = os.environ.copy()
    if not env.get("SAE_TEST_PASSWORD"):
        email = env.get("SAE_TEST_EMAIL", "client@webclient.fr")
        env["SAE_TEST_PASSWORD"] = getpass.getpass(
            f"Mot de passe du compte de recette {email} (saisie masquée; partagé aux tests live de cette exécution) : "
        )
        if not env["SAE_TEST_PASSWORD"]:
            print("ERREUR — mot de passe manquant; suite non démarrée.", file=sys.stderr)
            return 2

    passed: list[str] = []
    skipped: list[str] = []
    not_delivered: list[str] = []
    failed: list[tuple[str, int]] = []
    for number in range(1, 21):
        case = f"AUTH-{number:02d}"
        command = [sys.executable, str(HERE / f"test_auth{number:02d}.py")]
        print(f"\n===== {case} =====", flush=True)
        result = subprocess.run(command, cwd=HERE, env=env, capture_output=True, text=True, check=False)
        if result.stdout:
            print(result.stdout, end="" if result.stdout.endswith("\n") else "\n")
        if result.stderr:
            print(result.stderr, end="" if result.stderr.endswith("\n") else "\n", file=sys.stderr)
        if result.returncode:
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
        print("Échecs : " + ", ".join(f"{case} (code {code})" for case, code in failed))
        return 1
    print("Aucun cas exécuté n’a échoué.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
