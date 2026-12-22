#!/usr/bin/env python3
"""Run the DOM-01..DOM-11 suite, reporting each case separately.

DOM-02 and DOM-11 create/drop a disposable database and test role; use --admin-via-sudo if
MariaDB root is configured for local socket authentication. DOM-10 is explicitly skipped so the
suite never places a real order or performs provisioning.
"""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--admin-via-sudo", action="store_true", help="Use sudo mysql socket auth for isolated DB scenarios DOM-02/DOM-11.")
    args = parser.parse_args()
    passed: list[str] = []
    failed: list[tuple[str, int]] = []
    skipped = ["DOM-10 — vrai achat/commande/provisionnement interdit"]

    for number in range(1, 12):
        case = f"DOM-{number:02d}"
        script = HERE / f"test_dom{number:02d}.py"
        if number == 10:
            print(f"SKIP {skipped[0]}")
            continue
        command = [sys.executable, str(script)]
        if args.admin_via_sudo and number in {2, 11}:
            command.append("--admin-via-sudo")
        print(f"\n===== {case} =====", flush=True)
        result = subprocess.run(command, cwd=HERE, check=False)
        if result.returncode:
            failed.append((case, result.returncode))
        else:
            passed.append(case)

    print("\n===== BILAN DOM =====")
    print("Réussis : " + (", ".join(passed) if passed else "aucun"))
    print("Ignoré : " + "; ".join(skipped))
    if failed:
        print("Échecs : " + ", ".join(f"{case} (code {code})" for case, code in failed))
        return 1
    print("Aucun test DOM exécuté n’a échoué.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
