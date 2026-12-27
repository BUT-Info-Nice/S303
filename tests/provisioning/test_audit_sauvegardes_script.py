#!/usr/bin/env python3
"""Garde-fous sur `audit-sauvegardes.sh`.

L'intérêt de cet audit est double : il constate l'état de la chaîne de
sauvegardes, et il est **en lecture seule**. Ce second point est une promesse
faite à celui qui le lance sur un serveur de service : elle doit être vérifiée,
pas affirmée. Ces tests contrôlent la syntaxe, l'absence de commande mutante au
début de ligne, la présence des chemins surveillés, et le comportement réel
(bilan et code retour) quand rien n'est installé.
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[2] / "projet/tests-manuels/audit-sauvegardes.sh"
MUTATING = re.compile(
    r"^\s*(sudo\s+)?(mkdir|chown|chmod|rm|tee|cp|mv|install|truncate|dd|touch|ln|sed\s+-i)\b"
)
WATCHED = (
    "/etc/apache2/sites-available/sae.conf",
    "/usr/local/sbin/sae-provision-customer",
    "/usr/local/sbin/sae-client-backup.sh",
    "/etc/cron.d/sae-client-backup",
    "/var/backups/sae/clients",
    "/api/backups",
)


class ScriptShapeTests(unittest.TestCase):
    def setUp(self):
        self.source = SCRIPT.read_text(encoding="utf-8")

    def test_the_script_exists_and_starts_with_an_explicit_interpreter(self):
        self.assertTrue(SCRIPT.is_file(), f"script absent : {SCRIPT}")
        self.assertTrue(self.source.startswith("#!/usr/bin/env bash"))

    def test_bash_accepts_the_script(self):
        completed = subprocess.run(["bash", "-n", str(SCRIPT)], capture_output=True, text=True)
        self.assertEqual(completed.returncode, 0, completed.stderr)

    def test_no_mutating_command_starts_a_line(self):
        offenders = [line for line in self.source.splitlines() if MUTATING.match(line)]
        self.assertEqual(offenders, [], "l'audit doit rester en lecture seule")

    def test_it_watches_every_link_of_the_chain(self):
        for path in WATCHED:
            self.assertIn(path, self.source, f"chemin non surveillé : {path}")

    def test_it_says_what_it_does_not_do(self):
        self.assertIn("ne crée, ne modifie et ne supprime rien", self.source)

    def test_root_is_required_and_stated(self):
        self.assertIn('if [[ "$(id -u)" -ne 0 ]]', self.source)
        self.assertIn("exit 2", self.source)


class NoBlockingTests(unittest.TestCase):
    """L'audit ne doit jamais rester en attente — c'est ce qui l'a fait geler."""

    def setUp(self):
        self.source = SCRIPT.read_text(encoding="utf-8")

    def test_stdin_is_closed_before_any_check(self):
        self.assertIn("exec 0</dev/null", self.source)

    def test_the_helper_is_never_executed(self):
        # Le helper lit du JSON sur stdin : l'exécuter, c'est se figer.
        self.assertNotIn('-u www-data sudo -n "$HELPER"', self.source)
        self.assertIn('sudo -n -l -U www-data "$HELPER"', self.source)

    def test_every_sudo_call_is_non_interactive(self):
        # On retire les chaînes entre guillemets : un remède conseillé à
        # l'utilisateur (« sudo chmod … ») n'est pas un appel du script.
        for line in self.source.splitlines():
            if line.lstrip().startswith("#"):
                continue
            code = re.sub(r'"[^"]*"', "", line)
            if re.search(r"(^|[;&|(]\s*)sudo\s", code):
                self.assertIn(" -n", code, f"appel sudo sans -n : {line.strip()}")
        self.assertNotIn("sudo -u www-data sudo", self.source)


class ScriptBehaviourTests(unittest.TestCase):
    """Exécution réelle dans un espace vide, si l'on peut simuler root."""

    def setUp(self):
        if os.geteuid() == 0:
            self.prefix: list[str] = []
        elif shutil.which("unshare") and subprocess.run(
            ["unshare", "-r", "true"], capture_output=True
        ).returncode == 0:
            self.prefix = ["unshare", "-r"]
        else:
            self.skipTest("ni root ni espace de noms utilisateur : exécution non simulable")
        self.directory = tempfile.TemporaryDirectory()
        self.root = Path(self.directory.name)

    def tearDown(self):
        if hasattr(self, "directory"):
            self.directory.cleanup()

    def run_audit(self, **extra):
        environment = dict(os.environ)
        environment.update(
            SAE_APP_ROOT=str(self.root / "app"),
            SAE_BACKUP_ROOT=str(self.root / "backups"),
            SAE_TENANT_ROOT=str(self.root / "tenants"),
            SAE_AUDIT_URL="http://127.0.0.1:9",
        )
        environment.update(extra)
        return subprocess.run(
            [*self.prefix, "bash", str(SCRIPT)],
            capture_output=True,
            text=True,
            env=environment,
            timeout=120,
        )

    def test_an_empty_machine_produces_findings_and_a_failing_code(self):
        completed = self.run_audit()
        self.assertEqual(completed.returncode, 1, completed.stderr)
        self.assertIn("BILAN", completed.stdout)
        self.assertIn("écart(s)", completed.stdout)
        self.assertIn("ne crée, ne modifie", SCRIPT.read_text(encoding="utf-8"))

    def test_it_creates_nothing_while_auditing(self):
        self.run_audit()
        self.assertFalse((self.root / "backups").exists(), "aucun espace ne doit être créé")
        self.assertFalse((self.root / "app").exists(), "aucune application ne doit être créée")

    def test_a_helper_that_reads_stdin_does_not_block_the_audit(self):
        marker = self.root / "helper-executed"
        stub = self.root / "helper-qui-bloque"
        stub.write_text(f'#!/usr/bin/env bash\ntouch "{marker}"\nsleep 300\n', encoding="utf-8")
        stub.chmod(0o755)
        progress = subprocess.run(
            [*self.prefix, "bash", str(SCRIPT)],
            capture_output=True,
            text=True,
            timeout=60,
            env={
                **os.environ,
                "SAE_APP_ROOT": str(self.root / "app"),
                "SAE_BACKUP_ROOT": str(self.root / "backups"),
                "SAE_TENANT_ROOT": str(self.root / "tenants"),
                "SAE_AUDIT_URL": "http://127.0.0.1:9",
                "SAE_AUDIT_HELPER": str(stub),
            },
        )
        self.assertEqual(progress.returncode, 1)
        self.assertIn("BILAN", progress.stdout)
        self.assertFalse(marker.exists(), "le helper n'aurait pas dû être exécuté")

    def test_it_does_not_stop_at_the_first_finding(self):
        completed = self.run_audit()
        sections = completed.stdout.count("\n== ")
        self.assertGreaterEqual(sections, 8, "toutes les sections doivent être parcourues")
        self.assertGreaterEqual(completed.stdout.count("[KO]"), 5)


if __name__ == "__main__":
    unittest.main()
