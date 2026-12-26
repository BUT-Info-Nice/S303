"""Sauvegarde quotidienne de chaque client dans SON espace réservé.

Cahier des charges §3.1 (« un espace de sauvegarde réservé par client, mis à jour
quotidiennement, conservé six mois »), §4.2 (accès du client à son espace) et
§4.7 (sauvegarde et restauration). La sauvegarde globale de `backups.py` reste en
place (elle protège la machine) ; ce module ajoute la sauvegarde *par client*,
celle que le client peut consulter et utiliser pour restaurer ses fichiers.

Principes :

* source : le compte d'hébergement `/var/www/sae/tenants/<compte>` (tout le
  répertoire, donc `public/` et ce que le client a déposé) ;
* destination : `/var/backups/sae/clients/<compte>/<AAAA-MM-JJ>/`, réservé au
  provisioning, hors racine web — donc ni servi par Apache, ni accessible depuis
  le compte d'hébergement ;
* les instantanés appartiennent au compte de sauvegarde `<compte>b` (chroot SFTP,
  soumis au quota de l'offre) et sont posés en lecture seule : répertoires `0555`,
  fichiers `0440`. Le client lit son passé ; ses outils ne peuvent pas l'écraser
  par inadvertance. **Limite assumée** : étant propriétaire, ce compte pourrait
  techniquement modifier les droits de ses propres copies. Une immuabilité réelle
  demanderait des copies `root` et un quota de groupe (`setquota -g`) plutôt qu'un
  quota d'uid ; c'est un durcissement possible, pas ce qui est livré ici ;
* `latest` pointe le dernier instantané pour un chemin stable côté client ;
* rétention `backup_retention_days` (180 jours = les six mois du CDC).
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import time
from datetime import date
from pathlib import Path
from typing import Callable

from .common import SetupState, log, write_file

SHIM = '''#!/usr/bin/env bash
set -euo pipefail
export PYTHONPATH="/usr/local/lib/sae-python${PYTHONPATH:+:$PYTHONPATH}"
exec python3 -m sae_provision.setup_server.client_backups
'''
CRON = '''SHELL=/bin/bash
PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin

# Sauvegarde par client : après la sauvegarde globale de 03:00 pour ne pas
# saturer le disque deux fois en même temps.
30 3 * * * root /usr/local/sbin/sae-client-backup.sh >> /var/log/sae-client-backup.log 2>&1
'''
LOGROTATE = '''/var/log/sae-client-backup.log {
    weekly
    rotate 8
    compress
    delaycompress
    missingok
    notifempty
}
'''
TENANT_ROOT = Path("/var/www/sae/tenants")
BACKUP_ROOT = Path("/var/backups/sae/clients")
POLICY_FILE = Path("/etc/sae/customer-provisioning.json")
RETENTION_DAYS = 180
ACCOUNT_PATTERN = re.compile(r"saec[0-9]+s[0-9]+\Z")
DAY_PATTERN = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}\Z")


def backup_account(account: str) -> str:
    """Compte système propriétaire de l'espace de sauvegarde d'un client."""
    return f"{account}b"


def retention_days(policy_file: Path | None = None) -> int:
    """Rétention effective : la politique de provisioning si elle est lisible."""
    path = POLICY_FILE if policy_file is None else Path(policy_file)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return RETENTION_DAYS
    value = data.get("backup_retention_days") if isinstance(data, dict) else None
    if isinstance(value, int) and value > 0:
        return value
    return RETENTION_DAYS


def _sync_client_tree(source: Path, destination: Path, owner: str) -> None:
    # `--delete` garde l'instantané fidèle à la source ; `--chown` place les copies
    # sous le compte de sauvegarde afin que le quota de l'offre s'applique. Le
    # groupe est nommé explicitement : sinon il resterait celui de la source
    # (`www-data` pour les fichiers publiés).
    subprocess.run(["rsync", "-a", "--delete", f"--chown={owner}:{owner}",
                    f"{source}/", f"{destination}/"], check=True)
    # `--chown` ne couvre que les entrées transférées : le répertoire daté, créé
    # par la tâche, est aligné explicitement sur le compte de sauvegarde.
    subprocess.run(["chown", f"{owner}:{owner}", str(destination)], check=True)


def _lock_down(root: Path) -> None:
    """Instantané en lecture seule : 0555 pour les répertoires, 0440 pour les fichiers."""
    for path in [root, *sorted(root.rglob("*"))]:
        if path.is_symlink():
            continue
        path.chmod(0o555 if path.is_dir() else 0o440)


def _remove_tree(root: Path) -> None:
    # Les instantanés sont en 0555 : il faut rendre l'écriture à chaque répertoire
    # avant de le vider (supprimer une entrée exige d'écrire dans son parent).
    for path in [root, *root.rglob("*")]:
        if path.is_dir() and not path.is_symlink():
            try:
                path.chmod(0o700)
            except OSError:
                pass
    shutil.rmtree(root)


def _prune(space: Path, current: str, retention: int, now: float | None) -> list[str]:
    cutoff = (time.time() if now is None else now) - retention * 24 * 60 * 60
    removed: list[str] = []
    for snapshot in sorted(space.iterdir()):
        if snapshot.is_symlink() or snapshot.name == current:
            continue
        if not snapshot.is_dir() or not DAY_PATTERN.fullmatch(snapshot.name):
            continue
        if snapshot.stat().st_mtime < cutoff:
            _remove_tree(snapshot)
            removed.append(snapshot.name)
    return removed


def run_client_backup(
    today: date | None = None,
    *,
    tenant_root: Path | None = None,
    backup_root: Path | None = None,
    retention: int | None = None,
    accounts: list[str] | None = None,
    sync: Callable[[Path, Path, str], None] | None = None,
    lock: Callable[[Path], None] | None = None,
    now: float | None = None,
) -> list[str]:
    """Un instantané par client, chacun dans l'espace qui lui appartient.

    Aucune création implicite : un compte client sans espace de sauvegarde est
    ignoré avec un message, et un compte inconnu de la racine des clients ne
    reçoit jamais l'arborescence d'un autre. Les chemins et les actions sont
    injectables pour que les tests n'écrivent rien hors de leur répertoire.
    """
    tenants = Path(tenant_root) if tenant_root is not None else TENANT_ROOT
    backups = Path(backup_root) if backup_root is not None else BACKUP_ROOT
    retention = retention_days() if retention is None else retention
    day = (today or date.today()).isoformat()
    if accounts is None:
        if not tenants.is_dir():
            log(f"Racine des clients absente : {tenants}")
            return []
        accounts = sorted(entry.name for entry in tenants.iterdir()
                          if entry.is_dir() and ACCOUNT_PATTERN.fullmatch(entry.name))
    do_sync = sync or _sync_client_tree
    do_lock = lock or _lock_down
    saved: list[str] = []
    for account in accounts:
        if not ACCOUNT_PATTERN.fullmatch(account):
            log(f"Compte ignoré (nom inattendu) : {account}")
            continue
        source = tenants / account
        space = backups / account
        if not source.is_dir():
            log(f"Compte sans racine web, ignoré : {account}")
            continue
        if not space.is_dir():
            # Jamais d'espace créé ici : la réservation appartient au provisioning,
            # sinon un compte sans offre obtiendrait de la place gratuitement.
            log(f"Espace de sauvegarde absent, ignoré : {account}")
            continue
        destination = space / day
        if destination.exists():
            # Un instantané déjà verrouillé en 0555 ne peut pas être resynchronisé.
            # Rejouer la sauvegarde le même jour (relance manuelle, canari rejoué)
            # repart donc d'un instantané vide : le résultat est celui du jour, pas
            # un mélange de deux états.
            _remove_tree(destination)
        destination.mkdir(mode=0o700)
        do_sync(source, destination, backup_account(account))
        do_lock(destination)
        latest = space / "latest"
        temporary = space / ".latest.new"
        temporary.unlink(missing_ok=True)
        temporary.symlink_to(destination.name)
        temporary.replace(latest)
        removed = _prune(space, day, retention, now)
        saved.append(account)
        detail = f", {len(removed)} instantané(s) purgé(s)" if removed else ""
        log(f"Sauvegarde client {account} : {destination}{detail}")
    log(f"{len(saved)} client(s) sauvegardé(s) pour {day}")
    return saved


def configure_client_backups(state: SetupState) -> None:
    """Installe le shim root, la tâche cron quotidienne et la rotation des journaux."""
    if state.done("client-backups"):
        log("Sauvegardes par client déjà configurées — ignorées.")
        return
    log("Configuration des sauvegardes par client")
    BACKUP_ROOT.mkdir(mode=0o700, parents=True, exist_ok=True)
    BACKUP_ROOT.chmod(0o755)
    write_file(Path("/usr/local/sbin/sae-client-backup.sh"), SHIM, 0o750)
    write_file(Path("/etc/cron.d/sae-client-backup"), CRON, 0o644)
    write_file(Path("/etc/logrotate.d/sae-client-backup"), LOGROTATE, 0o644)
    state.mark("client-backups")


if __name__ == "__main__":
    if os.geteuid() != 0:
        raise SystemExit("La sauvegarde par client doit être exécutée en root.")
    run_client_backup()
