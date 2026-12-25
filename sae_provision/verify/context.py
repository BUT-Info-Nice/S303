from __future__ import annotations

import os
import re
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path


@dataclass
class Context:
    back_dir: Path
    front_dir: Path
    server_root: Path
    api_url: str
    db_name: str
    passed: int = 0
    warnings: int = 0
    failed: int = 0

    @classmethod
    def from_env(cls, api_url: str | None = None) -> "Context":
        root = Path(os.environ.get("SAE_SERVER_ROOT", "/var/www/sae"))
        script_dir = Path(__file__).resolve().parents[2]
        if os.environ.get("SAE_BACK_DIR"):
            back = Path(os.environ["SAE_BACK_DIR"])
        elif (root / "back").is_dir():
            back = root / "back"
        else:
            back = script_dir / "projet/back"
        front = Path(os.environ.get("SAE_FRONT_DIR", root / "front"))
        db_name = os.environ.get("DB_NAME", "datamining")
        if not re.fullmatch(r"[A-Za-z0-9_]+", db_name):
            raise ValueError("DB_NAME contient des caractères invalides.")
        return cls(back, front, root,
                   api_url or os.environ.get("SAE_API_URL", "http://127.0.0.1/api/offers"),
                   db_name)

    def command(self, *args: str, timeout: int = 15) -> subprocess.CompletedProcess[str]:
        if not shutil.which(args[0]):
            return subprocess.CompletedProcess(args, 127, "", f"{args[0]} absent")
        return subprocess.run(args, text=True, capture_output=True, timeout=timeout, check=False)

    def section(self, title: str) -> None:
        print(f"\n\033[1;36m== {title} ==\033[0m")

    def ok(self, text: str) -> None:
        self.passed += 1
        print(f"[OK]      {text}")

    def warn(self, text: str) -> None:
        self.warnings += 1
        print(f"[ATTENTION] {text}")

    def fail(self, text: str) -> None:
        self.failed += 1
        print(f"[ÉCHEC]   {text}")
