from __future__ import annotations

import tempfile
import unittest
from argparse import Namespace
from pathlib import Path
from unittest.mock import patch

from tests.provisioning.lab import cli


class ProvisioningLabTests(unittest.TestCase):
    def test_state_paths_are_scoped_under_test_tree(self):
        self.assertEqual(cli.STATE, cli.ROOT / "tests/provisioning/.lab-state/minimal")
        self.assertNotEqual(cli.STATE, cli.ROOT)

    def test_environment_uses_dedicated_ports_and_headless_display(self):
        env = cli._environment("virtualbox")
        self.assertEqual(env["QEMU_SERVER_DISPLAY"], "none")
        self.assertEqual(env["SAE_SERVER_PORT"], "35222")
        self.assertEqual(env["SAE_QEMU_HTTP_PORT"], "38080")
        self.assertEqual(env["SAE_QEMU_HTTPS_PORT"], "38443")
        self.assertIn(".lab-state", env["QEMU_VM_DIR"])

    def test_create_requires_explicit_confirmation(self):
        with self.assertRaisesRegex(ValueError, "--confirm"):
            cli._create(Namespace(confirm=False, allow_nat=False, backend="virtualbox"))

    def test_create_requires_nat_acknowledgement(self):
        with self.assertRaisesRegex(ValueError, "--allow-nat"):
            cli._create(Namespace(confirm=True, allow_nat=False, backend="virtualbox"))

    def test_create_delegates_only_server_to_existing_vm_builder(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(cli, "STATE", Path(tmp) / ".lab-state"), \
                patch.object(cli, "MARKER", Path(tmp) / ".lab-state" / ".sae-provisioning-lab"), \
                patch.object(cli.subprocess, "run") as run:
            run.return_value.returncode = 0
            self.assertEqual(cli._create(Namespace(confirm=True, allow_nat=True, backend="virtualbox")), 0)
            command = run.call_args.args[0]
            self.assertEqual(command[1:7], ["-m", "sae_vm", "install", "--backend", "virtualbox", "--role"])
            self.assertIn("server", command)
            self.assertEqual(run.call_args.kwargs["env"]["SAE_VM_NAME_PREFIX"], "sae-prov-lab-min-")
            self.assertEqual(run.call_args.kwargs["env"]["SAE_VM_MINIMAL_SERVER"], "1")
            self.assertTrue(cli.MARKER.is_file())

    def test_destroy_refuses_without_owned_marker(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(cli, "STATE", Path(tmp) / ".lab-state"), \
                patch.object(cli, "MARKER", Path(tmp) / ".lab-state" / ".sae-provisioning-lab"):
            with self.assertRaisesRegex(ValueError, "marqueur valide"):
                cli._destroy(Namespace(confirm=True), "virtualbox")
            self.assertFalse(cli.STATE.exists())

    def test_minimal_preseed_does_not_install_full_server_stack(self):
        preseed = (Path(__file__).with_name("preseed-minimal.cfg")).read_text(encoding="utf-8")
        self.assertIn("openssh-server sudo ca-certificates curl python3", preseed)
        self.assertIn("pkgsel/upgrade select none", preseed)
        for package in ("apache2", "mariadb-server", "bind9", "postfix", "dovecot"):
            self.assertNotIn(package, preseed)

    def test_current_application_provisioner_is_detected_as_simulation(self):
        source = (cli.ROOT / "projet/back/app/Services/Provisionner.php").read_text(encoding="utf-8")
        gateway = (cli.ROOT / "projet/back/app/Services/SystemProvisioningGateway.php").read_text(encoding="utf-8")
        self.assertIn("SAE_PROVISIONING_MODE", gateway)
        self.assertIn("getenv('SAE_PROVISIONING_MODE') === 'system'", gateway)
        self.assertIn("SystemProvisioningGateway::enabled()", source)
        self.assertIn("activerCommande", source)
        self.assertIn("SAE_ALLOW_SIMULATED_PAYMENT_PROVISIONING", source)


if __name__ == "__main__":
    unittest.main()
