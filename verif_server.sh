#!/usr/bin/env bash
# Compatibility shim: server verification is implemented in sae_provision.verify.
set -euo pipefail
ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
export PYTHONPATH="$ROOT_DIR${PYTHONPATH:+:$PYTHONPATH}"
exec python3 -m sae_provision.verify.cli "$@"
