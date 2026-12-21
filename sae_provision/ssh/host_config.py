from __future__ import annotations

import os
import tempfile
from pathlib import Path

from .config import SSHSettings


def _replace_managed_block(path: Path, begin: str, end: str, content: str) -> None:
    existing = path.read_text() if path.exists() else ""
    output: list[str] = []
    skipping = False
    for line in existing.splitlines():
        if line == begin:
            skipping = True
            continue
        if line == end:
            skipping = False
            continue
        if not skipping:
            output.append(line)
    output.extend(["", begin, *content.rstrip().splitlines(), end])
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix="sae-ssh-", dir=path.parent, text=True)
    try:
        with os.fdopen(fd, "w") as stream:
            stream.write("\n".join(output).lstrip() + "\n")
        os.chmod(temporary, 0o600)
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def write_host_ssh_config(settings: SSHSettings) -> None:
    ssh_dir = Path.home() / ".ssh"
    ssh_dir.mkdir(mode=0o700, parents=True, exist_ok=True)
    config = f"""Host sae-server-vbox
    HostName 127.0.0.1
    Port {settings.server_port}
    User {settings.user}
    IdentityFile {settings.key}
    IdentitiesOnly yes
    AddKeysToAgent yes
    PasswordAuthentication no

Host sae-client-vbox
    HostName 127.0.0.1
    Port {settings.client_port}
    User {settings.user}
    IdentityFile {settings.key}
    IdentitiesOnly yes
    AddKeysToAgent yes
    PasswordAuthentication no

Host sae-server-ts
    HostName sae-server
    User {settings.user}
    IdentityFile {settings.key}
    IdentitiesOnly yes

Host sae-client-ts
    HostName sae-client
    User {settings.user}
    IdentityFile {settings.key}
    IdentitiesOnly yes
"""
    path = ssh_dir / "config"
    _replace_managed_block(path, "# BEGIN SAE VM SSH", "# END SAE VM SSH", config)
    print("[passwordless] Aliases hôte créés dans ~/.ssh/config.")
