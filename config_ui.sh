#!/usr/bin/env bash
# Menu interactif pour piloter et contrôler l'infrastructure SAE S3.01.
# À lancer sur l'hôte VirtualBox, avec le même compte que celui qui possède les VM.
# Usage: ./config_ui.sh ; variables: SAE_VM_USER, SAE_SERVER_PORT, SAE_CLIENT_PORT.
set -Eeuo pipefail

ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
SCRIPTS="$ROOT/cahier-des-charges/scripts"
VM_USER="${SAE_VM_USER:-sae}"
SERVER_PORT="${SAE_SERVER_PORT:-2222}"
CLIENT_PORT="${SAE_CLIENT_PORT:-2232}"
SERVER_TARGET="$VM_USER@127.0.0.1"
CLIENT_TARGET="$VM_USER@127.0.0.1"
API_URL="${SAE_API_URL:-http://127.0.0.1/api/offers}"
SSH_OPTS=(-o ConnectTimeout=5 -o ServerAliveInterval=15)

ok() { printf '\033[1;32m[OK]\033[0m %s\n' "$*"; }
info() { printf '\033[1;36m[INFO]\033[0m %s\n' "$*"; }
warn() { printf '\033[1;33m[ATTENTION]\033[0m %s\n' "$*" >&2; }
die() { printf '\033[1;31m[ERREUR]\033[0m %s\n' "$*" >&2; return 1; }
pause() { printf '\nEntrée pour revenir au menu…'; read -r _ || true; }

need_file() { [[ -f "$1" ]] || { die "Fichier requis absent : $1"; return 1; }; }
need_vbox() { command -v VBoxManage >/dev/null 2>&1 || { die 'VBoxManage absent : lance cette action sur l’hôte VirtualBox.'; return 1; }; }
is_server_vm() { [[ "$(hostname -s 2>/dev/null || true)" == sae-server || -f /var/lib/sae-server-configured ]]; }
as_root() { if [[ ${EUID:-$(id -u)} -eq 0 ]]; then "$@"; else sudo "$@"; fi; }

ssh_server() {
  ssh "${SSH_OPTS[@]}" -p "$SERVER_PORT" -t "$SERVER_TARGET" "$@"
}
ssh_client() {
  ssh "${SSH_OPTS[@]}" -p "$CLIENT_PORT" -t "$CLIENT_TARGET" "$@"
}

show_header() {
  printf '\n\033[1;35m=== SAE S3.01 — Menu de configuration ===\033[0m\n'
  if is_server_vm; then
    printf 'Mode : directement dans la VM sae-server | API : %s\n\n' "$API_URL"
  else
    printf 'Hôte : %s | VM serveur : sae-server | SSH : 127.0.0.1:%s | API : %s\n\n' \
      "$(hostname 2>/dev/null || echo inconnu)" "$SERVER_PORT" "$API_URL"
  fi
}

show_menu() {
  show_header
  cat <<'MENU'
  1) Poste client — logiciels, installation et VM cliente
  2) Serveur — configuration, API et tests serveur
  3) Hôte / infrastructure — VirtualBox et création des VM
  0) Quitter
MENU
  printf '\nChoix : '
}

client_menu() {
  while true; do
    show_header
    cat <<'MENU'
=== VM CLIENTE sae-client ===
  1) Vérifier les logiciels client (Neovim/NVChad, VSCodium, Brave et outils SAE)
  2) Installer/configurer les logiciels manquants
  3) Créer / installer / configurer la VM cliente
  0) Retour
MENU
    printf '\nChoix client : '
    IFS= read -r choice || return 0
    case "$choice" in
      1) client_software_report; pause ;;
      2) install_client_software; pause ;;
      3) install_client_vm; pause ;;
      0) return 0 ;;
      *) warn 'Choix client non reconnu.'; pause ;;
    esac
  done
}

