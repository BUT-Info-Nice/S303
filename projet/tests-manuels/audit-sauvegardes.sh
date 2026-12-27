#!/usr/bin/env bash
# audit-sauvegardes.sh — audit complet, en lecture seule, de la chaîne
# « sauvegardes clients » sur le serveur de service.
#
# À lancer sur la machine qui héberge l'application (sae-server) :
#
#   sudo bash projet/tests-manuels/audit-sauvegardes.sh
#
# Ce script ne crée, ne modifie et ne supprime rien : il constate et compare à
# l'attendu. Il ne s'arrête pas au premier écart, et il ne lit aucun mot de
# passe — seulement l'existence des comptes et des droits.
#
# Sortie : une ligne par contrôle, puis la liste des écarts et un bilan.
# Code de retour : 0 si aucun écart, 1 s'il y a au moins un [KO], 2 si le script
# n'est pas lancé en root.
set -uo pipefail

APP_ROOT="${SAE_APP_ROOT:-/var/www/sae}"
BACKUP_ROOT="${SAE_BACKUP_ROOT:-/var/backups/sae/clients}"
TENANT_ROOT="${SAE_TENANT_ROOT:-/var/www/sae/tenants}"
# Les chemins sont surchargeables pour pouvoir auditer une arborescence de
# test, ou rejouer l'audit sur une machine où l'application vit ailleurs.
HELPER="${SAE_AUDIT_HELPER:-/usr/local/sbin/sae-provision-customer}"
SHIM="${SAE_AUDIT_SHIM:-/usr/local/sbin/sae-client-backup.sh}"
CRON_FILE="${SAE_AUDIT_CRON:-/etc/cron.d/sae-client-backup}"
LOG_FILE="${SAE_AUDIT_LOG:-/var/log/sae-client-backup.log}"
POLICY_FILE="${SAE_AUDIT_POLICY:-/etc/sae/customer-provisioning.json}"
PYLIB="${SAE_AUDIT_PYLIB:-/usr/local/lib/sae-python/sae_provision}"
VHOST="${SAE_AUDIT_VHOST:-/etc/apache2/sites-available/sae.conf}"
SITE_URL="${SAE_AUDIT_URL:-https://datamining.sae.fr}"
COOKIE="${SAE_AUDIT_COOKIE:-}"

# Aucune commande auditée ne doit attendre une entrée : le helper privilégié lit
# du JSON sur stdin et resterait bloqué sur un terminal interactif. On coupe
# l'entrée une fois pour toutes, et chaque appel externe qui pourrait attendre
# est borné par `timeout`.
exec 0</dev/null

OK=0
KO=0
INFO=0
HINTS=()

if [[ "$(id -u)" -ne 0 ]]; then
  echo "[ERREUR] Cet audit lit des fichiers root (0700). Relancer avec sudo." >&2
  exit 2
fi

section() { printf '\n== %s ==\n' "$*"; }
ok()      { printf '  [OK]   %s\n' "$*"; OK=$((OK + 1)); }
ko()      { printf '  [KO]   %s\n' "$1"; KO=$((KO + 1)); [[ -n "${2:-}" ]] && HINTS+=("$1 → $2"); return 0; }
info()    { printf '  [INFO] %s\n' "$*"; INFO=$((INFO + 1)); }
check()   { # libellé, attendu, constaté
  if [[ "$3" == "$2" ]]; then ok "$1 : $3"; else ko "$1 : attendu « $2 », constaté « $3 »" "$4"; fi
}
have()    { # fichier, mode attendu (vide = ignorer), remède
  local path="$1" mode="${2:-}" hint="${3:-}"
  if [[ ! -e "$path" ]]; then ko "absent : $path" "$hint"; return; fi
  local perms
  perms="$(stat -c '%a' "$path" 2>/dev/null)"
  if [[ -n "$mode" && "$perms" != "$mode" ]]; then
    ko "$path : mode $perms, attendu $mode" "$hint"
  else
    ok "$path (mode $perms)"
  fi
}

printf 'Audit des sauvegardes clients — %s\n' "$(hostname -f 2>/dev/null || hostname)"
printf 'Date du relevé : %s\n' "$(date -Is)"

