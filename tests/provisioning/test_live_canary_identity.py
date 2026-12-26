"""Identité de labo du canari réel (paramétrable, fail-closed).

Le canari `projet/tests-manuels/test-provisioning-live.py` crée de vraies
ressources : il doit refuser de démarrer sur une machine qui n'est pas le labo
jetable. L'identité du labo (IP publiée dans la zone + zone DNS) était figée sur
la disposition VirtualBox `192.168.56.10` / `dataminer.sae.fr` ; elle est
maintenant lue dans `SAE_LAB_IP` / `SAE_LAB_ZONE`, avec repli sur la politique
root (`server_ip`, `local_zone`), et l'adresse doit être portée par une interface
locale.

Ces tests n'exécutent aucune commande système : ils chargent le script comme
module et simulent la sortie de `ip -o addr show`.
"""
from __future__ import annotations

import importlib.util
import os
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "projet/tests-manuels/test-provisioning-live.py"

spec = importlib.util.spec_from_file_location("sae_live_canary", SCRIPT)
assert spec and spec.loader
canary = importlib.util.module_from_spec(spec)
spec.loader.exec_module(canary)

POLICY = {"server_ip": "100.64.0.4", "local_zone": "dataminer.sae.fr"}


class LabIdentityTests(unittest.TestCase):
    def test_policy_values_are_used_by_default(self):
        with patch.dict(os.environ, {}, clear=False):
            os.environ.pop("SAE_LAB_IP", None)
            os.environ.pop("SAE_LAB_ZONE", None)
            self.assertEqual(canary.lab_identity(POLICY), ("100.64.0.4", "dataminer.sae.fr"))

    def test_environment_completes_an_empty_policy(self):
        with patch.dict(os.environ, {"SAE_LAB_IP": "100.64.0.4",
                                     "SAE_LAB_ZONE": "Labo.Example.FR."}, clear=False):
            self.assertEqual(canary.lab_identity({"server_ip": "", "local_zone": ""}),
                             ("100.64.0.4", "labo.example.fr"))

    def test_environment_can_only_confirm_the_policy(self):
        with patch.dict(os.environ, {"SAE_LAB_IP": "100.64.0.4"}, clear=False):
            self.assertEqual(canary.lab_identity({"server_ip": "100.64.0.4",
                                                  "local_zone": "dataminer.sae.fr"}),
                             ("100.64.0.4", "dataminer.sae.fr"))
        with patch.dict(os.environ, {"SAE_LAB_IP": "192.168.56.10"}, clear=False):
            with self.assertRaisesRegex(canary.LiveTestError, "differs from the root-owned server_ip"):
                canary.lab_identity(POLICY)
        with patch.dict(os.environ, {"SAE_LAB_ZONE": "autre.example.fr"}, clear=False):
            os.environ.pop("SAE_LAB_IP", None)
            with self.assertRaisesRegex(canary.LiveTestError, "differs from the root-owned local_zone"):
                canary.lab_identity(POLICY)

    def test_policy_defaults_stay_the_disposable_vbox(self):
        self.assertEqual(canary.DEFAULT_LAB_IP, "192.168.56.10")
        self.assertEqual(canary.DEFAULT_LAB_ZONE, "dataminer.sae.fr")

    def test_empty_or_invalid_identity_is_refused(self):
        for policy in ({"server_ip": "", "local_zone": "dataminer.sae.fr"},
                       {"server_ip": "not-an-ip", "local_zone": "dataminer.sae.fr"},
                       {"server_ip": "100.64.0.4", "local_zone": "bad..zone"}):
            with self.subTest(policy=policy):
                with patch.dict(os.environ, {}, clear=False):
                    os.environ.pop("SAE_LAB_IP", None)
                    os.environ.pop("SAE_LAB_ZONE", None)
                    with self.assertRaises(canary.LiveTestError):
                        canary.lab_identity(policy)

    def test_environment_cannot_inject_an_invalid_ip(self):
        with patch.dict(os.environ, {"SAE_LAB_IP": "999.1.1.1"}, clear=False):
            with self.assertRaises(canary.LiveTestError):
                canary.lab_identity(POLICY)


class LocalAddressGuardTests(unittest.TestCase):
    LISTING = (
        "1: lo    inet 127.0.0.1/8 scope host lo\n"
        "2: enp0s8    inet 192.168.56.10/24 brd 192.168.56.255 scope global enp0s8\n"
        "4: tailscale0    inet 100.64.0.4/32 scope global tailscale0\n"
        "3: enp0s3    inet 10.0.2.15/24 brd 10.0.2.255 scope global enp0s3\n"
    )

    def test_accepts_an_address_configured_on_a_local_interface(self):
        with patch.object(canary, "require_command_ok", return_value=self.LISTING):
            canary.require_local_address("192.168.56.10")

    def test_accepts_a_headscale_address_on_its_own_interface(self):
        with patch.object(canary, "require_command_ok", return_value=self.LISTING):
            canary.require_local_address("100.64.0.4")

    def test_refuses_an_address_that_is_not_local(self):
        with patch.object(canary, "require_command_ok", return_value=self.LISTING):
            with self.assertRaises(canary.LiveTestError) as caught:
                canary.require_local_address("100.64.0.99")
        self.assertIn("not assigned to a local interface", str(caught.exception))

    def test_prefix_matching_does_not_accept_a_similar_address(self):
        with patch.object(canary, "require_command_ok", return_value=self.LISTING):
            with self.assertRaises(canary.LiveTestError):
                canary.require_local_address("192.168.56.1")


if __name__ == "__main__":
    unittest.main()
