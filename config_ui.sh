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
need_vbox() { command -v VBoxManage >/dev/null 2>&1 || { die 'VBoxManage absent : lance ce menu sur l’hôte VirtualBox.'; return 1; }; }

ssh_server() {
  ssh "${SSH_OPTS[@]}" -p "$SERVER_PORT" -t "$SERVER_TARGET" "$@"
}
ssh_client() {
  ssh "${SSH_OPTS[@]}" -p "$CLIENT_PORT" -t "$CLIENT_TARGET" "$@"
}

show_header() {
  printf '\n\033[1;35m=== SAE S3.01 — Configuration du serveur ===\033[0m\n'
  printf 'Hôte : %s | VM serveur : sae-server | SSH : 127.0.0.1:%s | API : %s\n\n' \
    "$(hostname 2>/dev/null || echo inconnu)" "$SERVER_PORT" "$API_URL"
}

show_menu() {
  show_header
  cat <<'MENU'
  1) État de l’hôte VirtualBox et des VM
  2) Créer / démarrer la VM serveur (Debian préseed)
  3) Attendre SSH et vérifier la configuration serveur
  4) Installer / configurer la VM cliente (poste de travail)
  5) Déployer front + backend depuis ce dépôt vers la VM serveur
  6) Démarrer Apache/MariaDB et tester l’API
  7) Lancer la vérification complète du serveur
  8) Afficher les logiciels installés et leurs versions (hôte + VM serveur)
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
  need_vbox || return
  need_file "$SCRIPTS/install-vm.sh" || return
  info 'Cette action crée ou reprend sae-server. Première installation : plusieurs dizaines de minutes et téléchargement ISO.'
  read -r -p 'Continuer ? [o/N] ' answer
  [[ "$answer" =~ ^[oO]$ ]] || { info 'Action annulée.'; return; }
  (cd "$ROOT" && "$SCRIPTS/install-vm.sh" server)
}

wait_server() {
  need_vbox || return
  need_file "$SCRIPTS/install-vm.sh" || return
  info "Attente de SSH sur 127.0.0.1:$SERVER_PORT (jusqu'à 45 minutes)…"
  (cd "$ROOT" && SAE_SERVER_PORT="$SERVER_PORT" SAE_VM_SSH_WAIT=1 "$SCRIPTS/install-vm.sh" server)
  info 'Vérification du marqueur de configuration système.'
  ssh_server 'sudo test -f /var/lib/sae-server-configured && echo "Configuration serveur terminée"' || \
    warn 'Marqueur absent : consulter /var/log/sae-server-setup.log dans la VM.'
}

install_client_vm() {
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
  info "Copie non destructive des sources du dépôt vers /var/www/sae sur la VM (sans tests)."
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
  ssh_server "sudo bash -c 'set -e; systemctl enable --now mariadb apache2; apache2ctl configtest; curl -fsS --connect-timeout 5 --max-time 15 "$API_URL" -o /tmp/sae-api-check.json; php -r '\''$j=json_decode(file_get_contents("/tmp/sae-api-check.json"),true); exit(is_array($j) && isset($j["offers"]) && count($j["offers"])>0 ? 0 : 1);'\''; echo "API OK : $API_URL"'"
}

verify_server() {
  need_file "$ROOT/verif_server.sh" || return
  info 'Exécution du vérificateur sur la VM ; cette opération est en lecture seule sauf requêtes GET locales.'
  local remote_script="/tmp/verif_server-config-ui-$$.sh"
  scp "${SSH_OPTS[@]}" -P "$SERVER_PORT" "$ROOT/verif_server.sh" "$SERVER_TARGET:$remote_script"
  ssh_server "sudo bash '$remote_script'; result=\$?; rm -f '$remote_script'; exit \$result"
}

software_versions() {
  printf '\n=== Logiciels de l’hôte VirtualBox ===\n'
  if command -v VBoxManage >/dev/null 2>&1; then
    printf 'VirtualBox : '; VBoxManage --version
    VBoxManage list extpacks 2>/dev/null | sed -n '/Extension Packs:/,$p' || true
  else
    printf 'VirtualBox : non installé/dans le PATH\n'
  fi
  for cmd in git ssh rsync php curl tailscale; do
    if command -v "$cmd" >/dev/null 2>&1; then printf '%-12s %s\n' "$cmd" "$("$cmd" --version 2>&1 | head -n 1)"; fi
  done
  printf '\n=== Logiciels de la VM serveur ===\n'
  ssh "${SSH_OPTS[@]}" -p "$SERVER_PORT" -t "$SERVER_TARGET" 'bash -s' <<'REMOTE'
set +e
. /etc/os-release 2>/dev/null; echo "OS: ${PRETTY_NAME:-inconnu}"
printf 'Noyau: '; uname -r
packages=(apache2 libapache2-mod-php php php-cli php-mysql mariadb-server mariadb-client phpmyadmin bind9 postfix dovecot-core dovecot-imapd dovecot-pop3d rsync openssh-server ufw fail2ban chrony quota)
for p in "${packages[@]}"; do
  version="$(dpkg-query -W -f='${Version}' "$p" 2>/dev/null)"
  if [[ -n "$version" ]]; then printf '%-24s %s\n' "$p" "$version"; else printf '%-24s ABSENT\n' "$p"; fi
done
printf '\nPHP: '; php -r 'echo PHP_VERSION, "\n";' 2>/dev/null
printf 'Extensions PHP: '; php -m 2>/dev/null | paste -sd ',' -
printf '\nÉtat des services:\n'
for s in ssh mariadb apache2 named postfix dovecot ufw fail2ban chrony rsyslog; do printf '%-12s active=%-10s enabled=%s\n' "$s" "$(systemctl is-active "$s" 2>/dev/null)" "$(systemctl is-enabled "$s" 2>/dev/null)"; done
REMOTE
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
