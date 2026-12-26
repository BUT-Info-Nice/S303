"""Static integration guard for the MVC checkout -> local resource path.

The behavior-level Python tests exercise the privileged helper with fake runners.
This guard ensures the payment controller keeps the post-commit boundary and the
PHP order service keeps an explicit resource plan for each supported local type.
"""
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


class PhpOrderProvisioningContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.controller = (ROOT / "projet/back/app/Controllers/OrderController.php").read_text()
        cls.service = (ROOT / "projet/back/app/Services/Provisionner.php").read_text()
        cls.gateway = (ROOT / "projet/back/app/Services/SystemProvisioningGateway.php").read_text()
        cls.helper = (ROOT / "sae_provision/customer_resources.py").read_text()

    def test_order_commits_before_any_system_activation(self):
        self.assertLess(self.controller.index("$db->commit();"), self.controller.index("$provisionner->activerCommande"))
        self.assertIn("SAE_ALLOW_SIMULATED_PAYMENT_PROVISIONING", self.controller)
        self.assertIn("provisioning_pending", self.controller)
        self.assertIn("'provisioning_mode' => $provisionner->isSystemMode() ? 'system' : 'simulation'", self.controller)
        checkout = (ROOT / "projet/front/assets/js/pages/checkout.js").read_text()
        self.assertIn("Mode simulation : aucune boîte réelle n’a été créée", checkout)
        self.assertIn("provisioning_credentials", checkout)

    def test_system_mode_disabled_by_default_and_explicitly_gated(self):
        self.assertIn("getenv('SAE_PROVISIONING_MODE') === 'system'", self.gateway)
        self.assertIn("SAE_ALLOW_SIMULATED_PAYMENT_PROVISIONING", self.gateway)
        self.assertIn("_provisioning_plan", self.service)
        self.assertIn("'kind' => 'hosting'", self.service)
        self.assertIn("'kind' => 'database'", self.service)
        self.assertIn("'kind' => 'mailbox'", self.service)
        self.assertIn("sae-provision-customer", self.gateway)

    def test_database_plan_carries_the_engine_of_the_ordered_offer(self):
        # Le plan envoyé au helper porte le moteur de l'offre commandée : MySQL pour
        # `sgbd-msql`, PostgreSQL pour `sgbd-pgsql` (CD-3.1-DB).
        self.assertIn("'engine' => Sgbd::engineForOffer($offre['id'] ?? null)", self.service)
        self.assertIn('"pgsql"', self.helper)
        self.assertIn("self.config.database_cli", self.helper)
        self.assertIn('"psql"', self.helper)
        self.assertIn("\"runuser\"", self.helper)

    def test_helper_has_only_local_resource_kinds(self):
        for kind in ("hosting", "database", "mailbox", "mailbox-password-reset", "local-domain"):
            self.assertIn(f'"{kind}"', self.helper)
        self.assertNotIn('"registrar"', self.helper)
        self.assertNotIn('"dedicated-server"', self.helper)


if __name__ == "__main__":
    unittest.main()
