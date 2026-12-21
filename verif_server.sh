#!/usr/bin/env bash
# Vérification non destructive de la VM serveur DataMining (SAE S3.01).
# Usage: sudo bash verif_server.sh [URL_API]
# Exemples: sudo bash verif_server.sh
#           sudo bash verif_server.sh http://127.0.0.1/api/offers
# Variables: SAE_BACK_DIR, SAE_FRONT_DIR, SAE_API_URL
set -uo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
SERVER_ROOT="${SAE_SERVER_ROOT:-/var/www/sae}"
if [[ -n "${SAE_BACK_DIR:-}" ]]; then
  BACK_DIR="$SAE_BACK_DIR"
elif [[ -d "$SERVER_ROOT/back" ]]; then
  BACK_DIR="$SERVER_ROOT/back"
else
  BACK_DIR="$SCRIPT_DIR/projet/back"
fi
FRONT_DIR="${SAE_FRONT_DIR:-$SERVER_ROOT/front}"
API_URL="${1:-${SAE_API_URL:-http://127.0.0.1/api/offers}}"
DB_NAME="${DB_NAME:-datamining}"

PASS=0
WARN=0
FAIL=0

ok()   { printf '[OK]      %s\n' "$*"; PASS=$((PASS + 1)); }
warn() { printf '[ATTENTION] %s\n' "$*"; WARN=$((WARN + 1)); }
fail() { printf '[ÉCHEC]   %s\n' "$*"; FAIL=$((FAIL + 1)); }
section() { printf '\n\033[1;36m== %s ==\033[0m\n' "$*"; }

has_cmd() { command -v "$1" >/dev/null 2>&1; }
unit_state() { systemctl is-active "$1" >/dev/null 2>&1; }

printf 'Vérification non destructive du serveur DataMining\n'
printf 'Date : %s | Hôte : %s | Backend : %s\n' "$(date -Is 2>/dev/null || date)" "$(hostname 2>/dev/null || echo inconnu)" "$BACK_DIR"
printf 'URL API testée : %s\n' "$API_URL"

section 'Système et droits'
if [[ ${EUID:-$(id -u)} -eq 0 ]]; then
  ok 'Exécution en root (nécessaire pour lire les états des services et tester MariaDB locale).'
else
  warn 'Pas exécuté en root : certains contrôles système/BDD peuvent être incomplets. Relancer avec sudo.'
fi
if [[ -r /etc/os-release ]]; then
  . /etc/os-release
  printf 'Système détecté : %s\n' "${PRETTY_NAME:-inconnu}"
  if [[ "${ID:-}" == debian ]]; then
    ok 'Système Debian détecté.'
  else
    warn "Système différent de Debian : ${PRETTY_NAME:-inconnu}. Le profil de déploiement vise Debian."
  fi
else
  warn '/etc/os-release introuvable.'
fi

section 'Logiciels et versions attendus'
required_packages=(apache2 libapache2-mod-php php php-cli php-mysql mariadb-server mariadb-client bind9 postfix dovecot-core dovecot-imapd dovecot-pop3d rsync openssh-server ufw fail2ban chrony quota phpmyadmin)
for pkg in "${required_packages[@]}"; do
  if has_cmd dpkg-query && dpkg-query -W -f='${Status}' "$pkg" 2>/dev/null | grep -qx 'install ok installed'; then
    version="$(dpkg-query -W -f='${Version}' "$pkg" 2>/dev/null || echo '?')"
    ok "$pkg installé (version $version)."
  else
    fail "Paquet requis absent ou non installé : $pkg"
  fi
