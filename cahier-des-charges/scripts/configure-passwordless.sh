#!/usr/bin/env bash
# =============================================================================
# configure-passwordless.sh — Configure SSH par clé depuis la machine hôte
#
# Usage :
#   ./configure-passwordless.sh                 # serveur + client
#   ./configure-passwordless.sh server          # serveur uniquement
#   SAE_WITH_TAILSCALE=1 ./configure-passwordless.sh server
#   SAE_WITH_TAILSCALE=1 ./configure-passwordless.sh server client
#   SAE_VM_BACKEND=qemu ./configure-passwordless.sh server client
#
# Le poste client reçoit aussi une clé dédiée autorisée sur le serveur, ainsi
# que les alias sae-server-vbox / sae-server-ts et la clé d'hôte vérifiée.
# Le mot de passe n'est demandé qu'une seule fois par VM pour installer la clé.
# Aucun paquet système ni droit root n'est requis sur l'hôte.
# =============================================================================

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
KEY="${SAE_SSH_KEY:-$HOME/.ssh/sae_vm_ed25519}"
REMOTE_USER="${SAE_VM_USER:-sae}"
VM_BACKEND="${SAE_VM_BACKEND:-virtualbox}"
case "$VM_BACKEND" in
  qemu)
    DEFAULT_SERVER_PORT=3222
    DEFAULT_CLIENT_PORT=3232
    ;;
  virtualbox|vbox)
    VM_BACKEND=virtualbox
    DEFAULT_SERVER_PORT=2222
    DEFAULT_CLIENT_PORT=2232
    ;;
  *)
    printf '[passwordless][ERREUR] SAE_VM_BACKEND doit valoir virtualbox ou qemu.\n' >&2
    exit 2
    ;;
esac
SERVER_PORT="${SAE_SERVER_PORT:-$DEFAULT_SERVER_PORT}"
CLIENT_PORT="${SAE_CLIENT_PORT:-$DEFAULT_CLIENT_PORT}"
WITH_TAILSCALE="${SAE_WITH_TAILSCALE:-0}"
TAILSCALE_SCRIPT="$SCRIPT_DIR/setup-tailscale.sh"

log() { printf '\n[passwordless] %s\n' "$*"; }
warn() { printf '\n[passwordless][ATTENTION] %s\n' "$*" >&2; }
die() { printf '\n[passwordless][ERREUR] %s\n' "$*" >&2; exit 1; }

command -v ssh >/dev/null 2>&1 || die "La commande ssh est requise."
command -v ssh-keygen >/dev/null 2>&1 || die "La commande ssh-keygen est requise."

