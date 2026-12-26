#!/usr/bin/env bash
# verifier_sgbd.sh — preuve réelle du provisionnement des bases clientes.
#
# Crée, sur la machine de labo (à exécuter en root), la base cliente et le compte
# SGBD pour la déclinaison demandée via le helper privilégié
# /usr/local/sbin/sae-provision-customer, vérifie leur existence et leurs droits,
# rejoue la demande (idempotence) puis nettoie, sauf avec --garder.
#
# Ce script ne remplace pas les tests unitaires : il produit une preuve d'exécution
# système pour CD-3.1-DB (« provisionner une base client MySQL/PostgreSQL »).
#
# Usage :
#   sudo tests/provisioning/lab/verifier_sgbd.sh                    # les deux moteurs
#   sudo tests/provisioning/lab/verifier_sgbd.sh --engine pgsql     # PostgreSQL seul
#   sudo tests/provisioning/lab/verifier_sgbd.sh --engine mysql --garder
#
# Options :
#   --engine mysql|pgsql|both   moteur(s) à vérifier (défaut : both)
#   --client N                  identifiant client de test (défaut : 990)
#   --service N                 identifiant service de test (défaut : 9901)
#   --garder                    laisser base, compte et secret en place
#   --activer-config            activer temporairement le provisioning dans
#                               /etc/sae/customer-provisioning.json (sauvegarde puis
#                               restauration en fin d'exécution)
#
# Sortie : une ligne OK/ÉCHEC par contrôle, un bilan, code 0 si tout est vert.
set -u

ENGINE="both"
CLIENT_ID=990
SERVICE_ID=9901
GARDER=0
ACTIVER_CONFIG=0
CONFIG=/etc/sae/customer-provisioning.json
HELPER=/usr/local/sbin/sae-provision-customer
SAUVEGARDE=""
ECHECS=0

while [ $# -gt 0 ]; do
  case "$1" in
    --engine) ENGINE="${2:-}"; shift 2 || { echo "valeur manquante pour --engine" >&2; exit 2; } ;;
    --client) CLIENT_ID="${2:-}"; shift 2 || { echo "valeur manquante pour --client" >&2; exit 2; } ;;
    --service) SERVICE_ID="${2:-}"; shift 2 || { echo "valeur manquante pour --service" >&2; exit 2; } ;;
    --garder) GARDER=1; shift ;;
    --activer-config) ACTIVER_CONFIG=1; shift ;;
    -h|--help) sed -n '2,30p' "$0"; exit 0 ;;
    *) echo "option inconnue : $1 (voir --help)" >&2; exit 2 ;;
  esac
done

case "$ENGINE" in mysql|pgsql|both) ;; *) echo "--engine doit valoir mysql, pgsql ou both" >&2; exit 2 ;; esac
case "$CLIENT_ID$SERVICE_ID" in *[!0-9]*) echo "--client et --service doivent être numériques" >&2; exit 2 ;; esac

ok() { printf 'OK    %s\n' "$1"; }
ko() { printf 'ÉCHEC %s\n' "$1"; ECHECS=$((ECHECS + 1)); }
info() { printf 'INFO  %s\n' "$1"; }

nettoyer_config() {
  if [ -n "$SAUVEGARDE" ] && [ -f "$SAUVEGARDE" ]; then
    cp -p "$SAUVEGARDE" "$CONFIG"
    rm -f "$SAUVEGARDE"
    info "configuration de provisioning restaurée ($CONFIG)"
  fi
}
trap nettoyer_config EXIT

if [ "$(id -u)" -ne 0 ]; then
  echo "Ce script doit être lancé en root (sudo)." >&2
  exit 2
fi
if [ ! -x "$HELPER" ]; then
  ko "helper privilégié absent : $HELPER (lancer d'abord le setup serveur)"
  echo "BILAN : 1 échec" >&2
  exit 1
fi
if [ ! -f "$CONFIG" ]; then
  ko "configuration absente : $CONFIG (lancer d'abord le setup serveur)"
  echo "BILAN : 1 échec" >&2
  exit 1
fi

if [ "$ACTIVER_CONFIG" -eq 1 ]; then
  SAUVEGARDE="$(mktemp)"
  cp -p "$CONFIG" "$SAUVEGARDE"
  python3 - "$CONFIG" <<'PY'
