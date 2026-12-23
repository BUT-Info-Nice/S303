from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from .apache import configure_apache
from .backups import configure_backups
from .bind import configure_bind
from .common import SetupState, log, restart_if_active
from .database import configure_database
from .mail import configure_dovecot, configure_postfix
from .network import configure_network, configure_ssh
from .packages import disable_cdrom_sources, install_packages, sync_schema
from .quotas import configure_quotas
from .security import configure_firewall, configure_security


class Tee:
    def __init__(self, *streams):
        self.streams = streams

    def write(self, value: str) -> int:
        for stream in self.streams:
            stream.write(value)
            stream.flush()
        return len(value)

    def flush(self) -> None:
        for stream in self.streams:
            stream.flush()


def install_runtime_package() -> None:
    package_root = Path(__file__).resolve().parents[1]
    target_root = Path("/usr/local/lib/sae-python/sae_provision")
    target_module = target_root / "setup_server"
    if package_root.resolve() == target_root.resolve():
        return
    target_module.mkdir(mode=0o755, parents=True, exist_ok=True)
    shutil.copyfile(package_root / "__init__.py", target_root / "__init__.py")
    shutil.copyfile(package_root / "customer_resources.py", target_root / "customer_resources.py")
    (target_root / "customer_resources.py").chmod(0o644)
    for module in (package_root / "setup_server").glob("*.py"):
        shutil.copyfile(module, target_module / module.name)
        (target_module / module.name).chmod(0o644)


def execute(force: bool) -> None:
    if os.geteuid() != 0:
        raise PermissionError("Ce programme doit être exécuté en root.")
    install_runtime_package()
    state = SetupState.initialize(force)
    if force:
        log("Mode forcé : les fichiers de configuration gérés seront réécrits.")
    log("Début de la configuration de sae-server")
    disable_cdrom_sources()
    install_packages()
    sync_schema()

    configure_network(state)
    configure_ssh(state)
    configure_apache(state)
    configure_database(state)
    configure_bind(state)
    configure_postfix(state)
    configure_dovecot(state)
    configure_quotas(state)
    configure_backups(state)
    configure_firewall(state)
    configure_security(state)

    for service in ("apache2", "mariadb", "named", "postfix", "dovecot"):
        restart_if_active(service)

    state.force = False
    sections = ("network", "ssh", "apache", "mariadb", "bind", "postfix", "dovecot",
                "quotas", "backups", "ufw", "security")
    invalid = [section for section in sections if not state.done(section)]
    if invalid:
        raise RuntimeError("Sections non validées : " + ", ".join(invalid))
    Path("/var/lib/sae-server-configured").touch()
    log("Configuration terminée")
    log("Front : /var/www/sae/front (code déployé ensuite par SFTP/rsync)")
    log("API : /var/www/sae/back/public, exposée sous /api")
    log("Base : datamining / sae / sae2026")
    log("DNS : webclient.fr -> 192.168.56.10")
    log("Les services seront démarrés au premier reboot.")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Configuration post-installation de sae-server.")
    parser.add_argument("--restart", action="store_true", help="Réappliquer les sections gérées")
    args = parser.parse_args(argv)
    log_file = Path("/var/log/sae-server-setup.log")
    try:
        log_file.parent.mkdir(parents=True, exist_ok=True)
        with log_file.open("a", encoding="utf-8") as stream:
            tee = Tee(sys.stdout, stream)
            with redirect_stdout(tee), redirect_stderr(tee):
                execute(args.restart or os.environ.get("SAE_SETUP_FORCE") == "1")
        return 0
    except KeyboardInterrupt:
        print("\n[ERREUR] Configuration interrompue.", file=sys.stderr)
        return 130
    except (OSError, ValueError, RuntimeError, subprocess.CalledProcessError) as exc:
        print(f"[ERREUR] Échec du setup serveur : {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
