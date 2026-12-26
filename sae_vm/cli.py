"""Command-line interface for SAE VM provisioning."""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

from .config import VMSettings
from .installer import InstallOptions, normalize_roles, print_dependency_report, run_install
from .repair import MODULES, repair, start_vm
from .runner import VMCommandError
from .status import (
    check_ssh,
    collect_vms,
    hostonly_warning,
    kvm_warning,
    list_hostonly,
    missing_hostonly,
    render,
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="sae-vm",
        description="Prépare et lance les VM SAE avec VirtualBox ou QEMU.",
    )
    commands = parser.add_subparsers(dest="command", required=True)

    install = commands.add_parser("install", help="Créer ou démarrer une ou plusieurs VM")
    install.add_argument("--backend", choices=("virtualbox", "qemu"), default="virtualbox")
    install.add_argument(
        "--role",
        dest="roles",
        choices=("server", "client"),
        action="append",
        help="Rôle à installer ; répétable. Par défaut : serveur et client.",
    )
    install.add_argument(
        "--ca-cert",
        type=Path,
        help="Certificat public interne à injecter dans la future VM cliente.",
    )
    install.add_argument("--wait-ssh", action="store_true", help="Attendre que SSH réponde après le démarrage")
    install.add_argument("--dry-run", action="store_true", help="Afficher la commande sans démarrer ni modifier de VM")

    status = commands.add_parser(
        "status",
        help="État des VM de l'hôte (lecture seule) : liste, état VirtualBox, SSH répond ou non",
    )
    status.add_argument("--ssh-check", action="store_true",
                        help="Tenter aussi une connexion sur les redirections SSH (127.0.0.1)")
    status.add_argument("--no-kvm-check", action="store_true",
                        help="Ne pas signaler les modules kvm chargés")

    start = commands.add_parser(
        "start",
        help="Démarrer une VM, en réparant automatiquement le mode racine VT-x (sudo)",
    )
    start.add_argument("name", help="Nom de la VM, par exemple sae-client")
    start.add_argument("--type", choices=("gui", "headless"), default="gui")

    repair_command = commands.add_parser(
        "repair",
        help="Recharger les modules VirtualBox et recréer le réseau host-only (à lancer avec sudo)",
    )
    repair_command.add_argument(
        "--dry-run", action="store_true",
        help="Afficher les étapes sans décharger ni recharger de module",
    )
    repair_command.add_argument(
        "--unload-kvm", action="store_true",
        help="Décharger aussi kvm_intel/kvm_amd, qui tiennent VT-x (l'autre cause du même message)",
    )
    repair_command.add_argument(
        "--cycle-kvm", action="store_true",
        help="Charger puis décharger kvm pour forcer VMXOFF sur chaque cœur (débloque VT-x)",
    )
    repair_command.add_argument(
        "--blacklist-kvm", action="store_true",
        help="Écrire /etc/modprobe.d/blacklist-kvm.conf (effectif au prochain redémarrage)",
    )

    doctor = commands.add_parser("doctor", help="Vérifier les prérequis de l’hôte, sans rien installer")
    doctor.add_argument("--backend", choices=("virtualbox", "qemu"), default="virtualbox")
    doctor.add_argument("--ca-cert", type=Path, help="Vérifier aussi ce certificat public")
    return parser


def print_status(*, ssh_check: bool = False, kvm_check: bool = True) -> int:
    """Affiche l'état des VM. Lecture seule : aucun démarrage, aucune modification."""
    warning = None
    modules: str | None = None
    try:
        modules = Path("/proc/modules").read_text(encoding="utf-8")
    except OSError:
        modules = None
    if kvm_check and modules is not None:
        warning = kvm_warning(modules)
    try:
        rows = collect_vms()
    except FileNotFoundError:
        print("ERREUR : VBoxManage introuvable. Cette commande doit tourner sur l'hôte des VM "
              "(la machine qui exécute VirtualBox), pas dans une VM invitée.", file=sys.stderr)
        return 1
    except Exception as error:  # VMCommandError et toute réponse inattendue de VirtualBox
        print(f"ERREUR : {error}", file=sys.stderr)
        return 1
    if ssh_check:
        rows = check_ssh(rows)
    warnings: list[str] = []
    available = list_hostonly()
    if available is not None:
        missing = missing_hostonly(rows, available)
        if missing:
            loaded = None if modules is None else "vboxnetadp" in modules
            warnings.append(hostonly_warning(missing, vboxnetadp_loaded=loaded))
    print(render(rows, warning=warning, warnings=warnings))
    if any(not row.running for row in rows):
        print("\nUne VM non « running » ne sert rien : la démarrer est une action, "
              "pas une lecture — cette commande ne la fait pas.")
    return 0


