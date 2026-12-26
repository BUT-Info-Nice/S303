#!/usr/bin/env python3
"""Le réseau host-only : le créer, ou dire pourquoi il ne l'est pas.

Mesuré le 26/12/2026 : après `modprobe -r vboxnetadp`, `vboxnet0` disparaît et
VirtualBox refuse le démarrage avec « les interfaces réseau physiques suivantes
n'ont pu être trouvées ». La création, elle, échoue sans bruit (`check=False`) et
le script continuait — d'où une fenêtre d'erreur au lieu d'un message clair.
"""
from __future__ import annotations

import unittest
from types import SimpleNamespace
from unittest.mock import patch

from sae_vm.config import VMSettings
from sae_vm.runner import VMCommandError
from sae_vm.virtualbox import hostonly_block, setup_host_network

ABSENT = ""

PRESENT_RIGHT_IP = """Name:            vboxnet0
GUID:            786f6276-656e-4074-8000-0a0027000000
DHCP:            Disabled
IPAddress:       192.168.56.1
NetworkMask:     255.255.255.0
Status:          Up

"""

PRESENT_WRONG_IP = PRESENT_RIGHT_IP.replace("192.168.56.1", "192.168.99.1")


class HostonlyBlockTests(unittest.TestCase):
    def test_the_block_is_found_by_exact_name(self):
        output = PRESENT_RIGHT_IP + PRESENT_RIGHT_IP.replace("vboxnet0", "vboxnet1")
        block = hostonly_block(output, "vboxnet1")
        self.assertIn("vboxnet1", block)
        self.assertNotIn("vboxnet0", block)

    def test_a_mentioned_name_is_not_an_existing_interface(self):
        # Le nom apparaît dans VBoxNetworkName, mais aucune interface de ce nom.
        output = PRESENT_RIGHT_IP.replace("vboxnet0", "vboxnet1")
        self.assertEqual(hostonly_block(output, "vboxnet0"), "")
        self.assertEqual(hostonly_block("", "vboxnet0"), "")


class SetupHostNetworkTests(unittest.TestCase):
    def setUp(self):
        self.settings = VMSettings.from_env()
        self.calls = []

    def fake_run(self, responses):
        def runner(args, **kwargs):
            self.calls.append(list(args))
            for predicate, response in responses:
                if predicate(args):
                    if isinstance(response, Exception):
                        raise response
                    return response
            return SimpleNamespace(returncode=0, stdout="", stderr="")
        return runner

    def test_an_existing_network_with_the_right_address_is_left_alone(self):
        runner = self.fake_run([(lambda a: True,
                                 SimpleNamespace(returncode=0, stdout=PRESENT_RIGHT_IP,
                                                 stderr=""))])
        with patch("sae_vm.virtualbox.run", runner):
            setup_host_network(self.settings)
        self.assertEqual(self.calls, [["VBoxManage", "list", "hostonlyifs"]])

    def test_an_existing_network_with_another_address_is_reconfigured(self):
        runner = self.fake_run([
            (lambda a: a[1:3] == ["list", "hostonlyifs"],
             SimpleNamespace(returncode=0, stdout=PRESENT_WRONG_IP, stderr="")),
            (lambda a: a[1:3] == ["hostonlyif", "ipconfig"],
             SimpleNamespace(returncode=0, stdout="", stderr="")),
        ])
        with patch("sae_vm.virtualbox.run", runner):
            setup_host_network(self.settings)
        self.assertIn(["VBoxManage", "hostonlyif", "ipconfig", "vboxnet0",
                       "--ip", "192.168.56.1", "--netmask", "255.255.255.0"], self.calls)

    def test_a_silent_creation_failure_raises_instead_of_continuing(self):
        runner = self.fake_run([
            (lambda a: a[1:3] == ["list", "hostonlyifs"],
             SimpleNamespace(returncode=0, stdout=ABSENT, stderr="")),
            (lambda a: a[1:3] == ["hostonlyif", "create"],
             SimpleNamespace(returncode=1, stdout="",
                             stderr="VBoxManage: error: Failed to create a host network interface")),
        ])
        with patch("sae_vm.virtualbox.run", runner):
            with self.assertRaises(VMCommandError) as raised:
                setup_host_network(self.settings)
        self.assertIn("vboxnetadp", str(raised.exception))
        self.assertIn("Failed to create", str(raised.exception))

    def test_a_creation_returning_another_name_says_how_to_free_it(self):
        runner = self.fake_run([
            (lambda a: a[1:3] == ["list", "hostonlyifs"],
             SimpleNamespace(returncode=0, stdout=ABSENT, stderr="")),
            (lambda a: a[1:3] == ["hostonlyif", "create"],
             SimpleNamespace(returncode=0, stdout="Interface 'vboxnet1' was successfully created\n",
                             stderr="")),
        ])
        with patch("sae_vm.virtualbox.run", runner):
            with self.assertRaises(VMCommandError) as raised:
                setup_host_network(self.settings)
        self.assertIn("vboxnet1", str(raised.exception))
        self.assertIn("VBoxManage hostonlyif remove vboxnet1", str(raised.exception))

    def test_a_creation_that_leaves_nothing_is_reported(self):
        runner = self.fake_run([
            (lambda a: a[1:3] == ["list", "hostonlyifs"],
             SimpleNamespace(returncode=0, stdout=ABSENT, stderr="")),
            (lambda a: a[1:3] == ["hostonlyif", "create"],
             SimpleNamespace(returncode=0, stdout="Interface 'vboxnet0' was successfully created\n",
                             stderr="")),
            (lambda a: a[1:2] == ["hostonlyif"],
             SimpleNamespace(returncode=0, stdout="", stderr="")),
        ])
        with patch("sae_vm.virtualbox.run", runner):
            with self.assertRaises(VMCommandError) as raised:
                setup_host_network(self.settings)
        self.assertIn("reste introuvable", str(raised.exception))


if __name__ == "__main__":
    unittest.main()
