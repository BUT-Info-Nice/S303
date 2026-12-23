#!/usr/bin/env bash
# Point d’entrée historique conservé : le menu Python propose le catalogue SQL, le guide des tables et l’explication MVC complète.
set -euo pipefail
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT"
exec python3 -m sae_cli "$@"
