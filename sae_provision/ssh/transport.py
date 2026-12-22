from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Sequence

from .config import SSHSettings


class SSHTransport:
    def __init__(self, settings: SSHSettings):
        self.settings = settings
        self.options = [
            "-i", str(settings.key), "-o", "IdentitiesOnly=yes", "-o", "ConnectTimeout=5"
        ]

    def run(self, args: Sequence[str], *, input_text: str | None = None,
            check: bool = True, tty: bool = False) -> subprocess.CompletedProcess[str]:
        command = list(args)
        if tty:
            command.insert(1, "-t")
        return subprocess.run(command, input=input_text, text=True, check=check)

    def ssh(self, port: int, remote_command: str, *, batch: bool = False,
            input_text: str | None = None, check: bool = True, tty: bool = False):
        args = ["ssh", *self.options]
        if batch:
            args.extend(["-o", "BatchMode=yes"])
        args.extend(["-p", str(port), f"{self.settings.user}@127.0.0.1", remote_command])
        if tty:
            args.insert(1, "-t")
        return subprocess.run(
            args, input=input_text, text=True, check=check, capture_output=not tty
        )

    def scp(self, port: int, source: Path, destination: str) -> None:
        self.run([
            "scp", "-P", str(port), *self.options, str(source),
            f"{self.settings.user}@127.0.0.1:{destination}",
        ])

    def can_connect_by_key(self, port: int) -> bool:
        return self.ssh(port, "true", batch=True, check=False).returncode == 0
