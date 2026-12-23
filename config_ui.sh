#!/usr/bin/env bash
# Ancien point d’entrée shell conservé : le menu Python contient aussi le catalogue interactif des questions SQL.
set -euo pipefail
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT"
exec python3 -m sae_cli "$@"
