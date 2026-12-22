from __future__ import annotations

import os
import pwd
import subprocess
from pathlib import Path

from .config import InstallConfig


def run_as(user: str, command: list[str], *, cwd: Path | None = None,
           env: dict[str, str] | None = None) -> None:
    if user != "root":
        command = ["runuser", "-u", user, "--", *command]
    subprocess.run(command, cwd=cwd, env=env, check=True)


def owner(path: Path) -> str:
    return pwd.getpwuid(path.stat().st_uid).pw_name


def checkout_project(config: InstallConfig) -> None:
    project = config.project_dir
    if (project / ".git").is_dir():
        project_owner = owner(project)
        print(f"[install-server] Dépôt présent : mise à jour {config.branch}")
        run_as(project_owner, ["git", "-C", str(project), "fetch", "origin"])
        run_as(project_owner, ["git", "-C", str(project), "checkout", config.branch])
        run_as(project_owner, ["git", "-C", str(project), "pull", "--ff-only", "origin", config.branch])
    elif project.exists():
        raise FileExistsError(f"{project} existe mais n'est pas un dépôt Git.")
    else:
        project.parent.mkdir(parents=True, exist_ok=True)
        env = dict(os.environ, GIT_TERMINAL_PROMPT="0")
        run_as(config.target_user, ["git", "clone", "--branch", config.branch,
                                    config.repo_url, str(project)], env=env)
