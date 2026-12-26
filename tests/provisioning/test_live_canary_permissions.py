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


class RedirectTests(unittest.TestCase):
    def test_permanent_redirect_to_the_https_url_is_accepted(self):
        self.assertIsNone(canary.redirect_problem("301", "https://c1-s2-host.dataminer.sae.fr/",
                                                  "c1-s2-host.dataminer.sae.fr"))

    def test_serving_the_site_over_http_is_refused(self):
        problem = canary.redirect_problem("200", "", "h.dataminer.sae.fr")
        self.assertIn("instead of 301", problem)

    def test_redirect_to_another_host_is_refused(self):
        problem = canary.redirect_problem("301", "https://autre.example/", "h.dataminer.sae.fr")
        self.assertIn("instead of https://h.dataminer.sae.fr/", problem)


class CertificateSanTests(unittest.TestCase):
    SAN = "X509v3 Subject Alternative Name:\n    DNS:c1-s2-host.dataminer.sae.fr\n"

    def test_certificate_covering_the_name_is_accepted(self):
        self.assertIsNone(canary.certificate_san_problem(self.SAN, "c1-s2-host.dataminer.sae.fr"))

    def test_certificate_without_the_name_is_refused(self):
        problem = canary.certificate_san_problem(self.SAN, "autre.dataminer.sae.fr")
        self.assertIn("does not cover", problem)


class PolicyValueTests(unittest.TestCase):
    def test_null_key_falls_back_to_the_default(self):
        # `mail_root` existe dans la politique mais vaut null : sans ce garde-fou,
        # le canari cherchait `None/saec…m1/Maildir/new` et échouait sans piste.
        for config in ({"mail_root": None}, {"mail_root": ""}, {}):
            self.assertEqual(canary.policy_path(config, "mail_root", "/var/mail/sae"),
                             Path("/var/mail/sae"))

    def test_explicit_value_is_used(self):
        self.assertEqual(
            canary.policy_path({"mail_root": "/srv/mail"}, "mail_root", "/var/mail/sae"),
            Path("/srv/mail"))


class PathChainTests(unittest.TestCase):
    def test_chain_goes_from_root_down_to_the_mailbox(self):
        self.assertEqual(
            canary.path_chain(Path("/var/mail/sae/saec1s2m1")),
            [Path("/"), Path("/var"), Path("/var/mail"), Path("/var/mail/sae"),
             Path("/var/mail/sae/saec1s2m1")],
        )

    def test_chain_ends_with_the_path_itself(self):
        chain = canary.path_chain(Path("/srv/x"))
        self.assertEqual(chain[-1], Path("/srv/x"))
        self.assertEqual(len([p for p in chain if p == Path("/")]), 1)


class QuotaOverflowTests(unittest.TestCase):
    LIMIT = 50 * 1024 * 1024

    def test_correct_refusal_is_accepted(self):
        self.assertIsNone(canary.quota_overflow_problem(
            1, 49 * 1024 * 1024, "dd: error writing 'f': Disk quota exceeded", self.LIMIT))

    def test_a_successful_overflow_is_a_failure(self):
        self.assertIn("succeeded",
                      canary.quota_overflow_problem(0, 60 * 1024 * 1024, "", self.LIMIT))

    def test_a_non_quota_error_is_reported(self):
        problem = canary.quota_overflow_problem(1, 1024, "Permission denied", self.LIMIT)
        self.assertIn("quota error", problem)

    def test_a_file_above_the_limit_is_reported(self):
        problem = canary.quota_overflow_problem(1, 54 * 1024 * 1024,
                                                "Disk quota exceeded", self.LIMIT)
        self.assertIn("beyond", problem)

    def test_the_two_mebibyte_margin_is_tolerated(self):
        self.assertIsNone(canary.quota_overflow_problem(
            1, self.LIMIT + 1024 * 1024, "Disk quota exceeded", self.LIMIT))


