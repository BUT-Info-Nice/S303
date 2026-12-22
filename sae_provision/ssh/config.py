from __future__ import annotations

import os
import re
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class SSHSettings:
    key: Path
    user: str
    server_port: int
    client_port: int
    with_tailscale: bool
    tailscale_script: Path
    tailscale_tags: str

    @classmethod
    def from_env(cls, script_dir: Path) -> "SSHSettings":
        backend = os.environ.get("SAE_VM_BACKEND", "virtualbox")
        if backend == "qemu":
            defaults = (3222, 3232)
        elif backend in {"virtualbox", "vbox"}:
            defaults = (2222, 2232)
        else:
            raise ValueError("SAE_VM_BACKEND doit valoir virtualbox ou qemu.")
        home = Path.home()
        user = os.environ.get("SAE_VM_USER", "sae")
        server_port = int(os.environ.get("SAE_SERVER_PORT", defaults[0]))
        client_port = int(os.environ.get("SAE_CLIENT_PORT", defaults[1]))
        if not re.fullmatch(r"[a-z_][a-z0-9_-]{0,31}\$?", user):
            raise ValueError("SAE_VM_USER contient des caractères invalides.")
        if any(port < 1 or port > 65535 for port in (server_port, client_port)):
            raise ValueError("Les ports SSH doivent être compris entre 1 et 65535.")
        return cls(
            key=Path(os.environ.get("SAE_SSH_KEY", home / ".ssh/sae_vm_ed25519")).expanduser(),
            user=user,
            server_port=server_port,
            client_port=client_port,
            with_tailscale=os.environ.get("SAE_WITH_TAILSCALE", "0") == "1",
            tailscale_script=script_dir / "setup-tailscale.sh",
            tailscale_tags=os.environ.get("TAILSCALE_TAGS", ""),
        )

    def port_for(self, role: str) -> int:
        return {"server": self.server_port, "client": self.client_port}[role]
