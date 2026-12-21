import ipaddress
import os

from ..runtime import CommandError
from .helpers import sh_quote, valid_domain, valid_test_database

class ServerTestingMixin:

    def test_api_urls(self, domain: str | None = None) -> None:
        test_script = self.settings.scripts_dir / "test-api-urls.sh"
        self.runtime.require_file(test_script)
        if domain is None:
            try:
                domain = input(f"Domaine à tester [{self.settings.api_test_domain}] : ").strip() or self.settings.api_test_domain
            except EOFError:
                return
        if not valid_domain(domain):
            self.runtime.error("Nom de domaine invalide.")
            return
        try:
            ipaddress.IPv4Address(self.settings.server_ip)
        except ipaddress.AddressValueError:
            self.runtime.error("SAE_SERVER_IP doit être une adresse IPv4 valide.")
            return
        self.runtime.info("Variantes API testées par GET; aucune donnée n’est modifiée.")
        if self.settings.is_server_vm:
            self.runtime.command(["bash", str(test_script), domain, self.settings.server_ip])
            return
        self.runtime.scp_to_vm("server", test_script, "/tmp/sae-test-api-urls.py.sh")
        self.runtime.ssh("server", f"bash /tmp/sae-test-api-urls.py.sh {sh_quote(domain)} {sh_quote(self.settings.server_ip)}; rc=$?; rm -f /tmp/sae-test-api-urls.py.sh; exit $rc")


    def complete_test_suite(self, *, ask_confirmation: bool = True) -> None:
        suite = self.settings.scripts_dir / "test-suite-server.sh"
        verifier = self.settings.root / "verif_server.sh"
        self.runtime.require_file(suite)
        self.runtime.require_file(verifier)
        print("\nCette suite teste uniquement le SERVEUR sae-server (pas la VM cliente) : logiciels/services, application SAE, DNS/MX, mail, quotas et ports.")
        print("Les sondes ne s’authentifient pas et n’envoient aucun message; l’API utilise GET et la BDD est lue uniquement.")
        print("Les scénarios qui créent/suppriment des données sont exclus.")
        if ask_confirmation and not self.runtime.confirm("Lancer maintenant la suite de tests ?"):
            return
        if self.settings.is_server_vm:
            self.runtime.command(["sudo", "env", "SAE_BACK_DIR=/var/www/sae/back", "SAE_FRONT_DIR=/var/www/sae/front",
                                  f"SAE_TEST_BACK_DIR={self.settings.root / 'projet/back'}", "bash", str(suite), str(verifier)])
            return
        self.runtime.scp_to_vm("server", suite, "/tmp/sae-test-suite-server.sh")
        self.runtime.scp_to_vm("server", verifier, "/tmp/sae-verif-server.sh")
        remote = "env SAE_BACK_DIR=/var/www/sae/back SAE_FRONT_DIR=/var/www/sae/front SAE_TEST_BACK_DIR=\"$HOME/S303/projet/back\" bash /tmp/sae-test-suite-server.sh /tmp/sae-verif-server.sh; rc=$?; rm -f /tmp/sae-test-suite-server.sh /tmp/sae-verif-server.sh; exit $rc"
        self.runtime.ssh("server", f"sudo {remote}", tty=True)


    def complete_api_php_test(self) -> None:
        """Run server checks, API URL checks, and DB-backed PHP suites safely."""
        test_db = os.environ.get("SAE_PHP_TEST_DB_NAME", "datamining_test").strip()
        try:
            entered = input(f"Base MariaDB de test isolée [{test_db}] : ").strip()
        except EOFError:
            return
        if entered:
            test_db = entered
        if not valid_test_database(test_db):
            self.runtime.error("Refus : le nom doit être une base dédiée se terminant par _test ou _tests (jamais datamining).")
            return

        print("\nCe parcours va lancer, dans l’ordre :")
        print("  1. La suite complète de vérifications serveur (lecture seule, sans envoi de mail).")
        print(f"  2. Les tests d’URL API par GET pour {self.settings.api_test_domain}.")
        print(f"  3. Les tests PHP SecurityTest, IntegrationTest et ApiContractTest sur {test_db}.")
        print("ATTENTION : les suites PHP avec BDD créent des clients, commandes et factures de test.")
        print(f"Elles peuvent laisser des lignes dans {test_db}; aucune donnée de datamining ne doit y être utilisée.")
        print("La base doit déjà exister, contenir le schéma SAE et être accessible avec les identifiants DB configurés sur sae-server.")
        if not self.runtime.confirm(f"Confirmer le parcours complet sur la base isolée {test_db} ?"):
            self.runtime.info("Parcours annulé; aucun test n’a été lancé.")
            return

        phases: list[tuple[str, object]] = [
            ("Suite complète du serveur", lambda: self.complete_test_suite(ask_confirmation=False)),
            ("Tests d’URL API (GET)", lambda: self.test_api_urls(domain=self.settings.api_test_domain)),
        ]
        failures: list[str] = []
        for label, action in phases:
            self.runtime.info(f"Début : {label}")
            try:
                action()
                self.runtime.ok(f"Terminé : {label}")
            except (CommandError, OSError, ValueError) as exc:
                failures.append(f"{label}: {exc}")
                self.runtime.error(f"Échec : {label}: {exc}")

        php_script = f"""set +e
cd "$HOME/S303/projet/back" || {{ echo "[ERREUR] Sources PHP du projet absentes : $HOME/S303/projet/back"; exit 2; }}
export DB_NAME={sh_quote(test_db)}
if [[ ! -f tests/run.php || ! -f tests/run-api.php ]]; then
  echo "[ERREUR] tests/run.php ou tests/run-api.php absent de /var/www/sae/back/tests."
  exit 2
fi
if ! php -r 'require "config/config.php"; $pdo=Database::instance(); $selected=$pdo->query("SELECT DATABASE()")->fetchColumn(); if ($selected !== DB_NAME) {{ fwrite(STDERR, "Base connectée différente de DB_NAME\n"); exit(1); }} echo "Base PHP isolée accessible : ".$selected.PHP_EOL;'; then
  echo "[ERREUR] Base de test inaccessible. Les suites PHP avec BDD ne sont pas lancées."
  exit 2
fi
php tests/run.php
unit_rc=$?
php tests/run-api.php
api_rc=$?
printf '\nRésultat PHP : run.php=%s, run-api.php=%s\n' "$unit_rc" "$api_rc"
(( unit_rc == 0 && api_rc == 0 ))
"""
        self.runtime.info(f"Début : suites PHP complètes avec DB_NAME={test_db}")
        try:
            if self.settings.is_server_vm:
                result = self.runtime.command(["bash", "-s"], input_text=php_script, check=False)
            else:
                result = self.runtime.ssh_script("server", php_script, check=False)
            if result.returncode:
                failures.append(f"Suites PHP complètes : code {result.returncode}")
                self.runtime.error(f"Échec des suites PHP complètes (code {result.returncode}).")
            else:
                self.runtime.ok("Tests PHP complets terminés.")
        except (CommandError, OSError, ValueError) as exc:
            failures.append(f"Suites PHP complètes: {exc}")
            self.runtime.error(f"Échec des suites PHP complètes: {exc}")

        print("\n=== Bilan du test API PHP complet ===")
        if failures:
            for failure in failures:
                print(f"[ÉCHEC] {failure}")
            self.runtime.warn(f"Parcours terminé avec {len(failures)} phase(s) en échec.")
        else:
            self.runtime.ok("Toutes les phases du test API PHP complet se sont terminées sans erreur.")

