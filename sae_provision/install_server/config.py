from __future__ import annotations

import os
import pwd
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class InstallConfig:
    repo_url: str
    branch: str
    target_user: str
    target_home: Path
    project_dir: Path

    @classmethod
    def from_env(cls, script_dir: Path) -> "InstallConfig":
        user = os.environ.get("SUDO_USER", "")
        if not user or user == "root":
            try:
                pwd.getpwnam("sae")
                user = "sae"
            except KeyError:
                user = "root"
        try:
            home = Path(pwd.getpwnam(user).pw_dir)
        except KeyError as exc:
            raise ValueError(f"Utilisateur cible introuvable : {user}") from exc
        if (script_dir.parent.parent / "projet").is_dir() and (script_dir.parent.parent / ".git").exists():
            default_project = script_dir.parent.parent
        else:
            default_project = home / "S303"
        return cls(
            repo_url=os.environ.get("SAE_REPO_URL", "https://github.com/BUT-Info-Nice/S303.git"),
            branch=os.environ.get("SAE_REPO_BRANCH", "main"),
            target_user=user,
            target_home=home,
            project_dir=Path(os.environ.get("SAE_PROJECT_DIR", default_project)).expanduser(),
        )
