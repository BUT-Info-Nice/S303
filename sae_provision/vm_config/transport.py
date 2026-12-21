from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
from pathlib import Path

from .config import VMConfig


class VMTransport:
    def __init__(self, config: VMConfig):
        self.config = config

    def _has_key(self, role: str) -> bool:
        result = subprocess.run(
            ["ssh", "-o", "StrictHostKeyChecking=no", "-o", "BatchMode=yes",
             "-p", str(self.config.ports[role]), f"{self.config.user}@{self.config.host}", "true"],
            check=False, capture_output=True,
        )
        return result.returncode == 0

    def _authenticated_command(self, args: list[str], role: str) -> tuple[list[str], dict[str, str] | None]:
        if self._has_key(role):
            return args, None
        if not shutil.which("sshpass"):
            raise RuntimeError("Clé SSH absente et sshpass indisponible. Lancez configure-passwordless.sh.")
        return ["sshpass", "-e", *args], dict(os.environ, SSHPASS=self.config.password)

    def ssh(self, role: str, remote_command: str, *, input_text: str | None = None,
            check: bool = True) -> str:
        args = ["ssh", "-o", "StrictHostKeyChecking=no", "-o", "ConnectTimeout=5",
                "-p", str(self.config.ports[role]), f"{self.config.user}@{self.config.host}",
                remote_command]
        command, env = self._authenticated_command(args, role)
        result = subprocess.run(command, input=input_text, text=True, check=False,
                                capture_output=True, env=env)
        if check and result.returncode:
            raise subprocess.CalledProcessError(result.returncode, command, result.stdout, result.stderr)
        return result.stdout or ""

    def scp(self, role: str, source: Path, destination: str) -> None:
        args = ["scp", "-o", "StrictHostKeyChecking=no", "-o", "ConnectTimeout=5",
                "-P", str(self.config.ports[role]), str(source),
                f"{self.config.user}@{self.config.host}:{destination}"]
        command, env = self._authenticated_command(args, role)
        subprocess.run(command, env=env, check=True)

    def sudo_script(self, role: str, script: str, *, sudo_command: str = "bash") -> None:
        with tempfile.NamedTemporaryFile("w", encoding="utf-8", delete=False) as temp:
            temp.write(script)
            local_path = Path(temp.name)
        remote_path = f"/tmp/sae-config-{self.config.user}-{os.getpid()}.sh"
        try:
            self.scp(role, local_path, remote_path)
        finally:
            local_path.unlink(missing_ok=True)
        import getpass
        password = getpass.getpass(f"Mot de passe sudo du compte {self.config.user} dans la VM : ")
        command = f"sudo -S -p '' {sudo_command} {remote_path}; result=$?; rm -f {remote_path}; exit $result"
        try:
            output = self.ssh(role, command, input_text=password + "\n")
            if output:
                print(output, end="" if output.endswith("\n") else "\n")
        except subprocess.CalledProcessError:
            self.ssh(role, f"rm -f {remote_path}", check=False)
            raise
