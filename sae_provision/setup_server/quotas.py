from __future__ import annotations

from pathlib import Path

from .common import SetupState, enable, log, run, write_file

QUOTA_SHIM = '''#!/usr/bin/env bash
set -euo pipefail
export PYTHONPATH="/usr/local/lib/sae-python${PYTHONPATH:+:$PYTHONPATH}"
exec python3 -m sae_provision.setup_server.quotas
'''
ROOT_QUOTA_OPTIONS = ("usrquota", "grpquota")

QUOTA_UNIT = '''[Unit]
Description=Activation des quotas disque DataMining
After=local-fs.target
Before=multi-user.target

[Service]
Type=oneshot
ExecStart=/usr/local/sbin/sae-enable-quotas.sh
RemainAfterExit=yes

[Install]
WantedBy=multi-user.target
'''


def configure_quotas(state: SetupState) -> None:
    if state.done("quotas"):
        log("Quotas déjà configurés ou non applicables — ignorés.")
        return
    log("Configuration des quotas disque")
    fs = run("findmnt", "-n", "-o", "FSTYPE", "/", check=False).stdout.strip()
    if fs == "ext4":
        fstab = Path("/etc/fstab")
        output = []
        changed = False
        for line in fstab.read_text().splitlines():
            fields = line.split()
            if fields and not fields[0].startswith("#") and len(fields) >= 4 and fields[1] == "/":
                options = fields[3].split(",")
                for option in ROOT_QUOTA_OPTIONS:
                    if option not in options:
                        options.append(option)
                        changed = True
                fields[3] = ",".join(options)
                line = "\t".join(fields)
            output.append(line)
        if not any(len(line.split()) >= 2 and line.split()[1] == "/" for line in output):
            raise RuntimeError("Entrée root absente de /etc/fstab, quotas non configurés.")
        if changed:
            write_file(fstab, "\n".join(output) + "\n", 0o644)
        write_file(Path("/usr/local/sbin/sae-enable-quotas.sh"), QUOTA_SHIM, 0o750)
        write_file(Path("/etc/systemd/system/sae-quota.service"), QUOTA_UNIT)
        enable("sae-quota.service")
    else:
        log("Racine non ext4 : quotas non configurés automatiquement.")
    state.mark("quotas")


def enable_quotas(quota_root: Path = Path("/")) -> None:
    if not quota_root.is_absolute():
        raise ValueError("Quota root must be an absolute path.")
    # Rebuild accounting files only when missing. Rechecking every boot tries
    # to remount the live root read-only and can fail once services are active.
    quota_files = (quota_root / "aquota.user", quota_root / "aquota.group")
    if not all(path.is_file() for path in quota_files):
        run("quotacheck", "-cugm", str(quota_root))
    run("quotaon", "-av")


if __name__ == "__main__":
    enable_quotas()
