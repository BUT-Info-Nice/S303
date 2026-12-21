import unittest
from pathlib import Path
from unittest.mock import patch

from sae_cli.config import Settings
from sae_cli.runtime import CommandError, Runtime
from sae_cli.server import sh_quote, valid_domain, valid_test_database


class SettingsTests(unittest.TestCase):
    def test_virtualbox_defaults_and_root(self):
        with patch.dict("os.environ", {}, clear=True):
            settings = Settings.from_env(Path("/tmp/demo"))
        self.assertEqual(settings.server_port, 2222)
        self.assertEqual(settings.client_port, 2232)
        self.assertEqual(settings.root, Path("/tmp/demo").resolve())

    def test_qemu_default_ports(self):
        with patch.dict("os.environ", {"SAE_VM_BACKEND": "qemu"}, clear=True):
            settings = Settings.from_env()
        self.assertEqual((settings.server_port, settings.client_port), (3222, 3232))

    def test_vm_backend_must_be_supported(self):
        with patch.dict("os.environ", {"SAE_VM_BACKEND": "unknown"}, clear=True):
            with self.assertRaises(ValueError):
                Settings.from_env()

    def test_client_ssh_uses_configured_port(self):
        settings = Settings.from_env(Path("/tmp/demo"))
        argv = Runtime(settings).ssh_argv("client")
        self.assertEqual(argv[argv.index("-p") + 1], "2232")
        self.assertEqual(argv[-1], "sae@127.0.0.1")

    def test_missing_vbox_has_clear_error(self):
        runtime = Runtime(Settings.from_env(Path("/tmp/demo")))
        with patch("sae_cli.runtime.shutil.which", return_value=None):
            with self.assertRaisesRegex(CommandError, "hôte VirtualBox"):
                runtime.require_vbox()


class DomainTests(unittest.TestCase):
    def test_php_test_database_must_be_dedicated(self):
        for candidate in ("datamining", "datamining_test_backup", "bad-name_test", "_test"):
            with self.subTest(candidate=candidate):
                self.assertFalse(valid_test_database(candidate))
        self.assertTrue(valid_test_database("datamining_test"))
        self.assertTrue(valid_test_database("sae_tests"))

    def test_valid_fqdn(self):
        self.assertTrue(valid_domain("shop.webclient.fr"))
        self.assertTrue(valid_domain("a1.example.test"))

    def test_reject_invalid_domain(self):
        for candidate in ("localhost", "-bad.example", "bad-.example", "bad..example", "bad example.fr"):
            with self.subTest(candidate=candidate):
                self.assertFalse(valid_domain(candidate))

    def test_shell_quote(self):
        self.assertEqual(sh_quote("a'b"), "'a'\\''b'")


if __name__ == "__main__":
    unittest.main()