import json, pathlib, sys
path = pathlib.Path(sys.argv[1])
data = json.loads(path.read_text(encoding="utf-8"))
data["enabled"] = True
path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
PY
  chown root:root "$CONFIG"
  chmod 600 "$CONFIG"
  info "provisionnement activé temporairement (restauration en fin d'exécution)"
fi

python3 - "$CONFIG" <<'PY' || { ko "provisionnement désactivé : « enabled » vaut false dans $CONFIG (relancer avec --activer-config)"; echo "BILAN : 1 échec" >&2; exit 1; }
import json, pathlib, sys
data = json.loads(pathlib.Path(sys.argv[1]).read_text(encoding="utf-8"))
sys.exit(0 if data.get("enabled") is True else 1)
PY

MYSQL_CLI="$(command -v mariadb || command -v mysql || true)"
PSQL_CLI="$(command -v psql || true)"

DB_NAME="sae_c${CLIENT_ID}_s${SERVICE_ID}"
DB_USER="saec${CLIENT_ID}s${SERVICE_ID}"
SECRET_FILE="/etc/sae/tenant-secrets/${DB_NAME}.json"

case "$ENGINE" in
  mysql|both) [ -n "$MYSQL_CLI" ] || { ko "client MySQL absent (paquet mariadb-client)"; echo "BILAN : 1 échec" >&2; exit 1; } ;;
esac
case "$ENGINE" in
  pgsql|both) [ -n "$PSQL_CLI" ] || { ko "client PostgreSQL absent (paquet postgresql-client)"; echo "BILAN : 1 échec" >&2; exit 1; } ;;
esac

demander() { # $1 = moteur ; imprime la sortie JSON du helper
  python3 - "$CLIENT_ID" "$SERVICE_ID" "$1" <<'PY' | "$HELPER"
import json, sys
client, service, engine = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
json.dump({"version": 1, "kind": "database", "client_id": client,
           "service_id": service, "quota_mb": 0, "local_name": "",
           "engine": engine}, sys.stdout)
PY
}

mot_de_passe() { python3 -c 'import json,sys; print(json.load(sys.stdin)["resource"].get("password",""))'; }

verifier_mysql() {
  echo
  echo "== SGBD-MSQL (MySQL/MariaDB) =="
  local premier second mdp1 mdp2 base compte droits
  premier="$(demander mysql)" || { ko "appel du helper MySQL"; return; }
  mdp1="$(printf '%s' "$premier" | mot_de_passe)"
  base="$("$MYSQL_CLI" --protocol=socket -uroot -N -B -e "SHOW DATABASES LIKE '${DB_NAME}'" 2>/dev/null)"
  [ "$base" = "$DB_NAME" ] && ok "base ${DB_NAME} créée" || ko "base ${DB_NAME} absente"
  compte="$("$MYSQL_CLI" --protocol=socket -uroot -N -B -e "SELECT User FROM mysql.user WHERE User='${DB_USER}'" 2>/dev/null)"
  [ "$compte" = "$DB_USER" ] && ok "compte SGBD ${DB_USER} créé" || ko "compte ${DB_USER} absent"
  droits="$("$MYSQL_CLI" --protocol=socket -uroot -N -B -e "SHOW GRANTS FOR '${DB_USER}'@'localhost'" 2>/dev/null)"
  case "$droits" in *"\`${DB_NAME}\`".*) ok "droits sur ${DB_NAME} accordés" ;; *) ko "droits sur ${DB_NAME} absents" ;; esac
  if "$MYSQL_CLI" -h 127.0.0.1 -u"$DB_USER" -p"$mdp1" -N -B -e "SELECT 1" "$DB_NAME" >/dev/null 2>&1; then
    ok "connexion applicative avec le mot de passe généré (TCP 127.0.0.1)"
  elif "$MYSQL_CLI" -u"$DB_USER" -p"$mdp1" -N -B -e "SELECT 1" "$DB_NAME" >/dev/null 2>&1; then
    ok "connexion applicative avec le mot de passe généré (socket locale)"
  else
    ko "connexion applicative refusée (mot de passe ou privilèges)"
  fi
  second="$(demander mysql)" || { ko "second appel (idempotence) MySQL"; return; }
  mdp2="$(printf '%s' "$second" | mot_de_passe)"
  [ -n "$mdp1" ] && [ "$mdp1" = "$mdp2" ] && ok "rejeu idempotent : mot de passe conservé" || ko "rejeu : mot de passe différent ou vide"
  nettoyer_mysql
}

