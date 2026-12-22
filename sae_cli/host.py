from __future__ import annotations

import os
import platform
from pathlib import Path

from .config import Settings
from .runtime import CommandError, Runtime


class HostActions:
    def __init__(self, settings: Settings, runtime: Runtime):
        self.settings = settings
        self.runtime = runtime

    def status(self) -> None:
        self.runtime.require_vbox()
        print("\n--- Hôte ---")
        pretty = "inconnu"
        try:
            for line in Path("/etc/os-release").read_text().splitlines():
                if line.startswith("PRETTY_NAME="):
                    pretty = line.split("=", 1)[1].strip('"')
                    break
        except OSError:
            pass
        print(f"OS : {pretty}")
        print(f"Noyau : {platform.release()}")
        self.runtime.command(["VBoxManage", "--version"], check=False)
        self.runtime.command(["VBoxManage", "list", "extpacks"], check=False)
        print(f"\n--- VM enregistrées dans l’inventaire de {os.environ.get('USER', 'utilisateur courant')} ---")
        self.runtime.command(["VBoxManage", "list", "vms"], check=False)
        for vm in ("sae-server", "sae-client"):
            result = self.runtime.command(
                ["VBoxManage", "showvminfo", vm, "--machinereadable"],
                check=False, capture=True,
            )
            if result.returncode:
                print(f"{vm} : non enregistrée dans cet inventaire VirtualBox")
                continue
            state = next((line.partition("=")[2].strip('"') for line in result.stdout.splitlines()
                          if line.startswith("VMState=")), "état inconnu")
            print(f"{vm} : {state}")

    def install_vm(self, role: str) -> None:
        self.runtime.require_vbox()
        installer = self.settings.scripts_dir / "install-vm.sh"
        self.runtime.require_file(installer)
        env = os.environ.copy()
        env["SAE_VM_BACKEND"] = "virtualbox"
        if role == "server":
            self.runtime.info("Cette action crée ou reprend sae-server; première installation = téléchargement ISO et plusieurs dizaines de minutes.")
        else:
            self.runtime.info("Création/reprise de sae-client et configuration de son poste de travail.")
        if not self.runtime.confirm("Continuer ?"):
            self.runtime.info("Action annulée.")
            return
        self.runtime.command([str(installer), role], cwd=self.settings.root, env=env)

    def wait_server(self) -> None:
        if self.settings.is_server_vm:
            if Path("/var/lib/sae-server-configured").exists():
                self.runtime.ok("Configuration système marquée comme terminée.")
            else:
                self.runtime.warn("Marqueur de configuration absent.")
            for service in ("apache2", "mariadb"):
                result = self.runtime.command(["systemctl", "is-active", service], check=False, capture=True)
                (self.runtime.ok if result.returncode == 0 else self.runtime.warn)(
                    f"{service} : {(result.stdout or 'inactif').strip()}"
                )
            return
        self.runtime.require_vbox()
        installer = self.settings.scripts_dir / "install-vm.sh"
        self.runtime.require_file(installer)
        self.runtime.info(f"Attente SSH sur 127.0.0.1:{self.settings.server_port} (jusqu’à 45 minutes)…")
        env = os.environ.copy()
        env.update(SAE_SERVER_PORT=str(self.settings.server_port), SAE_VM_SSH_WAIT="1", SAE_VM_BACKEND=self.settings.vm_backend)
        self.runtime.command([str(installer), "server"], cwd=self.settings.root, env=env)
        try:
            self.runtime.ssh("server", "sudo test -f /var/lib/sae-server-configured && echo 'Configuration serveur terminée'", tty=True)
        except CommandError:
            self.runtime.warn("Marqueur absent : consulter /var/log/sae-server-setup.log dans la VM.")
