#!/usr/bin/env bash
#
# config-vm.sh — Vérifie le serveur et configure le client fraîchement installés
# par install-vm.sh, via SSH. Idempotent (peut être relancé).
#
# Prérequis (machine hôte) : ssh. sshpass n'est nécessaire que si la clé SSH
# n'a pas encore été installée par configure-passwordless.sh.
# Identifiants de secours (définis dans les preseed) : 'sae' / 'sae2026'
#
# Le serveur est désormais configuré automatiquement par preseed-server.cfg et
# setup-server.sh. Ce script vérifie uniquement son marqueur de fin ; il ne
# réécrit donc plus la configuration du serveur.
#
# Usage :
#   ./config-vm.sh server     # vérifie la configuration automatique du serveur
#   ./config-vm.sh client     # XFCE, Brave, Kitty, Neovim/NVChad, Thunderbird, FileZilla
#   ./config-vm.sh all        # vérifie le serveur puis configure le client
#   SAE_VM_BACKEND=qemu ./config-vm.sh client  # ports SSH QEMU (3222/3232)
#
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
NVIM_OVERLAY="$SCRIPT_DIR/../client/nvim"
NVIM_CONFIG_VERSION="2026-12-07.1"

USER="sae"; PASS="sae2026"; HOST="127.0.0.1"
VM_BACKEND="${SAE_VM_BACKEND:-virtualbox}"
case "$VM_BACKEND" in
  qemu)
    DEFAULT_SERVER_PORT=3222
    DEFAULT_CLIENT_PORT=3232
    ;;
  virtualbox|vbox)
    VM_BACKEND=virtualbox
    DEFAULT_SERVER_PORT=2222
    DEFAULT_CLIENT_PORT=2232
    ;;
  *)
    printf '[erreur] SAE_VM_BACKEND doit valoir virtualbox ou qemu (reçu : %s).\n' "$VM_BACKEND" >&2
    exit 2
    ;;
esac
declare -A PORT=(
  [server]="${SAE_SERVER_PORT:-$DEFAULT_SERVER_PORT}"
  [client]="${SAE_CLIENT_PORT:-$DEFAULT_CLIENT_PORT}"
)
QEMU_HTTP_PORT="${SAE_QEMU_HTTP_PORT:-8080}"
QEMU_HTTPS_PORT="${SAE_QEMU_HTTPS_PORT:-8443}"

log() { printf '\033[1;32m[config]\033[0m %s\n' "$*"; }
die() { printf '\033[1;31m[erreur]\033[0m %s\n' "$*" >&2; exit 1; }

SSH_OPTS=(-o StrictHostKeyChecking=no -o ConnectTimeout=5)

ssh_vm() {
  local role="$1"
  shift
  local port="${PORT[$role]}"

  if ssh "${SSH_OPTS[@]}" -o BatchMode=yes -p "$port" "$USER@$HOST" true 2>/dev/null; then
    ssh "${SSH_OPTS[@]}" -p "$port" "$USER@$HOST" "$@"
  else
    command -v sshpass >/dev/null 2>&1 \
      || die "Clé SSH absente et sshpass indisponible. Lancez d'abord configure-passwordless.sh."
    sshpass -p "$PASS" ssh "${SSH_OPTS[@]}" -p "$port" "$USER@$HOST" "$@"
  fi
}

scp_vm() {
  local role="$1"
  shift
  local port="${PORT[$role]}"

  if ssh "${SSH_OPTS[@]}" -o BatchMode=yes -p "$port" "$USER@$HOST" true 2>/dev/null; then
    scp "${SSH_OPTS[@]}" -P "$port" "$@"
  else
    command -v sshpass >/dev/null 2>&1 \
      || die "Clé SSH absente et sshpass indisponible. Lancez d'abord configure-passwordless.sh."
    sshpass -p "$PASS" scp "${SSH_OPTS[@]}" -P "$port" "$@"
  fi
}

