from __future__ import annotations

from pathlib import Path

from .common import SetupState, enable, log, run, write_file

MARIADB_CONF = '''[mysqld]
bind-address = 0.0.0.0
skip-name-resolve
local-infile = 0
character-set-server = utf8mb4
collation-server = utf8mb4_unicode_ci
'''

DB_INIT_SHIM = '''#!/usr/bin/env bash
set -euo pipefail
export PYTHONPATH="/usr/local/lib/sae-python${PYTHONPATH:+:$PYTHONPATH}"
exec python3 -m sae_provision.setup_server.db_init "$@"
'''

DB_SERVICE = '''[Unit]
Description=Initialisation de la base DataMining
After=mariadb.service
Before=apache2.service
Requires=mariadb.service

[Service]
Type=oneshot
ExecStart=/usr/local/sbin/sae-init-db.sh
RemainAfterExit=yes

[Install]
WantedBy=multi-user.target
'''


def configure_database(state: SetupState) -> None:
    if state.done("mariadb"):
        log("MariaDB et l'initialisation de la base déjà configurés — ignorés.")
        return
    log("Configuration de MariaDB")
    write_file(Path("/etc/mysql/mariadb.conf.d/99-sae-server.cnf"), MARIADB_CONF)
    enable("mariadb")
    write_file(Path("/usr/local/sbin/sae-init-db.sh"), DB_INIT_SHIM, 0o750)
    write_file(Path("/etc/systemd/system/sae-init-db.service"), DB_SERVICE)
    enable("sae-init-db.service")
    state.mark("mariadb")


def initialize_database() -> None:
    sql = """CREATE DATABASE IF NOT EXISTS datamining CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER IF NOT EXISTS 'sae'@'localhost' IDENTIFIED BY 'sae2026';
ALTER USER 'sae'@'localhost' IDENTIFIED BY 'sae2026';
GRANT ALL PRIVILEGES ON datamining.* TO 'sae'@'localhost';
CREATE USER IF NOT EXISTS 'sae'@'127.0.0.1' IDENTIFIED BY 'sae2026';
ALTER USER 'sae'@'127.0.0.1' IDENTIFIED BY 'sae2026';
GRANT ALL PRIVILEGES ON datamining.* TO 'sae'@'127.0.0.1';
CREATE USER IF NOT EXISTS 'sae_client'@'192.168.56.%' IDENTIFIED BY 'sae2026';
ALTER USER 'sae_client'@'192.168.56.%' IDENTIFIED BY 'sae2026';
GRANT ALL PRIVILEGES ON datamining.* TO 'sae_client'@'192.168.56.%';
CREATE USER IF NOT EXISTS 'sae_client'@'100.%' IDENTIFIED BY 'sae2026';
ALTER USER 'sae_client'@'100.%' IDENTIFIED BY 'sae2026';
GRANT ALL PRIVILEGES ON datamining.* TO 'sae_client'@'100.%';
DROP USER IF EXISTS ''@'localhost';
DROP USER IF EXISTS ''@'127.0.0.1';
DROP USER IF EXISTS ''@'sae-server';
DROP DATABASE IF EXISTS test;
FLUSH PRIVILEGES;
"""
    run("mysql", "-uroot", input_text=sql)
    schema = Path("/usr/local/share/sae/database.sql")
    if not schema.is_file():
        print("[sae-init-db] Schéma absent : /usr/local/share/sae/database.sql")
        return
    count = run("mysql", "-uroot", "-N", "-e",
                "SELECT COUNT(*) FROM information_schema.tables WHERE table_schema='datamining'").stdout.strip()
    clients = run("mysql", "-uroot", "-N", "-e",
                  "SELECT COUNT(*) FROM datamining.clients", check=False).stdout.strip() or "0"
    pages = run("mysql", "-uroot", "-N", "-e",
                "SELECT COUNT(*) FROM datamining.pages_recherche", check=False).stdout.strip() or "0"
    if count == "0" or clients == "0" or pages == "0":
        with schema.open("r", encoding="utf-8") as stream:
            run("mysql", "-uroot", input_text=stream.read())
