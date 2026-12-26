"""Bascule `enabled` de la politique root du helper (`politique-provisionnement.py`).

Ces tests tournent sur une politique **temporaire** (`--policy`), jamais sur
`/etc/sae/customer-provisioning.json` : aucun état de l'hôte n'est lu ni modifié.
"""
from __future__ import annotations

import json
import os
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "projet/tests-manuels/politique-provisionnement.py"
TOKEN = "I_CONFIRM_DISPOSABLE_LAB_HOST"

BASE_POLICY = {
    "version": 1,
    "enabled": False,
    "test_mode": True,
    "test_database_name": "sae_prov_test",
    "server_ip": "192.168.56.10",
    "local_zone": "dataminer.sae.fr",
}


class PolicyToggleTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory(prefix="sae-policy-")
        self.addCleanup(self.directory.cleanup)
        self.policy = Path(self.directory.name) / "customer-provisioning.json"
        self.write(BASE_POLICY)

    def write(self, data: dict) -> None:
        self.policy.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
        self.policy.chmod(0o600)

    def read(self) -> dict:
        return json.loads(self.policy.read_text(encoding="utf-8"))

    def invoke(self, *arguments: str, confirm: bool = False):
        environment = {k: v for k, v in os.environ.items() if k != "SAE_POLICY_CONFIRM"}
        if confirm:
            environment["SAE_POLICY_CONFIRM"] = TOKEN
        return subprocess.run([sys.executable, str(SCRIPT), *arguments,
                               "--policy", str(self.policy)],
                              capture_output=True, text=True, timeout=60,
                              env=environment, check=False)

    def test_status_reports_the_four_facts_without_writing(self):
        before = self.policy.stat().st_mtime_ns
        result = self.invoke("statut")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("enabled=false", result.stdout)
        self.assertIn("test_mode=true", result.stdout)
        self.assertIn("base='sae_prov_test'", result.stdout)
        self.assertIn("mode=0600", result.stdout)
        self.assertEqual(self.policy.stat().st_mtime_ns, before)

    def test_activation_is_refused_without_the_explicit_token(self):
        result = self.invoke("activer")
        self.assertEqual(result.returncode, 2)
        self.assertIn("activation refusée", result.stderr)
        self.assertIn(TOKEN, result.stderr)
        self.assertFalse(self.read()["enabled"], "la politique ne doit pas être touchée")

    def test_activation_with_the_token_enables_only_that_key(self):
        result = self.invoke("activer", confirm=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("activé", result.stdout)
        after = self.read()
        self.assertTrue(after["enabled"])
        # Les autres clés sont préservées telles quelles.
        self.assertEqual({k: v for k, v in after.items() if k != "enabled"},
                         {k: v for k, v in BASE_POLICY.items() if k != "enabled"})
        self.assertEqual(stat.S_IMODE(self.policy.stat().st_mode), 0o600)

    def test_activation_is_refused_outside_test_mode(self):
        for override in ({"test_mode": False},
                         {"test_database_name": "sae_prod"},
                         {"test_mode": None}):
            with self.subTest(override=override):
                self.write({**BASE_POLICY, **override})
                result = self.invoke("activer", confirm=True)
                self.assertEqual(result.returncode, 2)
                self.assertIn("mode test", result.stderr)
                self.assertFalse(self.read()["enabled"])

    def test_deactivation_needs_no_token_and_is_the_safe_direction(self):
        self.write({**BASE_POLICY, "enabled": True})
        result = self.invoke("desactiver")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("désactivé", result.stdout)
        self.assertFalse(self.read()["enabled"])
        self.assertTrue(self.read()["test_mode"], "le mode test reste celui de la VM")

    def test_second_activation_is_reported_as_unchanged(self):
        self.invoke("activer", confirm=True)
        result = self.invoke("activer", confirm=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("inchangé", result.stdout)

    def test_malformed_policy_is_refused_without_writing(self):
        for payload in ('{"enabled": "true"}', "[1, 2, 3]", "{oops"):
            with self.subTest(payload=payload):
                self.policy.write_text(payload, encoding="utf-8")
                self.policy.chmod(0o600)
                result = self.invoke("desactiver")
                self.assertEqual(result.returncode, 2)
                self.assertIn("REFUSÉ", result.stderr)
                self.assertEqual(self.policy.read_text(encoding="utf-8"), payload)

    def test_absent_policy_is_reported_not_created(self):
        self.policy.unlink()
        result = self.invoke("statut")
        self.assertEqual(result.returncode, 2)
        self.assertIn("politique absente", result.stderr)
        self.assertFalse(self.policy.exists())


if __name__ == "__main__":
    unittest.main()
