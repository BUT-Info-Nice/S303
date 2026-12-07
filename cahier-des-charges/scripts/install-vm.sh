#!/usr/bin/env bash
#
# install-vm.sh — Crée et installe automatiquement les VM VirtualBox
# (client + server) de la SAé S3.01, SANS aucune intervention manuelle,
# grâce à un preseed Debian 12.
#
# Prérequis (machine hôte Linux/macOS) :
#   - VirtualBox >= 7.0        (VBoxManage, VBoxHeadless)
#   - xorriso                  (recompilation de l'ISO préseedée)
#   - wget                     (téléchargement de l'ISO Debian si absente)
#
# Usage :
#   ./install-vm.sh            # installe client + server
#   ./install-vm.sh server     # seulement le serveur
#   ./install-vm.sh client     # seulement le client
#
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PRESEED="${PRESEED:-$SCRIPT_DIR/preseed.cfg}"
BUILD_DIR="${BUILD_DIR:-$SCRIPT_DIR/build}"
VM_DIR="${VM_DIR:-$SCRIPT_DIR/vms}"
ISO="${ISO:-$SCRIPT_DIR/debian-12-netinst-amd64.iso}"
ISO_URL="${ISO_URL:-https://cdimage.debian.org/debian-cd/current/amd64/iso-cd/debian-12.9.0-amd64-netinst.iso}"

HOST_NET="vboxnet0"
HOST_NET_IP="192.168.56.1"

# Spécifications par rôle
declare -A RAM=(   [server]=2048 [client]=3072 )
declare -A CPUS=(  [server]=2    [client]=2 )
declare -A DISK=(  [server]=20480 [client]=30720 )   # Mo
declare -A SSHFWD=( [server]=2222 [client]=2232 )    # TCP 127.0.0.1:<port>

log() { printf '\033[1;34m[install]\033[0m %s\n' "$*"; }
die() { printf '\033[1;31m[erreur]\033[0m %s\n' "$*" >&2; exit 1; }

check_deps() {
  command -v VBoxManage >/dev/null 2>&1 || die "VBoxManage introuvable (installez VirtualBox)."
  command -v xorriso    >/dev/null 2>&1 || die "xorriso introuvable (apt install xorriso)."
}

download_iso() {
  [[ -f "$ISO" ]] && { log "ISO déjà présente : $ISO"; return; }
  command -v wget >/dev/null 2>&1 || die "wget introuvable pour télécharger l'ISO."
  log "Téléchargement de l'ISO Debian 12…"
  wget -q --show-progress -O "$ISO" "$ISO_URL"
}

setup_hostnet() {
  if ! VBoxManage list hostonlyifs | grep -q "$HOST_NET"; then
    log "Création du réseau host-only $HOST_NET ($HOST_NET_IP)…"
    VBoxManage hostonlyif create >/dev/null 2>&1 || true
    VBoxManage hostonlyif ipconfig "$HOST_NET" --ip "$HOST_NET_IP" --netmask 255.255.255.0
  fi
}

# Compile une ISO Debian préseedée pour un rôle donné.
build_seed_iso() {
  local role="$1" work="$BUILD_DIR/iso_$role" out="$BUILD_DIR/debian-12-preseed-$role.iso"
  [[ -f "$out" ]] && { log "ISO préseedée existe déjà : $out"; echo "$out"; return; }
  log "Compilation de l'ISO préseedée ($role)…"
  rm -rf "$work"; mkdir -p "$work"
  xorriso -osirrox on -indev "$ISO" -extract / "$work" >/dev/null 2>&1
  cp "$PRESEED" "$work/preseed.cfg"
  # BIOS (isolinux) : ajout des paramètres au noyau de l'entrée install
  if [[ -f "$work/isolinux/txt.cfg" ]]; then
    sed -i -E "s|^(append .*)|\1 auto=true priority=critical preseed/file=/cdrom/preseed.cfg netcfg/get_hostname=$role|" "$work/isolinux/txt.cfg"
    sed -i -E 's/^default .*/default install/' "$work/isolinux/isolinux.cfg" 2>/dev/null || true
  fi
  # UEFI (grub) : même injection
  if [[ -f "$work/boot/grub/grub.cfg" ]]; then
    sed -i -E "s|(linux .*)|\1 auto=true priority=critical preseed/file=/cdrom/preseed.cfg netcfg/get_hostname=$role|" "$work/boot/grub/grub.cfg"
  fi
  local mbr=/usr/lib/ISOLINUX/isohdpfx.bin
  [[ -f "$mbr" ]] || mbr=/usr/lib/syslinux/mbr/isohdpfx.bin
  [[ -f "$mbr" ]] || die "isohdpfx.bin introuvable (paquet isolinux/syslinux)."
  xorriso -as mkisofs -o "$out" \
    -isohybrid-mbr "$mbr" -c isolinux/boot.cat \
    -b isolinux/isolinux.bin -no-emul-boot -boot-load-size 4 -boot-info-table \
    -eltorito-alt-boot -e boot/grub/efi.img -no-emul-boot -isohybrid-gpt-basdat \
    "$work"
  rm -rf "$work"
  echo "$out"
}

create_vm() {
  local role="$1" name="sae-$role"
  local ram=${RAM[$role]} cpus=${CPUS[$role]} disk=${DISK[$role]} sshport=${SSHFWD[$role]}
  local seed_iso; seed_iso="$(build_seed_iso "$role")"

  if VBoxManage list vms | grep -q "\"$name\""; then
    log "VM $name déjà présente — ignorée."
    return
  fi
  log "Création de la VM $name…"
  VBoxManage createvm --name "$name" --ostype Debian_64 --register --basefolder "$VM_DIR"
  VBoxManage modifyvm "$name" --memory "$ram" --cpus "$cpus" --vram 16 \
    --graphicscontroller vboxvga --firmware bios --boot1 dvd --boot2 disk --boot3 none \
    --nic1 nat --nic2 hostonly --hostonlyadapter2 "$HOST_NET" \
    --audio none --usb off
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

  log "Démarrage (headless) de $name — installation automatique en cours…"
  VBoxManage startvm "$name" --type headless
  log "VM $name démarrée. Installation terminée sans intervention."
  log "  → SSH : ssh -p $sshport sae@127.0.0.1   (mot de passe : sae2026)"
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
  log "Terminé. Configurez ensuite : ./config-vm.sh <server|client|all>"
}

main "$@"
