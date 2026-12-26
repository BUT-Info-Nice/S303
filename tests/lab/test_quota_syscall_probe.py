"""Mécanique de `sonde-quotactl.py` (sans privilège, sans système de quota).

La sonde existe parce que `setquota` rend 0 sans rien appliquer sur `sae-server` :
seul `quotactl()` et son `errno` disent la vérité. Ces tests vérifient ce qui peut
l'être hors hôte : le calcul des commandes, la taille de `dqblk` (structure v2
64 bits), la traduction des codes et le refus sans root. Ils appellent aussi
`quotactl()` pour de vrai — sur un système sans quota actif, il doit répondre
proprement (code -1, `errno` renseigné) et non planter.
"""
from __future__ import annotations

import importlib.util
import os
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "projet/tests-manuels/sonde-quotactl.py"


def load_module():
    spec = importlib.util.spec_from_file_location("sonde_quotactl", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


class CommandEncodingTests(unittest.TestCase):
    def setUp(self):
        self.module = load_module()

    def test_qcmd_follows_the_kernel_encoding(self):
        # QCMD(cmd, type) = (cmd << 8) | type : le noyau décale, il ne faut pas
        # passer la constante de quota.h telle quelle (EINVAL, vérifié ci-dessous).
        self.assertEqual(self.module.qcmd(self.module.Q_GETQUOTA), 0x80000700)
        self.assertEqual(self.module.qcmd(self.module.Q_SETQUOTA), 0x80000800)
        self.assertEqual(self.module.qcmd(self.module.Q_GETFMT), 0x80000400)
        self.assertEqual(self.module.qcmd(self.module.Q_GETINFO), 0x80000500)

    def test_the_quota_type_is_encoded_in_the_low_byte(self):
        self.assertEqual(self.module.qcmd(self.module.Q_GETQUOTA, 1), 0x80000701)

    def test_dqblk_has_the_64bit_v2_layout(self):
        import ctypes
        self.assertEqual(ctypes.sizeof(self.module.Dqblk), 72)
        self.assertEqual(ctypes.sizeof(self.module.Dqinfo), 24)

    def test_errors_and_formats_are_readable(self):
        self.assertIn("EPERM", self.module.describe_errno(1))
        self.assertEqual(self.module.describe_errno(0), "aucune erreur")
        self.assertIn("v2", self.module.format_name(2))
        self.assertIn("v1", self.module.format_name(1))


class RealSyscallTests(unittest.TestCase):
    def setUp(self):
        self.module = load_module()

    def test_an_unknown_command_is_rejected_while_ours_is_recognised(self):
        # Preuve empirique de l'encodage : le noyau répond EINVAL à une commande
        # inconnue, et autre chose (ESRCH/EPERM/succès) à la nôtre.
        import ctypes
        device = self.module.device_for("/")
        holder = ctypes.c_int(0)
        _, bogus = self.module.quotactl_raw(0x123456, device, 0, ctypes.byref(holder))
        self.assertEqual(self.module.errno_name(bogus), "EINVAL")
        result, ours = self.module.quotactl(self.module.Q_GETFMT, device, 0,
                                            ctypes.byref(holder))
        if result != 0:
            self.assertNotEqual(self.module.errno_name(ours), "EINVAL")

    def test_quotactl_returns_an_errno_instead_of_raising(self):
        import ctypes
        device = self.module.device_for("/")
        self.assertTrue(device.startswith("/"))
        holder = ctypes.c_int(0)
        result, code = self.module.quotactl(self.module.Q_GETFMT, device, 0,
                                            ctypes.byref(holder))
        # Sur un hôte sans quota actif : -1 et un errno documenté (ESRCH/ENOSYS/
        # EPERM selon la configuration) ; l'essentiel est que l'appel soit fait
        # et que l'erreur soit rapportée, jamais masquée.
        if result != 0:
            self.assertNotEqual(code, 0)
            self.assertIn("(", self.module.describe_errno(code))


@unittest.skipIf(os.geteuid() == 0, "ce garde concerne l'appelant non privilégié")
class PrivilegeGuardTests(unittest.TestCase):
    def test_the_probe_can_read_without_writing(self):
        # `--lire` doit exister : sur un hôte où l'écriture est douteuse, on veut
        # d'abord comparer ce que le noyau rapporte à ce que les commandes montrent.
        module = load_module()
        self.assertEqual(module.probe("/dev/inexistant", "root", 51200, False, write=False), 0)

    def test_the_enforcement_probe_is_a_first_class_mode(self):
        # La contrainte réelle est la seule preuve qui tranche entre « limite
        # absente » et « limite appliquée mais invisible pour les commandes ».
        module = load_module()
        self.assertTrue(callable(module.enforcement_probe))
        self.assertEqual(module.enforcement_probe("/dev/inexistant", "compte-absent", 51200, 60), 2)

    def test_it_refuses_to_run_without_root(self):
        result = subprocess.run([sys.executable, str(SCRIPT)], capture_output=True,
                                text=True, timeout=60, check=False)
        self.assertEqual(result.returncode, 2)
        self.assertIn("REFUSÉ", result.stderr)
        self.assertIn("sudo", result.stderr)

    def test_an_unknown_account_is_named(self):
        module = load_module()
        code = module.probe("/dev/inexistant", "compte-qui-nexiste-pas", 51200, False)
        self.assertEqual(code, 2)


if __name__ == "__main__":
    unittest.main()


class HelperQuotaCallTests(unittest.TestCase):
    """Le helper pose la limite par le même appel système que la sonde.

    `setquota` rend 0 sans effet visible sur `sae-server` : le helper ne peut donc
    pas fonder sa garantie dessus. Ces tests figent l'encodage et la structure
    partagés avec la sonde — si l'un dérive, la limite serait posée sur autre
    chose que ce que le noyau applique.
    """

    def setUp(self):
        sys.path.insert(0, str(ROOT))
        import sae_provision.customer_resources as module
        self.helper = module
        self.probe = load_module()

    def tearDown(self):
        if str(ROOT) in sys.path:
            sys.path.remove(str(ROOT))

    def test_the_helper_encodes_commands_like_the_probe(self):
        self.assertEqual(self.helper._qcmd(self.helper.Q_GETQUOTA),
                         self.probe.qcmd(self.probe.Q_GETQUOTA))
        self.assertEqual(self.helper._qcmd(self.helper.Q_SETQUOTA),
                         self.probe.qcmd(self.probe.Q_SETQUOTA))
        self.assertEqual(self.helper._qcmd(self.helper.Q_GETQUOTA),
                         self.helper._qcmd(self.helper.Q_GETQUOTA, 0))

    def test_the_helper_dqblk_matches_the_kernel_layout(self):
        import ctypes
        self.assertEqual(ctypes.sizeof(self.helper._Dqblk),
                         ctypes.sizeof(self.probe.Dqblk))
        self.assertEqual(ctypes.sizeof(self.helper._Dqblk), 72)

    def test_an_unknown_account_is_refused_before_any_write(self):
        enforced, evidence = self.helper.quota_enforce("saecompte-inexistant-42", 50)
        self.assertFalse(enforced)
        self.assertIn("compte inconnu", evidence)

    def test_reading_never_raises_without_quota_support(self):
        # Sans quota actif (sandbox, conteneur), la lecture doit rendre None.
        limits = self.helper.quota_blocks(0, device="/")
        self.assertTrue(limits is None or isinstance(limits, list))

    def test_the_limit_is_written_in_kib_blocks_not_in_bytes(self):
        """Le noyau compte en blocs de 1 Kio : 50 Mio s'écrit 51200, pas 52428800.

        Mesuré sur `sae-server` le 26/12/2026 : une valeur brute de 51200 (blocs)
        contraint l'écriture à 52428800 octets, alors que 52428800 est ignoré et
        laisse le compte sans limite. Le run n°9 a échoué exactement là : la
        relecture rendait 51200 et le helper attendait 52428800.
        """
        self.assertEqual(self.probe.limit_value(51200), 51200)
        self.assertEqual(self.helper.LIMIT_UNIT_KIB, 1024)
        self.assertIn("dqblk.dqb_bsoftlimit = blocks\n",
                      self.helper_source_line("dqblk.dqb_bsoftlimit"))
        self.assertIn("dqblk.dqb_bhardlimit = blocks\n",
                      self.helper_source_line("dqblk.dqb_bhardlimit"))

    def helper_source_line(self, needle: str) -> str:
        source = (ROOT / "sae_provision/customer_resources.py").read_text(encoding="utf-8")
        return "\n".join(line + "\n" for line in source.splitlines()
                         if needle in line and "=" in line)

    def test_the_helper_writes_and_reads_the_same_raw_value(self):
        """Un noyau bouchonné : le helper pose 51200 et le relit tel quel."""
        import ctypes
        stored: dict[str, int] = {}

        def kernel(command, device, uid, pointer):
            values = target = getattr(pointer, "_obj", None)
            if target is None:  # pragma: no cover - ce cas n'arrive pas ici
                return -1
            if command == self.helper._qcmd(self.helper.Q_SETQUOTA):
                stored["soft"] = values.dqb_bsoftlimit
                stored["hard"] = values.dqb_bhardlimit
                return 0
            values.dqb_bsoftlimit = stored.get("soft", 0)
            values.dqb_bhardlimit = stored.get("hard", 0)
            return 0

        from unittest.mock import patch
        with patch.object(self.helper, "_quotactl_function", return_value=kernel), \
                patch.object(self.helper, "quota_device", return_value="/dev/fake"):
            enforced, evidence = self.helper.quota_enforce("root", 50)
        self.assertTrue(enforced, evidence)
        self.assertEqual(stored, {"soft": 51200, "hard": 51200})
        self.assertIn("51200", evidence)

    def test_a_kernel_answering_in_bytes_is_not_mistaken_for_success(self):
        """Si le noyau renvoyait des octets, le helper refuserait au lieu d'accepter."""
        stored: dict[str, int] = {"soft": 0, "hard": 0}

        def kernel_bytes(command, device, uid, pointer):
            values = getattr(pointer, "_obj", None)
            if command == self.helper._qcmd(self.helper.Q_SETQUOTA):
                # Un noyau qui interpréterait la valeur comme des octets : la
                # limite réelle devient 50 Kio et la relecture vaut 1024 fois plus.
                stored["soft"] = values.dqb_bsoftlimit * 1024
                stored["hard"] = values.dqb_bhardlimit * 1024
                return 0
            values.dqb_bsoftlimit = stored["soft"]
            values.dqb_bhardlimit = stored["hard"]
            return 0

        from unittest.mock import patch
        with patch.object(self.helper, "_quotactl_function", return_value=kernel_bytes), \
                patch.object(self.helper, "quota_device", return_value="/dev/fake"):
            enforced, evidence = self.helper.quota_enforce("root", 50)
        self.assertFalse(enforced)
        self.assertIn("52428800", evidence)
