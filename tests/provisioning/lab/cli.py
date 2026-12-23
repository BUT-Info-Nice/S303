"""Safe wrapper for a dedicated, headless VirtualBox/QEMU acceptance VM."""
from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
STATE = ROOT / "tests" / "provisioning" / ".lab-state" / "minimal"
MARKER = STATE / ".sae-provisioning-lab"
VM_NAME = "sae-prov-lab-min-sae-server"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="VM jetable de recette du provisioning SAE")
    parser.add_argument("--backend", choices=("virtualbox", "qemu"), default="virtualbox",
                        help="Hyperviseur (défaut : VirtualBox)")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("doctor", help="Vérifier les prérequis sans modifier l'hôte")
    commands.add_parser("plan", help="Afficher le plan sans créer de VM")
    create = commands.add_parser("create", help="Créer la VM jetable dédiée")
    create.add_argument("--confirm", action="store_true", help="Confirmer la création de la VM/disques")
    create.add_argument("--allow-nat", action="store_true", help="Accepter explicitement l'accès sortant NAT")
    destroy = commands.add_parser("destroy", help="Arrêter puis supprimer uniquement la VM du labo")
    destroy.add_argument("--confirm", action="store_true", help="Confirmer la suppression de la VM du labo")
    return parser


def _environment(backend: str) -> dict[str, str]:
    env = dict(os.environ)
    env.update({
        "VM_DIR": str(STATE / "virtualbox"),
        "QEMU_VM_DIR": str(STATE / "qemu"),
        "BUILD_DIR": str(STATE / "build"),
        "SAE_VM_NAME_PREFIX": "sae-prov-lab-min-",
        "SAE_VM_MINIMAL_SERVER": "1",
        "PRESEED_SERVER": str(ROOT / "tests/provisioning/lab/preseed-minimal.cfg"),
        "SAE_SERVER_PORT": "35222",
        "SAE_QEMU_HTTP_PORT": "38080",
        "SAE_QEMU_HTTPS_PORT": "38443",
        "QEMU_LAN_PORT": "35432",
        "QEMU_SERVER_DISPLAY": "none",
        "SAE_VM_SSH_WAIT": "1",
    })
    return env


def _available(backend: str) -> bool:
    if backend == "virtualbox":
        return bool(shutil.which("VBoxManage") and shutil.which("xorriso"))
    env = _environment(backend)
    qemu = env.get("QEMU_BIN", str(Path.home() / ".local/qemu/bin/qemu-system-x86_64"))
    qemu_img = env.get("QEMU_IMG_BIN", str(Path.home() / ".local/qemu/bin/qemu-img"))
    return bool(shutil.which(qemu) or Path(qemu).is_file()) and bool(
        shutil.which(qemu_img) or Path(qemu_img).is_file()
    )


def _plan(backend: str) -> None:
    print(f"Plan: VM {VM_NAME} via {backend}, headless, état dédié sous tests/provisioning/.lab-state/")
    print("Profil allégé : Debian 12 netinst, SSH + sudo + curl + Python; sans Apache, SGBD, mail ni setup SAE.")
    print("Ressources : 2 vCPU, 2 Gio RAM, disque 12 Gio; aucune interface graphique.")
    print("Ports hôte sur loopback : SSH 35222 (HTTP/HTTPS QEMU également si backend QEMU).")
    print("Le réseau d'installation utilise NAT (accès sortant); --allow-nat le confirme explicitement.")
    print("Aucun affichage graphique invité n'est activé.")
    print("Par défaut, l'application simule les ressources; le mode système reste désactivé et la recette E2E réelle n'est pas validée.")


def _doctor(backend: str) -> int:
    checks = {
        "Hyperviseur et xorriso": _available(backend),
        "Python >= 3.10": sys.version_info >= (3, 10),
        "sae_vm package": (ROOT / "sae_vm" / "__main__.py").is_file(),
    }
    for name, ok in checks.items():
        print(f"{'OK' if ok else 'MANQUANT'}: {name}")
    print("Réseau: NAT sortant activé par le profil d'installation.")
    return 0 if all(checks.values()) else 1


def _create(args: argparse.Namespace) -> int:
    if not args.confirm:
        raise ValueError("Création refusée : ajouter --confirm après examen de `plan`.")
    if not args.allow_nat:
        raise ValueError("Création bloquée : le réseau NAT autorise une sortie; confirmer avec --allow-nat.")
    if MARKER.exists() and MARKER.read_text(encoding="utf-8").strip() != "sae-provisioning-lab-v1":
        raise RuntimeError(f"Marqueur inconnu, état conservé : {MARKER}")
    STATE.mkdir(parents=True, exist_ok=True)
    MARKER.write_text("sae-provisioning-lab-v1\n", encoding="utf-8")
    command = [sys.executable, "-m", "sae_vm", "install", "--backend", args.backend,
               "--role", "server", "--wait-ssh"]
    return subprocess.run(command, cwd=ROOT, env=_environment(args.backend), check=False).returncode


def _destroy(args: argparse.Namespace, backend: str) -> int:
    if not args.confirm:
        raise ValueError("Suppression refusée : ajouter --confirm.")
    if not MARKER.is_file() or MARKER.read_text(encoding="utf-8").strip() != "sae-provisioning-lab-v1":
        raise ValueError("Aucun marqueur valide de ce labo; aucun fichier supprimé.")
    resolved = STATE.resolve(strict=True)
    expected = (ROOT / "tests" / "provisioning" / ".lab-state" / "minimal").resolve()
    if resolved != expected or resolved in {ROOT, Path.home()}:
        raise RuntimeError(f"Chemin d'état inattendu, conservation des données : {resolved}")
    if backend == "virtualbox":
        vm_dir = STATE / "virtualbox" / VM_NAME
        if not shutil.which("VBoxManage"):
            if vm_dir.exists():
                raise FileNotFoundError("VBoxManage introuvable et dossier VM présent; état conservé.")
        else:
            info = subprocess.run(["VBoxManage", "showvminfo", VM_NAME, "--machinereadable"],
                                  capture_output=True, text=True, check=False)
            if info.returncode == 0:
                subprocess.run(["VBoxManage", "controlvm", VM_NAME, "poweroff"], check=False,
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                subprocess.run(["VBoxManage", "unregistervm", VM_NAME, "--delete"], check=True)
    else:
        pid_file = STATE / "qemu" / "sae-server" / "qemu.pid"
        if pid_file.exists():
            try:
                pid = int(pid_file.read_text(encoding="utf-8").strip())
                os.kill(pid, 15)
            except (ValueError, ProcessLookupError):
                pass
            except PermissionError as exc:
                raise RuntimeError("Impossible d'arrêter le processus QEMU du labo; état conservé") from exc
    shutil.rmtree(STATE)
    print("VM et état du labo supprimés; aucun autre chemin n'a été ciblé.")
    return 0


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.command == "plan":
            _plan(args.backend)
            return 0
        if args.command == "doctor":
            return _doctor(args.backend)
        if args.command == "create":
            return _create(args)
        return _destroy(args, args.backend)
    except (OSError, RuntimeError, ValueError) as exc:
        print(f"Erreur : {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
