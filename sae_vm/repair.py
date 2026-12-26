"""Remettre VirtualBox en état de démarrer une VM, en une commande.

Deux causes distinctes produisent le **même** message
`VERR_VMX_IN_VMX_ROOT_MODE`, et elles se réparent différemment :

* un module `kvm` chargé tient VT-x : il faut le décharger ;
* un avortement de VM a laissé `vboxdrv` avec l'état « VT-x déjà activé » : le
  décharger et le recharger remet ce compteur à zéro.

Ce module traite la seconde, et seulement elle : il ne touche pas aux modules
`kvm`, pour que l'état de l'hôte reste lisible après coup. Il refuse de
s'exécuter si une VM tourne (le déchargement les arrêterait), recharge les trois
modules dans l'ordre, puis recrée le réseau host-only — que le déchargement de
`vboxnetadp` supprime, cause d'un second échec « interfaces réseau introuvables ».

Sans ce réseau, `sae-client` ne redémarre pas : c'est pourquoi sa recréation fait
partie de la réparation, et non d'une étape séparée qu'on oublie.
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Callable, Sequence

from .config import VMSettings
from .runner import VMCommandError, log, run
from .virtualbox import setup_host_network

MODULES = ("vboxdrv", "vboxnetflt", "vboxnetadp")
KVM_MODULES = ("kvm_intel", "kvm_amd", "kvm")
BLACKLIST_PATH = Path("/etc/modprobe.d/blacklist-kvm.conf")
OPTIONAL = ("vboxpci",)
# L'ordre de déchargement va du plus dépendant au moins dépendant.
UNLOAD_ORDER = ("vboxnetadp", "vboxnetflt", "vboxpci", "vboxdrv")


def vbox_command(argv: Sequence[str]) -> list[str]:
    """`VBoxManage` doit parler au registre de l'utilisateur qui possède les VM.

    Lancé par `sudo`, `VBoxManage` lit le registre de `root` : il ne voit alors
    aucune VM, ni pour lister celles qui tournent, ni pour en démarrer une. Le
    registre est dans `~/.config/VirtualBox` de l'utilisateur graphique.
    """
    user = os.environ.get("SUDO_USER", "")
    if os.geteuid() == 0 and user and user != "root":
        return ["sudo", "-H", "-u", user, "--", *argv]
    return list(argv)


def running_vms(runner: Callable[..., object] = run) -> list[str]:
    """Noms des VM en cours d'exécution (liste vide si VirtualBox ne répond pas)."""
    result = runner(vbox_command(["VBoxManage", "list", "runningvms"]),
                    check=False, capture=True)
    names: list[str] = []
    for line in (getattr(result, "stdout", "") or "").splitlines():
        line = line.strip()
        if line.startswith('"') and '"' in line[1:]:
            names.append(line[1:].split('"', 1)[0])
    return names


def unload_commands() -> list[list[str]]:
    """Commandes de déchargement, dans l'ordre, `vboxpci` toléré absent."""
    return [["modprobe", "-r", module] for module in UNLOAD_ORDER]


def load_command() -> list[str]:
    """`-a` est obligatoire : sans lui, modprobe ne charge que le premier module."""
    return ["modprobe", "-a", *MODULES]


def loaded_modules_reader(reader: Callable[[], set[str]] | None) -> Callable[[], set[str]]:
    """Lecteur de /proc/modules, injectable pour les tests d'ordre."""
    return loaded_modules if reader is None else reader


def loaded_modules(modules_file: Path | None = None) -> set[str]:
    path = Path("/proc/modules") if modules_file is None else Path(modules_file)
    try:
        text = path.read_text(encoding="utf-8")
    except OSError:
        return set()
    return {line.split()[0] for line in text.splitlines() if line.strip()}


def release_kvm(runner: Callable[..., object] = run,
                reader: Callable[[], set[str]] | None = None) -> list[str]:
    """Décharge les modules kvm, qui tiennent VT-x tant qu'ils sont chargés.

    L'ordre va de `kvm_intel`/`kvm_amd` vers `kvm` : ce dernier est référencé par
    les deux premiers et refuse de partir avant eux.
    """
    read = loaded_modules_reader(reader)
    for module in KVM_MODULES:
        runner(["modprobe", "-r", module], check=False, capture=True)
    still = sorted(read() & set(KVM_MODULES))
    if still:
        raise VMCommandError(
            "kvm est encore chargé (" + ", ".join(still) + ") : un processus l'utilise. "
            "Voir « sudo fuser -v /dev/kvm », « pgrep -af 'libvirtd|qemu' », puis "
            "« sudo systemctl mask --now libvirtd.socket libvirtd.service »."
        )
    return ["modules kvm déchargés (VT-x rendu à VirtualBox)"]


