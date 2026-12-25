"""Idempotent commands executed inside the Debian guest via SSH."""

CLIENT_PACKAGES = """#!/usr/bin/env bash
set -euo pipefail
export DEBIAN_FRONTEND=noninteractive
packages=(xfce4 xfce4-goodies firefox-esr thunderbird filezilla openssh-client openssh-server
  neovim kitty git curl ca-certificates ripgrep unzip nodejs npm php-cli php-mbstring php-xml)
missing=()
for package in "${packages[@]}"; do
  if ! dpkg-query -W -f='${Status}' "$package" 2>/dev/null | grep -q 'install ok installed'; then
    missing+=("$package")
  fi
done
if ((${#missing[@]})); then apt-get update -y; apt-get install -y "${missing[@]}"; fi
if ! command -v brave-browser >/dev/null 2>&1; then
  curl -fsSLo /usr/share/keyrings/brave-browser-archive-keyring.gpg \\
    https://brave-browser-apt-release.s3.brave.com/brave-browser-archive-keyring.gpg
  curl -fsSLo /etc/apt/sources.list.d/brave-browser-release.sources \\
    https://brave-browser-apt-release.s3.brave.com/brave-browser.sources
  chmod 0644 /usr/share/keyrings/brave-browser-archive-keyring.gpg \\
    /etc/apt/sources.list.d/brave-browser-release.sources
  apt-get update -y; apt-get install -y brave-browser
fi
if ! command -v codium >/dev/null 2>&1; then
  arch="$(dpkg --print-architecture)"
  case "$arch" in amd64|arm64) ;; *) echo "Architecture VSCodium non prise en charge : $arch" >&2; exit 1;; esac
  curl -fsSL https://gitlab.com/paulcarroty/vscodium-deb-rpm-repo/raw/master/pub.gpg \\
    | gpg --dearmor --yes -o /usr/share/keyrings/vscodium-archive-keyring.gpg
  printf 'deb [arch=%s signed-by=/usr/share/keyrings/vscodium-archive-keyring.gpg] https://download.vscodium.com/debs vscodium main\\n' "$arch" \\
    > /etc/apt/sources.list.d/vscodium.list
  chmod 0644 /usr/share/keyrings/vscodium-archive-keyring.gpg /etc/apt/sources.list.d/vscodium.list
  apt-get update -y; apt-get install -y codium
fi
systemctl set-default graphical.target
"""

NVIM_USER = r"""#!/usr/bin/env bash
set -euo pipefail
export PATH="$HOME/.local/bin:/usr/local/bin:/usr/bin:/bin"
nvim_is_recent() {
  local version
  version="$(nvim --version 2>/dev/null | awk '/^NVIM v/ { print $2; exit }' || true)"
  [[ -n "$version" ]] || return 1
  awk -v version="${version#v}" 'BEGIN { split(version, p, "."); exit !(p[1] > 0 || p[2] >= 11) }'
}
if ! nvim_is_recent; then
  case "$(uname -m)" in x86_64) arch=x86_64;; aarch64|arm64) arch=arm64;; *) exit 1;; esac
  temp="$(mktemp -d)"; trap 'rm -rf "$temp"' EXIT
  curl -fsSL "https://github.com/neovim/neovim/releases/latest/download/nvim-linux-$arch.tar.gz" -o "$temp/nvim.tgz"
  tar -xzf "$temp/nvim.tgz" -C "$temp"
  source="$temp/nvim-linux-$arch"; version="$("$source/bin/nvim" --version | awk '/^NVIM v/ {sub(/^NVIM v/, "", $0); print $1; exit}')"
  [[ -n "$version" ]] || exit 1
  install -d "$HOME/.local/lib/neovim/$version" "$HOME/.local/bin"
  cp -a "$source/." "$HOME/.local/lib/neovim/$version/"
  ln -sfn "$HOME/.local/lib/neovim/$version/bin/nvim" "$HOME/.local/bin/nvim"
fi
if [[ ! -f "$HOME/.config/nvim/init.lua" ]]; then
  if [[ -d "$HOME/.config/nvim" ]] && [[ -n "$(ls -A "$HOME/.config/nvim")" ]]; then
    mv "$HOME/.config/nvim" "$HOME/.config/nvim.backup.$(date +%Y%m%d%H%M%S)"
  fi
  git clone --depth 1 https://github.com/NvChad/starter "$HOME/.config/nvim"
fi
"""

APPLY_NVIM_OVERLAY = r"""#!/usr/bin/env bash
set -euo pipefail
config=/home/sae/.config/nvim
if ! grep -q 'NvChad/NvChad' "$config/init.lua" 2>/dev/null; then
  echo 'NVChad absent : overlay non appliqué.'; rm -f /tmp/sae-nvim-overlay.tgz; exit 0
fi
version=VERSION_PLACEHOLDER
if [[ "$(cat "$config/.sae-nvim-version" 2>/dev/null || true)" != "$version" ]]; then
  backup="$config.backup.$(date +%Y%m%d%H%M%S)"; cp -a "$config" "$backup"
fi
tar -xzf /tmp/sae-nvim-overlay.tgz -C "$config"
printf '%s\n' "$version" > "$config/.sae-nvim-version"
chown -R sae:sae "$config"; rm -f /tmp/sae-nvim-overlay.tgz
"""
