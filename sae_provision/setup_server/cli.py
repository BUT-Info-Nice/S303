from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from .apache import configure_apache
from .backups import configure_backups
from .bind import configure_bind
from .client_backups import configure_client_backups
from .common import SetupState, log, restart_if_active, run, write_file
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


def install_customer_provisioner(root: Path = Path("/")) -> None:
    """Install the fixed root helper and disabled-by-default lab policy.

    Setup itself is root-only. The web account can invoke exactly this wrapper
    with no command-line arguments; the JSON request is read from stdin and
    validated again by the Python helper.
    """
    helper = root / "usr/local/sbin/sae-provision-customer"
    write_file(
        helper,
        '#!/usr/bin/env bash\n'
        'set -euo pipefail\n'
        'export PYTHONPATH="/usr/local/lib/sae-python${PYTHONPATH:+:$PYTHONPATH}"\n'
        'exec /usr/bin/python3 -m sae_provision.customer_resources\n',
        0o750,
    )

    config = root / "etc/sae/customer-provisioning.json"
    config.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    if not config.exists():
        defaults = {
            "enabled": False,
            "local_zone": "dataminer.sae.fr",
            "server_ip": "",
            "zone_file": "/etc/bind/db.dataminer.sae.fr",
            "web_root": "/var/www/sae/tenants",
            "apache_sites": "/etc/apache2/sites-available",
            "secret_root": "/etc/sae/tenant-secrets",
            "ssh_config": "/etc/ssh/sshd_config",
            "database_cli": "mariadb",
            "pgsql_cli": "psql",
            "tls_root": "/etc/sae/tenant-tls",
            # Espace de sauvegarde par client (CDC §3.1/§4.2/§4.3) et rétention de
            # six mois, partagée avec la sauvegarde quotidienne.
            "backup_root": "/var/backups/sae/clients",
            "backup_retention_days": 180,
        }
        write_file(config, json.dumps(defaults, indent=2) + "\n", 0o600)

    sudoers = root / "etc/sudoers.d/sae-provision-customer"
    sudoers.parent.mkdir(mode=0o755, parents=True, exist_ok=True)
    temporary = sudoers.with_name("." + sudoers.name + ".new")
    write_file(
        temporary,
        'www-data ALL=(root) NOPASSWD: /usr/local/sbin/sae-provision-customer ""\n',
        0o440,
    )
    try:
        run("visudo", "-cf", str(temporary))
        temporary.replace(sudoers)
        sudoers.chmod(0o440)
    except BaseException:
        temporary.unlink(missing_ok=True)
        raise


def install_customer_bridge_only() -> None:
    """Install only the gated helper; do not configure or restart server services."""
    if os.geteuid() != 0:
        raise PermissionError("L'installation du helper doit être exécutée en root.")
    install_runtime_package()
    install_customer_provisioner()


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
    install_customer_provisioner()

    configure_network(state)
    configure_ssh(state)
    configure_apache(state)
    configure_database(state)
    configure_bind(state)
    configure_postfix(state)
    configure_dovecot(state)
    configure_quotas(state)
    configure_backups(state)
    # CDC §3.1/§4.7 : la sauvegarde globale protège la machine ; celle-ci
    # alimente l'espace de sauvegarde de chaque client.
    configure_client_backups(state)
    configure_firewall(state)
    configure_security(state)

    for service in ("apache2", "mariadb", "named", "postfix", "dovecot"):
        restart_if_active(service)

    state.force = False
    sections = ("network", "ssh", "apache", "mariadb", "bind", "postfix", "dovecot",
                "quotas", "backups", "client-backups", "ufw", "security")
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
    parser.add_argument(
        "--install-customer-provisioner-only",
        action="store_true",
        help="Installer seulement le helper désactivé et sa règle sudoers; ne touche pas aux services.",
    )
    args = parser.parse_args(argv)
    if args.restart and args.install_customer_provisioner_only:
        parser.error("--restart et --install-customer-provisioner-only sont incompatibles")
    log_file = Path("/var/log/sae-server-setup.log")
    try:
        log_file.parent.mkdir(parents=True, exist_ok=True)
        with log_file.open("a", encoding="utf-8") as stream:
            tee = Tee(sys.stdout, stream)
            with redirect_stdout(tee), redirect_stderr(tee):
                if args.install_customer_provisioner_only:
                    install_customer_bridge_only()
                    log("Helper local installé; configuration système créée désactivée par défaut.")
                else:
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
