#!/usr/bin/env bash
#
# config-vm.sh — Vérifie le serveur et configure le client fraîchement installés
# par install-vm.sh, via SSH. Idempotent (peut être relancé).
#
# Prérequis (machine hôte) : sshpass  (apt install sshpass)
# Identifiants (définis dans les preseed) : utilisateur 'sae' / mot de passe 'sae2026'
#
# Le serveur est désormais configuré automatiquement par preseed-server.cfg et
# setup-server.sh. Ce script vérifie uniquement son marqueur de fin ; il ne
# réécrit donc plus la configuration du serveur.
#
# Usage :
#   ./config-vm.sh server     # vérifie la configuration automatique du serveur
#   ./config-vm.sh client     # configure le poste client (XFCE + Thunderbird + FileZilla)
#   ./config-vm.sh all        # vérifie le serveur puis configure le client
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

  if sshpass -p "$PASS" ssh -o StrictHostKeyChecking=no -o ConnectTimeout=5 \
      "$USER@$HOST" -p "$port" 'sudo test -f /var/lib/sae-server-configured' 2>/dev/null; then
    log "Serveur déjà configuré par preseed-server.cfg / setup-server.sh."
    log "  → http://192.168.56.10/ et https://192.168.56.10/ (certificat auto-signé)"
    log "  → API : http://192.168.56.10/api"
    return
  fi

  die "Le marqueur /var/lib/sae-server-configured est absent. Réinstallez sae-server avec install-vm.sh ou terminez setup-server.sh manuellement."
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
