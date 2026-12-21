from __future__ import annotations

import argparse
import platform
import sys
from datetime import datetime

from .application import check_apache, check_architecture
from .context import Context
from .data_services import check_database, check_front_api
from .services import check_network_services
from .system import check_packages, check_services, check_system


def run(api_url: str | None = None) -> int:
    ctx = Context.from_env(api_url)
    print("Vérification non destructive du serveur DataMining")
    print(f"Date : {datetime.now().astimezone().isoformat()} | Hôte : {platform.node() or 'inconnu'} "
          f"| Backend : {ctx.back_dir}")
    print(f"URL API testée : {ctx.api_url}")
    check_system(ctx)
    check_packages(ctx)
    check_services(ctx)
    check_apache(ctx)
    check_architecture(ctx)
    check_front_api(ctx)
    check_database(ctx)
    check_network_services(ctx)
    print(f"\nRésumé : {ctx.passed} OK, {ctx.warnings} attention(s), {ctx.failed} échec(s).")
    if ctx.failed:
        print("Bilan : serveur incomplet ou non conforme sur les contrôles bloquants.")
        return 1
    if ctx.warnings:
        print("Bilan : contrôles bloquants réussis, des points restent à vérifier.")
    else:
        print("Bilan : tous les contrôles automatisés ont réussi.")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Vérification non destructive du serveur SAE.")
    parser.add_argument("api_url", nargs="?", help="URL API à tester")
    args = parser.parse_args(argv)
    try:
        return run(args.api_url)
    except KeyboardInterrupt:
        print("\nVérification interrompue.", file=sys.stderr)
        return 130
    except (OSError, ValueError) as exc:
        print(f"Erreur de vérification : {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
