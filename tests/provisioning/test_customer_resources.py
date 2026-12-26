from __future__ import annotations

import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from sae_provision.customer_resources import (
    LocalTenantProvisioner,
    ProvisionConfig,
    ProvisioningError,
    ProvisionRequest,
)


class FakeRunner:
    def __init__(self):
        self.calls: list[tuple[tuple[str, ...], str | None]] = []

    def __call__(self, args, *, input=None, text=None, capture_output=None, check=None):
        self.calls.append((tuple(args), input))
        if args[:2] == ("getent", "passwd"):
            result = subprocess.CompletedProcess(args, 2, "", "")
        else:
            result = subprocess.CompletedProcess(args, 0, "", "")
        return result


class CustomerResourceProvisioningTests(unittest.TestCase):
    def request(self, kind="hosting", **overrides):
        payload = {"version": 1, "kind": kind, "client_id": 81, "service_id": 7,
                   "quota_mb": 50, "local_name": "c81-s7.dataminer.sae.fr"}
        payload.update(overrides)
        return ProvisionRequest.from_payload(payload)

    def config(self, root: Path) -> ProvisionConfig:
        return ProvisionConfig(
            web_root=root / "www" / "tenants",
            apache_sites=root / "apache" / "sites-available",
            local_zone="dataminer.sae.fr",
            zone_file=root / "bind" / "db.dataminer.sae.fr",
            server_ip="192.168.56.10",
            secret_root=root / "secrets",
        )

    def test_rejects_unknown_resource_and_malformed_ids(self):
        with self.assertRaises(ProvisioningError):
            self.request(kind="server")
        with self.assertRaises(ProvisioningError):
            self.request(client_id="81")
        with self.assertRaises(ProvisioningError):
            LocalTenantProvisioner(self.config(Path("/tmp")), dry_run=True).provision(
                self.request(kind="hosting", local_name="example.com")
            )
        with self.assertRaises(ProvisioningError):
            self.request(kind="local-domain", local_name="bad..dataminer.sae.fr")

    def test_hosting_builds_allowlisted_commands_and_local_apache_vhost(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            config = self.config(root)
            config.zone_file.parent.mkdir(parents=True)
            config.zone_file.write_text(
                "$TTL 86400\n@ IN SOA ns.dataminer.sae.fr. hostmaster.dataminer.sae.fr. (\n"
                "        2026122301 ; serial\n        3600 600 604800 86400 )\n"
                "@ IN NS ns.dataminer.sae.fr.\n",
                encoding="utf-8",
            )
            runner = FakeRunner()
            with patch("sae_provision.customer_resources.os.geteuid", return_value=0):
                result = LocalTenantProvisioner(config, runner=runner).provision(self.request())
            self.assertEqual(result["account"], "saec81s7")
            self.assertEqual(result["hostname"], "c81-s7.dataminer.sae.fr")
            vhost = config.apache_sites / "sae-saec81s7.conf"
            self.assertIn("Options -Indexes", vhost.read_text(encoding="utf-8"))
            self.assertIn("dataminer.sae.fr", config.zone_file.read_text(encoding="utf-8"))
            command_names = [call[0][0] for call in runner.calls]
            self.assertIn("useradd", command_names)
            self.assertIn("setquota", command_names)
            self.assertIn("apache2ctl", command_names)
            self.assertIn("named-checkzone", command_names)
            self.assertTrue(all("shell" not in call[0] for call in runner.calls))

    def test_database_uses_generated_identifiers_and_keeps_secret_root_only(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            config = self.config(root)
            runner = FakeRunner()
            with patch("sae_provision.customer_resources.os.geteuid", return_value=0):
                result = LocalTenantProvisioner(config, runner=runner).provision(self.request("database"))
            self.assertEqual(result["database"], "sae_c81_s7")
            self.assertEqual(result["username"], "saec81s7")
            secret_file = config.secret_root / "sae_c81_s7.json"
            self.assertEqual(secret_file.stat().st_mode & 0o777, 0o600)
            stored = json.loads(secret_file.read_text(encoding="utf-8"))
            self.assertEqual(stored["password"], result["password"])
            sql_call = next(call for call in runner.calls if call[0][0] == "mariadb")
            self.assertIn("CREATE DATABASE IF NOT EXISTS `sae_c81_s7`", sql_call[1])

    def test_database_engine_is_validated_and_pgsql_is_refused(self):
        # Le catalogue vend SGBD-MSQL et SGBD-PGSQL; le provisionneur local ne sait
        # créer que MySQL : la requête PostgreSQL doit être refusée explicitement.
        self.assertEqual(self.request("database").engine, "mysql")
        self.assertEqual(self.request("database", engine="mysql").engine, "mysql")
        with self.assertRaises(ProvisioningError):
            self.request("database", engine="pgsql")
        with self.assertRaises(ProvisioningError):
            self.request("database", engine="oracle")
        # Un moteur inconnu est refusé quel que soit le type de ressource.
        with self.assertRaises(ProvisioningError):
            self.request("hosting", engine="pgsql")

    def test_mailbox_password_reset_dry_run_never_reaches_host(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            runner = FakeRunner()
            request = self.request("mailbox-password-reset", mailbox_index=2, local_name="")
            provisioner = LocalTenantProvisioner(self.config(root), runner=runner, dry_run=True)
            result = provisioner.provision(request)
            self.assertEqual(result["username"], "saec81s7m2")
            self.assertEqual(result["address"], "saec81s7m2@dataminer.sae.fr")
            self.assertTrue(result["password"])
            self.assertIn(("chpasswd",), provisioner.commands)
            self.assertEqual(runner.calls, [])
            self.assertEqual(list(root.iterdir()), [])

    def test_system_execution_requires_root_and_dry_run_never_invokes_host(self):
        with tempfile.TemporaryDirectory() as temporary:
            runner = FakeRunner()
            provisioner = LocalTenantProvisioner(self.config(Path(temporary)), runner=runner)
            with patch("sae_provision.customer_resources.os.geteuid", return_value=1000):
                with self.assertRaisesRegex(ProvisioningError, "must run as root"):
                    provisioner.provision(self.request("local-domain"))
            dry_run = LocalTenantProvisioner(self.config(Path(temporary)), runner=runner, dry_run=True)
            dry_run.provision(self.request("local-domain"))
            self.assertEqual(runner.calls, [])


if __name__ == "__main__":
    unittest.main()
