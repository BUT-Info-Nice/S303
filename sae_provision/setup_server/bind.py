from __future__ import annotations

from pathlib import Path

from .common import SetupState, enable, log, run, write_file

OPTIONS = '''options {
    directory "/var/cache/bind";
    recursion yes;
    allow-query { localnets; };
    allow-recursion { localnets; };
    allow-query-cache { localnets; };
    listen-on { any; };
    listen-on-v6 { none; };
    dnssec-validation auto;
};
'''
ZONE = '''zone "webclient.fr" {
    type master;
    file "/etc/bind/db.webclient.fr";
    allow-transfer { none; };
    notify no;
};
'''
DB_ZONE = '''$TTL 86400
@   IN  SOA ns.webclient.fr. admin.webclient.fr. (
        2026120701 ; serial
        3600       ; refresh
        600        ; retry
        604800     ; expire
        86400 )    ; minimum
@       IN  NS      ns.webclient.fr.
@       IN  A       192.168.56.10
@       IN  MX  10  mail.webclient.fr.
ns      IN  A       192.168.56.10
www     IN  A       192.168.56.10
mail    IN  A       192.168.56.10
sae-server IN A    192.168.56.10
'''


def configure_bind(state: SetupState) -> None:
    if state.done("bind"):
        log("BIND9 déjà configuré — ignoré.")
        return
    log("Configuration de BIND9")
    write_file(Path("/etc/bind/named.conf.options"), OPTIONS)
    write_file(Path("/etc/bind/named.conf.local"), ZONE)
    write_file(Path("/etc/bind/db.webclient.fr"), DB_ZONE)
    run("named-checkconf")
    run("named-checkzone", "webclient.fr", "/etc/bind/db.webclient.fr")
    enable("named")
    state.mark("bind")
