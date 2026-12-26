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
# Nombre attendu de contrôles : dérivé du fichier, pour qu'ajouter un contrôle SQL
# (SQL-31 et suivants) ne casse pas le lanceur.
expected="$(grep -c "SELECT 'SQL-" "$SQL_FILE" || true)"
out="$(mktemp)"
trap 'rm -f "$out"' EXIT
if ! "$MYSQL_BIN" "${args[@]}" < "$SQL_FILE" > "$out"; then
  cat "$out"
  echo "ÉCHEC : erreur d'exécution SQL (connexion, droits ou schéma)." >&2
  exit 1
fi
cat "$out"
tests="$(grep -c $'\tPASS\t\|\tFAIL\t' "$out" || true)"
failures="$(grep $'\tFAIL\t' "$out" | grep -vc "^SQL-01"$'\t' || true)"
note=""
if [[ "$DB_NAME" != "datamining" ]]; then
  # SQL-01 vérifie le nom de la base de recette; sur un schéma jetable explicite,
  # il ne peut pas répondre et n'est donc pas compté comme un échec.
  note=" (SQL-01 ignoré : schéma de test $DB_NAME)"
  ignored="$(grep $'\tFAIL\t' "$out" | grep -c "^SQL-01"$'\t' || true)"
  if [[ "$ignored" -gt 1 ]]; then
    echo "ÉCHEC : SQL-01 apparaît $ignored fois; fichier SQL incohérent." >&2
    exit 1
  fi
fi
if [[ "$tests" -ne "$expected" || "$failures" -ne 0 ]]; then
  echo "ÉCHEC : $failures contrôle(s) en échec sur $tests (attendu $expected); consulter les lignes FAIL ci-dessus." >&2
  exit 1
fi
echo "SUCCÈS : $tests contrôles SQL conformes$note."
