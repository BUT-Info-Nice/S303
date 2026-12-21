from __future__ import annotations

import subprocess
import tempfile
import time
from pathlib import Path

from .config import VMConfig
from .remote_setup import APPLY_NVIM_OVERLAY, CLIENT_PACKAGES, NVIM_USER
from .transport import VMTransport


def wait_ssh(role: str, config: VMConfig, transport: VMTransport) -> None:
    print(f"[config] Attente SSH sur {config.host}:{config.ports[role]}…")
    for _ in range(60):
        try:
            transport.ssh(role, "true")
            return
        except (OSError, subprocess.CalledProcessError):
            time.sleep(3)
    raise TimeoutError(f"SSH indisponible après 3 min : VM {role} démarrée ?")


def configure_server(config: VMConfig, transport: VMTransport) -> None:
    wait_ssh("server", config, transport)
    try:
        transport.ssh("server", "sudo test -f /var/lib/sae-server-configured")
    except subprocess.CalledProcessError as exc:
        raise RuntimeError(
            "Marqueur /var/lib/sae-server-configured absent. Réinstallez la VM "
            "ou terminez setup-server manuellement."
        ) from exc
    print("[config] Serveur déjà configuré par le preseed.")
    if config.backend == "qemu":
        print(f"→ http://127.0.0.1:{config.http_port}/ ; API : http://127.0.0.1:{config.http_port}/api")
        print(f"→ https://127.0.0.1:{config.https_port}/ (certificat auto-signé)")
    else:
        print("→ http://192.168.56.10/ ; API : http://192.168.56.10/api")
        print("→ https://192.168.56.10/ (certificat auto-signé)")


def _apply_nvim_overlay(config: VMConfig, transport: VMTransport) -> None:
    overlay = config.nvim_overlay
    if not overlay.is_dir():
        print(f"[config] Overlay NVChad absent : {overlay}")
        return
    with tempfile.TemporaryDirectory(prefix="sae-nvim-") as directory:
        archive = Path(directory) / "overlay.tgz"
        subprocess.run(["tar", "-czf", str(archive), "-C", str(overlay), "."], check=True)
        transport.scp("client", archive, "/tmp/sae-nvim-overlay.tgz")
    script = APPLY_NVIM_OVERLAY.replace("VERSION_PLACEHOLDER", config.nvim_version)
    try:
        transport.sudo_script("client", script)
    except (OSError, subprocess.CalledProcessError):
        transport.ssh("client", "rm -f /tmp/sae-nvim-overlay.tgz", check=False)
        raise


def configure_client(config: VMConfig, transport: VMTransport) -> None:
    wait_ssh("client", config, transport)
    print("[config] Installation et configuration du poste client…")
    transport.sudo_script("client", CLIENT_PACKAGES)
    nvim_command = "runuser -u sae -- env HOME=/home/sae bash"
    transport.sudo_script("client", NVIM_USER, sudo_command=nvim_command)
    _apply_nvim_overlay(config, transport)
    print("[config] Client configuré : XFCE, Brave, VSCodium, Kitty, Thunderbird, FileZilla, NVChad.")
