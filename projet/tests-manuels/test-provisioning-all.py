#!/usr/bin/env python3
"""One entry point for safe checks and, only with --live, gated live canaries."""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def run(label: str, script: Path, *args: str, extra_env: dict[str, str] | None = None) -> int:
    print(f"\n=== {label} ===", flush=True)
    env = {**os.environ, **(extra_env or {})}
    result = subprocess.run([sys.executable, str(script), *args], cwd=ROOT, env=env, check=False)
    if result.returncode:
        print(f"FAILED: {label} (exit {result.returncode})", file=sys.stderr)
        return result.returncode
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--live",
        action="store_true",
        help="also run real canaries; requires three explicit env confirmations and a prepared disposable vbox",
    )
    args = parser.parse_args()

    # Avec --live, la politique peut déjà être activée en mode test pour le
    # canari : l'étape sûre vérifie alors « enabled=True + sae_prov_test » au lieu
    # de « enabled=False », et n'envoie aucune charge valide.
    status = run(
        "safe unit, dry-run, fail-closed, DNS and HTTP checks",
        ROOT / "projet/tests-manuels/test-provisioning-safe.py",
        extra_env={"SAE_LAB_ALLOW_ENABLED_POLICY": "1"} if args.live else None,
    )
    if status:
        if not args.live:
            # Cas vécu le 26/12/2026 : la politique était activée pour un canari et
            # la suite sûre, lancée sans --live, refusait « provisioning must remain
            # disabled » sans dire que --live accepte cet état.
            print("\nIndice : si la politique a été activée pour un canari, relance avec "
                  "`--live` (l'étape sûre accepte alors enabled=true en mode test), "
                  "ou remets-la au repos : sudo python3 projet/tests-manuels/"
                  "politique-provisionnement.py desactiver", file=sys.stderr)
        return status

    if args.live:
        return run(
            "REAL provisioning canaries (creates resources; snapshot rollback required)",
            ROOT / "projet/tests-manuels/test-provisioning-live.py",
        )

    print("\nSafe suite complete. Live provisioning was not requested.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
