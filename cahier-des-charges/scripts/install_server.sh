#!/usr/bin/env bash
# =============================================================================
# install_server.sh — Installation complète du serveur DataMining dans une VM
#
# Ce script peut être exécuté directement dans la VM :
#   sudo bash install_server.sh
#
# Il installe Git, récupère le projet, installe la pile serveur, déploie
# l'application, initialise la base et démarre les services.
#
# Variables facultatives :
#   SAE_REPO_URL     URL du dépôt Git
#   SAE_REPO_BRANCH  branche à utiliser
#   SAE_PROJECT_DIR  dossier local du projet
# =============================================================================

set -euo pipefail

export DEBIAN_FRONTEND=noninteractive
export APT_LISTCHANGES_FRONTEND=none

REPO_URL="${SAE_REPO_URL:-https://github.com/BUT-Info-Nice/S303.git}"
REPO_BRANCH="${SAE_REPO_BRANCH:-arena/52df4a02-s303}"

log() { printf '\n[install-server] %s\n' "$*"; }
die() { printf '\n[install-server][ERREUR] %s\n' "$*" >&2; exit 1; }

if [[ "${EUID}" -ne 0 ]]; then
  if [[ -n "${BASH_SOURCE[0]:-}" && -f "${BASH_SOURCE[0]}" ]]; then
    exec sudo bash "${BASH_SOURCE[0]}" "$@"
  fi
  die "Exécute ce script avec sudo bash install_server.sh."
fi

# Détermine l'utilisateur non root qui possèdera le clone.
TARGET_USER="${SUDO_USER:-}"
if [[ -z "$TARGET_USER" || "$TARGET_USER" == "root" ]]; then
  if id sae >/dev/null 2>&1; then
    TARGET_USER="sae"
  else
    TARGET_USER="root"
  fi
fi
TARGET_HOME="$(getent passwd "$TARGET_USER" | cut -d: -f6)"
[[ -n "$TARGET_HOME" ]] || die "Utilisateur cible introuvable : $TARGET_USER"

# Si le script est déjà dans le dépôt, on réutilise ce dossier. Sinon, on clone
# le projet dans le home de l'utilisateur cible.
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
if [[ -d "$SCRIPT_DIR/../../projet" && -d "$SCRIPT_DIR/../../.git" ]]; then
  PROJECT_DIR="${SAE_PROJECT_DIR:-$(cd "$SCRIPT_DIR/../.." && pwd)}"
else
  PROJECT_DIR="${SAE_PROJECT_DIR:-$TARGET_HOME/S303}"
fi

# -----------------------------------------------------------------------------
# 1. APT et Git
# -----------------------------------------------------------------------------
log "Correction des dépôts APT et installation de Git"

# L'ISO d'installation Debian ne possède pas de fichier Release. Les dépôts
# cdrom ajoutés par d-i font échouer apt-get update.
while IFS= read -r -d '' source_file; do
  sed -i -E 's/^([[:space:]]*deb(-src)?[[:space:]]+cdrom:)/# SAE CD-ROM désactivé : \1/' "$source_file"
done < <(find /etc/apt -maxdepth 2 -type f \( -name '*.list' -o -name '*.sources' \) -print0)

if command -v git >/dev/null 2>&1; then
  log "Git est déjà installé — étape APT ignorée."
else
  apt-get update -y
  apt-get install -y git ca-certificates
fi

systemctl enable --now ssh

# -----------------------------------------------------------------------------
# 2. Récupération du projet
# -----------------------------------------------------------------------------
log "Récupération du projet dans $PROJECT_DIR"

if [[ -d "$PROJECT_DIR/.git" ]]; then
  log "Dépôt déjà présent : mise à jour de la branche $REPO_BRANCH"
  PROJECT_OWNER="$(stat -c '%U' "$PROJECT_DIR")"
  if [[ "$PROJECT_OWNER" == "root" ]]; then
    git -C "$PROJECT_DIR" fetch origin
    git -C "$PROJECT_DIR" checkout "$REPO_BRANCH"
    git -C "$PROJECT_DIR" pull --ff-only origin "$REPO_BRANCH"
  else
    runuser -u "$PROJECT_OWNER" -- git -C "$PROJECT_DIR" fetch origin
    runuser -u "$PROJECT_OWNER" -- git -C "$PROJECT_DIR" checkout "$REPO_BRANCH"
    runuser -u "$PROJECT_OWNER" -- git -C "$PROJECT_DIR" pull --ff-only origin "$REPO_BRANCH"
  fi
elif [[ -e "$PROJECT_DIR" ]]; then
  die "$PROJECT_DIR existe mais n'est pas un dépôt Git. Choisis un autre dossier avec SAE_PROJECT_DIR."
