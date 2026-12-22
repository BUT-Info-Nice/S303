from __future__ import annotations

import shutil
import subprocess
from pathlib import Path
from typing import Sequence

from .config import VMSettings


class VMCommandError(RuntimeError):
    pass


def executable(name: str) -> str | None:
    path = shutil.which(name)
    return path


def run(args: Sequence[str], *, check: bool = True, capture: bool = False,
        cwd: Path | None = None, input_text: str | None = None) -> subprocess.CompletedProcess[str]:
    result = subprocess.run(list(args), cwd=cwd, input=input_text, text=True,
                            check=False, capture_output=capture)
    if check and result.returncode:
        raise subprocess.CalledProcessError(result.returncode, args, result.stdout, result.stderr)
    return result


def qemu_run(settings: VMSettings, binary: str, *args: str,
             check: bool = True, capture: bool = False) -> subprocess.CompletedProcess[str]:
    micromamba = settings.micromamba
    resolved_micromamba = shutil.which(micromamba) or (micromamba if Path(micromamba).is_file() else "")
    if resolved_micromamba and settings.micromamba_prefix.is_dir():
        command = [resolved_micromamba, "run", "-p", str(settings.micromamba_prefix), binary, *args]
    else:
        command = [binary, *args]
    return run(command, check=check, capture=capture)


def log(message: str) -> None:
    print(f"[install] {message}")
