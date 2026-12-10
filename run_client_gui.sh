#!/usr/bin/env bash
# Démarre la VM cliente DataMining avec son interface graphique VirtualBox.
set -euo pipefail

VM_NAME="sae-client"

if command -v virtualbox-activate.sh >/dev/null 2>&1; then
  virtualbox-activate.sh
fi

if VBoxManage showvminfo "$VM_NAME" --machinereadable 2>/dev/null \
    | grep -q '^VMState="running"'; then
  printf '[INFO] La VM "%s" est déjà démarrée, probablement en mode headless.\n' "$VM_NAME"
  printf '[INFO] Sauvegarde de son état avant de la relancer avec une fenêtre...\n'
  VBoxManage controlvm "$VM_NAME" savestate

  for _ in {1..30}; do
    if ! VBoxManage showvminfo "$VM_NAME" --machinereadable 2>/dev/null \
        | grep -q '^VMState="running"'; then
      break
    fi
    sleep 1
  done

  if VBoxManage showvminfo "$VM_NAME" --machinereadable 2>/dev/null \
      | grep -q '^VMState="running"'; then
    printf '[ERREUR] La VM ne s’est pas arrêtée pour le redémarrage GUI.\n' >&2
    exit 1
  fi
fi

printf '[VM] Démarrage de "%s" avec interface graphique...\n' "$VM_NAME"
VBoxManage startvm "$VM_NAME" --type gui

printf '[OK] La VM "%s" est démarrée.\n' "$VM_NAME"
