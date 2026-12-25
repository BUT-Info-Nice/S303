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
CUSTOMER_ZONE = '''zone "dataminer.sae.fr" {
    type master;
    file "/etc/bind/db.dataminer.sae.fr";
    allow-transfer { none; };
    notify no;
};
'''
ZONE = '''zone "webclient.fr" {
    type master;
    file "/etc/bind/db.webclient.fr";
    allow-transfer { none; };
    notify no;
};
''' + CUSTOMER_ZONE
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

CUSTOMER_DB_ZONE = '''$TTL 86400
@   IN  SOA ns.dataminer.sae.fr. hostmaster.dataminer.sae.fr. (
        2026122001 ; serial
        3600       ; refresh
        600        ; retry
        604800     ; expire
        86400 )    ; minimum
@       IN  NS      ns.dataminer.sae.fr.
@       IN  MX  10  mail.dataminer.sae.fr.
@       IN  A       192.168.56.10
ns      IN  A       192.168.56.10
mail    IN  A       192.168.56.10
'''



def configure_bind(state: SetupState) -> None:
    if state.done("bind"):
        log("BIND9 déjà configuré — vérification de la zone client locale.")
        named_local = Path("/etc/bind/named.conf.local")
        current = named_local.read_text(encoding="utf-8") if named_local.is_file() else ZONE
        if 'zone "dataminer.sae.fr"' not in current:
            write_file(named_local, current.rstrip() + "\n\n" + CUSTOMER_ZONE)
        customer_zone_file = Path("/etc/bind/db.dataminer.sae.fr")
        if not customer_zone_file.exists():
            write_file(customer_zone_file, CUSTOMER_DB_ZONE)
        run("named-checkconf")
        run("named-checkzone", "dataminer.sae.fr", str(customer_zone_file))
        run("rndc", "reconfig")
        run("rndc", "reload", "dataminer.sae.fr")
        return
    log("Configuration de BIND9")
    write_file(Path("/etc/bind/named.conf.options"), OPTIONS)
    write_file(Path("/etc/bind/named.conf.local"), ZONE)
    write_file(Path("/etc/bind/db.webclient.fr"), DB_ZONE)
    write_file(Path("/etc/bind/db.dataminer.sae.fr"), CUSTOMER_DB_ZONE)
    run("named-checkconf")
    run("named-checkzone", "webclient.fr", "/etc/bind/db.webclient.fr")
    run("named-checkzone", "dataminer.sae.fr", "/etc/bind/db.dataminer.sae.fr")
    enable("named")
    state.mark("bind")
