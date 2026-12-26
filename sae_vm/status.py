"""État réel des VM VirtualBox de l'hôte — lecture seule.

Pourquoi ce module : « mes VM sont-elles actives ? » se répond mal en regardant
une fenêtre. La liste du gestionnaire affiche l'état *connu de VirtualBox*, pas la
disponibilité du service : une VM « En cours d'exécution » peut avoir un réseau
arrêté, et une VM « Avortée » ressemble à une VM « Inaccessible » alors que la
cause n'a rien à voir (arrêt brutal contre configuration illisible).

Ce module ne démarre, n'arrête et ne modifie rien : il lit `VBoxManage list vms`,
`showvminfo --machinereadable` et, si on le demande, tente une connexion TCP sur
les redirections SSH. Il signale aussi le cas qui explique la moitié des échecs de
démarrage sous Linux : les modules `kvm` chargés tiennent VT-x, et VirtualBox ne
peut alors démarrer aucune VM, quel que soit son état.
"""
from __future__ import annotations

import re
import socket
from dataclasses import dataclass
from typing import Callable, Sequence

from .runner import VMCommandError, run

LIST_PATTERN = re.compile(r'^"([^"]+)"\s+\{([0-9a-fA-F-]+)\}\s*$')
STATE_PATTERN = re.compile(r'^VMState="([^"]+)"', re.M)
FORWARD_PATTERN = re.compile(r'^Forwarding\((\d+)\)="([^"]+)"', re.M)
HOSTONLY_PATTERN = re.compile(r'^hostonlyadapter(\d+)="([^"]+)"', re.M)
HOSTONLY_NAME_PATTERN = re.compile(r'^Name:\s+(\S+)\s*$', re.M)

# États rendus par `showvminfo` qui méritent une explication : sans cela, on lit un
# mot anglais et on cherche la panne au mauvais endroit.
STATE_NOTES = {
    "running": "en cours d'exécution",
    "poweroff": "arrêtée proprement",
    "aborted": "arrêt brutal (plantage, arrêt forcé, hôte suspendu)",
    "saved": "suspendue, état enregistré",
    "paused": "en pause",
    "inaccessible": "configuration illisible (disque ou instantané manquant)",
}


@dataclass(frozen=True)
class VmStatus:
    """État d'une VM, tel qu'il se lit, pas tel qu'on l'espère."""

    name: str
    state: str
    ssh_ports: tuple[int, ...] = ()
    ssh_ok: bool | None = None
    hostonly: tuple[str, ...] = ()

    @property
    def note(self) -> str:
        return STATE_NOTES.get(self.state, self.state or "état inconnu")

    @property
    def running(self) -> bool:
        return self.state == "running"


def parse_vm_list(output: str) -> list[tuple[str, str]]:
    """`VBoxManage list vms` → [(nom, uuid)].

    La sortie contient aussi des VM enregistrées mais illisibles : elles
    apparaissent ici, et leur état sera demandé séparément. Les ignorer donnerait
    une liste incomplète, donc un diagnostic faux.
    """
    entries: list[tuple[str, str]] = []
    for line in output.splitlines():
        match = LIST_PATTERN.match(line.strip())
        if match:
            entries.append((match.group(1), match.group(2)))
    return entries


def parse_vm_state(output: str) -> str:
    match = STATE_PATTERN.search(output)
    return match.group(1) if match else ""


def parse_forwarding(output: str) -> dict[str, int]:
    """Redirections TCP de la VM → {règle: port hôte}.

    `Forwarding(0)="ssh-server,tcp,127.0.0.1,2222,,22"` : on ne garde que le port
    d'écoute côté hôte, celui sur lequel on peut réellement se connecter. Les
    redirections UDP et les entrées incomplètes sont écartées.
    """
    ports: dict[str, int] = {}
    for match in FORWARD_PATTERN.finditer(output):
        fields = match.group(2).split(",")
        if len(fields) < 6 or fields[1] != "tcp":
            continue
        try:
            port = int(fields[3])
        except ValueError:
            continue
        if 0 < port < 65536:
            ports[fields[0]] = port
    return ports


def kvm_warning(modules: str) -> str | None:
    """Avertissement si un hyperviseur concurrent tient VT-x, sinon None.

    Sur un hôte Linux, `kvm_intel`/`kvm_amd` chargés suffisent à expliquer
    `VERR_VMX_IN_VMX_ROOT_MODE`, même quand aucune VM KVM ne tourne : un compteur
    d'usage à 0 ne prouve donc pas que VT-x est libre. Le message ne dit pas quoi
    faire à la place de l'utilisateur ; il nomme la cause et la commande de
    libération.
    """
    loaded = {line.split()[0] for line in modules.splitlines() if line.strip()}
    for module in ("kvm_intel", "kvm_amd"):
        if module in loaded:
            return (f"{module} est chargé : KVM peut tenir VT-x, et VirtualBox échoue alors "
                    "même sans VM KVM lancée. Arrêter libvirt, puis : "
                    f"sudo modprobe -r {module} kvm. Si l'erreur persiste modules déchargés, "
                    "la cause est ailleurs : machine invitée, KVM compilé dans le noyau, ou "
                    "un autre hyperviseur.")
    return None


def parse_hostonly(output: str) -> tuple[str, ...]:
    """Réseaux host-only référencés par `showvminfo --machinereadable`.

    Une VM branchée sur un réseau absent de l'hôte ne démarre pas : VirtualBox
    refuse avec « les interfaces réseau physiques suivantes n'ont pu être
    trouvées ». L'information est dans la configuration, donc lisible avant
    toute tentative.
    """
    return tuple(match.group(2) for match in HOSTONLY_PATTERN.finditer(output))


