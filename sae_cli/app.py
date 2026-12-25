from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import __version__
from .client import ClientActions
from .config import Settings
from .docs import architecture_summary, document_inventory
from .host import HostActions
from .runtime import CommandError, Runtime
from .server import ServerActions
from .sql_questions import sql_questions_menu
from .schema_guide import schema_guide_menu
from .mvc_guide import mvc_guide_menu
from .admin_token_guide import admin_token_guide


class Application:
    def __init__(self, settings: Settings | None = None):
        self.settings = settings or Settings.from_env()
        self.runtime = Runtime(self.settings)
        self.client = ClientActions(self.settings, self.runtime)
        self.host = HostActions(self.settings, self.runtime)
        self.server = ServerActions(self.settings, self.runtime)

    def header(self) -> None:
        print("\n\033[1;35m=== SAE S3.01 — CLI de configuration ===\033[0m")
        if self.settings.is_server_vm:
            print(f"Mode : VM sae-server | API : {self.settings.api_url}\n")
        else:
            print(
                f"Hôte : {self._hostname()} | VM serveur : sae-server | "
                f"SSH : 127.0.0.1:{self.settings.server_port} | API : {self.settings.api_url}\n"
            )

    @staticmethod
    def _hostname() -> str:
        import socket
        return socket.gethostname()

    def menu(self, title: str, choices: list[tuple[str, str, object | None]]) -> bool:
        while True:
            self.header()
            print(f"=== {title} ===")
            for key, label, _action in choices:
                print(f"  {key}) {label}")
            try:
                selected = input("\nChoix : ").strip()
            except EOFError:
                return False
            choice = next((item for item in choices if item[0] == selected), None)
            if not choice:
                self.runtime.warn("Choix non reconnu.")
                continue
            if choice[2] is None:
                return selected != "0"
            try:
                choice[2]()
            except (CommandError, OSError, ValueError) as exc:
                self.runtime.error(str(exc))
            except KeyboardInterrupt:
                print("\nAction interrompue.")
            self.runtime.pause()

    def run(self) -> int:
        while True:
            self.header()
            print("  1) Poste client — logiciels, installation et VM cliente")
            print("  2) Serveur — configuration, API et tests serveur")
            print("  3) Hôte / infrastructure — VirtualBox et création des VM")
            print("  0) Quitter")
            try:
                selected = input("\nChoix : ").strip()
            except EOFError:
                return 0
            if selected == "0":
                print("Au revoir.")
                return 0
            if selected == "1":
                self.client_menu()
            elif selected == "2":
                self.server_menu()
            elif selected == "3":
                self.host_menu()
            else:
                self.runtime.warn("Choix non reconnu.")

    def client_menu(self) -> None:
        self.menu("VM CLIENTE sae-client", [
            ("1", "Vérifier les logiciels client (Neovim/NVChad, VSCodium, Brave et outils SAE)", self.client.report),
            ("2", "Installer/configurer les logiciels manquants", self.client.configure),
            ("3", "Créer / installer / configurer la VM cliente", self.client.create_vm),
            ("0", "Retour", None),
        ])

    def server_menu(self) -> None:
        self.menu("VM SERVEUR sae-server", [
            ("1", "Attendre SSH / vérifier la configuration serveur", self.host.wait_server),
            ("2", "Vérification complète des logiciels et services serveur", self.server.verify),
            ("3", "Afficher les logiciels serveur et leurs versions", self.server.software_report),
            ("4", "Afficher les chemins de configuration des logiciels", self.server.config_paths),
            ("5", "Configurer un nom de domaine dans Apache", self.server.configure_domain),
            ("6", "Lancer l’API", lambda: self.server.api_services(False)),
            ("7", "Relancer l’API", lambda: self.server.api_services(True)),
            ("8", "Tests complets du SERVEUR (projet, messagerie, DNS, quotas)", self.server.complete_test_suite),
            ("9", "Tester les URL de l’API", self.server.test_api_urls),
            ("10", "Architecture et paramètres attendus", architecture_summary),
            ("11", "Organisation des documents Markdown et PDF", lambda: document_inventory(self.settings)),
            ("12", "Test API PHP complet (serveur + URL API + suites PHP)", self.server.complete_api_php_test),
            ("13", "Questions SQL — afficher une requête du schéma DataMining", sql_questions_menu),
            ("14", "Schéma SQL — expliquer la construction de toutes les tables", schema_guide_menu),
            ("15", "Architecture MVC — explication complète du code", mvc_guide_menu),
            ("16", "Jeton administrateur — génération et explication pour la présentation", admin_token_guide),
            ("0", "Retour", None),
        ])

    def host_menu(self) -> None:
        self.menu("HÔTE / INFRASTRUCTURE", [
            ("1", "État VirtualBox et VMs enregistrées", self.host.status),
            ("2", "Créer / démarrer la VM serveur", lambda: self.host.install_vm("server")),
            ("3", "Créer / installer / configurer la VM cliente", self.client.create_vm),
            ("0", "Retour", None),
        ])


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="CLI de configuration de l’infrastructure SAE S3.01")
    parser.add_argument("--version", action="version", version=f"sae-cli {__version__}")
    parser.add_argument("--root", type=Path, help="Racine du dépôt (détection automatique par défaut)")
    args = parser.parse_args(argv)
    try:
        return Application(Settings.from_env(args.root)).run()
    except (ValueError, CommandError) as exc:
        print(f"Erreur de configuration : {exc}", file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        print("\nAu revoir.")
        return 130


if __name__ == "__main__":
    sys.exit(main())
