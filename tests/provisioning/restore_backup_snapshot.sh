#!/usr/bin/env bash
# Safely validate a real SAE backup using a disposable, network-isolated MariaDB container.
# Usage: sudo bash tests/provisioning/restore_backup_snapshot.sh [snapshot-dir] [local-mariadb-image]
set -Eeuo pipefail

SNAPSHOT_INPUT="${1:-/var/backups/sae/latest}"
MARIADB_IMAGE="${2:-mariadb:10.11.19}"
BACKUP_ROOT="/var/backups/sae"

fail() {
  printf 'ERREUR: %s\n' "$*" >&2
  exit 1
}

if [[ "${EUID:-$(id -u)}" -ne 0 ]]; then
  fail "exécute ce contrôle avec sudo pour lire le snapshot protégé."
fi

for command in docker gzip cp diff mktemp readlink du; do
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

printf 'PASS : dump importé; %s tables trouvées dans datamining.\n' "$TABLE_COUNT"
printf 'PASS : sentinelle préservée : %s\n' "$SENTINEL"
printf 'PASS : copie des fichiers identique au snapshot.\n'
printf 'Nettoyage automatique du conteneur isolé et du répertoire temporaire.\n'
