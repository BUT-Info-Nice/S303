"""Fail-closed local tenant resource provisioning for the isolated SAE lab.

The web application must invoke this module only through the root-owned wrapper
installed by the server setup. Input is a small JSON allow-list; arbitrary shell
commands, public registrar operations and dedicated-server provisioning are not
accepted. Tests inject a runner and temporary roots; they never touch host services.
"""
from __future__ import annotations

import ctypes
import errno
import ipaddress
import json
import os
import pwd
import re
import secrets
import subprocess
from dataclasses import dataclass
from datetime import date as calendar_date
from pathlib import Path
from typing import Callable


SFTP_REGION_BEGIN = "# BEGIN SAE managed tenant SFTP accounts"
SFTP_REGION_END = "# END SAE managed tenant SFTP accounts"


# --- Quotas : le noyau comme arbitre (quotactl) ------------------------------
# Mesuré sur `sae-server` le 26/12/2026 : `setquota -u <compte> 51200 51200 0 0 /`
# rend 0 et n'applique rien de lisible, `quota -u` et `repquota` répondent « no
# limited resources used », alors qu'une écriture réelle du compte s'arrête pile à
# 50 Mio (`sda1: write failed, user block limit reached`) : la limite existe donc,
# mais ni la commande d'écriture ni les commandes de lecture ne sont fiables ici.
# `quotactl()` l'est : la limite qu'il pose a été relue par le noyau et a
# réellement contraint l'écriture. Le helper pose donc la limite par l'appel
# système et la relit de la même façon ; les commandes ne servent que de repli.
Q_GETQUOTA = 0x800007
Q_SETQUOTA = 0x800008
_USRQUOTA = 0
_SUBCMDSHIFT = 8
# Unité des limites dans `if_dqblk`, mesurée sur `sae-server` le 26/12/2026 par
# `sonde-quotactl.py --unites` : le noyau compte en blocs de 1 Kio (une limite de
# 50 Mio s'écrit 51200 et arrête l'écriture à 52428800 octets). Écrire les octets
# (52428800) fait ignorer la limite par le noyau — c'est ce qui a échoué au run
# n°9 : la lecture rendait 51200, soit 51200 blocs = 50 Mio, et le helper le
# comparait à 52428800.
LIMIT_UNIT_KIB = 1024


def _qcmd(command: int, quota_type: int = _USRQUOTA) -> int:
    """Encodage du noyau : `QCMD(cmd, type) = (cmd << 8) | type`."""
    return (command << _SUBCMDSHIFT) | (quota_type & 0xFF)


class _Dqblk(ctypes.Structure):
    """`struct dqblk` v2 de linux/quota.h (limites de blocs exprimées en octets)."""

    _fields_ = [
        ("dqb_bhardlimit", ctypes.c_uint64),
        ("dqb_bsoftlimit", ctypes.c_uint64),
        ("dqb_curspace", ctypes.c_uint64),
        ("dqb_ihardlimit", ctypes.c_uint64),
        ("dqb_isoftlimit", ctypes.c_uint64),
        ("dqb_curinodes", ctypes.c_uint64),
        ("dqb_btime", ctypes.c_uint64),
        ("dqb_itime", ctypes.c_uint64),
        ("dqb_valid", ctypes.c_uint32),
    ]


def _quotactl_function():
    """`quotactl` de la libc, ou `None` si elle n'est pas résolvable."""
    try:
        function = ctypes.CDLL("libc.so.6", use_errno=True).quotactl
    except (OSError, AttributeError):
        return None
    function.restype = ctypes.c_int
    function.argtypes = (ctypes.c_int, ctypes.c_char_p, ctypes.c_int, ctypes.c_void_p)
    return function


def quota_device(mount: str = "/") -> str:
    """Périphérique portant `mount` : `quotactl` attend un nom de périphérique."""
    try:
        result = subprocess.run(["findmnt", "-no", "SOURCE", "-T", mount],
                                capture_output=True, text=True, check=False, timeout=10)
    except (OSError, subprocess.SubprocessError):
        return mount
    lines = [line.strip() for line in (result.stdout or "").splitlines() if line.strip()]
    return lines[0] if lines else mount


def quota_blocks(uid: int, device: str | None = None) -> list[str] | None:
    """Limites souple/stricte en blocs de 1 Kio, telles que le noyau les rapporte.

    Les valeurs sont rendues **telles quelles** : sur cet hôte le noyau compte en
    blocs de 1 Kio (`LIMIT_UNIT_KIB`), donc 51200 signifie 50 Mio. Diviser par
    1024 ici — comme si le noyau rendait des octets — était l'erreur du run n°9.
    """
    function = _quotactl_function()
    if function is None:
        return None
    dqblk = _Dqblk()
    ctypes.set_errno(0)
    code = function(_qcmd(Q_GETQUOTA), (device or quota_device()).encode(), uid,
                    ctypes.byref(dqblk))
    if code != 0:
        return None
    if dqblk.dqb_bsoftlimit == 0 and dqblk.dqb_bhardlimit == 0:
        return None
    return [str(dqblk.dqb_bsoftlimit), str(dqblk.dqb_bhardlimit)]


def quota_confirms(user: str, quota_mb: int, device: str | None = None) -> tuple[bool, str]:
    """Le noyau montre-t-il bien la limite demandée pour ce compte ?

    Lecture seule, par `quotactl` : c'est le seul canal exact mesuré sur
    `sae-server` (ni `quota -u` ni `repquota` n'y montrent les limites). La valeur
    brute est acceptée dans les deux conventions possibles — `blocks` en blocs de
    1 Kio (ce que ce noyau rend : 51200 pour 50 Mio) ou `blocks * 1024` en octets
    — parce que les deux désignent la même limite ; une limite fausse serait 1024
    fois plus grande ou plus petite et resterait refusée.
    """
    try:
        uid = pwd.getpwnam(user).pw_uid
    except KeyError:
        return False, f"compte inconnu ({user})"
    observed = quota_blocks(uid, device)
    if observed is None:
        return False, f"le noyau ne rapporte aucune limite pour l'uid {uid}"
    blocks = quota_mb * 1024
    accepted = ([str(blocks), str(blocks)], [str(blocks * LIMIT_UNIT_KIB)] * 2)
    if observed in accepted:
        return True, (f"quotactl : {observed[0]} / {observed[1]} relus par le noyau "
                      f"pour l'uid {uid} (limite demandée {blocks} blocs de 1 Kio)")
    return False, (f"quotactl : le noyau rapporte {observed[0]} / {observed[1]} pour "
                   f"l'uid {uid} au lieu de {blocks} blocs de 1 Kio "
                   f"(ou {blocks * LIMIT_UNIT_KIB} octets)")


BACKUP_SPACE_MAX_SNAPSHOTS = 90
BACKUP_SPACE_MAX_FILES = 20000
BACKUP_DAY = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}\Z")


def backup_account(account: str) -> str:
    """Compte système propriétaire de l'espace de sauvegarde (`<compte>b`)."""
    return f"{account}b"


DISABLED_MESSAGE = "System provisioning is disabled in the root-owned config."


def enabled_from_policy(data: object, *, allow_disabled: bool = False) -> bool:
    """Vrai si la politique autorise le provisioning ; lève si elle est au repos.

    `allow_disabled` n'existe que pour la lecture de l'espace de sauvegarde : le
    helper doit pouvoir *décrire* une sauvegarde quand la politique est au repos —
    sans quoi la page cliente ne montrerait rien dans l'état de rendu, alors que
    les copies existent. L'autorisation d'écrire reste, elle, entièrement gouvernée
    par `require_enabled()`.
    """
    if not isinstance(data, dict) or not isinstance(data.get("enabled"), bool):
        raise ProvisioningError("Root-owned provisioning config has no `enabled` flag.")
    if data["enabled"] is not True and not allow_disabled:
        raise ProvisioningError(DISABLED_MESSAGE)
    return data["enabled"] is True


def require_enabled(kind: str, enabled: bool) -> None:
    """Refuse toute action système quand la politique est au repos.

    Une seule exception, nommée : `backup-space` ne fait que lire des agrégats
    (dates, nombre de fichiers, octets) et ne renvoie ni secret ni chemin. Tout le
    reste — hébergement, boîtes, base, domaine, suspension, réinitialisation de
    mot de passe — exige une politique activée.
    """
    if not enabled and kind != "backup-space":
        raise ProvisioningError(DISABLED_MESSAGE)


