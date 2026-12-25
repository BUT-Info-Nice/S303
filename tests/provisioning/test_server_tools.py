from __future__ import annotations

import json
import os
import tempfile
import unittest
import inspect
from pathlib import Path
from unittest.mock import patch

from sae_provision.install_server.config import InstallConfig
from sae_provision.verify.context import Context
from sae_provision.setup_server.cli import execute, install_customer_bridge_only, install_customer_provisioner


class ServerToolConfigTests(unittest.TestCase):
    def test_helper_only_install_does_not_call_full_server_setup(self):
        with patch("sae_provision.setup_server.cli.os.geteuid", return_value=0), \
                patch("sae_provision.setup_server.cli.install_runtime_package") as runtime, \
                patch("sae_provision.setup_server.cli.install_customer_provisioner") as helper, \
                patch("sae_provision.setup_server.cli.execute") as full_setup:
            install_customer_bridge_only()
            runtime.assert_called_once_with()
            helper.assert_called_once_with()
            full_setup.assert_not_called()

    def test_helper_only_install_requires_root_before_side_effects(self):
        with patch("sae_provision.setup_server.cli.os.geteuid", return_value=1000), \
                patch("sae_provision.setup_server.cli.install_runtime_package") as runtime, \
                patch("sae_provision.setup_server.cli.install_customer_provisioner") as helper:
            with self.assertRaisesRegex(PermissionError, "root"):
                install_customer_bridge_only()
            runtime.assert_not_called()
            helper.assert_not_called()

    def test_setup_installs_the_customer_helper_after_packages(self):
        source = inspect.getsource(execute)
        self.assertLess(source.index("install_packages()"), source.index("install_customer_provisioner()"))

    def test_customer_helper_installs_disabled_root_config_and_narrow_sudoers(self):
        with tempfile.TemporaryDirectory() as temporary, patch("sae_provision.setup_server.cli.run") as run:
            root = Path(temporary)
            install_customer_provisioner(root)

            helper = root / "usr/local/sbin/sae-provision-customer"
            config = root / "etc/sae/customer-provisioning.json"
            sudoers = root / "etc/sudoers.d/sae-provision-customer"
            self.assertEqual(helper.stat().st_mode & 0o777, 0o750)
            self.assertIn("python3 -m sae_provision.customer_resources", helper.read_text())
            self.assertEqual(config.stat().st_mode & 0o777, 0o600)
            self.assertFalse(json.loads(config.read_text())["enabled"])
            self.assertEqual(sudoers.stat().st_mode & 0o777, 0o440)
            self.assertEqual(
                sudoers.read_text(),
                'www-data ALL=(root) NOPASSWD: /usr/local/sbin/sae-provision-customer ""\n',
            )
            run.assert_called_once_with("visudo", "-cf", str(sudoers.with_name(".sae-provision-customer.new")))

    def test_customer_helper_does_not_publish_sudoers_if_visudo_rejects_it(self):
        with tempfile.TemporaryDirectory() as temporary, patch(
            "sae_provision.setup_server.cli.run", side_effect=RuntimeError("invalid sudoers")
        ):
            root = Path(temporary)
            with self.assertRaisesRegex(RuntimeError, "invalid sudoers"):
                install_customer_provisioner(root)
            sudoers_dir = root / "etc/sudoers.d"
            self.assertFalse((sudoers_dir / "sae-provision-customer").exists())
            self.assertFalse((sudoers_dir / ".sae-provision-customer.new").exists())

    def test_customer_helper_preserves_existing_lab_policy(self):
        with tempfile.TemporaryDirectory() as temporary, patch("sae_provision.setup_server.cli.run"):
            root = Path(temporary)
            config = root / "etc/sae/customer-provisioning.json"
            config.parent.mkdir(parents=True)
            config.write_text('{"enabled": true, "marker": "keep"}')
            install_customer_provisioner(root)
            self.assertEqual(json.loads(config.read_text()), {"enabled": True, "marker": "keep"})

    def test_install_config_uses_env_branch_and_project(self):
        with patch.dict(os.environ, {"SAE_REPO_BRANCH": "release", "SAE_PROJECT_DIR": "/srv/sae"}):
            config = InstallConfig.from_env(Path("/repo/cahier-des-charges/scripts"))
        self.assertEqual(config.branch, "release")
        self.assertEqual(config.project_dir, Path("/srv/sae"))

    def test_verify_context_rejects_unsafe_database_name(self):
        with patch.dict(os.environ, {"DB_NAME": "db;DROP TABLE x"}, clear=True):
            with self.assertRaises(ValueError):
                Context.from_env()

    def test_verify_context_supports_directory_overrides(self):
        env = {"SAE_BACK_DIR": "/srv/back", "SAE_FRONT_DIR": "/srv/front",
               "SAE_SERVER_ROOT": "/srv/www", "SAE_API_URL": "http://localhost/api"}
        with patch.dict(os.environ, env, clear=True):
            ctx = Context.from_env()
        self.assertEqual(ctx.back_dir, Path("/srv/back"))
        self.assertEqual(ctx.front_dir, Path("/srv/front"))
        self.assertEqual(ctx.api_url, "http://localhost/api")


if __name__ == "__main__":
    unittest.main()
