#!/usr/bin/env python3
"""`sae-vm repair` : remettre VirtualBox en état, dans le bon ordre.

Le message `VERR_VMX_IN_VMX_ROOT_MODE` a deux causes distinctes — un module kvm
chargé, ou l'état « VT-x activé » laissé dans `vboxdrv` par une VM avortée. Ce
module ne traite que la seconde, et les tests fixent ce qui a réellement cassé
sur l'hôte : l'ordre de déchargement, le `-a` sans lequel `modprobe` ne charge
qu'un module, et la recréation du réseau host-only que le déchargement supprime.
"""
from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from sae_vm.config import VMSettings
from sae_vm.repair import (
    KVM_MODULES,
    MODULES,
    blacklist_kvm,
    cycle_kvm,
    load_command,
    loaded_modules,
    release_kvm,
    repair,
    running_vms,
    unload_commands,
)
from sae_vm.runner import VMCommandError

RUNNING = '''"sae-client" {4f3c1a2b-2222-4a2b-9c3d-000000000002}
'''

MODULES_FILE = """vboxnetadp 28672 0
vboxnetflt 40960 0
vboxdrv 704512 2 vboxnetadp,vboxnetflt
"""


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


class CommandShapeTests(unittest.TestCase):
    def test_loading_uses_dash_a(self):
        # Mesuré : sans -a, modprobe ne charge que le premier module et les
        # suivants deviennent des paramètres — VBoxManage échoue ensuite.
        self.assertEqual(load_command(), ["modprobe", "-a", *MODULES])

    def test_unloading_goes_from_the_most_dependent_module(self):
        order = [command[-1] for command in unload_commands()]
        self.assertLess(order.index("vboxnetadp"), order.index("vboxnetflt"))
        self.assertLess(order.index("vboxnetflt"), order.index("vboxdrv"))


class RunningVmTests(unittest.TestCase):
    def test_a_running_vm_is_named(self):
        runner = lambda *a, **k: SimpleNamespace(returncode=0, stdout=RUNNING, stderr="")
        self.assertEqual(running_vms(runner), ["sae-client"])

    def test_no_vm_means_an_empty_list(self):
        runner = lambda *a, **k: SimpleNamespace(returncode=0, stdout="", stderr="")
        self.assertEqual(running_vms(runner), [])


class KvmTests(unittest.TestCase):
    def setUp(self):
        handle = tempfile.NamedTemporaryFile("w", suffix=".modules", delete=False)
        handle.write(MODULES_FILE)
        handle.close()
        self.clean = Path(handle.name)

    def tearDown(self):
        self.clean.unlink(missing_ok=True)

    def test_kvm_modules_are_unloaded_from_the_specific_to_the_generic(self):
        calls = []
        runner = lambda args, **k: calls.append(list(args)) or SimpleNamespace(returncode=0)
        release_kvm(runner, sequence(set()))
        self.assertEqual([call[-1] for call in calls], list(KVM_MODULES))

    def test_a_kvm_module_that_stays_loaded_is_reported(self):
        # Sortie réelle de l'hôte : kvm_intel 417792 0 / kvm 1409024 1 kvm_intel
        handle = tempfile.NamedTemporaryFile("w", suffix=".modules", delete=False)
        handle.write("kvm_intel 417792 0\nkvm 1409024 1 kvm_intel\n")
        handle.close()
        try:
            runner = lambda args, **k: SimpleNamespace(returncode=1, stdout="", stderr="busy")
            with self.assertRaises(VMCommandError) as raised:
                release_kvm(runner, lambda: {"kvm_intel", "kvm"})
        finally:
            Path(handle.name).unlink(missing_ok=True)
        self.assertIn("kvm_intel", str(raised.exception))
        self.assertIn("/dev/kvm", str(raised.exception))

    def test_the_cycle_loads_then_unloads_so_vmxoff_runs_on_every_cpu(self):
        calls = []
        def runner(args, **k):
            calls.append(list(args))
            return SimpleNamespace(returncode=0)
        steps = cycle_kvm(runner, sequence(set()))
        self.assertEqual(calls[0], ["modprobe", "kvm_intel"])
        self.assertEqual([call[-1] for call in calls[1:]], list(KVM_MODULES))
        self.assertIn("VMXOFF", steps[0])

    def test_a_refused_vmxon_names_the_only_way_out(self):
        # Aucun module chargé et VMXON refusé : le mode racine est tenu en dessous.
        runner = lambda args, **k: SimpleNamespace(returncode=1, stdout="", stderr="")
        with self.assertRaises(VMCommandError) as raised:
            cycle_kvm(runner, sequence(set()))
        self.assertIn("Redémarrer", str(raised.exception))
        self.assertIn("firmware", str(raised.exception))

    def test_the_blacklist_file_names_the_three_modules(self):
        calls = []
        runner = lambda args, **k: calls.append(list(args)) or SimpleNamespace(returncode=0)
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / "blacklist-kvm.conf"
            blacklist_kvm(runner, target)
            text = target.read_text(encoding="utf-8")
        for module in KVM_MODULES:
            self.assertIn(f"blacklist {module}", text)
        self.assertIn(["update-initramfs", "-u"], calls)


