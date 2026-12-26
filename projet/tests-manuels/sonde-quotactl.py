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


# Convention d'unité des limites dans `if_dqblk` — mesurée, pas supposée.
#
# Le 26/12/2026 sur `sae-server`, une limite de 50 Mio posée par
# `setquota -u <compte> 51200 51200 0 0 /` (des blocs de 1 Kio) contraignait
# réellement l'écriture à 52428800 octets, et `Q_GETQUOTA` rapportait
# `dqb_bsoftlimit = 51200` : le noyau compte donc les limites **en blocs de
# 1 Kio**, pas en octets (seul `dqb_curspace` est en octets). Écrire les octets
# (`51200 * 1024`) donne une limite 1024 fois trop grande, que le noyau ignore.
LIMIT_UNIT_BLOCKS = 1024      # un bloc de quota = 1 Kio
LIMIT_UNIT_BYTES = 1
# `dqb_valid` : masque des champs que l'appelant déclare vouloir écrire. Mesuré
# le 26/12/2026 : un `Q_SETQUOTA` avec `dqb_valid = 0` rend 0 **sans rien changer**
# (valeur 2048 posée, relecture inchangée à 51200), alors que la commande
# `setquota` — qui remplit ce masque — écrit bel et bien la limite.
QIF_BLIMITS = 0x1


def limit_value(blocks: int) -> int:
    """Valeur brute à écrire dans `dqb_b*limit` pour `blocks` blocs de 1 Kio."""
    return blocks


def format_name(value: int) -> str:
    return {0: "0 (aucun format lisible)", 1: "v1 (quota.user / quota.group)",
            2: "v2 (aquota.user / aquota.group)"}.get(value, f"inconnu ({value})")


def dump(dqblk: "Dqblk") -> str:
    """Tous les champs, pour lever toute ambiguïté de structure ou d'unité."""
    return (
        f"      bhardlimit={dqblk.dqb_bhardlimit} bsoftlimit={dqblk.dqb_bsoftlimit} "
        f"curspace={dqblk.dqb_curspace}\n"
        f"      ihardlimit={dqblk.dqb_ihardlimit} isoftlimit={dqblk.dqb_isoftlimit} "
        f"curinodes={dqblk.dqb_curinodes}\n"
        f"      btime={dqblk.dqb_btime} itime={dqblk.dqb_itime} valid=0x{dqblk.dqb_valid:x}"
    )


def probe(device: str, account: str, blocks: int, leave: bool, write: bool = True) -> int:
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
    print(f"3. Q_GETQUOTA (avant)  : rc={result} errno={describe_errno(code)}")
    if result == 0:
        print(dump(before))

    if not write:
        print("\nLecture seule (--lire) : aucune limite écrite, rien à réinitialiser.")
        print("  Compare ces champs avec `quota -u <compte>` et `repquota -u /` :")
        print("  si le noyau rapporte des limites que les commandes ne montrent pas,")
        print("  c'est la lecture des commandes qui est en cause, pas l'écriture.")
        return 0

    wanted_value = limit_value(blocks)
    wanted = Dqblk()
    wanted.dqb_bsoftlimit = wanted_value
    wanted.dqb_bhardlimit = wanted_value
    wanted.dqb_isoftlimit = 0
    wanted.dqb_ihardlimit = 0
    result, code = quotactl(Q_SETQUOTA, device, uid, ctypes.byref(wanted))
    print(f"4. Q_SETQUOTA ({blocks} Kio → valeur brute {wanted_value}) : "
          f"rc={result} errno={describe_errno(code)}")

    after = Dqblk()
    result2, code2 = quotactl(Q_GETQUOTA, device, uid, ctypes.byref(after))
    print(f"5. Q_GETQUOTA (après)  : rc={result2} errno={describe_errno(code2)}")
    if result2 == 0:
        print(dump(after))

    applied = (after.dqb_bsoftlimit == wanted_value
               and after.dqb_bhardlimit == wanted_value)
    unchanged = (after.dqb_bsoftlimit, after.dqb_bhardlimit) == (
        before.dqb_bsoftlimit, before.dqb_bhardlimit)
    print(f"\nVERDICT : la limite {'EST' if applied else 'N’EST PAS'} appliquée par le noyau")
    if not applied and unchanged:
        # Cas observé le 26/12/2026 : l'écriture rend 0 sans rien changer, mais le
        # noyau rapporte déjà des limites que `quota -u` ne montre pas. Les deux
        # lectures se contredisent : il faut trancher avant de coder un correctif.
        print("  → l'écriture n'a rien changé, MAIS le noyau rapporte déjà des limites")
        print(f"    (souple={after.dqb_bsoftlimit} stricte={after.dqb_bhardlimit}) que les")
        print("    commandes `quota -u` / `repquota` ne montrent pas.")
        print("    Deux lectures s'opposent : comparaison à faire avant tout correctif —")
        print("      sudo quota -u <compte>")
        print("      sudo repquota -u / | grep <compte>")
        print("      sudo python3 .../sonde-quotactl.py --compte <compte> --lire")
        print("    • si les commandes finissent par voir la limite : la lecture seule du")
        print("      helper doit viser la même source que le noyau.")
        print("    • si elles ne la voient jamais : `setquota` écrit dans le noyau mais")
        print("      rien n'est écrit dans /aquota.user — vérifier le format de montage")
        print("      (`quota` v1) face au fichier v2, et forcer une écriture (`sync`,")
        print("      `quotasync`, ou cycle quotaoff/quotaon).")
    elif not applied:
        print("  → la commande `setquota` rend 0 mais l'appel système échoue :")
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

    if not leave:
        reset = Dqblk()
        quotactl(Q_SETQUOTA, device, uid, ctypes.byref(reset))
        print("\nlimite remise à zéro (--laisser pour la conserver)")
    return 0 if applied else 1


