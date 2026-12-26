#!/usr/bin/env python3
"""Contrat de l'accès client aux sauvegardes (cahier §4.2, page « Mes sauvegardes »).

Le canari prouve qu'un compte de sauvegarde lit ses instantanés par SFTP. Il ne
prouve pas ce que le client voit dans son espace : c'est l'objet de cette page,
et donc de ces contrôles. Trois propriétés sont ici figées, parce qu'elles sont
exactement celles qu'une relecture rapide pourrait casser :

1. **le client ne voit que ses services** — la liste vient de `Service::byClient`
   et l'identifiant envoyé au helper est celui de la session, jamais celui d'une
   requête ;
2. **l'application ne lit pas le disque** — `/var/backups/sae/clients` est en
   `0700 root` ; la page passe par le helper et n'obtient que des agrégats ;
3. **aucune restauration n'est promise** — l'accès est un compte SFTP en lecture
   seule, et l'interface le dit au lieu d'afficher un bouton sans effet.

Le PHP n'est pas exécutable dans l'atelier d'écriture : les contrôles portent donc
sur les sources, et le comportement des fonctions pures est vérifié en PHP par
`projet/back/tests/BackupSpaceTest.php`, enregistré dans `tests/run.php`.
"""
from __future__ import annotations

import re
from pathlib import Path

import unittest

ROOT = Path(__file__).resolve().parents[2]
BACK = ROOT / "projet/back"
FRONT = ROOT / "projet/front/assets/js"

CONTROLLER = BACK / "app/Controllers/BackupController.php"
GATEWAY = BACK / "app/Services/SystemProvisioningGateway.php"
ROUTES = BACK / "public/index.php"
VIEW = BACK / "app/Views/pages/dashboard.php"
PHP_TEST = BACK / "tests/BackupSpaceTest.php"
RUNNER = BACK / "tests/run.php"
API_JS = FRONT / "api/resources/backups.js"
PAGE_JS = FRONT / "pages/dashboard/backups.js"
DASHBOARD_JS = FRONT / "pages/dashboard.js"


def php_code_only(source: str) -> str:
    """Source PHP sans ses commentaires : on vérifie ce qui s'exécute, pas ce qui l'explique."""
    without_blocks = re.sub(r"/\*.*?\*/", "", source, flags=re.S)
    return re.sub(r"//[^\n]*", "", without_blocks)


class RouteTests(unittest.TestCase):
    def test_the_route_exists_and_names_the_controller(self):
        routes = ROUTES.read_text(encoding="utf-8")
        self.assertIn("$router->get('/backups', [BackupController::class, 'index']);", routes)

    def test_it_is_a_read_only_route(self):
        routes = ROUTES.read_text(encoding="utf-8")
        for method in ("post", "delete"):
            self.assertNotIn(f"$router->{method}('/backups", routes)
            self.assertNotIn(f"$router->{method}('/backups/", routes)

    def test_no_restore_endpoint_is_advertised(self):
        # La restauration n'est pas livrée : un point d'entrée la suggérant serait
        # une promesse sans code derrière.
        routes = ROUTES.read_text(encoding="utf-8").lower()
        for hint in ("restore", "restaurer", "restauration"):
            self.assertNotIn(hint, routes)


class ControllerTests(unittest.TestCase):
    def setUp(self) -> None:
        self.source = CONTROLLER.read_text(encoding="utf-8")

    def test_the_client_must_be_authenticated(self):
        self.assertIn("$client = $this->requireAuth();", self.source)

    def test_services_come_from_the_session_client(self):
        self.assertIn("(new Service())->byClient((int) $client['id'])", self.source)
        self.assertNotIn("$_GET", self.source)
        self.assertNotIn("$_POST", self.source)
        self.assertNotIn("->input('client_id')", self.source)

    def test_the_helper_payload_carries_the_session_identity(self):
        self.assertIn("'client_id' => (int) $client['id']", self.source)
        self.assertIn("'service_id' => (int) $service['id']", self.source)
        self.assertIn("'kind' => 'backup-space'", self.source)
        self.assertIn("'version' => 1", self.source)

    def test_the_application_never_reads_the_backup_tree(self):
        # Une seule ligne de lecture disque ici transformerait une faille applicative
        # en accès aux sauvegardes de tous les clients. Le contrôle porte sur le
        # code, pas sur les commentaires qui expliquent justement pourquoi il n'y en
        # a pas : le docblock cite `/var/backups/sae/clients` pour la raison inverse.
        code = php_code_only(self.source)
        for forbidden in ("scandir(", "glob(", "/var/backups", "file_get_contents(",
                          "DirectoryIterator", "RecursiveDirectoryIterator", "opendir(",
                          "readdir(", "file("):
            self.assertNotIn(forbidden, code, forbidden)

    def test_a_helper_failure_is_reported_per_service(self):
        self.assertIn("catch (RuntimeException $error)", self.source)
        self.assertIn("'available' => $described !== null", self.source)
        # Le détail du helper part au journal, pas au navigateur.
        self.assertIn("error_log('[backups]", self.source)
        self.assertIn("Espace de sauvegarde momentanément indisponible.", self.source)

    def test_simulation_mode_does_not_pretend(self):
        self.assertIn("SystemProvisioningGateway::enabled()", self.source)
        self.assertIn("'mode' => $system ? 'system' : 'simulation'", self.source)
        self.assertIn("ne crée aucune sauvegarde", self.source)

    def test_the_response_is_not_cacheable(self):
        self.assertIn("Cache-Control: no-store, private", self.source)

    def test_snapshots_are_validated_not_trusted(self):
        self.assertIn("public static function snapshot($entry): ?array", self.source)
        self.assertIn("!is_int($files)", self.source)
        self.assertIn("preg_match('/^[0-9]{4}-[0-9]{2}-[0-9]{2}$/D', $date)", self.source)

    def test_the_login_host_is_the_one_serving_the_page(self):
        self.assertIn("$_SERVER['SERVER_NAME']", self.source)
        self.assertIn("'port' => self::PORT", self.source)
        self.assertIn("'read_only' => true", self.source)


