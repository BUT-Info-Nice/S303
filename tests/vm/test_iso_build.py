from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from sae_vm.config import VMSettings
from sae_vm.iso_build import _validate_certificate
from sae_vm.preseed import append_late_command, inject_boot_args


def settings(cert: Path) -> VMSettings:
    return VMSettings(Path("source.iso"), "https://example.invalid.iso", Path("build"),
                      Path("vms"), Path("vms/qemu"), Path("qemu"), "qemu", "qemu-img",
                      "micromamba", Path("env"), "tcg", "none", "gtk", "239.192.56.10",
                      12345, 8080, 8443, Path("tools"), "xorriso", None, cert)


class PreseedTests(unittest.TestCase):
    def test_kernel_args_go_before_separator(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "txt.cfg"
            path.write_text("append vga=788 --- quiet\n")
            inject_boot_args(path, r"^\s*append ", "auto=true preseed/file=/cdrom/preseed.cfg")
            self.assertIn("preseed/file=/cdrom/preseed.cfg --- quiet", path.read_text())

    def test_late_command_preserves_continuation(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "preseed.cfg"
            path.write_text("d-i preseed/late_command string first; \\\n    second\n")
            append_late_command(path, "third")
            self.assertIn("second ; third", path.read_text())

    def test_certificate_requires_current_expected_san_and_ca(self):
        def result(stdout: str):
            return type("Result", (), {"stdout": stdout})()

        with tempfile.TemporaryDirectory() as tmp:
            cert = Path(tmp) / "public.crt"
            cert.touch()
            # SAN ne couvrant pas le nom attendu -> refus explicite.
            with patch("sae_vm.iso_builder.run") as command:
                command.side_effect = [None, None, result("DNS:autre.example.fr"), result("CA:TRUE")]
                with self.assertRaisesRegex(ValueError, "dataminer.sae.fr"):
                    _validate_certificate(settings(cert))
            # SAN correct mais autorité non-CA -> refus explicite.
            with patch("sae_vm.iso_builder.run") as command:
                command.side_effect = [None, None, result("DNS:dataminer.sae.fr"), result("CA:FALSE")]
                with self.assertRaisesRegex(ValueError, "CA:TRUE"):
                    _validate_certificate(settings(cert))
            # Certificat conforme : la validation ne lève pas.
            with patch("sae_vm.iso_builder.run") as command:
                command.side_effect = [None, None, result("DNS:dataminer.sae.fr"), result("CA:TRUE")]
                _validate_certificate(settings(cert))


if __name__ == "__main__":
    unittest.main()
