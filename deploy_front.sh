#!/usr/bin/env bash
# Déploie le front-end du projet vers le docroot Apache.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SOURCE="$ROOT/projet/front"
DEST="/var/www/sae/front"

if [[ "${1:-}" == "--pull" ]]; then
  printf '[DEPLOY] Mise à jour du dépôt...\n'
  git -C "$ROOT" pull --ff-only
fi

if [[ ! -d "$SOURCE" ]]; then
  printf '[ERREUR] Dossier source introuvable : %s\n' "$SOURCE" >&2
  exit 1
fi

if ! command -v rsync >/dev/null 2>&1; then
  printf '[ERREUR] rsync est requis : sudo apt install rsync\n' >&2
  exit 1
fi

printf '[DEPLOY] Copie de %s vers %s...\n' "$SOURCE" "$DEST"
sudo mkdir -p "$DEST"
sudo rsync -a --chown=root:root "$SOURCE/" "$DEST/"

printf '[OK] Front-end déployé.\n'
