#!/usr/bin/env python3
"""One entry point for safe checks and, only with --live, gated live canaries."""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def run(label: str, script: Path, *args: str) -> int:
    print(f"\n=== {label} ===", flush=True)
    result = subprocess.run([sys.executable, str(script), *args], cwd=ROOT, check=False)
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

    status = run(
        "safe unit, dry-run, fail-closed, DNS and HTTP checks",
        ROOT / "projet/tests-manuels/test-provisioning-safe.py",
    )
    if status:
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
