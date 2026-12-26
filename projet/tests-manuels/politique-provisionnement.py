#!/usr/bin/env python3
"""Bascule `enabled` de la politique root du helper de provisioning.

Pourquoi cet outil : la politique `/etc/sae/customer-provisioning.json` est un
fichier JSON `root:root 0600` dont le helper refuse toute clé inattendue ; la
retoucher à la main (`sed`, `nano`, `jq`) casse facilement le mode, le
propriétaire ou le JSON, et le helper refuse alors *toutes* les demandes sans
dire pourquoi. Deux états seulement sont légitimes :

- **repos** (`enabled: false`) : personne ne peut provisionner. C'est l'état
  attendu en démonstration et en rendu, et celui qu'exige la suite sûre
  (`test-provisioning-safe.py`, contrôle « provisioning must remain disabled »).
- **canari** (`enabled: true`) : uniquement sur une VM jetable, avec
  `test_mode: true` et `test_database_name: "sae_prov_test"`, pour la durée d'un
  canari réel. La suite sûre accepte cet état seulement si on lui dit
  explicitement (`SAE_LAB_ALLOW_ENABLED_POLICY=1`, ce que fait
  `test-provisioning-all.py --live`) : sans cela elle refuse, parce qu'une de ses
  charges valides provisionnerait pour de vrai.

L'activation est le sens dangereux : elle exige donc
`SAE_POLICY_CONFIRM=I_CONFIRM_DISPOSABLE_LAB_HOST`. La désactivation, qui est le
sens sûr, n'exige rien.

Exemples :
    sudo python3 projet/tests-manuels/politique-provisionnement.py statut
    sudo python3 projet/tests-manuels/politique-provisionnement.py activer
    sudo python3 projet/tests-manuels/politique-provisionnement.py desactiver

    # essai hors hôte, sur une politique temporaire (mode non-root accepté)
    python3 projet/tests-manuels/politique-provisionnement.py --policy /tmp/p.json statut
"""
from __future__ import annotations

import argparse
import json
import os
import stat
import sys
from pathlib import Path

DEFAULT_POLICY = Path("/etc/sae/customer-provisioning.json")
CONFIRM_TOKEN = "I_CONFIRM_DISPOSABLE_LAB_HOST"
TEST_DATABASE = "sae_prov_test"
REFUSED = 2


class PolicyError(Exception):
    """Refus explicite : rien n'a été écrit."""


def read_policy(path: Path) -> dict[str, object]:
    try:
        raw = path.read_bytes()
    except FileNotFoundError:
        raise PolicyError(f"politique absente : {path}") from None
    except PermissionError:
        raise PolicyError(f"politique illisible (droits root ?) : {path}") from None
    try:
        data = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise PolicyError(f"politique illisible comme JSON : {path} ({error})") from None
    if not isinstance(data, dict) or not isinstance(data.get("enabled"), bool):
        raise PolicyError(f"politique sans booléen `enabled` : {path}")
    return data


def describe(path: Path, data: dict[str, object]) -> str:
    info = os.stat(path)
    return (f"{path} : enabled={str(data['enabled']).lower()} "
            f"test_mode={str(data.get('test_mode')).lower()} "
            f"base={data.get('test_database_name')!r} "
            f"mode={stat.S_IMODE(info.st_mode):04o} "
            f"propriétaire={info.st_uid}:{info.st_gid}")


def canary_ready(data: dict[str, object]) -> bool:
    return data.get("test_mode") is True and data.get("test_database_name") == TEST_DATABASE


def write_policy(path: Path, data: dict[str, object]) -> None:
    """Remplace la politique de façon atomique, en conservant `0600 root:root`."""
    temporary = path.with_name("." + path.name + ".new")
    payload = json.dumps(data, indent=2, ensure_ascii=False, sort_keys=True) + "\n"
    descriptor = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
            handle.write(payload)
            handle.flush()
            os.fsync(handle.fileno())
        os.chmod(temporary, 0o600)
        if os.geteuid() == 0:
            os.chown(temporary, 0, 0)
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def apply(path: Path, *, enabled: bool, assume_yes: bool) -> str:
    before = read_policy(path)
    if before["enabled"] is enabled:
        return f"inchangé : déjà enabled={str(enabled).lower()}\n{describe(path, before)}"

    changed = dict(before)
    changed["enabled"] = enabled
    if enabled:
        if not canary_ready(changed):
            raise PolicyError(
                "activation refusée : la politique n'est pas en mode test "
                f"(test_mode=true et base {TEST_DATABASE!r} requis)")
        if not assume_yes:
            raise PolicyError(
                "activation refusée : le provisioning réel s'ouvrirait. "
                f"Relance avec SAE_POLICY_CONFIRM={CONFIRM_TOKEN} sur une VM jetable.")

    write_policy(path, changed)
    after = read_policy(path)
    if after != changed:
        raise PolicyError(f"la politique relue ne correspond pas à l'écriture : {path}")
    return f"{'activé' if enabled else 'désactivé'}\n{describe(path, after)}"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("commande", choices=("statut", "activer", "desactiver"))
    parser.add_argument("--policy", type=Path, default=DEFAULT_POLICY,
                        help=f"politique à traiter (défaut : {DEFAULT_POLICY})")
    arguments = parser.parse_args(argv)

    temporary_policy = arguments.policy != DEFAULT_POLICY
    if os.geteuid() != 0 and not temporary_policy:
        print(f"REFUSÉ : {DEFAULT_POLICY} appartient à root ; relance avec sudo.",
              file=sys.stderr)
        return REFUSED
    if temporary_policy and arguments.commande != "statut":
        print(f"NOTE : écriture sur une politique hors {DEFAULT_POLICY} "
              "(usage d'essai, pas l'hôte de labo).", file=sys.stderr)

    assume_yes = os.environ.get("SAE_POLICY_CONFIRM") == CONFIRM_TOKEN
    try:
        if arguments.commande == "statut":
            print(describe(arguments.policy, read_policy(arguments.policy)))
            return 0
        print(apply(arguments.policy,
                    enabled=arguments.commande == "activer",
                    assume_yes=assume_yes))
        return 0
    except PolicyError as error:
        print(f"REFUSÉ : {error}", file=sys.stderr)
        return REFUSED


if __name__ == "__main__":
    raise SystemExit(main())
