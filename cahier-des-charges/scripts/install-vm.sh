#!/usr/bin/env bash
#
# install-vm.sh — Prépare une ISO Debian 12 préseedée et crée une VM.
# VirtualBox reste le backend par défaut ; --qemu crée un disque QCOW2 séparé,
# sans toucher aux VM VirtualBox ni aux disques existants.
#
# Prérequis communs : xorriso (sauf reprise d'un disque QEMU existant) et wget
# si l'ISO Debian source est absente. Le QEMU local peut être lancé via micromamba.
# Voir cahier-des-charges/docs/PRESEED_SERVER.md pour les détails sans root.
#
# Usage :
#   ./install-vm.sh                  # VirtualBox : client + serveur
#   ./install-vm.sh client           # VirtualBox : client seulement
#   ./install-vm.sh --qemu client    # QEMU : client seulement, preseedé
#   ./install-vm.sh --qemu server    # QEMU : serveur seulement, réseau NAT
#
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# PRESEED reste disponible pour forcer un fichier unique sur les deux rôles.
PRESEED="${PRESEED:-}"
PRESEED_SERVER="${PRESEED_SERVER:-$SCRIPT_DIR/preseed-server.cfg}"
PRESEED_CLIENT="${PRESEED_CLIENT:-$SCRIPT_DIR/preseed.cfg}"
SETUP_SERVER="${SETUP_SERVER:-$SCRIPT_DIR/setup-server.sh}"
SETUP_CLIENT_QEMU="${SETUP_CLIENT_QEMU:-$SCRIPT_DIR/setup-client-qemu.sh}"
DB_SCHEMA="${DB_SCHEMA:-$SCRIPT_DIR/../../projet/back/config/database.sql}"
# Certificat public de confiance interne, injecté dans les nouvelles VM clientes.
# Par défaut, déposer datamining.sae.fr.crt à côté de ce script ; possibilité
# de fournir un autre chemin avec SAE_TLS_CA_CERT=/chemin/vers/ca.crt.
TLS_CA_CERT="${SAE_TLS_CA_CERT:-$SCRIPT_DIR/datamining.sae.fr.crt}"
SEED_ISO=""
BUILD_DIR="${BUILD_DIR:-$SCRIPT_DIR/build}"
VM_DIR="${VM_DIR:-$SCRIPT_DIR/vms}"
# QEMU images and ISOs are kept separate from VirtualBox artifacts.
QEMU_VM_DIR="${QEMU_VM_DIR:-$SCRIPT_DIR/vms/qemu}"
QEMU_PREFIX="${QEMU_PREFIX:-$HOME/.local/qemu}"
QEMU_BIN="${QEMU_BIN:-$QEMU_PREFIX/bin/qemu-system-x86_64}"
QEMU_IMG_BIN="${QEMU_IMG_BIN:-$QEMU_PREFIX/bin/qemu-img}"
QEMU_ENV_PREFIX="${QEMU_ENV_PREFIX:-$HOME/.local/share/mamba/envs/qemu-build}"
QEMU_ACCEL="${QEMU_ACCEL:-tcg}"
QEMU_SERVER_DISPLAY="${QEMU_SERVER_DISPLAY:-none}"
QEMU_CLIENT_DISPLAY="${QEMU_CLIENT_DISPLAY:-gtk}"
QEMU_LAN_MCAST="${QEMU_LAN_MCAST:-239.192.56.10}"
QEMU_LAN_PORT="${QEMU_LAN_PORT:-12345}"
QEMU_HTTP_PORT="${SAE_QEMU_HTTP_PORT:-8080}"
QEMU_HTTPS_PORT="${SAE_QEMU_HTTPS_PORT:-8443}"
if [[ -z "${MICROMAMBA_BIN:-}" ]]; then
  if [[ -x "$HOME/.local/bin/micromamba" ]]; then
    MICROMAMBA_BIN="$HOME/.local/bin/micromamba"
  else
    MICROMAMBA_BIN="$(command -v micromamba 2>/dev/null || true)"
  fi
fi
ISO="${ISO:-$SCRIPT_DIR/debian-12-netinst-amd64.iso}"
ISO_URL="${ISO_URL:-https://cdimage.debian.org/cdimage/archive/12.15.0/amd64/iso-cd/debian-12.15.0-amd64-netinst.iso}"

# Outils pouvant être extraits localement, sans droits root (voir PRESEED_SERVER.md).
USER_TOOLS="${SAE_VM_TOOLS:-$HOME/.local/share/sae-vm-tools/root}"
if [[ -z "${XORRISO_BIN:-}" ]]; then
  if [[ -x "$USER_TOOLS/usr/bin/xorriso" ]]; then
    XORRISO_BIN="$USER_TOOLS/usr/bin/xorriso"
  else
    XORRISO_BIN="xorriso"
  fi
fi
if [[ -z "${ISOHDPFX_BIN:-}" && -f "$USER_TOOLS/usr/lib/ISOLINUX/isohdpfx.bin" ]]; then
  ISOHDPFX_BIN="$USER_TOOLS/usr/lib/ISOLINUX/isohdpfx.bin"
fi
if [[ "$XORRISO_BIN" == "$USER_TOOLS/"* ]]; then
  export LD_LIBRARY_PATH="$USER_TOOLS/usr/lib/x86_64-linux-gnu:$USER_TOOLS/usr/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
fi

HOST_NET="vboxnet0"
HOST_NET_IP="192.168.56.1"

