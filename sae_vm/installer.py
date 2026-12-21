"""Orchestrate the existing, battle-tested shell VM builder."""

from __future__ import annotations

import os
import shlex
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Sequence


REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
INSTALL_SCRIPT = REPOSITORY_ROOT / "cahier-des-charges" / "scripts" / "install-vm.sh"


@dataclass(frozen=True)
class InstallOptions:
    backend: str = "virtualbox"
    roles: tuple[str, ...] = ()
    ca_certificate: Path | None = None
    wait_for_ssh: bool = False
    dry_run: bool = False

    def validate(self) -> None:
        if self.backend not in {"virtualbox", "qemu"}:
            raise ValueError("Le backend doit être 'virtualbox' ou 'qemu'.")
        invalid = sorted(set(self.roles) - {"server", "client"})
        if invalid:
            raise ValueError(f"Rôle(s) VM inconnu(s) : {', '.join(invalid)}.")
        if self.ca_certificate is not None and not self.ca_certificate.is_file():
            raise ValueError(f"Certificat introuvable : {self.ca_certificate}")


def build_command(options: InstallOptions) -> list[str]:
    options.validate()
    args = ["bash", str(INSTALL_SCRIPT)]
    if options.backend == "qemu":
        args.append("--qemu")
    args.extend(options.roles)
    return args


def build_environment(options: InstallOptions, base: dict[str, str] | None = None) -> dict[str, str]:
    options.validate()
    env = dict(os.environ if base is None else base)
    if options.ca_certificate is not None:
        env["SAE_TLS_CA_CERT"] = str(options.ca_certificate.resolve())
    if options.wait_for_ssh:
        env["SAE_VM_SSH_WAIT"] = "1"
    return env


def run_install(options: InstallOptions) -> int:
    command = build_command(options)
    env = build_environment(options)
    if options.dry_run:
        print("Commande prévue :", shlex.join(command))
        if options.ca_certificate is not None:
            print("SAE_TLS_CA_CERT=", options.ca_certificate.resolve())
        if options.wait_for_ssh:
            print("SAE_VM_SSH_WAIT=1")
        return 0

    if not INSTALL_SCRIPT.is_file():
        raise FileNotFoundError(f"Script de création introuvable : {INSTALL_SCRIPT}")
    return subprocess.run(command, cwd=REPOSITORY_ROOT, env=env, check=False).returncode


def dependency_report(backend: str, certificate: Path | None = None) -> list[tuple[str, bool, str]]:
    """Return prerequisite checks without changing the host or VM state."""
    import shutil

    checks: list[tuple[str, bool, str]] = [
        ("Script install-vm.sh", INSTALL_SCRIPT.is_file(), str(INSTALL_SCRIPT)),
    ]
    if backend == "virtualbox":
        for executable in ("VBoxManage", "wget"):
            checks.append((executable, shutil.which(executable) is not None, f"Installer ou configurer {executable}"))
        checks.append(("xorriso", shutil.which("xorriso") is not None, "Le script accepte aussi un xorriso local via XORRISO_BIN"))
    else:
        checks.append(("qemu-system-x86_64", shutil.which("qemu-system-x86_64") is not None, "Configurer QEMU_BIN si QEMU est installé ailleurs"))
        checks.append(("qemu-img", shutil.which("qemu-img") is not None, "Configurer QEMU_IMG_BIN si qemu-img est installé ailleurs"))
    if certificate is not None:
        checks.append(("Certificat public", certificate.is_file(), str(certificate)))
    return checks


def print_dependency_report(backend: str, certificate: Path | None = None) -> int:
    checks = dependency_report(backend, certificate)
    for name, passed, detail in checks:
        print(f"{'OK' if passed else 'MANQUANT':8} {name}: {detail}")
    return 0 if all(passed for _, passed, _ in checks) else 1


def normalize_roles(roles: Sequence[str]) -> tuple[str, ...]:
    """Keep caller order while preventing duplicate VM roles."""
    return tuple(dict.fromkeys(roles))
