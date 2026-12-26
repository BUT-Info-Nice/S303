#!/usr/bin/env python3
"""`sae-vm start` : démarrer, et réparer une fois si VT-x est retenu.

Mesuré le 26/12/2026 : le refus `VERR_VMX_IN_VMX_ROOT_MODE` se répare par un cycle
kvm suivi d'un rechargement de `vboxdrv`. Retenir la séquence à la main est ce qui
a coûté le plus cher ; elle est donc déclenchée par le démarrage lui-même, une
seule fois, et sans masquer un second échec.
"""
from __future__ import annotations

import unittest
from types import SimpleNamespace
from unittest.mock import patch

from sae_vm.config import VMSettings
from sae_vm.repair import MODULES, start_vm
from sae_vm.runner import VMCommandError

def sequence(*states):
    """Lecteur de /proc/modules qui rend les états dans l'ordre demandé."""
    pending = list(states)
    last = set()
    def read():
        nonlocal last
        if pending:
            last = pending.pop(0)
        return last
    return read


ROOT_MODE = """VBoxManage: error: VT-x is being used by another hypervisor (VERR_VMX_IN_VMX_ROOT_MODE).
VBoxManage: error: VirtualBox can't operate in VMX root mode.
"""


class StartVmTests(unittest.TestCase):
    def setUp(self):
        self.settings = VMSettings.from_env()
        self.calls: list[list[str]] = []

    def runner(self, outcomes):
        """`outcomes` : réponses successives aux `startvm`, dans l'ordre."""
        pending = list(outcomes)

        def run(args, **kwargs):
            argv = list(args)
            self.calls.append(argv)
            if argv[:2] == ["VBoxManage", "startvm"]:
                response = pending.pop(0) if pending else SimpleNamespace(returncode=0)
                return response
            if argv[:3] == ["VBoxManage", "list", "runningvms"]:
                return SimpleNamespace(returncode=0, stdout="", stderr="")
            return SimpleNamespace(returncode=0, stdout="", stderr="")
        return run

    def test_a_vm_that_starts_is_not_touched(self):
        steps = start_vm("sae-client", self.settings,
                         runner=self.runner([SimpleNamespace(returncode=0, stdout="", stderr="")]),
                         reader=lambda: set())
        self.assertEqual(steps, ["sae-client démarrée (gui)"])
        self.assertEqual(len([c for c in self.calls if c[:2] == ["VBoxManage", "startvm"]]), 1)

    def test_root_mode_triggers_one_repair_and_one_retry(self):
        with patch("sae_vm.repair.os.geteuid", return_value=0), \
             patch("sae_vm.repair.setup_host_network"):
            steps = start_vm("sae-client", self.settings,
                             runner=self.runner([
                                 SimpleNamespace(returncode=1, stdout="", stderr=ROOT_MODE),
                                 SimpleNamespace(returncode=0, stdout="", stderr=""),
                             ]),
                             reader=sequence(set(), set(), set(MODULES)))
        starts = [c for c in self.calls if c[:2] == ["VBoxManage", "startvm"]]
        self.assertEqual(len(starts), 2, "un seul nouvel essai, pas une boucle")
        self.assertEqual(starts[1], ["VBoxManage", "startvm", "sae-client", "--type", "gui"])
        self.assertIn(["modprobe", "-a", *MODULES], self.calls)
        self.assertIn("cycle kvm (VMXON puis VMXOFF sur chaque cœur) : VT-x libéré", steps)
        self.assertEqual(steps[-1], "sae-client démarrée après réparation")

    def test_another_failure_is_reported_as_is(self):
        with self.assertRaises(VMCommandError) as raised:
            start_vm("sae-client", self.settings,
                     runner=self.runner([
                         SimpleNamespace(returncode=1, stdout="",
                                         stderr="VBoxManage: error: Could not find a registered machine"),
                     ]),
                     reader=lambda: set())
        self.assertIn("aucune VM nommée", str(raised.exception))
        self.assertIn("registre de root", str(raised.exception))
        self.assertEqual(len([c for c in self.calls if c[:2] == ["VBoxManage", "startvm"]]), 1)

    def test_a_vm_already_running_is_left_alone(self):
        def run(args, **kwargs):
            self.calls.append(list(args))
            if list(args)[-2:] == ["list", "runningvms"]:
                return SimpleNamespace(returncode=0,
                                       stdout='"sae-client" {4f2c9a1b-0000}\n', stderr="")
            raise AssertionError("aucun startvm ne doit être lancé")
        steps = start_vm("sae-client", self.settings, runner=run, reader=lambda: set())
        self.assertEqual(steps, ["sae-client tourne déjà (aucune action)"])

    def test_root_uses_the_registry_of_the_graphical_user(self):
        with patch.dict("os.environ", {"SUDO_USER": "jojokes"}), \
             patch("sae_vm.repair.os.geteuid", return_value=0):
            start_vm("sae-client", self.settings,
                     runner=self.runner([SimpleNamespace(returncode=0, stdout="", stderr="")]),
                     reader=lambda: set())
        starts = [c for c in self.calls if "startvm" in c]
        self.assertEqual(starts[0][:6],
                         ["sudo", "-H", "-u", "jojokes", "--", "VBoxManage"])

    def test_root_is_required_to_repair(self):
        with patch("sae_vm.repair.os.geteuid", return_value=1000):
            with self.assertRaises(VMCommandError) as raised:
                start_vm("sae-client", self.settings,
                         runner=self.runner([
                             SimpleNamespace(returncode=1, stdout="", stderr=ROOT_MODE),
                         ]),
                         reader=lambda: set())
        self.assertIn("sudo", str(raised.exception))
        self.assertIn("sae-client", str(raised.exception))

    def test_a_second_refusal_is_not_hidden(self):
        with patch("sae_vm.repair.os.geteuid", return_value=0), \
             patch("sae_vm.repair.setup_host_network"):
            with self.assertRaises(VMCommandError) as raised:
                start_vm("sae-client", self.settings,
                         runner=self.runner([
                             SimpleNamespace(returncode=1, stdout="", stderr=ROOT_MODE),
                             SimpleNamespace(returncode=1, stdout="", stderr=ROOT_MODE),
                         ]),
                         reader=sequence(set(), set(), set(MODULES)))
        self.assertIn("refuse encore", str(raised.exception))
        self.assertIn("VERR_VMX_IN_VMX_ROOT_MODE", str(raised.exception))


if __name__ == "__main__":
    unittest.main()
