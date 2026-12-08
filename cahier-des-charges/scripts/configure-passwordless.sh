#!/usr/bin/env bash
# =============================================================================
# configure-passwordless.sh — Configure SSH par clé depuis la machine hôte
#
# Usage :
#   ./configure-passwordless.sh                 # serveur + client
#   ./configure-passwordless.sh server          # serveur uniquement
#   SAE_WITH_TAILSCALE=1 ./configure-passwordless.sh server
#
# Le mot de passe n'est demandé qu'une seule fois par VM pour installer la clé.
# Aucun paquet système ni droit root n'est requis sur l'hôte.
# =============================================================================

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
KEY="${SAE_SSH_KEY:-$HOME/.ssh/sae_vm_ed25519}"
REMOTE_USER="${SAE_VM_USER:-sae}"
SERVER_PORT="${SAE_SERVER_PORT:-2222}"
CLIENT_PORT="${SAE_CLIENT_PORT:-2232}"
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
log "  ssh sae-server-vbox"
log "  scp fichier sae-server-vbox:/tmp/"
log "  ssh sae-client-vbox"
log "  scp fichier sae-client-vbox:/tmp/"
if [[ "$WITH_TAILSCALE" == "1" ]]; then
  log "Tailscale : ssh sae-server-ts / ssh sae-client-ts (si MagicDNS et les ACL sont configurés)."
fi