# Spécifications par rôle
declare -A RAM=(   [server]=2048 [client]=3072 )
declare -A CPUS=(  [server]=2    [client]=2 )
declare -A DISK=(  [server]=20480 [client]=30720 )   # Mo
declare -A SSHFWD=( [server]=2222 [client]=2232 )    # VirtualBox : TCP 127.0.0.1:<port>
declare -A QEMU_SSHFWD=( [server]="${SAE_SERVER_PORT:-3222}" [client]="${SAE_CLIENT_PORT:-3232}" )

log() { printf '\033[1;34m[install]\033[0m %s\n' "$*" >&2; }
die() { printf '\033[1;31m[erreur]\033[0m %s\n' "$*" >&2; exit 1; }

validate_tls_ca_cert() {
  [[ -f "$TLS_CA_CERT" ]] || return 1
  command -v openssl >/dev/null 2>&1 || die "openssl est requis pour valider le certificat interne : $TLS_CA_CERT"
  openssl x509 -in "$TLS_CA_CERT" -noout >/dev/null 2>&1 \
    || die "Certificat TLS illisible : $TLS_CA_CERT"
  openssl x509 -in "$TLS_CA_CERT" -noout -checkend 0 >/dev/null 2>&1 \
    || die "Le certificat TLS est expiré ou invalide : $TLS_CA_CERT"
  openssl x509 -in "$TLS_CA_CERT" -noout -ext subjectAltName 2>/dev/null \
    | grep -Eq 'DNS:datamining\.sae\.fr([,[:space:]]|$)' \
    || die "Le certificat TLS ne couvre pas DNS:datamining.sae.fr : $TLS_CA_CERT"
  openssl x509 -in "$TLS_CA_CERT" -noout -ext basicConstraints 2>/dev/null \
    | grep -q 'CA:TRUE' \
    || die "Le certificat à distribuer doit être une CA de confiance (Basic Constraints CA:TRUE) : $TLS_CA_CERT"
}

# Les arborescences extraites d'une ISO peuvent être en lecture seule.
remove_tree() {
  local path="$1"
  [[ -e "$path" ]] || return 0
  chmod -R u+rwX "$path" 2>/dev/null || true
  rm -rf "$path"
}

check_iso_builder() {
  command -v "$XORRISO_BIN" >/dev/null 2>&1 || die "xorriso introuvable. Utilisez 'sudo apt install xorriso' ou l'installation locale sans root décrite dans cahier-des-charges/docs/PRESEED_SERVER.md."
  "$XORRISO_BIN" -version >/dev/null 2>&1 || die "xorriso est présent mais ne démarre pas. Vérifiez ses bibliothèques avec : ldd \"$XORRISO_BIN\"."
}

check_deps() {
  command -v VBoxManage >/dev/null 2>&1 || die "VBoxManage introuvable (installez VirtualBox)."
  check_iso_builder
}

qemu_run() {
  local binary="$1"
  shift
  if [[ -n "$MICROMAMBA_BIN" && -d "$QEMU_ENV_PREFIX" ]] \
      && command -v "$MICROMAMBA_BIN" >/dev/null 2>&1; then
    "$MICROMAMBA_BIN" run -p "$QEMU_ENV_PREFIX" "$binary" "$@"
  else
    "$binary" "$@"
  fi
}

