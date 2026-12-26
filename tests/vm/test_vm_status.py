#!/usr/bin/env python3
"""« Mes VM sont-elles actives ? » — une réponse lue, pas supposée.

Trois états se confondent facilement dans le gestionnaire VirtualBox : une VM
arrêtée proprement, une VM « Avortée » (arrêt brutal) et une VM « Inaccessible »
(configuration illisible). Et une VM « En cours d'exécution » ne dit rien du
réseau : le service peut ne pas répondre.

Ces tests fixent les analyseurs de `sae_vm/status.py` sur des sorties réelles de
`VBoxManage`, le rendu, et l'avertissement KVM — la cause la plus fréquente d'un
démarrage impossible sous Linux, qui n'apparaît nulle part dans l'état de la VM.
"""
from __future__ import annotations

import unittest
from types import SimpleNamespace

from sae_vm.status import (
    VmStatus,
    check_ssh,
    collect_vms,
    hostonly_warning,
    kvm_warning,
    list_hostonly,
    missing_hostonly,
    parse_forwarding,
    parse_hostonly,
    parse_hostonly_names,
    parse_vm_list,
    parse_vm_state,
    render,
)

VM_LIST = '''"sae-server" {4f3c1a2b-1111-4a2b-9c3d-000000000001}
"sae-client" {4f3c1a2b-2222-4a2b-9c3d-000000000002}
"SEB-Windows" {4f3c1a2b-3333-4a2b-9c3d-000000000003}
'''

SERVER_INFO = '''name="sae-server"
VMState="running"
VMStateChangeTime="2026-12-26T10:00:00.000000000"
Forwarding(0)="ssh-server,tcp,127.0.0.1,2222,,22"
'''
CLIENT_INFO = '''name="sae-client"
VMState="aborted"
Forwarding(0)="ssh-client,tcp,127.0.0.1,2232,,22"
Forwarding(1)="autre,udp,127.0.0.1,5353,,53"
'''


class ListParsingTests(unittest.TestCase):
    def test_names_and_uuids_are_read(self):
        self.assertEqual(parse_vm_list(VM_LIST), [
            ("sae-server", "4f3c1a2b-1111-4a2b-9c3d-000000000001"),
            ("sae-client", "4f3c1a2b-2222-4a2b-9c3d-000000000002"),
            ("SEB-Windows", "4f3c1a2b-3333-4a2b-9c3d-000000000003"),
        ])

    def test_empty_output_is_an_empty_list(self):
        self.assertEqual(parse_vm_list(""), [])
        self.assertEqual(parse_vm_list("\n\n"), [])

    def test_a_name_with_spaces_is_kept_whole(self):
        # « Mon Projet » est un nom légal : couper sur l'espace rendrait la VM
        # introuvable par l'appel suivant.
        self.assertEqual(parse_vm_list('"Mon Projet" {aaaa-1}\n'),
                         [("Mon Projet", "aaaa-1")])

    def test_noise_lines_are_ignored(self):
        self.assertEqual(parse_vm_list("VBoxManage: warning: something\n"), [])


class StateParsingTests(unittest.TestCase):
    def test_running_and_aborted_are_distinguished(self):
        self.assertEqual(parse_vm_state(SERVER_INFO), "running")
        self.assertEqual(parse_vm_state(CLIENT_INFO), "aborted")

    def test_missing_state_is_empty_not_guessed(self):
        self.assertEqual(parse_vm_state('name="x"\n'), "")

    def test_transitions_in_vbox_log_are_not_states(self):
        # `VMStateChangeTime` commence par `VMState` : une recherche laxiste
        # rapporterait une date comme état.
        self.assertEqual(parse_vm_state('VMStateChangeTime="2026-12-26"\n'), "")

    def test_states_carry_an_explanation(self):
        self.assertIn("brutal", VmStatus("vm", "aborted").note)
        self.assertIn("illisible", VmStatus("vm", "inaccessible").note)
        self.assertIn("proprement", VmStatus("vm", "poweroff").note)
        self.assertTrue(VmStatus("vm", "running").running)
        self.assertFalse(VmStatus("vm", "aborted").running)


class ForwardingTests(unittest.TestCase):
    def test_tcp_rules_are_read(self):
        self.assertEqual(parse_forwarding(SERVER_INFO), {"ssh-server": 2222})

    def test_udp_rules_are_ignored(self):
        self.assertEqual(parse_forwarding(CLIENT_INFO), {"ssh-client": 2232})

    def test_incomplete_rules_are_ignored(self):
        output = 'Forwarding(0)="ssh,tcp,127.0.0.1"\nForwarding(1)="x,tcp,127.0.0.1,abc,,22"\n'
        self.assertEqual(parse_forwarding(output), {})

    def test_an_impossible_port_is_ignored(self):
        output = 'Forwarding(0)="ssh,tcp,127.0.0.1,70000,,22"\n'
        self.assertEqual(parse_forwarding(output), {})


