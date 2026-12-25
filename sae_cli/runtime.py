from __future__ import annotations

import getpass
import os
import shutil
import subprocess
import tempfile
import uuid
from pathlib import Path
from typing import Sequence

from .config import Settings


class CommandError(RuntimeError):
    pass


class Runtime:
    def __init__(self, settings: Settings):
        self.settings = settings
        self.ssh_options = ["-o", "ConnectTimeout=5", "-o", "ServerAliveInterval=15"]

    def info(self, message: str) -> None:
        print(f"\033[1;36m[INFO]\033[0m {message}")

    def ok(self, message: str) -> None:
        print(f"\033[1;32m[OK]\033[0m {message}")

    def warn(self, message: str) -> None:
        print(f"\033[1;33m[ATTENTION]\033[0m {message}")

    def error(self, message: str) -> None:
        print(f"\033[1;31m[ERREUR]\033[0m {message}")

    @staticmethod
    def confirm(question: str) -> bool:
        try:
            answer = input(f"{question} [o/N] ").strip().lower()
        except EOFError:
            return False
        return answer in {"o", "oui", "y", "yes"}

    @staticmethod
    def pause() -> None:
        try:
            input("\nEntrée pour revenir au menu…")
        except EOFError:
            pass

    def command(self, argv: Sequence[str], *, cwd: Path | None = None,
                env: dict[str, str] | None = None, check: bool = True,
                capture: bool = False, input_text: str | None = None) -> subprocess.CompletedProcess:
        merged = os.environ.copy()
        if env:
            merged.update(env)
        try:
            result = subprocess.run(
                list(argv), cwd=cwd, env=merged,
                text=True, input=input_text,
                stdout=subprocess.PIPE if capture else None,
                stderr=subprocess.PIPE if capture else None,
                check=False,
            )
        except FileNotFoundError as exc:
            raise CommandError(f"Commande absente : {argv[0]}") from exc
        if check and result.returncode:
            detail = (result.stderr or result.stdout or "").strip()
            raise CommandError(detail or f"Commande échouée ({result.returncode}) : {' '.join(argv)}")
        return result

    def require_file(self, path: Path) -> None:
        if not path.is_file():
            raise CommandError(f"Fichier requis absent : {path}")

    def require_vbox(self) -> None:
        if shutil.which("VBoxManage") is None:
            raise CommandError("VBoxManage absent : cette action doit être lancée sur l’hôte VirtualBox.")

    def ssh_argv(self, role: str, *, tty: bool = False) -> list[str]:
        port = self.settings.server_port if role == "server" else self.settings.client_port
        target = self.settings.server_target if role == "server" else self.settings.client_target
        return ["ssh", *self.ssh_options, *( ["-t"] if tty else []), "-p", str(port), target]

    def ssh(self, role: str, remote_command: str, *, tty: bool = False,
            check: bool = True, capture: bool = False,
            input_text: str | None = None) -> subprocess.CompletedProcess:
        return self.command([*self.ssh_argv(role, tty=tty), remote_command],
                            check=check, capture=capture, input_text=input_text)

    def ssh_script(self, role: str, script: str, *, check: bool = True,
                   capture: bool = False) -> subprocess.CompletedProcess:
        return self.ssh(role, "bash -s", check=check, capture=capture, input_text=script)

    def scp_to_vm(self, role: str, source: Path, destination: str) -> None:
        port = self.settings.server_port if role == "server" else self.settings.client_port
        target = self.settings.server_target if role == "server" else self.settings.client_target
        self.command(["scp", *self.ssh_options, "-P", str(port), str(source), f"{target}:{destination}"])

    def local_sudo_script(self, script: str, *, label: str = "script administrateur") -> None:
        with tempfile.NamedTemporaryFile("w", encoding="utf-8", suffix=".sh", delete=False) as handle:
            handle.write(script)
            path = Path(handle.name)
        try:
            self.command(["sudo", "bash", str(path)])
        finally:
            path.unlink(missing_ok=True)

    def sudo_script(self, role: str, script: str, *, label: str = "script administrateur") -> None:
        """Upload a script, ask for the VM's sudo password, then run it via sudo -S."""
        remote_path = f"/tmp/sae-cli-{os.getpid()}-{uuid.uuid4().hex}.sh"
        with tempfile.NamedTemporaryFile("w", encoding="utf-8", suffix=".sh", delete=False) as handle:
            handle.write(script)
            local_path = Path(handle.name)
        try:
            self.scp_to_vm(role, local_path, remote_path)
        finally:
            local_path.unlink(missing_ok=True)
        password = getpass.getpass(f"Mot de passe sudo de {self.settings.vm_user} dans la VM ({label}) : ")
        # Script and password travel over separate channels: the script is already
        # on disk remotely; stdin contains only the sudo password.
        command = f"sudo -S -p '' bash {remote_path}; rc=$?; rm -f {remote_path}; exit $rc"
        result = self.command([*self.ssh_argv(role), command], check=False, input_text=password + "\n")
        if result.returncode:
            raise CommandError(f"Échec de sudo sur la VM {role} (code {result.returncode}).")
