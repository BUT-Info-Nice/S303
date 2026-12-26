from __future__ import annotations

import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from sae_provision.customer_resources import (
    LocalTenantProvisioner,
    ProvisionConfig,
    ProvisionRequest,
    ProvisioningError,
)


class RecordingRunner:
    def __init__(self) -> None:
        self.calls: list[tuple[tuple[str, ...], str | None]] = []

    def __call__(self, args, *, input=None, text=None, capture_output=None, check=None):
        self.calls.append((tuple(args), input))
        return subprocess.CompletedProcess(args, 0, "", "")


class TestDatabaseModeTests(unittest.TestCase):
    def test_test_mode_requires_exact_test_database_and_lab_identity(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            common = dict(
                web_root=root / "www",
                apache_sites=root / "apache",
                local_zone="dataminer.sae.fr",
                zone_file=root / "bind" / "zone",
                server_ip="192.168.56.50",
                secret_root=root / "secrets",
                tls_root=root / "tls",
                backup_root=root / "backups",
                test_mode=True,
            )
            with self.assertRaisesRegex(ProvisioningError, "exactly sae_prov_test"):
                ProvisionConfig(**common, test_database_name="sae_c81_s7")
            # Le mode test n'est plus lié à une IP figée : toute adresse non
            # publique du labo convient (enp0s8 192.168.56.10, Headscale 100.64.0.4),
            # mais une adresse publique est refusée.
            for lab_address in ("192.168.56.10", "192.168.56.50", "100.64.0.4", "127.0.0.1"):
                with self.subTest(lab_address=lab_address):
                    ProvisionConfig(**{**common, "server_ip": lab_address},
                                    test_database_name="sae_prov_test")
            with self.assertRaisesRegex(ProvisioningError, "non-public lab address"):
                ProvisionConfig(**{**common, "server_ip": "8.8.8.8"},
                                test_database_name="sae_prov_test")
            with self.assertRaisesRegex(ProvisioningError, "explicit test mode"):
                ProvisionConfig(**{**common, "test_mode": False},
                                test_database_name="sae_prov_test")

    def test_live_code_path_targets_only_sae_prov_test_with_fake_runner(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            config = ProvisionConfig(
                web_root=root / "www",
                apache_sites=root / "apache",
                local_zone="dataminer.sae.fr",
                zone_file=root / "bind" / "zone",
                server_ip="192.168.56.50",
                secret_root=root / "secrets",
                test_mode=True,
                test_database_name="sae_prov_test",
            )
            request = ProvisionRequest.from_payload({
                "version": 1,
                "kind": "database",
                "client_id": 9081,
                "service_id": 7007,
                "quota_mb": 0,
                "local_name": "",
            })
            runner = RecordingRunner()
            with patch("sae_provision.customer_resources.os.geteuid", return_value=0):
                result = LocalTenantProvisioner(config, runner=runner).provision(request)

            self.assertEqual(result["database"], "sae_prov_test")
            self.assertEqual(result["username"], "saec9081s7007")
            sql_calls = [sql for args, sql in runner.calls if args[0] == "mariadb"]
            self.assertEqual(len(sql_calls), 1)
            self.assertIn("CREATE DATABASE IF NOT EXISTS `sae_prov_test`", sql_calls[0])
            self.assertIn("GRANT ALL PRIVILEGES ON `sae_prov_test`.*", sql_calls[0])
            self.assertNotIn("sae_c9081_s7007", sql_calls[0])
            self.assertNotIn("datamining", sql_calls[0])
            self.assertEqual(
                list((root / "secrets").glob("*.json")),
                [root / "secrets" / "sae_prov_test.json"],
            )

    def test_test_database_override_cannot_be_used_outside_database_kind(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            config = ProvisionConfig(
                web_root=root / "www",
                apache_sites=root / "apache",
                local_zone="dataminer.sae.fr",
                zone_file=root / "bind" / "zone",
                server_ip="192.168.56.50",
                secret_root=root / "secrets",
                test_mode=True,
                test_database_name="sae_prov_test",
            )
            payload = {
                "version": 1,
                "kind": "hosting",
                "client_id": 9081,
                "service_id": 7007,
                "quota_mb": 0,
                "local_name": "dryrun.dataminer.sae.fr",
            }
            request = ProvisionRequest.from_payload(payload)
            runner = RecordingRunner()
            with patch("sae_provision.customer_resources.os.geteuid", return_value=0):
                # Hosting does not read or mutate any database; the override is
                # therefore irrelevant and must retain the normal request path.
                result = LocalTenantProvisioner(config, runner=runner, dry_run=True).provision(request)
            self.assertEqual(result["account"], "saec9081s7007")
            self.assertFalse(any(args[0] == "mariadb" for args, _ in runner.calls))
            self.assertEqual(runner.calls, [])
            self.assertFalse(root.joinpath("www").exists())


if __name__ == "__main__":
    unittest.main()