# Envoie un script dans un fichier temporaire et passe le mot de passe sudo
# séparément sur stdin. Cela évite de mélanger le mot de passe avec le script
# transmis à `sudo -S`, et fonctionne sans pseudo-terminal distant.
ssh_vm_sudo_script() {
  local role="$1" sudo_command="${2:-bash}" remote_script="/tmp/sae-config-${USER}-$$.sh" local_script sudo_password
  local_script="$(mktemp)"
  cat >"$local_script"
  if ! scp_vm "$role" "$local_script" "$USER@$HOST:$remote_script"; then
    rm -f "$local_script"
    return 1
  fi
  rm -f "$local_script"

  if [[ ! -r /dev/tty ]]; then
    ssh_vm "$role" "rm -f '$remote_script'" >/dev/null 2>&1 || true
    die 'Un terminal interactif est requis pour saisir le mot de passe sudo de la VM.'
    return 1
  fi
  printf 'Mot de passe sudo du compte %s dans la VM : ' "$USER" >/dev/tty
  IFS= read -r -s sudo_password </dev/tty || {
    printf '\n' >/dev/tty
    ssh_vm "$role" "rm -f '$remote_script'" >/dev/null 2>&1 || true
    return 1
  }
  printf '\n' >/dev/tty

  local remote_command
  printf -v remote_command 'sudo -S -p "" %s %q; result=$?; rm -f %q; exit $result' \
    "$sudo_command" "$remote_script" "$remote_script"
  if ! printf '%s\n' "$sudo_password" | ssh_vm "$role" "$remote_command"; then
    unset sudo_password
    return 1
  fi
  unset sudo_password
}

wait_ssh() {
  local role="$1"
  local port="${PORT[$role]}"
  log "Attente de SSH sur $HOST:$port…"
  for _ in $(seq 1 60); do
    if ssh_vm "$role" true 2>/dev/null; then
      return 0
    fi
    sleep 3
  done
  die "SSH indisponible après 3 min — vérifiez que la VM '$role' est démarrée."
}

# ---------------------------------------------------------------------------
config_server() {
  wait_ssh server

  if ssh_vm server 'sudo test -f /var/lib/sae-server-configured' 2>/dev/null; then
    log "Serveur déjà configuré par preseed-server.cfg / setup-server.sh."
    if [[ "$VM_BACKEND" == qemu ]]; then
      log "  → http://127.0.0.1:$QEMU_HTTP_PORT/ et https://127.0.0.1:$QEMU_HTTPS_PORT/ (certificat auto-signé)"
      log "  → API : http://127.0.0.1:$QEMU_HTTP_PORT/api"
    else
      log "  → http://192.168.56.10/ et https://192.168.56.10/ (certificat auto-signé)"
      log "  → API : http://192.168.56.10/api"
    fi
    return
  fi

  die "Le marqueur /var/lib/sae-server-configured est absent. Réinstallez sae-server avec install-vm.sh ou terminez setup-server.sh manuellement."
}