done
if has_cmd php; then
  php_version="$(php -r 'echo PHP_VERSION;' 2>/dev/null || echo 0)"
  if php -r 'exit(version_compare(PHP_VERSION, "8.2.0", ">=") ? 0 : 1);' >/dev/null 2>&1; then
    ok "PHP $php_version (cible PHP >= 8.2)."
  else
    fail "PHP $php_version détecté ; le projet requiert PHP >= 8.2."
  fi
  modules="$(php -m 2>/dev/null | tr '[:upper:]' '[:lower:]')"
  for module in pdo pdo_mysql mbstring curl json xml zip intl; do
    if grep -qx "$module" <<< "$modules"; then ok "Extension PHP $module chargée."; else fail "Extension PHP manquante : $module"; fi
  done
else
  fail 'PHP CLI absent.'
fi

section 'Services systemd'
core_services=(ssh mariadb apache2)
for service in "${core_services[@]}"; do
  if unit_state "$service"; then ok "$service actif."; else fail "$service inactif ou en échec."; fi
  if systemctl is-enabled --quiet "$service" 2>/dev/null; then ok "$service activé au démarrage."; else fail "$service non activé au démarrage."; fi
done
for service in named postfix dovecot fail2ban chrony rsyslog; do
  if ! systemctl list-unit-files "${service}.service" --no-legend 2>/dev/null | grep -q "${service}\.service"; then
    warn "Unité $service absente (composant prévu par le cahier des charges)."
    continue
  fi
  if unit_state "$service"; then ok "$service actif."; else warn "$service installé mais pas actif (à vérifier selon le périmètre réellement utilisé)."; fi
  if systemctl is-enabled --quiet "$service" 2>/dev/null; then ok "$service activé au démarrage."; else warn "$service non activé au démarrage."; fi
done
if systemctl is-active --quiet ufw 2>/dev/null; then
  ok 'UFW actif.'
else
  warn 'UFW inactif : vérifier la politique et les règles avant toute exposition réseau.'
fi

section 'Apache, PHP et TLS'
if has_cmd apache2ctl; then
  apache_test="$(apache2ctl configtest 2>&1)" && ok 'Configuration Apache valide (Syntax OK).' || fail "Configuration Apache invalide : $apache_test"
  for mod in rewrite headers ssl; do
    if apache2ctl -M 2>/dev/null | grep -q "${mod}_module"; then ok "Module Apache $mod actif."; else fail "Module Apache $mod non activé."; fi
  done
  if [[ -f /etc/apache2/sites-enabled/sae.conf ]]; then ok 'VirtualHost SAE activé.'; else fail '/etc/apache2/sites-enabled/sae.conf absent.'; fi
  if grep -q 'DocumentRoot /var/www/sae/front' /etc/apache2/sites-available/sae.conf 2>/dev/null; then ok 'DocumentRoot Apache pointe vers le front statique.'; else fail 'DocumentRoot SAE attendu non trouvé.'; fi
  if grep -q 'Alias /api /var/www/sae/back/public' /etc/apache2/sites-available/sae.conf 2>/dev/null; then ok 'Alias /api pointe vers le répertoire public du backend.'; else fail 'Alias /api attendu absent ou incorrect.'; fi
else
  fail 'apache2ctl absent.'
fi
if [[ -f /etc/ssl/certs/ssl-cert-snakeoil.pem && -f /etc/ssl/private/ssl-cert-snakeoil.key ]]; then
  printf '[INFO]    Certificat HTTPS auto-signé (snakeoil) : accepté pour cette SAE scolaire, destinée à un usage privé et non à une exposition publique.\n'
else
  warn 'Certificat SSL Apache attendu non détecté.'
fi

section 'Architecture applicative MVC, sans framework'
required_files=(
  "$BACK_DIR/public/index.php" "$BACK_DIR/public/.htaccess" "$BACK_DIR/config/config.php"
  "$BACK_DIR/config/database.sql" "$BACK_DIR/app/Core/Router.php" "$BACK_DIR/app/Core/Request.php"
  "$BACK_DIR/app/Core/Response.php" "$BACK_DIR/app/Core/Database.php" "$BACK_DIR/app/Core/Controller.php"
  "$BACK_DIR/app/Core/Model.php" "$BACK_DIR/app/Core/View.php"
  "$BACK_DIR/app/Controllers/OfferController.php" "$BACK_DIR/app/Models/Offre.php"
  "$BACK_DIR/app/Services/Provisionner.php"
)
for path in "${required_files[@]}"; do
  if [[ -f "$path" ]]; then ok "Élément MVC présent : ${path#"$BACK_DIR"/}."; else fail "Élément MVC absent : $path"; fi
