"""Suspension et rétablissement d'un site hébergé (effet réel sur le service).

Jusqu'au 26/12/2026, l'application ne changeait qu'une colonne `services.statut` :
un service « suspendu » continuait d'être servi, et le client gardait son accès
SFTP. Ces tests fixent le contrat du helper : la suspension réécrit le vhost (le
site n'est plus servi, le nom répond `403` avec une page d'explication), retire le
bloc `Match User` de `sshd_config`, et le retour à `actif` rétablit les deux sans
recréer compte, quota ni certificat.
"""
from __future__ import annotations

import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from sae_provision.customer_resources import (
    SFTP_REGION_BEGIN,
    SFTP_REGION_END,
    LocalTenantProvisioner,
    ProvisionConfig,
    ProvisioningError,
    ProvisionRequest,
)

ACCOUNT = "saec81s7"
FQDN = "c81-s7.dataminer.sae.fr"


class SuspensionRunner:
    """Runner factice : aucune commande n'atteint l'hôte, tout est enregistré."""

    def __init__(self, chroot_owner: str = "0:755", ssh_config_valid: bool = True,
                 https_status: str = "403", https_page: str = "") -> None:
        self.calls: list[tuple[str, ...]] = []
        self.chroot_owner = chroot_owner
        self.ssh_config_valid = ssh_config_valid
        # Réponse du vhost à la vérification du helper (`curl`), qui exige le
        # statut attendu : le helper ne se contente pas d'avoir écrit un fichier.
        self.https_status = https_status
        self.https_page = https_page

    def __call__(self, args, *, input=None, text=None, capture_output=True, check=None):
        self.calls.append(tuple(args))
        stdout = ""
        status = 0
        if args[0] == "stat":
            stdout = self.chroot_owner + "\n"
        elif args[0] == "getent":
            stdout = f"{ACCOUNT}:x:1000:1000::{self.chroot_owner}:/usr/sbin/nologin\n"
        elif args[0] == "passwd" and len(args) > 1 and args[1] == "-S":
            stdout = f"{ACCOUNT} P 01/01/2026 0 99999 7 -1\n"
        elif args[0] == "sshd" and not self.ssh_config_valid:
            status = 255
            stdout = ""
        elif args[0] == "curl":
            stdout = f"{self.https_page}\n{self.https_status}"
        return subprocess.CompletedProcess(args, status, stdout, "sshd: invalid" if status else "")

    def names(self) -> list[str]:
        return [call[0] for call in self.calls]

    def argv(self, command: str) -> list[tuple[str, ...]]:
        return [call for call in self.calls if call[0] == command]


