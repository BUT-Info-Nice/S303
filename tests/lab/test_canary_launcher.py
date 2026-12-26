"""Gardes du lanceur `lancer-canari.sh` (validation seule, sans root).

Trois tentatives de canari ont été perdues le 26/12/2026 sur l'habillage et non
sur le code testé : politique restée activée, suite relancée sans `--live`, jeton
de confirmation tronqué à la copie. Le lanceur fait ces contrôles une fois, dans
le bon ordre. Ces tests couvrent la validation des arguments en mode
`--verifier`, qui n'exige ni root ni accès à l'hôte.
"""
from __future__ import annotations

import os
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "projet/tests-manuels/lancer-canari.sh"


def launch(*arguments: str) -> subprocess.CompletedProcess[str]:
    env = {key: value for key, value in os.environ.items() if not key.startswith("SAE_")}
    return subprocess.run(["bash", str(SCRIPT), *arguments], capture_output=True,
                          text=True, env=env, timeout=120, check=False)


class CanaryLauncherTests(unittest.TestCase):
    def test_verifier_mode_accepts_free_identifiers_without_root(self):
        result = launch("9096", "7022", "canari16-1430", "--verifier")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("compte saec9096s7022", result.stdout)
        self.assertIn("sauvegarde saec9096s7022b", result.stdout)
        # Le mode vérification dit ce qui manque pour un lancement réel.
        self.assertIn("il manquera --snapshot-confirme", result.stdout)

    def test_verifier_mode_acknowledges_the_snapshot(self):
        result = launch("9096", "7022", "canari16-1430", "--verifier", "--snapshot-confirme")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("instantané accusé", result.stdout)

    def test_non_numeric_identifiers_are_refused(self):
        for arguments in (("abc", "7022", "canari16"), ("9096", "0", "canari16"),
                          ("9096", "7022", "Canari_16")):
            with self.subTest(arguments=arguments):
                result = launch(*arguments, "--verifier")
                self.assertEqual(result.returncode, 2)
                self.assertIn("REFUSÉ", result.stderr)

    def test_a_reused_identifier_is_refused(self):
        # Les identifiants du canari 9095/7021 ont laissé des traces : le lanceur
        # ne doit pas laisser croire qu'on peut les réutiliser tel quel.
        result = launch("9095", "7021", "canari15-1500", "--verifier")
        if result.returncode == 0:
            self.skipTest("aucune trace locale de 9095/7021 sur cet hôte")
        self.assertEqual(result.returncode, 2)
        self.assertIn("déjà présente", result.stderr)

    def test_unknown_option_is_refused(self):
        result = launch("9096", "7022", "canari16-1430", "--force")
        self.assertEqual(result.returncode, 2)
        self.assertIn("option inconnue", result.stderr)

    def test_missing_snapshot_acknowledgement_blocks_a_real_run(self):
        result = launch("9096", "7022", "canari16-1430")
        self.assertEqual(result.returncode, 2)
        self.assertTrue(
            "--snapshot-confirme" in result.stderr or "sudo" in result.stderr,
            result.stderr)

    def test_the_confirm_token_is_the_exact_one(self):
        source = SCRIPT.read_text(encoding="utf-8")
        self.assertIn("I_CONFIRM_REAL_PROVISIONING_ON_DISPOSABLE_VBOX", source)
        # Le canari exige aussi les autres accusés : le lanceur les pose.
        for variable in ("SAE_RUN_REAL_PROVISIONING", "SAE_SNAPSHOT_CONFIRMED",
                         "SAE_LAB_MODE", "SAE_LAB_SHARED_ACK"):
            self.assertIn(variable, source)

    def test_the_policy_is_restored_on_exit(self):
        source = SCRIPT.read_text(encoding="utf-8")
        self.assertIn("trap deactivate EXIT", source)
        self.assertIn("desactiver", source)
        self.assertIn("--garder-active", source)


if __name__ == "__main__":
    unittest.main()
