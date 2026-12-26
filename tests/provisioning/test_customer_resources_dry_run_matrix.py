from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from sae_provision.customer_resources import (
    LocalTenantProvisioner,
    ProvisionConfig,
    ProvisionRequest,
)


class RecordingRunner:
    """Must remain unused by dry-run: no subprocesses may reach the host."""

    def __init__(self) -> None:
        self.calls: list[tuple[str, ...]] = []

    def __call__(self, args, **kwargs):
        self.calls.append(tuple(args))
        raise AssertionError(f"dry-run invoked a real command runner: {args!r}")


class CustomerResourceDryRunMatrixTests(unittest.TestCase):
    def test_all_supported_kinds_plan_without_host_or_filesystem_mutations(self):
        cases = (
            ("hosting", {"local_name": "dryrun.dataminer.sae.fr"}, {"useradd", "apache2ctl", "named-checkzone"}),
            ("database", {}, {"mariadb"}),
            ("database", {"engine": "pgsql"}, {"runuser"}),
            ("mailbox", {}, {"useradd", "chpasswd", "setquota"}),
            ("mailbox-password-reset", {}, {"chpasswd"}),
            ("local-domain", {"local_name": "dryrun.dataminer.sae.fr"}, {"named-checkzone", "rndc"}),
            # Suspension : le plan réécrit le vhost et recharge Apache, rien de plus.
            ("suspension", {"state": "suspendu"}, {"apache2ctl", "a2ensite"}),
        )

        for index, (kind, overrides, expected_commands) in enumerate(cases, start=1):
            with self.subTest(kind=kind), tempfile.TemporaryDirectory() as temporary:
                root = Path(temporary)
                config = ProvisionConfig(
                    web_root=root / "www" / "tenants",
                    apache_sites=root / "apache" / "sites-available",
                    local_zone="dataminer.sae.fr",
                    zone_file=root / "bind" / "db.dataminer.sae.fr",
                    server_ip="192.168.56.50",
                    secret_root=root / "secrets",
                    tls_root=root / "tls",
                    backup_root=root / "backups",
                )
                payload = {
                    "version": 1,
                    "kind": kind,
                    "client_id": 9000 + index,
                    "service_id": 7000 + index,
                    "quota_mb": 50,
                    "local_name": "",
                }
                payload.update(overrides)
                request = ProvisionRequest.from_payload(payload)
                runner = RecordingRunner()
                provisioner = LocalTenantProvisioner(config, runner=runner, dry_run=True)

                result = provisioner.provision(request)

                self.assertTrue(result, f"{kind} dry-run returned no planned result")
                self.assertEqual(runner.calls, [], f"{kind} dry-run called the host runner")
                planned_commands = {command[0] for command in provisioner.commands}
                self.assertTrue(
                    expected_commands.issubset(planned_commands),
                    f"{kind} plan missing commands: {expected_commands - planned_commands}",
                )
                self.assertEqual(
                    list(root.iterdir()),
                    [],
                    f"{kind} dry-run unexpectedly created files or directories",
                )


if __name__ == "__main__":
    unittest.main()