def print_start(name: str, *, kind: str = "gui") -> int:
    """Un seul essai, puis une réparation, puis un seul nouvel essai."""
    try:
        steps = start_vm(name, VMSettings.from_env(), kind=kind)
    except FileNotFoundError:
        print("ERREUR : VBoxManage introuvable. Cette commande doit tourner sur l'hôte "
              "des VM (la machine qui exécute VirtualBox), pas dans une VM invitée.",
              file=sys.stderr)
        return 1
    except VMCommandError as error:
        print(f"ERREUR : {error}", file=sys.stderr)
        return 1
    for step in steps:
        print(f"  - {step}")
    return 0


def print_repair(*, dry_run: bool = False, unload_kvm: bool = False,
                 cycle: bool = False, blacklist: bool = False) -> int:
    """Remise en état : le message d'erreur de VirtualBox ne dit pas laquelle des deux causes."""
    settings = VMSettings.from_env()
    if dry_run:
        print("Réparation VirtualBox — étapes prévues :")
        print("  1. vérifier qu'aucune VM ne tourne (sinon : arrêt)")
        if unload_kvm:
            print("  1b. décharger kvm_intel, kvm_amd, kvm (VT-x rendu à VirtualBox)")
        if cycle:
            print("  1b'. cycle kvm : VMXON puis VMXOFF sur chaque cœur")
        if blacklist:
            print("  1c. écrire /etc/modprobe.d/blacklist-kvm.conf (redémarrage requis)")
        print("  2. décharger vboxnetadp, vboxnetflt, vboxpci, vboxdrv")
        print("  3. recharger avec -a : " + ", ".join(MODULES))
        print("  4. vérifier leur présence dans /proc/modules")
        print(f"  5. recréer le réseau host-only {settings.hostonly_name} ({settings.hostonly_ip})")
        print(f"  6. ip link set {settings.hostonly_name} up")
        print("\nRien n'a été modifié.")
        return 0
    try:
        steps = repair(settings, unload_kvm=unload_kvm, cycle=cycle, blacklist=blacklist)
    except FileNotFoundError:
        print("ERREUR : VBoxManage introuvable. Cette commande doit tourner sur l'hôte "
              "des VM (la machine qui exécute VirtualBox), pas dans sae-server ni dans "
              "une autre VM invitée.", file=sys.stderr)
        return 1
    except VMCommandError as error:
        print(f"ERREUR : {error}", file=sys.stderr)
        return 1
    print("Réparation VirtualBox :")
    for index, step in enumerate(steps, start=1):
        print(f"  {index}. {step}")
    print("\nDémarrer ensuite une VM : VBoxManage startvm \"sae-client\" --type gui")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        if args.command == "status":
            return print_status(ssh_check=args.ssh_check, kvm_check=not args.no_kvm_check)

        if args.command == "start":
            return print_start(args.name, kind=args.type)

        if args.command == "repair":
            return print_repair(dry_run=args.dry_run, unload_kvm=args.unload_kvm,
                                cycle=args.cycle_kvm, blacklist=args.blacklist_kvm)

        if args.command == "doctor":
            cert = args.ca_cert.resolve() if args.ca_cert else None
            return print_dependency_report(args.backend, cert)

        roles = normalize_roles(args.roles or ())
        cert = args.ca_cert.resolve() if args.ca_cert else None
        options = InstallOptions(
            backend=args.backend,
            roles=roles,
            ca_certificate=cert,
            wait_for_ssh=args.wait_ssh,
            dry_run=args.dry_run,
        )
        return run_install(options)
    except (FileNotFoundError, ValueError) as exc:
        print(f"Erreur : {exc}", file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        print("\nInstallation interrompue par l’utilisateur.", file=sys.stderr)
        return 130


if __name__ == "__main__":
    raise SystemExit(main())
