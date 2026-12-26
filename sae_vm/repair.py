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
OPTIONAL = ("vboxpci",)
# L'ordre de déchargement va du plus dépendant au moins dépendant.
UNLOAD_ORDER = ("vboxnetadp", "vboxnetflt", "vboxpci", "vboxdrv")


def running_vms(runner: Callable[..., object] = run) -> list[str]:
    """Noms des VM en cours d'exécution (liste vide si VirtualBox ne répond pas)."""
    result = runner(["VBoxManage", "list", "runningvms"], check=False, capture=True)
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


def loaded_modules(modules_file: Path | None = None) -> set[str]:
    path = Path("/proc/modules") if modules_file is None else Path(modules_file)
    try:
        text = path.read_text(encoding="utf-8")
    except OSError:
        return set()
    return {line.split()[0] for line in text.splitlines() if line.strip()}


def repair(settings: VMSettings, *, runner: Callable[..., object] = run,
           modules_file: Path | None = None, require_root: bool = True) -> list[str]:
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

    steps: list[str] = []
    for command in unload_commands():
        runner(command, check=False, capture=True)
    steps.append("modules VirtualBox déchargés (" + ", ".join(UNLOAD_ORDER) + ")")

    runner(load_command(), check=True, capture=True)
    steps.append("modules rechargés avec -a : " + ", ".join(MODULES))

    present = loaded_modules(modules_file)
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