# ---------------------------------------------------------------- 1. système
section "1. Système et pile web"
info "$(uname -srm)"
info "Debian : $(cat /etc/debian_version 2>/dev/null || echo inconnu)"
if command -v php >/dev/null 2>&1; then info "PHP CLI : $(php -r 'echo PHP_VERSION;' 2>/dev/null)"
else ko "php absent du PATH" "installer php-cli" ; fi
if command -v apache2ctl >/dev/null 2>&1; then
  local_mods="$(timeout 20 apache2ctl -M 2>/dev/null)"
  if grep -q 'php_module' <<<"$local_mods"; then info "PHP en module Apache (SetEnv lisible par getenv)"
  elif grep -q 'proxy_fcgi' <<<"$local_mods"; then info "PHP en FPM : la variable doit être dans le pool (env[...])"
  else ko "ni php_module ni proxy_fcgi" "PHP ne semble pas branché sur Apache"; fi
else ko "apache2ctl absent" "Apache n'est pas installé sur cette machine"; fi

# ------------------------------------------------- 2. mode de provisionnement
section "2. Mode de provisionnement de l'application"
if [[ -f "$VHOST" ]]; then
  if grep -qE 'SetEnv[[:space:]]+SAE_PROVISIONING_MODE[[:space:]]+system' "$VHOST"; then
    ok "SetEnv SAE_PROVISIONING_MODE system dans $VHOST"
  else
    info "pas de « SetEnv SAE_PROVISIONING_MODE system » dans $VHOST → l'application est en mode simulation"
    HINTS+=("mode simulation → ajouter « SetEnv SAE_PROVISIONING_MODE system » dans le bloc <VirtualHost *:443> de $VHOST, puis apache2ctl configtest && systemctl reload apache2")
  fi
else
  ko "vhost introuvable : $VHOST" "chercher avec : apache2ctl -S | head -20"
fi
for pool in /etc/php/*/fpm/pool.d/*.conf; do
  [[ -e "$pool" ]] || continue
  if grep -q 'SAE_PROVISIONING_MODE' "$pool"; then
    info "pool FPM $pool : $(grep -h 'SAE_PROVISIONING_MODE' "$pool" | tr -s ' ')"
  fi
done
vhosts="$(timeout 20 apache2ctl -S 2>&1)"
if grep -q 'datamining.sae.fr' <<<"$vhosts"; then
  ok "un vhost Apache sert datamining.sae.fr : $(grep -m1 'datamining.sae.fr' <<<"$vhosts" | sed 's/^ *//')"
else
  info "datamining.sae.fr absent de apache2ctl -S (le site peut être servi par une autre pile)"
fi

# -------------------------------------------------------------- 3. helper root
section "3. Helper privilégié (lecture des espaces)"
if [[ -x "$HELPER" ]]; then
  helper_mode="$(stat -c '%a' "$HELPER")"
  case "$helper_mode" in
    750|755) ok "$HELPER (mode $helper_mode)" ;;
    *) ko "$HELPER : mode $helper_mode, attendu 750 (posé par le paquet) ou 755" \
         "sudo chmod 750 $HELPER" ;;
  esac
  writable="$(find "$HELPER" -perm /022 -print -quit)"
  [[ -z "$writable" ]] && ok "helper non inscriptible par le groupe ni par les autres" \
    || ko "le helper est inscriptible par un tiers" "sudo chmod 750 $HELPER"
else
  ko "absent ou non exécutable : $HELPER" "écrire le helper (sae_provision) ou relancer l'installateur serveur"
fi
if [[ -e "$HELPER" ]]; then
  owner="$(stat -c '%U:%G' "$HELPER")"
  [[ "$owner" == "root:root" ]] && ok "propriétaire du helper : $owner" \
    || ko "propriétaire du helper : $owner, attendu root:root" "chown root:root $HELPER"
fi
if [[ -f "$PYLIB/customer_resources.py" ]]; then
  if grep -q 'backup-space' "$PYLIB/customer_resources.py"; then
    ok "le paquet installé connaît l'action « backup-space »"
  else
    ko "le paquet installé ne connaît pas « backup-space » (code trop ancien)" \
      "recopier le paquet du dépôt : sudo cp -r ~/S303/sae_provision /usr/local/lib/sae-python/"
  fi
else
  ko "paquet absent : $PYLIB" "sudo mkdir -p /usr/local/lib/sae-python && sudo cp -r ~/S303/sae_provision /usr/local/lib/sae-python/"
fi
if grep -rls 'sae-provision-customer' /etc/sudoers.d/ >/dev/null 2>&1; then
  ok "règle sudo pour le helper présente : $(grep -rls 'sae-provision-customer' /etc/sudoers.d/ | head -1)"
else
  ko "aucune règle sudoers ne nomme le helper" "www-data ne peut pas appeler le helper"