TARGETS=("$@")
[[ ${#TARGETS[@]} -eq 0 ]] && TARGETS=(server client)

mkdir -p "$HOME/.ssh"
chmod 0700 "$HOME/.ssh"

if [[ ! -f "$KEY" ]]; then
  log "Création de la clé SSH : $KEY"
  ssh-keygen -t ed25519 -f "$KEY" -N "" -C "sae-vm"
fi
chmod 0600 "$KEY"
[[ -f "$KEY.pub" ]] || die "Clé publique absente : $KEY.pub"
PUBKEY="$(cat "$KEY.pub")"

# Si un agent SSH est déjà actif, y charger la clé permet aussi d'utiliser
# directement scp -P 2222 ... sae@127.0.0.1 sans option -i.
if [[ -n "${SSH_AUTH_SOCK:-}" ]] && command -v ssh-add >/dev/null 2>&1; then
  ssh-add "$KEY" >/dev/null 2>&1 || true
fi

ssh_options=(-i "$KEY" -o IdentitiesOnly=yes -o ConnectTimeout=5)

deploy_key() {
  local role="$1" port="$2"

  if ssh "${ssh_options[@]}" -o BatchMode=yes -p "$port" \
      "$REMOTE_USER@127.0.0.1" true 2>/dev/null; then
    log "$role : la clé SSH fonctionne déjà."
    return 0
  fi

  log "$role : authentification initiale requise pour installer la clé."
  log "$role : saisis le mot de passe de la VM une dernière fois."
  if ! printf '%s\n' "$PUBKEY" | \
      ssh "${ssh_options[@]}" -o StrictHostKeyChecking=accept-new -p "$port" \
        "$REMOTE_USER@127.0.0.1" \
        'umask 077; mkdir -p ~/.ssh; key=$(cat); touch ~/.ssh/authorized_keys; grep -qxF "$key" ~/.ssh/authorized_keys || printf "%s\n" "$key" >> ~/.ssh/authorized_keys; chmod 0700 ~/.ssh; chmod 0600 ~/.ssh/authorized_keys'; then
    warn "$role : impossible d'installer la clé. La VM est-elle démarrée ?"
    return 1
  fi

  ssh "${ssh_options[@]}" -o BatchMode=yes -p "$port" \
    "$REMOTE_USER@127.0.0.1" true 2>/dev/null \
    || { warn "$role : la clé est installée mais la connexion échoue."; return 1; }

  log "$role : SSH par clé opérationnel."
}

configure_tailscale() {
  local role="$1" port="$2"

  [[ "$WITH_TAILSCALE" == "1" ]] || return 0
  [[ -f "$TAILSCALE_SCRIPT" ]] || { warn "Script Tailscale introuvable : $TAILSCALE_SCRIPT"; return 1; }

  log "$role : installation de Tailscale (authentification interactive)."
  scp -P "$port" "${ssh_options[@]}" "$TAILSCALE_SCRIPT" \
    "$REMOTE_USER@127.0.0.1:/tmp/setup-tailscale.sh" || return 1

  ssh -t "${ssh_options[@]}" -p "$port" "$REMOTE_USER@127.0.0.1" \
    "sudo TAILSCALE_TAGS='${TAILSCALE_TAGS:-}' bash /tmp/setup-tailscale.sh $role"
}

configure_client_server_access() {
  local client_port="$1"
  local client_pubkey server_host_key server_ts_ip key_type key_data

  log "client→server : création de la clé SSH dédiée au poste client."
  if ! client_pubkey="$(ssh "${ssh_options[@]}" -p "$client_port" \
      "$REMOTE_USER@127.0.0.1" '
        umask 077
        mkdir -p ~/.ssh
        if [[ ! -f ~/.ssh/sae_client_ed25519 ]]; then
          ssh-keygen -t ed25519 -N "" -f ~/.ssh/sae_client_ed25519 -C "sae-client-to-sae-server"
        fi
        cat ~/.ssh/sae_client_ed25519.pub
      ')"; then
    warn "client→server : impossible de créer la clé dans le client."
    return 1
  fi
  [[ "$client_pubkey" == ssh-ed25519\ * ]] || {
    warn "client→server : clé publique du client invalide."
    return 1
  }

  log "client→server : ajout de la clé aux authorized_keys du serveur."
  if ! printf '%s\n' "$client_pubkey" | \
      ssh "${ssh_options[@]}" -p "$SERVER_PORT" "$REMOTE_USER@127.0.0.1" '
        umask 077
        mkdir -p ~/.ssh
        key=$(cat)
        touch ~/.ssh/authorized_keys
        grep -qxF "$key" ~/.ssh/authorized_keys || printf "%s\n" "$key" >> ~/.ssh/authorized_keys
        chmod 0700 ~/.ssh
        chmod 0600 ~/.ssh/authorized_keys
      '; then
    warn "client→server : impossible d'autoriser la clé sur le serveur."
    return 1
  fi

  # La clé d'hôte est récupérée via la connexion SSH déjà authentifiisée, plutôt
  # que par ssh-keyscan, pour éviter une connexion non vérifiée (MITM).
  if ! server_host_key="$(ssh "${ssh_options[@]}" -p "$SERVER_PORT" \
      "$REMOTE_USER@127.0.0.1" 'cat /etc/ssh/ssh_host_ed25519_key.pub')"; then
    warn "client→server : impossible de récupérer la clé d'hôte du serveur."
    return 1
  fi
  read -r key_type key_data _ <<< "$server_host_key"
  [[ "$key_type" == "ssh-ed25519" && "$key_data" =~ ^[A-Za-z0-9+/=]+$ ]] || {
    warn "client→server : clé d'hôte du serveur invalide."
    return 1
  }

  server_ts_ip="$(ssh "${ssh_options[@]}" -p "$SERVER_PORT" \
    "$REMOTE_USER@127.0.0.1" 'tailscale ip -4 2>/dev/null || true' || true)"
  [[ "$server_ts_ip" =~ ^100\.[0-9]+\.[0-9]+\.[0-9]+$ ]] || server_ts_ip=""

  log "client→server : enregistrement de known_hosts et des alias SSH."
  ssh "${ssh_options[@]}" -p "$client_port" "$REMOTE_USER@127.0.0.1" \
    "bash -s -- '$server_ts_ip' '$key_type' '$key_data'" <<'EOF'
set -euo pipefail
server_ts_ip="$1"
key_type="$2"
key_data="$3"
config="$HOME/.ssh/config"
known_hosts="$HOME/.ssh/known_hosts"

umask 077
mkdir -p "$HOME/.ssh"
touch "$known_hosts"

add_host_key() {
  local host="$1"
  grep -qxF "$host $key_type $key_data" "$known_hosts" \
    || printf '%s %s %s\n' "$host" "$key_type" "$key_data" >> "$known_hosts"
}

add_host_key 192.168.56.10

tmp="$(mktemp)"
awk '
  /^# BEGIN SAE SERVER FROM CLIENT$/ { skip=1; next }
  /^# END SAE SERVER FROM CLIENT$/   { skip=0; next }
  !skip { print }
' "$config" > "$tmp" 2>/dev/null || true

cat >> "$tmp" <<CONFIG

# BEGIN SAE SERVER FROM CLIENT
Host sae-server-vbox
    HostName 192.168.56.10
    User sae
    IdentityFile ~/.ssh/sae_client_ed25519
    IdentitiesOnly yes
    PasswordAuthentication no
CONFIG

if [[ -n "$server_ts_ip" ]]; then
  add_host_key "$server_ts_ip"
  cat >> "$tmp" <<CONFIG

Host sae-server-ts
    HostName $server_ts_ip
    User sae
    IdentityFile ~/.ssh/sae_client_ed25519
    IdentitiesOnly yes
    PasswordAuthentication no
CONFIG
fi

cat >> "$tmp" <<'CONFIG'
# END SAE SERVER FROM CLIENT
CONFIG

mv "$tmp" "$config"
chmod 0600 "$config" "$known_hosts"
EOF

  log "client→server : accès configuré (ssh sae-server-vbox / ssh sae-server-ts depuis le client)."
}

write_ssh_config() {
  local config="$HOME/.ssh/config"
  local tmp

  touch "$config"
  chmod 0600 "$config"
  tmp="$(mktemp "$HOME/.ssh/config.sae.XXXXXX")"

  awk '
    /^# BEGIN SAE VM SSH$/ { skip=1; next }
    /^# END SAE VM SSH$/   { skip=0; next }
    !skip { print }
  ' "$config" > "$tmp"

  cat >> "$tmp" <<EOF

# BEGIN SAE VM SSH
Host sae-server-vbox
    HostName 127.0.0.1
    Port $SERVER_PORT
    User $REMOTE_USER
    IdentityFile "$KEY"
    IdentitiesOnly yes
    AddKeysToAgent yes
    PasswordAuthentication no

Host sae-client-vbox
    HostName 127.0.0.1
    Port $CLIENT_PORT
    User $REMOTE_USER
    IdentityFile "$KEY"
    IdentitiesOnly yes
    AddKeysToAgent yes
    PasswordAuthentication no

Host sae-server-ts
    HostName sae-server
    User $REMOTE_USER
    IdentityFile "$KEY"
    IdentitiesOnly yes

Host sae-client-ts
    HostName sae-client
    User $REMOTE_USER
    IdentityFile "$KEY"
    IdentitiesOnly yes
# END SAE VM SSH
EOF

  mv "$tmp" "$config"
  chmod 0600 "$config"
  log "Alias SSH créés : sae-server-vbox, sae-client-vbox, sae-server-ts, sae-client-ts."
}

FAILED=0
for target in "${TARGETS[@]}"; do
  target_failed=0
  case "$target" in
    server)
      deploy_key server "$SERVER_PORT" || target_failed=1
      if [[ "$target_failed" -eq 0 ]]; then
        configure_tailscale server "$SERVER_PORT" || target_failed=1
      fi
      ;;
    client)
      deploy_key client "$CLIENT_PORT" || target_failed=1
      if [[ "$target_failed" -eq 0 ]]; then
        configure_tailscale client "$CLIENT_PORT" || target_failed=1
        configure_client_server_access "$CLIENT_PORT" || target_failed=1
      fi
      ;;
    *) die "Cible inconnue : $target (attendu : server|client)." ;;
  esac
  [[ "$target_failed" -eq 0 ]] || FAILED=1
done

write_ssh_config

if [[ "$FAILED" -ne 0 ]]; then
  warn "Au moins une VM n'a pas pu être configurée. Relance le script pour les cibles concernées."
  exit 1
fi

log "Terminé. Les connexions SSH et SCP locales ne demandent plus de mot de passe."
log "Depuis sae-client : ssh sae-server-vbox (LAN) / ssh sae-server-ts (Tailscale)."
log "  ssh sae-server-vbox"
log "  scp fichier sae-server-vbox:/tmp/"
log "  ssh sae-client-vbox"
log "  scp fichier sae-client-vbox:/tmp/"
if [[ "$WITH_TAILSCALE" == "1" ]]; then
  log "Tailscale : ssh sae-server-ts / ssh sae-client-ts (si MagicDNS et les ACL sont configurés)."
fi
