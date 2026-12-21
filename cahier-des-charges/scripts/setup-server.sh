#!/usr/bin/env bash
# =============================================================================
# setup-server.sh — Configuration post-installation de sae-server
#
# Ce script est copié dans l'ISO par install-vm.sh puis exécuté par le late_command
# du preseed serveur. Il installe et configure la pile DataMining, puis active les
# services pour le premier démarrage de la VM.
#
# Le script est idempotent et peut être relancé manuellement :
#   sudo bash setup-server.sh
#   sudo bash setup-server.sh --restart  # réécrit les configurations serveur
#
# Variables facultatives :
#   SAE_DB_SCHEMA   chemin du schéma database.sql à installer
#                   (défaut : /usr/local/share/sae/database.sql)
#   SAE_SETUP_FORCE=1 pour réappliquer toutes les sections malgré les vérifications
# =============================================================================

set -euo pipefail

export DEBIAN_FRONTEND=noninteractive
export APT_LISTCHANGES_FRONTEND=none

if [[ "${EUID}" -ne 0 ]]; then
  printf "[ERREUR] Ce script doit être exécuté en root.\n" >&2
  exit 1
fi

if [[ $# -gt 1 || ( $# -eq 1 && "$1" != --restart ) ]]; then
  printf 'Usage : sudo bash %s [--restart]\n' "$0" >&2
  exit 2
fi
if [[ "${1:-}" == --restart ]]; then
  export SAE_SETUP_FORCE=1
  shift
fi

LOG_FILE="/var/log/sae-server-setup.log"
mkdir -p /var/log
exec > >(tee -a "$LOG_FILE") 2>&1

trap 'printf "[ERREUR] Échec du setup serveur à la ligne %s\n" "$LINENO" >&2' ERR

log() {
  printf '\n[sae-server] %s\n' "$*"
}

STATE_DIR="/var/lib/sae-server-setup"
SETUP_VERSION="2026-12-07.2"
FORCE_SETUP="${SAE_SETUP_FORCE:-0}"
if [[ "$FORCE_SETUP" == "1" ]]; then
  log 'Mode forcé : toutes les sections de configuration serveur seront réappliquées; les réglages manuels peuvent être écrasés.'
fi
mkdir -p "$STATE_DIR"

# Invalide les anciens marqueurs lorsque la logique de setup évolue.
if [[ ! -f "$STATE_DIR/.version" ]] || [[ "$(cat "$STATE_DIR/.version" 2>/dev/null)" != "$SETUP_VERSION" ]]; then
  rm -f "$STATE_DIR"/*
  printf '%s\n' "$SETUP_VERSION" > "$STATE_DIR/.version"
fi

mark_done() {
  touch "$STATE_DIR/$1"
}

# Vérifie les marqueurs et, pour les installations partielles déjà présentes,
# reconnaît les configurations terminées à partir de leurs fichiers.
section_done() {
  local section="$1"
  [[ "$FORCE_SETUP" == "1" ]] && return 1
  [[ -f "$STATE_DIR/$section" ]] && return 0

  case "$section" in
    network)
      [[ "$(cat /etc/hostname 2>/dev/null)" == "sae-server" ]] \
        && grep -q '192\.168\.56\.10' /etc/network/interfaces 2>/dev/null
      ;;
    ssh)
      [[ -f /etc/ssh/sshd_config.d/99-sae-server.conf ]] && sshd -t >/dev/null 2>&1
      ;;
    apache)
      [[ -f /etc/apache2/sites-available/sae.conf ]] \
        && [[ -f /etc/apache2/conf-available/sae-security.conf ]] \
        && apache2ctl configtest >/dev/null 2>&1
      ;;
    mariadb)
      [[ -f /etc/mysql/mariadb.conf.d/99-sae-server.cnf ]] \
        && [[ -f /usr/local/sbin/sae-init-db.sh ]] \
        && grep -q 'CLIENT_COUNT' /usr/local/sbin/sae-init-db.sh \
        && [[ -f /usr/local/share/sae/database.sql ]] \
        && ! grep -q 'password_hash(' /usr/local/share/sae/database.sql \
        && [[ -f /etc/systemd/system/sae-init-db.service ]]
      ;;
    bind)
      [[ -f /etc/bind/named.conf.local ]] \
        && [[ -f /etc/bind/db.webclient.fr ]] \
        && named-checkconf >/dev/null 2>&1 \
        && named-checkzone webclient.fr /etc/bind/db.webclient.fr >/dev/null 2>&1
      ;;
    postfix)
      [[ -f /etc/postfix/main.cf ]] \
        && [[ -f /etc/postfix/master.cf ]] \
        && [[ "$(postconf -h myhostname 2>/dev/null)" == "webclient.fr" ]] \
        && [[ "$(postconf -h smtpd_tls_cert_file 2>/dev/null)" == "/etc/ssl/certs/ssl-cert-snakeoil.pem" ]] \
        && [[ "$(postconf -h smtpd_tls_key_file 2>/dev/null)" == "/etc/ssl/private/ssl-cert-snakeoil.key" ]] \
        && [[ -r /etc/ssl/certs/ssl-cert-snakeoil.pem && -r /etc/ssl/private/ssl-cert-snakeoil.key ]] \
        && postconf -h mynetworks 2>/dev/null | grep -q '100\.64\.0\.0/10' \
        && postfix check >/dev/null 2>&1
      ;;
    dovecot)
      [[ -f /etc/dovecot/conf.d/99-sae-server.conf ]] && doveconf -n >/dev/null 2>&1
      ;;
    quotas)
      [[ -f /etc/systemd/system/sae-quota.service ]] \
        || ! findmnt -n -o FSTYPE / | grep -qx ext4
      ;;
    backups)
      [[ -f /usr/local/sbin/sae-backup.sh ]] \
        && [[ -f /etc/cron.d/sae-backup ]] \
        && [[ -f /etc/logrotate.d/sae ]]
      ;;
    ufw)
      # Les règles sont déjà écrites dans /etc/ufw même si le pare-feu est inactif.
      grep -Rqs '100\.64\.0\.0/10' /etc/ufw
      ;;
    security)
      [[ -f /etc/fail2ban/jail.d/sae-ssh.local ]] \
        && [[ -f /etc/apt/apt.conf.d/20auto-upgrades ]]
      ;;
    *) return 1 ;;
  esac

  if [[ $? -eq 0 ]]; then
    mark_done "$section"
    return 0
  fi
  return 1
}

log "Début de la configuration de sae-server"

# -----------------------------------------------------------------------------
# 1. Paquets de secours
# -----------------------------------------------------------------------------
# Le preseed installe déjà les paquets. Cette liste garantit la cohérence si le
# script est relancé sur une machine partiellement configurée.
# L'ISO d'installation n'a pas de fichier Release : les dépôts cdrom ajoutés par
# d-i font échouer apt-get update. Seuls les dépôts réseau restent utilisés.
while IFS= read -r -d '' source_file; do
  sed -i -E 's/^([[:space:]]*deb(-src)?[[:space:]]+cdrom:)/# SAE CD-ROM désactivé : \1/' "$source_file"
done < <(find /etc/apt -maxdepth 2 -type f \( -name '*.list' -o -name '*.sources' \) -print0)

PACKAGES=(
  openssh-server sudo curl wget gnupg ca-certificates
  ifupdown iproute2 net-tools dnsutils bind9-utils
  apache2 libapache2-mod-php php php-cli php-mysql php-pgsql
  php-gd php-mbstring php-xml php-curl php-zip php-intl
  mariadb-server mariadb-client phpmyadmin
  bind9 postfix dovecot-core dovecot-imapd dovecot-pop3d
  mailutils rsync quota ssl-cert
  git unzip composer chrony ufw fail2ban unattended-upgrades python3-systemd
  rsyslog procps htop vim-tiny
)

MISSING_PACKAGES=()
for package in "${PACKAGES[@]}"; do
  if [[ "$(dpkg-query -W -f='${Status}' "$package" 2>/dev/null || true)" != "install ok installed" ]]; then
    MISSING_PACKAGES+=("$package")
  fi
done

if [[ ${#MISSING_PACKAGES[@]} -gt 0 ]]; then
  log "Installation des paquets manquants : ${MISSING_PACKAGES[*]}"
  apt-get update -y
  apt-get install -y "${MISSING_PACKAGES[@]}"
else
  log "Tous les paquets requis sont déjà installés — aucune réinstallation."
fi

# Le schéma doit être synchronisé même si la section MariaDB est déjà terminée :
# une correction SQL ne modifie pas nécessairement le script d'initialisation.
if [[ -n "${SAE_DB_SCHEMA:-}" && -f "$SAE_DB_SCHEMA" ]]; then
  install -d -m 0755 /usr/local/share/sae
  if ! cmp -s "$SAE_DB_SCHEMA" /usr/local/share/sae/database.sql; then
    install -m 0640 "$SAE_DB_SCHEMA" /usr/local/share/sae/database.sql
    log "Schéma MariaDB mis à jour depuis $SAE_DB_SCHEMA."
  else
    log "Schéma MariaDB déjà à jour."
  fi
fi

# -----------------------------------------------------------------------------
# 2. Nom d'hôte et réseau host-only
# -----------------------------------------------------------------------------
if ! section_done network; then
log "Configuration du nom d'hôte et du réseau"

printf 'sae-server\n' > /etc/hostname

DEFAULT_IF="$(ip -4 route show default 2>/dev/null | awk '{for (i=1; i<=NF; i++) if ($i == "dev") {print $(i+1); exit}}' || true)"
HOSTONLY_IF=""

for iface in /sys/class/net/*; do
  name="$(basename "$iface")"
  [[ "$name" == "lo" ]] && continue
  [[ "$name" == "$DEFAULT_IF" ]] && continue
  HOSTONLY_IF="$name"
  break
done

cat > /etc/hosts <<'EOF'
127.0.0.1       localhost
127.0.1.1       sae-server.webclient.fr sae-server
192.168.56.10   sae-server webclient.fr ns.webclient.fr mail.webclient.fr
::1             localhost ip6-localhost ip6-loopback
ff02::1         ip6-allnodes
ff02::2         ip6-allrouters
EOF

{
  printf 'auto lo\n'
  printf 'iface lo inet loopback\n\n'

  if [[ -n "$DEFAULT_IF" ]]; then
    printf 'auto %s\n' "$DEFAULT_IF"
    printf 'iface %s inet dhcp\n\n' "$DEFAULT_IF"
  fi

  if [[ -n "$HOSTONLY_IF" ]]; then
    printf 'auto %s\n' "$HOSTONLY_IF"
    printf 'iface %s inet static\n' "$HOSTONLY_IF"
    printf '    address 192.168.56.10\n'
    printf '    netmask 255.255.255.0\n'
  else
    log "Aucune seconde interface détectée : IP host-only non configurée automatiquement."
  fi
} > /etc/network/interfaces

mkdir -p /etc/network/interfaces.d
systemctl enable networking
mark_done network
else
  log "Nom d'hôte et réseau déjà configurés — ignorés."
fi

# -----------------------------------------------------------------------------
# 3. SSH / SFTP
# -----------------------------------------------------------------------------
if ! section_done ssh; then
log "Configuration de SSH"

mkdir -p /etc/ssh/sshd_config.d
cat > /etc/ssh/sshd_config.d/99-sae-server.conf <<'EOF'
PasswordAuthentication yes
PubkeyAuthentication yes
PermitRootLogin no
X11Forwarding no
AllowTcpForwarding yes
EOF

install -d -m 0755 /run/sshd
sshd -t
systemctl enable ssh
mark_done ssh
else
  log "SSH déjà configuré — ignoré."
fi

# -----------------------------------------------------------------------------
# 4. Apache / PHP / phpMyAdmin
# -----------------------------------------------------------------------------
if ! section_done apache; then
log "Configuration d'Apache, PHP et phpMyAdmin"

a2enmod rewrite headers ssl >/dev/null

mkdir -p \
  /var/www/sae/front/client \
  /var/www/sae/back/public \
  /var/www/sae/storage/invoices \
  /var/log/sae

# Le code source du projet est déployé ensuite par SFTP ou rsync. Cette page
# évite de confondre une pile correctement installée avec une application absente.
if [[ ! -f /var/www/sae/front/index.html ]]; then
  cat > /var/www/sae/front/index.html <<'EOF'
<!doctype html>
<html lang="fr">
<head><meta charset="utf-8"><title>DataMining</title></head>
<body>
  <h1>DataMining</h1>
  <p>La pile serveur SAE S3.01 est prête. Déployez les dossiers <code>front/</code> et <code>back/</code> du projet.</p>
</body>
</html>
EOF
fi

# Le code du projet attend back/storage/invoices ; ce lien conserve ce chemin
# tout en centralisant les données dans /var/www/sae/storage.
if [[ ! -e /var/www/sae/back/storage && ! -L /var/www/sae/back/storage ]]; then
  ln -s ../storage /var/www/sae/back/storage
fi

cat > /etc/apache2/conf-available/sae-security.conf <<'EOF'
ServerTokens Prod
ServerSignature Off
TraceEnable Off
Header always set X-Content-Type-Options "nosniff"
Header always set X-Frame-Options "SAMEORIGIN"
Header always set Referrer-Policy "strict-origin-when-cross-origin"

<FilesMatch "^\.">
    Require all denied
</FilesMatch>
EOF
a2enconf sae-security >/dev/null

cat > /etc/apache2/sites-available/sae.conf <<'EOF'
<VirtualHost *:80>
    ServerName webclient.fr
    ServerAlias sae-server sae-server.webclient.fr 192.168.56.10

    DocumentRoot /var/www/sae/front

    <Directory /var/www/sae/front>
        Options -Indexes +FollowSymLinks
        AllowOverride All
        Require all granted
    </Directory>

    Alias /api /var/www/sae/back/public

    <Directory /var/www/sae/back/public>
        Options -Indexes +FollowSymLinks
        AllowOverride All
        Require all granted
    </Directory>

    ErrorLog ${APACHE_LOG_DIR}/sae_error.log
    CustomLog ${APACHE_LOG_DIR}/sae_access.log combined
</VirtualHost>

<VirtualHost *:443>
    ServerName webclient.fr
    ServerAlias sae-server sae-server.webclient.fr 192.168.56.10

    DocumentRoot /var/www/sae/front

    <Directory /var/www/sae/front>
        Options -Indexes +FollowSymLinks
        AllowOverride All
        Require all granted
    </Directory>

    Alias /api /var/www/sae/back/public

    <Directory /var/www/sae/back/public>
        Options -Indexes +FollowSymLinks
        AllowOverride All
        Require all granted
    </Directory>

    SSLEngine on
    SSLCertificateFile /etc/ssl/certs/ssl-cert-snakeoil.pem
    SSLCertificateKeyFile /etc/ssl/private/ssl-cert-snakeoil.key
    SSLProtocol all -SSLv3 -TLSv1 -TLSv1.1

    ErrorLog ${APACHE_LOG_DIR}/sae_error.log
    CustomLog ${APACHE_LOG_DIR}/sae_access.log combined
</VirtualHost>
EOF

a2dissite 000-default >/dev/null
a2ensite sae >/dev/null

if [[ -f /etc/phpmyadmin/apache.conf ]]; then
  ln -sfn /etc/phpmyadmin/apache.conf /etc/apache2/conf-available/phpmyadmin.conf
  a2enconf phpmyadmin >/dev/null
fi

apache2ctl configtest
systemctl enable apache2

# Le code n'est pas modifiable par le serveur web ; seul le stockage l'est.
chown -R root:root /var/www/sae
chown -R www-data:www-data /var/www/sae/storage /var/log/sae
find /var/www/sae -type d -exec chmod 0755 {} \;
find /var/www/sae -type f -exec chmod 0644 {} \;
chmod 0770 /var/www/sae/storage
chmod 0770 /var/www/sae/storage/invoices
mark_done apache
else
  log "Apache, PHP et phpMyAdmin déjà configurés — ignorés."
fi

# -----------------------------------------------------------------------------
# 5. MariaDB
# -----------------------------------------------------------------------------
if ! section_done mariadb; then
log "Configuration de MariaDB"

cat > /etc/mysql/mariadb.conf.d/99-sae-server.cnf <<'EOF'
[mysqld]
bind-address = 0.0.0.0
skip-name-resolve
local-infile = 0
character-set-server = utf8mb4
collation-server = utf8mb4_unicode_ci
EOF

systemctl enable mariadb

# La création de la base et des utilisateurs est effectuée au premier boot,
# une fois MariaDB démarré.
cat > /usr/local/sbin/sae-init-db.sh <<'EOF'
#!/usr/bin/env bash
set -euo pipefail

mysql -uroot <<'SQL'
CREATE DATABASE IF NOT EXISTS datamining
  CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

CREATE USER IF NOT EXISTS 'sae'@'localhost' IDENTIFIED BY 'sae2026';
ALTER USER 'sae'@'localhost' IDENTIFIED BY 'sae2026';
GRANT ALL PRIVILEGES ON datamining.* TO 'sae'@'localhost';

CREATE USER IF NOT EXISTS 'sae'@'127.0.0.1' IDENTIFIED BY 'sae2026';
ALTER USER 'sae'@'127.0.0.1' IDENTIFIED BY 'sae2026';
GRANT ALL PRIVILEGES ON datamining.* TO 'sae'@'127.0.0.1';

CREATE USER IF NOT EXISTS 'sae_client'@'192.168.56.%' IDENTIFIED BY 'sae2026';
ALTER USER 'sae_client'@'192.168.56.%' IDENTIFIED BY 'sae2026';
GRANT ALL PRIVILEGES ON datamining.* TO 'sae_client'@'192.168.56.%';

# Même compte pour les adresses Tailscale (100.64.0.0/10). UFW limite la source
# à cette plage ; le motif 100.% couvre tout l'espace d'adressage CGNAT.
CREATE USER IF NOT EXISTS 'sae_client'@'100.%' IDENTIFIED BY 'sae2026';
ALTER USER 'sae_client'@'100.%' IDENTIFIED BY 'sae2026';
GRANT ALL PRIVILEGES ON datamining.* TO 'sae_client'@'100.%';

DROP USER IF EXISTS ''@'localhost';
DROP USER IF EXISTS ''@'127.0.0.1';
DROP USER IF EXISTS ''@'sae-server';
DROP DATABASE IF EXISTS test;
FLUSH PRIVILEGES;
SQL

SCHEMA="/usr/local/share/sae/database.sql"
if [[ -f "$SCHEMA" ]]; then
  TABLE_COUNT="$(mysql -uroot -N -e "SELECT COUNT(*) FROM information_schema.tables WHERE table_schema='datamining';")"
  CLIENT_COUNT="$(mysql -uroot -N -e "SELECT COUNT(*) FROM datamining.clients;" 2>/dev/null || echo 0)"
  PAGE_COUNT="$(mysql -uroot -N -e "SELECT COUNT(*) FROM datamining.pages_recherche;" 2>/dev/null || echo 0)"
  # Une importation précédente peut avoir créé les tables avant d'échouer sur
  # les données de démonstration. On réimporte aussi si elles sont incomplètes.
  if [[ "$TABLE_COUNT" -eq 0 || "$CLIENT_COUNT" -eq 0 || "$PAGE_COUNT" -eq 0 ]]; then
    mysql -uroot < "$SCHEMA"
  fi
else
  printf '[sae-init-db] Schéma absent : importez /usr/local/share/sae/database.sql.\n' >&2
fi
EOF
chmod 0750 /usr/local/sbin/sae-init-db.sh

cat > /etc/systemd/system/sae-init-db.service <<'EOF'
[Unit]
Description=Initialisation de la base DataMining
After=mariadb.service
Before=apache2.service
Requires=mariadb.service

[Service]
Type=oneshot
ExecStart=/usr/local/sbin/sae-init-db.sh
RemainAfterExit=yes

[Install]
WantedBy=multi-user.target
EOF

systemctl enable sae-init-db.service
mark_done mariadb
else
  log "MariaDB et l'initialisation de la base déjà configurés — ignorés."
fi

# -----------------------------------------------------------------------------
# 6. BIND9
# -----------------------------------------------------------------------------
if ! section_done bind; then
log "Configuration de BIND9"

cat > /etc/bind/named.conf.options <<'EOF'
options {
    directory "/var/cache/bind";

    recursion yes;
    allow-query { localnets; };
    allow-recursion { localnets; };
    allow-query-cache { localnets; };

    listen-on { any; };
    listen-on-v6 { none; };

    dnssec-validation auto;
};
EOF

cat > /etc/bind/named.conf.local <<'EOF'
zone "webclient.fr" {
    type master;
    file "/etc/bind/db.webclient.fr";
    allow-transfer { none; };
    notify no;
};
EOF

cat > /etc/bind/db.webclient.fr <<'EOF'
$TTL 86400
@   IN  SOA ns.webclient.fr. admin.webclient.fr. (
        2026120701 ; serial
        3600       ; refresh
        600        ; retry
        604800     ; expire
        86400 )    ; minimum
@       IN  NS      ns.webclient.fr.
@       IN  A       192.168.56.10
@       IN  MX  10  mail.webclient.fr.
ns      IN  A       192.168.56.10
www     IN  A       192.168.56.10
mail    IN  A       192.168.56.10
sae-server IN A    192.168.56.10
EOF

named-checkconf
named-checkzone webclient.fr /etc/bind/db.webclient.fr
# Sur Debian 12, bind9.service est un alias vers named.service.
systemctl enable named
mark_done bind
else
  log "BIND9 déjà configuré — ignoré."
fi

# -----------------------------------------------------------------------------
# 7. Postfix
# -----------------------------------------------------------------------------
if ! section_done postfix; then
log "Configuration de Postfix"

# Le preseed "No configuration" installe le paquet sans créer main.cf.
if [[ ! -f /etc/postfix/main.cf ]]; then
  log "Initialisation de la configuration Postfix manquante."
  install -d -m 0755 /etc/postfix
  [[ -f /usr/share/postfix/main.cf.debian ]] \
    || { log "Modèle Debian introuvable : /usr/share/postfix/main.cf.debian"; exit 1; }
  install -m 0644 /usr/share/postfix/main.cf.debian /etc/postfix/main.cf
fi
if [[ ! -f /etc/postfix/master.cf && -f /usr/share/postfix/master.cf.debian ]]; then
  install -m 0644 /usr/share/postfix/master.cf.debian /etc/postfix/master.cf
fi

printf 'webclient.fr\n' > /etc/mailname

postconf -e "myhostname = webclient.fr"
postconf -e "mydomain = webclient.fr"
postconf -e "myorigin = /etc/mailname"
postconf -e "mydestination = \$myhostname, localhost.\$mydomain, localhost"
postconf -e "inet_interfaces = all"
postconf -e "mynetworks = 127.0.0.0/8, 192.168.56.0/24, 100.64.0.0/10"
postconf -e "smtpd_relay_restrictions = permit_sasl_authenticated, reject_unauth_destination"
postconf -e "smtpd_recipient_restrictions = reject_unauth_destination, permit_mynetworks, permit_sasl_authenticated"
postconf -e "smtpd_sasl_type = dovecot"
postconf -e "smtpd_sasl_path = private/auth"
postconf -e "smtpd_sasl_auth_enable = yes"
postconf -e "smtpd_tls_security_level = may"
# Postfix ne peut annoncer STARTTLS sans certificat et clé privés explicites.
# Le certificat snakeoil est prévu pour le laboratoire SAE privé, comme pour Apache.
postconf -e "smtpd_tls_cert_file = /etc/ssl/certs/ssl-cert-snakeoil.pem"
postconf -e "smtpd_tls_key_file = /etc/ssl/private/ssl-cert-snakeoil.key"
postconf -e "smtpd_tls_auth_only = yes"
postconf -e "smtp_tls_security_level = may"
postconf -e "smtpd_banner = \$myhostname ESMTP"
postconf -e "message_size_limit = 5242880"

# Soumission authentifiée sur 587, avec TLS obligatoire. postconf -M/-P permet
# de remplacer proprement une entrée existante sans dupliquer le service.
postconf -M 'submission/inet = submission inet n - y - - smtpd'
postconf -P 'submission/inet/syslog_name = postfix/submission'
postconf -P 'submission/inet/smtpd_tls_security_level = encrypt'
postconf -P 'submission/inet/smtpd_sasl_auth_enable = yes'
postconf -P 'submission/inet/smtpd_tls_auth_only = yes'
postconf -P 'submission/inet/smtpd_relay_restrictions = permit_sasl_authenticated,reject'
postconf -P 'submission/inet/milter_macro_daemon_name = ORIGINATING'

newaliases
postfix check
systemctl enable postfix
mark_done postfix
else
  log "Postfix déjà configuré — ignoré."
fi

# -----------------------------------------------------------------------------
# 8. Dovecot
# -----------------------------------------------------------------------------
if ! section_done dovecot; then
log "Configuration de Dovecot"

cat > /etc/dovecot/conf.d/99-sae-server.conf <<'EOF'
protocols = imap pop3
listen = *, ::
mail_location = maildir:~/Maildir
disable_plaintext_auth = yes
auth_mechanisms = plain login
ssl = required
ssl_cert = </etc/ssl/certs/ssl-cert-snakeoil.pem
ssl_key = </etc/ssl/private/ssl-cert-snakeoil.key

# Authentification SASL pour Postfix (socket dans le chroot de la queue).
service auth {
  unix_listener /var/spool/postfix/private/auth {
    mode = 0660
    user = postfix
    group = postfix
  }
}

# Quota de boîte de 1 Go par utilisateur.
mail_plugins = $mail_plugins quota
plugin {
  quota = maildir:User quota
  quota_rule = *:storage=1G
}

protocol imap {
  mail_plugins = $mail_plugins imap_quota
}
EOF

doveconf -n >/dev/null
systemctl enable dovecot
mark_done dovecot
else
  log "Dovecot déjà configuré — ignoré."
fi

# -----------------------------------------------------------------------------
# 9. Quotas disque
# -----------------------------------------------------------------------------
if ! section_done quotas; then
log "Configuration des quotas disque"

# Les quotas nécessitent ext4 et les options de montage usrquota/grpquota.
# Ils seront appliqués au premier boot par un service oneshot.
if findmnt -n -o FSTYPE / | grep -qx 'ext4'; then
  awk '
    BEGIN { OFS = " " }
    $0 !~ /^[[:space:]]*#/ && $2 == "/" {
      if ($4 !~ /(^|,)usrquota(,|$)/) $4 = $4 ",usrquota"
      if ($4 !~ /(^|,)grpquota(,|$)/) $4 = $4 ",grpquota"
      found = 1
    }
    { print }
    END { if (!found) exit 3 }
  ' /etc/fstab > /etc/fstab.sae.tmp
  cat /etc/fstab.sae.tmp > /etc/fstab
  rm -f /etc/fstab.sae.tmp

  cat > /usr/local/sbin/sae-enable-quotas.sh <<'EOF'
#!/usr/bin/env bash
set -euo pipefail
quotacheck -cug /
quotaon -av
EOF
  chmod 0750 /usr/local/sbin/sae-enable-quotas.sh

  cat > /etc/systemd/system/sae-quota.service <<'EOF'
[Unit]
Description=Activation des quotas disque DataMining
After=local-fs.target
Before=multi-user.target

[Service]
Type=oneshot
ExecStart=/usr/local/sbin/sae-enable-quotas.sh
RemainAfterExit=yes

[Install]
WantedBy=multi-user.target
EOF

  systemctl enable sae-quota.service
else
  log "Système de fichiers racine non ext4 : quotas disque non configurés automatiquement."
fi
mark_done quotas
else
  log "Quotas déjà configurés ou non applicables — ignorés."
fi

# -----------------------------------------------------------------------------
# 10. Sauvegardes rsync + base MariaDB
# -----------------------------------------------------------------------------
if ! section_done backups; then
log "Configuration des sauvegardes rsync"

install -d -m 0700 /var/backups/sae

cat > /usr/local/sbin/sae-backup.sh <<'EOF'
#!/usr/bin/env bash
set -euo pipefail
umask 077

DATE="$(date +%F)"
DEST="/var/backups/sae/${DATE}"
LATEST="/var/backups/sae/latest"

install -d -m 0700 "$DEST"

# --delete ne doit pas supprimer le dump SQL : il est écrit après rsync.
PREVIOUS=""
if [[ -L "$LATEST" ]]; then
  PREVIOUS="$(readlink -f "$LATEST")"
  [[ "$PREVIOUS" == "$DEST" ]] && PREVIOUS=""
fi

if [[ -n "$PREVIOUS" ]]; then
  rsync -a --delete --link-dest="$PREVIOUS" /var/www/sae/ "$DEST"/
else
  rsync -a --delete /var/www/sae/ "$DEST"/
fi

# La base est sauvegardée avec les fichiers ; les secrets restent sous root.
mariadb-dump -uroot --single-transaction --routines --triggers \
  --databases datamining | gzip > "$DEST/datamining.sql.gz"

ln -sfn "$DEST" "$LATEST"

# Purge les snapshots de plus de 180 jours.
find /var/backups/sae \
  -mindepth 1 -maxdepth 1 -type d ! -name latest \
  -mtime +180 -exec rm -rf -- {} +
EOF
chmod 0750 /usr/local/sbin/sae-backup.sh

cat > /etc/cron.d/sae-backup <<'EOF'
SHELL=/bin/bash
PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin

0 3 * * * root /usr/local/sbin/sae-backup.sh >> /var/log/sae-backup.log 2>&1
EOF
chmod 0644 /etc/cron.d/sae-backup

cat > /etc/logrotate.d/sae <<'EOF'
/var/log/sae-backup.log {
    weekly
    rotate 8
    compress
    delaycompress
    missingok
    notifempty
}
EOF
mark_done backups
else
  log "Sauvegardes déjà configurées — ignorées."
fi

# -----------------------------------------------------------------------------
# 11. Pare-feu UFW
# -----------------------------------------------------------------------------
if ! section_done ufw; then
log "Configuration du pare-feu"

ufw --force default deny incoming
ufw --force default allow outgoing

# SSH depuis l'hôte VirtualBox, le host-only et le Tailnet.
ufw allow from 10.0.2.0/24 to any port 22 proto tcp
ufw allow from 192.168.56.0/24 to any port 22 proto tcp
ufw allow from 100.64.0.0/10 to any port 22 proto tcp

# Services accessibles depuis le host-only et le Tailnet uniquement.
for network in 192.168.56.0/24 100.64.0.0/10; do
  ufw allow from "$network" to any port 25 proto tcp
  ufw allow from "$network" to any port 53 proto udp
  ufw allow from "$network" to any port 53 proto tcp
  ufw allow from "$network" to any port 80 proto tcp
  ufw allow from "$network" to any port 443 proto tcp
  ufw allow from "$network" to any port 3306 proto tcp
  ufw allow from "$network" to any port 587 proto tcp
  ufw allow from "$network" to any port 993 proto tcp
  ufw allow from "$network" to any port 995 proto tcp
  ufw allow from "$network" to any port 41641 proto udp
done

# Le service UFW sera activé au premier démarrage.
systemctl enable ufw
mark_done ufw
else
  log "Pare-feu déjà configuré — ignoré."
fi

# -----------------------------------------------------------------------------
# 12. Services de sécurité et maintenance
# -----------------------------------------------------------------------------
if ! section_done security; then
log "Activation des services de sécurité et de maintenance"

cat > /etc/fail2ban/jail.d/sae-ssh.local <<'EOF'
[sshd]
enabled = true
port = ssh
backend = systemd
EOF
fail2ban-client -t >/dev/null

systemctl enable fail2ban
systemctl enable chrony
systemctl enable rsyslog

# Debian fournit des timers systemd pour les mises à jour automatiques.
cat > /etc/apt/apt.conf.d/20auto-upgrades <<'EOF'
APT::Periodic::Update-Package-Lists "1";
APT::Periodic::Unattended-Upgrade "1";
EOF
systemctl enable apt-daily.timer apt-daily-upgrade.timer
mark_done security
else
  log "Services de sécurité et maintenance déjà configurés — ignorés."
fi

# Lors d'une relance manuelle, applique immédiatement les fichiers modifiés.
# Pendant le preseed, les services ne sont pas encore démarrés : aucune action.
for service in apache2 mariadb named postfix dovecot; do
  if systemctl is-active --quiet "$service"; then
    systemctl restart "$service"
  fi
done

# -----------------------------------------------------------------------------
# 13. Marqueur de fin
# -----------------------------------------------------------------------------
FORCE_SETUP=0
for section in network ssh apache mariadb bind postfix dovecot quotas backups ufw security; do
  section_done "$section" || { log "Section non validée : $section"; exit 1; }
done

touch /var/lib/sae-server-configured

log "Configuration terminée"
log "Front : /var/www/sae/front (code du projet à déployer par SFTP/rsync)"
log "API : /var/www/sae/back/public, exposée sous /api"
log "Base : datamining / sae / sae2026"
log "DNS : webclient.fr -> 192.168.56.10"
log "Les services seront démarrés au premier reboot."
