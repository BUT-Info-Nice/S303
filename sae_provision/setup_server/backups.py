from __future__ import annotations

import os
import subprocess
import time
from datetime import date
from pathlib import Path

from .common import SetupState, log, write_file

BACKUP_SHIM = '''#!/usr/bin/env bash
set -euo pipefail
export PYTHONPATH="/usr/local/lib/sae-python${PYTHONPATH:+:$PYTHONPATH}"
exec python3 -m sae_provision.setup_server.backups
'''
CRON = '''SHELL=/bin/bash
PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin

0 3 * * * root /usr/local/sbin/sae-backup.sh >> /var/log/sae-backup.log 2>&1
'''
LOGROTATE = '''/var/log/sae-backup.log {
    weekly
    rotate 8
    compress
    delaycompress
    missingok
    notifempty
}
'''


def configure_backups(state: SetupState) -> None:
    if state.done("backups"):
        log("Sauvegardes déjà configurées — ignorées.")
        return
    log("Configuration des sauvegardes rsync")
    Path("/var/backups/sae").mkdir(mode=0o700, parents=True, exist_ok=True)
    write_file(Path("/usr/local/sbin/sae-backup.sh"), BACKUP_SHIM, 0o750)
    write_file(Path("/etc/cron.d/sae-backup"), CRON, 0o644)
    write_file(Path("/etc/logrotate.d/sae"), LOGROTATE, 0o644)
    state.mark("backups")


def run_backup(today: date | None = None) -> None:
    backup_root = Path("/var/backups/sae")
    backup_root.mkdir(mode=0o700, parents=True, exist_ok=True)
    destination = backup_root / (today or date.today()).isoformat()
    destination.mkdir(mode=0o700, exist_ok=True)
    latest = backup_root / "latest"
    previous = latest.resolve() if latest.is_symlink() else None
    if previous == destination:
        previous = None
    command = ["rsync", "-a", "--delete"]
    if previous and previous.is_dir():
        command.append(f"--link-dest={previous}")
    command.extend(["/var/www/sae/", f"{destination}/"])
    subprocess.run(command, check=True)

    dump_path = destination / "datamining.sql.gz"
    with dump_path.open("wb") as output:
        dump = subprocess.Popen(["mariadb-dump", "-uroot", "--single-transaction",
                                 "--routines", "--triggers", "--databases", "datamining"],
                                stdout=subprocess.PIPE)
        gzip = subprocess.Popen(["gzip"], stdin=dump.stdout, stdout=output)
        assert dump.stdout is not None
        dump.stdout.close()
        gzip_code = gzip.wait()
        dump_code = dump.wait()
    if dump_code or gzip_code:
        dump_path.unlink(missing_ok=True)
        raise subprocess.CalledProcessError(dump_code or gzip_code, "mariadb-dump | gzip")

    temporary = backup_root / ".latest.new"
    temporary.unlink(missing_ok=True)
    temporary.symlink_to(destination)
    temporary.replace(latest)
    cutoff = time.time() - 180 * 24 * 60 * 60
    for snapshot in backup_root.iterdir():
        if snapshot.is_dir() and not snapshot.is_symlink() and snapshot != destination:
            if snapshot.stat().st_mtime < cutoff:
                import shutil
                shutil.rmtree(snapshot)
    log(f"Sauvegarde créée : {destination}")


if __name__ == "__main__":
    run_backup()