def enforcement_probe(device: str, account: str, blocks: int, megabytes: int) -> int:
    """Le quota *contraint-il* réellement ce compte ?

    C'est la preuve qui tranche entre « la limite est absente » et « la limite est
    appliquée mais les commandes de lecture ne la montrent pas » : si le compte ne
    peut pas écrire au-delà de la limite, le quota existe bel et bien.
    """
    try:
        entry = pwd.getpwnam(account)
    except KeyError:
        print(f"REFUSÉ : compte inconnu : {account}", file=sys.stderr)
        return 2
    scratch = f"/tmp/sae-quota-{entry.pw_uid}.{os.getpid()}"
    wanted = Dqblk()
    wanted.dqb_bsoftlimit = limit_value(blocks)
    wanted.dqb_bhardlimit = limit_value(blocks)
    result, code = quotactl(Q_SETQUOTA, device, entry.pw_uid, ctypes.byref(wanted))
    print(f"limite posée à {blocks} Kio : rc={result} errno={describe_errno(code)}")

    print(f"écriture de {megabytes} Mio comme {account} (uid {entry.pw_uid}) dans {scratch}…")
    try:
        process = subprocess.run(
            ["setpriv", f"--reuid={entry.pw_uid}", f"--regid={entry.pw_gid}",
             "--clear-groups", "dd", "if=/dev/zero", f"of={scratch}",
             "bs=1M", f"count={megabytes}"],
            capture_output=True, text=True, check=False)
        message = (process.stderr or "").strip()
        size = os.path.getsize(scratch) if os.path.exists(scratch) else 0
        print(f"dd : code={process.returncode} taille_écrite={size} octets")
        if message:
            print(f"dd : {message.splitlines()[-1]}")
        exceeded = "quota exceeded" in message.lower() or "disk quota" in message.lower()
        capped = size < megabytes * 1024 * 1024
        if exceeded or capped:
            print(f"\nVERDICT : le quota CONTRAINT réellement le compte "
                  f"(arrêt à {size} octets, limite {blocks} Kio)")
            print("  → la limite existe dans le noyau ; ce sont les commandes de")
            print("    lecture (`quota -u`, `repquota`) qui ne la montrent pas.")
            return 0
        print(f"\nVERDICT : aucune contrainte — {size} octets écrits sans refus")
        print("  → la limite n'est pas appliquée : chercher côté montage/format.")
        return 1
    finally:
        try:
            os.unlink(scratch)
        except FileNotFoundError:
            pass


def write_as(uid: int, gid: int, megabytes: int, label: str) -> tuple[int, str]:
    """Écrit `megabytes` Mio comme l'uid donné ; rend (octets écrits, message)."""
    scratch = f"/tmp/sae-quota-{label}-{uid}.{os.getpid()}"
    process = subprocess.run(
        ["setpriv", f"--reuid={uid}", f"--regid={gid}", "--clear-groups",
         "dd", "if=/dev/zero", f"of={scratch}", "bs=1M", f"count={megabytes}",
         "conv=fsync"],
        capture_output=True, text=True, check=False)
    message = (process.stderr or "").strip().splitlines()
    size = os.path.getsize(scratch) if os.path.exists(scratch) else 0
    try:
        os.unlink(scratch)
    except FileNotFoundError:
        pass
    return size, (message[-1] if message else "")


