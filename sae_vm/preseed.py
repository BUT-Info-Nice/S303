from __future__ import annotations

import re
from pathlib import Path


def inject_boot_args(path: Path, directive: str, args: str) -> None:
    lines = path.read_text(errors="replace").splitlines()
    updated = []
    pattern = re.compile(directive)
    for line in lines:
        if pattern.search(line):
            delimiter = re.search(r"\s+---", line)
            if delimiter:
                line = line[:delimiter.start()] + " " + args + " " + line[delimiter.start() + 1:]
            else:
                line = line.rstrip() + " " + args
        updated.append(line)
    path.write_text("\n".join(updated) + "\n")


def append_late_command(path: Path, command: str) -> None:
    lines = path.read_text(errors="replace").splitlines()
    start = next((i for i, line in enumerate(lines)
                  if re.match(r"^\s*d-i\s+preseed/late_command\s+", line)), None)
    if start is None:
        lines.append(f"d-i preseed/late_command string {command}")
    else:
        end = start
        while end < len(lines) - 1 and re.search(r"\\\s*$", lines[end]):
            end += 1
        final = re.sub(r"\\\s*$", "", lines[end]).rstrip()
        lines[end] = final + " ; " + command
    path.write_text("\n".join(lines) + "\n")


def configure_boot_files(work: Path, role: str) -> None:
    boot_args = (f"auto=true priority=critical preseed/file=/cdrom/preseed.cfg "
                 f"netcfg/get_hostname=sae-{role} netcfg/get_domain="
                 f"{'webclient.fr' if role == 'server' else 'local'}")
    txt = work / "isolinux/txt.cfg"
    if txt.is_file():
        inject_boot_args(txt, r"^\s*append ", boot_args)
        cfg = work / "isolinux/isolinux.cfg"
        if cfg.is_file():
            text = re.sub(r"^default .*", "default install", cfg.read_text(), flags=re.M)
            text = re.sub(r"^timeout .*", "timeout 0", text, flags=re.M)
            if not re.search(r"^timeout ", text, re.M):
                text += "\ntimeout 0\n"
            cfg.write_text(text)
    grub = work / "boot/grub/grub.cfg"
    if grub.is_file():
        inject_boot_args(grub, r"^\s*linux ", boot_args)
        text = grub.read_text()
        if re.search(r"^set timeout=", text, re.M):
            text = re.sub(r"^set timeout=.*", "set timeout=0", text, flags=re.M)
        else:
            text = "set timeout=0\n" + text
        grub.write_text(text)
