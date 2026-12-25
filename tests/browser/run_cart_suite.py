#!/usr/bin/env python3
"""Run CART-01..CART-14 against disposable MySQL schemas and local APIs."""
from __future__ import annotations

import argparse
import getpass
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--admin", metavar="UTILISATEUR", help="MySQL admin TCP user; password requested once, masked.")
    group.add_argument("--admin-via-sudo", action="store_true", help="Use sudo mysql over the local socket.")
    parser.add_argument("--from", "--start-at", dest="start_at", default="CART-01", metavar="CART-NN", help="Start at this case (inclusive), e.g. --from CART-07.")
    args = parser.parse_args()
    try:
        start = int(args.start_at.upper().removeprefix("CART-"))
        if not 1 <= start <= 14:
            raise ValueError
    except ValueError:
        parser.error("--from must be between CART-01 and CART-14")

    env = os.environ.copy()
    if args.admin:
        env["CART_ADMIN_DB_USER"] = args.admin
        password = env.get("CART_ADMIN_DB_PASS")
        if password is None:
            password = getpass.getpass("MySQL administrator password (masked): ")
        if not password:
            print("ERREUR — mot de passe administrateur absent; suite non démarrée.", file=sys.stderr)
            return 2
        env["CART_ADMIN_DB_PASS"] = password
    else:
        env["CART_ADMIN_VIA_SUDO"] = "1"

    passed: list[str] = []
    failed: list[tuple[str, int]] = []
    for number in range(start, 15):
        case = f"CART-{number:02d}"
        print(f"\n===== {case} =====", flush=True)
        result = subprocess.run([sys.executable, str(HERE / f"test_cart{number:02d}.py")], cwd=HERE, env=env, check=False)
        if result.returncode:
            failed.append((case, result.returncode))
        else:
            passed.append(case)
    print("\n===== BILAN CART =====")
    print("Réussis : " + (", ".join(passed) if passed else "aucun"))
    print("Échecs : " + (", ".join(f"{case} (code {code})" for case, code in failed) if failed else "aucun"))
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
