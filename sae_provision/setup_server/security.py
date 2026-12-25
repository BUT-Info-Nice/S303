from __future__ import annotations

from pathlib import Path

from .common import SetupState, enable, log, run, write_file

FAIL2BAN = """[sshd]
enabled = true
port = ssh
backend = systemd
"""
AUTO_UPGRADES = '''APT::Periodic::Update-Package-Lists "1";
APT::Periodic::Unattended-Upgrade "1";
'''


def configure_firewall(state: SetupState) -> None:
    if state.done("ufw"):
        log("Pare-feu déjà configuré — ignoré.")
        return
    log("Configuration du pare-feu")
    run("ufw", "--force", "default", "deny", "incoming")
    run("ufw", "--force", "default", "allow", "outgoing")
    for network in ("10.0.2.0/24", "192.168.56.0/24", "100.64.0.0/10"):
        run("ufw", "allow", "from", network, "to", "any", "port", "22", "proto", "tcp")
    ports = ((25, "tcp"), (53, "udp"), (53, "tcp"), (80, "tcp"), (443, "tcp"),
             (3306, "tcp"), (587, "tcp"), (993, "tcp"), (995, "tcp"), (41641, "udp"))
    for network in ("192.168.56.0/24", "100.64.0.0/10"):
        for port, protocol in ports:
            run("ufw", "allow", "from", network, "to", "any", "port", str(port), "proto", protocol)
    enable("ufw")
    state.mark("ufw")


def configure_security(state: SetupState) -> None:
    if state.done("security"):
        log("Services de sécurité déjà configurés — ignorés.")
        return
    log("Activation des services de sécurité et maintenance")
    write_file(Path("/etc/fail2ban/jail.d/sae-ssh.local"), FAIL2BAN)
    run("fail2ban-client", "-t")
    for service in ("fail2ban", "chrony", "rsyslog"):
        enable(service)
    write_file(Path("/etc/apt/apt.conf.d/20auto-upgrades"), AUTO_UPGRADES)
    enable("apt-daily.timer")
    enable("apt-daily-upgrade.timer")
    state.mark("security")
