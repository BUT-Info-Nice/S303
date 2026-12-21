from __future__ import annotations

import os
import re
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class VMConfig:
    user: str
    password: str
    host: str
    backend: str
    ports: dict[str, int]
    http_port: int
    https_port: int
    nvim_overlay: Path
    nvim_version: str

    @classmethod
    def from_env(cls, repo_root: Path) -> "VMConfig":
        backend = os.environ.get("SAE_VM_BACKEND", "virtualbox")
        defaults = {"qemu": (3222, 3232), "virtualbox": (2222, 2232), "vbox": (2222, 2232)}
        if backend not in defaults:
            raise ValueError("SAE_VM_BACKEND doit valoir virtualbox ou qemu.")
        server_port = int(os.environ.get("SAE_SERVER_PORT", defaults[backend][0]))
        client_port = int(os.environ.get("SAE_CLIENT_PORT", defaults[backend][1]))
        user = os.environ.get("SAE_VM_USER", "sae")
        host = os.environ.get("SAE_VM_HOST", "127.0.0.1")
        if any(not 1 <= port <= 65535 for port in (server_port, client_port)):
            raise ValueError("Les ports SSH doivent être compris entre 1 et 65535.")
        if not re.fullmatch(r"[a-z_][a-z0-9_-]{0,31}\$?", user):
            raise ValueError("SAE_VM_USER contient des caractères invalides.")
        if not re.fullmatch(r"[A-Za-z0-9_.:-]+", host):
            raise ValueError("SAE_VM_HOST contient des caractères invalides.")
        return cls(
            user=user,
            password=os.environ.get("SAE_VM_PASSWORD", "sae2026"),
            host=host,
            backend="qemu" if backend == "qemu" else "virtualbox",
            ports={"server": server_port, "client": client_port},
            http_port=int(os.environ.get("SAE_QEMU_HTTP_PORT", "8080")),
            https_port=int(os.environ.get("SAE_QEMU_HTTPS_PORT", "8443")),
            nvim_overlay=repo_root / "cahier-des-charges/client/nvim",
            nvim_version="2026-12-07.1",
        )
