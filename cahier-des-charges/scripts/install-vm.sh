#!/usr/bin/env bash
# Compatibility shim. VM creation and ISO preparation are implemented in sae_vm.
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "$SCRIPT_DIR/../.." && pwd)"
export PYTHONPATH="$ROOT_DIR${PYTHONPATH:+:$PYTHONPATH}"
args=(install --backend virtualbox)
for arg in "$@"; do
  if [[ "$arg" == "--qemu" ]]; then
    args=(install --backend qemu)
  elif [[ "$arg" == "server" || "$arg" == "client" ]]; then
    args+=(--role "$arg")
  else
    args+=("$arg")
  fi
done
exec python3 -m sae_vm.cli "${args[@]}"