server_menu() {
  while true; do
    show_header
    cat <<'MENU'
=== VM SERVEUR sae-server ===
  1) Attendre SSH / vérifier la configuration serveur
  2) Vérification complète des logiciels et services serveur
  3) Afficher les logiciels serveur et leurs versions
  4) Afficher les chemins de configuration des logiciels
  5) Configurer un nom de domaine dans Apache
  6) Lancer l’API
  7) Relancer l’API
  8) Tests complets du SERVEUR (projet, messagerie, DNS, quotas)
  9) Tester les URL de l’API
  10) Architecture et paramètres attendus
  11) Organisation des documents Markdown et PDF
  0) Retour
MENU
    printf '\nChoix serveur : '
    IFS= read -r choice || return 0
    case "$choice" in
      1) wait_server; pause ;;
      2) verify_server; pause ;;
      3) software_versions; pause ;;
      4) show_config_paths; pause ;;
      5) configure_apache_domain; pause ;;
      6) launch_api; pause ;;
      7) restart_api; pause ;;
      8) run_complete_test_suite; pause ;;
      9) test_api_urls; pause ;;
      10) architecture_summary; pause ;;
      11) documents_inventory; pause ;;
      0) return 0 ;;
      *) warn 'Choix serveur non reconnu.'; pause ;;
    esac
  done
}

host_menu() {
  while true; do
    show_header
    cat <<'MENU'
=== HÔTE / INFRASTRUCTURE ===
  1) État VirtualBox et VMs enregistrées
  2) Créer / démarrer la VM serveur
  3) Créer / installer la VM cliente
  0) Retour
MENU
    printf '\nChoix hôte : '
    IFS= read -r choice || return 0
    case "$choice" in
      1) host_status; pause ;;
      2) install_server_vm; pause ;;
      3) install_client_vm; pause ;;
      0) return 0 ;;
      *) warn 'Choix hôte non reconnu.'; pause ;;
    esac
  done
}

host_status() {
  need_vbox || return
  printf '\n--- Hôte ---\n'
  [[ -r /etc/os-release ]] && . /etc/os-release && printf 'OS : %s\n' "${PRETTY_NAME:-inconnu}"
  printf 'Noyau : %s\n' "$(uname -r)"
  VBoxManage --version || true
  VBoxManage list extpacks 2>/dev/null || true
  printf '\n--- VM enregistrées dans l’inventaire de %s ---\n' "$(id -un)"
  VBoxManage list vms || true
  for vm in sae-server sae-client; do
    if VBoxManage showvminfo "$vm" --machinereadable >/dev/null 2>&1; then
      state="$(VBoxManage showvminfo "$vm" --machinereadable 2>/dev/null | awk -F= '$1=="VMState" {gsub(/"/,"",$2); print $2; exit}')"
      printf '%s : %s\n' "$vm" "${state:-état inconnu}"
    else
      printf '%s : non enregistrée dans cet inventaire VirtualBox\n' "$vm"
    fi
  done
  if ! VBoxManage showvminfo sae-server >/dev/null 2>&1; then
    warn 'La VM peut être enregistrée sous un autre compte Linux (par exemple root). Utiliser le même compte que celui qui a créé la VM.'
  fi
}

install_server_vm() {
  if is_server_vm; then warn 'Cette action doit être lancée sur l’hôte VirtualBox, pas dans la VM.'; return 1; fi
  need_vbox || return
  need_file "$SCRIPTS/install-vm.sh" || return
  info 'Cette action crée ou reprend sae-server. Première installation : plusieurs dizaines de minutes et téléchargement ISO.'
  read -r -p 'Continuer ? [o/N] ' answer
  [[ "$answer" =~ ^[oO]$ ]] || { info 'Action annulée.'; return; }
  (cd "$ROOT" && "$SCRIPTS/install-vm.sh" server)
}

