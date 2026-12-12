#!/usr/bin/env bash
# Construit QEMU si nécessaire puis installe uniquement la VM cliente.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
QEMU_PREFIX="${QEMU_PREFIX:-$HOME/.local/qemu}"
QEMU_BIN="${QEMU_BIN:-$QEMU_PREFIX/bin/qemu-system-x86_64}"
QEMU_IMG_BIN="${QEMU_IMG_BIN:-$QEMU_PREFIX/bin/qemu-img}"
QEMU_ENV_NAME="${QEMU_ENV_NAME:-qemu-build}"
QEMU_ENV_PREFIX="${QEMU_ENV_PREFIX:-$HOME/.local/share/mamba/envs/$QEMU_ENV_NAME}"
REBUILD_QEMU=0

usage() {
  cat <<'EOF'
Usage : ./install-qemu-client.sh [--rebuild-qemu]

Construit QEMU 11.1.4 si ses binaires locaux sont absents, puis crée/démarre
uniquement sae-client avec le preseed Debian existant.

  --rebuild-qemu  recompile et réinstalle QEMU avant d'installer le client
  -h, --help      affiche cette aide

Pour installer uniquement la VM cliente sans recompiler QEMU :
  ./install-vm.sh --qemu client
EOF
}

while (($#)); do
  case "$1" in
    --rebuild-qemu) REBUILD_QEMU=1; shift ;;
    -h|--help) usage; exit 0 ;;
    *) printf '[qemu-client][ERREUR] Argument inconnu : %s\n' "$1" >&2; exit 2 ;;
  esac
done

if [[ "$REBUILD_QEMU" == 1 || ! -x "$QEMU_BIN" || ! -x "$QEMU_IMG_BIN" ]]; then
  printf '[qemu-client] Compilation/installation de QEMU…\n' >&2
  QEMU_PREFIX="$QEMU_PREFIX" QEMU_ENV_NAME="$QEMU_ENV_NAME" \
    "$SCRIPT_DIR/build-qemu.sh"
fi

[[ -x "$QEMU_BIN" ]] || { printf '[qemu-client][ERREUR] QEMU introuvable : %s\n' "$QEMU_BIN" >&2; exit 1; }
[[ -x "$QEMU_IMG_BIN" ]] || { printf '[qemu-client][ERREUR] qemu-img introuvable : %s\n' "$QEMU_IMG_BIN" >&2; exit 1; }

printf '[qemu-client] Installation de sae-client uniquement avec QEMU…\n' >&2
QEMU_PREFIX="$QEMU_PREFIX" QEMU_BIN="$QEMU_BIN" QEMU_IMG_BIN="$QEMU_IMG_BIN" \
  QEMU_ENV_PREFIX="$QEMU_ENV_PREFIX" \
  "$SCRIPT_DIR/install-vm.sh" --qemu client