fi
# On lit la règle, on n'exécute pas le helper : il lit un JSON sur stdin et
# resterait en attente. `sudo -l` répond sans rien lancer.
if timeout 10 sudo -n -l -U www-data "$HELPER" >/dev/null 2>&1; then
  ok "www-data est autorisé par sudoers sur le helper (règle lue, helper non exécuté)"
else
  ko "sudo -l ne confirme pas le droit de www-data sur le helper" \
     "vérifier /etc/sudoers.d/sae-provision-customer (visudo -cf) et la ligne NOPASSWD"
fi

# ------------------------------------------------------- 4. copie quotidienne
section "4. Copie quotidienne par client"
have "$SHIM" "750" "réécrire le shim : sudo python3 -c 'from pathlib import Path; from sae_provision.setup_server.client_backups import SHIM; from sae_provision.setup_server.common import write_file; write_file(Path(\""$SHIM"\"), SHIM, 0o750)'"
have "$CRON_FILE" "644" "réécrire /etc/cron.d/sae-client-backup depuis sae_provision.setup_server.client_backups"
if [[ -f "$CRON_FILE" ]]; then
  line="$(grep -E '^[0-9*]' "$CRON_FILE" | head -1)"
  [[ -n "$line" ]] && info "planification : $line" || ko "aucune ligne de planification" "réécrire le fichier cron"
  grep -q 'sae-client-backup.sh' "$CRON_FILE" && ok "la tâche appelle bien le shim" \
    || ko "la tâche n'appelle pas le shim" "réécrire le fichier cron"
fi
have "/etc/logrotate.d/sae-client-backup" "" "réécrire la rotation depuis le paquet"
if [[ -f "$LOG_FILE" ]]; then
  ok "journal présent : $LOG_FILE ($(stat -c '%s' "$LOG_FILE") octets)"
  info "dernière ligne : $(tail -1 "$LOG_FILE" 2>/dev/null | cut -c1-160)"
else
  info "aucun journal : la copie n'a jamais tourné sur cette machine"
fi
timers="$(systemctl list-timers --all 2>/dev/null | grep -E 'sae|backup' | tr -s ' ' | cut -d' ' -f6- | paste -sd', ' -)"
info "minuteries systemd liées : ${timers:-aucune} (cron.d reste le mécanisme attendu)"
command -v cron >/dev/null 2>&1 && ok "cron installé" || ko "cron absent : la tâche ne partira pas" "apt install cron && systemctl enable --now cron"
if systemctl is-active --quiet cron 2>/dev/null; then ok "service cron actif"
else ko "service cron inactif" "systemctl enable --now cron"; fi

# ----------------------------------------------------------- 5. espace réservé
section "5. Espaces de sauvegarde"
if [[ -d "$BACKUP_ROOT" ]]; then
  perms="$(stat -c '%a' "$BACKUP_ROOT")"
  owner="$(stat -c '%U:%G' "$BACKUP_ROOT")"
  [[ "$owner" == "root:root" ]] && ok "racine $BACKUP_ROOT ($owner, mode $perms)" \
    || info "racine $BACKUP_ROOT appartient à $owner (attendu root:root)"
else
  ko "racine absente : $BACKUP_ROOT" "créer : sudo mkdir -p $BACKUP_ROOT && sudo chmod 755 $BACKUP_ROOT"
fi

accounts=()
if [[ -d "$TENANT_ROOT" ]]; then
  mapfile -t accounts < <(find "$TENANT_ROOT" -mindepth 1 -maxdepth 1 -type d -name 'saec[0-9]*s[0-9]*' -printf '%f\n' | sort)