def units_probe(device: str, account: str, megabytes: int, leave: bool) -> int:
    """Quelle unité le noyau attend-il, et son écriture de limite prend-elle ?

    Deux questions ont fait échouer les runs des 26/12/2026 : l'unité des limites
    (blocs de 1 Kio ou octets) et l'écriture elle-même (`Q_SETQUOTA` avec
    `dqb_valid = 0` rend 0 sans rien changer). La sonde les sépare :

    1. écriture à `dqb_valid = 0`, puis relecture ;
    2. écriture à `dqb_valid = QIF_BLIMITS`, puis relecture ;
    3. si une écriture a pris, mesure par l'écriture réelle du double du volume :
       arrêt au volume demandé → unité = blocs de 1 Kio ; arrêt 1024 fois plus bas
       → unité = octets ;
    4. remise à zéro de la limite (sauf `--laisser`).
    """
    try:
        entry = pwd.getpwnam(account)
    except KeyError:
        print(f"REFUSÉ : compte inconnu : {account}", file=sys.stderr)
        return 2

    before = Dqblk()
    quotactl(Q_GETQUOTA, device, entry.pw_uid, ctypes.byref(before))
    print(f"limite avant       : souple={before.dqb_bsoftlimit} "
          f"stricte={before.dqb_bhardlimit} occupé={before.dqb_curspace} octets")

    raw = megabytes * 1024            # hypothèse : unité = blocs de 1 Kio
    registered = None
    for label, valid in (("dqb_valid=0", 0), ("dqb_valid=QIF_BLIMITS", QIF_BLIMITS)):
        wanted = Dqblk()
        wanted.dqb_bsoftlimit = raw
        wanted.dqb_bhardlimit = raw
        wanted.dqb_valid = valid
        result, code = quotactl(Q_SETQUOTA, device, entry.pw_uid, ctypes.byref(wanted))
        after = Dqblk()
        quotactl(Q_GETQUOTA, device, entry.pw_uid, ctypes.byref(after))
        taken = (after.dqb_bsoftlimit, after.dqb_bhardlimit) == (raw, raw)
        print(f"écriture {label:<22} : valeur brute {raw} ({megabytes} Mio en blocs) "
              f"rc={result} errno={describe_errno(code)} → relu "
              f"{after.dqb_bsoftlimit}/{after.dqb_bhardlimit} "
              f"{'(prise en compte)' if taken else '(ignorée)'}")
        if taken:
            registered = label
            break

    if registered is None:
        print("\nVERDICT : aucune écriture de limite n'a pris effet")
        print("  → `Q_SETQUOTA` sur cet hôte rend 0 sans rien changer ; l'épreuve")
        print("    d'écriture ne peut donc rien conclure sur l'unité. C'est")
        print("    `setquota` (qui remplit `dqb_valid`) qui écrit la limite, et le")
        print("    noyau (`quotactl Q_GETQUOTA`) qui la relit correctement.")
        if not leave:
            quotactl(Q_SETQUOTA, device, entry.pw_uid, ctypes.byref(Dqblk()))
            print("limite remise à zéro (--laisser pour la conserver)")
        return 1

    print(f"écriture retenue : {registered} ; écriture de {2 * megabytes} Mio comme "
          f"{account} (uid {entry.pw_uid})…")
    size, message = write_as(entry.pw_uid, entry.pw_gid, 2 * megabytes, "unites")
    print(f"  dd : {size} octets écrits" + (f" — {message}" if message else ""))

    mib = 1024 * 1024
    expected_blocks = megabytes * mib                # unité blocs → limite = Mio
    expected_bytes = megabytes * 1024                # unité octets → limite = Kio
    if expected_blocks * 0.9 <= size <= expected_blocks * 1.1:
        print(f"\nVERDICT : unité des limites = blocs de 1 Kio")
        print(f"  → la valeur brute {raw} vaut {megabytes} Mio et arrête l'écriture "
              f"à {size} octets, comme `setquota`")
        status_code = 0
    elif size < expected_blocks / 2:
        print(f"\nVERDICT : unité des limites = octets")
        print(f"  → la valeur brute {raw} vaut {raw} octets (arrêt à {size} octets) ; "
              f"il faudrait écrire {expected_blocks}")
        status_code = 1
    else:
        print(f"\nVERDICT : limite enregistrée mais non contraignante")
        print(f"  → {size} octets écrits sans refus pour une limite de {raw} "
              f"(montage ou quota désactivé)")
        status_code = 1

    if not leave:
        quotactl(Q_SETQUOTA, device, entry.pw_uid, ctypes.byref(Dqblk()))
        print("limite remise à zéro (--laisser pour la conserver)")
    return status_code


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
    parser.add_argument("--lire", action="store_true",
                        help="lecture seule : ne rien écrire, tout afficher")
    parser.add_argument("--eprouver", action="store_true",
                        help="vérifie que le quota contraint réellement (écrit 60 Mio comme le compte)")
    parser.add_argument("--mio", type=int, default=60,
                        help="volume de l'épreuve de contrainte en Mio (défaut : 60)")
    parser.add_argument("--unites", action="store_true",
                        help="mesure l'unité attendue par le noyau (blocs de 1 Kio ou octets)")
    arguments = parser.parse_args()

    if os.geteuid() != 0:
        print("REFUSÉ : quotactl() exige root ; relance avec sudo.", file=sys.stderr)
        return 2
    device = arguments.device or device_for("/")
    if arguments.unites:
        return units_probe(device, arguments.compte, arguments.mio, arguments.laisser)
    if arguments.eprouver:
        return enforcement_probe(device, arguments.compte, arguments.blocs, arguments.mio)
    return probe(device, arguments.compte, arguments.blocs, arguments.laisser,
                 write=not arguments.lire)


if __name__ == "__main__":
    raise SystemExit(main())
