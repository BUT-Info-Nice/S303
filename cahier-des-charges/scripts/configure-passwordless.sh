#!/usr/bin/env bash
# Compatibility shim: implementation migrated to sae_provision.ssh.
set -euo pipefail
ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
export PYTHONPATH="$ROOT_DIR${PYTHONPATH:+:$PYTHONPATH}"
exec python3 -m sae_provision.ssh.cli "$@"