fi
if (( ${#accounts[@]} == 0 )); then
  ko "aucun compte hébergé dans $TENANT_ROOT" "créer un compte réel : sudo -E python3 projet/tests-manuels/test-provisioning-live.py"
else
  info "${#accounts[@]} compte(s) hébergé(s) : ${accounts[*]}"
fi

for account in "${accounts[@]}"; do
  printf '\n  -- %s\n' "$account"
  space="$BACKUP_ROOT/$account"
  if [[ -d "$space" ]]; then
    ok "espace réservé : $space"
  else
    ko "$account : aucun espace réservé ($space)" "compte créé avant la réservation d'espace → recréer par le canari"
    continue
  fi
  if getent passwd "${account}b" >/dev/null; then
    ok "compte de sauvegarde ${account}b présent (shell : $(getent passwd "${account}b" | cut -d: -f7))"
    sftp_config="$(timeout 10 sshd -T -C "user=${account}b,host=localhost,addr=127.0.0.1,laddr=127.0.0.1,lport=22" 2>/dev/null)"
    if grep -qiE 'forcecommand.*internal-sftp|subsystem sftp internal-sftp' <<<"$sftp_config"; then
      ok "accès ${account}b : SFTP forcé (internal-sftp)"
    elif [[ -z "$sftp_config" ]]; then
      info "accès ${account}b : sshd -T n'a rien rendu (OpenSSH absent ou configuration illisible)"
    else
      info "accès ${account}b : pas de SFTP forcé dans la configuration effective — voir _configure_sftp_access"
    fi
  else
    ko "$account : compte ${account}b absent" "recréer le compte par le provisionnement (il porte l'accès SFTP)"
  fi
  mapfile -t snaps < <(find "$space" -mindepth 1 -maxdepth 1 -type d -printf '%f\n' | grep -E '^[0-9]{4}-[0-9]{2}-[0-9]{2}$' | sort)
  if (( ${#snaps[@]} == 0 )); then
    ko "$account : aucun instantané daté" "lancer : sudo $SHIM puis lire $LOG_FILE"
  else
    newest="${snaps[-1]}"
    oldest="${snaps[0]}"
    files="$(find "$space/$newest" -type f | wc -l)"
    bytes="$(timeout 20 du -sb "$space/$newest" 2>/dev/null | cut -f1)"
    bytes="${bytes:-0}"
    ok "$account : ${#snaps[@]} instantané(s), du $oldest au $newest (dernier : $files fichier(s), $bytes octets)"
    age_days=$(( ( $(date +%s) - $(date -d "$newest" +%s) ) / 86400 ))
    if (( age_days > 2 )); then
      ko "$account : dernier instantané vieux de $age_days jours" "la tâche quotidienne ne tourne pas : vérifier cron et $LOG_FILE"
    else
      ok "$account : dernier instantané récent ($age_days jour(s))"
    fi
  fi
  if [[ -L "$space/latest" ]]; then
    ok "$account : lien latest → $(readlink "$space/latest")"
  else
    info "$account : pas de lien latest (créé à la première copie réussie)"
  fi
  for entry in "$space"/*/; do
    [[ -d "$entry" ]] || continue
    mode="$(stat -c '%a' "$entry")"
    [[ "$mode" == "555" ]] || info "$account : $(basename "$entry") en mode $mode (attendu 555 en lecture seule)"
  done
done

# --------------------------------------------------------------- 6. rétention
section "6. Politique et rétention"
if [[ -f "$POLICY_FILE" ]]; then
  perms="$(stat -c '%a' "$POLICY_FILE")"
  [[ "$perms" == "600" ]] && ok "$POLICY_FILE (mode 600)" || info "$POLICY_FILE en mode $perms (attendu 600)"
  policy="$(python3 - "$POLICY_FILE" <<'POLICY_READER' 2>/dev/null
import json, sys
try:
    with open(sys.argv[1]) as handle:
        data = json.load(handle)
except Exception:
    raise SystemExit(0)
if not isinstance(data, dict):
    raise SystemExit(0)
print("enabled " + str(data.get("enabled", "absent")).lower())
print("retention " + str(data.get("backup_retention_days", "absent")))
POLICY_READER
)"
  if [[ -z "$policy" ]]; then
    ko "politique illisible (JSON invalide) : $POLICY_FILE" \
       "valider avec : python3 -m json.tool $POLICY_FILE"
  else
    while read -r key value; do
      case "$key:$value" in
        enabled:true)  ok "provisionnement système activé (enabled: true)" ;;
        enabled:false) info "provisionnement système désactivé (enabled: false) : la lecture des espaces reste permise, la création non" ;;
        enabled:*)     info "enabled: $value (valeur inattendue, attendu true ou false)" ;;
        retention:absent) info "clé backup_retention_days absente : le paquet applique 180 jours par défaut" ;;
        retention:180) ok "rétention lue : 180 jours" ;;
        retention:*)   ko "rétention lue : $value jours, attendu 180" \
                          "corriger backup_retention_days dans $POLICY_FILE" ;;
      esac
    done <<<"$policy"
  fi
else
  info "$POLICY_FILE absent : la rétention retombe sur la valeur du paquet (180)"
fi

# -------------------------------------------------- 7. application déployée
section "7. Application déployée"
have "$APP_ROOT/back/app/Controllers/BackupController.php" "" "déployer : ./deploy.sh depuis la checkout"
view="$APP_ROOT/back/app/Views/pages/dashboard.php"
if [[ -f "$view" ]]; then
  grep -q 'id="sauvegardes"' "$view" && ok "section « Mes sauvegardes » présente dans la vue" \
    || ko "section « Mes sauvegardes » absente de la vue" "déployer la version courante : ./deploy.sh"
  grep -q 'backups-list' "$view" && ok "conteneur #backups-list présent" || ko "#backups-list absent" "./deploy.sh"
else
  ko "vue du tableau de bord introuvable : $view" "./deploy.sh"
fi
js="$APP_ROOT/front/assets/js/pages/dashboard/backups.js"
if [[ -f "$js" ]]; then
  ok "JS déployé : $js"
  version="$(grep -ro 'backups\.js?v=[^"'"'"']*' "$view" 2>/dev/null | head -1)"
  [[ -n "$version" ]] && info "version d'asset : $version" || info "aucun paramètre de version sur backups.js (cache navigateur possible)"
else
  ko "JS des sauvegardes absent : $js" "./deploy.sh"
fi

# ------------------------------------------------------------------ 8. API
section "8. API et rendu effectif"
if command -v curl >/dev/null 2>&1; then
  code_offers="$(curl -sk -o /dev/null -w '%{http_code}' --max-time 10 "$SITE_URL/api/offers" 2>/dev/null)"
  code_offers="${code_offers:-000}"
  check "GET $SITE_URL/api/offers" "200" "$code_offers" "l'application ne répond pas : vhost, PHP ou base"
  code_anon="$(curl -sk -o /dev/null -w '%{http_code}' --max-time 10 "$SITE_URL/api/backups" 2>/dev/null)"
  code_anon="${code_anon:-000}"
  if [[ "$code_anon" == "401" || "$code_anon" == "403" ]]; then
    ok "GET /api/backups sans session : $code_anon (protection attendue)"
  else
    ko "GET /api/backups sans session : $code_anon, attendu 401 ou 403" "la route doit exiger une session"
  fi
  if [[ -n "$COOKIE" ]]; then
    body="$(curl -sk --max-time 10 -H "Cookie: $COOKIE" "$SITE_URL/api/backups" 2>/dev/null)"
    mode="$(printf '%s' "$body" | python3 -c 'import json,sys; print(json.load(sys.stdin).get("mode",""))' 2>/dev/null)"
    check "mode renvoyé par l'API avec session" "system" "${mode:-illisible}" "ajouter SetEnv SAE_PROVISIONING_MODE system"
    printf '%s' "$body" | python3 - <<'PY'
import json, sys
try:
    payload = json.load(sys.stdin)
except Exception:
    print("  [KO]   réponse de /api/backups non JSON"); raise SystemExit(0)
spaces = payload.get("spaces") or []
print(f"  [INFO] {len(spaces)} espace(s) renvoyé(s), port {payload.get('port')}, lecture seule {payload.get('read_only')}")
for space in spaces:
    snapshots = space.get("snapshots") or []
    print(f"  [INFO] {space.get('service_name')} : compte {space.get('account')}, présent {space.get('present')}, "
          f"rétention {space.get('retention_days')}, {len(snapshots)} instantané(s)")
    for entry in snapshots[:3]:
        print(f"         {entry.get('date')} — {entry.get('files')} fichier(s), {entry.get('bytes')} octets, complet {entry.get('complete')}")
    extra = set().union(*(set(entry) for entry in snapshots)) - {"date", "files", "bytes", "complete"} if snapshots else set()
    print(f"  [KO]   un instantané expose des champs inattendus : {sorted(extra)}" if extra
          else "  [OK]   aucun nom de fichier ni chemin dans la réponse")
PY
  else
    info "pas de cookie fourni : exporter SAE_AUDIT_COOKIE=\"PHPSESSID=…\" pour contrôler la réponse réelle"
  fi
else
  ko "curl absent" "apt install curl"
fi

# ------------------------------------------------------------------ bilan
section "BILAN"
printf '  %d contrôle(s) OK, %d écart(s), %d information(s)\n' "$OK" "$KO" "$INFO"
if (( ${#HINTS[@]} > 0 )); then
  printf '\nÉcarts et remèdes :\n'
  printf '  - %s\n' "${HINTS[@]}" | awk '!seen[$0]++'
fi
if (( KO > 0 )); then
  printf '\nRésultat : %d écart(s) à corriger avant de conclure quoi que ce soit.\n' "$KO"
  exit 1
fi
printf '\nRésultat : aucune anomalie constatée. Les preuves d interface restent à produire (protocole T1–T10).\n'
exit 0
