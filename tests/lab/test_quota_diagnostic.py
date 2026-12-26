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


class LiveCanaryQuotaSourceTests(unittest.TestCase):
    """Le canari juge les quotas sur la lecture du noyau, pas sur les commandes."""

    def setUp(self):
        self.source = (ROOT / "projet/tests-manuels/test-provisioning-live.py").read_text(
            encoding="utf-8")

    def test_it_reads_the_kernel_through_the_probe(self):
        self.assertIn("def kernel_quota(", self.source)
        self.assertIn("sonde-quotactl.py", self.source)
        self.assertIn("Q_GETQUOTA", self.source)

    def test_the_three_quotas_accept_the_kernel_reading(self):
        # Hébergement, espace de sauvegarde et boîte aux lettres : chacun doit
        # accepter la lecture du noyau, seule fiable sur cet hôte.
        for variable in ("hosting_kernel", "backup_kernel", "mailbox_kernel"):
            self.assertIn(variable, self.source)
        self.assertIn("kernel quotactl:", self.source)

    def test_the_kernel_reading_is_not_rescaled(self):
        # Le noyau compte en blocs de 1 Kio : diviser par 1024 donnerait 50 au
        # lieu de 51200 et ferait refuser un quota correct (run n°9).
        self.assertNotIn("dqblk.dqb_bsoftlimit // 1024", self.source)
        self.assertIn("dqblk.dqb_bsoftlimit)", self.source)

    def test_both_unit_writings_of_the_same_limit_are_accepted(self):
        # 51200 blocs de 1 Kio et 52428800 octets désignent la même limite ; une
        # limite fausse serait 1024 fois plus grande ou plus petite.
        self.assertIn("def quota_matches(", self.source)
        self.assertIn("[blocks, blocks], [str(int(blocks) * 1024)] * 2", self.source)

    def test_it_still_synchronises_before_measuring(self):
        self.assertIn("def sync_quotas(", self.source)
        self.assertGreaterEqual(self.source.count("sync_quotas()"), 3)


if __name__ == "__main__":
    unittest.main()
