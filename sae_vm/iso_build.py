from __future__ import annotations

import os
import shutil
from pathlib import Path

from .config import SCRIPT_DIR, VMSettings
from .iso_builder import PRESEEDS, _make_writable, _needs_rebuild, _tree_size, iso_is_valid
from .preseed import append_late_command, configure_boot_files
from .runner import log, run


def _preseed(role: str) -> Path:
    if os.environ.get("PRESEED"):
        return Path(os.environ["PRESEED"])
    env_key = "PRESEED_SERVER" if role == "server" else "PRESEED_CLIENT"
    return Path(os.environ.get(env_key, PRESEEDS[role]))


def build_seed_iso(settings: VMSettings, role: str, backend: str = "virtualbox") -> Path:
    preseed = _preseed(role)
    minimal_server = role == "server" and os.environ.get("SAE_VM_MINIMAL_SERVER") == "1"
    if not preseed.is_file():
        raise FileNotFoundError(f"Preseed introuvable pour {role} : {preseed}")
    suffix = "-qemu" if backend == "qemu" else ""
    output = settings.build_dir / f"debian-12-preseed-{role}{suffix}.iso"
    work = settings.build_dir / f"iso_{role}{'_qemu' if backend == 'qemu' else ''}"
    if not _needs_rebuild(settings, role, backend, preseed, output):
        log(f"ISO préseedée à jour : {output}")
        return output

    setup_server = Path(os.environ.get("SETUP_SERVER", SCRIPT_DIR / "setup-server.sh"))
    schema = Path(os.environ.get("DB_SCHEMA", SCRIPT_DIR / "../../projet/back/config/database.sql"))
    setup_client = Path(os.environ.get("SETUP_CLIENT_QEMU", SCRIPT_DIR / "setup-client-qemu.sh"))
    setup_python = SCRIPT_DIR / "../../sae_provision/setup_server"
    provision_init = SCRIPT_DIR / "../../sae_provision/__init__.py"
    if role == "server" and not minimal_server:
        for required in (setup_server, schema, provision_init):
            if not required.is_file():
                raise FileNotFoundError(f"Fichier requis pour setup serveur absent : {required}")
        if not setup_python.is_dir():
            raise FileNotFoundError(f"Modules Python setup-server absents : {setup_python}")

    settings.build_dir.mkdir(parents=True, exist_ok=True)
    if work.exists():
        _make_writable(work)
        shutil.rmtree(work)
    run([settings.xorriso, "-return_with", "SORRY", "32", "-indev", str(settings.iso),
         "-osirrox", "on", "-extract", "/", str(work)])
    required_iso_files = ("isolinux/isolinux.bin", "isolinux/txt.cfg", "boot/grub/efi.img", "boot/grub/grub.cfg")
    missing = [name for name in required_iso_files if not (work / name).is_file()]
    if missing:
        raise ValueError("ISO source incomplète : " + ", ".join(missing))
    _make_writable(work)
    shutil.copyfile(preseed, work / "preseed.cfg")
    (work / "preseed.cfg").chmod(0o644)

    if role == "server" and not minimal_server:
        shutil.copyfile(setup_server, work / "setup-server.sh")
        shutil.copyfile(schema, work / "database.sql")
        (work / "setup-server.sh").chmod(0o755)
        (work / "database.sql").chmod(0o644)
        init_file = work / "sae_provision/__init__.py"
        init_file.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(provision_init, init_file)
        target_package = init_file.parent / "setup_server"
        target_package.mkdir(parents=True, exist_ok=True)
        for module in setup_python.glob("*.py"):
            shutil.copyfile(module, target_package / module.name)
            (target_package / module.name).chmod(0o644)
        if backend == "qemu":
            append_late_command(work / "preseed.cfg", "in-target bash -c 'if command -v ufw >/dev/null 2>&1; then "
                                "ufw allow from 10.0.2.0/24 to any port 80 proto tcp; "
                                "ufw allow from 10.0.2.0/24 to any port 443 proto tcp; fi' || true")
    elif role == "client" and backend == "qemu":
        if not setup_client.is_file():
            raise FileNotFoundError(f"Script client QEMU introuvable : {setup_client}")
        shutil.copyfile(setup_client, work / "setup-client-qemu.sh")
        (work / "setup-client-qemu.sh").chmod(0o755)
        append_late_command(work / "preseed.cfg", "cp /cdrom/setup-client-qemu.sh /target/tmp/setup-client-qemu.sh; "
                            "in-target chmod 0700 /tmp/setup-client-qemu.sh; "
                            "in-target /tmp/setup-client-qemu.sh; in-target rm -f /tmp/setup-client-qemu.sh")

    if role == "client" and settings.tls_ca_cert.is_file():
        _validate_certificate(settings)
        shutil.copyfile(settings.tls_ca_cert, work / "dataminer.sae.fr.crt")
        append_late_command(work / "preseed.cfg", "cp /cdrom/dataminer.sae.fr.crt /target/tmp/dataminer.sae.fr.crt; "
                            "in-target install -m 0644 /tmp/dataminer.sae.fr.crt "
                            "/usr/local/share/ca-certificates/dataminer.sae.fr.crt; "
                            "in-target update-ca-certificates; in-target rm -f /tmp/dataminer.sae.fr.crt")
    configure_boot_files(work, role)
    _write_iso(settings, work, output)
    return output


def _validate_certificate(settings: VMSettings) -> None:
    from .iso_builder import _cert_is_valid
    _cert_is_valid(settings)


def _write_iso(settings: VMSettings, work: Path, output: Path) -> None:
    if settings.iso_mbr is None:
        raise FileNotFoundError("isohdpfx.bin introuvable : installez isolinux/syslinux ou fournissez ISOHDPFX_BIN.")
    available = shutil.disk_usage(settings.build_dir).free // 1024
    required = _tree_size(work) // 1024 + 128 * 1024
    if available < required:
        raise OSError(f"Espace disque insuffisant dans {settings.build_dir}: "
                      f"{available // 1024} Mio libres, {required // 1024} Mio requis.")
    temporary = output.with_name(f"{output.name}.part.{os.getpid()}")
    if temporary.exists() or temporary.is_symlink():
        raise FileExistsError(f"Le temporaire existe déjà : {temporary}")
    command = [settings.xorriso, "-as", "mkisofs", "-o", str(temporary),
               "-isohybrid-mbr", str(settings.iso_mbr), "-c", "isolinux/boot.cat",
               "-b", "isolinux/isolinux.bin", "-no-emul-boot", "-boot-load-size", "4",
               "-boot-info-table", "-eltorito-alt-boot", "-e", "boot/grub/efi.img",
               "-no-emul-boot", "-isohybrid-gpt-basdat", str(work)]
    try:
        run(command)
        if not iso_is_valid(settings, temporary):
            raise ValueError("L'ISO préseedée générée est invalide.")
        os.replace(temporary, output)
    finally:
        temporary.unlink(missing_ok=True)
        if work.exists():
            _make_writable(work)
            shutil.rmtree(work)