wait_server() {
  if is_server_vm; then
    if [[ -f /var/lib/sae-server-configured ]]; then ok 'Configuration système marquée comme terminée.'; else warn 'Marqueur de configuration absent.'; fi
    for service in apache2 mariadb; do systemctl is-active --quiet "$service" && ok "$service actif." || warn "$service inactif."; done
    return
  fi
  need_vbox || return
  need_file "$SCRIPTS/install-vm.sh" || return
  info "Attente de SSH sur 127.0.0.1:$SERVER_PORT (jusqu'à 45 minutes)…"
  (cd "$ROOT" && SAE_SERVER_PORT="$SERVER_PORT" SAE_VM_SSH_WAIT=1 "$SCRIPTS/install-vm.sh" server)
  info 'Vérification du marqueur de configuration système.'
  ssh_server 'sudo test -f /var/lib/sae-server-configured && echo "Configuration serveur terminée"' || \
    warn 'Marqueur absent : consulter /var/log/sae-server-setup.log dans la VM.'
}

install_client_vm() {
  if is_server_vm; then warn 'Cette action doit être lancée sur l’hôte VirtualBox, pas dans la VM serveur.'; return 1; fi
  need_vbox || return
  need_file "$SCRIPTS/install-vm.sh" || return
  need_file "$SCRIPTS/config-vm.sh" || return
  info 'Création/reprise de sae-client, puis installation des outils de poste de travail (XFCE, navigateur, mail, SFTP, éditeur).'
  read -r -p 'Continuer ? [o/N] ' answer
  [[ "$answer" =~ ^[oO]$ ]] || { info 'Action annulée.'; return; }
  (cd "$ROOT" && SAE_CLIENT_PORT="$CLIENT_PORT" "$SCRIPTS/install-vm.sh" client)
  (cd "$ROOT" && SAE_CLIENT_PORT="$CLIENT_PORT" "$SCRIPTS/config-vm.sh" client)
}

verify_server() {
  need_file "$ROOT/verif_server.sh" || return
  info 'Vérification non destructive du serveur; seules des requêtes HTTP GET locales sont émises.'
  if is_server_vm; then
    as_root bash "$ROOT/verif_server.sh"
    return
  fi
  local remote_script="/tmp/verif_server-config-ui-$$.sh"
  scp "${SSH_OPTS[@]}" -P "$SERVER_PORT" "$ROOT/verif_server.sh" "$SERVER_TARGET:$remote_script"
  ssh_server "sudo bash '$remote_script'; result=\$?; rm -f '$remote_script'; exit \$result"
}

server_software_report() {
  set +e
  . /etc/os-release 2>/dev/null; echo "OS de la VM : ${PRETTY_NAME:-inconnu}"
  printf 'Noyau VM : '; uname -r
  packages=(openssh-server sudo curl wget gnupg ca-certificates ifupdown iproute2 net-tools dnsutils bind9-utils apache2 libapache2-mod-php php php-cli php-mysql php-pgsql php-gd php-mbstring php-xml php-curl php-zip php-intl mariadb-server mariadb-client phpmyadmin bind9 postfix dovecot-core dovecot-imapd dovecot-pop3d mailutils rsync quota ssl-cert git unzip composer chrony ufw fail2ban unattended-upgrades python3-systemd rsyslog procps htop vim-tiny)
  for p in "${packages[@]}"; do
    version="$(dpkg-query -W -f='${Version}' "$p" 2>/dev/null)"
    if [[ -n "$version" ]]; then printf '%-24s %s\n' "$p" "$version"; else printf '%-24s ABSENT\n' "$p"; fi
  done
  printf '\nPHP runtime : '; php -r 'echo PHP_VERSION, "\n";' 2>/dev/null
  printf 'Extensions PHP : '; php -m 2>/dev/null | paste -sd ',' -
  printf '\nÉtat des services :\n'
  for s in ssh mariadb apache2 named postfix dovecot ufw fail2ban chrony rsyslog; do
    printf '%-12s actif=%-10s démarrage=%s\n' "$s" "$(systemctl is-active "$s" 2>/dev/null)" "$(systemctl is-enabled "$s" 2>/dev/null)"
  done
}

