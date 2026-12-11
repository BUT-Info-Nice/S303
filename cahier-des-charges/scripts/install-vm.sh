#!/usr/bin/env bash
#
# install-vm.sh — Crée et installe automatiquement les VM VirtualBox
# (client + server) de la SAé S3.01, SANS aucune intervention manuelle,
# grâce à un preseed Debian 12.
#
# Prérequis (machine hôte Linux/macOS) :
#   - VirtualBox >= 7.0        (VBoxManage, VBoxHeadless)
#   - xorriso                  (recompilation de l'ISO préseedée ; extraction locale possible)
#   - wget                     (téléchargement de l'ISO Debian si absente)
# Voir cahier-des-charges/docs/PRESEED_SERVER.md pour l'installation sans root.
#
# Usage :
#   ./install-vm.sh            # installe client + server
#   ./install-vm.sh server     # seulement le serveur
#   ./install-vm.sh client     # seulement le client
#
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# PRESEED reste disponible pour forcer un fichier unique sur les deux rôles.
PRESEED="${PRESEED:-}"
PRESEED_SERVER="${PRESEED_SERVER:-$SCRIPT_DIR/preseed-server.cfg}"
PRESEED_CLIENT="${PRESEED_CLIENT:-$SCRIPT_DIR/preseed.cfg}"
SETUP_SERVER="${SETUP_SERVER:-$SCRIPT_DIR/setup-server.sh}"
DB_SCHEMA="${DB_SCHEMA:-$SCRIPT_DIR/../../projet/back/config/database.sql}"
SEED_ISO=""
BUILD_DIR="${BUILD_DIR:-$SCRIPT_DIR/build}"
VM_DIR="${VM_DIR:-$SCRIPT_DIR/vms}"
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
declare -A SSHFWD=( [server]=2222 [client]=2232 )    # TCP 127.0.0.1:<port>

log() { printf '\033[1;34m[install]\033[0m %s\n' "$*" >&2; }
die() { printf '\033[1;31m[erreur]\033[0m %s\n' "$*" >&2; exit 1; }

# Les arborescences extraites d'une ISO peuvent être en lecture seule.
remove_tree() {
  local path="$1"
  [[ -e "$path" ]] || return 0
  chmod -R u+rwX "$path" 2>/dev/null || true
  rm -rf "$path"
}

check_deps() {
  command -v VBoxManage >/dev/null 2>&1 || die "VBoxManage introuvable (installez VirtualBox)."
  command -v "$XORRISO_BIN" >/dev/null 2>&1 || die "xorriso introuvable. Utilisez 'sudo apt install xorriso' ou l'installation locale sans root décrite dans cahier-des-charges/docs/PRESEED_SERVER.md."
  "$XORRISO_BIN" -version >/dev/null 2>&1 || die "xorriso est présent mais ne démarre pas. Vérifiez ses bibliothèques avec : ldd \"$XORRISO_BIN\"."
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
    log "ISO absente, incomplète ou invalide : téléchargement relancé."
    rm -f "$ISO"
  fi

  command -v wget >/dev/null 2>&1 || die "wget introuvable pour télécharger l'ISO."
  log "Téléchargement de l'ISO Debian 12 (environ 677 Mo)…"
  local tmp="$ISO.part"
  rm -f "$tmp"
  if ! wget --show-progress -O "$tmp" "$ISO_URL"; then
    rm -f "$tmp"
    die "Échec du téléchargement de l'ISO Debian depuis $ISO_URL"
  fi
  if ! iso_is_debian_netinst "$tmp"; then
    rm -f "$tmp"
    die "L'ISO téléchargée est invalide ou incomplète."
  fi
  mv "$tmp" "$ISO"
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

# Compile une ISO Debian préseedée pour un rôle donné.
build_seed_iso() {
  local role="$1"
  local work="$BUILD_DIR/iso_$role" out="$BUILD_DIR/debian-12-preseed-$role.iso"
  local preseed="$PRESEED"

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
  local tmp="$out.part"
  rm -f "$tmp"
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

wait_for_ssh() {
  local name="$1" sshport="$2"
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
    state="$(VBoxManage showvminfo "$name" --machinereadable 2>/dev/null \
      | awk -F= '$1 == "VMState" { gsub(/"/, "", $2); print $2; exit }' || true)"
    [[ "$state" == "running" ]] || die "La VM $name n'est plus en cours d'exécution (état : ${state:-inconnu}). Contrôlez sa console VirtualBox."
    sleep 5
    (( elapsed += 5 ))
    log "SSH pas encore disponible sur $name — ${elapsed}s écoulées, VM toujours active."
  done

  (( ready == 1 )) || die "SSH n'est pas disponible après $timeout secondes. La VM reste allumée ; contrôlez sa console VirtualBox."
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

main() {
  check_deps; download_iso; setup_hostnet
  mkdir -p "$BUILD_DIR" "$VM_DIR"
  local roles=("$@")
  [[ ${#roles[@]} -eq 0 ]] && roles=(server client)
  for r in "${roles[@]}"; do
    [[ "$r" == server || "$r" == client ]] || die "Rôle inconnu : $r (attendu: server|client)"
    create_vm "$r"
  done
  log "Terminé. Le serveur est configuré par le preseed ; pour le poste client : ./config-vm.sh client"
}

main "$@"
