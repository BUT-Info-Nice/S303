"""Command-line interface for SAE VM provisioning."""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

from .installer import InstallOptions, normalize_roles, print_dependency_report, run_install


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

    doctor = commands.add_parser("doctor", help="Vérifier les prérequis de l’hôte, sans rien installer")
    doctor.add_argument("--backend", choices=("virtualbox", "qemu"), default="virtualbox")
    doctor.add_argument("--ca-cert", type=Path, help="Vérifier aussi ce certificat public")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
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