class RepairCommandTests(unittest.TestCase):
    def test_running_it_inside_a_guest_explains_where_to_run_it(self):
        # Mesuré : lancé sur sae-server, `repair` rendait
        # « [Errno 2] No such file or directory: 'VBoxManage' ».
        import sae_vm.cli as cli
        with patch.object(cli, "repair", side_effect=FileNotFoundError("VBoxManage")):
            with patch("sys.stderr") as stderr:
                code = cli.print_repair()
        self.assertEqual(code, 1)
        message = " ".join(str(call.args[0]) for call in stderr.write.call_args_list)
        self.assertIn("hôte des VM", message)
        self.assertIn("sae-server", message)


class RepairTests(unittest.TestCase):
    def setUp(self):
        self.settings = VMSettings.from_env()
        self.calls: list[list[str]] = []
        handle = tempfile.NamedTemporaryFile("w", suffix=".modules", delete=False)
        handle.write(MODULES_FILE)
        handle.close()
        self.modules_file = Path(handle.name)

    def tearDown(self):
        self.modules_file.unlink(missing_ok=True)

    def runner(self, stdout=""):
        def run(args, **kwargs):
            self.calls.append(list(args))
            if list(args)[:3] == ["VBoxManage", "list", "runningvms"]:
                return SimpleNamespace(returncode=0, stdout=stdout, stderr="")
            return SimpleNamespace(returncode=0, stdout="", stderr="")
        return run

    def test_a_running_vm_stops_the_repair_before_any_module_work(self):
        with patch("sae_vm.repair.os.geteuid", return_value=0):
            with self.assertRaises(VMCommandError) as raised:
                repair(self.settings, runner=self.runner(RUNNING),
                       reader=sequence(set(), set(MODULES)))
        self.assertIn("sae-client", str(raised.exception))
        self.assertFalse([call for call in self.calls if call and call[0] == "modprobe"])

    def test_root_is_required(self):
        with patch("sae_vm.repair.os.geteuid", return_value=1000):
            with self.assertRaises(VMCommandError) as raised:
                repair(self.settings, runner=self.runner(),
                       reader=sequence(set(), set(MODULES)))
        self.assertIn("sudo", str(raised.exception))
        self.assertEqual(self.calls, [])

    def test_the_three_modules_are_reloaded_then_the_network_is_made(self):
        with patch("sae_vm.repair.os.geteuid", return_value=0), \
             patch("sae_vm.repair.setup_host_network") as hostonly:
            steps = repair(self.settings, runner=self.runner(),
                           reader=sequence(set(), set(MODULES)))
        hostonly.assert_called_once_with(self.settings)
        self.assertIn(["modprobe", "-a", *MODULES], self.calls)
        self.assertIn(["ip", "link", "set", "vboxnet0", "up"], self.calls)
        self.assertEqual(len(steps), 5)

    def test_an_unload_is_attempted_for_every_module_even_if_absent(self):
        with patch("sae_vm.repair.os.geteuid", return_value=0), \
             patch("sae_vm.repair.setup_host_network"):
            repair(self.settings, runner=self.runner(),
                   reader=sequence(set(), set(MODULES)))
        unloaded = [call[-1] for call in self.calls if call[:2] == ["modprobe", "-r"]]
        self.assertEqual(unloaded, ["vboxnetadp", "vboxnetflt", "vboxpci", "vboxdrv"])

    def test_modules_missing_after_the_reload_are_reported(self):
        handle = tempfile.NamedTemporaryFile("w", suffix=".modules", delete=False)
        handle.write("vboxdrv 704512 0\n")
        handle.close()
        try:
            with patch("sae_vm.repair.os.geteuid", return_value=0), \
                 patch("sae_vm.repair.setup_host_network") as hostonly:
                with self.assertRaises(VMCommandError) as raised:
                    repair(self.settings, runner=self.runner(),
                           reader=sequence(set(), {"vboxdrv"}))
        finally:
            Path(handle.name).unlink(missing_ok=True)
        self.assertIn("vboxnetflt", str(raised.exception))
        self.assertIn("vboxconfig", str(raised.exception))
        hostonly.assert_not_called()

    def test_an_unload_that_does_not_happen_is_an_error(self):
        # Mesuré : `repair` annonçait « modules déchargés » alors que `modprobe -r`
        # butait sur un processus tenant /dev/vboxdrv ; l'état périmé survivait.
        with patch("sae_vm.repair.os.geteuid", return_value=0), \
             patch("sae_vm.repair.setup_host_network") as hostonly:
            with self.assertRaises(VMCommandError) as raised:
                repair(self.settings, runner=self.runner(),
                       reader=lambda: set(MODULES))
        message = str(raised.exception)
        self.assertIn("dev/vboxdrv", message)
        self.assertIn("pkill", message)
        hostonly.assert_not_called()

    def test_the_services_holding_vboxdrv_are_stopped_before_unloading(self):
        with patch("sae_vm.repair.os.geteuid", return_value=0), \
             patch("sae_vm.repair.setup_host_network"):
            repair(self.settings, runner=self.runner(),
                   reader=sequence(set(), set(MODULES)))
        kills = [call for call in self.calls if call[:2] == ["pkill", "-f"]]
        self.assertEqual([call[-1] for call in kills], ["VBoxSVC", "VBoxHeadless"])

    def test_the_modules_file_is_read_as_a_set(self):
        self.assertEqual(loaded_modules(self.modules_file), set(MODULES))


if __name__ == "__main__":
    unittest.main()
