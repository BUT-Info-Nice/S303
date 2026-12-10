#!/usr/bin/env bash
# Démarre sae-server sans GUI, attend SSH, puis lance run_api.sh dans la VM.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
API_SCRIPT="$SCRIPT_DIR/run_api.sh"
VM_NAME="sae-server"
SSH_HOST="sae-server-vbox"
API_URL="${1:-http://127.0.0.1/api/offers}"

if [[ ! -f "$API_SCRIPT" ]]; then
  printf '[ERREUR] Script introuvable : %s\n' "$API_SCRIPT" >&2
  exit 1
fi

if ! command -v VBoxManage >/dev/null 2>&1; then
  printf '[ERREUR] VBoxManage est introuvable.\n' >&2
  exit 1
fi

if command -v virtualbox-activate.sh >/dev/null 2>&1; then
  virtualbox-activate.sh
fi

if VBoxManage showvminfo "$VM_NAME" --machinereadable 2>/dev/null \
    | grep -q '^VMState="running"'; then
  printf '[OK] La VM "%s" est déjà démarrée.\n' "$VM_NAME"
else
  printf '[VM] Démarrage de "%s" sans interface graphique...\n' "$VM_NAME"
  VBoxManage startvm "$VM_NAME" --type headless
fi

printf '[SSH] Attente de la disponibilité de %s...\n' "$SSH_HOST"
ready=0
for _ in {1..30}; do
  if ssh -o BatchMode=yes -o ConnectTimeout=2 "$SSH_HOST" true >/dev/null 2>&1; then
    ready=1
    break
  fi
  sleep 2
done

if [[ "$ready" -ne 1 ]]; then
  printf '[ERREUR] SSH reste indisponible sur %s.\n' "$SSH_HOST" >&2
  printf 'Vérifie avec : ssh -vvv %s\n' "$SSH_HOST" >&2
  exit 1
fi

printf '[API] Exécution de run_api.sh dans %s...\n' "$VM_NAME"
printf -v remote_command 'sudo bash -s -- %q' "$API_URL"
ssh -t "$SSH_HOST" "$remote_command" < "$API_SCRIPT"
