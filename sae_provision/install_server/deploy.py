from __future__ import annotations

import os
import subprocess
from pathlib import Path

from .config import InstallConfig
from .repository import owner, run_as


SERVICES = ("mariadb", "apache2", "named", "postfix", "dovecot", "ssh", "ufw", "fail2ban", "chrony", "rsyslog")


def disable_cdrom_repositories() -> None:
    apt = Path("/etc/apt")
    if not apt.exists():
        return
    for source in (*apt.glob("*.list"), *apt.glob("sources.list.d/*.list")):
        original = source.read_text(errors="replace")
        updated = "\n".join(
            "# SAE CD-ROM désactivé : " + line if line.lstrip().startswith(("deb cdrom:", "deb-src cdrom:")) else line
            for line in original.splitlines()
        ) + "\n"
        if updated != original:
            source.write_text(updated)
    for source in (*apt.glob("*.sources"), *apt.glob("sources.list.d/*.sources")):
        original = source.read_text(errors="replace")
        if "URIs: cdrom:" in original:
            source.write_text("\n".join(
                "# " + line if line.startswith("URIs: cdrom:") else line
                for line in original.splitlines()
            ) + "\n")


def install_git() -> None:
    if not shutil_which("git"):
        subprocess.run(["apt-get", "update", "-y"], check=True)
        subprocess.run(["apt-get", "install", "-y", "git", "ca-certificates"], check=True)
    subprocess.run(["systemctl", "enable", "--now", "ssh"], check=True)


def shutil_which(name: str) -> str | None:
    import shutil
    return shutil.which(name)


def install_tcpdf(project: Path) -> None:
    backend = project / "projet/back"
    if (backend / "vendor/tecnickcom/tcpdf/tcpdf.php").is_file():
        print("[install-server] TCPDF déjà présent.")
        return
    project_owner = owner(project)
    composer = ["composer", "install", "--no-interaction"] if (backend / "composer.json").is_file() else [
        "composer", "require", "--no-interaction", "tecnickcom/tcpdf"
    ]
    if project_owner == "root":
        env = dict(os.environ, COMPOSER_ALLOW_SUPERUSER="1")
    else:
        env = dict(os.environ)
    run_as(project_owner, composer, cwd=backend, env=env)


def deploy_application(project: Path) -> None:
    frontend = project / "projet/front"
    backend = project / "projet/back"
    if not frontend.is_dir() or not backend.is_dir():
        raise FileNotFoundError("Les dossiers projet/front et projet/back doivent exister.")
    subprocess.run(["install", "-d", "/var/www/sae/front", "/var/www/sae/back"], check=True)
    subprocess.run(["rsync", "-a", "--chown=root:root", f"{frontend}/", "/var/www/sae/front/"], check=True)
    subprocess.run(["rsync", "-a", "--chown=root:root", "--exclude=tests/", "--exclude=storage/",
                    f"{backend}/", "/var/www/sae/back/"], check=True)
    storage = Path("/var/www/sae/back/storage")
    if not storage.exists() and not storage.is_symlink():
        storage.symlink_to("../storage")


def start_services() -> None:
    for service in SERVICES:
        subprocess.run(["systemctl", "enable", service], check=True)
        subprocess.run(["systemctl", "start", service], check=True)
    subprocess.run(["/usr/local/sbin/sae-init-db.sh"], check=True)
    for service in SERVICES:
        result = subprocess.run(["systemctl", "is-active", "--quiet", service], check=False)
        if result.returncode:
            raise RuntimeError(f"Le service {service} n'est pas actif.")