def is_snapshot_name(name: str) -> bool:
    """Vrai si le nom est une **date réelle** au format AAAA-MM-JJ.

    Un dossier `2026-13-45` a la forme d'une date sans en être une : l'annoncer
    comme un instantané afficherait au client une date impossible, et ferait passer
    un dossier créé à la main pour une sauvegarde du cron.
    """
    if not BACKUP_DAY.fullmatch(name):
        return False
    try:
        calendar_date.fromisoformat(name)
    except ValueError:
        return False
    return True


class ProvisioningError(RuntimeError):
    """A tenant resource could not be safely provisioned."""


@dataclass(frozen=True)
class ProvisionRequest:
    kind: str
    client_id: int
    service_id: int
    quota_mb: int = 0
    local_name: str = ""
    mailbox_index: int = 1
    engine: str = "mysql"
    state: str = "actif"

    @classmethod
    def from_payload(cls, payload: object) -> "ProvisionRequest":
        if not isinstance(payload, dict) or payload.get("version") != 1:
            raise ProvisioningError("Unsupported provisioning request.")
        kind = payload.get("kind")
        if kind not in {"hosting", "database", "mailbox", "mailbox-password-reset",
                        "local-domain", "suspension", "backup-space"}:
            raise ProvisioningError("Resource type is not supported by the local lab provider.")
        client_id = payload.get("client_id")
        service_id = payload.get("service_id")
        quota_mb = payload.get("quota_mb", 0)
        if type(client_id) is not int or client_id < 1 or client_id > 2_000_000_000:
            raise ProvisioningError("Invalid client id.")
        if type(service_id) is not int or service_id < 1 or service_id > 2_000_000_000:
            raise ProvisioningError("Invalid service id.")
        if type(quota_mb) is not int or quota_mb < 0 or quota_mb > 1_000_000:
            raise ProvisioningError("Invalid quota.")
        mailbox_index = payload.get("mailbox_index", 1)
        if type(mailbox_index) is not int or not 1 <= mailbox_index <= 1000:
            raise ProvisioningError("Invalid mailbox index.")
        local_name = payload.get("local_name", "")
        if not isinstance(local_name, str) or len(local_name) > 253:
            raise ProvisioningError("Invalid local name.")
        engine = payload.get("engine", "mysql")
        if engine not in {"mysql", "pgsql"}:
            raise ProvisioningError("Unsupported database engine.")
        state = payload.get("state", "actif")
        if state not in {"actif", "suspendu"}:
            raise ProvisioningError("Invalid service state.")
        if state != "actif" and kind != "suspension":
            raise ProvisioningError("Only the suspension resource may carry a suspended state.")
        if kind == "suspension" and "state" not in payload:
            raise ProvisioningError("The suspension resource requires an explicit state.")
        if kind != "database" and engine != "mysql":
            raise ProvisioningError("Unexpected database engine for this resource kind.")
        if kind in {"hosting", "local-domain"}:
            if not re.fullmatch(r"[a-z0-9](?:[a-z0-9.-]{0,251}[a-z0-9])?", local_name):
                raise ProvisioningError("Invalid DNS name.")
            if ".." in local_name or any(not label or len(label) > 63 for label in local_name.split(".")):
                raise ProvisioningError("Invalid DNS label.")
        return cls(kind, client_id, service_id, quota_mb, local_name, mailbox_index, engine, state)


def policy_text(data: dict[str, object], key: str, default: str) -> str:
    """Valeur textuelle d'une politique, en retombant sur le défaut si la clé vaut null.

    Une clé absente **et** une clé présente à `null` donnent le défaut : `dict.get`
    ne couvre que le premier cas, et le second produisait un chemin `None/...`
    silencieusement faux.
    """
    value = data.get(key)
    return default if value is None or value == "" else str(value)


@dataclass(frozen=True)
class ProvisionConfig:
    web_root: Path
    apache_sites: Path
    local_zone: str
    zone_file: Path
    server_ip: str
    secret_root: Path
    ssh_config: Path = Path("/etc/ssh/sshd_config")
    database_cli: str = "mariadb"
    pgsql_cli: str = "psql"
    pgsql_runas: str = "postgres"
    test_mode: bool = False
    test_database_name: str | None = None
    mail_root: Path = Path("/var/mail/sae")
    tls_root: Path = Path("/etc/sae/tenant-tls")
    backup_root: Path = Path("/var/backups/sae/clients")
    backup_retention_days: int = 180
    # État de la politique au moment de la lecture ; ne gouverne pas les écritures,
    # qui passent par `require_enabled()`.
    enabled: bool = True

    def __post_init__(self) -> None:
        if type(self.test_mode) is not bool:
            raise ProvisioningError("Test mode must be a boolean.")
        if self.test_mode:
            if self.test_database_name != "sae_prov_test":
                raise ProvisioningError("Test database target must be exactly sae_prov_test.")
            try:
                lab_address = ipaddress.ip_address(self.server_ip)
            except ValueError as error:
                raise ProvisioningError("Configured server address is invalid.") from error
            if lab_address.is_global:
                raise ProvisioningError(
                    "Test mode requires a non-public lab address (private, shared or loopback)."
                )
        elif self.test_database_name is not None:
            raise ProvisioningError("A test database target requires explicit test mode.")
        try:
            ipaddress.ip_address(self.server_ip)
        except ValueError as error:
            raise ProvisioningError("Configured server address is invalid.") from error
        if not re.fullmatch(r"[a-z0-9](?:[a-z0-9.-]{0,251}[a-z0-9])?", self.local_zone):
            raise ProvisioningError("Configured local DNS zone is invalid.")
        if any(not path.is_absolute() for path in (self.web_root, self.apache_sites,
                                                    self.zone_file, self.secret_root,
                                                    self.ssh_config, self.mail_root,
                                                    self.tls_root, self.backup_root)):
            raise ProvisioningError("Provisioning paths must be absolute.")
        if self.database_cli not in {"mariadb", "mysql"}:
            raise ProvisioningError("Only the approved local SQL client is supported.")
        if self.pgsql_cli != "psql":
            raise ProvisioningError("Only the approved local PostgreSQL client is supported.")
        if not re.fullmatch(r"[a-z_][a-z0-9_-]{0,31}", self.pgsql_runas):
            raise ProvisioningError("Invalid PostgreSQL administrator account.")

    @classmethod
    def from_file(cls, path: Path = Path("/etc/sae/customer-provisioning.json"), *,
                  allow_disabled: bool = False) -> "ProvisionConfig":
        try:
            metadata = path.stat()
            if metadata.st_uid != 0 or metadata.st_mode & 0o022:
                raise ProvisioningError("Provisioning config must be root-owned and not group/world writable.")
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as error:
            raise ProvisioningError("Root-owned provisioning config is missing or invalid.") from error
        enabled = enabled_from_policy(data, allow_disabled=allow_disabled)
        try:
            config = cls(
                web_root=Path(policy_text(data, "web_root", "/var/www/sae/tenants")),
                apache_sites=Path(policy_text(data, "apache_sites", "/etc/apache2/sites-available")),
                local_zone=str(data["local_zone"]).rstrip(".").lower(),
                zone_file=Path(data["zone_file"]),
                server_ip=str(data["server_ip"]),
                secret_root=Path(policy_text(data, "secret_root", "/etc/sae/tenant-secrets")),
                ssh_config=Path(policy_text(data, "ssh_config", "/etc/ssh/sshd_config")),
                database_cli=policy_text(data, "database_cli", "mariadb"),
                pgsql_cli=policy_text(data, "pgsql_cli", "psql"),
                pgsql_runas=policy_text(data, "pgsql_runas", "postgres"),
                test_mode=data.get("test_mode", False),
                test_database_name=data.get("test_database_name"),
                mail_root=Path(policy_text(data, "mail_root", "/var/mail/sae")),
                tls_root=Path(policy_text(data, "tls_root", "/etc/sae/tenant-tls")),
                backup_root=Path(policy_text(data, "backup_root", "/var/backups/sae/clients")),
                backup_retention_days=int(policy_text(data, "backup_retention_days", "180")),
                enabled=enabled,
            )
            ipaddress.ip_address(config.server_ip)
        except (KeyError, TypeError, ValueError) as error:
            raise ProvisioningError("Provisioning config has invalid DNS or address settings.") from error
        if not re.fullmatch(r"[a-z0-9](?:[a-z0-9.-]{0,251}[a-z0-9])?", config.local_zone):
            raise ProvisioningError("Configured local DNS zone is invalid.")
        if any(not p.is_absolute() for p in (config.web_root, config.apache_sites,
                                              config.zone_file, config.secret_root,
                                              config.ssh_config)):
            raise ProvisioningError("Provisioning paths must be absolute.")
        if config.database_cli not in {"mariadb", "mysql"}:
            raise ProvisioningError("Only the approved local SQL client is supported.")
        if config.pgsql_cli != "psql":
            raise ProvisioningError("Only the approved local PostgreSQL client is supported.")
        if not re.fullmatch(r"[a-z_][a-z0-9_-]{0,31}", config.pgsql_runas):
            raise ProvisioningError("Invalid PostgreSQL administrator account.")
        return config


