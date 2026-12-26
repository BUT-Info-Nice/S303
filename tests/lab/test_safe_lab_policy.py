"""Sémantique du contrôle de politique de `test-vbox-safe.sh`.

Régression du 26/12/2026 sur `sae-server`, qui a produit cette contradiction dans
un même run :

    INFO: politique activée en mode test : charge « politique désactivée » non exécutée
    FAIL: policy: AssertionError: provisioning must remain disabled

Le drapeau `SAE_LAB_ALLOW_ENABLED_POLICY=1` vivait dans l'environnement : la
section fail-closed (exécutée par le shell) le voyait, mais le contrôle de
politique s'exécutait via `as_root python3`, donc `sudo -n`, qui **efface
l'environnement** — le drapeau était perdu et la politique activée jugée comme un
manquement. Le scénario est d'autant plus piégeux qu'il réussit quand la suite
est lancée entièrement en root (EUID 0 : `as_root` n'appelle pas sudo).

Le contrôle lit désormais le drapeau dans le shell et l'analyse JSON se fait
localement, sans privilège. Ces tests rejouent la sémantique sur une politique
temporaire (`SAE_LAB_POLICY_ONLY=1`) : ni root, ni lecture de l'hôte.
"""
from __future__ import annotations

import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "projet/tests-manuels/test-vbox-safe.sh"

BASE = {
    "version": 1,
    "enabled": False,
    "test_mode": True,
    "test_database_name": "sae_prov_test",
    "server_ip": "192.168.56.10",
    "local_zone": "dataminer.sae.fr",
}


def policy_check(data: dict | str, *, allow_enabled: bool) -> subprocess.CompletedProcess[str]:
    with tempfile.TemporaryDirectory() as temporary:
        fixture = Path(temporary) / "policy.json"
        fixture.write_text(data if isinstance(data, str) else json.dumps(data),
                           encoding="utf-8")
        env = {key: value for key, value in os.environ.items() if not key.startswith("SAE_")}
        env.update({"SAE_LAB_POLICY_ONLY": "1", "SAE_LAB_POLICY_FILE": str(fixture),
                    "SAE_LAB_MODE": "disposable"})
        if allow_enabled:
            env["SAE_LAB_ALLOW_ENABLED_POLICY"] = "1"
        return subprocess.run(["bash", str(SCRIPT)], capture_output=True, text=True,
                              env=env, timeout=120, check=False)


class PolicyStateTests(unittest.TestCase):
    def test_disabled_policy_is_accepted_at_rest(self):
        result = policy_check(BASE, allow_enabled=False)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("PASS: sémantique de politique acceptée (allow_enabled=0)", result.stdout)

    def test_enabled_canary_policy_is_accepted_when_the_flag_survives(self):
        # C'est le cas qui échouait : la politique est activée, le drapeau aussi.
        result = policy_check({**BASE, "enabled": True}, allow_enabled=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("PASS: sémantique de politique acceptée (allow_enabled=1)", result.stdout)

    def test_enabled_policy_is_still_refused_without_the_flag(self):
        result = policy_check({**BASE, "enabled": True}, allow_enabled=False)
        self.assertEqual(result.returncode, 1)
        self.assertIn("provisioning must remain disabled", result.stderr)
        self.assertIn("--live", result.stderr)
        self.assertIn("desactiver", result.stderr)

    def test_enabled_policy_outside_test_mode_is_refused(self):
        for override in ({"test_mode": False},
                         {"test_database_name": "sae_prod"},
                         {"test_mode": None}):
            with self.subTest(override=override):
                result = policy_check({**BASE, "enabled": True, **override}, allow_enabled=True)
                self.assertEqual(result.returncode, 1)
                self.assertIn("must be in test mode", result.stderr)

    def test_the_flag_never_enables_a_policy_that_is_off(self):
        # `--live` ne doit pas inventer un état : politique au repos + drapeau = refus.
        result = policy_check(BASE, allow_enabled=True)
        self.assertEqual(result.returncode, 1)
        self.assertIn("policy must be enabled for the canary", result.stderr)

    def test_malformed_json_is_reported_not_crashing(self):
        result = policy_check("{oops", allow_enabled=False)
        self.assertEqual(result.returncode, 1)
        self.assertIn("politique illisible comme JSON", result.stderr)

    def test_missing_policy_file_is_a_usage_error(self):
        env = {key: value for key, value in os.environ.items() if not key.startswith("SAE_")}
        env["SAE_LAB_POLICY_ONLY"] = "1"
        result = subprocess.run(["bash", str(SCRIPT)], capture_output=True, text=True,
                                env=env, timeout=120, check=False)
        self.assertEqual(result.returncode, 2)
        self.assertIn("SAE_LAB_POLICY_FILE", result.stderr)


class PolicyEnvironmentIndependenceTests(unittest.TestCase):
    """Le contrôle ne doit pas dépendre d'un environnement traversant `sudo`."""

    def setUp(self):
        self.source = SCRIPT.read_text(encoding="utf-8")

    def test_the_flag_is_never_read_from_a_privileged_environment(self):
        # Cause racine : le drapeau lu par `os.environ` dans un `python3` lancé par
        # `as_root` (= `sudo -n`), donc absent, et la politique activée jugée comme
        # un manquement malgré `--live`.
        self.assertNotIn('os.environ.get("SAE_LAB_ALLOW_ENABLED_POLICY")', self.source)
        self.assertNotIn("os.environ['SAE_LAB_ALLOW_ENABLED_POLICY']", self.source)

    def test_the_flag_is_read_by_the_shell_and_passed_as_an_argument(self):
        self.assertIn('policy_allow_enabled=${SAE_LAB_ALLOW_ENABLED_POLICY:-0}', self.source)
        self.assertIn('policy_semantics_check "$policy_copy" "$policy_allow_enabled"',
                      self.source)

    def test_only_the_metadata_is_read_under_root(self):
        self.assertIn('as_root stat -c', self.source)
        self.assertIn('as_root cat "$CONFIG"', self.source)


if __name__ == "__main__":
    unittest.main()
