from __future__ import annotations

import os
import shutil
import subprocess
import time
from pathlib import Path

from .config import SCRIPT_DIR, VMSettings
from .runner import log, run


PRESEEDS = {"server": SCRIPT_DIR / "preseed-server.cfg", "client": SCRIPT_DIR / "preseed.cfg"}


def _tree_size(path: Path) -> int:
    return sum(item.stat().st_size for item in path.rglob("*") if item.is_file())


def _make_writable(path: Path) -> None:
    for root, dirs, files in os.walk(path):
        Path(root).chmod(Path(root).stat().st_mode | 0o700)
        for name in dirs + files:
            item = Path(root) / name
            try:
                item.chmod(item.stat().st_mode | (0o700 if item.is_dir() else 0o600))
            except OSError:
                pass


def _cert_is_valid(settings: VMSettings) -> bool:
    cert = settings.tls_ca_cert
    if not cert.is_file():
        return False
    run(["openssl", "x509", "-in", str(cert), "-noout"], check=True)
    run(["openssl", "x509", "-in", str(cert), "-noout", "-checkend", "0"], check=True)
    san = run(["openssl", "x509", "-in", str(cert), "-noout", "-ext", "subjectAltName"],
              capture=True).stdout
    if "DNS:dataminer.sae.fr" not in san:
        raise ValueError(f"Le certificat TLS ne couvre pas DNS:dataminer.sae.fr : {cert}")
    constraints = run(["openssl", "x509", "-in", str(cert), "-noout", "-ext", "basicConstraints"],
                      capture=True).stdout
    if "CA:TRUE" not in constraints:
        raise ValueError(f"Le certificat doit avoir Basic Constraints CA:TRUE : {cert}")
    return True


def iso_is_valid(settings: VMSettings, iso: Path) -> bool:
    if not iso.is_file():
        return False
    args = [settings.xorriso, "-return_with", "SORRY", "32", "-indev", str(iso),
            "-lsl", "/isolinux/isolinux.bin", "-lsl", "/isolinux/txt.cfg",
            "-lsl", "/boot/grub/efi.img", "-lsl", "/boot/grub/grub.cfg",
            "-report_el_torito", "plain"]
    return subprocess.run(args, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                          check=False).returncode == 0


def download_iso(settings: VMSettings) -> None:
    if iso_is_valid(settings, settings.iso):
        log(f"ISO déjà présente et valide : {settings.iso}")
        return
    settings.iso.parent.mkdir(parents=True, exist_ok=True)
    if settings.iso.is_file():
        archive = settings.iso.with_name(f"{settings.iso.name}.invalid.{time.strftime('%Y%m%d%H%M%S')}.{os.getpid()}")
        settings.iso.rename(archive)
        log(f"ISO invalide conservée sous {archive}")
    if not shutil.which("wget"):
        raise FileNotFoundError("wget introuvable pour télécharger l'ISO.")
    temporary = settings.iso.with_name(f"{settings.iso.name}.part.{os.getpid()}")
    if temporary.exists() or temporary.is_symlink():
        raise FileExistsError(f"Le temporaire existe et sera conservé : {temporary}")
    try:
        run(["wget", "--show-progress", "-O", str(temporary), settings.iso_url])
        if not iso_is_valid(settings, temporary):
            raise ValueError("L'ISO téléchargée est invalide ou incomplète.")
        os.link(temporary, settings.iso)
    finally:
        temporary.unlink(missing_ok=True)


def _needs_rebuild(settings: VMSettings, role: str, backend: str, preseed: Path, output: Path) -> bool:
    if not iso_is_valid(settings, output):
        return True
    dependencies = [preseed, settings.iso, SCRIPT_DIR / "install-vm.sh"]
    if role == "server" and os.environ.get("SAE_VM_MINIMAL_SERVER") != "1":
        dependencies += [Path(os.environ.get("SETUP_SERVER", SCRIPT_DIR / "setup-server.sh")),
                         Path(os.environ.get("DB_SCHEMA", SCRIPT_DIR / "../../projet/back/config/database.sql")),
                         SCRIPT_DIR / "../../sae_provision/__init__.py"]
        dependencies += list((SCRIPT_DIR / "../../sae_provision/setup_server").glob("*.py"))
    if backend == "qemu" and role == "client":
        dependencies.append(Path(os.environ.get("SETUP_CLIENT_QEMU", SCRIPT_DIR / "setup-client-qemu.sh")))
    if role == "client" and settings.tls_ca_cert.is_file():
        dependencies.append(settings.tls_ca_cert)
    return any(path.is_file() and path.stat().st_mtime > output.stat().st_mtime for path in dependencies)