class GatewayTests(unittest.TestCase):
    def setUp(self) -> None:
        self.source = GATEWAY.read_text(encoding="utf-8")

    def test_the_gateway_is_optional_and_fail_closed(self):
        self.assertIn("public static function backupSpace(array $payload): array", self.source)
        block = self.source.split("public static function backupSpace", 1)[1]
        self.assertIn("self::enabled()", block.split("}", 1)[0] + block[:400])
        self.assertIn("La description des sauvegardes exige le mode système.", block)

    def test_only_the_backup_space_kind_passes(self):
        block = self.source.split("public static function backupSpace", 1)[1][:900]
        self.assertIn("!== 'backup-space'", block)

    def test_it_does_not_require_the_simulated_payment_opt_in(self):
        # Rien n'est créé : exiger l'opt-in de provisioning ferait refuser une
        # lecture sur un hôte où le paiement reste simulé, sans raison de sécurité.
        block = self.source.split("public static function backupSpace", 1)[1].split("public static function", 1)[0]
        self.assertNotIn("SAE_ALLOW_SIMULATED_PAYMENT_PROVISIONING", block)


class SurfaceTests(unittest.TestCase):
    def setUp(self) -> None:
        self.view = VIEW.read_text(encoding="utf-8")
        self.api_js = API_JS.read_text(encoding="utf-8")
        self.page_js = PAGE_JS.read_text(encoding="utf-8")

    def test_the_section_exists_in_the_client_shell(self):
        self.assertIn('id="sauvegardes"', self.view)
        self.assertIn('id="backups-list"', self.view)
        self.assertIn("Mes sauvegardes", self.view)

    def test_the_section_announces_read_only_sftp_and_no_restore_button(self):
        self.assertIn("lecture seule", self.view)
        self.assertIn("pas de bouton de restauration", self.view)
        self.assertNotIn("backups-restore", self.view)
        self.assertNotIn("Restaurer", self.view)

    def test_both_scripts_are_loaded(self):
        self.assertIn("/assets/js/api/resources/backups.js", self.view)
        self.assertIn("/assets/js/pages/dashboard/backups.js", self.view)

    def test_the_module_is_started_by_the_dashboard(self):
        self.assertIn("if (D.loadBackups) D.loadBackups();", DASHBOARD_JS.read_text(encoding="utf-8"))

    def test_the_api_call_goes_through_the_shared_client(self):
        self.assertIn("API.request('GET', '/backups')", self.api_js)
        self.assertIn("Array.isArray(payload.spaces)", self.api_js)

    def test_the_page_shows_the_connection_details(self):
        self.assertIn("space.account", self.page_js)
        self.assertIn("payload.host", self.page_js)
        self.assertIn("payload.port", self.page_js)
        self.assertIn("retention_days", self.page_js)

    def test_a_partial_inventory_is_not_shown_as_a_measure(self):
        self.assertIn("inventaire partiel", self.page_js)
        self.assertIn("snapshot.complete === false", self.page_js)

    def test_simulation_mode_is_not_rendered_as_an_empty_card(self):
        self.assertIn("payload.mode !== 'system'", self.page_js)

    def test_the_page_does_not_build_download_links(self):
        for forbidden in ("download", "href", "<a "):
            self.assertNotIn(forbidden, self.page_js)


class MeasureToolTests(unittest.TestCase):
    """L'outil de relevé appelle le même point d'entrée que la page, pas un raccourci."""

    def setUp(self) -> None:
        self.source = (ROOT / "projet/tests-manuels/relever-espace-sauvegarde.sh").read_text(encoding="utf-8")

    def test_it_calls_the_helper_as_the_web_server_does(self):
        self.assertIn('sudo -u www-data sudo -n "$HELPER"', self.source)

    def test_it_sends_the_same_payload_as_the_controller(self):
        self.assertIn('"kind":"backup-space"', self.source)
        self.assertIn('"client_id":$1', self.source)
        self.assertIn('"service_id":$2', self.source)

    def test_it_is_read_only(self):
        # Aucune écriture : ni provisioning, ni suppression, ni quota.
        for forbidden in ('"kind":"hosting"', '"kind":"mailbox"', '"kind":"suspension"',
                          'rm -rf', 'setquota'):
            self.assertNotIn(forbidden, self.source)

    def test_it_refuses_non_numeric_ids(self):
        self.assertIn('identifiant client numérique attendu', self.source)
        self.assertIn('identifiant service numérique attendu', self.source)


class PhpTestRegistrationTests(unittest.TestCase):
    def test_the_php_contract_test_runs_in_the_suite(self):
        self.assertIn("require __DIR__ . '/BackupSpaceTest.php';", RUNNER.read_text(encoding="utf-8"))
        self.assertIn("new BackupSpaceTest(),", RUNNER.read_text(encoding="utf-8"))
        self.assertIn("final class BackupSpaceTest extends TestCase", PHP_TEST.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
