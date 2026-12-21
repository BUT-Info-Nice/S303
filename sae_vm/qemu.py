from __future__ import annotations

import ipaddress
import json
from dataclasses import replace
import os
import shutil
import socket
import subprocess
import time
from datetime import datetime
from pathlib import Path

from .config import VMSettings
from .iso_builder import download_iso
from .runner import log, qemu_run, run
from .vm_shared import wait_for_ssh as wait_for_vm_ssh

SPECS = {"server": (2048, 2, 20480), "client": (3072, 2, 30720)}
MACS = {"server": ("52:54:00:56:00:01", "52:54:00:56:00:10"),
        "client": ("52:54:00:56:00:02", "52:54:00:56:00:11")}


def _resolve_binary(value: str) -> str:
    candidate = Path(value)
    if candidate.is_file() and os.access(candidate, os.X_OK):
        return str(candidate)
    resolved = shutil.which(value)
    if resolved:
        return resolved
    raise FileNotFoundError(f"QEMU executable introuvable : {value}")


def check_dependencies(settings: VMSettings) -> VMSettings:
    qemu = _resolve_binary(settings.qemu_bin)
    qemu_img = _resolve_binary(settings.qemu_img_bin)
    settings = replace(settings, qemu_bin=qemu, qemu_img_bin=qemu_img)
    qemu_run(settings, qemu, "--version")
    qemu_run(settings, qemu_img, "--version")
    if not 1024 <= settings.multicast_port <= 65535:
        raise ValueError("QEMU_LAN_PORT doit être compris entre 1024 et 65535.")
    address = ipaddress.ip_address(settings.multicast)
    if address.version != 4 or not address.is_multicast:
        raise ValueError("QEMU_LAN_MCAST doit être une adresse IPv4 multicast valide.")
    return settings


def _pid_path(settings: VMSettings, name: str) -> Path:
    return settings.qemu_vm_dir / name / "qemu.pid"


def qemu_pid(settings: VMSettings, name: str) -> int | None:
    pid_file = _pid_path(settings, name)
    try:
        pid = int(pid_file.read_text().strip())
    except (OSError, ValueError):
        return None
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return None
    except PermissionError:
        pass
    cmdline = Path(f"/proc/{pid}/cmdline")
    if not cmdline.is_file():
        raise RuntimeError(f"PID actif mais invérifiable ({pid}); fichier conservé : {pid_file}")
    args = cmdline.read_bytes().replace(b"\0", b" ").decode(errors="replace")
    disk = settings.qemu_vm_dir / name / f"{name}.qcow2"
    if str(disk) not in args or "qemu-system" not in args:
        raise RuntimeError(f"Le PID {pid} indiqué par {pid_file} appartient à un autre processus; données conservées.")
    return pid


def _preserve_stale_pid(settings: VMSettings, name: str) -> None:
    pid_file = _pid_path(settings, name)
    if qemu_pid(settings, name):
        raise RuntimeError(f"La VM QEMU {name} tourne déjà.")
    if not pid_file.exists() and not pid_file.is_symlink():
        return
    if pid_file.is_dir() and not pid_file.is_symlink():
        raise RuntimeError(f"Le chemin PID est un répertoire; conservé : {pid_file}")
    suffix = datetime.now().strftime("%Y%m%d%H%M%S")
    archived = pid_file.with_name(f"{pid_file.name}.stale.{suffix}.{os.getpid()}")
    pid_file.rename(archived)
    log(f"Ancien fichier PID conservé sous {archived}")


def _validate_port(label: str, value: int) -> None:
    if not 1024 <= value <= 65535:
        raise ValueError(f"{label} doit être compris entre 1024 et 65535.")


def _check_ports(settings: VMSettings, role: str, ssh_port: int) -> None:
    ports = [ssh_port]
    labels = [f"SSH {role}"]
    if role == "server":
        ports.extend((settings.http_port, settings.https_port))
        labels.extend(("HTTP QEMU", "HTTPS QEMU"))
    for port, label in zip(ports, labels):
        _validate_port(label, port)
        result = run(["ss", "-H", "-ltn", f"sport = :{port}"], check=False, capture=True) if shutil.which("ss") else None
        if result and result.stdout.strip():
            raise RuntimeError(f"Port TCP {port} ({label}) déjà utilisé.")
    if len(set(ports)) != len(ports):
        raise ValueError("Les ports SSH, HTTP et HTTPS QEMU doivent être différents.")