else
  if [[ "$TARGET_USER" == "root" ]]; then
    GIT_TERMINAL_PROMPT=0 git clone --branch "$REPO_BRANCH" "$REPO_URL" "$PROJECT_DIR"
  else
    runuser -u "$TARGET_USER" -- env GIT_TERMINAL_PROMPT=0 \
      git clone --branch "$REPO_BRANCH" "$REPO_URL" "$PROJECT_DIR"
  fi
fi

SETUP_SCRIPT="$PROJECT_DIR/cahier-des-charges/scripts/setup-server.sh"
SCHEMA_FILE="$PROJECT_DIR/projet/back/config/database.sql"
[[ -f "$SETUP_SCRIPT" ]] || die "Script de configuration introuvable : $SETUP_SCRIPT"
[[ -f "$SCHEMA_FILE" ]] || die "Schéma de base introuvable : $SCHEMA_FILE"

# -----------------------------------------------------------------------------
# 3. Pile serveur
# -----------------------------------------------------------------------------
log "Installation et configuration de la pile serveur"
env SAE_DB_SCHEMA="$SCHEMA_FILE" bash "$SETUP_SCRIPT"

# -----------------------------------------------------------------------------
# 4. TCPDF pour les factures PDF
# -----------------------------------------------------------------------------
log "Installation de TCPDF"

PROJECT_OWNER="$(stat -c '%U' "$PROJECT_DIR")"
if [[ -f "$PROJECT_DIR/projet/back/vendor/tecnickcom/tcpdf/tcpdf.php" ]]; then
  log "TCPDF est déjà installé — étape Composer ignorée."
else
  if [[ "$PROJECT_OWNER" == "root" ]]; then
    (
      cd "$PROJECT_DIR/projet/back"
      if [[ -f composer.json ]]; then
        COMPOSER_ALLOW_SUPERUSER=1 composer install --no-interaction
      else
        COMPOSER_ALLOW_SUPERUSER=1 composer require --no-interaction tecnickcom/tcpdf
      fi
    )
  else
    runuser -u "$PROJECT_OWNER" -- bash -c '
      cd "$1/projet/back"
      if [[ -f composer.json ]]; then
        composer install --no-interaction
      else
        composer require --no-interaction tecnickcom/tcpdf
      fi
    ' bash "$PROJECT_DIR"
  fi
fi

# -----------------------------------------------------------------------------
# 5. Déploiement de l'application
# -----------------------------------------------------------------------------
log "Déploiement du frontend et du backend"

rsync -a --chown=root:root \
  "$PROJECT_DIR/projet/front/" /var/www/sae/front/

rsync -a --chown=root:root --exclude=tests/ --exclude=storage/ \
  "$PROJECT_DIR/projet/back/" /var/www/sae/back/

# Le lien attendu par l'application doit exister après le déploiement.
if [[ ! -e /var/www/sae/back/storage && ! -L /var/www/sae/back/storage ]]; then
  ln -s ../storage /var/www/sae/back/storage
fi

# -----------------------------------------------------------------------------
# 6. Base de données et services
# -----------------------------------------------------------------------------
log "Initialisation de la base et démarrage des services"

enable_now_service() {
  local service="$1"
  if ! systemctl is-enabled --quiet "$service"; then
    systemctl enable "$service"
  fi
  if ! systemctl is-active --quiet "$service"; then
    systemctl start "$service"
  fi
}

for service in mariadb apache2 named postfix dovecot ssh ufw fail2ban chrony rsyslog; do
  enable_now_service "$service"
done

/usr/local/sbin/sae-init-db.sh
log "Services déjà activés et démarrés — aucun redémarrage supplémentaire."

# -----------------------------------------------------------------------------
# 7. Vérifications
# -----------------------------------------------------------------------------
log "Vérification des services"

for service in apache2 mariadb named postfix dovecot ssh ufw fail2ban chrony rsyslog; do
  systemctl is-active --quiet "$service" || die "Le service $service n'est pas actif."
done

if command -v curl >/dev/null 2>&1; then
  if curl -fsS http://127.0.0.1/api/offers >/dev/null; then
    log "API accessible : http://127.0.0.1/api/offers"
  else
    log "Attention : l'API ne répond pas encore. Vérifie /var/log/apache2/sae_error.log."
  fi
fi

log "Installation terminée"
log "Projet : $PROJECT_DIR"
log "Frontend : http://192.168.56.10/"
log "API : http://192.168.56.10/api/offers"
log "phpMyAdmin : http://192.168.56.10/phpmyadmin/"
log "SSH depuis l'hôte : ssh -p 2222 sae@127.0.0.1"