def cycle_kvm(runner: Callable[..., object] = run,
              reader: Callable[[], set[str]] | None = None) -> list[str]:
    """Charger puis décharger kvm force `VMXON` puis `VMXOFF` sur chaque cœur.

    C'est le geste qui a débloqué l'hôte le 26/12/2026 : recharger `vboxdrv` ne
    fait pas de `VMXOFF` s'il croit ne pas être en mode racine, alors que le cycle
    kvm, lui, passe par les deux instructions sur chaque processeur.

    Si le `VMXON` est refusé alors qu'aucun module n'est chargé, la sonde échoue
    et le dit : le mode racine est tenu en dessous, seul un redémarrage le rend.
    """
    read = loaded_modules_reader(reader)
    entered = False
    for module in ("kvm_intel", "kvm_amd"):
        result = runner(["modprobe", module], check=False, capture=True)
        if getattr(result, "returncode", 1) == 0:
            entered = True
            break
    for module in KVM_MODULES:
        runner(["modprobe", "-r", module], check=False, capture=True)
    if not entered:
        raise VMCommandError(
            "VT-x refuse un VMXON alors qu'aucun module n'est chargé : le mode racine "
            "est tenu en dessous de Linux. Redémarrer la machine ; si le refus revient "
            "après un démarrage propre, c'est le firmware ou l'hyperviseur du dessus."
        )
    still = sorted(read() & set(KVM_MODULES))
    if still:
        raise VMCommandError(
            "kvm est resté chargé après le cycle (" + ", ".join(still) + ") : "
            "voir « sudo fuser -v /dev/kvm » et masquer libvirtd."
        )
    return ["cycle kvm (VMXON puis VMXOFF sur chaque cœur) : VT-x libéré"]


ROOT_MODE_MARKER = "VERR_VMX_IN_VMX_ROOT_MODE"


def start_vm(name: str, settings: VMSettings, *, kind: str = "gui",
             runner: Callable[..., object] = run,
             reader: Callable[[], set[str]] | None = None,
             require_root: bool = True) -> list[str]:
    """Démarrer une VM, et réparer automatiquement si VT-x est retenu.

    Le refus `VERR_VMX_IN_VMX_ROOT_MODE` est réparable par un cycle kvm suivi d'un
    rechargement de `vboxdrv` ; le faire ici évite de retenir la séquence et de la
    rejouer à la main. Une seule nouvelle tentative : si elle échoue aussi, le
    message de VirtualBox est rendu tel quel plutôt que masqué par une boucle.
    """
    running = runner(vbox_command(["VBoxManage", "list", "runningvms"]),
                     check=False, capture=True)
    if f'"{name}"' in (getattr(running, "stdout", "") or ""):
        return [f"{name} tourne déjà (aucune action)"]

    argv = vbox_command(["VBoxManage", "startvm", name, "--type", kind])
    first = runner(argv, check=False, capture=True)
    if getattr(first, "returncode", 0) == 0:
        return [f"{name} démarrée ({kind})"]

    output = ((getattr(first, "stderr", "") or "") + (getattr(first, "stdout", "") or ""))
    if ROOT_MODE_MARKER not in output:
        if "Could not find a registered machine" in output:
            raise VMCommandError(
                f"VirtualBox ne connaît aucune VM nommée « {name} » dans le registre "
                "consultable. Lancé par sudo, VBoxManage lit le registre de root : "
                "voir « VBoxManage list vms » sans sudo, et le nom exact de la VM."
            )
        raise VMCommandError(
            f"VirtualBox refuse de démarrer {name} : " + " ".join(output.split())[:300]
        )

    if require_root and os.geteuid() != 0:
        raise VMCommandError(
            f"{name} : VT-x est retenu (mode racine). La réparation décharge des modules "
            "du noyau : relancer avec sudo (sudo python3 -m sae_vm start " + name + ")"
        )

    steps = [f"{name} : refus VT-x (mode racine) — réparation automatique"]
    steps.extend(repair(settings, runner=runner, reader=reader,
                        require_root=require_root, cycle=True))
    second = runner(argv, check=False, capture=True)
    if getattr(second, "returncode", 0) != 0:
        detail = " ".join((((getattr(second, "stderr", "") or "")
                           + (getattr(second, "stdout", "") or "")).split()))[:300]
        raise VMCommandError(
            f"{name} : VirtualBox refuse encore après réparation : {detail}"
        )
    steps.append(f"{name} démarrée après réparation")
    return steps


