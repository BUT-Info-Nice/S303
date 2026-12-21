from __future__ import annotations

from pathlib import Path

from .common import SetupState, enable, log, run, write_file

HOSTS = """127.0.0.1       localhost
127.0.1.1       sae-server.webclient.fr sae-server
192.168.56.10   sae-server webclient.fr ns.webclient.fr mail.webclient.fr
::1             localhost ip6-localhost ip6-loopback
ff02::1         ip6-allnodes
ff02::2         ip6-allrouters
"""


def configure_network(state: SetupState) -> None:
    if state.done("network"):
        log("Nom d'hôte et réseau déjà configurés — ignorés.")
        return
    log("Configuration du nom d'hôte et du réseau")
    write_file(Path("/etc/hostname"), "sae-server\n")
    route = run("ip", "-4", "route", "show", "default", check=False).stdout.split()
    default_iface = route[route.index("dev") + 1] if "dev" in route else ""
    hostonly = next((p.name for p in Path("/sys/class/net").glob("*")
                     if p.name not in {"lo", default_iface}), "")
    lines = ["auto lo", "iface lo inet loopback", ""]
    if default_iface:
        lines.extend([f"auto {default_iface}", f"iface {default_iface} inet dhcp", ""])
    if hostonly:
        lines.extend([f"auto {hostonly}", f"iface {hostonly} inet static",
                      "    address 192.168.56.10", "    netmask 255.255.255.0", ""])
    else:
        log("Aucune seconde interface détectée : réseau host-only non configuré.")
    write_file(Path("/etc/hosts"), HOSTS)
    write_file(Path("/etc/network/interfaces"), "\n".join(lines))
    Path("/etc/network/interfaces.d").mkdir(mode=0o755, parents=True, exist_ok=True)
    enable("networking")
    state.mark("network")


def configure_ssh(state: SetupState) -> None:
    if state.done("ssh"):
        log("SSH déjà configuré — ignoré.")
        return
    log("Configuration de SSH")
    write_file(Path("/etc/ssh/sshd_config.d/99-sae-server.conf"),
               "PasswordAuthentication yes\nPubkeyAuthentication yes\nPermitRootLogin no\n"
               "X11Forwarding no\nAllowTcpForwarding yes\n")
    Path("/run/sshd").mkdir(mode=0o755, parents=True, exist_ok=True)
    run("sshd", "-t")
    enable("ssh")
    state.mark("ssh")