# ---------------------------------------------------------------------------
install_nvim_languages() {
  [[ -d "$NVIM_OVERLAY" ]] || { log "Configuration NVChad absente : $NVIM_OVERLAY"; return 1; }

  local archive
  archive="$(mktemp)"
  if ! tar -czf "$archive" -C "$NVIM_OVERLAY" .; then
    rm -f "$archive"
    return 1
  fi

  if ! scp_vm client "$archive" "$USER@$HOST:/tmp/sae-nvim-overlay.tgz"; then
    rm -f "$archive"
    return 1
  fi
  rm -f "$archive"

  if ! ssh_vm_sudo_script client <<EOF
set -euo pipefail
config=/home/sae/.config/nvim

# Ne pas appliquer une configuration NVChad à un éditeur personnalisé non NVChad.
if ! grep -q 'NvChad/NvChad' "\$config/init.lua" 2>/dev/null; then
  echo "[config] Configuration NVChad non détectée — couche linguistique non appliquée."
  rm -f /tmp/sae-nvim-overlay.tgz
  exit 0
fi

if [[ "\$(cat "\$config/.sae-nvim-version" 2>/dev/null || true)" != "$NVIM_CONFIG_VERSION" ]]; then
  backup="\$config.backup.\$(date +%Y%m%d%H%M%S)"
  cp -a "\$config" "\$backup"
  echo "[config] Sauvegarde de la configuration NVChad : \$backup"
fi

tar -xzf /tmp/sae-nvim-overlay.tgz -C "\$config"
printf '%s\\n' "$NVIM_CONFIG_VERSION" > "\$config/.sae-nvim-version"
chown -R sae:sae "\$config"
rm -f /tmp/sae-nvim-overlay.tgz
echo "[config] LSP, formateurs et parsers du SAE configurés."
EOF
  then
    ssh_vm client 'rm -f /tmp/sae-nvim-overlay.tgz' >/dev/null 2>&1 || true
    return 1
  fi
}

# ---------------------------------------------------------------------------
config_client() {
  wait_ssh client
  log "Configuration du CLIENT (poste de travail)…"
  ssh_vm_sudo_script client <<'EOF'
set -euo pipefail
export DEBIAN_FRONTEND=noninteractive

required_packages=(
  xfce4 xfce4-goodies firefox-esr thunderbird filezilla openssh-client openssh-server
  neovim kitty git curl ca-certificates ripgrep unzip
  nodejs npm php-cli php-mbstring php-xml
)
missing_packages=()
for package in "${required_packages[@]}"; do
  if ! dpkg-query -W -f='${Status}' "$package" 2>/dev/null | grep -q 'install ok installed'; then
    missing_packages+=("$package")
  fi
done
if ((${#missing_packages[@]})); then
  echo "[config] Paquets manquants à installer : ${missing_packages[*]}"
  apt-get update -y
  apt-get install -y "${missing_packages[@]}"
else
  echo "[config] Paquets Debian déjà installés : aucune installation apt nécessaire."
fi

# Brave n'est pas disponible dans les dépôts Debian standard.
if ! command -v brave-browser >/dev/null 2>&1; then
  curl -fsSLo /usr/share/keyrings/brave-browser-archive-keyring.gpg \
    https://brave-browser-apt-release.s3.brave.com/brave-browser-archive-keyring.gpg
  curl -fsSLo /etc/apt/sources.list.d/brave-browser-release.sources \
    https://brave-browser-apt-release.s3.brave.com/brave-browser.sources
  chmod 0644 \
    /usr/share/keyrings/brave-browser-archive-keyring.gpg \
    /etc/apt/sources.list.d/brave-browser-release.sources
  apt-get update -y
  apt-get install -y brave-browser
fi

# VSCodium documente pour Debian 12 un dépôt APT .list avec une clé
# Signed-By dédiée, afin de limiter la confiance au dépôt tiers.
if ! command -v codium >/dev/null 2>&1; then
  codium_arch="$(dpkg --print-architecture)"
  case "$codium_arch" in
    amd64|arm64) ;;
    *) echo "[config][ERREUR] Architecture VSCodium non prise en charge : $codium_arch" >&2; exit 1 ;;
  esac
  curl -fsSL https://gitlab.com/paulcarroty/vscodium-deb-rpm-repo/raw/master/pub.gpg \
    | gpg --dearmor --yes -o /usr/share/keyrings/vscodium-archive-keyring.gpg
  printf 'deb [arch=%s signed-by=/usr/share/keyrings/vscodium-archive-keyring.gpg] https://download.vscodium.com/debs vscodium main\n' "$codium_arch" \
    > /etc/apt/sources.list.d/vscodium.list
  chmod 0644 /usr/share/keyrings/vscodium-archive-keyring.gpg \
    /etc/apt/sources.list.d/vscodium.list
  apt-get update -y
  apt-get install -y codium
fi

systemctl set-default graphical.target
echo "[config] Applications système installées : XFCE, Brave, Codium, Kitty, Thunderbird, FileZilla."
EOF

# Neovim récent et NVChad sont installés pour l'utilisateur sae, jamais pour root.
ssh_vm_sudo_script client 'runuser -u sae -- env HOME=/home/sae bash' <<'EOF'
set -euo pipefail
export PATH="$HOME/.local/bin:/usr/local/bin:/usr/bin:/bin"

nvim_is_recent() {
  local version
  version="$(nvim --version 2>/dev/null | awk '/^NVIM v/ { print $2; exit }' || true)"
  [[ -n "$version" ]] || return 1
  awk -v version="${version#v}" 'BEGIN {
    split(version, parts, ".")
    exit !(parts[1] > 0 || parts[2] >= 11)
  }'
}

if ! nvim_is_recent; then
  echo "[config] Installation d'une version récente de Neovim pour sae…"
  case "$(uname -m)" in
    x86_64) nvim_arch=x86_64 ;;
    aarch64|arm64) nvim_arch=arm64 ;;
    *) echo "[config][ERREUR] Architecture Neovim non prise en charge." >&2; exit 1 ;;
  esac

  tmpdir="$(mktemp -d)"
  trap 'rm -rf "$tmpdir"' EXIT
  curl -fsSL \
    "https://github.com/neovim/neovim/releases/latest/download/nvim-linux-$nvim_arch.tar.gz" \
    -o "$tmpdir/neovim.tar.gz"
  tar -xzf "$tmpdir/neovim.tar.gz" -C "$tmpdir"
  nvim_dir="$tmpdir/nvim-linux-$nvim_arch"
  [[ -x "$nvim_dir/bin/nvim" ]] || { echo "Archive Neovim inattendue : $nvim_dir" >&2; exit 1; }
  nvim_version="$("$nvim_dir/bin/nvim" --version | awk '/^NVIM v/ {sub(/^NVIM v/, "", $0); print $1; exit}')"
  [[ -n "$nvim_version" ]] || { echo "Version Neovim introuvable dans l'archive." >&2; exit 1; }
  install -d "$HOME/.local/lib/neovim/$nvim_version" "$HOME/.local/bin"
  cp -a "$nvim_dir/." "$HOME/.local/lib/neovim/$nvim_version/"
  ln -sfn "$HOME/.local/lib/neovim/$nvim_version/bin/nvim" "$HOME/.local/bin/nvim"
  rm -rf "$tmpdir"
  trap - EXIT
