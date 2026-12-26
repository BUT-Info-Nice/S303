#!/usr/bin/env bash
# =====================================================================
# test_all.sh — Exécute toute la suite de tests DataMining
#
# Usage :
#   ./test_all.sh
#   ./test_all.sh --init-db      (importe le schéma puis applique les migrations)
#   ./test_all.sh --migrate      (base déjà initialisée : migrations seules)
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
MIGRATE=0
API_URL="${DATAMINING_TEST_API_URL:-}"
FAILURES=0
STEPS=0

usage() {
  cat <<'EOF'
Usage : ./test_all.sh [options]

Options :
  --init-db           Importe le schéma (projet/back/config/database.sql ou
                      .pgsql.sql) puis applique projet/back/config/migrations/.
  --migrate           N'importe rien : applique seulement les migrations sur une
                      base existante (catalogue, factures, avoirs…).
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
  ./test_all.sh --migrate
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

is_pgsql_driver() {
  case "${DB_DRIVER:-mysql}" in
    pgsql|postgres|postgresql) return 0 ;;
    *) return 1 ;;
  esac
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

  if is_pgsql_driver; then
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

# Applique les migrations de données sur une base déjà initialisée.
# Les fichiers sont triés par nom (date) ; le dialecte est déduit de DB_DRIVER :
#   mysql  -> config/migrations/*.sql, sauf *.pgsql.sql
#   pgsql  -> config/migrations/*.pgsql.sql
# Toutes les migrations du dépôt sont écrites pour être rejouables (upsert,
# CREATE TABLE IF NOT EXISTS, UPDATE conditionnel) : relancer cette étape sur une
# base déjà à jour ne modifie rien. C'est ce qui remet une base de recette
# ancienne au niveau du catalogue courant (offres SGBD, gamme HW, offre `base`
# supprimée) sans repartir de zéro.
apply_migrations() {
  local dir="$ROOT_DIR/projet/back/config/migrations"
  local db_host
  local db_port
  local db_user
  local db_name="${DB_NAME:-datamining}"
  local db_pass="${DB_PASS:-sae2026}"
  local files=()
  local file
  local applied=0

  if [[ ! -d "$dir" ]]; then
    log_error "Répertoire de migrations introuvable : $dir"
    return 1
  fi

  if is_pgsql_driver; then
    for file in "$dir"/*.pgsql.sql; do
      [[ -e "$file" ]] && files+=("$file")
    done
  else
    for file in "$dir"/*.sql; do
      [[ -e "$file" && "$file" != *.pgsql.sql ]] && files+=("$file")
    done
  fi

  if [[ "${#files[@]}" -eq 0 ]]; then
    log_error "Aucune migration pour le moteur ${DB_DRIVER:-mysql} dans $dir"
    return 1
  fi

  if is_pgsql_driver; then
    local psql_bin
    db_host="${DB_HOST:-127.0.0.1}"
    db_port="${DB_PORT:-5432}"
    db_user="${DB_USER:-sae}"

    if ! psql_bin="$(find_psql_binary)"; then
      log_error "PostgreSQL (psql) est introuvable. Installez le client ou définissez PSQL_BIN."
      return 1
    fi

    for file in "${files[@]}"; do
      log_info "Migration $(basename "$file")"
      if ! PGPASSWORD="$db_pass" "$psql_bin" \
        --host="$db_host" \
        --port="$db_port" \
        --username="$db_user" \
        --dbname="$db_name" \
        --set ON_ERROR_STOP=1 \
        --quiet \
        --file "$file"; then
        log_error "Migration échouée : $(basename "$file")"
        return 1
      fi
      applied=$((applied + 1))
    done
  else
    local mysql_bin
    db_host="${DB_HOST:-127.0.0.1}"
    db_port="${DB_PORT:-3306}"
    db_user="${DB_USER:-sae}"

    if ! mysql_bin="$(find_mysql_binary)"; then
      log_error "MySQL/MariaDB est introuvable. Installez le client ou définissez MYSQL_BIN."
      return 1
    fi

    for file in "${files[@]}"; do
      log_info "Migration $(basename "$file")"
      if ! MYSQL_PWD="$db_pass" "$mysql_bin" \
        --host="$db_host" \
        --port="$db_port" \
        --user="$db_user" \
        --database="$db_name" \
        < "$file"; then
        log_error "Migration échouée : $(basename "$file")"
        return 1
      fi
      applied=$((applied + 1))
    done
  fi

  log_ok "$applied migration(s) appliquée(s) sur $db_name."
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
    --migrate)
      MIGRATE=1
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

PDO_EXTENSION="pdo_mysql"
if is_pgsql_driver; then
  PDO_EXTENSION="pdo_pgsql"
fi

MISSING_EXTENSIONS=0
for extension in curl "$PDO_EXTENSION"; do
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
  run_step "Application des migrations de données" apply_migrations
elif [[ "$MIGRATE" -eq 1 ]]; then
  run_step "Application des migrations de données" apply_migrations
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
  # Provisioning : compte d'hébergement (mot de passe + SFTP chrooté), bases
  # clientes MySQL/PostgreSQL, sauvegardes. Ces tests utilisent des runners
  # simulés et des racines temporaires : ils ne touchent aucun service.
  run_step "Tests du provisionnement local (hébergement, SGBD, sauvegardes)" \
    python3 -m unittest discover -s "$ROOT_DIR/tests/provisioning" -p 'test_*.py'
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
