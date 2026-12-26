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


def policy_check(data: dict | str, *, allow_enabled: bool,
                 observed_meta: str | None = None) -> subprocess.CompletedProcess[str]:
    with tempfile.TemporaryDirectory() as temporary:
        fixture = Path(temporary) / "policy.json"
        fixture.write_text(data if isinstance(data, str) else json.dumps(data),
                           encoding="utf-8")
        env = {key: value for key, value in os.environ.items() if not key.startswith("SAE_")}
        env.update({"SAE_LAB_POLICY_ONLY": "1", "SAE_LAB_POLICY_FILE": str(fixture),
                    "SAE_LAB_MODE": "disposable"})
        if allow_enabled:
            env["SAE_LAB_ALLOW_ENABLED_POLICY"] = "1"
        if observed_meta is not None:
            env["SAE_LAB_POLICY_META"] = observed_meta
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


class PolicyOwnershipTests(unittest.TestCase):
    """Propriétaire et mode sont ceux du fichier root, pas ceux de la copie.

    Régression du 26/12/2026 : le contrôle lisait `os.stat()` sur la copie
    temporaire (créée par l'opérateur, donc à lui) et refusait une politique
    parfaitement conforme avec « policy is not root-owned ».
    """

    def test_metadata_of_the_real_policy_is_checked(self):
        result = policy_check(BASE, allow_enabled=False, observed_meta="0 600")
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_a_policy_not_owned_by_root_is_refused(self):
        result = policy_check(BASE, allow_enabled=False, observed_meta="1000 600")
        self.assertEqual(result.returncode, 1)
        self.assertIn("policy is not root-owned", result.stderr)

    def test_a_policy_with_a_wider_mode_is_refused(self):
        for mode in ("644", "640", "660"):
            with self.subTest(mode=mode):
                result = policy_check(BASE, allow_enabled=False, observed_meta=f"0 {mode}")
                self.assertEqual(result.returncode, 1)
                self.assertIn("policy mode is not 0600", result.stderr)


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
        self.assertIn('policy_semantics_check "$copy" "$policy_allow_enabled"', self.source)

    def test_the_analysed_copy_is_never_stat_ed(self):
        # La copie appartient à l'appelant : ses droits ne disent rien du fichier
        # root. Seules les métadonnées observées par `stat` sous root comptent.
        start = self.source.index("policy_semantics_check() {")
        end = self.source.index("\nPY\n}", start) + len("\nPY\n}")
        body = self.source[start:end]
        self.assertNotIn("os.stat", body)
        self.assertIn('observed_uid == "0"', body)
        self.assertIn('observed_mode == "600"', body)

    def test_only_the_metadata_is_read_under_root(self):
        self.assertIn('as_root stat -c', self.source)
        self.assertIn('as_root cat "$CONFIG"', self.source)


SUDO_STUB = """#!/bin/sh
# Simule `sudo -n [-u user] <commande>` : exécute la commande telle quelle, et
# répond à `stat -c '%u %a'` par les métadonnées que le test veut observer.
while [ $# -gt 0 ]; do
    case "$1" in
        -n) shift ;;
        -u) shift 2 ;;
        *) break ;;
    esac
done
if [ "${FAKE_SUDO_FAILS:-0}" = "1" ]; then
    echo "sudo: a password is required" >&2
    exit 1
fi
if [ "$1" = "stat" ]; then
    printf '%s\n' "$FAKE_META"
    exit 0
fi
exec "$@"
"""


def host_path_check(data: dict, *, allow_enabled: bool, observed_meta: str = "0 600",
                    sudo_fails: bool = False) -> subprocess.CompletedProcess[str]:
    """Rejoue le contrôle réel : copie du fichier + métadonnées sous `sudo` simulé.

    C'est le chemin qui a produit « policy is not root-owned » le 26/12/2026 : il
    lisait les droits de la copie temporaire au lieu de ceux de la politique.
    """
    with tempfile.TemporaryDirectory() as temporary:
        root = Path(temporary)
        policy = root / "customer-provisioning.json"
        policy.write_text(json.dumps(data), encoding="utf-8")
        policy.chmod(0o600)
        binaries = root / "bin"
        binaries.mkdir()
        stub = binaries / "sudo"
        stub.write_text(SUDO_STUB, encoding="utf-8")
        stub.chmod(0o755)
        env = {key: value for key, value in os.environ.items() if not key.startswith("SAE_")}
        env.update({"PATH": f"{binaries}:{env.get('PATH', '')}",
                    "SAE_LAB_POLICY_ONLY": "1", "SAE_LAB_POLICY_REAL": "1",
                    "SAE_LAB_CONFIG": str(policy), "FAKE_META": observed_meta,
                    "SAE_LAB_MODE": "disposable"})
        if sudo_fails:
            env["FAKE_SUDO_FAILS"] = "1"
        if allow_enabled:
            env["SAE_LAB_ALLOW_ENABLED_POLICY"] = "1"
        return subprocess.run(["bash", str(SCRIPT)], capture_output=True, text=True,
                              env=env, timeout=120, check=False)


class PolicyHostPathTests(unittest.TestCase):
    """Le chemin réel : copie du fichier root, métadonnées observées, analyse locale."""

    def test_a_conforming_policy_passes_on_the_real_path(self):
        result = host_path_check(BASE, allow_enabled=False)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("PASS: root-owned policy mode 0600, enabled=False", result.stdout)

    def test_the_canary_state_passes_on_the_real_path(self):
        result = host_path_check({**BASE, "enabled": True}, allow_enabled=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("enabled=True en mode test", result.stdout)

    def test_ownership_comes_from_the_real_file_not_the_copy(self):
        # Régression : la copie appartient à l'appelant. Avec des métadonnées
        # observées conformes (0 600) et une copie à nous, le contrôle doit passer.
        result = host_path_check(BASE, allow_enabled=False, observed_meta="0 600")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn("policy is not root-owned", result.stderr)

    def test_a_foreign_owner_on_the_real_file_is_refused(self):
        result = host_path_check(BASE, allow_enabled=False, observed_meta="1000 600")
        self.assertEqual(result.returncode, 1)
        self.assertIn("policy is not root-owned", result.stderr)

    def test_a_wider_mode_on_the_real_file_is_refused(self):
        result = host_path_check(BASE, allow_enabled=False, observed_meta="0 644")
        self.assertEqual(result.returncode, 1)
        self.assertIn("policy mode is not 0600", result.stderr)

    def test_an_unreadable_policy_is_reported(self):
        result = host_path_check(BASE, allow_enabled=False, sudo_fails=True)
        self.assertEqual(result.returncode, 1)
        self.assertIn("helper policy unreadable", result.stderr)


if __name__ == "__main__":
    unittest.main()
