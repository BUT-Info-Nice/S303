from __future__ import annotations

import os
import re
import shutil
from pathlib import Path

from .config import VMSettings
from .runner import VMCommandError, log, run
from .vm_shared import wait_for_ssh

SPECS = {"server": (2048, 2, 20480), "client": (3072, 2, 30720)}


def check_dependencies(settings: VMSettings) -> None:
    if not shutil.which("VBoxManage"):
        raise FileNotFoundError("VBoxManage introuvable (installez VirtualBox).")
    if not shutil.which(settings.xorriso) and not Path(settings.xorriso).is_file():
        raise FileNotFoundError(f"xorriso introuvable : {settings.xorriso}")
    run([settings.xorriso, "-version"], capture=True)


CREATED_PATTERN = re.compile(r"Interface '([^']+)' was successfully created")


def hostonly_block(output: str, name: str) -> str:
    """Bloc de `list hostonlyifs` décrivant `name` (chaîne vide s'il est absent).

    Chercher le nom dans toute la sortie confondrait une interface existante avec
    une simple mention, et empêcherait de vérifier son adresse.
    """
    for block in re.split(r"\n\s*\n", output):
        if re.search(rf"^Name:\s+{re.escape(name)}\s*$", block, re.M):
            return block
    return ""


def setup_host_network(settings: VMSettings) -> None:
    """Garantit que le réseau host-only existe, porte l'adresse attendue, et le dit.

    `hostonlyif create` peut échouer sans bruit (module `vboxnetadp` déchargé) ou
    rendre un autre nom que celui attendu si le nom est déjà pris. Les VM du
    dépôt sont câblées sur `vboxnet0` : mieux vaut une erreur explicite qu'un
    démarrage refusé plus tard par la fenêtre « interfaces réseau introuvables ».
    """
    result = run(["VBoxManage", "list", "hostonlyifs"], capture=True)
    existing = hostonly_block(result.stdout, settings.hostonly_name)
    if existing:
        if re.search(rf"^IPAddress:\s+{re.escape(settings.hostonly_ip)}\s*$", existing, re.M):
            return
        log(f"Adresse du réseau {settings.hostonly_name} : {settings.hostonly_ip}")
        run(["VBoxManage", "hostonlyif", "ipconfig", settings.hostonly_name,
             "--ip", settings.hostonly_ip, "--netmask", "255.255.255.0"])
        return

    log(f"Création du réseau host-only {settings.hostonly_name} ({settings.hostonly_ip})")
    created = run(["VBoxManage", "hostonlyif", "create"], check=False, capture=True)
    match = CREATED_PATTERN.search(created.stdout or "")
    if not match:
        detail = " ".join(((created.stderr or "") + (created.stdout or "")).split())[:200]
        raise VMCommandError(
            "VirtualBox n'a pas créé de réseau host-only"
            + (f" : {detail}" if detail else "")
            + " — le module vboxnetadp est-il chargé ? (sudo modprobe vboxnetadp)"
        )
    name = match.group(1)
    if name != settings.hostonly_name:
        raise VMCommandError(
            f"VirtualBox a créé « {name} » alors que les VM attendent "
            f"« {settings.hostonly_name} ». Libérer le nom puis relancer : "
            f"VBoxManage hostonlyif remove {name}"
        )
    run(["VBoxManage", "hostonlyif", "ipconfig", name,
         "--ip", settings.hostonly_ip, "--netmask", "255.255.255.0"])
    if not hostonly_block(run(["VBoxManage", "list", "hostonlyifs"], capture=True).stdout, name):
        raise VMCommandError(f"Le réseau host-only {name} reste introuvable après sa création.")


def vm_state(name: str) -> str:
    result = run(["VBoxManage", "showvminfo", name, "--machinereadable"],
                 check=False, capture=True)
    match = re.search(r'^VMState="([^"]+)"', result.stdout, re.M)
    return match.group(1) if match else ""


