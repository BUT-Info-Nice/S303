#!/usr/bin/env bash
# Démarre sae-server sans GUI, attend SSH, puis lance run_api.sh dans la VM.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
API_SCRIPT="$SCRIPT_DIR/run_api.sh"
VM_NAME="sae-server"
SSH_HOST="${SAE_SSH_HOST:-sae-server-vbox}"
API_URL="${1:-http://127.0.0.1/api/offers}"
INSTALL_VM_SCRIPT="$SCRIPT_DIR/cahier-des-charges/scripts/install-vm.sh"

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

if ! vm_info="$(VBoxManage showvminfo "$VM_NAME" --machinereadable 2>/dev/null)"; then
  printf '[ERREUR] Impossible de trouver la VM "%s" dans VirtualBox sur cet hôte.\n' "$VM_NAME" >&2
  printf 'Crée et installe-la avec :\n  %q server\n' "$INSTALL_VM_SCRIPT" >&2
  printf 'Le démarrage de "sae-client" ne crée pas la VM serveur.\n' >&2
  exit 1
fi

if grep -q '^VMState="running"' <<< "$vm_info"; then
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
  printf 'Accès direct à la VM locale : ssh -p 2222 sae@127.0.0.1\n' >&2
  printf 'Pour créer l’alias attendu sae-server-vbox : %q server\n' \
    "$SCRIPT_DIR/cahier-des-charges/scripts/configure-passwordless.sh" >&2
  exit 1
fi

printf '[API] Exécution de run_api.sh dans %s...\n' "$VM_NAME"
printf -v remote_command 'sudo bash -s -- %q' "$API_URL"
ssh -t "$SSH_HOST" "$remote_command" < "$API_SCRIPT"