software_versions() {
  printf '\n=== Logiciels installés pour la VM serveur uniquement ===\n'
  if is_server_vm; then
    server_software_report
  else
    { declare -f server_software_report; printf '\nserver_software_report\n'; } | \
      ssh "${SSH_OPTS[@]}" -T -p "$SERVER_PORT" "$SERVER_TARGET" 'bash -s' || \
      warn "Impossible de joindre sae-server sur 127.0.0.1:$SERVER_PORT. Lance cette option sur le HP hôte ou vérifie que la VM est démarrée."
  fi
}

config_paths_report() {
  local php_version
  php_version="$(php -r 'echo PHP_MAJOR_VERSION, ".", PHP_MINOR_VERSION;' 2>/dev/null || echo '8.2')"
  printf '\nFichiers de configuration de la VM serveur (chemins uniquement, aucun secret affiché)\n\n'
  while IFS='|' read -r software path purpose; do
    [[ -n "$software" ]] || continue
    if [[ -e "$path" || -L "$path" ]]; then
      printf '[OK]      %-18s %-58s %s\n' "$software" "$path" "$purpose"
    else
      printf '[ABSENT]  %-18s %-58s %s\n' "$software" "$path" "$purpose"
    fi
  done <<PATHS
Apache|/etc/apache2/sites-available/sae.conf|VirtualHosts et Alias /api
Apache sécurité|/etc/apache2/conf-available/sae-security.conf|En-têtes et durcissement HTTP
Apache modules|/etc/apache2/mods-enabled|Modules rewrite, headers, ssl
PHP|/etc/php/$php_version/apache2/php.ini|Configuration PHP utilisée par Apache
PHP CLI|/etc/php/$php_version/cli/php.ini|Configuration du PHP en ligne de commande
MariaDB|/etc/mysql/mariadb.conf.d/99-sae-server.cnf|Paramètres serveur MariaDB
Schéma SQL|/usr/local/share/sae/database.sql|Schéma chargé par l'initialisation MariaDB
Initialisation BDD|/usr/local/sbin/sae-init-db.sh|Création base, compte et tables
Service BDD|/etc/systemd/system/sae-init-db.service|Initialisation au premier démarrage
phpMyAdmin|/etc/phpmyadmin/config.inc.php|Configuration phpMyAdmin
BIND9|/etc/bind/named.conf|Configuration principale DNS
BIND9 zones|/etc/bind/named.conf.local|Déclaration des zones DNS
Zone webclient.fr|/etc/bind/db.webclient.fr|Enregistrements DNS SAE
Postfix|/etc/postfix/main.cf|SMTP, TLS, taille maximale des mails
Postfix services|/etc/postfix/master.cf|Services SMTP et submission
Dovecot|/etc/dovecot/conf.d/99-sae-server.conf|IMAP/POP3, TLS et quota boîte 1 Go
SSH|/etc/ssh/sshd_config.d/99-sae-server.conf|Accès SSH/SFTP et transfert de port
UFW|/etc/ufw/ufw.conf|Activation du pare-feu
UFW règles|/etc/ufw/user.rules|Règles IPv4 du pare-feu
Fail2ban|/etc/fail2ban/jail.d/sae-ssh.local|Protection SSH contre les tentatives
Chrony|/etc/chrony/chrony.conf|Synchronisation de l'horloge
Sauvegarde|/usr/local/sbin/sae-backup.sh|Script rsync quotidien et rotation
Cron sauvegarde|/etc/cron.d/sae-backup|Planification quotidienne à 03:00
Quotas|/usr/local/sbin/sae-enable-quotas.sh|Activation des quotas disque si applicable
Quotas systemd|/etc/systemd/system/sae-quota.service|Service d'activation au démarrage
Apache logs|/var/log/apache2/sae_error.log|Journal d'erreurs de l'application
Apache logs|/var/log/apache2/sae_access.log|Journal d'accès HTTP
Front déployé|/var/www/sae/front|DocumentRoot du site statique
API déployée|/var/www/sae/back/public|Point d'entrée public PHP de /api
Configuration API|/var/www/sae/back/config/config.php|Connexion PDO et paramètres applicatifs
PATHS
}

