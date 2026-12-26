"""Contrôles d'écoute de `test-vbox-safe.sh` sur une table `ss` réelle.

Régression : la version qui construisait un motif `HOSTONLY_RE` avec des
antislashs doublés ne matchait jamais l'adresse de labo et faisait échouer deux
contrôles valides. Le script accepte maintenant `SAE_LAB_SS_FILE` pour rejouer
une table d'écoutes capturée.
"""
from __future__ import annotations

import os
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "projet/tests-manuels/test-vbox-safe.sh"

# Table d'écoutes conforme au serveur de labo partagé (nom, Apache en joker).
LISTENERS = """\
tcp LISTEN 0 10 127.0.0.1:53 0.0.0.0:* users:(("named",pid=666))
tcp LISTEN 0 10 192.168.56.10:53 0.0.0.0:* users:(("named",pid=666))
tcp LISTEN 0 10 10.0.2.15:53 0.0.0.0:* users:(("named",pid=666))
tcp LISTEN 0 511 *:80 *:* users:(("apache2",pid=1))
tcp LISTEN 0 511 *:443 *:* users:(("apache2",pid=1))
"""


def run_script(extra_env: dict[str, str]) -> subprocess.CompletedProcess[str]:
    """Rejoue le script avec un scénario entièrement fixé par le test.

    Les variables `SAE_*` du shell appelant sont retirées : un opérateur qui a
    exporté `SAE_LAB_MODE=shared` / `SAE_LAB_SHARED_ACK=YES` pour un canari
    changerait sinon le profil du script, et ces tests échoueraient sur l'hôte
    (`F..F.`, `1 != 2`) alors que le code est sain. Le profil testé est donc
    toujours `disposable`, sauf demande explicite du cas de test.
    """
    with tempfile.TemporaryDirectory() as temporary:
        fixture = Path(temporary) / "ss.txt"
        fixture.write_text(LISTENERS, encoding="utf-8")
        env = {key: value for key, value in os.environ.items() if not key.startswith("SAE_")}
        env.update({"SAE_LAB_SS_FILE": str(fixture), "SAE_LAB_IP": "192.168.56.10",
                    "SAE_LAB_ALLOW_NAT_FREE": "1", "SAE_LAB_MODE": "disposable"})
        env.update(extra_env)
        return subprocess.run(["bash", str(SCRIPT)], capture_output=True, text=True,
                              env=env, timeout=120, check=False)


class SafeLabListenerTests(unittest.TestCase):
    def test_ambient_lab_profile_does_not_change_the_scenario(self):
        # Régression : sur `sae-server`, un `export SAE_LAB_MODE=shared` resté dans
        # le shell faisait échouer deux cas alors que le script était correct.
        ambient = {"SAE_LAB_MODE": "shared", "SAE_LAB_SHARED_ACK": "YES"}
        saved = {key: os.environ.get(key) for key in ambient}
        try:
            os.environ.update(ambient)
            result = run_script({})
        finally:
            for key, value in saved.items():
                if value is None:
                    os.environ.pop(key, None)
                else:
                    os.environ[key] = value
        self.assertIn("DNS/HTTP listener outside loopback/lab address", result.stderr)
        self.assertEqual(result.returncode, 1)

    def test_lab_address_is_served_by_explicit_and_wildcard_sockets(self):
        result = run_script({})
        self.assertIn("PASS: DNS joignable sur 192.168.56.10:53", result.stdout)
        self.assertIn("PASS: HTTP joignable sur 192.168.56.10:80", result.stdout)
        # L'adresse de labo elle-même n'est pas configurée dans l'environnement de
        # test : seul le contrôle d'interface peut échouer, pas celui d'écoute.
        self.assertNotIn("MagicMock", result.stderr)

    def test_disposable_mode_refuses_out_of_lab_listeners(self):
        result = run_script({})
        self.assertIn("DNS/HTTP listener outside loopback/lab address", result.stderr)
        self.assertIn("10.0.2.15:53", result.stderr)
        self.assertEqual(result.returncode, 1)

    def test_shared_mode_requires_explicit_acknowledgement(self):
        result = run_script({"SAE_LAB_MODE": "shared"})
        self.assertEqual(result.returncode, 2)
        self.assertIn("SAE_LAB_SHARED_ACK=YES", result.stderr)

    def test_shared_mode_reports_preexisting_listeners_without_failing_on_them(self):
        result = run_script({"SAE_LAB_MODE": "shared", "SAE_LAB_SHARED_ACK": "YES"})
        self.assertIn("INFO: écoutes DNS/HTTP hors boucle locale", result.stdout)
        self.assertNotIn("DNS/HTTP listener outside loopback/lab address", result.stderr)

    def test_unknown_mode_is_refused(self):
        result = run_script({"SAE_LAB_MODE": "prod"})
        self.assertEqual(result.returncode, 2)
        self.assertIn("SAE_LAB_MODE invalide", result.stderr)


if __name__ == "__main__":
    unittest.main()