check_qemu_deps() {
  local resolved
  if [[ ! -x "$QEMU_BIN" ]]; then
    resolved="$(command -v "$QEMU_BIN" 2>/dev/null || true)"
    [[ -n "$resolved" ]] && QEMU_BIN="$resolved"
  fi
  if [[ ! -x "$QEMU_IMG_BIN" ]]; then
    resolved="$(command -v "$QEMU_IMG_BIN" 2>/dev/null || true)"
    [[ -n "$resolved" ]] && QEMU_IMG_BIN="$resolved"
  fi
  [[ -x "$QEMU_BIN" ]] || die "QEMU introuvable : $QEMU_BIN (définissez QEMU_BIN ou installez QEMU dans QEMU_PREFIX)."
  [[ -x "$QEMU_IMG_BIN" ]] || die "qemu-img introuvable : $QEMU_IMG_BIN (définissez QEMU_IMG_BIN ou installez QEMU dans QEMU_PREFIX)."
  qemu_run "$QEMU_BIN" --version >/dev/null 2>&1 \
    || die "QEMU est présent mais ne démarre pas. Vérifiez ses bibliothèques ; définissez MICROMAMBA_BIN et QEMU_ENV_PREFIX si QEMU a été compilé dans un environnement micromamba."
  qemu_run "$QEMU_IMG_BIN" --version >/dev/null 2>&1 \
    || die "qemu-img est présent mais ne démarre pas. Vérifiez ses bibliothèques ; définissez MICROMAMBA_BIN et QEMU_ENV_PREFIX si QEMU a été compilé dans un environnement micromamba."
  local lan_port
  [[ "$QEMU_LAN_PORT" =~ ^[0-9]{1,5}$ ]] || die "QEMU_LAN_PORT doit être compris entre 1024 et 65535."
  lan_port=$((10#$QEMU_LAN_PORT))
  (( lan_port >= 1024 && lan_port <= 65535 )) || die "QEMU_LAN_PORT doit être compris entre 1024 et 65535."
  local -a multicast_octets=()
  local octet
  [[ "$QEMU_LAN_MCAST" =~ ^[0-9]{1,3}(\.[0-9]{1,3}){3}$ ]] \
    || die "QEMU_LAN_MCAST doit être une adresse IPv4 multicast valide."
  IFS='.' read -r -a multicast_octets <<< "$QEMU_LAN_MCAST"
  for octet in "${multicast_octets[@]}"; do
    [[ "$octet" =~ ^[0-9]{1,3}$ ]] && (( 10#$octet <= 255 )) \
      || die "QEMU_LAN_MCAST doit être une adresse IPv4 multicast valide."
  done
  lan_port=$((10#${multicast_octets[0]}))
  (( lan_port >= 224 && lan_port <= 239 )) \
    || die "QEMU_LAN_MCAST doit appartenir à la plage multicast 224.0.0.0/4."
}

# Une simple vérification El Torito ne suffit pas : xorriso peut retourner 0
# même sur un fichier sans système de fichiers ISO9660. -return_with force un
# code non nul dès qu'une commande rencontre une erreur.
iso_is_debian_netinst() {
  local iso="$1"
  [[ -f "$iso" ]] || return 1
  "$XORRISO_BIN" -return_with SORRY 32 -indev "$iso" \
    -lsl /isolinux/isolinux.bin \
    -lsl /isolinux/txt.cfg \
    -lsl /boot/grub/efi.img \
    -lsl /boot/grub/grub.cfg \
    -report_el_torito plain >/dev/null 2>&1
}

download_iso() {
  if iso_is_debian_netinst "$ISO"; then
    log "ISO déjà présente et valide : $ISO"
    return
  fi

  if [[ -f "$ISO" ]]; then
    local archive="$ISO.invalid.$(date +%Y%m%d%H%M%S).$$.iso"
    while [[ -e "$archive" || -L "$archive" ]]; do
      archive="$ISO.invalid.$(date +%Y%m%d%H%M%S).$$.$RANDOM.iso"
    done
    log "ISO absente, incomplète ou invalide : l'originale est conservée sous $archive."
    mv "$ISO" "$archive" || die "Impossible de préserver l'ISO existante avant le téléchargement."
  fi

  command -v wget >/dev/null 2>&1 || die "wget introuvable pour télécharger l'ISO."
  log "Téléchargement de l'ISO Debian 12 (environ 677 Mo)…"
  local tmp="$ISO.part.$$"
  [[ ! -e "$tmp" && ! -L "$tmp" ]] || die "Le fichier temporaire existe déjà et sera conservé : $tmp"
  if ! wget --show-progress -O "$tmp" "$ISO_URL"; then
    rm -f "$tmp"
    die "Échec du téléchargement de l'ISO Debian depuis $ISO_URL"
  fi
  if ! iso_is_debian_netinst "$tmp"; then
    rm -f "$tmp"
    die "L'ISO téléchargée est invalide ou incomplète."
  fi
  if ! ln "$tmp" "$ISO"; then
    rm -f "$tmp"
    die "Une ISO est apparue à $ISO pendant le téléchargement ; elle n'a pas été écrasée."
  fi
  rm -f "$tmp"
}

setup_hostnet() {
  if ! VBoxManage list hostonlyifs | grep -q "$HOST_NET"; then
    log "Création du réseau host-only $HOST_NET ($HOST_NET_IP)…"
    VBoxManage hostonlyif create >/dev/null 2>&1 || true
    VBoxManage hostonlyif ipconfig "$HOST_NET" --ip "$HOST_NET_IP" --netmask 255.255.255.0
  fi
}

# Insère les arguments avant le séparateur "---" : les paramètres placés après
# celui-ci sont destinés au système installé, pas au noyau de l'installeur.
inject_boot_args() {
  local file="$1" pattern="$2" args="$3" tmp
  tmp="$(mktemp)"
  awk -v pattern="$pattern" -v args="$args" '
    $0 ~ pattern {
      if (match($0, /[[:space:]]+---/)) {
        print substr($0, 1, RSTART - 1) " " args " " substr($0, RSTART + 1)
      } else {
        print $0 " " args
      }
      next
    }
    { print }
  ' "$file" > "$tmp"
  cat "$tmp" > "$file"
  rm -f "$tmp"
}

# Ajoute une commande à la fin de la valeur preseed/late_command existante,
# en conservant toutes les commandes présentes dans le preseed source.
append_preseed_late_command() {
  local file="$1" command="$2" tmp
  tmp="$(mktemp)"
  awk -v command="$command" '
    BEGIN { in_late = 0; appended = 0 }
    /^[[:space:]]*d-i[[:space:]]+preseed\/late_command[[:space:]]/ {
      in_late = 1
      if ($0 !~ /\\[[:space:]]*$/) {
        sub(/[[:space:]]*$/, "")
        printf "%s ; %s\n", $0, command
        in_late = 0
        appended = 1
      } else {
        print
      }
      next
    }
    in_late {
      if ($0 ~ /\\[[:space:]]*$/) {
        print
        next
      }
      sub(/[[:space:]]*$/, "")
      printf "%s ; %s\n", $0, command
      in_late = 0
      appended = 1
      next
    }
    { print }
    END {
      if (!appended) print "d-i preseed/late_command string " command
    }
  ' "$file" > "$tmp"
  cat "$tmp" > "$file"
  rm -f "$tmp"
}

# Compile une ISO Debian préseedée pour un rôle donné.
build_seed_iso() {
  local role="$1" backend="${2:-virtualbox}"
  local work="$BUILD_DIR/iso_$role" out="$BUILD_DIR/debian-12-preseed-$role.iso"
  local preseed="$PRESEED"
  if [[ "$backend" == qemu ]]; then
    work="$BUILD_DIR/iso_${role}_qemu"
    out="$BUILD_DIR/debian-12-preseed-$role-qemu.iso"
  fi

  if [[ -z "$preseed" ]]; then
    case "$role" in
      server) preseed="$PRESEED_SERVER" ;;
      client) preseed="$PRESEED_CLIENT" ;;
    esac
  fi

  [[ -f "$preseed" ]] || die "Preseed introuvable pour $role : $preseed"

  local rebuild=1
  if iso_is_debian_netinst "$out"; then
    rebuild=0
  fi
  [[ "$preseed" -nt "$out" ]] && rebuild=1
  [[ "$ISO" -nt "$out" ]] && rebuild=1
  [[ "${BASH_SOURCE[0]}" -nt "$out" ]] && rebuild=1
  if [[ "$role" == "server" ]]; then
    [[ -f "$SETUP_SERVER" ]] || die "Script serveur introuvable : $SETUP_SERVER"
    [[ -f "$DB_SCHEMA" ]] || die "Schéma SQL introuvable : $DB_SCHEMA"
    [[ "$SETUP_SERVER" -nt "$out" ]] && rebuild=1
    [[ "$DB_SCHEMA" -nt "$out" ]] && rebuild=1
  fi
  if [[ "$backend" == "qemu" && "$role" == "client" ]]; then
    [[ -f "$SETUP_CLIENT_QEMU" ]] || die "Script réseau client QEMU introuvable : $SETUP_CLIENT_QEMU"
    [[ "$SETUP_CLIENT_QEMU" -nt "$out" ]] && rebuild=1
  fi
  if [[ "$role" == "client" ]]; then
    if validate_tls_ca_cert; then
      [[ "$TLS_CA_CERT" -nt "$out" ]] && rebuild=1
    else
      log "Certificat public TLS absent ($TLS_CA_CERT) ; la VM cliente ne fera pas confiance automatiquement à https://datamining.sae.fr."
    fi
  fi

  if [[ "$rebuild" -eq 0 ]]; then
    log "ISO préseedée à jour : $out"
    SEED_ISO="$out"
    return
  fi

  log "Compilation de l'ISO préseedée ($role)…"
  remove_tree "$work"
  if ! "$XORRISO_BIN" -return_with SORRY 32 -indev "$ISO" -osirrox on -extract / "$work" >/dev/null; then
    remove_tree "$work"
    die "Échec de l'extraction de l'ISO Debian source."
  fi
  [[ -f "$work/isolinux/isolinux.bin" ]] || die "ISO source incomplète : isolinux/isolinux.bin est absent."
  [[ -f "$work/isolinux/txt.cfg" ]] || die "ISO source incomplète : isolinux/txt.cfg est absent."
  [[ -f "$work/boot/grub/efi.img" ]] || die "ISO source incomplète : boot/grub/efi.img est absent."
  [[ -f "$work/boot/grub/grub.cfg" ]] || die "ISO source incomplète : boot/grub/grub.cfg est absent."

  # Les fichiers restaurés depuis l'ISO conservent leurs permissions en
  # lecture seule. Il faut rendre l'arborescence modifiable avant l'injection.
  chmod -R u+w "$work"

  # install remplace proprement un fichier existant et fixe ses permissions.
  install -m 0644 "$preseed" "$work/preseed.cfg"

  if [[ "$role" == "server" ]]; then
    install -m 0755 "$SETUP_SERVER" "$work/setup-server.sh"
    install -m 0644 "$DB_SCHEMA" "$work/database.sql"
    if [[ "$backend" == qemu ]]; then
      # Les redirections HTTP QEMU arrivent depuis l'interface NAT 10.0.2.0/24.
      append_preseed_late_command "$work/preseed.cfg" \
        "in-target bash -c 'if command -v ufw >/dev/null 2>&1; then ufw allow from 10.0.2.0/24 to any port 80 proto tcp; ufw allow from 10.0.2.0/24 to any port 443 proto tcp; fi' || true"
    fi
  elif [[ "$backend" == "qemu" ]]; then
    install -m 0755 "$SETUP_CLIENT_QEMU" "$work/setup-client-qemu.sh"
    append_preseed_late_command "$work/preseed.cfg" \
      'cp /cdrom/setup-client-qemu.sh /target/tmp/setup-client-qemu.sh; in-target chmod 0700 /tmp/setup-client-qemu.sh; in-target /tmp/setup-client-qemu.sh; in-target rm -f /tmp/setup-client-qemu.sh'
  fi
  if [[ "$role" == "client" ]] && validate_tls_ca_cert; then
    install -m 0644 "$TLS_CA_CERT" "$work/datamining.sae.fr.crt"
    append_preseed_late_command "$work/preseed.cfg" \
      'cp /cdrom/datamining.sae.fr.crt /target/tmp/datamining.sae.fr.crt; in-target install -m 0644 /tmp/datamining.sae.fr.crt /usr/local/share/ca-certificates/datamining.sae.fr.crt; in-target update-ca-certificates; in-target rm -f /tmp/datamining.sae.fr.crt'
    log "Le certificat TLS interne sera approuvé automatiquement dans la VM cliente."
  fi
  # BIOS (isolinux) puis UEFI (GRUB) : mêmes paramètres d'installation.
  local boot_args="auto=true priority=critical preseed/file=/cdrom/preseed.cfg netcfg/get_hostname=sae-$role"
  local domain="local"
  [[ "$role" == "server" ]] && domain="webclient.fr"
  boot_args="$boot_args netcfg/get_domain=$domain"

  if [[ -f "$work/isolinux/txt.cfg" ]]; then
    inject_boot_args "$work/isolinux/txt.cfg" '^[[:space:]]*append ' "$boot_args"
    if [[ -f "$work/isolinux/isolinux.cfg" ]]; then
      sed -i -E 's/^default .*/default install/; s/^timeout .*/timeout 0/' "$work/isolinux/isolinux.cfg"
      grep -q '^timeout ' "$work/isolinux/isolinux.cfg" || printf '\ntimeout 0\n' >> "$work/isolinux/isolinux.cfg"
    fi
  fi
  if [[ -f "$work/boot/grub/grub.cfg" ]]; then
    inject_boot_args "$work/boot/grub/grub.cfg" '^[[:space:]]*linux ' "$boot_args"
    if grep -q '^set timeout=' "$work/boot/grub/grub.cfg"; then
      sed -i -E 's/^set timeout=.*/set timeout=0/' "$work/boot/grub/grub.cfg"
    else
      sed -i '1i set timeout=0' "$work/boot/grub/grub.cfg"
    fi
  fi
  local mbr="${ISOHDPFX_BIN:-/usr/lib/ISOLINUX/isohdpfx.bin}"
  if [[ -z "${ISOHDPFX_BIN:-}" && ! -f "$mbr" ]]; then
    mbr=/usr/lib/syslinux/mbr/isohdpfx.bin
  fi
  [[ -f "$mbr" ]] || die "isohdpfx.bin introuvable. Installez isolinux/syslinux ou extrayez-le localement (voir PRESEED_SERVER.md)."
  local tmp="$out.part.$$"
  [[ ! -e "$tmp" && ! -L "$tmp" ]] || die "Le temporaire existe déjà et sera conservé : $tmp"

  # Le tree extrait et l'ISO de sortie coexistent pendant la compilation.
  # Refuser avant xorriso si l'espace disponible ne permet pas d'écrire une
  # image au moins aussi grande que le tree, avec une marge pour les métadonnées.
  local available_kib tree_kib required_kib available_mib required_mib
  available_kib="$(df -Pk "$BUILD_DIR" | awk 'NR == 2 { print $4 }')"
  tree_kib="$(du -sk "$work" | awk '{ print $1 }')"
  if [[ ! "$available_kib" =~ ^[0-9]+$ || ! "$tree_kib" =~ ^[0-9]+$ ]]; then
    remove_tree "$work"
    die "Impossible d'estimer l'espace disque disponible pour l'ISO préseedée."
  fi
  required_kib=$((tree_kib + 128 * 1024))
  if (( available_kib < required_kib )); then
    available_mib=$((available_kib / 1024))
    required_mib=$((required_kib / 1024))
    remove_tree "$work"
    die "Espace disque insuffisant dans $BUILD_DIR : ${available_mib} Mio libres, environ ${required_mib} Mio requis (marge de 128 Mio incluse). Libérez de l'espace puis relancez l'installation."
  fi

  if ! "$XORRISO_BIN" -as mkisofs -o "$tmp" \
    -isohybrid-mbr "$mbr" -c isolinux/boot.cat \
    -b isolinux/isolinux.bin -no-emul-boot -boot-load-size 4 -boot-info-table \
    -eltorito-alt-boot -e boot/grub/efi.img -no-emul-boot -isohybrid-gpt-basdat \
    "$work"; then
    rm -f "$tmp"
    remove_tree "$work"
    die "Échec de la construction de l'ISO préseedée."
  fi
  if ! iso_is_debian_netinst "$tmp"; then
    rm -f "$tmp"
    remove_tree "$work"
    die "L'ISO préseedée générée est invalide."
  fi
  mv "$tmp" "$out"
  remove_tree "$work"
  SEED_ISO="$out"
}

qemu_vm_pid() {
  local name="$1" pidfile="$QEMU_VM_DIR/$1/qemu.pid"
  local disk="$QEMU_VM_DIR/$1/$1.qcow2" pid cmdline
  [[ -r "$pidfile" ]] || return 1
  IFS= read -r pid < "$pidfile" || return 1
  [[ "$pid" =~ ^[1-9][0-9]*$ ]] || return 1
  kill -0 "$pid" 2>/dev/null || return 1
  if [[ ! -r "/proc/$pid/cmdline" ]]; then
    printf '[erreur] Le PID %s de %s est actif mais invérifiable ; le fichier %s est conservé.\n' \
      "$pid" "$name" "$pidfile" >&2
    return 2
  fi
  cmdline="$(tr '\0' ' ' < "/proc/$pid/cmdline" 2>/dev/null || true)"
  if [[ "$cmdline" != *"$QEMU_BIN"* || "$cmdline" != *"$disk"* ]]; then
    printf '[erreur] Le PID %s indiqué par %s appartient à un processus différent. Le fichier et les données sont conservés.\n' \
      "$pid" "$pidfile" >&2
    return 2
  fi
  printf '%s\n' "$pid"
}

qemu_vm_running() {
  qemu_vm_pid "$1" >/dev/null
}

preserve_stale_qemu_pidfile() {
  local name="$1" pidfile="$QEMU_VM_DIR/$1/qemu.pid" pid_status archive
  local active_pid
  if active_pid="$(qemu_vm_pid "$name")"; then
    die "La VM QEMU $name a démarré en parallèle (PID $active_pid) ; aucun fichier ne sera remplacé."
  else
    pid_status=$?
    (( pid_status == 1 )) || die "Impossible de vérifier l'ancien PID de $name ; ses fichiers sont conservés."
  fi
  [[ -e "$pidfile" || -L "$pidfile" ]] || return 0
  [[ ! -d "$pidfile" || -L "$pidfile" ]] \
    || die "Le chemin du fichier PID est un répertoire et sera conservé : $pidfile"
  archive="$pidfile.stale.$(date +%Y%m%d%H%M%S).$$"
  while [[ -e "$archive" || -L "$archive" ]]; do
    archive="$pidfile.stale.$(date +%Y%m%d%H%M%S).$$.$RANDOM"
  done
  mv "$pidfile" "$archive" || die "Impossible de préserver l'ancien fichier PID : $pidfile"
  log "Ancien fichier PID conservé sous $archive"
}

wait_for_ssh() {
  local name="$1" sshport="$2" backend="${3:-virtualbox}"
  local timeout="${SAE_VM_SSH_TIMEOUT:-2700}"
  local elapsed=0
  local ready=0
  local state

  [[ "$timeout" =~ ^[1-9][0-9]*$ ]] || die "SAE_VM_SSH_TIMEOUT doit être un nombre de secondes positif."
  command -v ssh-keyscan >/dev/null 2>&1 \
    || die "ssh-keyscan introuvable pour attendre la disponibilité du serveur."

  log "Attente de SSH sur $name (127.0.0.1:$sshport), jusqu'à $timeout secondes…"
  while (( elapsed < timeout )); do
    # Tester seulement la présence du serveur SSH. BatchMode=yes serait un
    # faux négatif sur une VM neuve, car il interdit la demande de mot de passe.
    if ssh-keyscan -T 5 -p "$sshport" 127.0.0.1 >/dev/null 2>&1; then
      ready=1
      break
    fi
    if [[ "$backend" == qemu ]]; then
      qemu_vm_running "$name" || die "La VM QEMU $name n'est plus en cours d'exécution. Contrôlez les journaux dans $QEMU_VM_DIR/$name."
      state=running
    else
      state="$(VBoxManage showvminfo "$name" --machinereadable 2>/dev/null \
        | awk -F= '$1 == "VMState" { gsub(/"/, "", $2); print $2; exit }' || true)"
      [[ "$state" == "running" ]] || die "La VM $name n'est plus en cours d'exécution (état : ${state:-inconnu}). Contrôlez sa console VirtualBox."
    fi
    sleep 5
    (( elapsed += 5 ))
    log "SSH pas encore disponible sur $name — ${elapsed}s écoulées, VM toujours active."
  done

  if (( ready != 1 )); then
    if [[ "$backend" == qemu ]]; then
      die "SSH n'est pas disponible après $timeout secondes. La VM QEMU reste allumée ; consultez $QEMU_VM_DIR/$name."
    fi
    die "SSH n'est pas disponible après $timeout secondes. La VM reste allumée ; contrôlez sa console VirtualBox."
  fi
  log "SSH disponible : ssh -p $sshport sae@127.0.0.1"
}

start_vm() {
  local name="$1" sshport="$2"
  local marker="$VM_DIR/$name/.sae-vm-started"
  local state

  state="$(VBoxManage showvminfo "$name" --machinereadable 2>/dev/null \
    | awk -F= '$1 == "VMState" { gsub(/"/, "", $2); print $2; exit }' || true)"

  mkdir -p "$VM_DIR/$name"
  if [[ "$state" == "running" ]]; then
    touch "$marker"
    log "VM $name déjà en cours d'exécution."
  else
    log "Démarrage (headless) de $name — installation automatique en cours…"
    if ! VBoxManage startvm "$name" --type headless; then
      die "Échec du démarrage de $name. Si l'erreur mentionne VT-x/VMX root, un autre hyperviseur (KVM/QEMU, VMware, Hyper-V ou WSL2) utilise la virtualisation matérielle. Arrêtez-le puis relancez ce script : la VM sera conservée."
    fi
    touch "$marker"
  fi

  log "VM $name lancée. Le preseed termine l'installation en arrière-plan ; cela peut prendre plusieurs dizaines de minutes."
  log "  → SSH : ssh -p $sshport sae@127.0.0.1   (mot de passe : sae2026)"
  log "  → Attente de SSH : SAE_VM_SSH_WAIT=1 ./install-vm.sh ${name#sae-}"
}

