from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path

from .config import InstallConfig
from .deploy import deploy_application, disable_cdrom_repositories, install_git, install_tcpdf, start_services
from .repository import checkout_project


def run() -> int:
    if os.geteuid() != 0:
        root = Path(__file__).resolve().parents[2]
        os.execvp("sudo", ["sudo", "-E", "env", f"PYTHONPATH={root}",
                            sys.executable, "-m", "sae_provision.install_server.cli", *sys.argv[1:]])
    root = Path(__file__).resolve().parents[2]
    script_dir = root / "cahier-des-charges/scripts"
    config = InstallConfig.from_env(script_dir)
    print(f"[install-server] Projet : {config.project_dir}")
    disable_cdrom_repositories()
    install_git()
    checkout_project(config)
    setup = config.project_dir / "cahier-des-charges/scripts/setup-server.sh"
    schema = config.project_dir / "projet/back/config/database.sql"
    if not setup.is_file():
        raise FileNotFoundError(f"Script serveur manquant : {setup}")
    if not schema.is_file():
        raise FileNotFoundError(f"Schéma de base manquant : {schema}")
    print("[install-server] Installation de la pile serveur")
    env = dict(os.environ, SAE_DB_SCHEMA=str(schema))
    subprocess.run(["bash", str(setup)], env=env, check=True)
    print("[install-server] Installation de TCPDF")
    install_tcpdf(config.project_dir)
    print("[install-server] Déploiement du code applicatif")
    deploy_application(config.project_dir)
    start_services()
    api = subprocess.run(["curl", "-fsS", "http://127.0.0.1/api/offers"],
                         capture_output=True, text=True, check=False)
    if api.returncode:
        print("[install-server][ATTENTION] API non accessible; vérifier /var/log/apache2/sae_error.log.")
    else:
        print("[install-server] API accessible.")
    print("[install-server] Installation terminée.")
    print("Frontend : http://192.168.56.10/ | API : http://192.168.56.10/api/offers")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Installe et déploie le serveur SAE.")
    parser.parse_args()
    try:
        return run()
    except (OSError, ValueError, RuntimeError, subprocess.CalledProcessError) as exc:
        print(f"[install-server][ERREUR] {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
