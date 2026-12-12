#!/usr/bin/env bash
# Configure l'interface LAN privée du poste client QEMU.
# Appelé une seule fois depuis le late_command du preseed QEMU ; les fichiers
# préexistants ne sont jamais écrasés.
set -euo pipefail

LAN_MAC="52:54:00:56:00:11"
LAN_IP="192.168.56.11/24"

write_if_missing() {
  local path="$1" mode="$2" tmp
  if [[ -e "$path" || -L "$path" ]]; then
    echo "[qemu-network] Fichier existant conservé : $path"
    cat >/dev/null
    return 0
  fi
  mkdir -p "$(dirname "$path")"
  tmp="$(mktemp "$(dirname "$path")/.sae-qemu.XXXXXX")"
  cat > "$tmp"
  chmod "$mode" "$tmp"
  if ! ln "$tmp" "$path"; then
    rm -f "$tmp"
    if [[ -e "$path" || -L "$path" ]]; then
      echo "[qemu-network] Fichier créé en parallèle conservé : $path"
      return 0
    fi
    echo "[qemu-network] Impossible d'installer le fichier : $path" >&2
    return 1
  fi
  rm -f "$tmp"
}

if dpkg-query -W -f='${Status}' network-manager 2>/dev/null | grep -q 'install ok installed'; then
  write_if_missing /etc/NetworkManager/system-connections/sae-qemu-lan.nmconnection 0600 <<EOF
[connection]
id=sae-qemu-lan
type=ethernet
uuid=7e4c8ef5-5939-4e5a-b756-000000000011
autoconnect=true

[ethernet]
mac-address=$LAN_MAC

[ipv4]
method=manual
address1=$LAN_IP

[ipv6]
method=disabled
EOF
fi

write_if_missing /usr/local/sbin/sae-qemu-lan-up 0755 <<'EOF'
#!/usr/bin/env bash
set -euo pipefail
expected_mac="52:54:00:56:00:11"
for attempt in {1..60}; do
  for address_file in /sys/class/net/*/address; do
    [[ -r "$address_file" ]] || continue
    IFS= read -r mac < "$address_file" || continue
    [[ "${mac,,}" == "$expected_mac" ]] || continue
    iface="$(basename "${address_file%/address}")"
    ip link set dev "$iface" up
    ip address replace 192.168.56.11/24 dev "$iface"
    exit 0
  done
  sleep 1
done
echo "Interface QEMU $expected_mac introuvable ; réseau privé client non configuré." >&2
exit 1
EOF

write_if_missing /etc/systemd/system/sae-qemu-lan.service 0644 <<'EOF'
[Unit]
Description=Configure le réseau privé QEMU de sae-client
After=NetworkManager.service
Before=network.target

[Service]
Type=oneshot
ExecStart=/usr/local/sbin/sae-qemu-lan-up
RemainAfterExit=yes

[Install]
WantedBy=multi-user.target
EOF

wants=/etc/systemd/system/multi-user.target.wants
mkdir -p "$wants"
link="$wants/sae-qemu-lan.service"
if [[ ! -e "$link" && ! -L "$link" ]]; then
  ln -s ../sae-qemu-lan.service "$link"
fi

echo "[qemu-network] Interface LAN client configurée sur $LAN_IP (MAC $LAN_MAC)."