show_config_paths() {
  printf '\n=== Fichiers de configuration des logiciels du serveur ===\n'
  if is_server_vm; then
    config_paths_report
  else
    { declare -f config_paths_report; printf '\nconfig_paths_report\n'; } | \
      ssh "${SSH_OPTS[@]}" -T -p "$SERVER_PORT" "$SERVER_TARGET" 'bash -s' || \
      warn "Impossible de joindre sae-server sur 127.0.0.1:$SERVER_PORT. Lance cette option dans la VM ou vérifie que la VM est démarrée."
  fi
}

configure_apache_domain_vm() {
  local domain="$1" site_file
  [[ "$domain" =~ ^[a-zA-Z0-9]([a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?(\.[a-zA-Z0-9]([a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?)+$ ]] || {
    die 'Nom invalide. Utilise un FQDN, par exemple boutique.webclient.fr.'; return 1;
  }
  site_file="/etc/apache2/sites-available/sae-domain-${domain//./-}.conf"
  if ! is_server_vm; then
    warn 'Cette action configure Apache sur la VM sae-server; le DNS n’est pas modifié.'
    { declare -f is_server_vm as_root die configure_apache_domain_vm; printf '\nconfigure_apache_domain_vm %q\n' "$domain"; } | \
      ssh "${SSH_OPTS[@]}" -T -p "$SERVER_PORT" "$SERVER_TARGET" 'bash -s'
    return $?
  fi

  [[ ! -e "$site_file" ]] || { die "Un VirtualHost existe déjà : $site_file"; return 1; }
  info "Création d’un VirtualHost HTTP/HTTPS pour $domain (front et API déjà déployés)."
  info 'Le DNS doit déjà résoudre ce nom vers la VM; cette action ne modifie pas Bind.'
  read -r -p 'Continuer ? [o/N] ' answer
  [[ "$answer" =~ ^[oO]$ ]] || { info 'Action annulée.'; return 0; }

  as_root bash -s -- "$domain" "$site_file" <<'APACHE_SCRIPT'
set -Eeuo pipefail
domain="$1"
site_file="$2"
tmp_file="$(mktemp)"
trap 'rm -f "$tmp_file"' EXIT
cat >"$tmp_file" <<VHOST
<VirtualHost *:80>
    ServerName $domain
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
    ErrorLog \${APACHE_LOG_DIR}/sae_error.log
    CustomLog \${APACHE_LOG_DIR}/sae_access.log combined
</VirtualHost>
<VirtualHost *:443>
    ServerName $domain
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
    ErrorLog \${APACHE_LOG_DIR}/sae_error.log
    CustomLog \${APACHE_LOG_DIR}/sae_access.log combined
</VirtualHost>
VHOST
install -o root -g root -m 0644 "$tmp_file" "$site_file"
if ! apachectl configtest; then rm -f "$site_file"; exit 1; fi
if ! a2ensite "$(basename "$site_file")"; then rm -f "$site_file"; exit 1; fi
if ! systemctl reload apache2; then
  a2dissite "$(basename "$site_file")" || true
  rm -f "$site_file"
  apachectl configtest || true
  exit 1
fi
printf 'VirtualHost activé : %s\n' "$site_file"
APACHE_SCRIPT
}

configure_apache_domain() {
  local domain
  read -r -p 'Nom de domaine complet à configurer (ex. boutique.webclient.fr) : ' domain
  configure_apache_domain_vm "$domain"
}

launch_api() {
  info 'Démarrage des services nécessaires à l’API : MariaDB puis Apache.'
  if is_server_vm; then
    as_root systemctl start mariadb && as_root systemctl start apache2 || return $?
  else
    ssh_server 'sudo systemctl start mariadb && sudo systemctl start apache2' || {
      warn 'Impossible de démarrer MariaDB et Apache sur sae-server.'
      return 1
    }
  fi
  ok "API lancée via Apache : $API_URL"
}

restart_api() {
  info 'Relance de l’API : vérification de MariaDB puis redémarrage d’Apache.'
  if is_server_vm; then
    as_root systemctl start mariadb && as_root systemctl restart apache2 || return $?
  else
    ssh_server 'sudo systemctl start mariadb && sudo systemctl restart apache2' || {
      warn 'Impossible de relancer l’API sur sae-server.'
      return 1
    }
  fi
  ok "API relancée via Apache : $API_URL"
}

documents_inventory() {
  local file rel description first_line
  local count=0
  printf '\n=== Documentation du dépôt (.md et .pdf) ===\n'
  printf '%-94s %s\n' 'Rôle / description' 'Fichier'
  printf '%-94s %s\n' '-----------------------------------------------------------------------------' '-------'
  while IFS= read -r -d '' file; do
    rel="${file#"$ROOT"/}"
    description='Document de référence du projet.'
    case "$file" in
      *.md|*.MD)
        first_line="$(awk '/^[[:space:]]*#[[:space:]]+/ {sub(/^[[:space:]]*#+[[:space:]]*/, ""); print; exit}' "$file" 2>/dev/null || true)"
        if [[ -z "$first_line" ]]; then
          first_line="$(awk 'NF && $0 !~ /^[[:space:]]*(>|<!--|\[!)/ {gsub(/^[[:space:]]+|[[:space:]]+$/, ""); print; exit}' "$file" 2>/dev/null || true)"
        fi
        first_line="${first_line//\`/}"
        first_line="${first_line//\*/}"
        first_line="${first_line//\#/}"
        first_line="${first_line//<br>/ }"
        first_line="${first_line//<br \/>/ }"
        [[ -n "$first_line" ]] && description="$first_line"
        ;;
      *)
        case "$rel" in
          cahier-des-charges/Cahier_des_charges_SAE_S3.01_DataMining.pdf) description='Version PDF du cahier des charges SAE : besoins, périmètre et critères.' ;;
          uploads/IDV-F-2024_046_exemplefacture_projetcompta.pdf) description='Exemple de facture PDF fourni dans les ressources.' ;;
          uploads/ProjetSocieteDataMining-2026-2027.pdf) description='Sujet source du projet de société DataMining.' ;;
          *) description='Document PDF de référence / ressource du dépôt.' ;;
        esac
        ;;
    esac
    description="$(LC_ALL=C.UTF-8 awk -v text="$description" 'BEGIN { print substr(text, 1, 92) }')"
    printf '%-94s %s\n' "$description" "$rel"
    ((count += 1))
  done < <(find "$ROOT" -type d -name .git -prune -o -type f \( -iname '*.md' -o -iname '*.pdf' \) -print0 | sort -z)
  printf '\nTotal : %d document(s) Markdown/PDF.\n' "$count"
  printf 'Les descriptions Markdown proviennent de la première phrase de contenu; les PDF sont décrits selon leur rôle dans le dépôt.\n'
}