class CollectionTests(unittest.TestCase):
    def runner(self, infos: dict[str, tuple[int, str]], list_output: str = VM_LIST,
               list_code: int = 0):
        calls: list[list[str]] = []

        def fake(args, **kwargs):
            calls.append(list(args))
            if args[-2:] == ["list", "vms"]:
                return SimpleNamespace(returncode=list_code, stdout=list_output, stderr="")
            name = args[2]
            code, stdout = infos.get(name, (1, ""))
            return SimpleNamespace(returncode=code, stdout=stdout, stderr="")

        fake.calls = calls
        return fake

    def test_each_registered_vm_is_interrogated(self):
        runner = self.runner({
            "sae-server": (0, SERVER_INFO),
            "sae-client": (0, CLIENT_INFO),
            "SEB-Windows": (0, 'name="SEB-Windows"\nVMState="inaccessible"\n'),
        })
        rows = collect_vms(runner)
        self.assertEqual([row.name for row in rows], ["sae-server", "sae-client", "SEB-Windows"])
        self.assertEqual([row.state for row in rows], ["running", "aborted", "inaccessible"])
        self.assertEqual(rows[1].ssh_ports, (2232,))

    def test_an_unreadable_vm_is_reported_inaccessible(self):
        # `showvminfo` échoue et n'imprime aucun état : c'est exactement le cas
        # « Inaccessible » du gestionnaire, et il doit être nommé tel quel.
        runner = self.runner({"sae-server": (1, "")})
        rows = collect_vms(runner)
        self.assertEqual(rows[0].state, "inaccessible")

    def test_a_failed_list_is_an_error_not_an_empty_list(self):
        runner = self.runner({}, list_code=1)
        with self.assertRaises(Exception) as raised:
            collect_vms(runner)
        self.assertIn("VBoxManage", str(raised.exception))

    def test_collection_modifies_nothing(self):
        runner = self.runner({"sae-server": (0, SERVER_INFO), "sae-client": (0, CLIENT_INFO),
                              "SEB-Windows": (0, "")})
        collect_vms(runner)
        for call in runner.calls:
            self.assertIn(call[1], {"list", "showvminfo"}, call)
            self.assertNotIn("startvm", call)
            self.assertNotIn("controlvm", call)


class SshCheckTests(unittest.TestCase):
    def test_an_open_port_means_it_answers(self):
        def connect(address, timeout):
            assert address == ("127.0.0.1", 2222)
            return SimpleNamespace(close=lambda: None)

        rows = check_ssh([VmStatus("sae-server", "running", (2222,))], connect=connect)
        self.assertTrue(rows[0].ssh_ok)

    def test_a_closed_port_is_reported_as_silent(self):
        def connect(address, timeout):
            raise OSError("connection refused")

        rows = check_ssh([VmStatus("sae-client", "aborted", (2232,))], connect=connect)
        self.assertFalse(rows[0].ssh_ok)

    def test_without_forwarding_the_answer_stays_unknown(self):
        # Un port absent ne prouve pas que la VM est éteinte : ne rien affirmer.
        def connect(address, timeout):
            raise AssertionError("aucune connexion ne doit être tentée")

        rows = check_ssh([VmStatus("sans-redirection", "running")], connect=connect)
        self.assertIsNone(rows[0].ssh_ok)

    def test_the_original_row_is_not_mutated(self):
        row = VmStatus("sae-server", "running", (2222,))
        check_ssh([row], connect=lambda address, timeout: SimpleNamespace(close=lambda: None))
        self.assertIsNone(row.ssh_ok)


HOSTONLY_IFS = """Name:            vboxnet0
GUID:            786f6276-656e-4074-8000-0a0027000000
DHCP:            Disabled
IPAddress:       192.168.56.1
NetworkMask:     255.255.255.0
IPV6Address:
IPV6NetworkMaskPrefixLength: 0
HardwareAddress: 0a:00:27:00:00:00
MediumType:      Ethernet
Wireless:        No
Status:          Up
VBoxNetworkName: HostInterfaceNetworking-vboxnet0

"""


