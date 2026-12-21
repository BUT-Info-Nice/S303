#!/usr/bin/env bash
# Compatibilité avec les anciens lancements ; l’interface est désormais en Python.
set -euo pipefail
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT"
exec python3 -m sae_cli "$@"