run_complete_test_suite() {
  local suite="$ROOT/cahier-des-charges/scripts/test-suite-server.sh"
  local verifier="$ROOT/verif_server.sh"
  need_file "$suite" || return
  need_file "$verifier" || return
  printf '\nCette suite teste uniquement le SERVEUR sae-server (pas la VM cliente) : logiciels/services, application SAE, DNS MX, limites mail, quotas, ports SMTP/IMAP/POP, TLS et file Postfix en lecture seule.\n'
  printf 'Les sondes SMTP/IMAP/POP ne s’authentifient pas et n’envoient aucun message; les tests API restent en GET et les contrôles BDD en lecture seule.\n'
  printf 'Les tests d’intégration API qui créent/suppriment des comptes, commandes ou factures sont volontairement exclus pour protéger les données.\n'
  read -r -p 'Lancer maintenant la suite de tests ? [o/N] ' answer
  [[ "$answer" =~ ^[oO]$ ]] || { info 'Tests annulés.'; return 0; }

  if is_server_vm; then
    as_root env SAE_BACK_DIR=/var/www/sae/back SAE_FRONT_DIR=/var/www/sae/front \
      SAE_TEST_BACK_DIR="$ROOT/projet/back" bash "$suite" "$verifier"
    return $?
  fi

  local remote_suite="/tmp/sae-test-suite-config-ui-$$.sh"
  local remote_verifier="/tmp/sae-verifier-config-ui-$$.sh"
  scp "${SSH_OPTS[@]}" -P "$SERVER_PORT" "$suite" "$SERVER_TARGET:$remote_suite" || return 1
  scp "${SSH_OPTS[@]}" -P "$SERVER_PORT" "$verifier" "$SERVER_TARGET:$remote_verifier" || {
    ssh_server "rm -f '$remote_suite'" >/dev/null 2>&1 || true
    return 1
  }
  ssh_server "sudo env SAE_BACK_DIR=/var/www/sae/back SAE_FRONT_DIR=/var/www/sae/front SAE_TEST_BACK_DIR=\"\$HOME/S303/projet/back\" bash '$remote_suite' '$remote_verifier'; result=\$?; rm -f '$remote_suite' '$remote_verifier'; exit \$result"
}

