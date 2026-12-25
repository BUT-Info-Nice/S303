"""Static checks for authenticated mailbox listing and reset boundaries."""
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[2]


class MailboxManagementContract(unittest.TestCase):
    def test_routes_are_client_authenticated_and_reset_is_csrf_protected(self):
        routes = (ROOT / "projet/back/public/index.php").read_text()
        controller = (ROOT / "projet/back/app/Controllers/MailboxController.php").read_text()
        self.assertIn("$router->get('/mailboxes'", routes)
        self.assertIn("$router->post('/mailboxes/{service_id}/{mailbox_index}/reset-password'", routes)
        self.assertIn("$this->requireAuth()", controller)
        self.assertIn("$this->requireCsrf()", controller)
        self.assertIn("(int) $service['client_id'] !== (int) $client['id']", controller)
        self.assertIn("($service['statut'] ?? '') !== 'actif'", controller)

    def test_password_reset_requires_separate_opt_in_and_returns_secret_once(self):
        gateway = (ROOT / "projet/back/app/Services/SystemProvisioningGateway.php").read_text()
        controller = (ROOT / "projet/back/app/Controllers/MailboxController.php").read_text()
        helper = (ROOT / "sae_provision/customer_resources.py").read_text()
        self.assertIn("SAE_ALLOW_MAILBOX_PASSWORD_RESET", gateway)
        self.assertIn("'kind' => 'mailbox-password-reset'", controller)
        self.assertIn("header('Cache-Control: no-store, private')", controller)
        self.assertIn("def reset_mailbox_password", helper)
        self.assertIn("Refusing to reset a mailbox without its expected system account and home.", helper)

    def test_listing_only_projects_address_login_and_quota_not_password(self):
        controller = (ROOT / "projet/back/app/Controllers/MailboxController.php").read_text()
        self.assertIn("'address' => $mailbox['address']", controller)
        self.assertIn("'username' => $mailbox['username']", controller)
        self.assertIn("'quota_mb' =>", controller)
        self.assertNotIn("'password' => $mailbox", controller)


if __name__ == "__main__":
    unittest.main()