def _wait_ssh(settings: VMSettings, name: str, port: int) -> None:
    wait_for_ssh(name, port, active=lambda: vm_state(name) == "running",
                 backend="virtualbox", directory=settings.vm_dir / name)


def _start(settings: VMSettings, name: str, port: int) -> None:
    marker = settings.vm_dir / name / ".sae-vm-started"
    marker.parent.mkdir(parents=True, exist_ok=True)
    if vm_state(name) == "running":
        marker.touch()
        log(f"VM {name} déjà en cours d'exécution.")
    else:
        log(f"Démarrage headless de {name} — installation preseed en cours.")
        run(["VBoxManage", "startvm", name, "--type", "headless"])
        marker.touch()
    log(f"SSH : ssh -p {port} sae@127.0.0.1 (mot de passe initial sae2026)")


def create_vm(settings: VMSettings, role: str, seed_builder) -> None:
    prefix = os.environ.get("SAE_VM_NAME_PREFIX", "")
    if not re.fullmatch(r"[A-Za-z0-9_-]*", prefix):
        raise ValueError("SAE_VM_NAME_PREFIX ne doit contenir que lettres, chiffres, tirets et underscores.")
    name = f"{prefix}sae-{role}"
    port = settings.ssh_port(role, "virtualbox")
    seed = seed_builder(role, "virtualbox")
    vms = run(["VBoxManage", "list", "vms"], capture=True).stdout
    if f'"{name}"' in vms:
        marker = settings.vm_dir / name / ".sae-vm-started"
        if marker.exists() and not os.environ.get("SAE_VM_SSH_WAIT") == "1":
            log(f"VM {name} déjà créée et démarrée — ignorée.")
            return
        if not marker.exists():
            log(f"VM {name} présente, reprise sans la recréer.")
            _start(settings, name, port)
        if os.environ.get("SAE_VM_SSH_WAIT") == "1":
            _wait_ssh(settings, name, port)
        return

    ram, cpus, disk_size = SPECS[role]
    if role == "server" and os.environ.get("SAE_VM_MINIMAL_SERVER") == "1":
        disk_size = 12288
    log(f"Création de la VM {name} ({ram} Mio RAM, {cpus} vCPU, {disk_size} Mio disque)")
    run(["VBoxManage", "createvm", "--name", name, "--ostype", "Debian_64",
         "--register", "--basefolder", str(settings.vm_dir)])
    run(["VBoxManage", "modifyvm", name, "--memory", str(ram), "--cpus", str(cpus),
         "--vram", "16", "--graphicscontroller", "vboxvga", "--firmware", "bios",
         "--boot1", "dvd", "--boot2", "disk", "--boot3", "none", "--nic1", "nat",
         "--nic2", "hostonly", "--hostonlyadapter2", settings.hostonly_name,
         "--audio-driver", "none", "--usb", "off"])
    run(["VBoxManage", "modifyvm", name, "--natpf1", f"ssh-{role},tcp,127.0.0.1,{port},,22"])
    vm_folder = settings.vm_dir / name
    vm_folder.mkdir(parents=True, exist_ok=True)
    disk = vm_folder / f"{name}.vdi"
    run(["VBoxManage", "createhd", "--filename", str(disk), "--size", str(disk_size), "--format", "VDI"])
    run(["VBoxManage", "storagectl", name, "--name", "SATA", "--add", "sata", "--controller", "IntelAhci"])
    run(["VBoxManage", "storageattach", name, "--storagectl", "SATA", "--port", "0",
         "--device", "0", "--type", "hdd", "--medium", str(disk)])
    run(["VBoxManage", "storagectl", name, "--name", "IDE", "--add", "ide"])
    run(["VBoxManage", "storageattach", name, "--storagectl", "IDE", "--port", "0",
         "--device", "0", "--type", "dvddrive", "--medium", str(seed)])
    _start(settings, name, port)
    if os.environ.get("SAE_VM_SSH_WAIT") == "1":
        _wait_ssh(settings, name, port)
