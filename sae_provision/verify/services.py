from __future__ import annotations

import re
from pathlib import Path

from .context import Context


def _check_command(ctx: Context, command: tuple[str, ...], success: str, failure: str,
                   *, optional: bool = False) -> None:
    result = ctx.command(*command)
    (ctx.ok if result.returncode == 0 else ctx.warn if optional else ctx.fail)(
        success if result.returncode == 0 else failure
    )


def check_network_services(ctx: Context) -> None:
    ctx.section("DNS, messagerie, sauvegardes et accès")
    _check_command(ctx, ("named-checkconf",), "Configuration BIND valide.",
                   "named-checkconf signale une erreur.")
    zone = Path("/etc/bind/db.webclient.fr")
    if zone.is_file():
        _check_command(ctx, ("named-checkzone", "webclient.fr", str(zone)),
                       "Zone DNS webclient.fr valide.", "Zone DNS webclient.fr invalide.")
    else:
        ctx.warn("Fichier de zone BIND webclient.fr absent.")
    if not __import__("shutil").which("postfix"):
        ctx.fail("Binaire Postfix absent.")
    else:
        _check_command(ctx, ("postfix", "check"), "Configuration Postfix valide.",
                       "postfix check signale un problème.", optional=True)
        limit = ctx.command("postconf", "-h", "message_size_limit").stdout.strip()
        (ctx.ok if limit == "5242880" else ctx.warn)(
            "Limite SMTP configurée à 5 Mo." if limit == "5242880" else
            f"Limite SMTP détectée : {limit or 'inconnue'} octets (5 242 880 attendus)."
        )
    if __import__("shutil").which("doveconf"):
        _check_command(ctx, ("doveconf", "-n"), "Configuration Dovecot valide.",
                       "Configuration Dovecot invalide.")
        path = Path("/etc/dovecot/conf.d/99-sae-server.conf")
        quota = path.is_file() and re.search(r"quota_rule\s*=\s*\*:storage=1G", path.read_text())
        (ctx.ok if quota else ctx.warn)("Quota Dovecot de 1 Go configuré." if quota else
                                        "Règle Dovecot de quota 1 Go non trouvée.")
    else:
        ctx.fail("doveconf absent.")
    checks = [
        (Path("/etc/apache2/conf-enabled/phpmyadmin.conf").exists(), "phpMyAdmin activé dans Apache.",
         "phpMyAdmin n’est pas activé dans Apache."),
        (Path("/usr/local/sbin/sae-enable-quotas.sh").is_file() and
         Path("/etc/systemd/system/sae-quota.service").is_file(), "Activation quotas disque configurée.",
         "Quotas disque non configurés (parfois non applicables si / n’est pas ext4)."),
    ]
    for passed, yes, no in checks:
        (ctx.ok if passed else ctx.warn)(yes if passed else no)
    backup = Path("/usr/local/sbin/sae-backup.sh")
    cron = Path("/etc/cron.d/sae-backup")
    if backup.is_file() and cron.is_file():
        ctx.ok("Script et cron de sauvegarde quotidienne présents.")
        (ctx.ok if "-mtime +180" in backup.read_text(errors="replace") else ctx.warn)(
            "Rétention 180 jours configurée." if "-mtime +180" in backup.read_text(errors="replace") else
            "Rétention de 180 jours non trouvée."
        )
    else:
        ctx.fail("Script/cron de sauvegarde attendu absent.")
    ssh = Path("/etc/ssh/sshd_config.d/99-sae-server.conf")
    if ssh.is_file():
        text = ssh.read_text(errors="replace")
        (ctx.ok if re.search(r"^PermitRootLogin\s+no", text, re.M) else ctx.fail)(
            "SSH interdit la connexion root." if re.search(r"^PermitRootLogin\s+no", text, re.M) else
            "PermitRootLogin no absent."
        )
        (ctx.ok if re.search(r"^AllowTcpForwarding\s+yes", text, re.M) else ctx.warn)(
            "Tunnel SSH autorisé." if re.search(r"^AllowTcpForwarding\s+yes", text, re.M) else
            "AllowTcpForwarding yes absent."
        )
    else:
        ctx.fail("Configuration SSH SAE absente.")
    (ctx.ok if Path("/etc/fail2ban/jail.d/sae-ssh.local").is_file() else ctx.warn)(
        "Jail Fail2ban présente." if Path("/etc/fail2ban/jail.d/sae-ssh.local").is_file() else
        "Jail Fail2ban SSH absente."
    )
    init_script = Path("/usr/local/sbin/sae-init-db.sh")
    init_service = Path("/etc/systemd/system/sae-init-db.service")
    (ctx.ok if init_script.is_file() and init_service.is_file() else ctx.fail)(
        "Initialisation MariaDB au démarrage configurée." if init_script.is_file() and init_service.is_file() else
        "Service sae-init-db attendu absent."
    )
