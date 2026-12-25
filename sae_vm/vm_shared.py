from __future__ import annotations

import os
import time
from pathlib import Path

from .runner import log, run


def wait_for_ssh(name: str, port: int, *, active, backend: str, directory: Path) -> None:
    timeout = int(os.environ.get("SAE_VM_SSH_TIMEOUT", "2700"))
    if timeout <= 0:
        raise ValueError("SAE_VM_SSH_TIMEOUT doit être un nombre de secondes positif.")
    start = time.monotonic()
    log(f"Attente de SSH sur {name} (127.0.0.1:{port}), jusqu'à {timeout} secondes…")
    while time.monotonic() - start < timeout:
        scan = run(["ssh-keyscan", "-T", "5", "-p", str(port), "127.0.0.1"],
                   check=False, capture=True)
        if scan.returncode == 0 and scan.stdout.strip():
            log(f"SSH disponible : ssh -p {port} sae@127.0.0.1")
            return
        if not active():
            raise RuntimeError(f"La VM {name} n'est plus active; consultez {directory}.")
        elapsed = int(time.monotonic() - start)
        time.sleep(min(5, max(0, timeout - elapsed)))
    raise TimeoutError(f"SSH indisponible après {timeout}s; la VM {name} reste démarrée.")


def is_active(pid: int) -> bool:
    try:
        os.kill(pid, 0)
        return True
    except (ProcessLookupError, PermissionError):
        return False
