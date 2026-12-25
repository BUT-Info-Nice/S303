#!/usr/bin/env bash
# Lance les contrôles SQL en lecture seule sur une base explicitement ciblée.
set -uo pipefail
ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../../.." && pwd)"
SQL_FILE="$ROOT_DIR/projet/back/tests/sql/test_conformite.sql"
MYSQL_BIN="${MYSQL_BIN:-mysql}"
DB_NAME="${DB_NAME:-datamining}"

if [[ "$DB_NAME" != "datamining" && "${ALLOW_NON_DATAMINING_TEST_DB:-}" != "1" ]]; then
  echo "Refus : DB_NAME doit être datamining. Pour une base de test nommée autrement, définir explicitement ALLOW_NON_DATAMINING_TEST_DB=1." >&2
  exit 2
fi
if ! command -v "$MYSQL_BIN" >/dev/null 2>&1; then
  echo "Client MySQL/MariaDB introuvable : $MYSQL_BIN" >&2
  exit 2
fi

args=(--batch --raw --skip-column-names --database="$DB_NAME")
[[ -n "${DB_HOST:-}" ]] && args+=(--host="$DB_HOST")
[[ -n "${DB_PORT:-}" ]] && args+=(--port="$DB_PORT")
[[ -n "${DB_USER:-}" ]] && args+=(--user="$DB_USER")
# Le secret vient de l'environnement, jamais des arguments de processus.
if [[ -n "${DB_PASS:-}" ]]; then export MYSQL_PWD="$DB_PASS"; fi
out="$(mktemp)"
trap 'rm -f "$out"' EXIT
if ! "$MYSQL_BIN" "${args[@]}" < "$SQL_FILE" > "$out"; then
  cat "$out"
  echo "ÉCHEC : erreur d'exécution SQL (connexion, droits ou schéma)." >&2
  exit 1
fi
cat "$out"
failures="$(grep -c $'\tFAIL\t' "$out" || true)"
tests="$(grep -c $'\tPASS\t\|\tFAIL\t' "$out" || true)"
if [[ "$tests" -ne 30 || "$failures" -ne 0 ]]; then
  echo "ÉCHEC : $failures contrôle(s) en échec sur $tests; consulter les lignes FAIL ci-dessus." >&2
  exit 1
fi
echo "SUCCÈS : 30 contrôles SQL conformes."