def _create_disk(settings: VMSettings, path: Path, size_mib: int) -> None:
    temporary = path.with_name(f"{path.name}.part.{os.getpid()}")
    if temporary.exists() or temporary.is_symlink():
        raise FileExistsError(f"Temporaire existant conservé : {temporary}")
    try:
        qemu_run(settings, settings.qemu_img_bin, "create", "-f", "qcow2", str(temporary), f"{size_mib}M")
        os.link(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def _launch(settings: VMSettings, role: str, name: str, ssh_port: int,
            disk: Path, seed_iso: Path | None) -> None:
    ram, cpus, _ = SPECS[role]
    run_dir = settings.qemu_vm_dir / name
    run_dir.mkdir(parents=True, exist_ok=True)
    display = settings.server_display if role == "server" else settings.client_display
    if role == "client" and display == "gtk" and not (os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY")):
        raise RuntimeError("Affichage GTK indisponible; définissez QEMU_CLIENT_DISPLAY=none.")
    wan_mac, lan_mac = MACS[role]
    user_network = (f"user,id=wan,hostname={name},hostfwd=tcp:127.0.0.1:{ssh_port}-:22")
    if role == "server":
        user_network += (f",hostfwd=tcp:127.0.0.1:{settings.http_port}-:80"
                         f",hostfwd=tcp:127.0.0.1:{settings.https_port}-:443")
    serial = run_dir / f"serial.{datetime.now().strftime('%Y%m%d%H%M%S')}.{os.getpid()}.log"
    if serial.exists() or serial.is_symlink():
        raise FileExistsError(f"Journal série existant conservé : {serial}")
    _preserve_stale_pid(settings, name)
    args = ["-name", name, "-machine", f"pc,accel={settings.qemu_accel}", "-m", str(ram),
            "-smp", str(cpus), "-rtc", "base=utc", "-drive", f"file={disk},format=qcow2,if=ide,index=0",
            "-netdev", user_network, "-device", f"e1000,netdev=wan,mac={wan_mac}",
            "-netdev", f"socket,id=lan,mcast={settings.multicast}:{settings.multicast_port}",
            "-device", f"e1000,netdev=lan,mac={lan_mac}", "-display", display, "-vga", "std",
            "-serial", f"file:{serial}", "-monitor", "none", "-pidfile", str(_pid_path(settings, name)),
            "-daemonize"]
    if seed_iso:
        args += ["-drive", f"file={seed_iso},format=raw,if=ide,index=2,media=cdrom,readonly=on",
                 "-boot", "order=c,once=d,menu=off"]
    else:
        args += ["-boot", "order=c,menu=off"]
    log(f"Démarrage QEMU {name} (accélération {settings.qemu_accel}, affichage {display})…")
    qemu_run(settings, settings.qemu_bin, *args)
    pid = qemu_pid(settings, name)
    if not pid:
        raise RuntimeError(f"QEMU ne tourne pas après lancement; disque conservé : {disk}")
    log(f"VM QEMU {name} démarrée (PID {pid}); SSH : ssh -p {ssh_port} sae@127.0.0.1")
    if role == "server":
        log(f"Web : http://127.0.0.1:{settings.http_port}/ et https://127.0.0.1:{settings.https_port}/")


def create_vm(settings: VMSettings, role: str, seed_builder) -> None:
    ssh_port = settings.ssh_port(role, "qemu")
    name = f"sae-{role}"
    run_dir = settings.qemu_vm_dir / name
    disk = run_dir / f"{name}.qcow2"
    if qemu_pid(settings, name):
        log(f"VM QEMU {name} déjà active; disque conservé.")
        if os.environ.get("SAE_VM_SSH_WAIT") == "1":
            wait_for_ssh(settings, name, ssh_port)
        return
    _check_ports(settings, role, ssh_port)
    run_dir.mkdir(parents=True, exist_ok=True)
    seed_iso = None
    if disk.exists() or disk.is_symlink():
        if disk.is_symlink() or not disk.is_file():
            raise RuntimeError(f"Disque QEMU non régulier conservé : {disk}")
        info = qemu_run(settings, settings.qemu_img_bin, "info", "--output=json", str(disk),
                        check=False, capture=True)
        if info.returncode:
            raise RuntimeError(f"Disque QEMU existant illisible, conservé : {disk}")
        if json.loads(info.stdout).get("format") != "qcow2":
            raise RuntimeError(f"Le disque existant n'est pas QCOW2, conservé : {disk}")
        log(f"Disque QEMU existant réutilisé : {disk}")
    else:
        if not shutil.which(settings.xorriso) and not Path(settings.xorriso).is_file():
            raise FileNotFoundError(f"xorriso introuvable : {settings.xorriso}")
        download_iso(settings)
        seed_iso = seed_builder(role, "qemu")
        _create_disk(settings, disk, SPECS[role][2])
    _launch(settings, role, name, ssh_port, disk, seed_iso)
    if os.environ.get("SAE_VM_SSH_WAIT") == "1":
        wait_for_ssh(settings, name, ssh_port)


def wait_for_ssh(settings: VMSettings, name: str, port: int) -> None:
    wait_for_vm_ssh(name, port, active=lambda: qemu_pid(settings, name) is not None,
                    backend="qemu", directory=settings.qemu_vm_dir / name)
