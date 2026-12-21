from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path

VERSION = "2026-12-07.2"
STATE_DIR = Path("/var/lib/sae-server-setup")


def log(message: str) -> None:
    print(f"\n[sae-server] {message}", flush=True)


def run(*args: str, input_text: str | None = None, check: bool = True,
        timeout: int | None = None) -> subprocess.CompletedProcess[str]:
    result = subprocess.run(args, input=input_text, text=True, check=False,
                            capture_output=True, timeout=timeout)
    if result.stdout:
        print(result.stdout, end="" if result.stdout.endswith("\n") else "\n")
    if result.stderr:
        print(result.stderr, end="" if result.stderr.endswith("\n") else "\n", file=__import__("sys").stderr)
    if check and result.returncode:
        raise subprocess.CalledProcessError(result.returncode, args, result.stdout, result.stderr)
    return result


def write_file(path: Path, content: str, mode: int = 0o644) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=path.parent,
                                     prefix=f".{path.name}.", delete=False) as temp:
        temp.write(content)
        temporary = Path(temp.name)
    temporary.chmod(mode)
    temporary.replace(path)


def enable(service: str) -> None:
    run("systemctl", "enable", service)


def restart_if_active(service: str) -> None:
    status = run("systemctl", "is-active", "--quiet", service, check=False)
    if status.returncode == 0:
        run("systemctl", "restart", service)


@dataclass
class SetupState:
    force: bool = False

    @classmethod
    def initialize(cls, force: bool) -> "SetupState":
        STATE_DIR.mkdir(parents=True, exist_ok=True)
        marker = STATE_DIR / ".version"
        old = marker.read_text().strip() if marker.exists() else ""
        if old != VERSION:
            for path in STATE_DIR.iterdir():
                if path.is_file() or path.is_symlink():
                    path.unlink()
                elif path.is_dir():
                    shutil.rmtree(path)
            marker.write_text(VERSION + "\n")
        return cls(force=force)

    def done(self, section: str) -> bool:
        if self.force:
            return False
        if (STATE_DIR / section).exists():
            return True
        def text(path: str) -> str:
            try:
                return Path(path).read_text(errors="ignore")
            except OSError:
                return ""

        def exists(*paths: str) -> bool:
            return all(Path(path).is_file() for path in paths)

        def command(*args: str) -> bool:
            try:
                return run(*args, check=False).returncode == 0
            except OSError:
                return False

        checks = {
            "network": lambda: text("/etc/hostname").strip() == "sae-server"
            and "192.168.56.10" in text("/etc/network/interfaces"),
            "ssh": lambda: exists("/etc/ssh/sshd_config.d/99-sae-server.conf")
            and command("sshd", "-t"),
            "apache": lambda: exists("/etc/apache2/sites-available/sae.conf",
                                      "/etc/apache2/conf-available/sae-security.conf")
            and command("apache2ctl", "configtest"),
            "mariadb": lambda: exists("/etc/mysql/mariadb.conf.d/99-sae-server.cnf",
                                       "/usr/local/sbin/sae-init-db.sh",
                                       "/usr/local/share/sae/database.sql",
                                       "/etc/systemd/system/sae-init-db.service"),
            "bind": lambda: exists("/etc/bind/named.conf.local", "/etc/bind/db.webclient.fr")
            and command("named-checkconf")
            and command("named-checkzone", "webclient.fr", "/etc/bind/db.webclient.fr"),
            "postfix": lambda: exists("/etc/postfix/main.cf", "/etc/postfix/master.cf")
            and command("postfix", "check"),
            "dovecot": lambda: exists("/etc/dovecot/conf.d/99-sae-server.conf")
            and command("doveconf", "-n"),
            "quotas": lambda: exists("/etc/systemd/system/sae-quota.service")
            or command("findmnt", "-n", "-o", "FSTYPE", "/")
            and run("findmnt", "-n", "-o", "FSTYPE", "/", check=False).stdout.strip() != "ext4",
            "backups": lambda: exists("/usr/local/sbin/sae-backup.sh", "/etc/cron.d/sae-backup",
                                       "/etc/logrotate.d/sae"),
            "ufw": lambda: exists("/etc/ufw/user.rules"),
            "security": lambda: exists("/etc/fail2ban/jail.d/sae-ssh.local",
                                        "/etc/apt/apt.conf.d/20auto-upgrades"),
        }
        if checks.get(section, lambda: False)():
            (STATE_DIR / section).touch()
            return True
        return False

    def mark(self, section: str) -> None:
        (STATE_DIR / section).touch()
