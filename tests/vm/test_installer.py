import io
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from sae_vm.cli import main
from sae_vm.installer import InstallOptions, build_command, build_environment, normalize_roles, run_install


class InstallOptionsTests(unittest.TestCase):
    def test_virtualbox_client_command_uses_python_entrypoint(self):
        options = InstallOptions(backend="virtualbox", roles=("client",))
        command = build_command(options)
        self.assertEqual(command[:5], ["python3", "-m", "sae_vm.cli", "install", "--backend"])
        self.assertEqual(command[5], "virtualbox")
        self.assertEqual(command[-2:], ["--role", "client"])
        self.assertFalse(any(part.endswith("install-vm.sh") for part in command))

    def test_qemu_server_and_client_command(self):
        options = InstallOptions(backend="qemu", roles=("server", "client"))
        self.assertEqual(build_command(options)[2:5], ["sae_vm.cli", "install", "--backend"])
        self.assertEqual(build_command(options)[5:], ["qemu", "--role", "server", "--role", "client"])

    def test_duplicate_roles_are_removed_preserving_order(self):
        self.assertEqual(normalize_roles(["client", "server", "client"]), ("client", "server"))

    def test_invalid_backend_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "backend"):
            build_command(InstallOptions(backend="unknown"))

    def test_certificate_must_exist(self):
        with self.assertRaisesRegex(ValueError, "Certificat introuvable"):
            build_command(InstallOptions(ca_certificate=Path("/no/such/cert.crt")))

    def test_environment_options(self):
        with tempfile.TemporaryDirectory() as tmp:
            cert = Path(tmp) / "ca.crt"
            cert.write_text("public cert")
            env = build_environment(
                InstallOptions(ca_certificate=cert, wait_for_ssh=True),
                base={"PATH": "/usr/bin"},
            )
        self.assertEqual(env["SAE_TLS_CA_CERT"], str(cert.resolve()))
        self.assertEqual(env["SAE_VM_SSH_WAIT"], "1")
        self.assertEqual(env["PATH"], "/usr/bin")

    def test_dry_run_does_not_start_backend(self):
        output = io.StringIO()
        with patch("sae_vm.installer.virtualbox.create_vm") as vbox_create:
            with patch("sae_vm.installer.qemu.create_vm") as qemu_create:
                with redirect_stdout(output):
                    status = run_install(InstallOptions(roles=("client",), dry_run=True))
        self.assertEqual(status, 0)
        self.assertIn("Plan Python :", output.getvalue())
        vbox_create.assert_not_called()
        qemu_create.assert_not_called()

    def test_cli_help_and_dry_run(self):
        output = io.StringIO()
        with redirect_stdout(output):
            status = main(["install", "--backend", "qemu", "--role", "client", "--dry-run"])
        self.assertEqual(status, 0)
        self.assertIn("--backend qemu", output.getvalue())


if __name__ == "__main__":
    unittest.main()