create_vm() {
  local role="$1"
  local name="sae-$role"
  local ram=${RAM[$role]} cpus=${CPUS[$role]} disk=${DISK[$role]} sshport=${SSHFWD[$role]}
  build_seed_iso "$role"
  local seed_iso="$SEED_ISO"

  if VBoxManage list vms | grep -q "\"$name\""; then
    if [[ -f "$VM_DIR/$name/.sae-vm-started" ]]; then
      if [[ "${SAE_VM_SSH_WAIT:-0}" == "1" ]]; then
        log "VM $name déjà créée et démarrée — contrôle de SSH uniquement."
      else
        log "VM $name déjà créée et démarrée — ignorée."
        return
      fi
    else
      log "VM $name présente mais non démarrée — reprise sans la recréer."
      start_vm "$name" "$sshport"
    fi
    if [[ "${SAE_VM_SSH_WAIT:-0}" == "1" ]]; then
      wait_for_ssh "$name" "$sshport"
    fi
    return
  fi

  log "Création de la VM $name…"
  VBoxManage createvm --name "$name" --ostype Debian_64 --register --basefolder "$VM_DIR"
  VBoxManage modifyvm "$name" --memory "$ram" --cpus "$cpus" --vram 16 \
    --graphicscontroller vboxvga --firmware bios --boot1 dvd --boot2 disk --boot3 none \
    --nic1 nat --nic2 hostonly --hostonlyadapter2 "$HOST_NET" \
    --audio-driver none --usb off
  # Redirection SSH (NAT) vers 127.0.0.1:<sshport>
  VBoxManage modifyvm "$name" --natpf1 "ssh-$role,tcp,127.0.0.1,$sshport,,22"
  # Disque dur
  VBoxManage createhd --filename "$VM_DIR/$name/$name.vdi" --size "$disk" --format VDI
  VBoxManage storagectl "$name" --name "SATA" --add sata --controller IntelAhci
  VBoxManage storageattach "$name" --storagectl "SATA" --port 0 --device 0 --type hdd \
    --medium "$VM_DIR/$name/$name.vdi"
  # ISO préseedée
  VBoxManage storagectl "$name" --name "IDE" --add ide
  VBoxManage storageattach "$name" --storagectl "IDE" --port 0 --device 0 --type dvddrive \
    --medium "$seed_iso"

  start_vm "$name" "$sshport"
  if [[ "${SAE_VM_SSH_WAIT:-0}" == "1" ]]; then
    wait_for_ssh "$name" "$sshport"
  fi
}

