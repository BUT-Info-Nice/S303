"""Permissions du répertoire publié d'un tenant, telles que le noyau les rend.

Le canari comparait `stat -c %a` à la chaîne `2750`. Sur un répertoire portant une
ACL nommée (celle qui donne `www-data` sur `public/`), les bits de groupe rendus
par `stat` sont le **mask** de l'ACL : l'hôte affichait `2770` pour un
répertoire réellement conforme, et le canari refusait à tort.

Le contrôle porte désormais sur les propriétés : setgid, propriétaire rwx, aucun
droit pour les autres, groupe/mask r-x ou rwx, plus l'ACL de `www-data` vérifiée
séparément avec `getfacl`.
"""
from __future__ import annotations

import importlib.util
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[2] / "projet/tests-manuels/test-provisioning-live.py"
spec = importlib.util.spec_from_file_location("sae_live_canary_perms", SCRIPT)
assert spec and spec.loader
canary = importlib.util.module_from_spec(spec)
spec.loader.exec_module(canary)


class ListingParsingTests(unittest.TestCase):
    def test_plain_names(self):
        self.assertEqual(canary.parse_listing("index.html\npublic\n"), {"index.html", "public"})

    def test_blank_lines_and_spaces_are_ignored(self):
        self.assertEqual(canary.parse_listing("\n  index.html  \n\n"), {"index.html"})

    def test_empty_listing(self):
        self.assertEqual(canary.parse_listing(""), set())

    def test_dot_entries_from_opendir_are_not_content(self):
        self.assertEqual(canary.parse_listing("..\npublic\n.\n"), {"public"})
        self.assertEqual(canary.parse_listing(".\n..\n"), set())


class DocumentRootModeTests(unittest.TestCase):
    def test_expected_modes_are_accepted(self):
        for mode in (0o2750, 0o2770):  # 2770 = 2750 avec mask ACL rwx
            with self.subTest(mode=oct(mode)):
                self.assertIsNone(canary.document_root_mode_problem(mode))

    def test_missing_setgid_is_refused(self):
        self.assertIn("setgid", canary.document_root_mode_problem(0o0750) or "")

    def test_world_permissions_are_refused(self):
        for mode in (0o2755, 0o2777):
            with self.subTest(mode=oct(mode)):
                self.assertIn("other users", canary.document_root_mode_problem(mode) or "")

    def test_owner_must_keep_rwx(self):
        self.assertIn("owner lacks rwx", canary.document_root_mode_problem(0o2650) or "")

    def test_unexpected_group_or_mask_is_refused(self):
        self.assertIn("group/mask", canary.document_root_mode_problem(0o2760) or "")
        self.assertIn("group/mask", canary.document_root_mode_problem(0o2700) or "")


if __name__ == "__main__":
    unittest.main()
