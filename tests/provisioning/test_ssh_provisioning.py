from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from sae_provision.ssh.config import SSHSettings
from sae_provision.ssh.host_config import _replace_managed_block


class SSHSettingsTests(unittest.TestCase):
    def test_backend_ports_and_default_targets(self):
        with patch.dict(os.environ, {"SAE_VM_BACKEND": "qemu"}, clear=True):
            settings = SSHSettings.from_env(Path("/tmp/scripts"))
        self.assertEqual((settings.server_port, settings.client_port), (3222, 3232))
        self.assertEqual(settings.port_for("server"), 3222)

    def test_rejects_invalid_user_and_port(self):
        with patch.dict(os.environ, {"SAE_VM_USER": "sae;id"}, clear=True):
            with self.assertRaises(ValueError):
                SSHSettings.from_env(Path("/tmp/scripts"))
        with patch.dict(os.environ, {"SAE_SERVER_PORT": "70000"}, clear=True):
            with self.assertRaises(ValueError):
                SSHSettings.from_env(Path("/tmp/scripts"))

    def test_managed_block_update_is_idempotent(self):
        with tempfile.TemporaryDirectory() as directory:
            config = Path(directory) / "config"
            config.write_text("Host preserved\n  User sae\n")
            for _ in range(2):
                _replace_managed_block(
                    config, "# BEGIN TEST", "# END TEST", "Host managed\n  User sae"
                )
            content = config.read_text()
            self.assertEqual(content.count("# BEGIN TEST"), 1)
            self.assertIn("Host preserved", content)
            self.assertIn("Host managed", content)
            self.assertEqual(config.stat().st_mode & 0o777, 0o600)


if __name__ == "__main__":
    unittest.main()
