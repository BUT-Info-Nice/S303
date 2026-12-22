from __future__ import annotations

import os
import platform
from pathlib import Path

from .context import Context


PACKAGES = "apache2 libapache2-mod-php php php-cli php-mysql mariadb-server mariadb-client bind9 postfix dovecot-core dovecot-imapd dovecot-pop3d rsync openssh-server ufw fail2ban chrony quota phpmyadmin".split()
CORE_SERVICES = ("ssh", "mariadb", "apache2")
OPTIONAL_SERVICES = ("named", "postfix", "dovecot", "fail2ban", "chrony", "rsyslog")


def check_system(ctx: Context) -> None:
    ctx.section("Système et droits")
    if os.geteuid() == 0:
        ctx.ok("Exécution en root.")
    else:
        ctx.warn("Pas exécuté en root : certains contrôles système/BDD peuvent être incomplets.")
    release = Path("/etc/os-release")
    if release.is_file():
        values = {}
        for line in release.read_text(errors="replace").splitlines():
            if "=" in line:
                key, value = line.split("=", 1)
                values[key] = value.strip('"')
        name = values.get("PRETTY_NAME", platform.platform())
        print(f"Système détecté : {name}")
        (ctx.ok if values.get("ID") == "debian" else ctx.warn)(
            "Système Debian détecté." if values.get("ID") == "debian" else
            f"Profil de déploiement visant Debian, système trouvé : {name}."
        )
    else:
        ctx.warn("/etc/os-release introuvable.")


def check_packages(ctx: Context) -> None:
    ctx.section("Logiciels et versions attendus")
    for package in PACKAGES:
        result = ctx.command("dpkg-query", "-W", "-f=${Status}\t${Version}", package)
        if result.returncode == 0 and result.stdout.startswith("install ok installed"):
            ctx.ok(f"{package} installé (version {result.stdout.split()[-1]}).")
        else:
            ctx.fail(f"Paquet requis absent ou non installé : {package}")
    version = ctx.command("php", "-r", "echo PHP_VERSION;")
    if version.returncode:
        ctx.fail("PHP CLI absent.")
        return
    ver = version.stdout.strip()
    parts = tuple(int(p) for p in (ver.split(".") + ["0", "0"])[:2])
    (ctx.ok if parts >= (8, 2) else ctx.fail)(
        f"PHP {ver} (cible PHP >= 8.2)." if parts >= (8, 2) else
        f"PHP {ver} détecté ; le projet requiert PHP >= 8.2."
    )
    modules = {line.lower() for line in ctx.command("php", "-m").stdout.splitlines()}
    for module in ("pdo", "pdo_mysql", "mbstring", "curl", "json", "xml", "zip", "intl"):
        (ctx.ok if module in modules else ctx.fail)(
            f"Extension PHP {module} chargée." if module in modules else f"Extension PHP manquante : {module}"
        )


def check_services(ctx: Context) -> None:
    ctx.section("Services systemd")
    for service in CORE_SERVICES:
        active = ctx.command("systemctl", "is-active", service).returncode == 0
        enabled = ctx.command("systemctl", "is-enabled", service).returncode == 0
        (ctx.ok if active else ctx.fail)(f"{service} {'actif' if active else 'inactif ou en échec'}.")
        (ctx.ok if enabled else ctx.fail)(f"{service} {'activé' if enabled else 'non activé'} au démarrage.")
    for service in OPTIONAL_SERVICES:
        installed = ctx.command("systemctl", "list-unit-files", f"{service}.service", "--no-legend")
        if installed.returncode or f"{service}.service" not in installed.stdout:
            ctx.warn(f"Unité {service} absente (composant prévu au cahier des charges).")
            continue
        active = ctx.command("systemctl", "is-active", service).returncode == 0
        enabled = ctx.command("systemctl", "is-enabled", service).returncode == 0
        (ctx.ok if active else ctx.warn)(f"{service} {'actif' if active else 'installé mais inactif'}.")
        (ctx.ok if enabled else ctx.warn)(f"{service} {'activé' if enabled else 'non activé'} au démarrage.")
    (ctx.ok if ctx.command("systemctl", "is-active", "ufw").returncode == 0 else ctx.warn)(
        "UFW actif." if ctx.command("systemctl", "is-active", "ufw").returncode == 0 else
        "UFW inactif : vérifier les règles avant toute exposition réseau."
    )
