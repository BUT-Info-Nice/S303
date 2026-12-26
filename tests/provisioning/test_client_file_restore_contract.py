"""Contrat du script de restitution des fichiers d'un client.

Ces contrôles lisent le script, ils ne l'exécutent pas : ils figent les gardes qui
empêchent une restitution de devenir une écriture dans le service en production.
La mesure réelle (copie, empreintes) se fait sur l'hôte, avec un instantané de
client, et se consigne dans le rapport (§4.15.10) — un test de source ne remplace
pas cette mesure.
"""
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[2] / "tests/provisioning/restore_client_files.sh"
DOC = Path(__file__).resolve().parents[2] / "tests/provisioning/SERVER_SERVICE_ACCEPTANCE.md"


class ClientFileRestoreContractTests(unittest.TestCase):
    def setUp(self) -> None:
        self.script = SCRIPT.read_text(encoding="utf-8")

    def test_default_paths_are_the_production_ones(self):
        self.assertIn('CLIENTS_ROOT="${SAE_CLIENTS_ROOT:-/var/backups/sae/clients}"', self.script)
        self.assertIn('LIVE_ROOT="${SAE_LIVE_ROOT:-/var/www/sae}"', self.script)

    def test_it_refuses_to_write_inside_the_service_tree(self):
        for guard in (
            '[[ "$TARGET_REAL" != "/" ]] || fail "cible refusée : la racine du système."',
            '[[ "$TARGET_REAL" != "$LIVE_REAL" ]]',
            '"$LIVE_REAL"/*) fail "cible refusée : $TARGET_REAL est sous l\'arborescence de service',
            '"$CLIENTS_ROOT"/*) fail "cible refusée : la cible ne doit pas être dans l\'espace de sauvegarde."',
            'cible déjà existante',
        ):
            with self.subTest(guard=guard):
                self.assertIn(guard, self.script)

    def test_the_snapshot_cannot_escape_its_client_space(self):
        self.assertIn('SOURCE_REAL="$(readlink -f -- "$SOURCE")"', self.script)
        self.assertIn('"$SPACE_REAL"/*) ;;', self.script)
        self.assertIn("l'instantané doit rester dans l'espace du client", self.script)

    def test_the_copy_is_verified_by_checksums_modes_and_links(self):
        for required in (
            'sha256sum -- "$entry"',
            "stat -c '%a'",
            '"$(readlink -- "$entry")"',
            'cp -a -- "$SOURCE_REAL/." "$TARGET_REAL/"',
            'diff <(printf \'%s\\n\' "$BEFORE") <(printf \'%s\\n\' "$AFTER")',
            'la copie diffère de l\'instantané.',
        ):
            with self.subTest(required=required):
                self.assertIn(required, self.script)

    def test_it_refuses_loose_inputs_and_requires_root(self):
        for guard in (
            "[[ \"$ACCOUNT\" =~ ^saec[0-9]+s[0-9]+$ ]]",
            "[[ \"$SNAPSHOT_INPUT\" == \"latest\" || \"$SNAPSHOT_INPUT\" =~ ^[0-9]{4}-[0-9]{2}-[0-9]{2}$ ]]",
            '[[ "${EUID:-$(id -u)}" -eq 0 ]]',
            'la cible doit être un chemin absolu.',
        ):
            with self.subTest(guard=guard):
                self.assertIn(guard, self.script)

    def test_no_destructive_shortcut_was_added(self):
        for forbidden in ("rsync", "--delete", "rm -rf", "chown -R", "chmod -R"):
            with self.subTest(forbidden=forbidden):
                self.assertNotIn(forbidden, self.script)

    def test_the_protocol_is_documented(self):
        doc = DOC.read_text(encoding="utf-8")
        self.assertIn("restore_client_files.sh", doc)
        self.assertIn("restitution", doc.lower())


if __name__ == "__main__":
    unittest.main()
