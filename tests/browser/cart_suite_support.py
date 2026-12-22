"""Dispatcher shared by the independent CART-01..CART-14 entry points."""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def main(case: str) -> int:
    command = [sys.executable, str(HERE / "test_cart_isolated_db.py"), "--case", case]
    admin = os.getenv("CART_ADMIN_DB_USER")
    if admin:
        command.extend(["--admin", admin])
    if os.getenv("CART_ADMIN_VIA_SUDO") == "1":
        command.append("--admin-via-sudo")
    result = subprocess.run(command, cwd=HERE, check=False)
    return result.returncode
