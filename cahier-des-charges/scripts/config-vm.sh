#!/usr/bin/env bash
#
# config-vm.sh — Configure une VM (client|server) fraîchement installée
# par install-vm.sh, via SSH. Idempotent (peut être relancé).
#
# Prérequis (machine hôte) : sshpass  (apt install sshpass)
# Identifiants (définis dans preseed.cfg) : utilisateur 'sae' / mot de passe 'sae2026'
#
# Usage :
#   ./config-vm.sh server     # configure le serveur (LAMP + DNS + Mail + Backup)
#   ./config-vm.sh client     # configure le poste client (XFCE + Thunderbird + FileZilla)
#   ./config-vm.sh all        # les deux
#
set -euo pipefail

USER="sae"; PASS="sae2026"; HOST="127.0.0.1"
declare -A PORT=( [server]=2222 [client]=2232 )

log() { printf '\033[1;32m[config]\033[0m %s\n' "$*"; }
die() { printf '\033[1;31m[erreur]\033[0m %s\n' "$*" >&2; exit 1; }

command -v sshpass >/dev/null 2>&1 || die "sshpass requis (apt install sshpass)."

wait_ssh() {
  local port="$1"
  log "Attente de SSH sur $HOST:$port…"
  for _ in $(seq 1 60); do
    if sshpass -p "$PASS" ssh -o StrictHostKeyChecking=no -o ConnectTimeout=3 \
        "$USER@$HOST" -p "$port" true 2>/dev/null; then
      return 0
    fi
    sleep 3
  done
  die "SSH indisponible après 3 min — vérifiez que la VM '$port' est démarrée."
}

# ---------------------------------------------------------------------------
config_server() {
  local port="${PORT[server]}"
  wait_ssh "$port"
  log "Configuration du SERVEUR (LAMP + DNS + Mail + Backup)…"
  sshpass -p "$PASS" ssh -o StrictHostKeyChecking=no "$USER@$HOST" -p "$port" 'sudo bash -s' <<'EOF'
set -e
export DEBIAN_FRONTEND=noninteractive
apt-get update -y
apt-get install -y \
  apache2 php libapache2-mod-php php-mysql php-pgsql php-cli php-gd php-mbstring php-xml php-curl \
  mariadb-server bind9 postfix dovecot-core dovecot-imapd dovecot-pop3d \
  mailutils rsync openssl sudo git unzip quota
systemctl enable --now apache2 mariadb bind9 postfix dovecot

# Structure de l'application MVC (à remplir par le projet)
mkdir -p /var/www/sae/{public,app,config,logs,backup}
chown -R www-data:www-data /var/www/sae

# VirtualHost Apache
cat > /etc/apache2/sites-available/sae.conf <<'VH'
<VirtualHost *:80>
    ServerName webclient.fr
    DocumentRoot /var/www/sae/public
    <Directory /var/www/sae/public>
        AllowOverride All
        Require all granted
    </Directory>
    ErrorLog ${APACHE_LOG_DIR}/sae_error.log
    CustomLog ${APACHE_LOG_DIR}/sae_access.log combined
</VirtualHost>
VH
a2ensite sae.conf; a2dissite 000-default.conf; a2enmod rewrite; systemctl reload apache2

# Base de données applicative
mysql -e "CREATE DATABASE IF NOT EXISTS sae CHARACTER SET utf8mb4;"
mysql -e "CREATE USER IF NOT EXISTS 'sae'@'localhost' IDENTIFIED BY 'sae2026';"
mysql -e "GRANT ALL PRIVILEGES ON sae.* TO 'sae'@'localhost'; FLUSH PRIVILEGES;"

# DNS interne (BIND9) — zone webclient.fr
cat > /etc/bind/named.conf.local <<'ZONE'
zone "webclient.fr" {
    type master;
    file "/etc/bind/db.webclient.fr";
};
ZONE
cat > /etc/bind/db.webclient.fr <<'DB'
$TTL 86400
@   IN  SOA ns.webclient.fr. admin.webclient.fr. ( 1 3600 600 604800 86400 )
@   IN  NS  ns.webclient.fr.
@   IN  A   192.168.56.10
ns  IN  A   192.168.56.10
DB
systemctl reload bind9

# Sauvegarde quotidienne (rsync, rétention 6 mois gérée par l'application)
mkdir -p /var/backups/sae
( crontab -l 2>/dev/null | grep -v sae_backup; \
  echo "0 3 * * * rsync -a --delete /var/www/sae/ /var/backups/sae/daily/" ) | crontab -

echo "[config] Serveur prêt : Apache+PHP, MariaDB, BIND9, Postfix/Dovecot, rsync."
EOF
}

# ---------------------------------------------------------------------------
config_client() {
  local port="${PORT[client]}"
  wait_ssh "$port"
  log "Configuration du CLIENT (poste de travail)…"
  sshpass -p "$PASS" ssh -o StrictHostKeyChecking=no "$USER@$HOST" -p "$port" 'sudo bash -s' <<'EOF'
set -e
export DEBIAN_FRONTEND=noninteractive
apt-get update -y
apt-get install -y xfce4 xfce4-goodies firefox-esr thunderbird filezilla openssh-client
systemctl set-default graphical.target
echo "[config] Client prêt : environnement XFCE, Thunderbird, FileZilla, SSH."
EOF
}

# ---------------------------------------------------------------------------
main() {
  local targets=("$@")
  [[ ${#targets[@]} -eq 0 ]] && targets=(server client)
  for t in "${targets[@]}"; do
    case "$t" in
      server) config_server ;;
      client) config_client ;;
      all)    config_server; config_client ;;
      *) die "Cible inconnue : $t (attendu: server|client|all)" ;;
    esac
  done
  log "Configuration terminée."
}

main "$@"