done
for dir in Core Controllers Models Services; do
  if [[ -d "$BACK_DIR/app/$dir" ]]; then ok "Couche app/$dir présente."; else fail "Couche MVC app/$dir absente."; fi
done
if grep -q "new Router" "$BACK_DIR/public/index.php" 2>/dev/null && grep -q "dispatch" "$BACK_DIR/public/index.php" 2>/dev/null; then
  ok 'Point d’entrée public délègue les routes au routeur maison.'
else
  fail 'Le point d’entrée ne semble pas initialiser/dispatcher le routeur MVC.'
fi
if [[ -f "$BACK_DIR/config/config.php" ]] && grep -q 'spl_autoload_register' "$BACK_DIR/config/config.php"; then
  ok 'Autoload PHP maison présent dans la configuration.'
else
  fail 'Autoload maison attendu absent.'
fi
# Vérifie les dépendances de frameworks connus dans les manifestes PHP, pas les textes de documentation.
framework_found=0
while IFS= read -r manifest; do
  if grep -Eiq '"(laravel/framework|symfony/[^" ]+|cakephp/cakephp|codeigniter4/framework|slim/slim|yiisoft/yii2|laminas/[^" ]+)"' "$manifest"; then
    fail "Dépendance de framework détectée dans $manifest. Le sujet impose zéro framework."
    framework_found=1
  fi
done < <(find "$BACK_DIR" -maxdepth 3 -type f \( -name composer.json -o -name composer.lock \) -print 2>/dev/null)
if (( framework_found == 0 )); then ok 'Aucun framework PHP interdit trouvé dans les manifestes Composer du backend.'; fi
if has_cmd php && [[ -d "$BACK_DIR" ]]; then
  lint_failed=0
  while IFS= read -r -d '' php_file; do
    if ! php -l "$php_file" >/dev/null 2>&1; then fail "Erreur de syntaxe PHP : $php_file"; lint_failed=1; fi
  done < <(find "$BACK_DIR" -type f -name '*.php' -print0 2>/dev/null)
  if (( lint_failed == 0 )); then ok 'Tous les fichiers PHP déployés passent php -l.'; fi
fi

section 'Front, API et permissions'
if [[ -d "$FRONT_DIR" && -f "$FRONT_DIR/index.html" ]]; then
  if grep -Eqi 'Déployez les dossiers|pile serveur SAE S3.01 est prête' "$FRONT_DIR/index.html"; then
    warn 'Le front contient encore la page placeholder de préparation : déployer projet/front.'
  else
    ok 'Front déployé dans /var/www/sae/front.'
  fi
else
  fail "Front absent : $FRONT_DIR"
fi
if [[ -d "$BACK_DIR/public" ]]; then ok 'Répertoire public du backend présent.'; else fail "Répertoire public absent : $BACK_DIR/public"; fi
if [[ -L "$BACK_DIR/storage" ]]; then
  if [[ "$(readlink -f "$BACK_DIR/storage" 2>/dev/null)" == "$(readlink -f "$SERVER_ROOT/storage" 2>/dev/null)" ]]; then ok 'Lien backend/storage vers le stockage centralisé valide.'; else warn 'Le lien back/storage existe mais sa cible est inattendue.'; fi
else
  warn 'Lien symbolique back/storage non trouvé (nécessaire au stockage des factures selon la configuration SAE).'
fi
if [[ -d "$SERVER_ROOT/storage/invoices" && -w "$SERVER_ROOT/storage/invoices" ]]; then ok 'Répertoire de stockage des factures accessible en écriture.'; else warn 'Répertoire storage/invoices absent ou non inscriptible.'; fi

