#!/usr/bin/env python3
"""Run the selected DOM API/UI tests, reporting each case separately.

DOM-02 and DOM-11 create/drop a disposable database and test role; use --admin-via-sudo if
MariaDB root is configured for local socket authentication. DOM-10 is intentionally not part of
the suite because it entails a real order/provisioning flow.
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

    for number in (1, 2, 3, 4, 5, 6, 7, 8, 9, 11):
        case = f"DOM-{number:02d}"
        script = HERE / f"test_dom{number:02d}.py"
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
    if failed:
        print("Échecs : " + ", ".join(f"{case} (code {code})" for case, code in failed))
        return 1
    print("Aucun test DOM exécuté n’a échoué.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
