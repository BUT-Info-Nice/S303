from __future__ import annotations

import re
import shlex

from .config import SSHSettings
from .transport import SSHTransport


CLIENT_KEY_COMMAND = r'''
umask 077
mkdir -p ~/.ssh
if [[ ! -f ~/.ssh/sae_client_ed25519 ]]; then
  ssh-keygen -t ed25519 -N "" -f ~/.ssh/sae_client_ed25519 -C "sae-client-to-sae-server"
fi
cat ~/.ssh/sae_client_ed25519.pub
'''

CLIENT_CONFIG_SCRIPT = r'''
set -euo pipefail
server_ts_ip="$1"; key_type="$2"; key_data="$3"
config="$HOME/.ssh/config"; known_hosts="$HOME/.ssh/known_hosts"
umask 077; mkdir -p "$HOME/.ssh"; touch "$known_hosts"
add_host_key() {
  local host="$1"
  grep -qxF "$host $key_type $key_data" "$known_hosts" ||
    printf '%s %s %s\n' "$host" "$key_type" "$key_data" >> "$known_hosts"
}
add_host_key 192.168.56.10
if [[ -f "$config" ]]; then
  awk '/^# BEGIN SAE SERVER FROM CLIENT$/ {skip=1; next} /^# END SAE SERVER FROM CLIENT$/ {skip=0; next} !skip {print}' "$config" > "$config.tmp"
else
  : > "$config.tmp"
fi
cat >> "$config.tmp" <<'CONFIG'

# BEGIN SAE SERVER FROM CLIENT
Host sae-server-vbox
    HostName 192.168.56.10
    User USERNAME
    IdentityFile ~/.ssh/sae_client_ed25519
    IdentitiesOnly yes
    PasswordAuthentication no
CONFIG
if [[ -n "$server_ts_ip" ]]; then
  add_host_key "$server_ts_ip"
  cat >> "$config.tmp" <<CONFIG

Host sae-server-ts
    HostName $server_ts_ip
    User USERNAME
    IdentityFile ~/.ssh/sae_client_ed25519
    IdentitiesOnly yes
    PasswordAuthentication no
CONFIG
fi
printf '\n# END SAE SERVER FROM CLIENT\n' >> "$config.tmp"
mv "$config.tmp" "$config"; chmod 0600 "$config" "$known_hosts"
'''


def configure_client_access(settings: SSHSettings, ssh: SSHTransport) -> None:
    print("[passwordless] client→server : création/vérification de la clé dédiée.")
    result = ssh.ssh(settings.client_port, CLIENT_KEY_COMMAND)
    client_key = result.stdout.strip()
    if not re.fullmatch(r"ssh-ed25519\s+[A-Za-z0-9+/=]+(?:\s+.*)?", client_key):
        raise RuntimeError("La clé publique générée sur sae-client est invalide.")
    ssh.ssh(settings.server_port, "umask 077; mkdir -p ~/.ssh; key=$(cat); "
            "touch ~/.ssh/authorized_keys; grep -qxF \"$key\" ~/.ssh/authorized_keys || "
            "printf '%s\\n' \"$key\" >> ~/.ssh/authorized_keys; "
            "chmod 0700 ~/.ssh; chmod 0600 ~/.ssh/authorized_keys", input_text=client_key + "\n")

    result = ssh.ssh(settings.server_port, "cat /etc/ssh/ssh_host_ed25519_key.pub")
    fields = result.stdout.strip().split()
    if len(fields) < 2 or fields[0] != "ssh-ed25519" or not re.fullmatch(r"[A-Za-z0-9+/=]+", fields[1]):
        raise RuntimeError("Clé d'hôte Ed25519 invalide sur sae-server.")
    server_ts_ip = ssh.ssh(settings.server_port, "tailscale ip -4 2>/dev/null || true",
                           check=False).stdout.strip()
    if not re.fullmatch(r"100\.\d+\.\d+\.\d+", server_ts_ip):
        server_ts_ip = ""

    script = CLIENT_CONFIG_SCRIPT.replace("USERNAME", settings.user)
    command = "bash -s -- " + " ".join(shlex.quote(value) for value in
                                       (server_ts_ip, fields[0], fields[1]))
    ssh.ssh(settings.client_port, command, input_text=script)
    print("[passwordless] Alias client sae-server-vbox et known_hosts configurés.")
