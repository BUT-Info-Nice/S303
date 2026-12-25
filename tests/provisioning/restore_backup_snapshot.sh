#!/usr/bin/env bash
# Safely validate a real SAE backup using a disposable, network-isolated MariaDB container.
# Usage: sudo bash tests/provisioning/restore_backup_snapshot.sh [snapshot-dir] [local-mariadb-image]
set -Eeuo pipefail

SNAPSHOT_INPUT="${1:-/var/backups/sae/latest}"
MARIADB_IMAGE="${2:-mariadb:10.11.19}"
BACKUP_ROOT="/var/backups/sae"
SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd -- "$SCRIPT_DIR/../.." && pwd)"

fail() {
  printf 'ERREUR: %s\n' "$*" >&2
  exit 1
}

if [[ "${EUID:-$(id -u)}" -ne 0 ]]; then
  fail "exécute ce contrôle avec sudo pour lire le snapshot protégé."
fi

for command in docker gzip cp diff mktemp readlink du awk python3; do
  command -v "$command" >/dev/null 2>&1 || fail "commande requise absente : $command"
done

SNAPSHOT_DIR="$(readlink -f -- "$SNAPSHOT_INPUT")" || fail "snapshot introuvable : $SNAPSHOT_INPUT"
case "$SNAPSHOT_DIR" in
  "$BACKUP_ROOT"/*) ;;
  *) fail "le snapshot doit être sous $BACKUP_ROOT (résolu : $SNAPSHOT_DIR)" ;;
esac
[[ -d "$SNAPSHOT_DIR" ]] || fail "le chemin du snapshot n'est pas un répertoire."
[[ -f "$SNAPSHOT_DIR/datamining.sql.gz" ]] || fail "datamining.sql.gz absent du snapshot."
gzip -t "$SNAPSHOT_DIR/datamining.sql.gz" || fail "archive SQL gzip invalide."

# Never pull images automatically on the server; only use an image already present locally.
docker image inspect "$MARIADB_IMAGE" >/dev/null 2>&1 \
  || fail "image Docker absente : $MARIADB_IMAGE (aucun téléchargement automatique)."

total_bytes="$(du -sb -- "$SNAPSHOT_DIR" | awk '{print $1}')"
printf 'Snapshot : %s (%s octets)\nImage locale : %s\n' "$SNAPSHOT_DIR" "$total_bytes" "$MARIADB_IMAGE"

CONTAINER="sae-backup-restore-test-$$-${RANDOM}"
NETWORK="sae-backup-restore-net-$$-${RANDOM}"
RESTORE_DIR="$(mktemp -d /tmp/sae-backup-restore.XXXXXX)"
cleanup() {
  docker rm -f "$CONTAINER" >/dev/null 2>&1 || true
  docker network rm "$NETWORK" >/dev/null 2>&1 || true
  rm -rf -- "$RESTORE_DIR"
}
trap cleanup EXIT
trap 'exit 130' INT TERM

# An internal-only network provides MariaDB an interface without external connectivity.
# No port is published, and the snapshot is mounted read-only.
docker network create --internal "$NETWORK" >/dev/null
docker run -d \
  --name "$CONTAINER" \
  --network "$NETWORK" \
  -e MARIADB_ALLOW_EMPTY_ROOT_PASSWORD=1 \
  -v "$SNAPSHOT_DIR:/backup:ro" \
  "$MARIADB_IMAGE" >/dev/null

ready=0
for attempt in $(seq 1 180); do
  # During first boot the image starts a temporary SQL server to initialize users.
  # It accepts queries but is shut down before the real server starts; wait for PID 1
  # to become mariadbd before sending the restore stream.
  pid1_comm="$(docker exec "$CONTAINER" cat /proc/1/comm 2>/dev/null || true)"
  if [[ "$pid1_comm" == "mariadbd" ]] \
    && docker exec "$CONTAINER" mariadb -uroot -Nse 'SELECT 1' >/dev/null 2>&1; then
    ready=1
    break
  fi
  if (( attempt % 10 == 0 )); then
    printf 'MariaDB finale de test démarre… %s/180 s\n' "$attempt"
  fi
  sleep 1
done
if [[ "$ready" -ne 1 ]]; then
  printf 'MariaDB de test non prête; journaux du conteneur :\n' >&2
  docker logs --tail 80 "$CONTAINER" >&2 || true
  fail "démarrage de la MariaDB jetable impossible."
fi

# An independent sentinel checks that the test control schema survives the dump import.
docker exec "$CONTAINER" mariadb -uroot -e "
  CREATE DATABASE restore_control;
  CREATE TABLE restore_control.sentinel (
    id INT PRIMARY KEY,
    marker VARCHAR(64) NOT NULL
  );
  INSERT INTO restore_control.sentinel VALUES (1, 'restore-isolated-ok');
"

# The dump names the production schema 'datamining'; importing is safe only inside this isolated container.
# Capture container state and logs before the EXIT trap removes it if the import fails.
if ! gzip -dc "$SNAPSHOT_DIR/datamining.sql.gz" \
  | docker exec -i "$CONTAINER" mariadb -uroot; then
  printf 'Import SQL échoué; état du conteneur :\n' >&2
  docker inspect --format 'State={{.State.Status}} OOMKilled={{.State.OOMKilled}} ExitCode={{.State.ExitCode}}' "$CONTAINER" >&2 || true
  printf 'Journaux MariaDB :\n' >&2
  docker logs --tail 120 "$CONTAINER" >&2 || true
  fail "échec de restauration SQL dans le conteneur isolé."
fi

TABLE_COUNT="$(docker exec "$CONTAINER" mariadb -uroot -Nse \
  "SELECT COUNT(*) FROM information_schema.tables
   WHERE table_schema='datamining' AND table_type='BASE TABLE';")"
[[ "$TABLE_COUNT" =~ ^[0-9]+$ ]] && (( TABLE_COUNT > 0 )) \
  || fail "aucune table restaurée dans le schéma datamining."

SENTINEL="$(docker exec "$CONTAINER" mariadb -uroot -Nse \
  "SELECT marker FROM restore_control.sentinel WHERE id=1;")"
[[ "$SENTINEL" == "restore-isolated-ok" ]] \
  || fail "la sentinelle du schéma de contrôle est absente ou modifiée."

# Copy the snapshot to a private temporary directory and compare the restored tree byte-for-byte.
cp -a -- "$SNAPSHOT_DIR/." "$RESTORE_DIR/"
diff -qr -- "$SNAPSHOT_DIR" "$RESTORE_DIR"

# Exercise the real 180-day retention code against temporary snapshots only.
# No path under /var/backups/sae is used or modified by this policy simulation.
RETENTION_DIR="$RESTORE_DIR/retention-policy"
mkdir -p "$RETENTION_DIR"
PYTHONPATH="$REPO_ROOT${PYTHONPATH:+:$PYTHONPATH}" python3 - "$RETENTION_DIR" <<'PY'
import gzip
import os
import shutil
import sys
import time
from datetime import date
from pathlib import Path

from sae_provision.setup_server.backups import RETENTION_DAYS, run_backup

root = Path(sys.argv[1])
backup_root = root / "backups"
source_root = root / "source"
backup_root.mkdir(parents=True)
source_root.mkdir()
(source_root / "retention-sentinel.txt").write_text("temporary only", encoding="utf-8")

stale = backup_root / "older-than-retention"
recent = backup_root / "within-retention"
previous = backup_root / "previous-current-snapshot"
for snapshot in (stale, recent, previous):
    snapshot.mkdir()
    (snapshot / "fixture.txt").write_text("temporary fixture", encoding="utf-8")
(backup_root / "latest").symlink_to(previous)

now = time.time()
old_time = now - (RETENTION_DAYS + 1) * 24 * 60 * 60
recent_time = now - (RETENTION_DAYS - 1) * 24 * 60 * 60
os.utime(stale, (old_time, old_time))
os.utime(recent, (recent_time, recent_time))

def copy_source(source, destination, previous_snapshot):
    shutil.copytree(source, destination, dirs_exist_ok=True)

def write_fixture_dump(output, database):
    with gzip.open(output, "wb") as stream:
        stream.write(b"isolated retention policy fixture; no database contents")

run_backup(
    date.today(),
    backup_root=backup_root,
    source_root=source_root,
    database="sae_retention_test_only",
    sync_tree=copy_source,
    dump_database=write_fixture_dump,
    now=now,
)
newest = backup_root / date.today().isoformat()
assert not stale.exists(), "snapshot older than 180 days should be removed"
assert recent.is_dir(), "snapshot younger than 180 days should be retained"
assert previous.is_dir(), "previous current snapshot should be retained"
assert (backup_root / "latest").resolve() == newest.resolve(), "latest should point to the newly created snapshot"
assert (newest / "retention-sentinel.txt").read_text(encoding="utf-8") == "temporary only"
with gzip.open(newest / "datamining.sql.gz", "rb") as stream:
    assert b"isolated retention policy fixture" in stream.read()
print("PASS : rétention testée en espace temporaire (snapshot 181 jours purgé, 179 jours conservé).")
PY

printf 'PASS : dump importé; %s tables trouvées dans datamining.\n' "$TABLE_COUNT"
printf 'PASS : sentinelle préservée : %s\n' "$SENTINEL"
printf 'PASS : copie des fichiers identique au snapshot.\n'
printf 'Nettoyage automatique du conteneur isolé et du répertoire temporaire.\n'