check_http_api() {
  local url="$1" label="$2" body code
  if ! has_cmd curl; then fail 'curl absent : impossible de tester HTTP.'; return; fi
  body="$(mktemp)"
  code="$(curl -k -sS --connect-timeout 4 --max-time 12 -o "$body" -w '%{http_code}' "$url" 2>/dev/null || true)"
  if [[ "$code" != 200 ]]; then
    fail "$label : HTTP ${code:-aucune réponse} pour $url."
    rm -f "$body"
    return
  fi
  if has_cmd php && php -r '$j=json_decode(file_get_contents($argv[1]), true); exit(is_array($j) && isset($j["offers"]) && is_array($j["offers"]) && count($j["offers"]) > 0 ? 0 : 1);' "$body" >/dev/null 2>&1; then
    n="$(php -r '$j=json_decode(file_get_contents($argv[1]), true); echo count($j["offers"]);' "$body" 2>/dev/null)"
    ok "$label : HTTP 200, JSON valide, ${n:-0} offres retournées."
  else
    fail "$label : HTTP 200 mais JSON offres invalide/vide."
  fi
  rm -f "$body"
}
check_http_api "$API_URL" 'API HTTP'
if [[ "$API_URL" == http://* ]]; then
  https_url="https://${API_URL#http://}"
  check_http_api "$https_url" 'API HTTPS (validation certificat ignorée pour test local)'
fi

section 'MariaDB et schéma'
if has_cmd mariadb; then
  if mariadb -uroot -Nse "SELECT 1" >/dev/null 2>&1; then
    ok 'Connexion locale MariaDB root par socket.'
    if mariadb -uroot -Nse "SELECT COUNT(*) FROM information_schema.tables WHERE table_schema='${DB_NAME}'" >/tmp/verif_server_table_count.$$ 2>/dev/null; then
      table_count="$(cat /tmp/verif_server_table_count.$$ 2>/dev/null || echo 0)"
      rm -f /tmp/verif_server_table_count.$$
      if [[ "$table_count" =~ ^[0-9]+$ ]] && (( table_count >= 8 )); then ok "Schéma $DB_NAME présent ($table_count tables, 8 attendues)."; else fail "Schéma $DB_NAME incomplet : ${table_count:-0} tables, 8 attendues."; fi
    else
      fail "Base $DB_NAME absente ou inaccessible."
    fi
    if mariadb -uroot -Nse "SELECT COUNT(*) FROM ${DB_NAME}.offres WHERE actif=1" >/tmp/verif_server_offers.$$ 2>/dev/null; then
      offer_count="$(cat /tmp/verif_server_offers.$$ 2>/dev/null || echo 0)"
      rm -f /tmp/verif_server_offers.$$
      if [[ "$offer_count" =~ ^[0-9]+$ ]] && (( offer_count > 0 )); then ok "Catalogue DB contient $offer_count offres actives."; else fail 'Aucune offre active en base.'; fi
    else
      fail "Table ${DB_NAME}.offres absente ou inaccessible."
    fi
  else
    warn 'Connexion root locale MariaDB indisponible : contrôle du schéma par SQL ignoré (l’API peut toutefois fonctionner).'
  fi
else
  fail 'Client mariadb absent.'
fi

section 'DNS, messagerie, sauvegardes et accès'
if has_cmd named-checkconf; then named-checkconf >/dev/null 2>&1 && ok 'Configuration BIND valide.' || fail 'named-checkconf signale une erreur.'; else fail 'named-checkconf absent.'; fi
if has_cmd named-checkzone && [[ -f /etc/bind/db.webclient.fr ]]; then named-checkzone webclient.fr /etc/bind/db.webclient.fr >/dev/null 2>&1 && ok 'Zone DNS webclient.fr valide.' || fail 'Zone DNS webclient.fr invalide.'; else warn 'Fichier de zone BIND webclient.fr absent.'; fi
if has_cmd postfix; then
  postfix check >/dev/null 2>&1 && ok 'Configuration Postfix valide.' || warn 'postfix check signale un problème.'
  mail_limit="$(postconf -h message_size_limit 2>/dev/null || true)"
  if [[ "$mail_limit" == 5242880 ]]; then ok 'Limite SMTP configurée à 5 Mo.'; else warn "Limite SMTP détectée : ${mail_limit:-inconnue} octets (5 242 880 attendus)."; fi
else
  fail 'Binaire Postfix absent.'
fi
if has_cmd doveconf; then
  doveconf -n >/dev/null 2>&1 && ok 'Configuration Dovecot valide.' || fail 'Configuration Dovecot invalide.'
  if grep -Eq 'quota_rule[[:space:]]*=[[:space:]]*\*:storage=1G' /etc/dovecot/conf.d/99-sae-server.conf 2>/dev/null; then ok 'Quota Dovecot de 1 Go par boîte configuré.'; else warn 'Règle Dovecot de quota 1 Go non trouvée.'; fi
else
  fail 'doveconf absent.'
fi
if [[ -f /etc/apache2/conf-enabled/phpmyadmin.conf || -L /etc/apache2/conf-enabled/phpmyadmin.conf ]]; then ok 'Configuration Apache phpMyAdmin activée.'; else warn 'phpMyAdmin n’est pas activé dans Apache.'; fi
if [[ -x /usr/local/sbin/sae-enable-quotas.sh && -f /etc/systemd/system/sae-quota.service ]]; then
  ok 'Activation des quotas disque configurée par systemd.'
else
  warn 'Quotas disque Linux non configurés (souvent non applicables si / n’est pas ext4).'
fi
if [[ -x /usr/local/sbin/sae-backup.sh && -f /etc/cron.d/sae-backup ]]; then
  ok 'Script et cron de sauvegarde quotidienne présents.'
  grep -q -- '-mtime +180' /usr/local/sbin/sae-backup.sh && ok 'Rétention de sauvegarde 180 jours (6 mois) configurée.' || warn 'Durée de rétention de 180 jours non trouvée.'
else
  fail 'Script/cron de sauvegarde attendu absent.'
fi
if [[ -f /etc/ssh/sshd_config.d/99-sae-server.conf ]]; then
  grep -Eq '^PermitRootLogin[[:space:]]+no' /etc/ssh/sshd_config.d/99-sae-server.conf && ok 'SSH interdit la connexion directe root.' || fail 'PermitRootLogin no absent.'
  grep -Eq '^AllowTcpForwarding[[:space:]]+yes' /etc/ssh/sshd_config.d/99-sae-server.conf && ok 'Tunnel SSH autorisé (AllowTcpForwarding yes).' || warn 'AllowTcpForwarding yes absent.'
else
  fail 'Configuration SSH 99-sae-server.conf absente.'
fi
if [[ -f /etc/fail2ban/jail.d/sae-ssh.local ]]; then ok 'Jail Fail2ban SSH présente.'; else warn 'Jail Fail2ban SSH absente.'; fi
if [[ -x /usr/local/sbin/sae-init-db.sh && -f /etc/systemd/system/sae-init-db.service ]]; then ok 'Initialisation MariaDB au démarrage configurée.'; else fail 'Service sae-init-db attendu absent.'; fi

printf '\n\033[1mRésumé : %d OK, %d attention(s), %d échec(s).\033[0m\n' "$PASS" "$WARN" "$FAIL"
if (( FAIL > 0 )); then
  printf 'Bilan : serveur incomplet ou non conforme sur les contrôles bloquants.\n'
  exit 1
fi
if (( WARN > 0 )); then
  printf 'Bilan : contrôles bloquants réussis, mais points à vérifier avant de déclarer le serveur totalement conforme.\n'
else
  printf 'Bilan : tous les contrôles automatisés ont réussi.\n'
fi