def parse_hostonly_names(output: str) -> set[str]:
    """`VBoxManage list hostonlyifs` → noms des réseaux réellement présents."""
    return {match.group(1) for match in HOSTONLY_NAME_PATTERN.finditer(output)}


def list_hostonly(runner: Callable[..., object] = run) -> set[str] | None:
    """Réseaux host-only de l'hôte, ou None si VirtualBox ne répond pas.

    None plutôt qu'un ensemble vide : une liste illisible ne doit pas se
    traduire par « tous les réseaux manquent ».
    """
    result = runner(["VBoxManage", "list", "hostonlyifs"], check=False, capture=True)
    if getattr(result, "returncode", 1) != 0:
        return None
    return parse_hostonly_names(getattr(result, "stdout", "") or "")


def missing_hostonly(rows: Sequence[VmStatus], available: set[str]) -> list[tuple[str, str]]:
    """[(réseau, VM)] des réseaux référencés mais absents de l'hôte."""
    missing: list[tuple[str, str]] = []
    for row in rows:
        for name in row.hostonly:
            if name not in available and (name, row.name) not in missing:
                missing.append((name, row.name))
    return missing


def hostonly_warning(missing: Sequence[tuple[str, str]],
                     *, vboxnetadp_loaded: bool | None = None) -> str:
    """Le message qui évite un aller-retour avec la fenêtre d'erreur du GUI.

    Mesuré : après un déchargement de `vboxnetadp`, `hostonlyif create` échoue sur
    `/dev/vboxnetctl: No such file or directory` et le réseau ne peut pas être
    recréé. Le module manquant est donc nommé, plutôt que découvert à la deuxième
    tentative.
    """
    detail = ", ".join(f"{name} (référencé par {vm})" for name, vm in missing)
    first = missing[0][0]
    message = (f"réseau host-only absent sur l'hôte : {detail}. La VM ne démarrera pas "
               "avant sa création : VBoxManage hostonlyif create, puis "
               f"VBoxManage hostonlyif ipconfig {first} --ip 192.168.56.1 "
               "--netmask 255.255.255.0.")
    if vboxnetadp_loaded is False:
        message += (" Le module vboxnetadp n'est pas chargé : hostonlyif create échouera "
                    "sur /dev/vboxnetctl — sudo modprobe vboxnetadp d'abord.")
    return message


def collect_vms(runner: Callable[..., object] = run) -> list[VmStatus]:
    """Interroge VirtualBox pour chaque VM enregistrée, sans rien modifier."""
    listed = runner(["VBoxManage", "list", "vms"], check=False, capture=True)
    if getattr(listed, "returncode", 0) != 0:
        detail = " ".join(str(getattr(listed, "stderr", "") or "").split())[:200]
        raise VMCommandError(
            "VBoxManage n'a pas répondu" + (f" : {detail}" if detail else "")
            + " — VirtualBox est-il installé, et cette machine en est-elle l'hôte ?"
        )
    statuses: list[VmStatus] = []
    for name, _uuid in parse_vm_list(getattr(listed, "stdout", "") or ""):
        info = runner(["VBoxManage", "showvminfo", name, "--machinereadable"],
                      check=False, capture=True)
        output = getattr(info, "stdout", "") or ""
        state = parse_vm_state(output)
        if getattr(info, "returncode", 0) != 0 and not state:
            state = "inaccessible"
        statuses.append(VmStatus(name, state or "inconnu",
                                 tuple(parse_forwarding(output).values()),
                                 None, parse_hostonly(output)))
    return statuses


def check_ssh(rows: Sequence[VmStatus], *, timeout: float = 1.0,
              connect: Callable[..., object] = socket.create_connection) -> list[VmStatus]:
    """Teste les redirections SSH (127.0.0.1:<port>) et rend de nouvelles lignes.

    Un port ouvert prouve que la VM répond ; un port fermé ne prouve pas qu'elle
    est éteinte (SSH peut être arrêté, ou la redirection absente). La colonne reste
    donc `?` quand aucun port n'est déclaré, plutôt que d'afficher « muette » à
    tort.
    """
    checked: list[VmStatus] = []
    for row in rows:
        if not row.ssh_ports:
            checked.append(row)
            continue
        reachable = False
        for port in row.ssh_ports:
            try:
                connection = connect(("127.0.0.1", port), timeout)
            except OSError:
                continue
            reachable = True
            close = getattr(connection, "close", None)
            if callable(close):
                close()
            break
        checked.append(VmStatus(row.name, row.state, row.ssh_ports, reachable, row.hostonly))
    return checked


def render(rows: Sequence[VmStatus], *, warning: str | None = None,
           warnings: Sequence[str] = ()) -> str:
    """Tableau lisible ; l'état de VirtualBox et la joignabilité restent séparés."""
    if not rows:
        lines = ["Aucune VM VirtualBox enregistrée sur cet hôte."]
    else:
        width = max(len(row.name) for row in rows)
        lines = [f"{'VM'.ljust(width)}  {'état VirtualBox':<14}  SSH     signification"]
        for row in rows:
            ssh = "?" if row.ssh_ok is None else ("répond" if row.ssh_ok else "muet")
            lines.append(f"{row.name.ljust(width)}  {row.state:<14}  {ssh:<7} {row.note}")
    blocks = list(warnings)
    if warning:
        blocks.insert(0, warning)
    for block in blocks:
        lines.extend(["", f"ATTENTION : {block}"])
    return "\n".join(lines)
