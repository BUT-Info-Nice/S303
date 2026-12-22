from __future__ import annotations

import os
import shutil
import shlex
import subprocess
from pathlib import Path

from .config import SSHSettings
from .transport import SSHTransport


def ensure_host_key(settings: SSHSettings) -> str:
    settings.key.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    settings.key.parent.chmod(0o700)
    if not settings.key.exists():
        subprocess.run([
            "ssh-keygen", "-t", "ed25519", "-f", str(settings.key), "-N", "", "-C", "sae-vm"
        ], check=True)
    settings.key.chmod(0o600)
    public = settings.key.with_suffix(settings.key.suffix + ".pub")
    if not public.is_file():
        raise FileNotFoundError(f"Clé publique absente : {public}")
    if os.environ.get("SSH_AUTH_SOCK") and shutil.which("ssh-add"):
        subprocess.run(["ssh-add", str(settings.key)], check=False, capture_output=True)
    return public.read_text().strip()


def deploy_key(role: str, port: int, public_key: str, ssh: SSHTransport) -> None:
    if ssh.can_connect_by_key(port):
        print(f"[passwordless] {role} : la clé SSH fonctionne déjà.")
        return
    print(f"[passwordless] {role} : authentification initiale requise; saisis le mot de passe de la VM.")
    remote = (
        'umask 077; mkdir -p ~/.ssh; key=$(cat); touch ~/.ssh/authorized_keys; '
        'grep -qxF "$key" ~/.ssh/authorized_keys || printf "%s\\n" "$key" '
        '>> ~/.ssh/authorized_keys; chmod 0700 ~/.ssh; chmod 0600 ~/.ssh/authorized_keys'
    )
    ssh.ssh(port, remote, input_text=public_key + "\n")
    if not ssh.can_connect_by_key(port):
        raise RuntimeError(f"{role} : clé installée, mais authentification SSH par clé en échec.")
    print(f"[passwordless] {role} : SSH par clé opérationnel.")


def configure_tailscale(role: str, port: int, settings: SSHSettings, ssh: SSHTransport) -> None:
    if not settings.with_tailscale:
        return
    if not settings.tailscale_script.is_file():
        raise FileNotFoundError(f"Script Tailscale introuvable : {settings.tailscale_script}")
    ssh.scp(port, settings.tailscale_script, "/tmp/setup-tailscale.sh")
    remote = (
        f"sudo TAILSCALE_TAGS={shlex.quote(settings.tailscale_tags)} "
        f"bash /tmp/setup-tailscale.sh {shlex.quote(role)}"
    )
    ssh.ssh(port, remote, tty=True)