validate_qemu_port() {
  local label="$1" port="$2" numeric
  [[ "$port" =~ ^[0-9]{1,5}$ ]] || die "$label doit être un port TCP non privilégié, compris entre 1024 et 65535 (reçu : $port)."
  numeric=$((10#$port))
  (( numeric >= 1024 && numeric <= 65535 )) || die "$label doit être compris entre 1024 et 65535."
}

check_qemu_ports() {
  local role="$1" sshport="${QEMU_SSHFWD[$1]}" port label i
  local ports=("$sshport")
  local labels=("SSH $role")
  if [[ "$role" == server ]]; then
    ports+=("$QEMU_HTTP_PORT" "$QEMU_HTTPS_PORT")
    labels+=("HTTP QEMU" "HTTPS QEMU")
  fi

  for i in "${!ports[@]}"; do
    port="${ports[$i]}"
    label="${labels[$i]}"
    validate_qemu_port "$label" "$port"
    if command -v ss >/dev/null 2>&1 && ss -H -ltn "sport = :$port" 2>/dev/null | grep -q .; then
      die "Le port TCP $port ($label) est déjà utilisé. Fermez l'application concernée ou définissez un port différent (SAE_SERVER_PORT, SAE_CLIENT_PORT, SAE_QEMU_HTTP_PORT, SAE_QEMU_HTTPS_PORT)."
    fi
  done
  if [[ "$role" == server ]]; then
    local ssh_num=$((10#$sshport)) http_num=$((10#$QEMU_HTTP_PORT)) https_num=$((10#$QEMU_HTTPS_PORT))
    (( ssh_num != http_num && ssh_num != https_num && http_num != https_num )) \
      || die "Les ports SSH, HTTP et HTTPS QEMU doivent être différents."
  fi
}

qemu_create_disk() {
  local disk="$1" size_mib="$2" tmp="$1.part.$$"
  [[ ! -e "$tmp" && ! -L "$tmp" ]] || die "Le temporaire existe déjà et sera conservé : $tmp"
  if ! qemu_run "$QEMU_IMG_BIN" create -f qcow2 "$tmp" "${size_mib}M"; then
    [[ -e "$tmp" ]] && rm -f "$tmp"
    die "Échec de création du disque temporaire QEMU ; aucune image existante n'a été modifiée."
  fi
  if ! ln "$tmp" "$disk"; then
    rm -f "$tmp"
    die "Impossible de publier le disque QEMU sans écraser une image existante : $disk"
  fi
  rm -f "$tmp"
}

launch_qemu_vm() {
  local role="$1" name="$2" sshport="$3" disk="$4" seed_iso="${5:-}"
  local ram="${RAM[$role]}" cpus="${CPUS[$role]}" display wan_mac lan_mac
  local user_net serial_log
  local run_dir="$QEMU_VM_DIR/$name"
  local -a args

  if [[ "$role" == server ]]; then
    display="$QEMU_SERVER_DISPLAY"
    wan_mac="52:54:00:56:00:01"
    lan_mac="52:54:00:56:00:10"
    user_net="user,id=wan,hostname=$name,hostfwd=tcp:127.0.0.1:${sshport}-:22,hostfwd=tcp:127.0.0.1:${QEMU_HTTP_PORT}-:80,hostfwd=tcp:127.0.0.1:${QEMU_HTTPS_PORT}-:443"
  else
    display="$QEMU_CLIENT_DISPLAY"
    wan_mac="52:54:00:56:00:02"
    lan_mac="52:54:00:56:00:11"
    user_net="user,id=wan,hostname=$name,hostfwd=tcp:127.0.0.1:${sshport}-:22"
  fi

  serial_log="$run_dir/serial.$(date +%Y%m%d%H%M%S).$$.log"
  [[ ! -e "$serial_log" && ! -L "$serial_log" ]] \
    || die "Le journal série existe déjà et sera conservé : $serial_log"
  preserve_stale_qemu_pidfile "$name"
  args=(
    -name "$name"
    -machine "pc,accel=$QEMU_ACCEL"
    -m "$ram"
    -smp "$cpus"
    -rtc base=utc
    -drive "file=$disk,format=qcow2,if=ide,index=0"
    -netdev "$user_net"
    -device "e1000,netdev=wan,mac=$wan_mac"
    -netdev "socket,id=lan,mcast=$QEMU_LAN_MCAST:$QEMU_LAN_PORT"
    -device "e1000,netdev=lan,mac=$lan_mac"
    -display "$display"
    -vga std
    -serial "file:$serial_log"
    -monitor none
    -pidfile "$run_dir/qemu.pid"
    -daemonize
  )

  if [[ -n "$seed_iso" ]]; then
    args+=(-drive "file=$seed_iso,format=raw,if=ide,index=2,media=cdrom,readonly=on")
    # Premier démarrage sur le CD, puis le disque au redémarrage automatique.
    args+=(-boot order=c,once=d,menu=off)
  else
    args+=(-boot order=c,menu=off)
  fi

  log "Démarrage QEMU de $name (accélération $QEMU_ACCEL, affichage $display)…"
  if ! qemu_run "$QEMU_BIN" "${args[@]}"; then
    die "Échec du démarrage QEMU de $name. Le disque est conservé dans $disk ; consultez les erreurs ci-dessus et $run_dir."
  fi

  local pid
  pid="$(qemu_vm_pid "$name")" \
    || die "QEMU n'a pas laissé de processus actif pour $name. Le disque reste conservé : $disk"
  log "VM QEMU $name lancée (PID $pid)."
  log "  → SSH : ssh -p $sshport sae@127.0.0.1   (mot de passe : sae2026)"
  if [[ "$role" == server ]]; then
    log "  → Web depuis l'hôte : http://127.0.0.1:$QEMU_HTTP_PORT/ et https://127.0.0.1:$QEMU_HTTPS_PORT/"
  fi
  log "  → Journaux QEMU : $run_dir"
}

create_qemu_vm() {
  local role="$1" name="sae-$1" sshport="${QEMU_SSHFWD[$1]}"
  local run_dir="$QEMU_VM_DIR/$name" disk="$QEMU_VM_DIR/$name/$name.qcow2"
  local seed_iso="" pid pid_status=0

  if pid="$(qemu_vm_pid "$name")"; then
    log "VM QEMU $name déjà en cours d'exécution (PID $pid) ; disque conservé."
    if [[ "${SAE_VM_SSH_WAIT:-0}" == "1" ]]; then
      wait_for_ssh "$name" "$sshport" qemu
    fi
    return
  else
    pid_status=$?
    (( pid_status == 1 )) || die "Impossible de vérifier l'état QEMU de $name ; le répertoire et ses fichiers sont conservés."
  fi

  check_qemu_ports "$role"
  if [[ "$role" == client && "$QEMU_CLIENT_DISPLAY" == gtk \
      && -z "${DISPLAY:-}" && -z "${WAYLAND_DISPLAY:-}" ]]; then
    die "L'affichage GTK n'est pas disponible. Lancez depuis une session graphique ou définissez QEMU_CLIENT_DISPLAY=none."
  fi

  mkdir -p "$run_dir"
  if [[ -e "$disk" || -L "$disk" ]]; then
    local disk_info
    disk_info="$(qemu_run "$QEMU_IMG_BIN" info --output=json "$disk" 2>/dev/null)" \
      || die "Le disque QEMU existant est illisible ou invalide : $disk. Il est conservé et ne sera pas recréé."
    grep -Eq '"format"[[:space:]]*:[[:space:]]*"qcow2"' <<< "$disk_info" \
      || die "Le disque existant n'est pas au format QCOW2 attendu : $disk. Il est conservé et ne sera pas recréé."
    log "Disque QEMU existant réutilisé sans modification : $disk"
  else
    mkdir -p "$BUILD_DIR"
    check_iso_builder
    download_iso
    build_seed_iso "$role" qemu
    seed_iso="$SEED_ISO"
    qemu_create_disk "$disk" "${DISK[$role]}"
    log "Disque QEMU créé : $disk (${DISK[$role]} Mio, QCOW2)."
  fi

  launch_qemu_vm "$role" "$name" "$sshport" "$disk" "$seed_iso"
  if [[ "${SAE_VM_SSH_WAIT:-0}" == "1" ]]; then
    wait_for_ssh "$name" "$sshport" qemu
  fi
}

usage() {
  cat <<'EOF'
Usage : ./install-vm.sh [--qemu] [server] [client]

Par défaut, utilise VirtualBox. Sans rôle, installe server et client.
  --qemu     utilise QEMU et des disques QCOW2 séparés de ceux de VirtualBox
  server     installe ou démarre le serveur uniquement
  client     installe ou démarre le poste client uniquement
  -h, --help affiche cette aide

Exemples :
  ./install-vm.sh                  # VirtualBox : serveur + client
  ./install-vm.sh client           # VirtualBox : client
  ./install-vm.sh --qemu server    # QEMU : serveur
  ./install-vm.sh --qemu client    # QEMU : client
  ./install-vm.sh --qemu           # QEMU : serveur + client

Par défaut, les disques QEMU se trouvent dans scripts/vms/qemu/.
EOF
}

main() {
  local backend=virtualbox arg
  local -a roles=()
  while (($#)); do
    arg="$1"
    case "$arg" in
      --qemu)
        backend=qemu
        shift
        ;;
      -h|--help)
        usage
        return 0
        ;;
      server|client)
        roles+=("$arg")
        shift
        ;;
      *)
        die "Argument inconnu : $arg (attendu : --qemu, server ou client)."
        ;;
    esac
  done
  [[ ${#roles[@]} -gt 0 ]] || roles=(server client)

  for arg in "${roles[@]}"; do
    [[ "$arg" == server || "$arg" == client ]] || die "Rôle inconnu : $arg (attendu : server|client)"
  done

  if [[ "$backend" == qemu ]]; then
    check_qemu_deps
    mkdir -p "$QEMU_VM_DIR"
    for arg in "${roles[@]}"; do
      create_qemu_vm "$arg"
    done
    log "Terminé. Pour vérifier/configurer le client : SAE_VM_BACKEND=qemu ./config-vm.sh client"
    log "Réseau privé QEMU : serveur 192.168.56.10, client 192.168.56.11."
  else
    check_deps
    download_iso
    setup_hostnet
    mkdir -p "$BUILD_DIR" "$VM_DIR"
    for arg in "${roles[@]}"; do
      create_vm "$arg"
    done
    log "Terminé. Le serveur est configuré par le preseed ; pour le poste client : ./config-vm.sh client"
  fi
}

main "$@"
