from __future__ import annotations

import os
import shutil
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT_DIR = ROOT / "cahier-des-charges/scripts"


@dataclass(frozen=True)
class VMSettings:
    iso: Path
    iso_url: str
    build_dir: Path
    vm_dir: Path
    qemu_vm_dir: Path
    qemu_prefix: Path
    qemu_bin: str
    qemu_img_bin: str
    micromamba: str
    micromamba_prefix: Path
    qemu_accel: str
    server_display: str
    client_display: str
    multicast: str
    multicast_port: int
    http_port: int
    https_port: int
    tools_dir: Path
    xorriso: str
    iso_mbr: Path | None
    tls_ca_cert: Path
    hostonly_name: str = "vboxnet0"
    hostonly_ip: str = "192.168.56.1"
    xorriso_acquire_timeout: int = 120
    xorriso_lock_timeout: int = 120
    xorriso_check_media: int = 0
    micromamba_lock_timeout: int = 120
    multicast_interface: str = "0.0.0.0"

    @classmethod
    def from_env(cls) -> "VMSettings":
        home = Path.home()
        tools = Path(os.environ.get("SAE_VM_TOOLS", home / ".local/share/sae-vm-tools/root"))
        qemu_prefix = Path(os.environ.get("QEMU_PREFIX", home / ".local/qemu"))
        xorriso = os.environ.get("XORRISO_BIN", str(tools / "usr/bin/xorriso")
                                 if (tools / "usr/bin/xorriso").is_file() else "xorriso")
        for variable in ("PRESEED", "PRESEED_SERVER", "PRESEED_CLIENT", "SETUP_SERVER",
                         "SETUP_CLIENT_QEMU", "DB_SCHEMA"):
            if os.environ.get(variable):
                os.environ[variable] = str(Path(os.environ[variable]).expanduser().resolve())
        if xorriso.startswith(str(tools) + "/"):
            library_dir = tools / "usr/lib/x86_64-linux-gnu"
            library_path = str(library_dir) + ":" + str(tools / "usr/lib")
            if os.environ.get("LD_LIBRARY_PATH"):
                library_path += ":" + os.environ["LD_LIBRARY_PATH"]
            os.environ["LD_LIBRARY_PATH"] = library_path
        mbr_value = os.environ.get("ISOHDPFX_BIN")
        if mbr_value:
            mbr = Path(mbr_value)
        elif (tools / "usr/lib/ISOLINUX/isohdpfx.bin").is_file():
            mbr = tools / "usr/lib/ISOLINUX/isohdpfx.bin"
        else:
            mbr = next((p for p in (Path("/usr/lib/ISOLINUX/isohdpfx.bin"),
                                    Path("/usr/lib/syslinux/mbr/isohdpfx.bin")) if p.is_file()), None)
        return cls(
            iso=Path(os.environ.get("ISO", SCRIPT_DIR / "debian-12-netinst-amd64.iso")),
            iso_url=os.environ.get("ISO_URL", "https://cdimage.debian.org/cdimage/archive/12.15.0/amd64/iso-cd/debian-12.15.0-amd64-netinst.iso"),
            build_dir=Path(os.environ.get("BUILD_DIR", SCRIPT_DIR / "build")),
            vm_dir=Path(os.environ.get("VM_DIR", SCRIPT_DIR / "vms")),
            qemu_vm_dir=Path(os.environ.get("QEMU_VM_DIR", SCRIPT_DIR / "vms/qemu")),
            qemu_prefix=qemu_prefix,
            qemu_bin=os.environ.get("QEMU_BIN", str(qemu_prefix / "bin/qemu-system-x86_64")),
            qemu_img_bin=os.environ.get("QEMU_IMG_BIN", str(qemu_prefix / "bin/qemu-img")),
            micromamba=os.environ.get("MICROMAMBA_BIN", shutil.which("micromamba") or str(home / ".local/bin/micromamba")),
            micromamba_prefix=Path(os.environ.get("QEMU_ENV_PREFIX", home / ".local/share/mamba/envs/qemu-build")),
            qemu_accel=os.environ.get("QEMU_ACCEL", "tcg"),
            server_display=os.environ.get("QEMU_SERVER_DISPLAY", "none"),
            client_display=os.environ.get("QEMU_CLIENT_DISPLAY", "gtk"),
            multicast=os.environ.get("QEMU_LAN_MCAST", "239.192.56.10"),
            multicast_port=int(os.environ.get("QEMU_LAN_PORT", "12345")),
            http_port=int(os.environ.get("SAE_QEMU_HTTP_PORT", "8080")),
            https_port=int(os.environ.get("SAE_QEMU_HTTPS_PORT", "8443")),
            tools_dir=tools, xorriso=xorriso, iso_mbr=Path(mbr_value) if mbr_value else mbr,
            tls_ca_cert=Path(os.environ.get("SAE_TLS_CA_CERT", SCRIPT_DIR / "dataminer.sae.fr.crt")),
        )

    def ssh_port(self, role: str, backend: str) -> int:
        if backend == "qemu":
            default = "3222" if role == "server" else "3232"
            return int(os.environ.get(f"SAE_{role.upper()}_PORT", default))
        default = "2222" if role == "server" else "2232"
        return int(os.environ.get(f"SAE_{role.upper()}_PORT", default))
