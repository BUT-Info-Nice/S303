from __future__ import annotations

import os
import shlex
import shutil
from dataclasses import dataclass
from pathlib import Path
from typing import Sequence

from . import qemu, virtualbox
from .config import VMSettings
from .iso_build import build_seed_iso
from .iso_builder import download_iso
from .runner import log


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
        if self.ca_certificate is not None:
            if self.ca_certificate.suffix.lower() != ".crt":
                raise ValueError("Le certificat public doit utiliser l'extension .crt.")
            if not self.ca_certificate.is_file():
                raise ValueError(f"Certificat introuvable : {self.ca_certificate}")


def build_command(options: InstallOptions) -> list[str]:
    """Provide a reproducible, shell-escaped representation for dry-run and tests."""
    options.validate()
    command = ["python3", "-m", "sae_vm.cli", "install", "--backend", options.backend]
    for role in normalize_roles(options.roles):
        command.extend(("--role", role))
    if options.ca_certificate:
        command.extend(("--ca-cert", str(options.ca_certificate)))
    if options.wait_for_ssh:
        command.append("--wait-ssh")
    if options.dry_run:
        command.append("--dry-run")
    return command


def build_environment(options: InstallOptions, base: dict[str, str] | None = None) -> dict[str, str]:
    options.validate()
    env = dict(os.environ if base is None else base)
    if options.ca_certificate is not None:
        env["SAE_TLS_CA_CERT"] = str(options.ca_certificate.resolve())
    if options.wait_for_ssh:
        env["SAE_VM_SSH_WAIT"] = "1"
    return env


def run_install(options: InstallOptions) -> int:
    options.validate()
    os.environ.update(build_environment(options))
    roles = normalize_roles(options.roles or ("server", "client"))
    settings = VMSettings.from_env()
    if options.dry_run:
        print("Plan Python :", shlex.join(build_command(options)))
        for role in roles:
            print(f"  - {options.backend}: créer/démarrer sae-{role}, préseed, "
                  f"SSH localhost:{settings.ssh_port(role, options.backend)}")
        return 0
    if options.backend == "qemu":
        settings = qemu.check_dependencies(settings)
        settings.qemu_vm_dir.mkdir(parents=True, exist_ok=True)
        for role in roles:
            qemu.create_vm(settings, role, lambda r, b: build_seed_iso(settings, r, b))
    else:
        virtualbox.check_dependencies(settings)
        download_iso(settings)
        settings.vm_dir.mkdir(parents=True, exist_ok=True)
        virtualbox.setup_host_network(settings)
        for role in roles:
            virtualbox.create_vm(settings, role, lambda r, b: build_seed_iso(settings, r, b))
    log("Terminé. Configuration client : ./cahier-des-charges/scripts/config-vm.sh client")
    return 0


def dependency_report(backend: str, certificate: Path | None = None) -> list[tuple[str, bool, str]]:
    checks: list[tuple[str, bool, str]] = []
    settings = VMSettings.from_env()
    if backend == "virtualbox":
        names = ("VBoxManage", settings.xorriso, "wget")
    else:
        names = (settings.qemu_bin, settings.qemu_img_bin)
    for name in names:
        checks.append((name, shutil.which(name) is not None or Path(name).is_file(),
                       "Installer ou configurer l'exécutable"))
    if certificate is not None:
        valid_extension = certificate.suffix.lower() == ".crt"
        checks.append(("Certificat public", valid_extension and certificate.is_file(), str(certificate)))
    return checks


def print_dependency_report(backend: str, certificate: Path | None = None) -> int:
    checks = dependency_report(backend, certificate)
    for name, passed, detail in checks:
        print(f"{'OK' if passed else 'MANQUANT':8} {name}: {detail}")
    return 0 if all(passed for _, passed, _ in checks) else 1


def normalize_roles(roles: Sequence[str]) -> tuple[str, ...]:
    return tuple(dict.fromkeys(roles))
