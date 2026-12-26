#!/usr/bin/env bash
# Restitue les fichiers d'un instantané de sauvegarde d'un client dans un répertoire
# cible, et vérifie que la copie est fidèle. N'écrit jamais dans l'arborescence de
# service : remettre les fichiers en place reste une décision d'exploitant.
#
# Usage: sudo bash tests/provisioning/restore_client_files.sh <compte> [AAAA-MM-JJ|latest] <cible>
# Exemple: sudo bash tests/provisioning/restore_client_files.sh saec81s7 latest /var/tmp/restauration-saec81s7
set -Eeuo pipefail

# Chemins réels par défaut. Les deux variables d'environnement n'existent que pour
# éprouver ce script sur une arborescence synthétique : les valeurs par défaut sont
# les chemins de production, et le contrat vérifie qu'elles restent écrites ici.
CLIENTS_ROOT="${SAE_CLIENTS_ROOT:-/var/backups/sae/clients}"
LIVE_ROOT="${SAE_LIVE_ROOT:-/var/www/sae}"

fail() { printf 'ERREUR: %s\n' "$*" >&2; exit 1; }
pass() { printf 'PASS : %s\n' "$*"; }

ACCOUNT="${1:-}"
SNAPSHOT_INPUT="${2:-latest}"
TARGET="${3:-}"
[[ -n "$ACCOUNT" && -n "$TARGET" ]] \
  || fail "usage : $0 <compte> [AAAA-MM-JJ|latest] <cible>"
[[ "$ACCOUNT" =~ ^saec[0-9]+s[0-9]+$ ]] \
  || fail "compte attendu de la forme saec<client>s<service> (reçu : $ACCOUNT)"
[[ "$SNAPSHOT_INPUT" == "latest" || "$SNAPSHOT_INPUT" =~ ^[0-9]{4}-[0-9]{2}-[0-9]{2}$ ]] \
  || fail "instantané attendu : latest ou une date AAAA-MM-JJ (reçu : $SNAPSHOT_INPUT)"
[[ "${EUID:-$(id -u)}" -eq 0 ]] \
  || fail "exécute ce contrôle avec sudo pour lire l'instantané protégé."

for command in find sort sha256sum stat diff cp mktemp readlink du awk mkdir chmod dirname basename; do
  command -v "$command" >/dev/null 2>&1 || fail "commande requise absente : $command"
done

SPACE="$CLIENTS_ROOT/$ACCOUNT"
[[ -d "$SPACE" ]] || fail "aucun espace de sauvegarde pour $ACCOUNT ($SPACE)."

# L'instantané est lu, jamais modifié : il reste sous l'espace du client, même si
# le chemin donné passe par un lien symbolique.
SOURCE="$SPACE/$SNAPSHOT_INPUT"
SOURCE_REAL="$(readlink -f -- "$SOURCE")" || fail "instantané introuvable : $SOURCE"
SPACE_REAL="$(readlink -f -- "$SPACE")"
case "$SOURCE_REAL" in
  "$SPACE_REAL"/*) ;;
  *) fail "l'instantané doit rester dans l'espace du client (résolu : $SOURCE_REAL)" ;;
esac
[[ -d "$SOURCE_REAL" ]] || fail "le chemin de l'instantané n'est pas un répertoire."

# La cible ne doit jamais être le service en production ni la sauvegarde elle-même :
# une restitution écrit ailleurs, en laissant l'exploitant décider de la remise en place.
case "$TARGET" in
  /*) ;;
  *) fail "la cible doit être un chemin absolu." ;;
esac
LIVE_REAL="$(readlink -f -- "$LIVE_ROOT" 2>/dev/null || printf '%s' "$LIVE_ROOT")"
TARGET_PARENT="$(readlink -f -- "$(dirname -- "$TARGET")")" \
  || fail "répertoire parent de la cible introuvable : $(dirname -- "$TARGET")"
TARGET_REAL="$TARGET_PARENT/$(basename -- "$TARGET")"
[[ "$TARGET_REAL" != "/" ]] || fail "cible refusée : la racine du système."
[[ "$TARGET_REAL" != "$LIVE_REAL" ]] \
  || fail "cible refusée : $TARGET_REAL est l'arborescence de service."
case "$TARGET_REAL" in
  "$LIVE_REAL"/*) fail "cible refusée : $TARGET_REAL est sous l'arborescence de service ($LIVE_REAL)." ;;
  "$CLIENTS_ROOT"/*) fail "cible refusée : la cible ne doit pas être dans l'espace de sauvegarde." ;;
esac
[[ -e "$TARGET_REAL" ]] \
  && fail "cible déjà existante : $TARGET_REAL (donner un répertoire absent, rien n'est écrasé)."

FILES="$(find "$SOURCE_REAL" -type f | wc -l)"
LINKS="$(find "$SOURCE_REAL" -type l | wc -l)"
BYTES="$(du -sb -- "$SOURCE_REAL" | awk '{print $1}')"
printf 'Instantané : %s\nClient : %s\nCible : %s\n' "$SOURCE_REAL" "$ACCOUNT" "$TARGET_REAL"
printf 'Contenu lu : %s fichier(s), %s lien(s), %s octets\n' "$FILES" "$LINKS" "$BYTES"

# Empreintes : type, mode et contenu, pour chaque entrée sous la racine comparée.
empreintes() {
  local root="$1"
  (
    cd -- "$root" || exit 1
    find . -mindepth 1 -print0 | LC_ALL=C sort -z | while IFS= read -r -d '' entry; do
      if [[ -L "$entry" ]]; then
        printf '%s\tlien\t%s\n' "$entry" "$(readlink -- "$entry")"
      elif [[ -d "$entry" ]]; then
        printf '%s\tdossier\t%s\n' "$entry" "$(stat -c '%a' -- "$entry")"
      else
        printf '%s\tfichier\t%s\t%s\n' "$entry" "$(stat -c '%a' -- "$entry")" \
          "$(sha256sum -- "$entry" | cut -d' ' -f1)"
      fi
    done
  )
}

mkdir -p -- "$TARGET_REAL"
chmod 700 -- "$TARGET_REAL"
cp -a -- "$SOURCE_REAL/." "$TARGET_REAL/"
chmod 700 -- "$TARGET_REAL"

BEFORE="$(empreintes "$SOURCE_REAL")"
AFTER="$(empreintes "$TARGET_REAL")"
if diff <(printf '%s\n' "$BEFORE") <(printf '%s\n' "$AFTER") >/tmp/restauration-fichiers.diff 2>&1; then
  pass "empreintes, modes et liens identiques (${FILES} fichier(s), ${LINKS} lien(s), ${BYTES} octets)"
else
  printf 'Différences relevées :\n' >&2
  head -40 /tmp/restauration-fichiers.diff >&2 || true
  fail "la copie diffère de l'instantané."
fi
rm -f -- /tmp/restauration-fichiers.diff

pass "instantané non modifié (lecture seule, hors de l'arborescence de service)"
pass "cible hors de $LIVE_ROOT et hors de $CLIENTS_ROOT"
printf 'Restitution terminée dans %s. Remettre les fichiers en place reste une décision d’exploitant.\n' "$TARGET_REAL"
