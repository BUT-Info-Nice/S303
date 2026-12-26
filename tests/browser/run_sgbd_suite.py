#!/usr/bin/env python3
"""Run the SGBD isolated tests (SGBD-01 à SGBD-05) sequentially."""
from __future__ import annotations
import argparse
import getpass
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
CASES = ("SGBD-01", "SGBD-02", "SGBD-03", "SGBD-04", "SGBD-05")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    auth = parser.add_mutually_exclusive_group(required=True)
    auth.add_argument("--admin", metavar="UTILISATEUR")
    auth.add_argument("--admin-via-sudo", action="store_true")
    parser.add_argument("--from", "--start-at", dest="start_at", default=CASES[0])
    args = parser.parse_args()
    try:
        first = int(args.start_at.upper().removeprefix("SGBD-"))
        if first < 1 or first > len(CASES):
            raise ValueError
    except ValueError:
        parser.error("--from doit être compris entre SGBD-01 et SGBD-05")

    env = os.environ.copy()
    if args.admin:
        env["CART_ADMIN_DB_USER"] = args.admin
        password = env.get("CART_ADMIN_DB_PASS")
        if password is None:
            password = getpass.getpass("Mot de passe administrateur MySQL (masqué) : ")
        if not password:
            print("Mot de passe absent; aucun test lancé.", file=sys.stderr)
            return 2
        env["CART_ADMIN_DB_PASS"] = password
    else:
        env["CART_ADMIN_VIA_SUDO"] = "1"

    passed: list[str] = []
    failed: list[str] = []
    for number in range(first, len(CASES) + 1):
        case = f"SGBD-{number:02d}"
        print(f"\n===== {case} =====", flush=True)
        try:
            result = subprocess.run(
                [sys.executable, str(HERE / f"test_sgbd{number:02d}.py")],
                cwd=HERE, env=env, check=False,
            )
        except KeyboardInterrupt:
            print(f"\nSuite interrompue par l'utilisateur pendant {case}.", file=sys.stderr)
            return 130
        if result.returncode == 130:
            print(f"Suite interrompue pendant {case}.", file=sys.stderr)
            return 130
        (failed if result.returncode else passed).append(case)
    print("\nRéussis : " + (", ".join(passed) if passed else "aucun"))
    print("Échecs : " + (", ".join(failed) if failed else "aucun"))
    skipped = [f"SGBD-{n:02d}" for n in range(1, first)]
    print("Non exécutés : " + (", ".join(skipped) if skipped else "aucun"))
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
