"""Dispatch one isolated scenario to the shared disposable-schema harness."""
from __future__ import annotations
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
HARNESS = HERE.parent / "test_cart_isolated_db.py"


def run(case: str, argv: list[str] | None = None) -> int:
    """Lance un cas isolé en transmettant les options reçues au harnais partagé.

    Les options de la ligne de commande (`--admin`, `--admin-via-sudo`…) sont
    transmises telles quelles ; à défaut, les variables d'environnement
    `CART_ADMIN_DB_USER` / `CART_ADMIN_VIA_SUDO` restent prises en compte.
    """
    command = [sys.executable, str(HARNESS), "--case", case]
    forwarded = list(argv if argv is not None else sys.argv[1:])
    if forwarded:
        command.extend(forwarded)
    else:
        admin = os.getenv("CART_ADMIN_DB_USER")
        if admin:
            command.extend(["--admin", admin])
        if os.getenv("CART_ADMIN_VIA_SUDO") == "1":
            command.append("--admin-via-sudo")
    return subprocess.run(command, cwd=HERE.parent, check=False).returncode
