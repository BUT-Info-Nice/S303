#!/usr/bin/env python3
"""Interroge le noyau directement en `quotactl()` : pourquoi `setquota` ment-il ?

Contexte (26/12/2026, `sae-server`) : sur `/dev/sda1 ext4` monté
`quota,usrquota,grpquota`, `setquota -u <compte> 51200 51200 0 0 /` rend **0**
et `quota -u` répond ensuite « no limited resources used », pour un compte
système comme pour un compte normal, par nom comme par uid. `strace` n'est pas
installé et `quotaon -p` sort en code 1 tout en affichant « is on ».

La commande `setquota` n'est qu'un emballage : elle appelle `quotactl()`. Cette
sonde fait le même appel via `ctypes` et **rapporte errno**, ce que la commande
cache. Elle lit aussi le format de quota réel du système de fichiers
(`Q_GETFMT`) : sur cet hôte, la vieille option de montage `quota` (format v1,
fichier `quota.user`) coexiste avec un `/aquota.user` (format v2) — et
`/quota.user` est absent, ce qui est exactement le genre d'incohérence qui fait
échouer silencieusement une écriture de limite.

Usage :
    sudo python3 projet/tests-manuels/sonde-quotactl.py                  # /dev/sda1, compte du dernier canari
    sudo python3 projet/tests-manuels/sonde-quotactl.py --compte saec9096s7022b
    sudo python3 projet/tests-manuels/sonde-quotactl.py --device /dev/sda1 --blocs 51200

La sonde **écrit** une limite (par défaut 51200 blocs de 1 Kio) sur le compte
donné, puis la relit : c'est le seul moyen de reproduire le défaut. Elle remet
ensuite la limite à zéro si `--laisser` n'est pas donné.
"""
from __future__ import annotations

import argparse
import ctypes
import errno
import os
import pwd
import subprocess
import sys

# linux/quota.h : QCMD(cmd, type) = (cmd << 8) | (type & 0xff)
Q_GETFMT = 0x800004
Q_GETINFO = 0x800005
Q_GETQUOTA = 0x800007
Q_SETQUOTA = 0x800008
USRQUOTA = 0
SUBCMDMASK = 0x00FF
SUBCMDSHIFT = 8

# structure `dqblk` v2 (limites en octets pour les blocs)
class Dqblk(ctypes.Structure):
    _fields_ = [
        ("dqb_bhardlimit", ctypes.c_uint64),
        ("dqb_bsoftlimit", ctypes.c_uint64),
        ("dqb_curspace", ctypes.c_uint64),
        ("dqb_ihardlimit", ctypes.c_uint64),
        ("dqb_isoftlimit", ctypes.c_uint64),
        ("dqb_curinodes", ctypes.c_uint64),
        ("dqb_btime", ctypes.c_uint64),
        ("dqb_itime", ctypes.c_uint64),
        ("dqb_valid", ctypes.c_uint32),
    ]


class Dqinfo(ctypes.Structure):
    _fields_ = [
        ("dqi_bgrace", ctypes.c_uint64),
        ("dqi_igrace", ctypes.c_uint64),
        ("dqi_flags", ctypes.c_uint32),
        ("dqi_valid", ctypes.c_uint32),
    ]


def qcmd(command: int, quota_type: int = USRQUOTA) -> int:
    return (command << SUBCMDSHIFT) | (quota_type & SUBCMDMASK)


LIBC = ctypes.CDLL("libc.so.6", use_errno=True)
LIBC.quotactl.restype = ctypes.c_int
LIBC.quotactl.argtypes = (ctypes.c_int, ctypes.c_char_p, ctypes.c_int, ctypes.c_void_p)


def quotactl_raw(raw_command: int, device: str, uid: int, pointer) -> tuple[int, int]:
    """Appel brut, sans encodage : sert à éprouver l'encodage lui-même."""
    ctypes.set_errno(0)
    result = LIBC.quotactl(raw_command, device.encode(), uid, pointer)
    return result, ctypes.get_errno()


def quotactl(command: int, device: str, uid: int, pointer) -> tuple[int, int]:
    """Rend (code de retour, errno) ; errno est 0 en cas de succès.

    L'encodage est celui du noyau, `QCMD(cmd, type) = (cmd << 8) | type` : passer
    la constante de `quota.h` sans décalage rend `EINVAL` (vérifié sur un système
    sans quota actif, et figé par les tests).
    """
    return quotactl_raw(qcmd(command), device, uid, pointer)


def errno_name(code: int) -> str:
    return errno.errorcode.get(code, "?")


def describe_errno(code: int) -> str:
    return f"{errno_name(code)} ({os.strerror(code)})" if code else "aucune erreur"


def device_for(path: str) -> str:
    output = subprocess.run(["findmnt", "-no", "SOURCE", "-T", path],
                            capture_output=True, text=True, check=False)
    return output.stdout.strip().splitlines()[0] if output.stdout.strip() else path