class QuotaTableTests(unittest.TestCase):
    TABLE = (
        "*** Report for user quotas on device /dev/sda1\n"
        "Block grace time: 7days; Inode grace time: 7days\n"
        "                        Block limits                File limits\n"
        "User            used    soft    hard  grace    used  soft  hard  grace\n"
        "----------------------------------------------------------------------\n"
        "root      --       0       0       0              3     0     0\n"
        "saec1s2   --       0   51200   51200              1     0     0\n"
    )

    def test_soft_and_hard_limits_are_read_for_the_exact_user(self):
        self.assertEqual(canary.quota_limits(self.TABLE, "saec1s2"), ["51200", "51200"])
        self.assertEqual(canary.quota_limits(self.TABLE, "root"), ["0", "0"])

    def test_flag_column_may_be_absent(self):
        table = "User  used soft hard\nsaec1s2  0  51200  51200\n"
        self.assertEqual(canary.quota_limits(table, "saec1s2"), ["51200", "51200"])

    def test_unknown_user_has_no_limits(self):
        self.assertIsNone(canary.quota_limits(self.TABLE, "saec1s2m1"))

    def test_prefix_user_is_not_confused_with_the_longer_name(self):
        self.assertIsNone(canary.quota_limits(self.TABLE, "saec1s"))

    def test_overflow_flag_glued_to_a_long_name_is_detached(self):
        # Régression du 26/12/2026 sur sae-server : `repquota` colle l'indicateur
        # au nom quand celui-ci dépasse la colonne (`saec9094s7020b--`), et le
        # compte de sauvegarde (14 caractères) était lu « sans limite » alors que
        # son quota était bien posé. Le compte d'hébergement (13 caractères) tenait
        # dans la colonne, d'où un contrôle vert et l'autre rouge.
        table = (
            "User            used    soft    hard  grace    used  soft  hard  grace\n"
            "----------------------------------------------------------------------\n"
            "saec9094s7020 --       0   51200   51200              1     0     0\n"
            "saec9094s7020b--       0   51200   51200              0     0     0\n"
        )
        self.assertEqual(canary.quota_limits(table, "saec9094s7020"), ["51200", "51200"])
        self.assertEqual(canary.quota_limits(table, "saec9094s7020b"), ["51200", "51200"])
        # Un nom plus court ne doit pas absorber le voisin, ni un autre compte.
        self.assertIsNone(canary.quota_limits(table, "saec9094s7020bb"))
        self.assertIsNone(canary.quota_limits(table, "saec9094s702"))


class QuotaUserTests(unittest.TestCase):
    # `quota -u` interroge le même fichier de quota, sans mise en colonne.
    OUTPUT = (
        "Disk quotas for user saec9094s7020b (uid 999):\n"
        "     Filesystem  blocks   quota   limit   grace   files   quota   limit   grace\n"
        "     /dev/sda1       0   51200   51200              0       0       0\n"
    )

    def test_limits_are_read_from_the_filesystem_line(self):
        self.assertEqual(canary.quota_user_limits(self.OUTPUT), ["51200", "51200"])

    def test_no_quota_line_is_reported_as_missing(self):
        self.assertIsNone(canary.quota_user_limits("quota: aucun système de fichiers\n"))

    def test_zero_limits_are_reported_as_zero(self):
        output = "     /dev/sda1       0       0       0              0       0       0\n"
        self.assertEqual(canary.quota_user_limits(output), ["0", "0"])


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


class PolicyPermissionTests(unittest.TestCase):
    """La politique root se contrôle sans avoir le droit de la regarder.

    `/etc/sae` est en 0700 : `Path(POLICY).stat()` depuis le compte `sae` lève
    `PermissionError` — le canari du 26/12/2026 est mort là, en n'affichant que le
    nom de l'exception. Le couple propriétaire/mode se lit donc par `sudo stat`.
    """

    def test_root_owned_0600_is_accepted(self):
        for mode in ("600", "0600"):
            self.assertIsNone(canary.policy_permission_problem("0", mode))

    def test_another_owner_is_refused(self):
        problem = canary.policy_permission_problem("1000", "600")
        self.assertIn("owner uid 1000", problem)

    def test_a_readable_policy_is_refused(self):
        for mode in ("644", "640", "400", "660"):
            problem = canary.policy_permission_problem("0", mode)
            self.assertIn("instead of 0600", problem)

    def test_garbage_mode_is_refused_rather_than_guessed(self):
        self.assertIsNotNone(canary.policy_permission_problem("0", "--"))
        self.assertIsNotNone(canary.policy_permission_problem("0", ""))

    def test_the_canary_never_stats_the_policy_unprivileged(self):
        # `POLICY.stat()` fonctionnait tant que /etc/sae était lisible ; le jour où
        # le répertoire a été fermé, le canari s'est arrêté sur PermissionError.
        source = SCRIPT.read_text(encoding="utf-8")
        self.assertNotIn("POLICY.stat()", source)
        self.assertIn('"sudo", "-n", "stat", "-c", "%u %a", str(POLICY)', source)

    def test_an_unexpected_failure_names_its_place_and_cause(self):
        # Un `FAILED: <Classe>` nu ne localise rien : l'handler doit dire le
        # fichier, la ligne, la fonction et le message.
        source = SCRIPT.read_text(encoding="utf-8")
        self.assertIn("traceback.extract_tb(error.__traceback__)", source)
        self.assertIn('f"FAILED{where}: {type(error).__name__}: {detail}"', source)

    def test_the_failure_report_stays_truncated(self):
        # Contrepartie : on ne déverse pas une sortie de sous-processus entière,
        # qui pourrait contenir des identifiants.
        source = SCRIPT.read_text(encoding="utf-8")
        self.assertIn('" ".join(str(error).split())[:300]', source)