def blacklist_kvm(runner: Callable[..., object] = run,
                  path: Path | None = None) -> list[str]:
    """Écrit la liste noire et reconstruit l'initramfs ; effet au redémarrage."""
    target = BLACKLIST_PATH if path is None else Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text("# VirtualBox tient VT-x : KVM ne doit pas le reprendre.\n"
                      + "".join(f"blacklist {module}\n" for module in KVM_MODULES),
                      encoding="utf-8")
    runner(["update-initramfs", "-u"], check=False, capture=True)
    return [f"liste noire écrite dans {target} (effectif après redémarrage)"]


def repair(settings: VMSettings, *, runner: Callable[..., object] = run,
           reader: Callable[[], set[str]] | None = None, require_root: bool = True,
           unload_kvm: bool = False, cycle: bool = False, blacklist: bool = False,
           blacklist_path: Path | None = None) -> list[str]:
    """Recharge les modules VirtualBox et recrée le réseau host-only.

    Rend la liste des étapes effectuées, dans l'ordre, pour que l'appelant puisse
    la montrer plutôt que la résumer.
    """
    if require_root and os.geteuid() != 0:
        raise VMCommandError(
            "Cette réparation décharge des modules du noyau : la relancer avec sudo "
            "(sudo python3 -m sae_vm repair)."
        )

    busy = running_vms(runner)
    if busy:
        raise VMCommandError(
            "Des VM tournent encore (" + ", ".join(busy) + ") : le déchargement les "
            "arrêterait. Les sauvegarder d'abord (VBoxManage controlvm <nom> savestate) "
            "ou les éteindre, puis relancer."
        )

    read = loaded_modules_reader(reader)
    steps: list[str] = []
    if unload_kvm:
        steps.extend(release_kvm(runner, read))
    if cycle:
        steps.extend(cycle_kvm(runner, read))
    if blacklist:
        steps.extend(blacklist_kvm(runner, blacklist_path))

    # Rien ne doit garder /dev/vboxdrv : sinon `modprobe -r` échoue en silence et
    # le « rechargement » ne recharge rien — l'état périmé survit, et la réparation
    # se contente de le constater. Aucune VM ne tourne à ce stade (vérifié plus haut).
    for process in ("VBoxSVC", "VBoxHeadless"):
        runner(["pkill", "-f", process], check=False, capture=True)
    for command in unload_commands():
        runner(command, check=False, capture=True)
    still_vbox = sorted(read() & set(MODULES))
    if still_vbox:
        raise VMCommandError(
            "Modules VirtualBox toujours chargés après déchargement ("
            + ", ".join(still_vbox) + ") : un processus garde /dev/vboxdrv. "
            "Arrêter les processus VirtualBox (pkill -f 'VBoxSVC|VBoxHeadless'), vérifier "
            "« sudo fuser -v /dev/vboxdrv », puis relancer."
        )
    steps.append("modules VirtualBox déchargés (" + ", ".join(UNLOAD_ORDER) + ")")

    runner(load_command(), check=True, capture=True)
    steps.append("modules rechargés avec -a : " + ", ".join(MODULES))

    present = read()
    missing = [module for module in MODULES if module not in present]
    if missing:
        raise VMCommandError(
            "Modules absents après rechargement : " + ", ".join(missing)
            + " — lancer « sudo /sbin/vboxconfig » et relire son message."
        )
    steps.append("présence vérifiée dans /proc/modules")

    setup_host_network(settings)
    steps.append(f"réseau host-only {settings.hostonly_name} vérifié ({settings.hostonly_ip})")

    runner(["ip", "link", "set", settings.hostonly_name, "up"], check=False, capture=True)
    steps.append(f"{settings.hostonly_name} activé (ip link set up)")
    return steps
