#!/usr/bin/env bash
# Compatibility shim: configuration is implemented in sae_provision.vm_config.
set -euo pipefail
ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
export PYTHONPATH="$ROOT_DIR${PYTHONPATH:+:$PYTHONPATH}"
exec python3 -m sae_provision.vm_config.cli "$@"