def format_name(value: int) -> str:
    return {0: "0 (aucun format lisible)", 1: "v1 (quota.user / quota.group)",
            2: "v2 (aquota.user / aquota.group)"}.get(value, f"inconnu ({value})")


def probe(device: str, account: str, blocks: int, leave: bool) -> int:
    try:
        uid = pwd.getpwnam(account).pw_uid
    except KeyError:
        print(f"REFUSÉ : compte inconnu : {account}", file=sys.stderr)
        return 2

    print(f"périphérique : {device}")
    print(f"compte       : {account} (uid {uid})")

    qfmt = ctypes.c_int(0)
    result, code = quotactl(Q_GETFMT, device, 0, ctypes.byref(qfmt))
    print(f"\n1. Q_GETFMT            : rc={result} errno={describe_errno(code)} "
          f"→ format {format_name(qfmt.value) if result == 0 else 'illisible'}")

    info = Dqinfo()
    result, code = quotactl(Q_GETINFO, device, 0, ctypes.byref(info))
    print(f"2. Q_GETINFO           : rc={result} errno={describe_errno(code)}"
          + (f" → sursis blocs {info.dqi_bgrace}s, inodes {info.dqi_igrace}s, "
             f"flags 0x{info.dqi_flags:x}" if result == 0 else ""))

    before = Dqblk()
    result, code = quotactl(Q_GETQUOTA, device, uid, ctypes.byref(before))
    print(f"3. Q_GETQUOTA (avant)  : rc={result} errno={describe_errno(code)}"
          + (f" → blocs souple={before.dqb_bsoftlimit} stricte={before.dqb_bhardlimit} "
             f"utilisés={before.dqb_curspace}" if result == 0 else ""))

    wanted_bytes = blocks * 1024
    wanted = Dqblk()
    wanted.dqb_bsoftlimit = wanted_bytes
    wanted.dqb_bhardlimit = wanted_bytes
    wanted.dqb_isoftlimit = 0
    wanted.dqb_ihardlimit = 0
    result, code = quotactl(Q_SETQUOTA, device, uid, ctypes.byref(wanted))
    print(f"4. Q_SETQUOTA ({blocks} Kio) : rc={result} errno={describe_errno(code)}")

    after = Dqblk()
    result2, code2 = quotactl(Q_GETQUOTA, device, uid, ctypes.byref(after))
    print(f"5. Q_GETQUOTA (après)  : rc={result2} errno={describe_errno(code2)}"
          + (f" → blocs souple={after.dqb_bsoftlimit} stricte={after.dqb_bhardlimit}"
             if result2 == 0 else ""))

    applied = after.dqb_bsoftlimit == wanted_bytes and after.dqb_bhardlimit == wanted_bytes
    print(f"\nVERDICT : la limite {'EST' if applied else 'N’EST PAS'} appliquée par le noyau")
    if not applied:
        print("  → la commande `setquota` rend 0 mais l'appel système échoue ou est ignoré :")
        print(f"    errno de Q_SETQUOTA = {describe_errno(code)}")
        print("    • EPERM/EACCES : droits ou quotas désactivés côté noyau")
        print("    • ESRCH        : aucune entrée de quota pour cet uid (fichier/format)")
        print("    • EINVAL       : format ou structure incompatible avec le montage")
        print("    • ENOSYS/ENOTSUP : quota non pris en charge par ce montage")
        print("  Vérifie ensuite : `mount | grep $(findmnt -no SOURCE -T /)`, "
              "`ls -l /aquota.user /quota.user`, et l'option de montage `quota` (v1) "
              "face à un fichier v2.")
    else:
        print("  → le noyau applique la limite : la lecture par `quota -u` est le maillon")
        print("    à vérifier (binaire, format, cache).")

    if result == 0 and not leave:
        reset = Dqblk()
        quotactl(Q_SETQUOTA, device, uid, ctypes.byref(reset))
        print("\nlimite remise à zéro (--laisser pour la conserver)")
    return 0 if applied else 1


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--compte", default="saec9096s7022b",
                        help="compte à éprouver (défaut : le dernier canari)")
    parser.add_argument("--device", default=None,
                        help="périphérique (défaut : celui qui porte /)")
    parser.add_argument("--blocs", type=int, default=51200,
                        help="limite souple/stricte en blocs de 1 Kio (défaut : 51200)")
    parser.add_argument("--laisser", action="store_true",
                        help="ne pas remettre la limite à zéro après la mesure")
    arguments = parser.parse_args()

    if os.geteuid() != 0:
        print("REFUSÉ : quotactl() exige root ; relance avec sudo.", file=sys.stderr)
        return 2
    device = arguments.device or device_for("/")
    return probe(device, arguments.compte, arguments.blocs, arguments.laisser)


if __name__ == "__main__":
    raise SystemExit(main())