class HostonlyTests(unittest.TestCase):
    def test_adapters_reference_their_network_by_name(self):
        output = ('nic1="nat"\nhostonlyadapter2="vboxnet0"\n')
        self.assertEqual(parse_hostonly(output), ("vboxnet0",))

    def test_a_vm_without_host_only_adapter_references_nothing(self):
        self.assertEqual(parse_hostonly('nic1="nat"\n'), ())

    def test_present_networks_are_read_from_list_hostonlyifs(self):
        self.assertEqual(parse_hostonly_names(HOSTONLY_IFS), {"vboxnet0"})
        self.assertEqual(parse_hostonly_names(""), set())

    def test_a_referenced_network_that_is_gone_is_reported(self):
        rows = [VmStatus("sae-client", "aborted", (), None, ("vboxnet0",)),
                VmStatus("sae-server", "poweroff", (), None, ("vboxnet0",))]
        missing = missing_hostonly(rows, set())
        self.assertEqual(missing, [("vboxnet0", "sae-client"), ("vboxnet0", "sae-server")])
        self.assertEqual(missing_hostonly(rows, {"vboxnet0"}), [])

    def test_the_message_names_the_network_and_the_repair(self):
        text = hostonly_warning([("vboxnet0", "sae-client")])
        self.assertIn("vboxnet0", text)
        self.assertIn("sae-client", text)
        self.assertIn("VBoxManage hostonlyif create", text)
        self.assertIn("192.168.56.1", text)

    def test_a_missing_vboxnetadp_module_is_named(self):
        # Mesuré : hostonlyif create échoue sur /dev/vboxnetctl quand le module
        # a été déchargé ; le message doit désigner le module, pas la fenêtre.
        text = hostonly_warning([("vboxnet0", "sae-client")], vboxnetadp_loaded=False)
        self.assertIn("sudo modprobe vboxnetadp", text)
        self.assertIn("/dev/vboxnetctl", text)

    def test_a_loaded_module_adds_no_noise(self):
        for state in (True, None):
            text = hostonly_warning([("vboxnet0", "sae-client")], vboxnetadp_loaded=state)
            self.assertNotIn("modprobe", text)

    def test_an_unreadable_list_is_not_taken_for_an_empty_host(self):
        # returncode non nul : on ne doit pas annoncer que tout manque.
        runner = lambda *a, **k: SimpleNamespace(returncode=1, stdout="", stderr="boom")
        self.assertIsNone(list_hostonly(runner))

    def test_the_list_is_read_when_virtualbox_answers(self):
        runner = lambda *a, **k: SimpleNamespace(returncode=0, stdout=HOSTONLY_IFS)
        self.assertEqual(list_hostonly(runner), {"vboxnet0"})

    def test_ssh_check_keeps_the_referenced_networks(self):
        row = VmStatus("sae-client", "running", (2232,), None, ("vboxnet0",))
        checked = check_ssh([row], connect=lambda address, timeout: SimpleNamespace(
            close=lambda: None))
        self.assertEqual(checked[0].hostonly, ("vboxnet0",))


class KvmWarningTests(unittest.TestCase):
    def test_loaded_kvm_is_reported(self):
        modules = "kvm_intel 380928 0 - Live 0x0000000000000000\nkvm 1187840 1 kvm_intel, Live 0x0\n"
        warning = kvm_warning(modules)
        self.assertIn("kvm_intel", warning)
        self.assertIn("VT-x", warning)

    def test_amd_module_is_reported_too(self):
        self.assertIn("kvm_amd", kvm_warning("kvm_amd 200704 0 - Live 0x0\n"))

    def test_the_warning_says_an_unused_module_is_enough(self):
        # Sortie réelle d'un hôte où kvm_intel n'a aucun VM KVM : compteur 0, et
        # pourtant VirtualBox renvoie VERR_VMX_IN_VMX_ROOT_MODE.
        modules = "kvm_intel 417792 0\nkvm 1409024 1 kvm_intel\n"
        warning = kvm_warning(modules)
        self.assertIn("même sans VM KVM lancée", warning)
        self.assertIn("sudo modprobe -r kvm_intel kvm", warning)

    def test_the_warning_does_not_promise_the_fix(self):
        # Mesuré : modules déchargés (lsmod vide), l'erreur VT-x persiste. Le
        # message est une piste à vérifier, pas un verdict, et il le dit.
        warning = kvm_warning("kvm_intel 417792 0\n")
        self.assertIn("peut tenir", warning)
        self.assertIn("Si l'erreur persiste modules déchargés", warning)
        self.assertIn("machine invitée", warning)

    def test_an_host_without_kvm_is_quiet(self):
        self.assertIsNone(kvm_warning("vboxdrv 561152 9 - Live 0x0\nnvidia 12345 0 - Live 0x0\n"))
        self.assertIsNone(kvm_warning(""))


class RenderTests(unittest.TestCase):
    def test_the_table_separates_virtualbox_state_from_ssh(self):
        text = render([
            VmStatus("sae-server", "running", (2222,), True),
            VmStatus("sae-client", "aborted", (2232,), False),
        ])
        self.assertIn("sae-server", text)
        self.assertIn("répond", text)
        self.assertIn("muet", text)
        self.assertIn("arrêt brutal", text)

    def test_an_unknown_ssh_state_is_not_displayed_as_failure(self):
        text = render([VmStatus("vm", "running")])
        self.assertIn("?", text)
        self.assertNotIn("muet", text)

    def test_no_vm_is_said_not_hidden(self):
        self.assertIn("Aucune VM", render([]))

    def test_several_warnings_are_each_on_their_own_line(self):
        text = render([VmStatus("vm", "poweroff")], warning="kvm chargé",
                      warnings=["vboxnet0 absent"])
        self.assertIn("ATTENTION : kvm chargé", text)
        self.assertIn("ATTENTION : vboxnet0 absent", text)

    def test_the_warning_is_appended(self):
        text = render([VmStatus("vm", "poweroff")], warning="kvm_intel est chargé")
        self.assertIn("ATTENTION : kvm_intel est chargé", text)


if __name__ == "__main__":
    unittest.main()
