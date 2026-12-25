from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

from .client_access import configure_client_access
from .config import SSHSettings
from .host_config import write_host_ssh_config
from .keys import configure_tailscale, deploy_key, ensure_host_key
from .transport import SSHTransport


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Configure l'accès SSH par clé aux VM SAE.")
    parser.add_argument("targets", nargs="*", choices=("server", "client"),
                        help="VM à configurer; défaut : server client")
    args = parser.parse_args(argv)
    try:
        root = Path(__file__).resolve().parents[2]
        settings = SSHSettings.from_env(root / "cahier-des-charges/scripts")
        for command in ("ssh", "ssh-keygen", "scp"):
            if not shutil.which(command):
                raise FileNotFoundError(f"Commande requise introuvable : {command}")
        key = ensure_host_key(settings)
        ssh = SSHTransport(settings)
        targets = args.targets or ["server", "client"]
        failed = False
        for role in dict.fromkeys(targets):
            port = settings.port_for(role)
            try:
                deploy_key(role, port, key, ssh)
                configure_tailscale(role, port, settings, ssh)
                if role == "client":
                    configure_client_access(settings, ssh)
            except (OSError, RuntimeError, ValueError, subprocess.CalledProcessError) as exc:
                print(f"[passwordless][ATTENTION] {role}: {exc}", file=sys.stderr)
                failed = True
        write_host_ssh_config(settings)
        if failed:
            print("Certaines VM n'ont pas été configurées; relance avec les cibles échouées.",
                  file=sys.stderr)
            return 1
        print("Terminé : connexions par clé configurées.")
        return 0
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        print(f"[passwordless][ERREUR] {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
