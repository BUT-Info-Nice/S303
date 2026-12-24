#!/usr/bin/env bash
# Déploie l'application DataMining selon son architecture MVC/API actuelle.
# À lancer depuis une checkout du dépôt sur sae-server (sans sudo global).
# Ne modifie pas la configuration Apache, les variables secrètes ni la base SQL.
set -Eeuo pipefail

ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
FRONT_SOURCE="$ROOT/projet/front"
BACK_SOURCE="$ROOT/projet/back"
DEST="${SAE_DEPLOY_ROOT:-/var/www/sae}"
DO_PULL=0
DRY_RUN=0

usage() {
  cat <<'EOF'
Usage: ./deploy.sh [--pull] [--dry-run]

  --pull      Récupère d'abord arena/4e26e35f-s303 avec git pull --ff-only.
  --dry-run   Affiche les copies rsync sans rien écrire.

Déploie projet/front vers <racine>/front et projet/back vers <racine>/back.
La racine par défaut est /var/www/sae; SAE_DEPLOY_ROOT permet de la remplacer
pour une recette isolée. Les tests, le stockage et la configuration locale du
serveur (config.php, database.sql) ne sont pas copiés. Aucune migration SQL,
configuration Apache ou recharge de service n'est exécutée automatiquement.
EOF
}

while (($#)); do
  case "$1" in
    --pull) DO_PULL=1 ;;
    --dry-run) DRY_RUN=1 ;;
    -h|--help) usage; exit 0 ;;
    *) printf '[ERREUR] Option inconnue : %s\n' "$1" >&2; usage >&2; exit 2 ;;
  esac
  shift
done

if ((DO_PULL)); then
  if [[ -n "$(git -C "$ROOT" status --porcelain)" ]]; then
    printf '[ERREUR] La checkout contient des changements locaux; vérifie-les avant --pull.\n' >&2
    exit 1
  fi
  printf '[DEPLOY] Mise à jour de la branche arena/4e26e35f-s303...\n'
  git -C "$ROOT" pull --ff-only origin arena/4e26e35f-s303
fi

for path in "$FRONT_SOURCE" "$BACK_SOURCE"; do
  if [[ ! -d "$path" ]]; then
    printf '[ERREUR] Dossier source introuvable : %s\n' "$path" >&2
    exit 1
  fi
done
if ! command -v rsync >/dev/null 2>&1; then
  printf '[ERREUR] rsync est requis : sudo apt install rsync\n' >&2
  exit 1
fi
if ! command -v sudo >/dev/null 2>&1; then
  printf '[ERREUR] sudo est requis pour écrire sous %s.\n' "$DEST" >&2
  exit 1
fi

if ((!DRY_RUN)) && command -v php >/dev/null 2>&1; then
  printf '[CHECK] Vérification syntaxique des sources PHP...\n'
  while IFS= read -r -d '' file; do
    php -l "$file" >/dev/null || {
      printf '[ERREUR] Syntaxe PHP invalide : %s\n' "$file" >&2
      exit 1
    }
  done < <(find "$BACK_SOURCE" -type f -name '*.php' \
    -not -path "$BACK_SOURCE/vendor/*" -not -path "$BACK_SOURCE/storage/*" -not -path "$BACK_SOURCE/tests/*")
elif ((!DRY_RUN)); then
  printf '[AVERTISSEMENT] PHP CLI absent; lint PHP pré-déploiement ignoré.\n' >&2
fi

RSYNC_FLAGS=(-a --chown=root:root --itemize-changes)
if ((DRY_RUN)); then RSYNC_FLAGS+=(--dry-run); fi

sync_tree() {
  local source="$1" target="$2"
  if ((DRY_RUN)) && [[ ! -d "$target" ]]; then
    printf '[DRY-RUN] Répertoire à créer et à remplir : %s\n' "$target"
    return 0
  fi
  if ((!DRY_RUN)); then sudo install -d -o root -g root "$target"; fi
  sudo rsync "${RSYNC_FLAGS[@]}" "$@"
}

printf '[DEPLOY] Front statique : %s/ -> %s/front/\n' "$FRONT_SOURCE" "$DEST"
sync_tree "$FRONT_SOURCE/" "$DEST/front/"

printf '[DEPLOY] Back-end MVC/API : %s/ -> %s/back/\n' "$BACK_SOURCE" "$DEST/back"
if ((DRY_RUN)) && [[ ! -d "$DEST/back" ]]; then
  printf '[DRY-RUN] Répertoire à créer et à remplir : %s/back\n' "$DEST"
else
  if ((!DRY_RUN)); then sudo install -d -o root -g root "$DEST/back"; fi
  sudo rsync "${RSYNC_FLAGS[@]}" \
    --exclude='/tests/***' \
    --exclude='/storage/***' \
    --exclude='/vendor/***' \
    --exclude='/config/config.php' \
    --exclude='/config/database.sql' \
    "$BACK_SOURCE/" "$DEST/back/"
fi

if ((DRY_RUN)); then
  printf '[OK] Simulation terminée; aucun fichier n’a été modifié.\n'
  exit 0
fi

printf '[CHECK] Vérification syntaxique des fichiers PHP déployés...\n'
if command -v php >/dev/null 2>&1; then
  while IFS= read -r -d '' file; do
    php -l "$file" >/dev/null || {
      printf '[ERREUR] Syntaxe PHP invalide après copie : %s\n' "$file" >&2
      exit 1
    }
  done < <(find "$DEST/back" -type f -name '*.php' \
    -not -path "$DEST/back/vendor/*" -not -path "$DEST/back/storage/*")
  printf '[OK] Syntaxe PHP valide.\n'
fi

printf '[OK] Déploiement des fichiers terminé. Aucun SQL ni service Apache n’a été modifié/rechargé.\n'
printf 'Si la route MVC vient d’être ajoutée, vérifie la configuration Apache existante avant toute recharge.\n'
