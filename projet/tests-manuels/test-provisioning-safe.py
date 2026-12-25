#!/usr/bin/env python3
"""Run the provisioning unit/dry-run suite and the local vbox safety checks.

This runner never enables the helper, starts services, or provisions a resource.
The VM checks are read-only except for exercising fail-closed helper requests.
"""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


def run(label: str, command: list[str], *, cwd: Path, env: dict[str, str]) -> bool:
    print(f"\n=== {label} ===", flush=True)
    result = subprocess.run(command, cwd=cwd, env=env, check=False)
    if result.returncode:
        print(f"FAIL: {label} (exit {result.returncode})", file=sys.stderr)
        return False
    print(f"PASS: {label}", flush=True)
    return True


def main() -> int:
    if not (ROOT / "sae_provision").is_dir() or not (ROOT / "tests/provisioning").is_dir():
        print(f"Repository root not recognized: {ROOT}", file=sys.stderr)
        return 2

    env = os.environ.copy()
    current_pythonpath = env.get("PYTHONPATH", "")
    env["PYTHONPATH"] = str(ROOT) + (os.pathsep + current_pythonpath if current_pythonpath else "")

    commands = (
        (
            "Python provisioning tests, including four-resource dry-run matrix",
            [sys.executable, "-m", "unittest", "discover", "-s", "tests/provisioning", "-p", "test_*.py", "-v"],
        ),
        (
            "vbox local fail-closed, network, DNS and HTTP checks",
            ["bash", str(ROOT / "projet/tests-manuels/test-vbox-safe.sh")],
        ),
    )

    for label, command in commands:
        if not run(label, command, cwd=ROOT, env=env):
            return 1

    print("\nALL SAFE PROVISIONING TESTS PASSED. No live resource was provisioned.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
