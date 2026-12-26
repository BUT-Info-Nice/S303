"""Gardes de `diagnostic-quota.sh` (script d'hôte, non exécuté ici).

Le script mesure pourquoi `setquota` n'applique rien sur `sae-server` ; il crée
deux comptes jetables avec `--executer`. Ces tests vérifient ce qui peut l'être
sans root : l'aide, le refus sans privilège, et le fait que l'aide n'ouvre jamais
la porte à une création de compte.
"""
from __future__ import annotations

import os
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "projet/tests-manuels/diagnostic-quota.sh"


def run_script(*arguments: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(["bash", str(SCRIPT), *arguments], capture_output=True,
                          text=True, timeout=120, check=False)


@unittest.skipIf(os.geteuid() == 0, "ces gardes concernent l'appelant non privilégié")
class QuotaDiagnosticTests(unittest.TestCase):
    def test_it_refuses_to_run_without_root(self):
        result = run_script()
        self.assertEqual(result.returncode, 2)
        self.assertIn("REFUSÉ", result.stderr)
        self.assertIn("sudo", result.stderr)

    def test_the_help_explains_the_experiment_without_touching_the_host(self):
        result = run_script("--aide")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("setquota", result.stdout)
        self.assertIn("--executer", result.stdout)
        self.assertIn("DEUX comptes jetables", result.stdout)
        self.assertIn("--garder-comptes", result.stdout)
        # L'aide ne doit jamais déverser de code du script.
        self.assertNotIn("set -uo pipefail", result.stdout)

    def test_an_unknown_option_is_refused(self):
        result = run_script("--tout-casser")
        self.assertEqual(result.returncode, 2)
        self.assertIn("Option inconnue", result.stderr)


class QuotaDiagnosticSourceTests(unittest.TestCase):
    def setUp(self):
        self.source = SCRIPT.read_text(encoding="utf-8")

    def test_the_experiment_is_opt_in_and_cleans_up(self):
        self.assertIn("--executer", self.source)
        self.assertIn("trap cleanup EXIT", self.source)
        self.assertIn("userdel", self.source)
        # Un compte jetable créé doit toujours être quotaté à zéro avant retrait.
        self.assertIn('setquota -u "$uid" 0 0 0 0 /', self.source)

    def test_it_compares_a_system_account_with_a_normal_one(self):
        self.assertIn("useradd -r", self.source)
        self.assertIn("compte système", self.source)
        self.assertIn("compte normal", self.source)

    def test_it_reports_the_kernel_error_when_the_command_lies(self):
        # `setquota` rend 0 sans effet : seul `quotactl` dit pourquoi.
        self.assertIn("strace", self.source)
        self.assertIn("quotactl", self.source)


if __name__ == "__main__":
    unittest.main()
