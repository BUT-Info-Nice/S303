"""Dispatch one isolated scenario to the shared disposable-schema harness."""
from __future__ import annotations
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
HARNESS = HERE.parent / "test_cart_isolated_db.py"


def run(case: str) -> int:
    command = [sys.executable, str(HARNESS), "--case", case]
    admin = os.getenv("CART_ADMIN_DB_USER")
    if admin:
        command.extend(["--admin", admin])
    if os.getenv("CART_ADMIN_VIA_SUDO") == "1":
        command.append("--admin-via-sudo")
    return subprocess.run(command, cwd=HERE.parent, check=False).returncode
