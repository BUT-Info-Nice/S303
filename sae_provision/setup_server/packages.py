from __future__ import annotations

import os
import shutil
from pathlib import Path

from .common import log, run, write_file

PACKAGES = """openssh-server sudo curl wget gnupg ca-certificates ifupdown iproute2 net-tools dnsutils
bind9-utils apache2 libapache2-mod-php php php-cli php-mysql php-pgsql php-gd php-mbstring
php-xml php-curl php-zip php-intl mariadb-server mariadb-client postgresql postgresql-client
phpmyadmin bind9 postfix
dovecot-core dovecot-imapd dovecot-pop3d mailutils rsync quota acl ssl-cert git unzip composer
chrony ufw fail2ban unattended-upgrades python3 python3-systemd rsyslog procps htop vim-tiny""".split()


def disable_cdrom_sources() -> None:
    apt = Path("/etc/apt")
    for source in (*apt.glob("*.list"), *apt.glob("sources.list.d/*.list")):
        original = source.read_text(errors="replace")
        updated = "\n".join(
            "# SAE CD-ROM désactivé : " + line
            if line.lstrip().startswith(("deb cdrom:", "deb-src cdrom:")) else line
            for line in original.splitlines()
        ) + "\n"
        if updated != original:
            source.write_text(updated)


def install_packages() -> None:
    log("Vérification des paquets requis")
    missing = []
    for package in PACKAGES:
        result = run("dpkg-query", "-W", "-f=${Status}", package, check=False)
        if result.returncode or result.stdout.strip() != "install ok installed":
            missing.append(package)
    if missing:
        log("Installation des paquets manquants : " + " ".join(missing))
        os.environ["DEBIAN_FRONTEND"] = "noninteractive"
        os.environ["APT_LISTCHANGES_FRONTEND"] = "none"
        run("apt-get", "update", "-y")
        run("apt-get", "install", "-y", *missing)
    else:
        log("Tous les paquets requis sont déjà installés.")


def sync_schema() -> None:
    source = Path(os.environ.get("SAE_DB_SCHEMA", "/usr/local/share/sae/database.sql"))
    target = Path("/usr/local/share/sae/database.sql")
    if not source.is_file():
        return
    target.parent.mkdir(mode=0o755, parents=True, exist_ok=True)
    if not target.is_file() or source.read_bytes() != target.read_bytes():
        shutil.copyfile(source, target)
        target.chmod(0o640)
        log(f"Schéma MariaDB synchronisé depuis {source}.")
    else:
        log("Schéma MariaDB déjà à jour.")
