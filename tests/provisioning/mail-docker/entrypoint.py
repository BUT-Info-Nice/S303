#!/usr/bin/env python3
"""Configure a loopback-only mail stack from the project's actual Python settings."""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from sae_provision.setup_server.mail import DOVECOT_CONF, POSTFIX_OPTIONS


def run(*args: str) -> None:
    subprocess.run(args, check=True)


def main() -> int:
    # Use the same project settings as the host setup, but bind only inside this
    # isolated container so the test cannot conflict with host ports or accept
    # external mail.
    for key, value in POSTFIX_OPTIONS.items():
        run("postconf", "-e", f"{key} = {value}")
    run("postconf", "-e", "inet_interfaces = loopback-only")
    run("postconf", "-e", "inet_protocols = ipv4")
    run("postconf", "-M", "submission/inet = submission inet n - y - - smtpd")
    for setting in (
        "submission/inet/smtpd_tls_security_level = encrypt",
        "submission/inet/smtpd_sasl_auth_enable = yes",
        "submission/inet/smtpd_tls_auth_only = yes",
        "submission/inet/smtpd_relay_restrictions = permit_sasl_authenticated,reject",
    ):
        run("postconf", "-P", setting)

    dovecot_config = DOVECOT_CONF.replace("listen = *, ::", "listen = 127.0.0.1")
    Path("/etc/dovecot/conf.d/99-sae-server.conf").write_text(dovecot_config, encoding="utf-8")
    run("postfix", "check")
    run("doveconf", "-n")
    run("service", "dovecot", "start")
    run("service", "postfix", "start")
    run("postfix", "status")
    return subprocess.run([
        sys.executable,
        "/opt/s303/tests/provisioning/test_mail_acceptance.py",
        "--local",
    ]).returncode


if __name__ == "__main__":
    raise SystemExit(main())
