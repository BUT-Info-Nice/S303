#!/usr/bin/env bash
# Point d’entrée historique conservé : le menu Python propose aussi les requêtes SQL et l’explication détaillée de toutes les tables.
set -euo pipefail
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT"
exec python3 -m sae_cli "$@"
