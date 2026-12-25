from __future__ import annotations

import os
import socket
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Settings:
    root: Path
    vm_user: str = "sae"
    server_port: int = 2222
    client_port: int = 2232
    api_url: str = "http://127.0.0.1/api/offers"
    server_ip: str = "192.168.56.10"
    api_test_domain: str = "datamining.fr"
    vm_backend: str = "virtualbox"

    @classmethod
    def from_env(cls, root: Path | None = None) -> "Settings":
        backend = os.environ.get("SAE_VM_BACKEND", "virtualbox").lower()
        if backend == "vbox":
            backend = "virtualbox"
        if backend not in {"virtualbox", "qemu"}:
            raise ValueError("SAE_VM_BACKEND doit valoir virtualbox ou qemu.")
        server_default, client_default = ((3222, 3232) if backend == "qemu" else (2222, 2232))
        if root is not None:
            project_root = root.resolve()
        else:
            candidates = [Path(os.environ["SAE_PROJECT_ROOT"]) if os.environ.get("SAE_PROJECT_ROOT") else None,
                          Path.cwd(), Path(__file__).resolve().parent.parent]
            project_root = next((candidate.resolve() for candidate in candidates if candidate is not None
                                 and (candidate / "cahier-des-charges/scripts/config-vm.sh").is_file()),
                                Path(__file__).resolve().parent.parent)
        return cls(
            root=project_root,
            vm_user=os.environ.get("SAE_VM_USER", "sae"),
            server_port=int(os.environ.get("SAE_SERVER_PORT", server_default)),
            client_port=int(os.environ.get("SAE_CLIENT_PORT", client_default)),
            api_url=os.environ.get("SAE_API_URL", "http://127.0.0.1/api/offers"),
            server_ip=os.environ.get("SAE_SERVER_IP", "192.168.56.10"),
            api_test_domain=os.environ.get("SAE_API_TEST_DOMAIN", "datamining.fr"),
            vm_backend=backend,
        )

    @property
    def scripts_dir(self) -> Path:
        return self.root / "cahier-des-charges" / "scripts"

    @property
    def server_target(self) -> str:
        return f"{self.vm_user}@127.0.0.1"

    @property
    def client_target(self) -> str:
        return f"{self.vm_user}@127.0.0.1"

    @property
    def is_server_vm(self) -> bool:
        return socket.gethostname().split(".", 1)[0] == "sae-server" or Path(
            "/var/lib/sae-server-configured"
        ).exists()
