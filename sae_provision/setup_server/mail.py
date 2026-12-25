from __future__ import annotations

from pathlib import Path

from .common import SetupState, enable, log, run, write_file

MAIL_DOMAIN = "dataminer.sae.fr"

POSTFIX_OPTIONS = {
    "myhostname": "webclient.fr", "mydomain": "webclient.fr", "myorigin": "/etc/mailname",
    "mydestination": f"$myhostname, $mydomain, {MAIL_DOMAIN}, localhost.$mydomain, localhost", "inet_interfaces": "all",
    "mynetworks": "127.0.0.0/8, 192.168.56.0/24, 100.64.0.0/10",
    "smtpd_relay_restrictions": "permit_sasl_authenticated, reject_unauth_destination",
    "smtpd_recipient_restrictions": "reject_unauth_destination, permit_mynetworks, permit_sasl_authenticated",
    "smtpd_sasl_type": "dovecot", "smtpd_sasl_path": "private/auth",
    "smtpd_sasl_auth_enable": "yes", "smtpd_tls_security_level": "may",
    "smtpd_tls_cert_file": "/etc/ssl/certs/ssl-cert-snakeoil.pem",
    "smtpd_tls_key_file": "/etc/ssl/private/ssl-cert-snakeoil.key",
    "smtpd_tls_auth_only": "yes", "smtp_tls_security_level": "may",
    "home_mailbox": "Maildir/",
    "smtpd_banner": "$myhostname ESMTP", "message_size_limit": "5242880",
}

DOVECOT_CONF = '''protocols = imap pop3
listen = *, ::
mail_location = maildir:~/Maildir
disable_plaintext_auth = yes
auth_mechanisms = plain login
ssl = required
ssl_cert = </etc/ssl/certs/ssl-cert-snakeoil.pem
ssl_key = </etc/ssl/private/ssl-cert-snakeoil.key
service auth {
  unix_listener /var/spool/postfix/private/auth {
    mode = 0660
    user = postfix
    group = postfix
  }
}
mail_plugins = $mail_plugins quota
plugin {
  quota = maildir:User quota
  quota_rule = *:storage=1G
}
protocol imap {
  mail_plugins = $mail_plugins imap_quota
}
'''


def configure_postfix(state: SetupState) -> None:
    if state.done("postfix"):
        log("Postfix déjà configuré — ignoré.")
        return
    log("Configuration de Postfix")
    main = Path("/etc/postfix/main.cf")
    if not main.is_file():
        template = Path("/usr/share/postfix/main.cf.debian")
        if not template.is_file():
            raise FileNotFoundError(f"Modèle Postfix introuvable : {template}")
        write_file(main, template.read_text(errors="replace"))
    master = Path("/etc/postfix/master.cf")
    if not master.is_file() and Path("/usr/share/postfix/master.cf.debian").is_file():
        write_file(master, Path("/usr/share/postfix/master.cf.debian").read_text(errors="replace"))
    write_file(Path("/etc/mailname"), "webclient.fr\n")
    for key, value in POSTFIX_OPTIONS.items():
        run("postconf", "-e", f"{key} = {value}")
    run("postconf", "-M", "submission/inet = submission inet n - y - - smtpd")
    submission = {
        "syslog_name": "postfix/submission", "smtpd_tls_security_level": "encrypt",
        "smtpd_sasl_auth_enable": "yes", "smtpd_tls_auth_only": "yes",
        "smtpd_relay_restrictions": "permit_sasl_authenticated,reject",
        "milter_macro_daemon_name": "ORIGINATING",
    }
    for key, value in submission.items():
        run("postconf", "-P", f"submission/inet/{key} = {value}")
    run("newaliases")
    run("postfix", "check")
    enable("postfix")
    state.mark("postfix")


def configure_dovecot(state: SetupState) -> None:
    if state.done("dovecot"):
        log("Dovecot déjà configuré — ignoré.")
        return
    log("Configuration de Dovecot")
    write_file(Path("/etc/dovecot/conf.d/99-sae-server.conf"), DOVECOT_CONF)
    run("doveconf", "-n")
    enable("dovecot")
    state.mark("dovecot")
