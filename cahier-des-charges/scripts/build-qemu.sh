#!/usr/bin/env bash
# Construit et installe QEMU 11.1.4 sans droits administrateur.
# Ne supprime ni l'arbre source, ni l'arbre de build ; make réutilise le cache.
set -euo pipefail

SOURCE_DIR="${QEMU_SOURCE_DIR:-/tmp/qemu-11.1.4-src}"
BUILD_DIR="${QEMU_BUILD_DIR:-/tmp/qemu-11.1.4-build-ready}"
PREFIX="${QEMU_PREFIX:-$HOME/.local/qemu}"
ENV_NAME="${QEMU_ENV_NAME:-qemu-build}"
JOBS="${JOBS:-4}"

log() { printf '\033[1;34m[qemu-build]\033[0m %s\n' "$*" >&2; }
die() { printf '\033[1;31m[qemu-build][ERREUR]\033[0m %s\n' "$*" >&2; exit 1; }
usage() {
  cat <<'EOF'
Usage : ./build-qemu.sh

Construit QEMU 11.1.4 depuis les sources locales, sans sudo ni nettoyage.
Variables : QEMU_SOURCE_DIR, QEMU_BUILD_DIR, QEMU_PREFIX, QEMU_ENV_NAME,
            MICROMAMBA_BIN, JOBS.
EOF
}

if (($#)); then
  case "$1" in
    -h|--help) usage; exit 0 ;;
    *) die "Argument inconnu : $1 (utilisez --help pour l'aide)." ;;
  esac
fi

if [[ -z "${MICROMAMBA_BIN:-}" ]]; then
  if [[ -x "$HOME/.local/bin/micromamba" ]]; then
    MICROMAMBA_BIN="$HOME/.local/bin/micromamba"
  else
    MICROMAMBA_BIN="$(command -v micromamba 2>/dev/null || true)"
  fi
fi
[[ -n "$MICROMAMBA_BIN" ]] || die "micromamba introuvable. Définissez MICROMAMBA_BIN ou installez-le dans ~/.local/bin."
MICROMAMBA_BIN="$(command -v "$MICROMAMBA_BIN" 2>/dev/null || true)"
[[ -x "$MICROMAMBA_BIN" ]] || die "micromamba n'est pas exécutable."

[[ -x "$SOURCE_DIR/configure" ]] || die "Source QEMU introuvable : $SOURCE_DIR/configure (définissez QEMU_SOURCE_DIR)."
command -v cc >/dev/null 2>&1 || die "Compilateur C introuvable (cc)."
command -v make >/dev/null 2>&1 || die "make introuvable."
[[ "$JOBS" =~ ^[1-9][0-9]*$ ]] || die "JOBS doit être un entier positif."

if ! "$MICROMAMBA_BIN" env list | awk -v name="$ENV_NAME" 'NR > 1 && $1 == name { found = 1 } END { exit !found }'; then
  log "Création de l'environnement micromamba $ENV_NAME…"
  "$MICROMAMBA_BIN" create -y -n "$ENV_NAME" -c conda-forge python=3.12 meson ninja
fi

# Les dépendances utilisées pour le build validé, toutes limitées à l'environnement.
log "Vérification/installation des dépendances dans l'environnement $ENV_NAME…"
"$MICROMAMBA_BIN" install -y -n "$ENV_NAME" -c conda-forge \
  python=3.12 meson ninja pkg-config gtk3 libslirp libfdt \
  glib=2.90.0 libglib zlib expat

"$MICROMAMBA_BIN" run -n "$ENV_NAME" \
  pkg-config --modversion glib-2.0 gtk+-3.0 slirp libfdt zlib expat
"$MICROMAMBA_BIN" run -n "$ENV_NAME" pkg-config --cflags gtk+-3.0 >/dev/null
"$MICROMAMBA_BIN" run -n "$ENV_NAME" sh -c '
  config="$CONDA_PREFIX/lib/glib-2.0/include/glibconfig.h"
  test -f "$config" || { echo "glibconfig.h absent : $config" >&2; exit 1; }
  grep -E "GLIB_SIZEOF_(SIZE_T|VOID_P)" "$config"
'

mkdir -p "$BUILD_DIR" "$PREFIX"
cd "$BUILD_DIR"
log "Configuration de QEMU depuis $SOURCE_DIR (préfixe $PREFIX)…"
"$MICROMAMBA_BIN" run -n "$ENV_NAME" "$SOURCE_DIR/configure" \
  --prefix="$PREFIX" \
  --target-list=x86_64-softmmu \
  --disable-docs \
  --disable-download \
  --enable-gtk \
  --enable-slirp \
  --disable-keyring \
  --disable-libkeyutils

log "Compilation avec $JOBS jobs…"
"$MICROMAMBA_BIN" run -n "$ENV_NAME" make -j"$JOBS"
log "Installation dans $PREFIX…"
"$MICROMAMBA_BIN" run -n "$ENV_NAME" make install

[[ -x "$PREFIX/bin/qemu-system-x86_64" ]] || die "qemu-system-x86_64 absent après make install."
[[ -x "$PREFIX/bin/qemu-img" ]] || die "qemu-img absent après make install."
log "Version QEMU :"
"$MICROMAMBA_BIN" run -n "$ENV_NAME" "$PREFIX/bin/qemu-system-x86_64" --version
log "Version qemu-img :"
"$MICROMAMBA_BIN" run -n "$ENV_NAME" "$PREFIX/bin/qemu-img" --version
log "Build terminé. Pour créer uniquement la VM cliente : ./install-vm.sh --qemu client"