test_api_urls() {
  local test_script="$ROOT/cahier-des-charges/scripts/test-api-urls.sh"
  local domain="${SAE_API_TEST_DOMAIN:-datamining.fr}"
  local server_ip="${SAE_SERVER_IP:-192.168.56.10}"
  local remote_script="/tmp/sae-test-api-urls-$$.sh" quoted_domain quoted_ip answer
  need_file "$test_script" || return
  read -r -p "Domaine à tester [$domain] : " answer
  [[ -n "$answer" ]] && domain="$answer"
  [[ "$domain" =~ ^[A-Za-z0-9]([A-Za-z0-9-]{0,61}[A-Za-z0-9])?(\.[A-Za-z0-9]([A-Za-z0-9-]{0,61}[A-Za-z0-9])?)+$ ]] || {
    die 'Nom de domaine invalide.'; return 1;
  }
  [[ "$server_ip" =~ ^([0-9]{1,3}\.){3}[0-9]{1,3}$ ]] || { die 'SAE_SERVER_IP doit être une adresse IPv4.'; return 1; }
  info 'Six variantes de l’API seront testées par GET; aucune donnée ne sera modifiée.'
  if is_server_vm; then
    bash "$test_script" "$domain" "$server_ip"
    return $?
  fi
  scp "${SSH_OPTS[@]}" -P "$SERVER_PORT" "$test_script" "$SERVER_TARGET:$remote_script" || return 1
  printf -v quoted_domain '%q' "$domain"
  printf -v quoted_ip '%q' "$server_ip"
  ssh_server "bash '$remote_script' $quoted_domain $quoted_ip; result=\$?; rm -f '$remote_script'; exit \$result"
}

client_software_report() {
  if is_server_vm; then
    warn 'Cette vérification concerne la VM cliente sae-client et doit être lancée depuis l’hôte VirtualBox.'
    return 1
  fi
  need_vbox || return
  info "Vérification des logiciels sur sae-client via SSH (port $CLIENT_PORT); aucun paquet ni fichier ne sera modifié."
  ssh "${SSH_OPTS[@]}" -T -p "$CLIENT_PORT" "$CLIENT_TARGET" 'bash -s' <<'CLIENT_CHECK'
set +e
check_command() {
  local label="$1" command_name="$2" version
  if command -v "$command_name" >/dev/null 2>&1; then
    version="$("$command_name" --version 2>/dev/null | head -n 1)"
    printf '[OK]      %-18s %s (%s)\n' "$label" "$(command -v "$command_name")" "${version:-version non affichée}"
  else
    printf '[ABSENT]  %s\n' "$label"
  fi
}
if command -v nvim >/dev/null 2>&1 && nvim --version 2>/dev/null | head -n 1 | grep -Eq 'NVIM v(0\.(11|[1-9][0-9])|[1-9][0-9])'; then
  printf '[OK]      Neovim >= 0.11    %s\n' "$(nvim --version | head -n 1)"
else
  printf '[ABSENT]  Neovim récent (version minimale 0.11)\n'
fi
if [[ -f "$HOME/.config/nvim/init.lua" ]] && grep -RqiE 'NvChad|nvchad' "$HOME/.config/nvim" --include='*.lua' 2>/dev/null; then
  printf '[OK]      NVChad configuré dans %s\n' "$HOME/.config/nvim"
else
  printf '[ABSENT]  Configuration NVChad pour %s\n' "$USER"
fi
check_command VSCodium codium
check_command Brave brave-browser
printf '\nAutres outils client déployés par la configuration SAE :\n'
for package in xfce4 firefox-esr thunderbird filezilla kitty git ripgrep unzip nodejs npm php-cli; do
  version="$(dpkg-query -W -f='${Version}' "$package" 2>/dev/null)"
  if [[ -n "$version" ]]; then printf '[OK]      %-18s %s\n' "$package" "$version"; else printf '[ABSENT]  %s\n' "$package"; fi
done
# Les éléments [ABSENT] font partie du rapport attendu, pas d'une erreur SSH.
exit 0
CLIENT_CHECK
}

