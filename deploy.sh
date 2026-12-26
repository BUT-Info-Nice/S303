#!/usr/bin/env bash
# Déploie l'application DataMining selon son architecture MVC/API actuelle.
# À lancer depuis une checkout du dépôt sur sae-server (sans sudo global).
# Ne modifie pas la configuration Apache, les variables secrètes ni la base SQL.
set -Eeuo pipefail

ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
FRONT_SOURCE="$ROOT/projet/front"
BACK_SOURCE="$ROOT/projet/back"
DEST="${SAE_DEPLOY_ROOT:-/var/www/sae}"
FRONT_DEST="${SAE_FRONT_DEST:-$DEST/front}"
BACK_DEST="${SAE_BACK_DEST:-$DEST/back}"
DO_PULL=0
DRY_RUN=0
SEED_SQL=0

usage() {
  cat <<'EOF'
Usage: ./deploy.sh [--pull] [--dry-run] [--seed-sql]

  --pull      Récupère d'abord la branche courante avec git pull --ff-only.
  --dry-run   Affiche les copies rsync sans rien écrire.
  --seed-sql  Applique le schéma puis les données de démo du compte client à datamining.

Déploie projet/front vers <racine>/front et projet/back vers <racine>/back.
Les destinations par défaut sont /var/www/sae/front et /var/www/sae/back.
SAE_DEPLOY_ROOT remplace la racine; SAE_FRONT_DEST et SAE_BACK_DEST remplacent
une destination individuellement. Tests, stockage et configuration locale du
serveur (config.php, database.sql) ne sont pas copiés. --seed-sql applique le
schéma puis les fixtures générées à datamining. Aucune migration, configuration
Apache ou recharge de service n'est exécutée automatiquement.
EOF
}

while (($#)); do
  case "$1" in
    --pull) DO_PULL=1 ;;
    --dry-run) DRY_RUN=1 ;;
    --seed-sql) SEED_SQL=1 ;;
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
  BRANCH="$(git -C "$ROOT" rev-parse --abbrev-ref HEAD)"
  printf '[DEPLOY] Mise à jour de la branche %s (celle du dossier)...\n' "$BRANCH" >&2
  git -C "$ROOT" pull --ff-only origin "$BRANCH"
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
if ((SEED_SQL)) && [[ ! -f "$BACK_SOURCE/config/database.sql" || ! -f "$BACK_SOURCE/tests/generate_admin_demo_data.php" ]]; then
  printf '[ERREUR] Le schéma SQL ou le générateur de données de démo est introuvable.\n' >&2
  exit 1
fi
if ((SEED_SQL && !DRY_RUN)) && ! command -v mysql >/dev/null 2>&1; then
  printf '[ERREUR] mysql est requis pour --seed-sql.\n' >&2
  exit 1
fi
if ((SEED_SQL && !DRY_RUN)) && ! command -v php >/dev/null 2>&1; then
  printf '[ERREUR] PHP CLI est requis pour générer les factures et services de démonstration.\n' >&2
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

printf '[DEPLOY] Front statique : %s/ -> %s/\n' "$FRONT_SOURCE" "$FRONT_DEST"
sync_tree "$FRONT_SOURCE/" "$FRONT_DEST/"

printf '[DEPLOY] Back-end MVC/API : %s/ -> %s/\n' "$BACK_SOURCE" "$BACK_DEST"
if ((DRY_RUN)) && [[ ! -d "$BACK_DEST" ]]; then
  printf '[DRY-RUN] Répertoire à créer et à remplir : %s\n' "$BACK_DEST"
else
  if ((!DRY_RUN)); then sudo install -d -o root -g root "$BACK_DEST"; fi
  sudo rsync "${RSYNC_FLAGS[@]}" \
    --exclude='/tests/***' \
    --exclude='/storage/***' \
    --exclude='/vendor/***' \
    --exclude='/config/config.php' \
    --exclude='/config/database.sql' \
    "$BACK_SOURCE/" "$BACK_DEST/"
fi

if ((DRY_RUN)); then
  if ((SEED_SQL)); then
    printf '[DRY-RUN] Schéma et fixtures de démonstration seraient appliqués à datamining.\n'
  fi
  printf '[OK] Simulation terminée; aucun fichier ni aucune base n’a été modifié.\n'
  exit 0
fi

printf '[CHECK] Vérification syntaxique des fichiers PHP déployés...\n'
if command -v php >/dev/null 2>&1; then
  while IFS= read -r -d '' file; do
    php -l "$file" >/dev/null || {
      printf '[ERREUR] Syntaxe PHP invalide après copie : %s\n' "$file" >&2
      exit 1
    }
  done < <(find "$BACK_DEST" \
    \( -path "$BACK_DEST/vendor" -o -path "$BACK_DEST/storage" -o -path "$BACK_DEST/storage.pre-link.*" \) -prune -o \
    -type f -name '*.php' -print0)
  printf '[OK] Syntaxe PHP valide.\n'
fi

if ((SEED_SQL)); then
  printf '[SQL] Exécution explicite de %s/config/database.sql (base datamining)...\n' "$BACK_SOURCE"
  printf '[AVERTISSEMENT] Le schéma est créé si absent et les données de démonstration manquantes sont ajoutées; les enregistrements existants ne sont pas réinitialisés.\n'
  sudo mysql < "$BACK_SOURCE/config/database.sql"
  printf '[SQL] Génération des données synthétiques pour le tableau de bord client...\n'
  php "$BACK_SOURCE/tests/generate_admin_demo_data.php" --sql | sudo mysql
  printf '[OK] Schéma et données de démonstration appliqués à datamining.\n'
fi

if ((SEED_SQL)); then
  printf '[OK] Déploiement terminé avec seed SQL. Aucun service Apache n’a été rechargé.\n'
else
  printf '[OK] Déploiement des fichiers terminé. Aucun SQL ni service Apache n’a été modifié/rechargé.\n'
fi
printf 'Si la route MVC vient d’être ajoutée, vérifie la configuration Apache existante avant toute recharge.\n'