nettoyer_mysql() {
  if [ "$GARDER" -eq 1 ]; then
    info "ressources MySQL conservées (--garder)"
    return
  fi
  "$MYSQL_CLI" --protocol=socket -uroot -e "DROP DATABASE IF EXISTS \`${DB_NAME}\`; DROP USER IF EXISTS '${DB_USER}'@'localhost';" >/dev/null 2>&1
  rm -f "$SECRET_FILE"
  info "ressources MySQL supprimées"
}

verifier_pgsql() {
  echo
  echo "== SGBD-PGSQL (PostgreSQL) =="
  local premier second mdp1 mdp2 base compte droits
  premier="$(demander pgsql)" || { ko "appel du helper PostgreSQL"; return; }
  mdp1="$(printf '%s' "$premier" | mot_de_passe)"
  base="$(runuser -u postgres -- psql -tA -c "SELECT datname FROM pg_database WHERE datname='${DB_NAME}'" 2>/dev/null)"
  [ "$base" = "$DB_NAME" ] && ok "base ${DB_NAME} créée" || ko "base ${DB_NAME} absente"
  compte="$(runuser -u postgres -- psql -tA -c "SELECT rolname FROM pg_roles WHERE rolname='${DB_USER}'" 2>/dev/null)"
  [ "$compte" = "$DB_USER" ] && ok "rôle ${DB_USER} créé" || ko "rôle ${DB_USER} absent"
  droits="$(runuser -u postgres -- psql -tA -c "SELECT has_database_privilege('${DB_USER}','${DB_NAME}','CONNECT')" 2>/dev/null)"
  [ "$droits" = "t" ] && ok "droit CONNECT sur ${DB_NAME}" || ko "droit CONNECT absent"
  droits="$(runuser -u postgres -- psql -tA -d "$DB_NAME" -c "SELECT has_schema_privilege('${DB_USER}','public','CREATE')" 2>/dev/null)"
  [ "$droits" = "t" ] && ok "droit CREATE sur le schéma public" || ko "droit CREATE sur public absent"
  # Connexion réelle du compte client (md5/scram) sur la socket et en TCP local.
  if PGPASSWORD="$mdp1" psql -h 127.0.0.1 -U "$DB_USER" -d "$DB_NAME" -tA -c "CREATE TABLE preuve_sgbd (id int)" >/dev/null 2>&1; then
    ok "connexion applicative PostgreSQL et écriture dans la base"
    PGPASSWORD="$mdp1" psql -h 127.0.0.1 -U "$DB_USER" -d "$DB_NAME" -c "DROP TABLE preuve_sgbd" >/dev/null 2>&1
  else
    ko "connexion applicative PostgreSQL refusée (authentification ou privilèges)"
  fi
  second="$(demander pgsql)" || { ko "second appel (idempotence) PostgreSQL"; return; }
  mdp2="$(printf '%s' "$second" | mot_de_passe)"
  [ -n "$mdp1" ] && [ "$mdp1" = "$mdp2" ] && ok "rejeu idempotent : mot de passe conservé" || ko "rejeu : mot de passe différent ou vide"
  nettoyer_pgsql
}

nettoyer_pgsql() {
  if [ "$GARDER" -eq 1 ]; then
    info "ressources PostgreSQL conservées (--garder)"
    return
  fi
  runuser -u postgres -- psql -q -c "DROP DATABASE IF EXISTS \"${DB_NAME}\"" >/dev/null 2>&1
  runuser -u postgres -- psql -q -c "DROP ROLE IF EXISTS \"${DB_USER}\"" >/dev/null 2>&1
  rm -f "$SECRET_FILE"
  info "ressources PostgreSQL supprimées"
}

case "$ENGINE" in
  mysql) verifier_mysql ;;
  pgsql) verifier_pgsql ;;
  both) verifier_mysql; verifier_pgsql ;;
esac

echo
if [ "$ECHECS" -eq 0 ]; then
  echo "BILAN : provisionnement réel vérifié (${ENGINE})"
  exit 0
fi
echo "BILAN : ${ECHECS} échec(s) (${ENGINE})" >&2
exit 1
