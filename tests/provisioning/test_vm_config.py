from __future__ import annotations

import os
import unittest
from pathlib import Path
from unittest.mock import patch

from sae_provision.vm_config.config import VMConfig
from sae_provision.vm_config.remote_setup import APPLY_NVIM_OVERLAY, CLIENT_PACKAGES, NVIM_USER


class VMConfigTests(unittest.TestCase):
    def test_qemu_ports_and_script_location(self):
        with patch.dict(os.environ, {"SAE_VM_BACKEND": "qemu"}, clear=True):
            config = VMConfig.from_env(Path("/repo"))
        self.assertEqual(config.ports, {"server": 3222, "client": 3232})
        self.assertEqual(config.nvim_overlay, Path("/repo/cahier-des-charges/client/nvim"))

    def test_invalid_host_and_user_are_rejected(self):
        with patch.dict(os.environ, {"SAE_VM_HOST": "host;touch /tmp/pwned"}, clear=True):
            with self.assertRaises(ValueError):
                VMConfig.from_env(Path("/repo"))
        with patch.dict(os.environ, {"SAE_VM_USER": "sae;id"}, clear=True):
            with self.assertRaises(ValueError):
                VMConfig.from_env(Path("/repo"))

    def test_guest_scripts_are_stable_and_versioned(self):
        self.assertIn("apt-get install -y", CLIENT_PACKAGES)
        self.assertIn("NVIM v", NVIM_USER)
        self.assertIn("VERSION_PLACEHOLDER", APPLY_NVIM_OVERLAY)
        self.assertLess(len(CLIENT_PACKAGES.splitlines()), 100)


if __name__ == "__main__":
    unittest.main()