install_client_software() {
  if is_server_vm; then
    warn 'Cette installation concerne la VM cliente sae-client et doit être lancée depuis l’hôte VirtualBox.'
    return 1
  fi
  need_vbox || return
  need_file "$SCRIPTS/config-vm.sh" || return
  info "Contrôle préalable de sae-client sur le port SSH $CLIENT_PORT…"
  if ! client_software_report; then
    warn 'Impossible de joindre le rapport des logiciels de sae-client. Vérifie le port SSH client et la connexion.'
    return 1
  fi
  printf '\nLa configuration installe les composants manquants et conserve les fichiers Neovim existants.\n'
  read -r -p 'Installer/configurer maintenant les outils client manquants ? [o/N] ' answer
  [[ "$answer" =~ ^[oO]$ ]] || { info 'Installation annulée.'; return 0; }
  SAE_CLIENT_PORT="$CLIENT_PORT" "$SCRIPTS/config-vm.sh" client
  info 'Vérification après installation :'
  client_software_report
}

architecture_summary() {
  cat <<'ARCH'

Architecture attendue / déployée
  Navigateur (VM cliente) --HTTP/HTTPS--> Apache 2.4 (VM sae-server)
  Front statique : /var/www/sae/front
  API PHP : /api -> /var/www/sae/back/public/index.php
  Routeur maison -> Controllers -> Models/PDO -> MariaDB (datamining)
  Services : BIND9 (DNS), Postfix (SMTP), Dovecot (IMAP/POP3), rsync (backup)
  Administration : SSH/SFTP; accès de labo isolé par NAT + réseau host-only.

Organisation MVC du code
  projet/back/public/ : point d’entrée et réécriture d’URL
  projet/back/app/Core/ : Request, Router, Response, Database, sécurité
  projet/back/app/Controllers/ : orchestration HTTP/métier
  projet/back/app/Models/ : accès/entités métier
  projet/back/app/Services/ : facture PDF et provisioning
  projet/back/config/ : configuration PHP et schéma SQL
  projet/front/ : HTML/CSS/JavaScript statique consommant /api/*

Écarts importants à ne pas masquer dans le rapport SAE
  - Le code utilise MariaDB/MySQL (pas de backend PostgreSQL alternatif).
  - Le paiement est simulé; le provisioning système réel n’est pas activé partout.
  - Le contrôle serveur ne valide pas à lui seul tous les parcours fonctionnels.
  - Le cahier des charges prévoit aussi une VM cliente; cette entrée permet de la créer.
  - Le certificat snakeoil est prévu pour la démo scolaire privée, non publique.
ARCH
}

while true; do
  show_menu
  IFS= read -r choice || exit 0
  case "$choice" in
    1) client_menu ;;
    2) server_menu ;;
    3) host_menu ;;
    0) printf 'Au revoir.\n'; exit 0 ;;
    *) warn 'Choix non reconnu.'; pause ;;
  esac
done
