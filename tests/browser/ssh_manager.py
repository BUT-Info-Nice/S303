#!/usr/bin/env python3
"""Small profile-based SSH/SCP helper; secrets remain in SSH/OS prompts, never config."""
from __future__ import annotations

import argparse
import json
import os
import re
import shlex
import subprocess
import sys
from pathlib import Path
from typing import Any

CONFIG_PATH = Path(
    os.getenv("SAE_SSH_CONFIG", "~/.config/s303/ssh_profiles.json")
).expanduser()
PROFILE_NAME = re.compile(r"^[A-Za-z0-9_.-]+$")


def load_profiles(config_path: Path = CONFIG_PATH) -> dict[str, dict[str, Any]]:
    if not config_path.exists():
        return {}
    try:
        data = json.loads(config_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise ValueError(f"Impossible de lire {config_path}: {error}") from error
    profiles = data.get("profiles") if isinstance(data, dict) else None
    if not isinstance(profiles, dict):
        raise ValueError(f"Format de profils invalide dans {config_path}.")
    return profiles


def save_profiles(profiles: dict[str, dict[str, Any]], config_path: Path = CONFIG_PATH) -> None:
    config_path.parent.mkdir(parents=True, exist_ok=True)
    temporary = config_path.with_suffix(config_path.suffix + ".tmp")
    temporary.write_text(
        json.dumps({"profiles": profiles}, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    temporary.chmod(0o600)
    temporary.replace(config_path)
    config_path.chmod(0o600)


def transfer_files(
    profile_name: str,
    local_files: list[str | Path],
    config_path: Path = CONFIG_PATH,
) -> None:
    profiles = load_profiles(config_path)
    profile = profiles.get(profile_name)
    if not profile:
        available = ", ".join(sorted(profiles)) or "aucun"
        raise ValueError(f"Profil SSH inconnu : {profile_name}. Profils disponibles : {available}.")

    sources = [Path(path).expanduser().resolve() for path in local_files]
    if not sources:
        raise ValueError("Aucun fichier fourni pour le transfert SSH.")
    for source in sources:
        if not source.is_file():
            raise ValueError(f"Fichier local introuvable : {source}")

    host = str(profile.get("host", ""))
    username = str(profile.get("user", ""))
    port = int(profile.get("port", 22))
    remote_dir = str(profile.get("remote_dir", ""))
    if not host or any(char in host for char in " /\\\t\n"):
        raise ValueError(f"Hôte invalide dans le profil {profile_name}.")
    if not username or any(char in username for char in " @:/\\\t\n"):
        raise ValueError(f"Utilisateur invalide dans le profil {profile_name}.")
    if not 1 <= port <= 65535:
        raise ValueError(f"Port invalide dans le profil {profile_name}.")
    if not remote_dir.startswith("/") or any(char in remote_dir for char in "\n\r\x00"):
        raise ValueError(f"Le répertoire distant du profil {profile_name} doit être absolu.")

    destination = f"{username}@{host}:{shlex.quote(remote_dir.rstrip('/') + '/')}"
    command = ["scp", "-P", str(port)]
    identity_file = profile.get("identity_file")
    if identity_file:
        key_path = Path(str(identity_file)).expanduser()
        if not key_path.is_file():
            raise ValueError(f"Clé SSH introuvable : {key_path}")
        command.extend(["-i", str(key_path)])
    command.extend([str(source) for source in sources])
    command.append(destination)
    subprocess.run(command, check=True)


def transfer_file(
    profile_name: str,
    local_file: str | Path,
    config_path: Path = CONFIG_PATH,
) -> None:
    transfer_files(profile_name, [local_file], config_path)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--config",
        type=Path,
        default=CONFIG_PATH,
        help=f"Fichier JSON des profils (défaut : {CONFIG_PATH}).",
    )
    commands = parser.add_subparsers(dest="action", required=True)

    add = commands.add_parser("add", help="Créer ou remplacer un profil SSH.")
    add.add_argument("name")
    add.add_argument("--host", required=True)
    add.add_argument("--user", required=True)
    add.add_argument("--port", type=int, default=22)
    add.add_argument("--remote-dir", default="/home/jojokes")
    add.add_argument("--identity-file", help="Clé privée facultative; sinon agent/mot de passe SSH.")

    commands.add_parser("list", help="Afficher les profils configurés.")
    remove = commands.add_parser("remove", help="Supprimer un profil.")
    remove.add_argument("name")

    copy = commands.add_parser("copy", help="Envoyer un fichier via un profil.")
    copy.add_argument("profile")
    copy.add_argument("file", type=Path)

    args = parser.parse_args()
    try:
        profiles = load_profiles(args.config)
        if args.action == "list":
            if not profiles:
                print(f"Aucun profil SSH configuré ({args.config}).")
            for name, profile in sorted(profiles.items()):
                print(
                    f"{name}: {profile.get('user')}@{profile.get('host')}:"
                    f"{profile.get('port', 22)} → {profile.get('remote_dir')}"
                )
        elif args.action == "add":
            if not PROFILE_NAME.fullmatch(args.name):
                parser.error("Nom de profil invalide; utiliser lettres, chiffres, _, . ou -.")
            if not 1 <= args.port <= 65535:
                parser.error("Le port doit être compris entre 1 et 65535.")
            if not args.remote_dir.startswith("/"):
                parser.error("--remote-dir doit être un chemin absolu.")
            profile = {
                "host": args.host,
                "user": args.user,
                "port": args.port,
                "remote_dir": args.remote_dir,
            }
            if args.identity_file:
                profile["identity_file"] = str(Path(args.identity_file).expanduser())
            profiles[args.name] = profile
            save_profiles(profiles, args.config)
            print(f"Profil SSH « {args.name} » enregistré dans {args.config}.")
        elif args.action == "remove":
            if args.name not in profiles:
                raise ValueError(f"Profil SSH inconnu : {args.name}.")
            del profiles[args.name]
            save_profiles(profiles, args.config)
            print(f"Profil SSH « {args.name} » supprimé.")
        elif args.action == "copy":
            transfer_file(args.profile, args.file, args.config)
            print(f"Transfert terminé avec le profil « {args.profile} ».")
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        print(f"Erreur SSH : {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