fi

if [[ ! -f "$HOME/.config/nvim/init.lua" ]]; then
  # Ne jamais écraser une configuration Neovim déjà personnalisée.
  if [[ -d "$HOME/.config/nvim" ]] && [[ -n "$(ls -A "$HOME/.config/nvim")" ]]; then
    backup="$HOME/.config/nvim.backup.$(date +%Y%m%d%H%M%S)"
    echo "[config] Configuration Neovim existante conservée : $backup"
    mv "$HOME/.config/nvim" "$backup"
  fi
  git clone --depth 1 https://github.com/NvChad/starter "$HOME/.config/nvim"
else
  echo "[config] Configuration Neovim existante conservée."
fi

nvim --version | head -n 1
echo "[config] Neovim/NVChad prêts. Les plugins se téléchargent au premier lancement de nvim."
EOF

  install_nvim_languages
}

# ---------------------------------------------------------------------------
main() {
  local targets=("$@")
  [[ ${#targets[@]} -eq 0 ]] && targets=(server client)
  for t in "${targets[@]}"; do
    case "$t" in
      server) config_server ;;
      client) config_client ;;
      all)    config_server; config_client ;;
      *) die "Cible inconnue : $t (attendu: server|client|all)" ;;
    esac
  done
  log "Configuration terminée."
}

main "$@"