class ServiceSuspensionTests(unittest.TestCase):
    def config(self, root: Path) -> ProvisionConfig:
        return ProvisionConfig(
            web_root=root / "www" / "tenants",
            apache_sites=root / "apache" / "sites-available",
            local_zone="dataminer.sae.fr",
            zone_file=root / "bind" / "db.dataminer.sae.fr",
            server_ip="192.168.56.10",
            secret_root=root / "secrets",
            tls_root=root / "tls",
            backup_root=root / "backups",
            ssh_config=root / "etc" / "sshd_config",
        )

    def hosted_site(self, root: Path) -> ProvisionConfig:
        """Un site déjà provisionné : vhost, certificat, racine publiée, bloc SFTP."""
        config = self.config(root)
        config.apache_sites.mkdir(parents=True, exist_ok=True)
        (config.apache_sites / f"sae-{ACCOUNT}.conf").write_text(
            "<VirtualHost *:80>\n"
            f"    ServerName {FQDN}\n"
            f"    Redirect permanent / https://{FQDN}/\n"
            "</VirtualHost>\n\n"
            "<VirtualHost *:443>\n"
            f"    ServerName {FQDN}\n"
            f"    DocumentRoot {config.web_root / ACCOUNT / 'public'}\n"
            "    SSLEngine on\n"
            "</VirtualHost>\n",
            encoding="utf-8",
        )
        (config.web_root / ACCOUNT / "public").mkdir(parents=True)
        tls = config.tls_root / ACCOUNT
        tls.mkdir(parents=True)
        (tls / "cert.pem").write_text("cert\n", encoding="utf-8")
        (tls / "key.pem").write_text("key\n", encoding="utf-8")
        config.ssh_config.parent.mkdir(parents=True, exist_ok=True)
        config.ssh_config.write_text(
            "Port 22\n"
            + SFTP_REGION_BEGIN + "\n"
            f"Match User {ACCOUNT}\n"
            f"    ChrootDirectory {config.web_root / ACCOUNT}\n"
            "    ForceCommand internal-sftp -d /public\n"
            + SFTP_REGION_END + "\n",
            encoding="utf-8",
        )
        return config

    def request(self, state: str) -> ProvisionRequest:
        return ProvisionRequest.from_payload({
            "version": 1, "kind": "suspension", "client_id": 81, "service_id": 7,
            "state": state,
        })

    def provision(self, config, runner, state: str, https: tuple[str, str] | None = None) -> dict:
        if https is None:
            if state == "suspendu":
                https = ("403", f"<html>{LocalTenantProvisioner.SUSPENDED_MARKER}</html>")
            else:
                https = ("200", "<html>site du client</html>")
        runner.https_status, runner.https_page = https
        runner.calls.clear()
        with patch("sae_provision.customer_resources.os.geteuid", return_value=0):
            return LocalTenantProvisioner(config, runner=runner).provision(self.request(state))

    # --- payload -----------------------------------------------------------
    def test_the_suspension_payload_requires_an_explicit_state(self):
        with self.assertRaises(ProvisioningError):
            ProvisionRequest.from_payload({"version": 1, "kind": "suspension",
                                           "client_id": 81, "service_id": 7})
        with self.assertRaises(ProvisioningError):
            ProvisionRequest.from_payload({"version": 1, "kind": "suspension",
                                           "client_id": 81, "service_id": 7,
                                           "state": "supprime"})

    def test_only_the_suspension_resource_may_carry_a_suspended_state(self):
        with self.assertRaises(ProvisioningError):
            ProvisionRequest.from_payload({"version": 1, "kind": "hosting",
                                           "client_id": 81, "service_id": 7,
                                           "local_name": "c81-s7.dataminer.sae.fr",
                                           "state": "suspendu"})

    # --- suspension --------------------------------------------------------
    def test_suspension_refuses_a_service_without_a_site(self):
        with tempfile.TemporaryDirectory() as temporary:
            config = self.config(Path(temporary))
            runner = SuspensionRunner()
            with self.assertRaises(ProvisioningError) as caught:
                self.provision(config, runner, "suspendu")
            self.assertIn("No hosted site", str(caught.exception))
            # Seules les présences d'outils sont sondées : aucune mutation.
            mutations = [name for name in runner.names()
                         if name in {"apache2ctl", "a2ensite", "a2enmod", "sshd",
                                     "systemctl", "chmod"}]
            self.assertEqual(mutations, [], "aucune commande ne doit modifier l'hôte")

    def test_suspension_stops_serving_the_site_and_explains_the_refusal(self):
        with tempfile.TemporaryDirectory() as temporary:
            config = self.hosted_site(Path(temporary))
            runner = SuspensionRunner()
            result = self.provision(config, runner, "suspendu")

            vhost = (config.apache_sites / f"sae-{ACCOUNT}.conf").read_text(encoding="utf-8")
            document_root = config.web_root / ACCOUNT / "public"
            self.assertIn(f"ServerName {FQDN}", vhost, "le nom servi doit être conservé")
            self.assertNotIn(str(document_root), vhost,
                             "le site du client ne doit plus être servi")
            self.assertIn("Require all denied", vhost)
            self.assertIn("ErrorDocument 403 \"Service suspendu", vhost)
            self.assertIn("DirectoryIndex disabled", vhost,
                          "aucun index ne doit pouvoir prendre la place du refus")
            unavailable = config.web_root.parent / LocalTenantProvisioner.SUSPENDED_ROOT
            self.assertIn(f"DocumentRoot {unavailable}", vhost)
            self.assertTrue(unavailable.is_dir(),
                            "le répertoire de refus doit exister : sinon Apache répond 404")
            self.assertEqual(list(unavailable.iterdir()), [],
                             "le refus ne doit dépendre d'aucun fichier")
            self.assertIn(LocalTenantProvisioner.SUSPENDED_MARKER, vhost,
                          "la raison du refus est écrite dans le vhost (texte littéral)")
            self.assertNotIn("/suspendu.html", vhost,
                             "le refus ne doit pas dépendre d'un fichier servi par Apache")
            self.assertEqual(result["refusal_message"], LocalTenantProvisioner.SUSPENDED_MARKER)
            self.assertTrue(result["suspended"])
            self.assertEqual(result["sftp_access"], "revoked")

            sshd = config.ssh_config.read_text(encoding="utf-8")
            self.assertNotIn(f"Match User {ACCOUNT}", sshd,
                             "l'accès SFTP doit être retiré pendant la suspension")
            self.assertIn(SFTP_REGION_BEGIN, sshd, "le bloc managé reste en place")

            names = runner.names()
            self.assertIn(("apache2ctl", "configtest"), runner.argv("apache2ctl"))
            self.assertIn(("systemctl", "reload", "apache2"), runner.argv("systemctl"))
            self.assertIn(("sshd", "-t"), runner.argv("sshd"))
            self.assertIn("systemctl", names)

    # --- rétablissement ----------------------------------------------------
    def test_reactivation_restores_the_site_and_the_sftp_access(self):
        with tempfile.TemporaryDirectory() as temporary:
            config = self.hosted_site(Path(temporary))
            runner = SuspensionRunner()
            self.provision(config, runner, "suspendu")
            result = self.provision(config, runner, "actif")

            vhost = (config.apache_sites / f"sae-{ACCOUNT}.conf").read_text(encoding="utf-8")
            self.assertIn(str(config.web_root / ACCOUNT / "public"), vhost)
            self.assertIn("Require all granted", vhost)
            self.assertNotIn("ErrorDocument 403", vhost)
            sshd = config.ssh_config.read_text(encoding="utf-8")
            self.assertIn(f"Match User {ACCOUNT}", sshd)
            self.assertIn(f"ChrootDirectory {config.web_root / ACCOUNT}", sshd)
            self.assertIn("ForceCommand internal-sftp -d /public", sshd)
            self.assertEqual(result["sftp_access"], "restored")
            self.assertFalse(result["suspended"])

    def test_reactivation_refuses_a_missing_document_root(self):
        with tempfile.TemporaryDirectory() as temporary:
            config = self.hosted_site(Path(temporary))
            runner = SuspensionRunner()
            self.provision(config, runner, "suspendu")
            document_root = config.web_root / ACCOUNT / "public"
            document_root.rmdir()
            with self.assertRaises(ProvisioningError) as caught:
                self.provision(config, runner, "actif")
            self.assertIn("document root is missing", str(caught.exception))

    def test_reactivation_refuses_without_the_tenant_certificate(self):
        with tempfile.TemporaryDirectory() as temporary:
            config = self.hosted_site(Path(temporary))
            runner = SuspensionRunner()
            self.provision(config, runner, "suspendu")
            (config.tls_root / ACCOUNT / "key.pem").unlink()
            suspended_vhost = (config.apache_sites / f"sae-{ACCOUNT}.conf").read_text(encoding="utf-8")
            with self.assertRaises(ProvisioningError) as caught:
                self.provision(config, runner, "actif")
            self.assertIn("certificate is missing", str(caught.exception))
            after = (config.apache_sites / f"sae-{ACCOUNT}.conf").read_text(encoding="utf-8")
            self.assertEqual(after, suspended_vhost,
                             "un rétablissement refusé ne doit pas laisser un vhost à moitié écrit")

    def test_a_refusal_that_apache_answers_404_is_refused_with_a_diagnosis(self):
        """Un `DocumentRoot` absent fait répondre 404 : ce n'est pas un refus lisible."""
        with tempfile.TemporaryDirectory() as temporary:
            config = self.hosted_site(Path(temporary))
            runner = SuspensionRunner()
            unavailable = config.web_root.parent / LocalTenantProvisioner.SUSPENDED_ROOT
            with self.assertRaises(ProvisioningError) as caught:
                self.provision(config, runner, "suspendu", https=("404", "Not Found"))
            message = str(caught.exception)
            self.assertIn("instead of 403", message)
            self.assertIn(str(unavailable), message,
                          "le message doit nommer le répertoire de refus à vérifier")

    def test_dry_run_plans_the_suspension_without_creating_anything(self):
        with tempfile.TemporaryDirectory() as temporary:
            config = self.hosted_site(Path(temporary))
            runner = SuspensionRunner()
            with patch("sae_provision.customer_resources.os.geteuid", return_value=0):
                result = LocalTenantProvisioner(config, runner=runner,
                                                dry_run=True).provision(self.request("suspendu"))
            unavailable = config.web_root.parent / LocalTenantProvisioner.SUSPENDED_ROOT
            self.assertFalse(unavailable.exists(),
                             "la simulation ne crée pas le répertoire de refus")
            self.assertEqual(result["verified"], "")
            self.assertEqual(runner.calls, [], "la simulation n'invoque jamais l'hôte")

    def test_a_suspension_the_site_does_not_reflect_is_refused(self):
        """Le helper ne se contente pas d'un vhost réécrit : il interroge le site."""
        with tempfile.TemporaryDirectory() as temporary:
            config = self.hosted_site(Path(temporary))
            runner = SuspensionRunner()
            with self.assertRaises(ProvisioningError) as caught:
                self.provision(config, runner, "suspendu",
                               https=("200", "<html>site du client</html>"))
            self.assertIn("could not be proven", str(caught.exception))
            self.assertIn(("curl",), {(call[0],) for call in runner.calls})

    def test_the_proof_of_the_effect_is_reported(self):
        with tempfile.TemporaryDirectory() as temporary:
            config = self.hosted_site(Path(temporary))
            runner = SuspensionRunner()
            result = self.provision(config, runner, "suspendu")
            self.assertIn("HTTPS 403", str(result["verified"]))
            result = self.provision(config, runner, "actif")
            self.assertIn("HTTPS 200", str(result["verified"]))

    # --- gardes ------------------------------------------------------------
    def test_suspension_refuses_to_serve_the_name_without_its_certificate(self):
        with tempfile.TemporaryDirectory() as temporary:
            config = self.hosted_site(Path(temporary))
            (config.tls_root / ACCOUNT / "cert.pem").unlink()
            runner = SuspensionRunner()
            with self.assertRaises(ProvisioningError) as caught:
                self.provision(config, runner, "suspendu")
            self.assertIn("certificate is missing", str(caught.exception))
            vhost = (config.apache_sites / f"sae-{ACCOUNT}.conf").read_text(encoding="utf-8")
            self.assertIn(str(config.web_root / ACCOUNT / "public"), vhost,
                          "un refus ne doit pas laisser le site suspendu à moitié")

    def test_an_invalid_sshd_config_is_rolled_back(self):
        with tempfile.TemporaryDirectory() as temporary:
            config = self.hosted_site(Path(temporary))
            original = config.ssh_config.read_text(encoding="utf-8")
            runner = SuspensionRunner(ssh_config_valid=False)
            with self.assertRaises(ProvisioningError):
                self.provision(config, runner, "suspendu")
            self.assertEqual(config.ssh_config.read_text(encoding="utf-8"), original,
                             "un sshd_config invalide doit être remis en place")

    def test_suspension_is_idempotent(self):
        with tempfile.TemporaryDirectory() as temporary:
            config = self.hosted_site(Path(temporary))
            runner = SuspensionRunner()
            self.provision(config, runner, "suspendu")
            first = (config.apache_sites / f"sae-{ACCOUNT}.conf").read_text(encoding="utf-8")
            self.provision(config, runner, "suspendu")
            second = (config.apache_sites / f"sae-{ACCOUNT}.conf").read_text(encoding="utf-8")
            self.assertEqual(first, second)


