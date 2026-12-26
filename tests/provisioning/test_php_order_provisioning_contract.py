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

    def test_hosting_plan_carries_the_quota_and_the_local_dns_name(self):
        # CDC §4.3 : le plan d'un espace web commandé porte le quota de l'offre
        # et le nom local qui servira de vhost, de zone DNS et d'hôte SFTP.
        self.assertIn("'quota_mb' => max(0, (int) ($offre['espace_mo'] ?? 0))", self.service)
        self.assertIn("$hostname = 'c' . $clientId . '-s' . $id . '.' . $zone;", self.service)
        self.assertIn("'local_name' => $hostname", self.service)
        self.assertIn("SAE_PROVISIONING_LOCAL_ZONE", self.service)

    def test_hosting_credentials_reach_the_client_once_and_are_never_stored(self):
        # Le helper renvoie {account, sftp_host, sftp_path, password} ; l'application
        # les expose dans la réponse de commande puis retire tout secret avant de
        # persister la ressource du service.
        self.assertIn("credentialsInitiales($results)", self.service)
        self.assertIn("ressourcesSansSecrets($results)", self.service)
        self.assertIn("'provisioning_credentials'", self.service)
        self.assertIn("never written to the service record", self.service)
        credentials = (ROOT / "projet/back/tests/HostingCredentialsTest.php").read_text()
        self.assertIn("credentialsInitiales", credentials)
        self.assertIn("ressourcesSansSecrets", credentials)
        checkout = (ROOT / "projet/front/assets/js/pages/checkout.js").read_text()
        for needle in ("credential.account", "credential.sftp_host", "credential.sftp_path",
                       "Compte d’hébergement (login)", "Accès SFTP",
                       "Mot de passe initial (à conserver)"):
            self.assertIn(needle, checkout)
        self.assertIn("(credential.address || credential.account) && credential.password", checkout)

    def test_helper_creates_a_password_protected_sftp_only_account(self):
        # CDC §4.3 et §3.3 : compte avec mot de passe, sans shell, accès SFTP chrooté.
        self.assertIn("secrets.token_urlsafe(32)", self.helper)
        self.assertIn('self._run("chpasswd", input_text=f"{user}:{password}\\n")', self.helper)
        self.assertIn('"--shell", "/usr/sbin/nologin"', self.helper)
        self.assertIn('ForceCommand internal-sftp -d {start}', self.helper)
        self.assertIn('start: str = "/public"', self.helper)
        self.assertIn("ChrootDirectory", self.helper)
        self.assertIn('"sftp_host": fqdn', self.helper)
        self.assertIn('self._run("sshd", "-t")', self.helper)
        self.assertIn('self._run("systemctl", "reload", "ssh")', self.helper)
        self.assertIn("SFTP chroot directory must be root-owned", self.helper)

    def test_backup_space_reaches_the_client_and_its_password_is_never_stored(self):
        # CDC §3.1/§4.2/§4.3 : l'espace de sauvegarde du client est réservé au
        # provisioning et livré avec son propre accès ; son mot de passe suit le
        # même chemin que celui de l'hébergement (affiché une fois, jamais stocké).
        for needle in ("_reserve_backup_space", "backup_root", "backup_retention_days",
                       '"backup_account"', '"backup_sftp_path"', '"backup_password"'):
            self.assertIn(needle, self.helper)
        checkout = (ROOT / "projet/front/assets/js/pages/checkout.js").read_text()
        for needle in ("credential.backup_account", "credential.backup_password",
                       "credential.backup_sftp_path", "Sauvegardes — compte (lecture seule)",
                       "Mot de passe des sauvegardes (à conserver)"):
            self.assertIn(needle, checkout)
        # La persistance retire TOUTE clé contenant `password`, pas seulement
        # `password` : sinon `backup_password` finirait en base.
        self.assertIn("strpos(strtolower($key), 'password') !== false", self.service)
        self.assertIn("$result['backup_password']", self.service)

    def test_helper_has_only_local_resource_kinds(self):
        for kind in ("hosting", "database", "mailbox", "mailbox-password-reset",
                     "local-domain", "suspension"):
            self.assertIn(f'"{kind}"', self.helper)
        self.assertNotIn('"registrar"', self.helper)
        self.assertNotIn('"dedicated-server"', self.helper)

    def test_suspension_reaches_the_system_before_the_database_says_so(self):
        """Suspendre doit agir sur le site, et jamais mentir en base.

        L'écart constaté jusqu'ici : `services.statut` passait à `suspendu` et le
        site restait servi. Le contrôleur applique donc l'état au système via la
        passerelle, **avant** l'`UPDATE`, et n'écrit en base que si le helper a
        accepté.
        """
        admin = (ROOT / "projet/back/app/Controllers/AdminManagementController.php").read_text()
        self.assertIn("private function applyServiceState(", admin)
        self.assertLess(admin.index("$this->applyServiceState($service, $status);"),
                        admin.index("UPDATE services SET statut=?"),
                        "le système doit être traité avant la mise à jour en base")
        self.assertIn("ServiceState::apply($service, $status);", admin)
        state = (ROOT / "projet/back/app/Services/ServiceState.php").read_text()
        self.assertIn("SystemProvisioningGateway::changeState(", state)
        self.assertIn("'kind' => 'suspension'", state)
        self.assertIn("'state' => $status", state)
        self.assertIn("provisioned_resources", state)
        # Le statut n'est pas modifié quand le helper refuse.
        self.assertIn("le statut n\'a pas été changé", admin)
        self.assertIn("public static function changeState(", self.gateway)
        self.assertIn("Seule la suspension de service est acceptée", self.gateway)

    def test_the_third_reminder_suspends_the_site_and_not_only_the_row(self):
        """CDC §4.4 : la suspension à la troisième relance doit atteindre le site.

        La relance passait par un simple `UPDATE services SET statut='suspendu'` :
        la ligne changeait, le site restait servi. Le système est désormais traité
        avant l'écriture en base, et l'échec annule la relance entière.
        """
        invoice = (ROOT / "projet/back/app/Controllers/AdminInvoiceController.php").read_text()
        self.assertIn("ServiceState::apply($service, 'suspendu');", invoice)
        self.assertLess(invoice.index("ServiceState::apply($service, 'suspendu');"),
                        invoice.index("UPDATE services SET statut='suspendu'"),
                        "le système doit être traité avant la mise à jour en base")
        self.assertIn("SELECT id, client_id, ressource FROM services WHERE client_id=? "
                      "AND statut='actif'", invoice)


if __name__ == "__main__":
    unittest.main()