Runner = Callable[..., subprocess.CompletedProcess[str]]


class LocalTenantProvisioner:
    """Provision a fixed set of local resources without invoking a shell."""

    def __init__(
        self,
        config: ProvisionConfig,
        *,
        runner: Runner = subprocess.run,
        dry_run: bool = False,
    ) -> None:
        self.config = config
        self.runner = runner
        self.dry_run = dry_run
        self.commands: list[tuple[str, ...]] = []

    @staticmethod
    def username(request: ProvisionRequest) -> str:
        suffix = f"m{request.mailbox_index}" if request.kind in {"mailbox", "mailbox-password-reset"} else ""
        return f"saec{request.client_id}s{request.service_id}{suffix}"

    @staticmethod
    def database_name(request: ProvisionRequest) -> str:
        return f"sae_c{request.client_id}_s{request.service_id}"

    def _run(self, *args: str, input_text: str | None = None, check: bool = True) -> str:
        if not args or any("\x00" in arg for arg in args):
            raise ProvisioningError("Invalid system command arguments.")
        self.commands.append(tuple(args))
        if self.dry_run:
            return ""
        try:
            result = self.runner(args, input=input_text, text=True, capture_output=True, check=False)
        except OSError as error:
            raise ProvisioningError(f"Required system command unavailable: {args[0]}") from error
        if check and result.returncode:
            detail = (result.stderr or "").strip()[:500]
            raise ProvisioningError(f"System operation failed ({args[0]}): {detail}")
        return result.stdout or ""

    # Binaires exigés par chaque type de ressource. Un hôte incomplet (paquet `acl`
    # manquant, par exemple) doit être refusé AVANT la moindre création, sinon le
    # compte ou le chroot restent à moitié provisionnés.
    REQUIRED_COMMANDS = {
        "hosting": ("useradd", "chpasswd", "passwd", "setfacl", "setquota", "quota",
                    "apache2ctl", "a2enmod", "a2ensite", "openssl", "sshd", "systemctl"),
        "local-domain": ("named-checkzone", "rndc"),
        "mailbox": ("useradd", "chpasswd", "setquota", "systemctl"),
        "mailbox-password-reset": ("chpasswd",),
        # Suspension : on ne touche qu'au vhost et au bloc SFTP, donc ni comptes
        # ni quotas ne sont nécessaires ; Apache et sshd doivent être pilotables.
        "suspension": ("apache2ctl", "a2enmod", "a2ensite", "curl", "sshd", "systemctl"),
    }

    def _required_commands(self, kind: str) -> tuple[str, ...]:
        if kind == "database":
            needed = [self.config.database_cli]
            if self.config.database_cli == "psql":
                needed.extend(("runuser", "psql"))
            return tuple(dict.fromkeys(needed))
        return self.REQUIRED_COMMANDS.get(kind, ())

    def _require_commands(self, kind: str) -> None:
        missing: list[str] = []
        for command in self._required_commands(kind):
            if self.dry_run:
                continue
            try:
                result = self.runner(["sh", "-c", 'command -v -- "$1" >/dev/null 2>&1', "sh", command],
                                     text=True, capture_output=True, check=False)
            except OSError as error:
                raise ProvisioningError(
                    f"Required system command unavailable: {command}") from error
            if result.returncode:
                missing.append(command)
        if missing:
            raise ProvisioningError(
                "Required system commands unavailable before any change: "
                + ", ".join(missing)
                + " (install them first; the lab image expects acl, quota, openssh-server, "
                  "apache2 and bind9-utils)"
            )

    def _require_root(self) -> None:
        if not self.dry_run and os.geteuid() != 0:
            raise ProvisioningError("The isolated system provisioner must run as root.")

    def _local_fqdn(self, name: str) -> str:
        zone = self.config.local_zone
        if not re.fullmatch(r"[a-z0-9](?:[a-z0-9.-]{0,251}[a-z0-9])?", zone):
            raise ProvisioningError("Configured local DNS zone is invalid.")
        if name != zone and not name.endswith("." + zone):
            raise ProvisioningError("Only names inside the configured local DNS zone are supported.")
        return name

    def _ensure_account(self, request: ProvisionRequest, home: Path, *,
                        create_home: bool = True) -> str:
        return self._ensure_named_account(self.username(request), home, create_home=create_home)

    def _adoptable_account(self, user: str, home: Path) -> bool:
        """Compte généré : absent (False) ou bien celui attendu (True), sinon refus.

        La garde est séparée de la création pour être appelée AVANT tout effet de
        bord (répertoire, quota, chroot) : un homonyme appartenant à quelqu'un
        d'autre doit faire échouer la commande sans rien laisser à moitié créé.
        """
        if not re.fullmatch(r"saec[0-9]+s[0-9]+(?:m[1-9][0-9]*|b)?", user):
            raise ProvisioningError("Invalid generated system account name.")
        lookup = self._run("getent", "passwd", user, check=False)
        if not lookup:
            return False
        fields = lookup.split(":")
        if len(fields) < 6 or fields[0] != user or fields[5] != str(home):
            raise ProvisioningError("Refusing to adopt an existing, unowned system account.")
        return True

    def _ensure_named_account(self, user: str, home: Path, *, create_home: bool = True) -> str:
        if not self._adoptable_account(user, home):
            create = ("--create-home",) if create_home else ("--no-create-home",)
            self._run("useradd", "--system", "--user-group", "--home-dir", str(home),
                      *create, "--shell", "/usr/sbin/nologin", user)
        return user

    @staticmethod
    def _quota_limits(output: str) -> list[str] | None:
        """Limites souple/stricte lues dans `quota -u` (une ligne par système)."""
        for line in output.splitlines():
            fields = line.split()
            if fields and fields[0].startswith("/"):
                # `<système> <blocs utilisés> <souple> <stricte> …`
                return fields[2:4]
        return None

    _last_quota_output: str = ""

    def _read_quota(self, user: str) -> list[str] | None:
        """Limites lues par `quota -u` ; `None` si la commande n'en montre aucune."""
        output = self._run("quota", "-u", user, check=False)
        self._last_quota_output = output
        return self._quota_limits(output)

    def _sync_quota(self) -> None:
        """Force l'écriture des limites en mémoire vers le fichier de quota.

        `/` est monté avec l'option `quota` (quotas journalisés) sur `sae-server` :
        les limites vivent en mémoire et ne rejoignent `/aquota.user` qu'au fil de
        l'eau. `quota -u` et `repquota` peuvent donc ne rien voir alors que la
        limite *est* appliquée — prouvé le 26/12/2026 par une écriture réelle
        arrêtée pile à 50 Mio (`sda1: write failed, user block limit reached`)
        pendant que les deux commandes répondaient « no limited resources used ».
        Sans cette synchronisation, le helper refusait un quota pourtant présent.
        Si `quotasync` est absent, on continue : la relecture décidera.
        """
        try:
            self._run("quotasync", "-u", "/", check=False)
        except ProvisioningError:
            return

    def _apply_quota(self, user: str, quota_mb: int) -> None:
        """Pose le quota de l'offre et le fait confirmer par le noyau.

        Répartition des rôles, mesurée sur `sae-server` les 26/12/2026 : la
        commande `setquota` **écrit** correctement (une limite de 50 Mio posée
        ainsi arrête réellement l'écriture à 52428800 octets), mais `quota -u` et
        `repquota` ne la **relisent** pas (« no limited resources used ») ; le
        noyau, lui, la relit exactement (`quotactl`, 51200 blocs de 1 Kio). Écrire
        par `quotactl` s'est en revanche révélé sans effet (valeur 2048 posée,
        relecture inchangée à 51200). D'où : `setquota` écrit, `quotactl` vérifie.
        Un quota que le noyau ne confirme pas fait refuser le provisioning — il
        n'est jamais annoncé sur la seule valeur de retour d'une commande.
        """
        blocks = str(quota_mb * 1024)  # blocs de 1 Kio
        if self.dry_run:
            # Le plan montre la pose, la synchronisation et la relecture.
            self._run("setquota", "-u", user, blocks, blocks, "0", "0", "/")
            self._run("quotasync", "-u", "/")
            self._run("quota", "-u", user)
            return
        readings: list[str] = []
        for attempt in ("première", "seconde"):
            if attempt == "seconde":
                # Un enregistrement hérité (même uid) peut masquer l'écriture.
                self._run("setquota", "-u", user, "0", "0", "0", "0", "/", check=False)
            self._run("setquota", "-u", user, blocks, blocks, "0", "0", "/")
            # Deux preuves de relecture, acceptées dans cet ordre : la commande
            # historique (lisible ailleurs) puis le noyau (le seul exact ici).
            limits = self._read_quota(user)
            if limits == [blocks, blocks]:
                return
            confirmed, evidence = quota_confirms(user, quota_mb)
            if confirmed:
                return
            # Quotas journalisés : la relecture peut suivre une écriture différée,
            # d'où la synchronisation avant de conclure.
            self._sync_quota()
            limits = self._read_quota(user)
            if limits == [blocks, blocks]:
                return
            confirmed, evidence = quota_confirms(user, quota_mb)
            if confirmed:
                return
            readings.append(
                f"{evidence} (quota -u : "
                f"{' '.join((self._last_quota_output or '').split())[:120] or 'aucune sortie'})")
        raise ProvisioningError(
            f"The {quota_mb} MiB quota of {user} was not applied after two attempts "
            f"(expected {blocks} KiB soft/hard; {readings[0]}; then {readings[1]})."
        )

    def _write(self, path: Path, content: str, mode: int = 0o640) -> None:
        if self.dry_run:
            return
        path.parent.mkdir(mode=0o750, parents=True, exist_ok=True)
        temporary = path.with_name("." + path.name + ".new")
        temporary.write_text(content, encoding="utf-8")
        temporary.chmod(mode)
        temporary.replace(path)

    def _reserve_backup_space(self, account: str, quota_mb: int) -> tuple[str, Path, str]:
        """Réserve l'espace de sauvegarde du client et son accès en lecture.

        Cahier des charges §3.1 (« espace réservé, mise à jour quotidienne,
        rétention 6 mois »), §4.2 (« accès à l'espace de sauvegarde ») et §4.3
        (« réservation de l'espace de sauvegarde »). L'espace est un répertoire par
        client, hors de la racine web — donc ni servi par Apache ni mélangé aux
        fichiers publiés — et il est monté en chroot d'un compte système dédié
        `<compte>b`, sans shell, à qui l'on donne un mot de passe initial.

        Les instantanés quotidiens appartiennent à ce compte et sont posés en
        lecture seule (`0555` pour les répertoires de date, `0440` pour les
        fichiers) : le quota de l'offre s'applique donc réellement à l'espace
        réservé et le client lit son historique sans pouvoir l'écraser par
        inadvertance. Limite assumée : propriétaire de ses copies, ce compte
        pourrait en modifier les droits ; une immuabilité stricte demanderait des
        copies `root` et un quota de groupe (`setquota -g`), durcissement qui n'est
        pas livré ici.
        """
        backup_user = f"{account}b"
        space = self.config.backup_root / account
        existing = self._adoptable_account(backup_user, space)
        if not self.dry_run:
            space.mkdir(mode=0o755, parents=True, exist_ok=True)
        # Le chroot doit rester root:root et non inscriptible par le groupe/le monde,
        # sinon sshd refuse la connexion.
        self._run("chown", "root:root", str(space))
        self._run("chmod", "755", str(space))
        self._ensure_named_account(backup_user, space, create_home=False)
        if quota_mb:
            self._apply_quota(backup_user, quota_mb)
        self._configure_sftp_access(backup_user, space, start="/")
        password = ""
        if not existing and not self.dry_run:
            password = secrets.token_urlsafe(32)
            self._run("chpasswd", input_text=f"{backup_user}:{password}\n")
        return backup_user, space, password

    def _issue_tenant_certificate(self, fqdn: str, account: str) -> tuple[Path, Path]:
        """Certificat auto-signé propre au site hébergé (clé root 0600).

        Cahier des charges §5 : la visibilité `https://` fait partie des exigences
        de sécurité. Un certificat public n'est pas demandé (le labo n'a pas de
        domaine public) ; chaque site reçoit donc son propre certificat avec son
        nom dans le SAN, ce qui rend le HTTPS utilisable et vérifiable sans
        mélanger les sites entre eux. La clé privée reste root 0600 : Apache la lit
        au démarrage, aucun autre compte ne peut y accéder.
        """
        directory = self.config.tls_root / account
        certificate = directory / "cert.pem"
        key = directory / "key.pem"
        if not self.dry_run:
            directory.mkdir(mode=0o700, parents=True, exist_ok=True)
        self._run("chown", "root:root", str(directory))
        self._run("chmod", "700", str(directory))
        keep = False
        if not self.dry_run and certificate.is_file() and key.is_file():
            # Un certificat existant n'est conservé que s'il couvre bien ce nom :
            # un site recréé sous un autre label ne doit pas hériter d'un SAN faux.
            alternative = self._run("openssl", "x509", "-in", str(certificate), "-noout",
                                    "-ext", "subjectAltName", check=False)
            keep = f"DNS:{fqdn}" in alternative
        if not keep:
            self._run("openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes",
                      "-sha256", "-days", "365", "-subj", f"/CN={fqdn}",
                      "-addext", f"subjectAltName=DNS:{fqdn}",
                      "-keyout", str(key), "-out", str(certificate))
        self._run("chmod", "600", str(key))
        self._run("chmod", "644", str(certificate))
        return certificate, key

    def provision_hosting(self, request: ProvisionRequest) -> dict[str, object]:
        """Compte d'hébergement + espace web + quota + vhost + DNS + accès SFTP.

        Cahier des charges §4.3 : « un compte et un espace d'hébergement (login /
        mot de passe fourni au client) ». Le compte système reçoit donc un mot de
        passe aléatoire, transmis une seule fois au client dans le résultat, et un
        accès SFTP restreint par chroot (`Match User` dans sshd_config, shell
        `/usr/sbin/nologin`, `internal-sftp` seul). L'authentification SFTP exige
        que le répertoire de chroot appartienne à root : seul `public/` est
        inscriptible par le client, Apache le sert comme DocumentRoot.
        """
        self._require_root()
        fqdn = self._local_fqdn(request.local_name)
        user = self.username(request)
        root = self.config.web_root / user
        document_root = root / "public"
        vhost_name = f"sae-{user}"
        vhost = self.config.apache_sites / f"{vhost_name}.conf"
        # CDC §3.1/§4.2/§4.3 : l'espace de sauvegarde du client est réservé ici, avant
        # toute création côté hébergement. Un compte `…b` usurpé fait donc échouer la
        # commande sans laisser de site, de vhost ni de secret à moitié provisionné.
        backup_user, backup_space, backup_password = self._reserve_backup_space(
            user, request.quota_mb)
        existing = bool(self._run("getent", "passwd", user, check=False))
        if not self.dry_run:
            # Créés par le helper (root) : le chroot reste root:root 0755, la racine
            # web appartient au client et au groupe www-data.
            document_root.mkdir(mode=0o750, parents=True, exist_ok=True)
        user = self._ensure_account(request, root, create_home=False)
        self._run("chown", "root:root", str(root))
        self._run("chmod", "755", str(root))
        self._run("chown", "-R", f"{user}:www-data", str(document_root))
        self._run("chmod", "2750", str(document_root))
        self._run("setfacl", "-m", f"u:www-data:rwx", str(document_root))
        self._run("setfacl", "-d", "-m", "u:www-data:rwx", str(document_root))
        if request.quota_mb:
            # Le quota de l'offre est posé puis relu : jamais annoncé sans preuve.
            self._apply_quota(user, request.quota_mb)
        certificate, key = self._issue_tenant_certificate(fqdn, user)
        self._run("a2enmod", "ssl")
        self._write(vhost, self._active_vhost_text(
            fqdn, document_root, certificate, key, vhost_name))
        self._run("apache2ctl", "configtest")
        self._run("a2ensite", vhost_name)
        # `configtest` avant activation ne valide pas le site : il n'est chargé
        # qu'après `a2ensite`. On revalide donc une fois le lien créé, pour ne pas
        # recharger Apache avec une configuration refusée.
        self._run("apache2ctl", "configtest")
        self._run("systemctl", "reload", "apache2")
        self._add_local_dns(fqdn)
        self._configure_sftp_access(user, root)
        needs_password = not existing
        if existing and not self.dry_run:
            # Un compte hérité d'une version antérieure peut exister sans mot de
            # passe utilisable (`L`, `LK`, `NP`) : on lui en attribue un.
            state = self._run("passwd", "-S", user, check=False).split()
            if len(state) < 2:
                raise ProvisioningError(
                    "Cannot verify the hosting account password state; no secret issued."
                )
            needs_password = state[1] != "P"
        password = ""
        if needs_password and not self.dry_run:
            # Le mot de passe initial n'est jamais écrit sur disque, ni journalisé,
            # ni passé en argument : `chpasswd` le lit sur son entrée standard.
            password = secrets.token_urlsafe(32)
            self._run("chpasswd", input_text=f"{user}:{password}\n")
        quota_file = self.config.secret_root / f"{user}.quota"
        if not self.dry_run:
            quota_file.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            quota_file.write_text(str(request.quota_mb), encoding="ascii")
            quota_file.chmod(0o600)
        result: dict[str, object] = {
            "account": user,
            "document_root": str(document_root),
            "hostname": fqdn,
            "sftp_host": fqdn,
            "sftp_path": "/public",
            "https_url": f"https://{fqdn}/",
            "certificate": str(certificate),
            "backup_account": backup_user,
            "backup_path": str(backup_space),
            "backup_sftp_host": fqdn,
            "backup_sftp_path": "/",
            "backup_retention_days": self.config.backup_retention_days,
            "quota_mb": request.quota_mb,
        }
        if password:
            result["password"] = password
        if backup_password:
            result["backup_password"] = backup_password
        return result

    def _active_vhost_text(self, fqdn: str, document_root: Path, certificate: Path,
                           key: Path, vhost_name: str) -> str:
        """Vhost du site en service : HTTP redirige, HTTPS sert le site.

        CDC §5 (visibilité `https://`) : le port 80 ne sert plus le site, il
        redirige. Pas de HSTS : le certificat est auto-signé et une politique
        stricte enfermerait le navigateur du client hors du site.
        """
        return (
            f"<VirtualHost *:80>\n    ServerName {fqdn}\n"
            f"    Redirect permanent / https://{fqdn}/\n"
            f"    ErrorLog ${{APACHE_LOG_DIR}}/{vhost_name}_error.log\n"
            f"    CustomLog ${{APACHE_LOG_DIR}}/{vhost_name}_access.log combined\n"
            "</VirtualHost>\n"
            "\n"
            f"<VirtualHost *:443>\n    ServerName {fqdn}\n"
            f"    DocumentRoot {document_root}\n"
            f"    <Directory {document_root}>\n        Options -Indexes +FollowSymLinks\n"
            "        AllowOverride None\n        Require all granted\n    </Directory>\n"
            "    SSLEngine on\n"
            f"    SSLCertificateFile {certificate}\n"
            f"    SSLCertificateKeyFile {key}\n"
            "    SSLProtocol all -SSLv3 -TLSv1 -TLSv1.1\n"
            f"    ErrorLog ${{APACHE_LOG_DIR}}/{vhost_name}_error.log\n"
            f"    CustomLog ${{APACHE_LOG_DIR}}/{vhost_name}_access.log combined\n"
            "</VirtualHost>\n"
        )

    SUSPENDED_MARKER = "SAE-SERVICE-SUSPENDU"
    SUSPENDED_ROOT = "suspended"

    def _suspended_vhost_text(self, fqdn: str, unavailable: Path, certificate: Path,
                              key: Path, vhost_name: str) -> str:
        """Vhost d'un site suspendu : toute requête est refusée, avec une raison lisible.

        Le site du client n'est plus servi : `DocumentRoot` ne pointe plus sur son
        répertoire et l'accès est refusé. Le refus est un **403** authentique, et
        la raison est écrite dans `ErrorDocument` — un texte littéral, donc servi
        sans dépendre d'un fichier, d'un droit de traversée ou d'un module. Le nom
        continue de répondre en HTTPS pour que le navigateur du client lise la
        raison au lieu d'une erreur de connexion ; aucune donnée du client n'est
        exposée.

        La raison est aussi portée par la configuration, pas par le disque :
        `DocumentRoot` désigne un répertoire **vide** dédié, sans index
        (`DirectoryIndex disabled`) et refusé (`Require all denied`), si bien que
        toute requête aboutit à un 403 dont le texte est écrit ici, quel que soit
        le chemin demandé. Ce répertoire doit exister : un `DocumentRoot` absent
        fait répondre `404` à Apache, donc un refus muet — mesuré sur l'hôte le
        26/12/2026 ; c'est pourquoi la suspension le crée avant d'écrire le vhost.
        """
        return (
            f"<VirtualHost *:80>\n    ServerName {fqdn}\n"
            f"    Redirect permanent / https://{fqdn}/\n"
            f"    ErrorLog ${{APACHE_LOG_DIR}}/{vhost_name}_error.log\n"
            f"    CustomLog ${{APACHE_LOG_DIR}}/{vhost_name}_access.log combined\n"
            "</VirtualHost>\n"
            "\n"
            f"<VirtualHost *:443>\n    ServerName {fqdn}\n"
            f"    DocumentRoot {unavailable}\n"
            f"    <Directory {unavailable}>\n        Options -Indexes\n"
            "        AllowOverride None\n        Require all denied\n    </Directory>\n"
            "    DirectoryIndex disabled\n"
            f'    ErrorDocument 403 "Service suspendu : cet hébergement est '
            f'temporairement suspendu ; le service est rétabli dès régularisation. '
            f'{self.SUSPENDED_MARKER}"\n'
            "    SSLEngine on\n"
            f"    SSLCertificateFile {certificate}\n"
            f"    SSLCertificateKeyFile {key}\n"
            "    SSLProtocol all -SSLv3 -TLSv1 -TLSv1.1\n"
            f"    ErrorLog ${{APACHE_LOG_DIR}}/{vhost_name}_error.log\n"
            f"    CustomLog ${{APACHE_LOG_DIR}}/{vhost_name}_access.log combined\n"
            "</VirtualHost>\n"
        )

    @staticmethod
    def _vhost_servername(vhost: Path) -> str:
        """Nom servi par un vhost existant, lu dans le fichier (source de vérité)."""
        try:
            text = vhost.read_text(encoding="utf-8")
        except OSError:
            return ""
        for line in text.splitlines():
            fields = line.split()
            if len(fields) == 2 and fields[0] == "ServerName":
                return fields[1]
        return ""

    def provision_suspension(self, request: ProvisionRequest) -> dict[str, object]:
        """Suspend ou rétablit le site d'un hébergement déjà provisionné.

        Cahier des charges : la suspension intervient après relances d'impayé ; elle
        doit avoir un effet **réel** sur le service. Jusqu'ici l'application ne
        changeait qu'une colonne `services.statut` et le site continuait d'être
        servi. Ici, le vhost du site est réécrit : en suspension, le nom répond
        `403` avec une page d'explication (et non le site du client, dont aucune
        donnée n'est exposée) ; l'accès SFTP du client est retiré du bloc managé de
        `sshd_config`. Le retour à `actif` réécrit le vhost de service et rétablit
        l'accès SFTP, sans recréer compte, quota ni certificat.

        Le vhost existant est la source de vérité du nom servi : sans lui, la
        commande refuse plutôt que d'inventer un nom. Les comptes de sauvegarde
        restent en place — le client conserve la lecture de ses archives, la
        suspension portant sur le service d'hébergement lui-même.
        """
        self._require_root()
        account = self.username(request)
        vhost_name = f"sae-{account}"
        vhost = self.config.apache_sites / f"{vhost_name}.conf"
        suspended = request.state == "suspendu"
        if not self.dry_run and not vhost.is_file():
            raise ProvisioningError(
                f"No hosted site to {'suspend' if suspended else 'restore'} for {account}: "
                f"{vhost} is missing.")
        fqdn = self._vhost_servername(vhost) if vhost.is_file() else ""
        if not fqdn:
            if not self.dry_run:
                raise ProvisioningError(
                    "Cannot read the hosted site name from its vhost; no change made.")
            fqdn = f"{account}.{self.config.local_zone}"
        certificate = self.config.tls_root / account / "cert.pem"
        key = self.config.tls_root / account / "key.pem"
        unavailable = self.config.web_root.parent / self.SUSPENDED_ROOT
        document_root = self.config.web_root / account / "public"
        if suspended:
            if not self.dry_run and not (certificate.is_file() and key.is_file()):
                raise ProvisioningError(
                    "The tenant certificate is missing; suspension refused rather than "
                    "serving the name without TLS.")
            # Un `DocumentRoot` absent donne un 404, pas un 403 : le refus serait
            # muet. Le répertoire de refus est donc créé vide, en root 0755, avant
            # l'écriture du vhost ; il ne contient rien et ne reçoit jamais de
            # fichier, le texte du refus restant dans le vhost.
            if not self.dry_run:
                try:
                    unavailable.mkdir(mode=0o755, parents=True, exist_ok=True)
                except OSError as error:
                    raise ProvisioningError(
                        "The refusal directory cannot be created; suspension refused "
                        f"rather than answering 404: {error}") from error
            self._write(vhost, self._suspended_vhost_text(
                fqdn, unavailable, certificate, key, vhost_name))
            self._revoke_sftp_access(account)
            sftp_state = "revoked"
        else:
            if not self.dry_run and not (certificate.is_file() and key.is_file()):
                raise ProvisioningError(
                    "The tenant certificate is missing; reactivation refused rather than "
                    "leaving the site half configured.")
            if not self.dry_run and not document_root.is_dir():
                raise ProvisioningError(
                    "The hosted document root is missing; reactivation refused.")
            self._write(vhost, self._active_vhost_text(
                fqdn, document_root, certificate, key, vhost_name))
            self._configure_sftp_access(account, self.config.web_root / account)
            sftp_state = "restored"
        self._run("a2enmod", "ssl")
        self._run("apache2ctl", "configtest")
        self._run("a2ensite", vhost_name)
        # `configtest` avant activation ne valide pas le site : on revalide après.
        self._run("apache2ctl", "configtest")
        self._run("systemctl", "reload", "apache2")
        # Même règle que pour les quotas : l'effet est prouvé, pas supposé. La
        # requête part vers l'adresse de labo, donc sans dépendre du résolveur.
        proof = "" if self.dry_run else self._verify_site_state(fqdn, certificate, suspended)
        return {
            "account": account,
            "hostname": fqdn,
            "state": request.state,
            "verified": proof,
            "suspended": suspended,
            "vhost": str(vhost),
            "document_root": str(document_root),
            "https_url": f"https://{fqdn}/",
            "sftp_access": sftp_state,
            "refusal_message": self.SUSPENDED_MARKER if suspended else "",
            "certificate": str(certificate),
        }

    def _verify_site_state(self, fqdn: str, certificate: Path, suspended: bool) -> str:
        """Le site répond-il vraiment ce qu'on vient d'écrire dans son vhost ?

        Le helper n'annonce pas une suspension sur la seule foi d'un fichier
        réécrit : il interroge le vhost (`--resolve` vers l'adresse de labo, donc
        sans dépendre du résolveur de l'hôte, et `--cacert` pour le certificat du
        site) et exige le statut attendu — `403` avec la page de refus en
        suspension, `200` sans elle au rétablissement.
        """
        expected = "403" if suspended else "200"
        result = self._run(
            "curl", "--silent", "--show-error", "--max-time", "10",
            "--resolve", f"{fqdn}:443:{self.config.server_ip}",
            "--cacert", str(certificate), "--write-out", "\n%{http_code}",
            f"https://{fqdn}/")
        page, _, status = result.rpartition("\n")
        status = status.strip()
        if status != expected:
            # Un 404 en suspension n'est pas un refus : c'est un `DocumentRoot`
            # absent, donc un message que le visiteur ne lit pas. Le diagnostic
            # est donné ici pour ne pas avoir à relire le vhost à la main.
            detail = ""
            if suspended and status == "404":
                detail = (" A 404 means Apache did not resolve the refusal document root: "
                          f"check that {self.config.web_root.parent / self.SUSPENDED_ROOT} exists.")
            raise ProvisioningError(
                f"The vhost of {fqdn} answered {status or 'nothing'} instead of {expected}: "
                f"the {'suspension' if suspended else 'reactivation'} could not be proven."
                + detail)
        if suspended and self.SUSPENDED_MARKER not in page:
            raise ProvisioningError(
                "The refusal page was not served: the suspension is not proven to the visitor.")
        if not suspended and self.SUSPENDED_MARKER in page:
            raise ProvisioningError(
                "The site still serves the suspension page after reactivation.")
        return f"HTTPS {status} vérifié sur {fqdn}"

    def _configure_sftp_access(self, user: str, chroot: Path, *, start: str = "/public") -> None:
        """Ouvre un accès SFTP confiné au répertoire de chroot du client."""
        path = self.config.ssh_config
        if not self.dry_run and not path.is_file():
            raise ProvisioningError(
                "Configured sshd config is missing; refusing to manage tenant SFTP access."
            )
        if not self.dry_run:
            ownership = self._run("stat", "-c", "%u:%a", str(chroot))
            try:
                uid, mode = ownership.strip().split(":", 1)
                mode_value = int(mode, 8)
            except ValueError as error:
                raise ProvisioningError(
                    "Cannot verify the tenant chroot ownership; SFTP access refused."
                ) from error
            if uid != "0" or mode_value & 0o022:
                raise ProvisioningError(
                    "SFTP chroot directory must be root-owned and not group/world writable."
                )
        original = "" if self.dry_run else path.read_text(encoding="utf-8")
        head, region = self._split_sftp_region(original)
        blocks = self._parse_sftp_region(region)
        blocks[user] = self._sftp_block(user, chroot, start)
        self._write_sftp_region(path, head, blocks, original)

    def _revoke_sftp_access(self, user: str) -> None:
        """Retire le bloc `Match User` du client : son accès SFTP est fermé.

        La suspension d'un service doit fermer l'accès aux fichiers, pas seulement
        le site : sans ce retrait, le client continuerait de téléverser dans son
        espace pendant la suspension. Le bloc est reconstruit à l'identique au
        retour à `actif` (`_configure_sftp_access`), sans changer le mot de passe.
        """
        path = self.config.ssh_config
        if not self.dry_run and not path.is_file():
            raise ProvisioningError(
                "Configured sshd config is missing; refusing to leave tenant SFTP access open.")
        original = "" if self.dry_run else path.read_text(encoding="utf-8")
        head, region = self._split_sftp_region(original)
        blocks = self._parse_sftp_region(region)
        if user not in blocks:
            return
        del blocks[user]
        self._write_sftp_region(path, head, blocks, original)

    @staticmethod
    def _sftp_block(user: str, chroot: Path, start: str) -> str:
        return (
            f"Match User {user}\n"
            f"    ChrootDirectory {chroot}\n"
            f"    ForceCommand internal-sftp -d {start}\n"
            "    PasswordAuthentication yes\n"
            "    AllowTcpForwarding no\n"
            "    AllowAgentForwarding no\n"
            "    X11Forwarding no\n"
            "    PermitTTY no\n"
            "    PermitTunnel no\n"
        )

    def _write_sftp_region(self, path: Path, head: str, blocks: dict[str, str],
                           original: str) -> None:
        """Écrit le bloc managé, le valide par `sshd -t`, puis recharge sshd.

        Un `sshd_config` invalide bloquerait toutes les connexions de l'hôte : en
        cas de refus, le fichier d'origine est remis en place avant de propager.
        """
        region = (SFTP_REGION_BEGIN + "\n"
                  + "\n".join(blocks[name] for name in sorted(blocks))
                  + SFTP_REGION_END + "\n")
        self._write(path, head + region, 0o644)
        try:
            self._run("sshd", "-t")
        except ProvisioningError:
            if not self.dry_run:
                self._write(path, original, 0o644)
            raise
        self._run("systemctl", "reload", "ssh")

    @staticmethod
    def _split_sftp_region(text: str) -> tuple[str, str]:
        """Sépare le fichier sshd du bloc managé (les blocs `Match` restent en fin)."""
        if SFTP_REGION_BEGIN not in text:
            head = text if text.endswith("\n") or not text else text + "\n"
            return head, ""
        before, tail = text.split(SFTP_REGION_BEGIN, 1)
        if SFTP_REGION_END not in tail:
            raise ProvisioningError("Managed SFTP region in sshd config is not terminated.")
        region, after = tail.split(SFTP_REGION_END, 1)
        if after.strip():
            raise ProvisioningError(
                "The managed SFTP region must stay at the end of the sshd config."
            )
        head = before.rstrip("\n")
        head = (head + "\n") if head else ""
        return head, region

    @staticmethod
    def _parse_sftp_region(region: str) -> dict[str, str]:
        blocks: dict[str, str] = {}
        current: str | None = None
        buffer: list[str] = []
        for line in region.splitlines():
            if line.startswith("Match User "):
                if current is not None:
                    blocks[current] = "\n".join(buffer) + "\n"
                current = line[len("Match User "):].strip()
                # Le suffixe `b` désigne le compte de sauvegarde du client : il vit
                # dans la même région managée, donc il doit être reconnu ici, sinon
                # un second client (ou une reprise) échouerait sur son propre bloc.
                if not re.fullmatch(r"saec[0-9]+s[0-9]+(?:m[1-9][0-9]*|b)?", current):
                    raise ProvisioningError("Unexpected account in the managed SFTP region.")
                buffer = [line]
                continue
            if current is not None and line.strip():
                buffer.append(line)
        if current is not None:
            blocks[current] = "\n".join(buffer) + "\n"
        return blocks

    def describe_backup_space(self, request: ProvisionRequest) -> dict[str, object]:
        """Décrit l'espace de sauvegarde d'un service — lecture seule, aucun secret.

        Cahier des charges §4.2 : le client doit accéder à *son* espace. L'espace
        vit sous `/var/backups/sae/clients/<compte>` en `0700 root`, donc lisible
        par le seul helper : l'interface ne peut pas lire le disque elle-même, et
        ne doit pas en recevoir le chemin. Le compte est **dérivé** du couple
        (client, service) comme partout ailleurs : l'appelant ne fournit jamais de
        chemin, et un identifiant d'un autre client ne peut pas désigner son espace.

        Un espace absent n'est pas une erreur : c'est `present: false`, pour que
        l'interface distingue « aucune sauvegarde encore » d'un helper en échec.
        Aucun nom de fichier n'est renvoyé : seule la forme de l'instantané (date,
        nombre de fichiers, octets) est publiée, ce qui suffit à l'écran et reste
        inutile à qui voudrait cartographier le contenu du client.
        """
        self._require_root()
        account = self.username(request)
        space = self.config.backup_root / account
        snapshots: list[dict[str, object]] = []
        if space.is_dir():
            entries = sorted(
                (entry for entry in space.iterdir()
                 if entry.is_dir() and is_snapshot_name(entry.name)),
                key=lambda entry: entry.name,
                reverse=True,
            )
            for entry in entries[:BACKUP_SPACE_MAX_SNAPSHOTS]:
                files, total = self._tree_size(entry)
                snapshots.append({
                    "date": entry.name,
                    "files": files,
                    "bytes": total,
                    # Une arborescence tronquée est signalée : le total affiché
                    # serait sinon présenté comme exact alors qu'il est partiel.
                    "complete": files < BACKUP_SPACE_MAX_FILES,
                })
        return {
            "kind": "backup-space",
            "account": backup_account(account),
            "hosting_account": account,
            "present": space.is_dir(),
            "read_only": True,
            "retention_days": int(self.config.backup_retention_days),
            "latest": snapshots[0]["date"] if snapshots else None,
            "snapshots": snapshots,
        }

    @staticmethod
    def _tree_size(directory: Path) -> tuple[int, int]:
        """Nombre de fichiers et octets d'un instantané, bornés.

        La borne évite qu'un espace anormalement gros ne bloque le helper : au-delà,
        le compte s'arrête et `complete` passe à faux plutôt que de mentir sur un
        total partiel.
        """
        files = 0
        total = 0
        for root, _directories, names in os.walk(directory):
            for name in names:
                files += 1
                try:
                    total += os.lstat(os.path.join(root, name)).st_size
                except OSError:
                    continue
                if files >= BACKUP_SPACE_MAX_FILES:
                    return files, total
        return files, total

    def provision_local_domain(self, request: ProvisionRequest) -> dict[str, str]:
        self._require_root()
        fqdn = self._local_fqdn(request.local_name)
        self._add_local_dns(fqdn)
        return {"hostname": fqdn, "scope": "local-only"}

    def _add_local_dns(self, fqdn: str) -> None:
        zone = self.config.local_zone
        if not self.config.zone_file.is_file() and not self.dry_run:
            raise ProvisioningError("Configured BIND zone file does not exist; refusing to create a new zone implicitly.")
        if self.dry_run:
            self.commands.append(("named-checkzone", zone, str(self.config.zone_file)))
            self.commands.append(("rndc", "reload", zone))
            return
        old = self.config.zone_file.read_text(encoding="utf-8")
        if not re.search(r"(?m)^\s*\d{10}\s*;\s*serial\s*$", old):
            raise ProvisioningError("BIND zone has no supported 10-digit serial; refusing unsafe rewrite.")
        serial_match = re.search(r"(?m)^(\s*)(\d{10})(\s*;\s*serial\s*)$", old)
        assert serial_match is not None
        current = int(serial_match.group(2))
        new_serial = f"{current + 1:010d}"
        begin = "; BEGIN SAE managed local tenant records"
        end = "; END SAE managed local tenant records"
        record = f"{fqdn.removesuffix('.' + zone)} IN A {self.config.server_ip}"
        if begin in old and end in old:
            before, tail = old.split(begin, 1)
            managed, after = tail.split(end, 1)
            records = {line.strip() for line in managed.splitlines() if line.strip()}
            records.add(record)
            content = before + begin + "\n" + "\n".join(sorted(records)) + "\n" + end + after
        elif begin not in old and end not in old:
            content = old.rstrip() + f"\n{begin}\n{record}\n{end}\n"
        else:
            raise ProvisioningError("Incomplete managed BIND zone markers; refusing rewrite.")
        content = content[:serial_match.start(2)] + new_serial + content[serial_match.end(2):]
        self._write(self.config.zone_file, content, 0o640)
        self._run("named-checkzone", zone, str(self.config.zone_file))
        self._run("rndc", "reload", zone)

    def provision_database(self, request: ProvisionRequest) -> dict[str, str]:
        """Crée la base cliente et son compte SGBD sur le moteur commandé.

        Deux déclinaisons sont vendues au catalogue : `SGBD-MSQL` (MySQL/MariaDB)
        et `SGBD-PGSQL` (PostgreSQL). Le moteur vient de la requête validée et
        détermine le client utilisé (`mariadb`/`mysql` ou `psql`) et le SQL émis.
        """
        self._require_root()
        db_name = (
            self.config.test_database_name
            if self.config.test_mode
            else self.database_name(request)
        )
        assert db_name is not None
        user = self.username(request)
        secret_file = self.config.secret_root / f"{db_name}.json"
        secret: str
        if secret_file.is_file() and not self.dry_run:
            try:
                saved = json.loads(secret_file.read_text(encoding="utf-8"))
                secret = saved["password"]
                stored_user = saved.get("username")
            except (OSError, ValueError, KeyError, TypeError) as error:
                raise ProvisioningError("Stored tenant database secret is unreadable.") from error
            # Un secret existant n'est repris que par le compte qu'il nomme : sinon
            # le mot de passe d'un tenant serait réutilisé pour un autre. Cela arrive
            # sur la base de test partagée quand un canari interrompu a laissé son
            # secret derrière lui — l'exploitant nettoie avec nettoyer-canari.sh.
            if stored_user != user:
                raise ProvisioningError(
                    f"Stored database secret belongs to another account ({stored_user}); "
                    "refusing to reuse it.")
        else:
            secret = secrets.token_urlsafe(32)
        if self.config.test_mode:
            if db_name != "sae_prov_test":
                raise ProvisioningError("Test database target must be exactly sae_prov_test.")
        elif not re.fullmatch(r"sae_c[0-9]+_s[0-9]+", db_name):
            raise ProvisioningError("Invalid generated database identifier.")
        if not re.fullmatch(r"saec[0-9]+s[0-9]+", user):
            raise ProvisioningError("Invalid generated database user.")
        if not self.dry_run:
            secret_file.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            secret_file.write_text(json.dumps({"username": user, "password": secret}), encoding="utf-8")
            secret_file.chmod(0o600)
        if request.engine == "pgsql":
            self._provision_postgres_database(db_name, user, secret)
        else:
            # Values used as SQL identifiers are generated from validated numeric IDs;
            # the password alphabet is URL-safe and SQL-escaped as a literal.
            sql_secret = secret.replace("\\", "\\\\").replace("'", "\\'")
            sql = (
                f"CREATE DATABASE IF NOT EXISTS `{db_name}` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;\n"
                f"CREATE USER IF NOT EXISTS '{user}'@'localhost' IDENTIFIED BY '{sql_secret}';\n"
                f"ALTER USER '{user}'@'localhost' IDENTIFIED BY '{sql_secret}';\n"
                f"GRANT ALL PRIVILEGES ON `{db_name}`.* TO '{user}'@'localhost';\nFLUSH PRIVILEGES;\n"
            )
            self._run(self.config.database_cli, "--protocol=socket", "-uroot", input_text=sql)
        # The password is returned once to the trusted caller; it is never logged.
        return {"database": db_name, "username": user, "password": secret, "engine": request.engine}

    def _provision_postgres_database(self, db_name: str, user: str, secret: str) -> None:
        """Rôle et base PostgreSQL, en SQL paramétré par littéraux échappés.

        Les identifiants sont des noms générés à partir d'IDs numériques validés
        (`sae_c<client>_s<service>`, `saec<client>s<service>`), donc sans caractère
        exotique; ils sont malgré tout quotés. Le mot de passe est aléatoire URL-safe
        (pas de guillemet ni d'antislash) et échappé en littéral SQL.
        """
        if "'" in secret or "\\" in secret:
            raise ProvisioningError("Generated database secret contains unsupported characters.")
        if not re.fullmatch(r"sae_c[0-9]+_s[0-9]+", db_name) and not (
            self.config.test_mode and db_name == "sae_prov_test"
        ):
            raise ProvisioningError("Invalid generated database identifier.")
        # Debian authentifie `postgres` en peer sur la socket locale : psql est donc
        # exécuté sous le compte système `postgres` (runuser) plutôt qu'en root.
        psql = ("runuser", "-u", self.config.pgsql_runas, "--", self.config.pgsql_cli)
        # Rôle : créé s'il manque, mot de passe réaligné sinon (idempotent).
        role_sql = (
            "DO $$\n"
            "BEGIN\n"
            f"  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = '{user}') THEN\n"
            f'    CREATE ROLE "{user}" LOGIN PASSWORD \'{secret}\';\n'
            "  ELSE\n"
            f'    ALTER ROLE "{user}" WITH LOGIN PASSWORD \'{secret}\';\n'
            "  END IF;\n"
            "END\n"
            "$$;\n"
        )
        self._run(*psql, "-v", "ON_ERROR_STOP=1", "-d", "postgres", input_text=role_sql)
        # CREATE DATABASE ne connaît pas IF NOT EXISTS : vérifier le catalogue.
        exists = self._run(
            *psql, "-tA", "-d", "postgres",
            "-c", f"SELECT 1 FROM pg_database WHERE datname = '{db_name}'",
            check=False,
        )
        if not exists.strip():
            self._run(
                *psql, "-v", "ON_ERROR_STOP=1", "-d", "postgres", input_text=(
                    f'CREATE DATABASE "{db_name}" OWNER "{user}" ENCODING \'UTF8\' TEMPLATE template0;\n'
                ),
            )
        self._run(
            *psql, "-v", "ON_ERROR_STOP=1", "-d", "postgres", input_text=(
                f'GRANT ALL PRIVILEGES ON DATABASE "{db_name}" TO "{user}";\n'
            ),
        )
        # Depuis PostgreSQL 15, le schéma public n'est plus inscriptible par défaut.
        self._run(
            *psql, "-v", "ON_ERROR_STOP=1", "-d", db_name, input_text=(
                f'GRANT ALL ON SCHEMA public TO "{user}";\n'
            ),
        )

    def provision_mailbox(self, request: ProvisionRequest) -> dict[str, object]:
        self._require_root()
        user = self.username(request)
        domain = self.config.local_zone
        home = self.config.mail_root / user
        secret_file = self.config.secret_root / f"{user}.mail.json"
        existing = bool(self._run("getent", "passwd", user, check=False))
        password = "" if existing else secrets.token_urlsafe(32)
        if not self.dry_run:
            home.parent.mkdir(mode=0o755, parents=True, exist_ok=True)
            # Racine des boîtes : elle est traversée par chaque titulaire, qui est un
            # uid non privilégié et n'appartient pas au groupe root. En 0750 root:root,
            # personne ne pouvait atteindre sa propre boîte (ni le MDA lancé sous
            # l'identité du destinataire). Les boîtes elles-mêmes restent en 0700
            # `user:user`, donc rien n'est exposé. Le spool système `/var/mail`
            # (2775 root:mail chez Debian) n'est jamais modifié.
            if str(home.parent) != "/var/mail":
                self._run("chown", "root:root", str(home.parent))
                self._run("chmod", "755", str(home.parent))
            if secret_file.is_file():
                # Remove cleartext mailbox secrets left by older helper versions.
                secret_file.unlink()
        user = self._ensure_account(request, home)
        if not self.dry_run:
            maildir = home / "Maildir"
            for folder in (maildir, maildir / "cur", maildir / "new", maildir / "tmp"):
                folder.mkdir(mode=0o700, parents=True, exist_ok=True)
            self._run("chown", "-R", f"{user}:{user}", str(home))
        if not existing:
            self._run("chpasswd", input_text=f"{user}:{password}\n")
        if request.quota_mb:
            mb = str(request.quota_mb * 1024)
            self._run("setquota", "-u", user, mb, mb, "0", "0", "/")
        result: dict[str, object] = {
            "address": f"{user}@{domain}", "username": user,
            "mailbox_index": request.mailbox_index, "quota_mb": request.quota_mb,
        }
        if password:
            result["password"] = password
        return result

    def reset_mailbox_password(self, request: ProvisionRequest) -> dict[str, object]:
        self._require_root()
        user = self.username(request)
        home = self.config.mail_root / user
        if not self.dry_run:
            lookup = self._run("getent", "passwd", user, check=False)
            fields = lookup.strip().split(":")
            if len(fields) < 6 or fields[0] != user or fields[5] != str(home):
                raise ProvisioningError("Refusing to reset a mailbox without its expected system account and home.")
            maildir = home / "Maildir"
            if not maildir.is_dir() or maildir.is_symlink():
                raise ProvisioningError("Mailbox Maildir is missing or unsafe; password reset refused.")
        password = secrets.token_urlsafe(32)
        secret_file = self.config.secret_root / f"{user}.mail.json"
        if not self.dry_run:
            secret_file.unlink(missing_ok=True)
        self._run("chpasswd", input_text=f"{user}:{password}\n")
        return {
            "address": f"{user}@{self.config.local_zone}", "username": user,
            "mailbox_index": request.mailbox_index, "quota_mb": 1024,
            "password": password,
        }

    def provision(self, request: ProvisionRequest) -> dict[str, object]:
        if request.kind not in {"hosting", "database", "mailbox", "mailbox-password-reset",
                                "local-domain", "suspension", "backup-space"}:
            raise ProvisioningError("Unsupported provisioning kind.")
        # Ordre volontaire : le privilège d'abord (on ne sonde pas le système en
        # tant que simple utilisateur), puis la complétude des outils, et seulement
        # ensuite la moindre modification.
        self._require_root()
        # Avant toute sonde du système : une politique au repos ne fait rien
        # exécuter, sauf la lecture de l'espace de sauvegarde.
        require_enabled(request.kind, self.config.enabled)
        self._require_commands(request.kind)
        if request.kind == "hosting":
            return self.provision_hosting(request)
        if request.kind == "database":
            return self.provision_database(request)
        if request.kind == "mailbox":
            return self.provision_mailbox(request)
        if request.kind == "mailbox-password-reset":
            return self.reset_mailbox_password(request)
        if request.kind == "local-domain":
            return self.provision_local_domain(request)
        if request.kind == "suspension":
            return self.provision_suspension(request)
        if request.kind == "backup-space":
            return self.describe_backup_space(request)
        raise ProvisioningError("Unsupported provisioning kind.")


def main() -> int:
    """Root-only stdin/stdout protocol; no command-line arguments are accepted."""
    if len(os.sys.argv) != 1:
        print("arguments are not accepted", file=os.sys.stderr)
        return 2
    if os.geteuid() != 0:
        print("must run as root", file=os.sys.stderr)
        return 2
    try:
        payload = json.load(os.sys.stdin)
        request = ProvisionRequest.from_payload(payload)
        # `allow_disabled` : la lecture de l'espace de sauvegarde doit fonctionner
        # même au repos. Les écritures sont refusées plus loin, dans `provision()`.
        config = ProvisionConfig.from_file(allow_disabled=True)
        result = LocalTenantProvisioner(config).provision(request)
        json.dump({"ok": True, "resource": result}, os.sys.stdout)
        os.sys.stdout.write("\n")
        return 0
    except (ProvisioningError, OSError, ValueError, subprocess.SubprocessError) as error:
        print(str(error), file=os.sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
