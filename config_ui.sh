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
  printf '\n\033[1;35m=== SAE S3.01 — Configuration du serveur ===\033[0m\n'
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
  1) État VirtualBox (action hôte uniquement)
  2) Créer / démarrer la VM serveur (action hôte uniquement)
  3) Attendre SSH (hôte) ou vérifier la configuration (dans la VM)
  4) Installer / configurer la VM cliente (action hôte uniquement)
  5) Déployer front + backend depuis ce dépôt (hôte ou VM)
  6) Démarrer Apache/MariaDB et tester l’API (hôte ou VM)
  7) Lancer la vérification complète du serveur (hôte ou VM)
  8) Afficher uniquement les logiciels de la VM serveur et leurs versions
  9) Afficher l’architecture et les paramètres attendus
 10) Afficher les commandes d’accès à la console VRDE (tunnel RDP)
  0) Quitter
MENU
  printf '\nChoix : '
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

deploy_application() {
  [[ -d "$ROOT/projet/front" && -d "$ROOT/projet/back" ]] || { die 'Sources projet/front ou projet/back absentes.'; return; }
  info 'Copie non destructive du front et du backend (sans tests ni suppression de données existantes).'
  if is_server_vm; then
    as_root rsync -a --chown=root:root --exclude=tests/ --exclude=storage/ "$ROOT/projet/back/" /var/www/sae/back/ || return
    as_root rsync -a --chown=root:root "$ROOT/projet/front/" /var/www/sae/front/ || return
    as_root systemctl enable --now mariadb apache2
    as_root apache2ctl configtest
    ok 'Front et backend déployés localement dans la VM.'
    return
  fi
  local stage="/tmp/sae-deploy-config-ui-$(date +%s)-$$"
  ssh "${SSH_OPTS[@]}" -p "$SERVER_PORT" "$SERVER_TARGET" "mkdir -p '$stage'"
  if ! tar -C "$ROOT/projet" --exclude='back/tests' -czf - front back | \
      ssh "${SSH_OPTS[@]}" -p "$SERVER_PORT" "$SERVER_TARGET" "tar -xzf - -C '$stage'"; then
    warn 'Transfert interrompu. Le staging distant est conservé pour diagnostic.'
    return 1
  fi
  ssh_server "sudo bash -c 'set -e; rsync -a --chown=root:root --exclude=tests/ --exclude=storage/ "$stage"/back/ /var/www/sae/back/; rsync -a --chown=root:root "$stage"/front/ /var/www/sae/front/; systemctl enable --now mariadb apache2; apache2ctl configtest; rm -rf -- "$stage"; echo "Déploiement terminé"'"
}

start_api() {
  info 'Démarrage/activation d’Apache et MariaDB, test GET de lecture uniquement.'
  if is_server_vm; then
    as_root systemctl enable --now mariadb apache2 || return
    as_root apache2ctl configtest || return
    curl -fsS --connect-timeout 5 --max-time 15 "$API_URL" -o /tmp/sae-api-check.json || { warn "API inaccessible : $API_URL"; return 1; }
    php -r '$j=json_decode(file_get_contents("/tmp/sae-api-check.json"),true); exit(is_array($j) && isset($j["offers"]) && count($j["offers"])>0 ? 0 : 1);' || { warn 'Réponse JSON invalide ou sans offres.'; return 1; }
    rm -f /tmp/sae-api-check.json
    ok "API disponible : $API_URL"
  else
    ssh_server "sudo bash -c 'set -e; systemctl enable --now mariadb apache2; apache2ctl configtest; curl -fsS --connect-timeout 5 --max-time 15 "$API_URL" -o /tmp/sae-api-check.json; php -r '\''$j=json_decode(file_get_contents("/tmp/sae-api-check.json"),true); exit(is_array($j) && isset($j["offers"]) && count($j["offers"])>0 ? 0 : 1);'\''; rm -f /tmp/sae-api-check.json; echo "API OK : $API_URL"'"
  fi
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

rdp_help() {
  cat <<EOF
Console distante (si VRDE déjà configuré sur l’hôte) :
  Tunnel depuis le poste client : ssh -N -L 5001:127.0.0.1:5001 $(id -un)@ADRESSE_TAILSCALE_DU_HP
  Puis client RDP vers 127.0.0.1:5001 (ex. xfreerdp3 /v:127.0.0.1:5001 /sec:tls /cert:ignore)
La configuration VRDE modifie l’hôte VirtualBox; ce menu ne l’active pas automatiquement.
EOF
}

while true; do
  show_menu
  IFS= read -r choice || exit 0
  case "$choice" in
    1) host_status; pause ;;
    2) install_server_vm; pause ;;
    3) wait_server; pause ;;
    4) install_client_vm; pause ;;
    5) deploy_application; pause ;;
    6) start_api; pause ;;
    7) verify_server; pause ;;
    8) software_versions; pause ;;
    9) architecture_summary; pause ;;
    10) rdp_help; pause ;;
    0) printf 'Au revoir.\n'; exit 0 ;;
    *) warn 'Choix non reconnu.'; pause ;;
  esac
done
