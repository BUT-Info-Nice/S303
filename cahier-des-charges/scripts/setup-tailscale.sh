#!/usr/bin/env bash
# =============================================================================
# setup-tailscale.sh — Installe et connecte une VM au Tailnet sans invitation
#
# Usage dans la VM :
#   sudo bash setup-tailscale.sh server
#   sudo bash setup-tailscale.sh client
#
# La clé d'authentification est demandée interactivement si TAILSCALE_AUTHKEY
# n'est pas définie. Elle n'est ni affichée ni enregistrée.
#
# Variables facultatives :
#   TAILSCALE_AUTHKEY  clé d'authentification réutilisable ou éphémère
#   TAILSCALE_TAGS     tags à demander (défaut : tag:sae-<role>)
#   TAILSCALE_SSH      1 pour activer Tailscale SSH (défaut), 0 pour OpenSSH
# =============================================================================

set -euo pipefail

log() { printf '\n[tailscale] %s\n' "$*"; }
die() { printf '\n[tailscale][ERREUR] %s\n' "$*" >&2; exit 1; }

if [[ "${EUID}" -ne 0 ]]; then
  if [[ -n "${BASH_SOURCE[0]:-}" && -f "${BASH_SOURCE[0]}" ]]; then
    exec sudo bash "${BASH_SOURCE[0]}" "$@"
  fi
  die "Exécute ce script avec sudo bash setup-tailscale.sh server|client."
fi

ROLE="${1:-}"
[[ "$ROLE" == "server" || "$ROLE" == "client" ]] \
  || die "Usage : sudo bash setup-tailscale.sh server|client"

HOSTNAME="sae-$ROLE"
TAGS="${TAILSCALE_TAGS-tag:sae-$ROLE}"
ENABLE_SSH="${TAILSCALE_SSH:-1}"

log "Installation de Tailscale pour $HOSTNAME"

if ! command -v tailscale >/dev/null 2>&1; then
  command -v curl >/dev/null 2>&1 || {
    export DEBIAN_FRONTEND=noninteractive
    apt-get update -y
    apt-get install -y curl ca-certificates
  }
  curl -fsSL https://tailscale.com/install.sh | sh
fi

systemctl enable --now tailscaled

if tailscale ip -4 >/dev/null 2>&1; then
  log "Tailscale est déjà connecté : mise à jour des paramètres."
  tailscale_args=(set --hostname="$HOSTNAME")
  if [[ -n "$TAGS" ]]; then
    tailscale_args+=(--advertise-tags="$TAGS")
  fi
  tailscale "${tailscale_args[@]}"
  if [[ "$ENABLE_SSH" == "1" ]]; then
    tailscale set --ssh
  else
    tailscale set --ssh=false
  fi
else
  if [[ -z "${TAILSCALE_AUTHKEY:-}" ]]; then
    [[ -t 0 ]] || die "TAILSCALE_AUTHKEY est absent. Exécute la commande avec ssh -t ou fournis la variable."
    read -rsp "Auth key Tailscale (vide pour une connexion navigateur) : " TAILSCALE_AUTHKEY
    printf '\n'
  fi

  # Une tentative précédente peut avoir échoué après avoir enregistré certains
  # réglages. --reset efface notamment les anciens tags avant la reconnexion.
  args=(up --reset --hostname="$HOSTNAME")
  if [[ -n "$TAGS" ]]; then
    args+=(--advertise-tags="$TAGS")
  fi
  if [[ -n "${TAILSCALE_AUTHKEY:-}" ]]; then
    args+=(--authkey="$TAILSCALE_AUTHKEY")
  fi
  if [[ "$ENABLE_SSH" == "1" ]]; then
    args+=(--ssh)
  fi

  log "Connexion au Tailnet."
  tailscale "${args[@]}"
  unset TAILSCALE_AUTHKEY
fi

# Le pare-feu du serveur autorise déjà la plage 100.64.0.0/10. Cette règle
# interface rend explicitement SSH accessible depuis Tailscale.
if command -v ufw >/dev/null 2>&1; then
  ufw allow in on tailscale0 to any port 22 proto tcp
fi

log "Tailscale est prêt."
tailscale status
printf 'Adresse IPv4 : '
tailscale ip -4

if [[ "$ENABLE_SSH" == "1" ]]; then
  if [[ -n "$TAGS" ]]; then
    log "Tailscale SSH est activé. La politique du Tailnet doit autoriser le tag $TAGS."
  else
    log "Tailscale SSH est activé pour cet appareil utilisateur."
  fi
else
  log "Tailscale SSH est désactivé : OpenSSH classique avec clé reste utilisé."
fi