if __name__ == "__main__":
    unittest.main()


class LiveCanarySuspensionSourceTests(unittest.TestCase):
    """Le canari réel doit éprouver la suspension, pas seulement la déclarer."""

    def setUp(self):
        self.canary = (Path(__file__).resolve().parents[2]
                       / "projet/tests-manuels/test-provisioning-live.py").read_text(encoding="utf-8")
        self.safe = (Path(__file__).resolve().parents[2]
                     / "projet/tests-manuels/test-vbox-safe.sh").read_text(encoding="utf-8")

    def test_the_canary_suspends_and_restores_the_site_it_created(self):
        self.assertIn('"kind": "suspension"', self.canary)
        self.assertIn('"state": "suspendu"', self.canary)
        self.assertIn('"state": "actif"', self.canary)
        self.assertIn("SAE-SERVICE-SUSPENDU", self.canary)

    def test_it_requires_the_three_observable_effects(self):
        self.assertIn('status == "403"', self.canary)
        self.assertIn("SFTP login still succeeds while the service is suspended", self.canary)
        self.assertIn("SFTP login is still refused after reactivation", self.canary)
        self.assertIn("PASS: live hosting suspension", self.canary)
        self.assertIn("PASS: live hosting reactivation", self.canary)

    def test_the_safe_suite_rejects_bad_suspension_payloads(self):
        self.assertIn("Invalid service state.", self.safe)
        self.assertIn("Only the suspension resource may carry a suspended state.", self.safe)
