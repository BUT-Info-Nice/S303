#!/usr/bin/env bash
# Point d’entrée historique : le menu Python inclut aussi l’explication du jeton Admin (Serveur > option 16).
set -euo pipefail
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT"
exec python3 -m sae_cli "$@"
