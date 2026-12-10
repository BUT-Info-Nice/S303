#!/usr/bin/env bash
# Démarre la VM cliente DataMining avec son interface graphique VirtualBox.
set -euo pipefail

VM_NAME="sae-client"

if command -v virtualbox-activate.sh >/dev/null 2>&1; then
  virtualbox-activate.sh
fi

if VBoxManage showvminfo "$VM_NAME" --machinereadable 2>/dev/null \
    | grep -q '^VMState="running"'; then
  printf '[OK] La VM "%s" est déjà démarrée.\n' "$VM_NAME"
  exit 0
fi

printf '[VM] Démarrage de "%s" avec interface graphique...\n' "$VM_NAME"
VBoxManage startvm "$VM_NAME" --type gui

printf '[OK] La VM "%s" est démarrée.\n' "$VM_NAME"
