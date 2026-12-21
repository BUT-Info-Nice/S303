#!/usr/bin/env bash
# Compatibility shim: installer orchestration is implemented in Python.
set -euo pipefail
ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
export PYTHONPATH="$ROOT_DIR${PYTHONPATH:+:$PYTHONPATH}"
exec python3 -m sae_provision.install_server.cli "$@"
