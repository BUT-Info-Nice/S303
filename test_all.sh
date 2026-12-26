#!/usr/bin/env bash
# =====================================================================
# test_all.sh — Exécute toute la suite de tests DataMining
#
# Usage :
#   ./test_all.sh
#   ./test_all.sh --init-db
#   ./test_all.sh --api-url http://localhost:8080/api
#
# Le script execute toujours toutes les étapes possibles, même si l’une
# d’elles échoue. Il retourne un code non nul si au moins un échec survient.
# =====================================================================

set -uo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PHP_BIN="${PHP_BIN:-php}"
MYSQL_BIN="${MYSQL_BIN:-}"

INIT_DB=0
API_URL="${DATAMINING_TEST_API_URL:-}"
FAILURES=0
STEPS=0

usage() {
  cat <<'EOF'
Usage : ./test_all.sh [options]

Options :
  --init-db           Importe projet/back/config/database.sql avant les tests.
  --api-url URL       Teste une API déjà démarrée (doit se terminer par /api).
  --no-lint           Ne exécute pas la vérification de syntaxe PHP.
  -h, --help          Affiche cette aide.

Variables utiles :
  PHP_BIN             Binaire PHP à utiliser (défaut : php).
  MYSQL_BIN           Client MySQL/MariaDB (défaut : mysql ou mariadb).
  PSQL_BIN            Client PostgreSQL (défaut : psql), utilisé si DB_DRIVER=pgsql.
  DB_DRIVER           Moteur de l'application : mysql (défaut) ou pgsql.
  DB_HOST, DB_PORT    Hôte et port de la base (défaut : 127.0.0.1:3306, ou 5432 en pgsql).
  DB_USER, DB_PASS    Identifiants de la base (défaut : sae / sae2026).
  DATAMINING_TEST_API_URL  API déjà démarrée, équivalent à --api-url.

Exemples :
  ./test_all.sh
  ./test_all.sh --init-db
  ./test_all.sh --api-url http://localhost:8080/api
EOF
}

log_info() {
  printf '\n[INFO] %s\n' "$*"
}

log_ok() {
  printf '[OK]   %s\n' "$*"
}

log_error() {
  printf '[FAIL] %s\n' "$*" >&2
}

run_step() {
  local label="$1"
  shift

  STEPS=$((STEPS + 1))
  printf '\n============================================================\n'
  printf '%s\n' "$label"
  printf '============================================================\n'

  if "$@"; then
    log_ok "$label"
    return 0
  else
    local status=$?
    log_error "$label (code $status)"
    FAILURES=$((FAILURES + 1))
    return "$status"
  fi
}

find_mysql_binary() {
  if [[ -n "$MYSQL_BIN" ]]; then
    if command -v "$MYSQL_BIN" >/dev/null 2>&1; then
      printf '%s\n' "$MYSQL_BIN"
      return 0
    fi
    return 1
  fi

  if command -v mysql >/dev/null 2>&1; then
    printf '%s\n' "mysql"
    return 0
  fi

  if command -v mariadb >/dev/null 2>&1; then
    printf '%s\n' "mariadb"
    return 0
  fi

  return 1
}

find_psql_binary() {
  if [[ -n "${PSQL_BIN:-}" ]] && command -v "$PSQL_BIN" >/dev/null 2>&1; then
    printf '%s\n' "$PSQL_BIN"
    return 0
  fi

  if command -v psql >/dev/null 2>&1; then
    printf '%s\n' "psql"
    return 0
  fi

  return 1
}

import_database_postgres() {
  local psql_bin
  local db_host="${DB_HOST:-127.0.0.1}"
  local db_port="${DB_PORT:-5432}"
  local db_user="${DB_USER:-sae}"
  local db_name="${DB_NAME:-datamining}"

  if ! psql_bin="$(find_psql_binary)"; then
    log_error "PostgreSQL (psql) est introuvable. Installez le client ou définissez PSQL_BIN."
    return 1
  fi

  log_info "Import PostgreSQL avec $psql_bin sur $db_host:$db_port (base $db_name)"
  PGPASSWORD="${DB_PASS:-sae2026}" "$psql_bin" \
    --host="$db_host" \
    --port="$db_port" \
    --username="$db_user" \
    --dbname="$db_name" \
    --set ON_ERROR_STOP=1 \
    --file "$ROOT_DIR/projet/back/config/database.pgsql.sql"
}

import_database() {
  local mysql_bin
  local db_host="${DB_HOST:-127.0.0.1}"
  local db_port="${DB_PORT:-3306}"
  local db_user="${DB_USER:-sae}"
  local db_pass="${DB_PASS:-sae2026}"

  if [[ "${DB_DRIVER:-mysql}" == "pgsql" || "${DB_DRIVER:-mysql}" == "postgres" || "${DB_DRIVER:-mysql}" == "postgresql" ]]; then
    import_database_postgres
    return $?
  fi

  if ! mysql_bin="$(find_mysql_binary)"; then
    log_error "MySQL/MariaDB est introuvable. Installez le client ou définissez MYSQL_BIN."
    return 1
  fi

  log_info "Import de la base avec $mysql_bin sur $db_host:$db_port"
  MYSQL_PWD="$db_pass" "$mysql_bin" \
    --host="$db_host" \
    --port="$db_port" \
    --user="$db_user" \
    < "$ROOT_DIR/projet/back/config/database.sql"
}

lint_php() {
  local file
  local checked=0
  local failed=0

  while IFS= read -r -d '' file; do
    checked=$((checked + 1))
    if ! "$PHP_BIN" -l "$file" >/dev/null; then
      failed=$((failed + 1))
    fi
  done < <(
    find "$ROOT_DIR/projet/back" \
      -path '*/vendor' -prune -o \
      -type f -name '*.php' -print0
  )

  if [[ "$failed" -gt 0 ]]; then
    log_error "$failed fichier(s) PHP invalide(s) sur $checked."
    return 1
  fi

  log_ok "$checked fichiers PHP vérifiés."
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --init-db)
      INIT_DB=1
      shift
      ;;
    --api-url)
      if [[ $# -lt 2 || -z "$2" ]]; then
        log_error "--api-url nécessite une URL."
        usage
        exit 2
      fi
      API_URL="$2"
      shift 2
      ;;
    --no-lint)
      NO_LINT=1
      shift
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      log_error "Option inconnue : $1"
      usage
      exit 2
      ;;
  esac
done

if ! command -v "$PHP_BIN" >/dev/null 2>&1; then
  log_error "PHP est introuvable : $PHP_BIN"
  exit 1
fi

if ! "$PHP_BIN" -r 'exit(PHP_VERSION_ID >= 80000 ? 0 : 1);'; then
  log_error "PHP 8 ou supérieur est requis."
  exit 1
fi

log_info "Binaire PHP : $($PHP_BIN -r 'echo PHP_VERSION;')"

MISSING_EXTENSIONS=0
for extension in curl pdo_mysql; do
  if ! "$PHP_BIN" -r "exit(extension_loaded('$extension') ? 0 : 1);"; then
    log_error "Extension PHP manquante : $extension"
    MISSING_EXTENSIONS=1
  fi
done

if [[ "$MISSING_EXTENSIONS" -ne 0 ]]; then
  FAILURES=$((FAILURES + 1))
fi

if [[ -n "$API_URL" ]]; then
  export DATAMINING_TEST_API_URL="$API_URL"
fi

if [[ "$INIT_DB" -eq 1 ]]; then
  run_step "Initialisation de la base de données" import_database
fi

if [[ "${NO_LINT:-0}" -eq 0 ]]; then
  run_step "Vérification de la syntaxe PHP" lint_php
fi

run_step "Tests unitaires et d’intégration" \
  "$PHP_BIN" "$ROOT_DIR/projet/back/tests/run.php"

run_step "Tests automatiques de l’API" \
  "$PHP_BIN" "$ROOT_DIR/projet/back/tests/run-api.php"

# La suite navigateur ADMIN sert une copie statique des vues PHP de la console.
# Ce contrôle échoue si une vue a changé sans régénération (page périmée).
if command -v python3 >/dev/null 2>&1; then
  run_step "Pages statiques de la console admin (dérivées des vues PHP)" \
    python3 "$ROOT_DIR/tests/browser/generer_admin_statique.py" --check
fi

printf '\n============================================================\n'
printf 'RÉSULTAT GLOBAL\n'
printf '============================================================\n'
printf 'Étapes exécutées : %s\n' "$STEPS"
printf 'Étapes en échec : %s\n' "$FAILURES"

if [[ "$FAILURES" -gt 0 ]]; then
  log_error "La suite complète contient $FAILURES échec(s)."
  exit 1
fi

log_ok "Tous les tests ont été exécutés sans échec."
exit 0
