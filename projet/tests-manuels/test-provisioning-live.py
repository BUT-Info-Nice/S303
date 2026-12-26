#!/usr/bin/env python3
"""Explicitly gated live canaries for a disposable lab host.

This script performs real system provisioning when all opt-ins and preflights pass.
It is never included in the safe test runner and must not be run on production.

Lab identity (IP published in the local zone) defaults to the disposable vbox
layout (192.168.56.10 / dataminer.sae.fr, or 100.64.0.4 on Headscale) and can be adapted to another isolated
lab host with SAE_LAB_IP / SAE_LAB_ZONE; the address must be configured on a local
interface, otherwise the suite refuses before any provisioning. The exact NAT
route of the vbox is only required when SAE_LAB_ALLOW_NAT_FREE is not "1".

On a host that also serves other things (site, mail, Docker), set
SAE_LAB_MODE=shared with SAE_LAB_SHARED_ACK=YES: pre-existing listeners outside
loopback/lab address are then reported instead of blocking, while the helper
guards, the lab address, the local DNS answer and the marker page stay
mandatory.
"""
from __future__ import annotations

import ctypes
import hashlib
import imaplib
import importlib.util
import ipaddress
import json
import os
import pwd
import re
import smtplib
import socket
import ssl
import subprocess
import sys
import tempfile
import traceback
from datetime import date
from pathlib import Path

HELPER = "/usr/local/sbin/sae-provision-customer"
POLICY = Path("/etc/sae/customer-provisioning.json")
DEFAULT_LAB_IP = "192.168.56.10"
DEFAULT_LAB_ZONE = "dataminer.sae.fr"
# Renseignés par preflight() : IP et zone réellement utilisées par les canaris.
LAB_IP = DEFAULT_LAB_IP
LAB_ZONE = DEFAULT_LAB_ZONE
TEST_DB = "sae_prov_test"
CONFIRM_TOKEN = "I_CONFIRM_REAL_PROVISIONING_ON_DISPOSABLE_VBOX"
# Exigences chiffrées du cahier des charges (§4.7) : elles se mesurent.
SMTP_MESSAGE_LIMIT = 5 * 1024 * 1024       # 5 Mo par message
DOVECOT_MAILBOX_LIMIT_KIB = 1024 * 1024    # 1 Go par boîte
# Limite de test du plugin Dovecot : la même règle que le 1 Go de l'hôte, en
# plus petit, pour prouver le refus sans écrire un gigaoctet sur la VM.
CANARY_QUOTA_RULE = "*:storage=2M"
QUOTA_PROBE_SUBJECT = "sae canary quota probe"
# Ligne `doveadm quota get` : nom du quota (avec espaces), type, valeur, limite, %.
QUOTA_ROW = re.compile(r"^(?P<name>.+?)\s+(?P<type>STORAGE|MESSAGE)\s+"
                      r"(?P<value>\S+)\s+(?P<limit>\S+)(?:\s+\S+)?$")


class LiveTestError(RuntimeError):
    pass


def command(args: list[str], *, input_text: str | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(args, input=input_text, text=True, capture_output=True, check=False)


def require(condition: bool, message: str) -> None:
    if not condition:
        raise LiveTestError(message)


def require_command_ok(args: list[str], message: str, *, input_text: str | None = None) -> str:
    result = command(args, input_text=input_text)
    require(result.returncode == 0, message)
    return result.stdout.strip()


def call_helper(request: dict[str, object]) -> dict[str, object]:
    result = command(
        ["sudo", "-n", "-u", "www-data", "sudo", "-n", HELPER],
        input_text=json.dumps(request, separators=(",", ":")) + "\n",
    )
    if result.returncode != 0:
        # stderr ne contient qu'un message d'erreur (les secrets ne sortent que par
        # le JSON de succès sur stdout, lui seul reste masqué).
        detail = " ".join((result.stderr or "").split())[:500] or "(stderr vide)"
        raise LiveTestError(
            f"helper rejected/failed a live canary (exit {result.returncode}); "
            f"stderr: {detail}; stdout withheld (credentials)"
        )
    try:
        response = json.loads(result.stdout)
    except ValueError as error:
        raise LiveTestError("helper returned invalid JSON; output withheld") from error
    require(response.get("ok") is True and isinstance(response.get("resource"), dict),
            "helper did not return a successful resource response")
    return response["resource"]


def parse_listing(text: str) -> set[str]:
    """Entrées d'un listing `curl --list-only`.

    Le serveur SFTP renvoie `.` et `..` pour tout `opendir` : ce sont les entrées
    synthétiques de la session, pas du contenu, donc elles sont écartées.
    """
    return {line.strip() for line in text.splitlines()
            if line.strip() and line.strip() not in {".", ".."}}


def document_root_mode_problem(mode: int) -> str | None:
    """Vérifie les propriétés du répertoire publié, pas une chaîne littérale.

    Le répertoire porte une ACL nommée pour www-data ; sur un système de fichiers
    POSIX ACL, les bits de groupe rendus par `stat %a` sont alors le **mask** de
    l'ACL, d'où un affichage `2770` là où le helper pose `chmod 2750`. Ce qui doit
    rester vrai : setgid, propriétaire rwx, aucun droit pour les autres, groupe ou
    mask r-x/rwx.
    """
    if not mode & 0o2000:
        return "document root is not setgid (expected 2xxx)"
    if (mode & 0o700) != 0o700:
        return "document root owner lacks rwx"
    if mode & 0o007:
        return "document root is accessible to other users"
    if (mode & 0o070) not in {0o050, 0o070}:
        return "document root group/mask is neither r-x nor rwx"
    return None


def lab_identity(config: dict[str, object]) -> tuple[str, str]:
    """Identité du labo : la politique root fait foi, SAE_LAB_* ne peut que la confirmer."""
    policy_address = str(config.get("server_ip") or "")
    policy_zone = str(config.get("local_zone") or "").rstrip(".").lower()
    if os.environ.get("SAE_LAB_IP") and policy_address and os.environ["SAE_LAB_IP"] != policy_address:
        raise LiveTestError(
            "SAE_LAB_IP differs from the root-owned server_ip; align the policy instead"
        )
    if os.environ.get("SAE_LAB_ZONE") and policy_zone \
            and os.environ["SAE_LAB_ZONE"].rstrip(".").lower() != policy_zone:
        raise LiveTestError(
            "SAE_LAB_ZONE differs from the root-owned local_zone; align the policy instead"
        )
    address = os.environ.get("SAE_LAB_IP") or policy_address
    try:
        ipaddress.ip_address(address)
    except ValueError as error:
        raise LiveTestError(
            "server_ip (policy) or SAE_LAB_IP must be a valid IP address"
        ) from error
    zone = (os.environ.get("SAE_LAB_ZONE") or str(config.get("local_zone") or "")).rstrip(".").lower()
    labels = zone.split(".")
    if (re.fullmatch(r"[a-z0-9](?:[a-z0-9.-]{0,251}[a-z0-9])?", zone) is None
            or ".." in zone
            or any(not label or len(label) > 63 for label in labels)):
        raise LiveTestError("local_zone (policy) or SAE_LAB_ZONE must be a valid DNS zone")
    return address, zone


def require_local_address(address: str) -> None:
    """Refuse de continuer si l'IP du labo n'est pas portée par cette machine."""
    listing = require_command_ok(["ip", "-o", "addr", "show"], "cannot inspect local addresses")
    require(any(f" {address}/" in line for line in listing.splitlines()),
            f"{address} is not assigned to a local interface; wrong host for the lab canaries")


def assert_dns(fqdn: str) -> None:
    answer = require_command_ok(["dig", "+short", f"@{LAB_IP}", fqdn, "A"],
                                f"DNS lookup failed for {fqdn}")
    require(answer.splitlines() == [LAB_IP], f"DNS answer for {fqdn} was not exactly {LAB_IP}")


def managed_sftp_block(text: str, user: str) -> str:
    """Corps du bloc `Match User <user>` de la région managée (vide si absent).

    La comparaison porte sur la ligne entière : `saec81s7b` ne doit pas être
    confondu avec `saec81s7` quand on vérifie les deux accès du même client.
    """
    marker = f"Match User {user}"
    lines = text.splitlines()
    for index, line in enumerate(lines):
        if line.strip() != marker:
            continue
        body: list[str] = []
        for following in lines[index + 1:]:
            if following.startswith("Match User ") or following.startswith("#"):
                break
            body.append(following)
        return "\n".join(body)
    return ""


def require_root_path(path: Path, flag: str, message: str) -> None:
    require_command_ok(["sudo", "test", flag, str(path)], message)


def require_root_absent(path: Path, message: str) -> None:
    result = command(["sudo", "test", "!", "-e", str(path)])
    require(result.returncode == 0, f"{message}: {path}")


def quota_overflow_problem(returncode: int, size: int, stderr: str, limit_bytes: int) -> str | None:
    """Motif de refus d'un dépassement de quota, ou None si le comportement est correct.

    Attendu : l'écriture échoue avec une erreur de quota et le fichier reste sous la
    limite (marge de 2 Mio pour les blocs partiels).
    """
    if returncode == 0:
        return "writing past the mailbox quota succeeded"
    if "quota" not in stderr.lower():
        return f"the refusal was not reported as a quota error: {stderr[:160]!r}"
    if size > limit_bytes + 2 * 1024 * 1024:
        return f"the probe file reached {size} bytes, beyond the {limit_bytes}-byte limit"
    return None


def policy_text(config: dict[str, object], key: str, default: str) -> str:
    """Valeur textuelle d'une politique, en retombant sur le défaut si la clé vaut null.

    Une clé absente **et** une clé présente à `null` doivent donner le défaut :
    `dict.get` ne couvre que le premier cas, et le second faisait chercher des
    chemins sous `None/...` sans que rien ne le signale.
    """
    value = config.get(key)
    return default if value is None or value == "" else str(value)


def policy_path(config: dict[str, object], key: str, default: str) -> Path:
    return Path(policy_text(config, key, default))


def https_page(fqdn: str, certificate: Path) -> tuple[str, str]:
    """(statut, corps) de la page d'accueil servie en HTTPS par le site du labo.

    Sans `--fail` : une suspension répond `403`, et c'est précisément le statut
    qu'on veut lire au lieu d'une erreur `curl`.
    """
    result = command(["curl", "--silent", "--show-error", "--max-time", "10",
                      "--resolve", f"{fqdn}:443:{LAB_IP}", "--cacert", str(certificate),
                      "--write-out", "\n%{http_code}", f"https://{fqdn}/"])
    page, _, status = result.stdout.rpartition("\n")
    return status.strip(), page


def redirect_problem(status: str, target: str, fqdn: str) -> str | None:
    """Motif de refus de la redirection HTTP → HTTPS, ou None si elle est correcte."""
    if status.strip() != "301":
        return f"http answered {status.strip() or 'aucun statut'} instead of 301"
    if target.strip().rstrip("/") != f"https://{fqdn}":
        return f"http redirected to {target.strip() or 'nowhere'} instead of https://{fqdn}/"
    return None


def certificate_san_problem(openssl_output: str, fqdn: str) -> str | None:
    """Le certificat doit couvrir le nom du site, sinon le HTTPS est un faux-semblant."""
    if f"DNS:{fqdn}" not in openssl_output:
        return f"certificate does not cover {fqdn}: {' '.join(openssl_output.split())[:200]!r}"
    return None


def path_chain(path: Path) -> list[Path]:
    """Composants de `path`, du plus haut au plus bas, pour localiser un refus d'accès."""
    return list(reversed([path, *path.parents]))


def port_listening(host: str, port: int, timeout: float = 3.0) -> bool:
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False


def unverified_tls_context() -> ssl.SSLContext:
    """Le labo se sert de certificats auto-signés : on teste le mot de passe, pas la PKI."""
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    context.check_hostname = False
    context.verify_mode = ssl.CERT_NONE
    return context


def imap_login(host: str, usernames: list[str], password: str) -> tuple[str, str]:
    """Ouvre une session IMAP authentifiée ; renvoie (utilisateur accepté, note).

    Essaie les ports 993 (TLS implicite) puis 143 (STARTTLS, si le port écoute) et
    les deux formes de login usuelles (compte local, adresse complète) : le nom
    d'utilisateur accepté par Dovecot dépend de `auth_username_format`, qui n'est pas
    du ressort du provisioning. Aucune session ouverte par cette fonction ne sert
    ensuite : elle est refermée immédiatement.
    """
    failures: list[str] = []
    for port, implicit in ((993, True), (143, False)):
        if not port_listening(host, port):
            failures.append(f"{port}: port fermé")
            continue
        for username in usernames:
            client = None
            note = ""
            try:
                if implicit:
                    client = imaplib.IMAP4_SSL(host, port, ssl_context=unverified_tls_context(),
                                               timeout=10)
                else:
                    client = imaplib.IMAP4(host, port, timeout=10)
                    client.starttls(unverified_tls_context())
                client.login(username, password)
                try:
                    client.select("INBOX", readonly=True)
                except imaplib.IMAP4.error as error:
                    note = f" INBOX non sélectionnable ({error})"
                return username, f"port {port}{note}"
            except (imaplib.IMAP4.error, OSError, ssl.SSLError) as error:
                failures.append(f"{port} as {username}: {error}")
            finally:
                if client is not None:
                    try:
                        client.logout()
                    except (imaplib.IMAP4.error, OSError):
                        pass
    raise LiveTestError(
        "mailbox IMAP login failed with the initial password "
        f"({'; '.join(failures)[:400] or 'aucun port IMAP joignable'})")


def smtp_submission_login(host: str, usernames: list[str], password: str) -> str | None:
    """Authentifie l'envoi sur le port de soumission, ou None s'il n'est pas offert."""
    for port in (587, 465):
        if not port_listening(host, port):
            continue
        last: object = "aucune tentative"
        last_user = last_port = "?"
        for username in usernames:
            client = None
            try:
                if port == 465:
                    client = smtplib.SMTP_SSL(host, port, timeout=10,
                                              context=unverified_tls_context())
                else:
                    client = smtplib.SMTP(host, port, timeout=10)
                    client.starttls(context=unverified_tls_context())
                client.login(username, password)
                return f"port {port} as {username}"
            except (smtplib.SMTPException, OSError, ssl.SSLError) as error:
                last = error
                last_user = username
                last_port = port
            finally:
                if client is not None:
                    try:
                        client.quit()
                    except (smtplib.SMTPException, OSError):
                        pass
        raise LiveTestError(
            f"SMTP submission login failed on port {last_port} as {last_user}: {last}")
    return None


def smtp_error_text(value: object) -> str:
    """Réponse SMTP en clair : `smtplib` la rend en octets."""
    if isinstance(value, bytes):
        return value.decode("utf-8", "replace").strip()
    return str(value).strip()


def postfix_message_size_limit() -> int | None:
    """Valeur active de `message_size_limit`, lue à Postfix et non au dépôt.

    `postconf` répond la configuration en cours, pas le fichier du dépôt : c'est la
    seule lecture qui dit ce que le serveur applique vraiment.
    """
    for prefix in (["sudo", "-n"], []):
        try:
            result = command([*prefix, "postconf", "-h", "message_size_limit"])
        except OSError:
            continue
        text = (result.stdout or "").strip()
        if result.returncode == 0 and text.isdigit():
            return int(text)
    return None


def smtp_oversized_refusal(host: str, usernames: list[str], password: str,
                           limit_bytes: int) -> str | None:
    """Soumet un message au-delà de la limite et renvoie le refus SMTP observé.

    None si aucun port de soumission n'écoute. Une acceptation lève : la limite ne
    serait alors qu'une ligne de configuration. Le refus peut arriver à `MAIL FROM`
    (Postfix lit le paramètre `SIZE` que `smtplib` ajoute quand le serveur
    l'annonce) ou à la fin de `DATA` : les deux sont des refus.
    """
    size = limit_bytes + 1024 * 1024
    payload = "x" * size
    for port in (587, 465):
        if not port_listening(host, port):
            continue
        for username in usernames:
            client = None
            try:
                if port == 465:
                    client = smtplib.SMTP_SSL(host, port, timeout=120,
                                              context=unverified_tls_context())
                else:
                    client = smtplib.SMTP(host, port, timeout=120)
                    client.starttls(context=unverified_tls_context())
                client.login(username, password)
                message = (f"From: {username}\nTo: {username}\n"
                           f"Subject: sae canary oversized message\n\n{payload}\n")
                client.sendmail(username, [username], message)
            except smtplib.SMTPDataError as error:
                return f"{error.smtp_code} {smtp_error_text(error.smtp_error)}"
            except smtplib.SMTPSenderRefused as error:
                return f"{error.smtp_code} {smtp_error_text(error.smtp_error)}"
            except smtplib.SMTPRecipientsRefused as error:
                raise LiveTestError(
                    "the oversized message was refused at RCPT, before the body: "
                    f"{error.recipients}") from error
            except (smtplib.SMTPException, OSError, ssl.SSLError) as error:
                raise LiveTestError(
                    f"oversized submission on {port} as {username} ended without an "
                    f"SMTP refusal: {error}") from error
            else:
                raise LiveTestError(
                    f"SMTP accepted a message of {size} bytes although "
                    f"message_size_limit is {limit_bytes} bytes")
            finally:
                if client is not None:
                    try:
                        client.quit()
                    except (smtplib.SMTPException, OSError):
                        pass
    return None


def dovecot_quota_table(user: str, rule: str | None = None) -> str:
    """Table `doveadm quota get` de la boîte (vide si la commande échoue).

    `rule` impose une règle de quota à cette seule invocation (`-o`), sans toucher
    à la configuration de l'hôte ni recharger Dovecot.
    """
    args = ["sudo", "-n", "doveadm"]
    if rule:
        args += ["-o", f"plugin/quota_rule={rule}"]
    result = command([*args, "quota", "get", "-u", user])
    if result.returncode != 0:
        detail = " ".join((result.stderr or "").split())[:200] or "(stderr vide)"
        raise LiveTestError(f"cannot read the Dovecot quota of {user}: {detail}")
    return result.stdout or ""


def dovecot_quota_limit_from_table(table: str) -> int | None:
    """Limite STORAGE (Kio) d'une table `doveadm quota get`, ou None.

    Le nom du quota vient de la configuration (`quota = maildir:User quota`) et
    contient une espace : `split()` sur toute la ligne décale les colonnes. La
    ligne est donc lue par son type, et la limite est le champ qui le suit de deux
    rangs. Une limite illimitée s'affiche `-` : la rendre None plutôt que 0 évite
    de confondre « pas de plafond » avec « plafond nul ».
    """
    for line in table.splitlines():
        match = QUOTA_ROW.search(line.strip())
        if match and match.group("type") == "STORAGE":
            limit = match.group("limit")
            return int(limit) if limit.isdigit() else None
    return None


def dovecot_save_probe(user: str, size: int, rule: str | None = None):
    """Écrit un message de `size` octets dans la boîte par `doveadm save`.

    Passe par la même chaîne que la livraison (plugin quota compris) : écrire un
    fichier dans le `Maildir` ne prouverait rien. Le sujet est reconnaissable pour
    retirer la sonde ensuite.
    """
    args = ["sudo", "-n", "doveadm"]
    if rule:
        args += ["-o", f"plugin/quota_rule={rule}"]
    message = f"Subject: {QUOTA_PROBE_SUBJECT}\n\n{'x' * size}\n"
    return command([*args, "save", "-u", user], input_text=message)


def quota_limits(table: str, user: str) -> list[str] | None:
    """Limites souple/stricte (blocs de 1 Kio) d'un utilisateur dans `repquota -u`.

    `repquota` aligne les noms sur une colonne fixe. Un nom plus long que cette
    colonne colle l'indicateur de dépassement au nom (`saec9094s7020b--`) : la
    comparaison stricte au premier champ renvoyait alors « aucune limite » pour le
    compte de sauvegarde, alors que son quota était bien posé. Le suffixe composé
    uniquement de `+`/`-` est donc détaché avant comparaison.
    """
    for line in table.splitlines():
        fields = line.split()
        if not fields:
            continue
        name = fields[0]
        if name == user:
            values = fields[1:]
            # Indicateur de dépassement seul (`--`, `+`…), parfois absent : écarté.
            if values and not values[0].lstrip("+-").isdigit():
                values = values[1:]
            return values[1:3]
        suffix = name[len(user):] if name.startswith(user) else ""
        if suffix and set(suffix) <= {"+", "-"}:
            # Indicateur collé au nom : `used`, puis les limites.
            return fields[2:4]
    return None


def quota_user_limits(output: str) -> list[str] | None:
    """Limites lues dans `quota -u <user>` (interrogation par utilisateur).

    Le nom n'y est pas mis en colonne : c'est une mesure indépendante de la mise
    en forme de `repquota`, utile pour distinguer « quota absent » de « nom collé
    à l'indicateur ».
    """
    for line in output.splitlines():
        fields = line.split()
        if fields and fields[0].startswith("/"):
            # `<système> <blocs utilisés> <souple> <stricte> …` : les limites suivent.
            return fields[2:4]
    return None


def quota_probe():
    """Charge `sonde-quotactl.py` (même dossier) et rend son module."""
    path = Path(__file__).with_name("sonde-quotactl.py")
    spec = importlib.util.spec_from_file_location("sonde_quotactl", path)
    if spec is None or spec.loader is None:
        raise LiveTestError(f"cannot load the quota probe from {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def quota_matches(observed: list[str] | None, blocks: str) -> bool:
    """La limite observée vaut-elle `blocks` blocs de 1 Kio ?

    Deux écritures possibles pour la même limite : `51200` (blocs de 1 Kio, ce que
    rend ce noyau) ou `52428800` (octets). Une limite fausse serait 1024 fois plus
    grande ou plus petite et resterait refusée.
    """
    if not observed or len(observed) != 2:
        return False
    return list(observed) in ([blocks, blocks], [str(int(blocks) * 1024)] * 2)


def kernel_quota(user: str) -> list[str] | None:
    """Limites relues par le noyau (`quotactl`), sans passer par les commandes.

    Sur cet hôte, `repquota` et `quota -u` répondent « no limited resources used »
    alors que la limite contraint l'écriture (arrêt à 50 Mio, 26/12/2026) : les
    commandes lisent un état qui ne reflète pas les limites en mémoire. La lecture
    du noyau, elle, est celle que le noyau applique — c'est donc elle qui fait foi
    ici, les commandes ne servant que de preuve secondaire.
    """
    try:
        uid = pwd.getpwnam(user).pw_uid
    except KeyError:
        return None
    module = quota_probe()
    device = module.device_for("/")
    dqblk = module.Dqblk()
    code, _ = module.quotactl(module.Q_GETQUOTA, device, uid, ctypes.byref(dqblk))
    if code != 0:
        return None
    if dqblk.dqb_bsoftlimit == 0 and dqblk.dqb_bhardlimit == 0:
        return None
    # Le noyau compte en blocs de 1 Kio (mesuré par `sonde-quotactl.py --unites`) :
    # 51200 vaut 50 Mio. Diviser ici donnerait 50 et ferait refuser un quota juste.
    return [str(dqblk.dqb_bsoftlimit), str(dqblk.dqb_bhardlimit)]


def sync_quotas() -> None:
    """Force l'écriture des limites en mémoire avant toute mesure.

    `/` est monté avec l'option `quota` (quotas journalisés) sur `sae-server` : les
    limites posées par `setquota` vivent en mémoire et ne rejoignent
    `/aquota.user` qu'au fil de l'eau. Le 26/12/2026, `repquota` et `quota -u`
    répondaient « no limited resources used » alors qu'une écriture réelle
    s'arrêtait pile à 50 Mio (« sda1: write failed, user block limit reached »).
    Mesurer sans synchroniser, c'est mesurer un cache : d'où cet appel, fait une
    fois avant les lectures, et ignoré si le binaire est absent.
    """
    result = command(["sudo", "quotasync", "-u", "/"])
    if result.returncode:
        print("INFO: quotasync indisponible ou en échec : les mesures de quota "
              "peuvent ne pas refléter les limites appliquées")


def quota_for_user(user: str) -> tuple[list[str] | None, str]:
    """`quota_user_limits` exécuté par `sudo quota -u <user>`, avec sa preuve."""
    result = command(["sudo", "quota", "-u", user])
    detail = " ".join((result.stdout + result.stderr).split())[:300]
    if result.returncode:
        return None, detail or f"quota -u a échoué (exit {result.returncode})"
    return quota_user_limits(result.stdout), detail


def mailbox_password_state(user: str) -> str:
    """`set` si /etc/shadow porte un vrai hachage ; le hachage n'est jamais exposé."""
    result = command(["sudo", "getent", "shadow", user])
    fields = (result.stdout or "").strip().split(":")
    if result.returncode != 0 or len(fields) < 2 or fields[0] != user:
        return "missing"
    hashed = fields[1]
    return "set" if hashed.startswith("$") and len(hashed) > 20 else "locked"


def require_root_secret_mode(path: Path, mode: str, message: str) -> None:
    observed = require_command_ok(["sudo", "stat", "-c", "%u:%a", str(path)], message)
    require(observed == f"0:{mode}", message)


def policy_permission_problem(owner: str, mode: str) -> str | None:
    """Motif de refus si la politique n'est pas `root:root 0600`, sinon None.

    Le couple propriétaire/mode est lu par `sudo stat`, jamais par un `stat`
    local : `/etc/sae` est en 0700, donc un `stat` non privilégié sur la politique
    lève `PermissionError` — précisément quand la politique est correctement
    protégée. Constaté le 26/12/2026 : le canari rendait `FAILED: PermissionError`
    sans un mot d'explication et il a fallu un run entier pour localiser.
    """
    if owner.strip() != "0":
        return f"root-owned helper policy has owner uid {owner.strip()} instead of 0"
    observed = mode.strip()
    if observed.lstrip("0") != "600" or not observed.isdigit():
        return f"root-owned helper policy has mode {observed} instead of 0600"
    return None


def root_config() -> dict[str, object]:
    result = command(["sudo", "-n", "stat", "-c", "%u %a", str(POLICY)])
    if result.returncode != 0:
        detail = " ".join((result.stderr or "").split())[:200] or "(stderr vide)"
        raise LiveTestError(f"cannot inspect the root-owned helper policy {POLICY}: {detail}")
    fields = (result.stdout or "").split()
    require(len(fields) == 2,
            f"unexpected stat output for the helper policy: {(result.stdout or '').strip()!r}")
    problem = policy_permission_problem(fields[0], fields[1])
    require(problem is None, problem or "")
    reader = "import json,sys; c=json.load(open(sys.argv[1], encoding='utf-8')); " \
             "print(json.dumps({k:c.get(k) for k in ('enabled','server_ip','local_zone','test_mode','test_database_name','zone_file','web_root','apache_sites','secret_root','mail_root','tls_root')}))"
    output = require_command_ok(["sudo", "python3", "-c", reader, str(POLICY)],
                                "cannot safely read root-owned helper policy")
    data = json.loads(output)
    require(data.get("enabled") is True, "live canaries require an explicit enabled=true policy")
    require(bool(data.get("server_ip")), "server_ip must be set in the root-owned policy")
    require(bool(data.get("local_zone")), "local_zone must be set in the root-owned policy")
    require(data.get("test_mode") is True and data.get("test_database_name") == TEST_DB,
            "database test mode must target exactly sae_prov_test")
    return data


def parse_ids() -> tuple[int, int, str]:
    try:
        client_id = int(os.environ["SAE_LIVE_CLIENT_ID"])
        service_id = int(os.environ["SAE_LIVE_SERVICE_ID"])
        label = os.environ["SAE_LIVE_LABEL"]
    except (KeyError, ValueError) as error:
        raise LiveTestError("set numeric SAE_LIVE_CLIENT_ID/SERVICE_ID and a unique SAE_LIVE_LABEL") from error
    require(1 <= client_id <= 2_000_000_000 and 1 <= service_id <= 2_000_000_000,
            "live IDs are outside the helper's accepted range")
    require(re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,50}[a-z0-9])?", label) is not None,
            "SAE_LIVE_LABEL must be a unique lowercase DNS label")
    return client_id, service_id, label


def preflight() -> tuple[dict[str, object], int, int, str]:
    require(os.environ.get("SAE_RUN_REAL_PROVISIONING") == "YES",
            "live provisioning is opt-in; set SAE_RUN_REAL_PROVISIONING=YES only after approval")
    require(os.environ.get("SAE_LIVE_CONFIRM") == CONFIRM_TOKEN,
            "explicit confirmation token missing; see README before any live run")
    require(os.environ.get("SAE_SNAPSHOT_CONFIRMED") == "YES",
            "confirm a disposable-VM snapshot exists with SAE_SNAPSHOT_CONFIRMED=YES")

    require_command_ok(["sudo", "-n", "true"], "run `sudo -v` before the live suite to cache authorization")
    config = root_config()
    client_id, service_id, label = parse_ids()

    require_command_ok(["sudo", "test", "-x", HELPER], "installed root helper is missing")
    source_module = Path(__file__).resolve().parents[2] / "sae_provision" / "customer_resources.py"
    source_digest = hashlib.sha256(source_module.read_bytes()).hexdigest()
    installed_digest = require_command_ok(
        ["sudo", "sha256sum", "/usr/local/lib/sae-python/sae_provision/customer_resources.py"],
        "installed helper runtime module is missing",
    ).split()[0]
    require(installed_digest == source_digest,
            "installed helper runtime is stale; refresh it with "
            "`sudo python3 -m sae_provision.setup_server.cli --install-customer-provisioner-only` "
            "(the installer never overwrites an existing policy)")
    for service in ("mariadb", "named", "apache2", "postfix", "dovecot"):
        require(command(["systemctl", "is-active", "--quiet", service]).returncode == 0,
                f"required service is not active: {service}; no live calls made")
    global LAB_IP, LAB_ZONE
    LAB_IP, LAB_ZONE = lab_identity(config)
    require_local_address(LAB_IP)
    routes = require_command_ok(["ip", "route"], "cannot inspect routes")
    if os.environ.get("SAE_LAB_ALLOW_NAT_FREE") == "1":
        require(any(line.startswith("default") for line in routes.splitlines()),
                "no default route on this host")
    else:
        require("default via 10.0.2.2 dev enp0s3" in routes,
                "expected NAT default route on enp0s3 (set SAE_LAB_ALLOW_NAT_FREE=1 on another lab host)")
    require_command_ok(["sudo", "named-checkconf"], "named-checkconf failed")
    require_command_ok(["sudo", "named-checkzone", LAB_ZONE,
                        str(policy_path(config, "zone_file", "/etc/bind/db.dataminer.sae.fr"))],
                       "BIND zone validation failed")
    require_command_ok(["sudo", "apache2ctl", "configtest"], "Apache configtest failed")
    require_command_ok(["sudo", "postfix", "check"], "Postfix configuration check failed")
    require_command_ok(["sudo", "doveconf", "-n"], "Dovecot configuration check failed")
    # `quotaon -p` écrit selon les versions sur stdout ou stderr et peut sortir avec
    # un statut non nul alors que les quotas sont actifs : le texte fait foi.
    quota_result = command(["sudo", "quotaon", "-p", "-u", "/"])
    quota_state = f"{quota_result.stdout}\n{quota_result.stderr}"
    require(re.search(r"\bis\s+on\b", quota_state, re.IGNORECASE) is not None,
            "user quotas on / are not confirmed active; no live calls made")

    listeners = require_command_ok(["ss", "-H", "-lntup"], "cannot inspect listening sockets")
    addresses = [line.split()[4] for line in listeners.splitlines() if len(line.split()) >= 5]
    shared_lab = os.environ.get("SAE_LAB_MODE") == "shared"
    if shared_lab:
        require(os.environ.get("SAE_LAB_SHARED_ACK") == "YES",
                "SAE_LAB_MODE=shared requires SAE_LAB_SHARED_ACK=YES")
    outside: list[str] = []
    for port, allowed in {
        "53": {"127.0.0.1:53", f"{LAB_IP}:53"},
        "80": {f"{LAB_IP}:80"},
        "25": {"127.0.0.1:25", f"{LAB_IP}:25"},
        "143": {"127.0.0.1:143", f"{LAB_IP}:143"},
        "993": {"127.0.0.1:993", f"{LAB_IP}:993"},
    }.items():
        for address in addresses:
            if address.endswith(f":{port}") and address not in allowed:
                if shared_lab:
                    outside.append(f"{port}/{address}")
                else:
                    require(False, f"service port {port} is listening outside loopback/host-only")
    if outside:
        print("INFO: écoutes hors boucle locale et adresse de labo, préexistantes sur cet hôte "
              "partagé et laissées en l'état : " + ", ".join(sorted(set(outside))))

    host_user = f"saec{client_id}s{service_id}"
    mailbox_user = f"{host_user}m1"
    try:
        pwd.getpwnam(host_user)
        raise LiveTestError(f"refusing to reuse existing test account {host_user}")
    except KeyError:
        pass
    try:
        pwd.getpwnam(mailbox_user)
        raise LiveTestError(f"refusing to reuse existing mailbox account {mailbox_user}")
    except KeyError:
        pass

    web_root = policy_path(config, "web_root", "/var/www/sae/tenants")
    require_command_ok(
        ["sudo", "-n", "-u", "www-data", "test", "-x", str(web_root)],
        "web_root must exist and be traversable by www-data before any live canary",
    )
    apache_sites = policy_path(config, "apache_sites", "/etc/apache2/sites-available")
    secret_root = policy_path(config, "secret_root", "/etc/sae/tenant-secrets")
    for path in (
        web_root / host_user,
        apache_sites / f"sae-{host_user}.conf",
        secret_root / f"{TEST_DB}.json",
        secret_root / f"{mailbox_user}.mail.json",
        secret_root / f"{host_user}.canary-label",
        policy_path(config, "tls_root", "/etc/sae/tenant-tls") / host_user,
        policy_path(config, "mail_root", "/var/mail/sae") / mailbox_user,
    ):
        require(command(["sudo", "test", "!", "-e", str(path)]).returncode == 0,
                f"refusing to overwrite existing canary path: {path}")

    for fqdn in (f"{label}-domain.{LAB_ZONE}", f"{label}-host.{LAB_ZONE}"):
        result = command(["dig", "+short", f"@{LAB_IP}", fqdn, "A"])
        require(result.returncode == 0 and not result.stdout.strip(),
                f"refusing to reuse DNS name with an existing answer: {fqdn}")

    # Refuse an existing database login rather than resetting its password.
    db_user = host_user
    query = f"SELECT COUNT(*) FROM mysql.user WHERE User='{db_user}';"
    existing = require_command_ok(
        ["sudo", "mariadb", "--protocol=socket", "-uroot", "--batch", "--skip-column-names", "-e", query],
        "cannot safely inspect the candidate database user",
    )
    require(existing == "0", "refusing to reset an existing MariaDB user")
    return config, client_id, service_id, label


def run_live_suite() -> None:
    config, client_id, service_id, label = preflight()
    zone_file = Path(str(policy_path(config, "zone_file", "/etc/bind/db.dataminer.sae.fr")))
    web_root = policy_path(config, "web_root", "/var/www/sae/tenants")
    apache_sites = policy_path(config, "apache_sites", "/etc/apache2/sites-available")
    secret_root = policy_path(config, "secret_root", "/etc/sae/tenant-secrets")
    mail_root = policy_path(config, "mail_root", "/var/mail/sae")
    tls_root = policy_path(config, "tls_root", "/etc/sae/tenant-tls")
    backup_root = policy_path(config, "backup_root", "/var/backups/sae/clients")
    account = f"saec{client_id}s{service_id}"
    mailbox_account = f"{account}m1"
    backup_account = f"{account}b"
    backup_space = backup_root / account

    # Le label ne vit que dans le vhost et les enregistrements DNS. Une fois le vhost
    # supprimé, `nettoyer-canari.sh` ne peut plus le déduire : le canari le dépose
    # donc dans le dépôt root, à côté de ses secrets, pour que le nettoyage retrouve
    # toujours les enregistrements DNS à retirer.
    label_marker = secret_root / f"{account}.canary-label"
    require_command_ok(
        ["sudo", "install", "-m", "0600", "-o", "root", "-g", "root", "/dev/null", str(label_marker)],
        "cannot record the canary label",
    )
    require_command_ok(["sudo", "tee", str(label_marker)], "cannot record the canary label",
                       input_text=label + "\n")

    local_fqdn = f"{label}-domain.{LAB_ZONE}"
    domain = call_helper({
        "version": 1, "kind": "local-domain", "client_id": client_id,
        "service_id": service_id, "quota_mb": 0, "local_name": local_fqdn,
    })
    require(domain.get("hostname") == local_fqdn, "local-domain result mismatch")
    assert_dns(local_fqdn)
    print("PASS: live local-domain canary (DNS record created)")

    host_fqdn = f"{label}-host.{LAB_ZONE}"
    hosting = call_helper({
        "version": 1, "kind": "hosting", "client_id": client_id,
        "service_id": service_id, "quota_mb": 50, "local_name": host_fqdn,
    })
    document_root = Path(str(hosting.get("document_root", "")))
    expected_root = web_root / account / "public"
    require(hosting.get("account") == account and document_root == expected_root
            and hosting.get("quota_mb") == 50,
            "hosting result does not match the isolated tenant paths/quota")
    require_root_path(document_root, "-d", "hosting document root was not created")
    require_root_path(apache_sites / f"sae-{account}.conf", "-f", "hosting vhost was not created")
    assert_dns(host_fqdn)
    marker = f"SAFE LIVE CANARY {label}"
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", delete=False) as fixture:
        fixture.write(marker + "\n")
        fixture_path = Path(fixture.name)
    try:
        require_command_ok(
            ["sudo", "install", "-o", account, "-g", "www-data", "-m", "0640",
             str(fixture_path), str(document_root / "index.html")],
            "cannot install the temporary hosting HTTP fixture",
        )
    finally:
        fixture_path.unlink(missing_ok=True)
    # CDC §5 « visibilité https:// » : le port 80 ne sert plus le site, il redirige.
    certificate = Path(str(hosting.get("certificate", "")))
    require(str(certificate).startswith(str(tls_root)) and certificate.is_file(),
            f"hosting result does not expose a site certificate under {tls_root}")
    http = command(["curl", "--silent", "--show-error", "--max-time", "10", "--resolve",
                    f"{host_fqdn}:80:{LAB_IP}", "--write-out", "\n%{http_code} %{redirect_url}",
                    f"http://{host_fqdn}/"])
    require(http.returncode == 0,
            "live hosting vhost did not answer plain HTTP "
            f"(curl exit {http.returncode}): {' '.join((http.stderr or '').split())[:200]}")
    *_, http_tail = http.stdout.rstrip("\n").splitlines() or [""]
    status, _, target = http_tail.partition(" ")
    problem = redirect_problem(status, target, host_fqdn)
    require(problem is None, f"hosting HTTP does not enforce HTTPS: {problem}")
    print(f"PASS: live hosting HTTP redirects to HTTPS (301 → https://{host_fqdn}/)")

    # `--cacert` : la chaîne est vérifiée contre le certificat du site lui-même, donc
    # un SAN absent ou un certificat d'un autre site fait échouer le contrôle.
    secure = command(["curl", "--fail", "--silent", "--show-error", "--max-time", "10",
                      "--resolve", f"{host_fqdn}:443:{LAB_IP}", "--cacert", str(certificate),
                      "--write-out", "\n%{http_code}", f"https://{host_fqdn}/"])
    require(secure.returncode == 0,
            "live hosting vhost did not serve the site over HTTPS with its own certificate "
            f"(curl exit {secure.returncode}): {' '.join((secure.stderr or '').split())[:200]}")
    secure_page, _, secure_status = secure.stdout.rpartition("\n")
    require(secure_status.strip() == "200",
            f"tenant vhost answered HTTPS {secure_status.strip()} instead of 200; "
            f"served page: {secure_page.strip()[:160]!r}")
    require(marker in secure_page,
            "HTTPS response did not contain the unique canary marker; "
            f"served page: {secure_page.strip()[:160]!r}")
    alternative = require_command_ok(
        ["sudo", "openssl", "x509", "-in", str(certificate), "-noout", "-ext", "subjectAltName"],
        "cannot read the tenant certificate")
    san_problem = certificate_san_problem(alternative, host_fqdn)
    require(san_problem is None, san_problem or "")
    for path, expected, label in ((certificate.parent, "0:0:700", "certificate directory"),
                                  (certificate.parent / "key.pem", "0:0:600", "private key"),
                                  (certificate, "0:0:644", "certificate")):
        observed = require_command_ok(["sudo", "stat", "-c", "%u:%g:%a", str(path)],
                                      f"cannot inspect the {label} permissions")
        require(observed == expected,
                f"{label} {path} must be root {expected.split(':')[-1]}, got {observed}")
    print("PASS: live hosting HTTPS (site certificate covers the name, private key root 0600)")
    print("PASS: live hosting canary (account, quota applied, vhost, DNS, HTTP→HTTPS and HTTPS verified)")

    # CDC §4.3 : « un compte et un espace d'hébergement (login / mot de passe
    # fourni au client) », et §3.3 accès par SFTP. Le mot de passe n'est jamais
    # imprimé ni placé sur une ligne de commande.
    password = str(hosting.get("password") or "")
    require(len(password) >= 32, "hosting canary returned no initial password")
    require(hosting.get("sftp_host") == host_fqdn and hosting.get("sftp_path") == "/public",
            "hosting result does not expose the restricted SFTP access")
    chroot = web_root / account
    chroot_owner = require_command_ok(
        ["sudo", "stat", "-c", "%U:%G:%a", str(chroot)],
        "cannot inspect the tenant chroot ownership",
    )
    require(chroot_owner == "root:root:755",
            f"tenant chroot must be root:root 0755, got {chroot_owner}")
    web_owner = require_command_ok(
        ["sudo", "stat", "-c", "%U:%G:%a", str(document_root)],
        "cannot inspect the hosted document root ownership",
    )
    owner, group, mode = web_owner.split(":")
    require(f"{owner}:{group}" == f"{account}:www-data",
            f"document root owner/group mismatch: {owner}:{group}")
    problem = document_root_mode_problem(int(mode, 8))
    require(problem is None, f"document root mode {mode}: {problem}")
    # Quota réellement appliqué au compte (blocs de 1 Kio, comme le helper) :
    # la réponse du helper ne suffit pas, elle ne prouve qu'une intention.
    hosting_blocks = str(50 * 1024)
    sync_quotas()
    hosting_table = require_command_ok(["sudo", "repquota", "-u", "/"],
                                       "cannot read the hosting quota table")
    hosting_limits = quota_limits(hosting_table, account)
    hosting_kernel = kernel_quota(account)
    if not (quota_matches(hosting_limits, hosting_blocks)
            or quota_matches(hosting_kernel, hosting_blocks)):
        per_user, evidence = quota_for_user(account)
        raise LiveTestError(
            f"hosting quota soft/hard is {hosting_limits} KiB instead of {hosting_blocks} KiB "
            f"(kernel quotactl: {hosting_kernel} — quota -u: {per_user} — {evidence})")
    acl = require_command_ok(["sudo", "getfacl", "-p", str(document_root)],
                             "cannot inspect the hosted document root ACL")
    require("user:www-data:rwx" in acl,
            "document root lacks the www-data ACL entry")
    require("default:user:www-data:rwx" in acl,
            "document root lacks the www-data default ACL entry")
    passwd_state = require_command_ok(
        ["sudo", "passwd", "-S", account], "cannot read the hosting account password state"
    )
    require(passwd_state.split()[1] == "P", "the hosting account has no usable password")
    account_entry = require_command_ok(["getent", "passwd", account], "hosting account not found")
    require(account_entry.split(":")[6] == "/usr/sbin/nologin",
            "the hosting account must not have an interactive shell")
    ssh_config = policy_path(config, "ssh_config", "/etc/ssh/sshd_config")
    sshd_text = require_command_ok(["sudo", "cat", str(ssh_config)], "cannot read the sshd config")
    require(f"Match User {account}" in sshd_text, "no managed SFTP block for the hosting account")
    require(f"ChrootDirectory {chroot}" in sshd_text, "the SFTP chroot is not pinned to the tenant root")
    require("ForceCommand internal-sftp -d /public" in sshd_text, "SFTP is not restricted to internal-sftp")
    require_command_ok(["sudo", "sshd", "-t"], "sshd rejects the managed tenant configuration")
    print("PASS: live hosting credentials (random password set, no login shell, SFTP block validated)")

    # Preuve SFTP réelle : mot de passe transmis via l'entrée standard de curl
    # (jamais en argument), listing chrooté sur /public.
    def sftp_listing(path: str, *, user: str | None = None,
                     secret: str | None = None) -> subprocess.CompletedProcess[str]:
        # `insecure` : le canari se connecte depuis la VM vers elle-même, root n'a
        # pas de known_hosts ; la preuve porte sur le mot de passe, le chroot et le
        # contenu listé. `--resolve` fixe la correspondance nom → adresse de labo :
        # le résolveur système de la VM n'est pas BIND et ignore la zone du labo.
        login = user if user is not None else account
        shown = secret if secret is not None else password
        config = (f'user = "{login}:{shown}"\nlist-only\ninsecure\n'
                  f'url = "sftp://{host_fqdn}/{path}"\n')
        return command(["curl", "--fail", "--silent", "--show-error",
                        "--resolve", f"{host_fqdn}:22:{LAB_IP}", "--config", "-"],
                       input_text=config)

    # Le chemin de l'URL est explicite : `sftp://host/` désigne la racine du chroot
    # (qui contient `public`), pas le répertoire de démarrage `-d /public` qu'ouvre
    # une session interactive. On liste donc /public/, puis la racine.
    published = sftp_listing("public/")
    if published.returncode == 0:
        entries = parse_listing(published.stdout)
        require("index.html" in entries,
                f"SFTP /public listing did not show the hosted file: {entries}")
        print("PASS: live tenant SFTP login (chrooted /public listed with the initial password)")

    elif ("Unsupported protocol" in (published.stderr or "")
          or "not built-in" in (published.stderr or "")):
        print("SKIP: this curl has no SFTP support; SFTP login not exercised")
    else:
        detail = " ".join((published.stderr or "").split()).replace(password, "***")[:300]
        raise LiveTestError(
            f"tenant SFTP login failed (curl exit {published.returncode}, initial password or "
            f"sshd configuration): {detail or '(stderr vide)'}")

    if published.returncode == 0:
        # Confinement : la racine du chroot ne doit exposer que `public`.
        root_listing = sftp_listing("")
        require(root_listing.returncode == 0,
                f"SFTP chroot root listing failed (curl exit {root_listing.returncode})")
        root_entries = parse_listing(root_listing.stdout)
        require(root_entries == {"public"},
                f"SFTP chroot root must only expose the published directory, got {root_entries}")

        # Suspension (CDC : suspension après relances d'impayé). L'application ne
        # changeait qu'une colonne `services.statut` : le site continuait d'être
        # servi. Le canari exige donc les trois effets — site refusé, raison
        # lisible, accès SFTP fermé — puis le retour à l'identique.
        suspension = call_helper({
            "version": 1, "kind": "suspension", "client_id": client_id,
            "service_id": service_id, "state": "suspendu",
        })
        require(suspension.get("suspended") is True,
                "the helper did not report the service as suspended")
        require(suspension.get("sftp_access") == "revoked",
                "the helper did not report the SFTP access as revoked")
        status, page = https_page(host_fqdn, certificate)
        require(status == "403",
                f"suspended tenant answered HTTPS {status or 'nothing'} instead of 403; "
                f"served page: {page.strip()[:160]!r}")
        require("SAE-SERVICE-SUSPENDU" in page,
                "the suspension page did not explain the refusal to the visitor")
        require(marker not in page,
                "the suspended site still serves the client's page")
        refused = sftp_listing("public/")
        require(refused.returncode != 0,
                "SFTP login still succeeds while the service is suspended")
        print("PASS: live hosting suspension (HTTPS refused in 403 with a reason, "
              "SFTP access closed)")

        reactivation = call_helper({
            "version": 1, "kind": "suspension", "client_id": client_id,
            "service_id": service_id, "state": "actif",
        })
        require(reactivation.get("suspended") is False,
                "the helper did not report the service as restored")
        require(reactivation.get("sftp_access") == "restored",
                "the helper did not report the SFTP access as restored")
        status, page = https_page(host_fqdn, certificate)
        require(status == "200" and marker in page,
                f"reactivated tenant answered HTTPS {status or 'nothing'} "
                f"({'marker missing' if marker not in page else 'marker present'}); "
                f"served page: {page.strip()[:160]!r}")
        restored = sftp_listing("public/")
        require(restored.returncode == 0,
                "SFTP login is still refused after reactivation: "
                f"{' '.join((restored.stderr or '').split())[:200]}")
        require("index.html" in parse_listing(restored.stdout),
                "the reactivated SFTP listing does not show the hosted file")
        print("PASS: live hosting reactivation (site and SFTP access restored)")

    # CDC §3.1, §4.2, §4.3 : l'espace de sauvegarde du client est réservé au
    # provisioning — hors racine web — et lu par un compte dédié, sans shell, dont
    # le quota est celui de l'offre ; la rétention est de six mois.
    backup_secret = str(hosting.get("backup_password") or "")
    require(len(backup_secret) >= 32, "hosting canary returned no backup password")
    require(backup_secret != password,
            "the backup access must not reuse the hosting password")
    require(hosting.get("backup_account") == backup_account,
            f"hosting result does not expose the backup account ({backup_account})")
    require(hosting.get("backup_path") == str(backup_space),
            "hosting result does not expose the reserved backup space")
    require(hosting.get("backup_sftp_path") == "/", "the backup SFTP root must be /")
    require(hosting.get("backup_retention_days") == 180,
            "the backup retention must be 180 days (six months, CDC §3.1)")
    require(not str(backup_space).startswith(str(web_root) + "/"),
            "the backup space must live outside the web root")
    space_owner = require_command_ok(["sudo", "stat", "-c", "%U:%G:%a", str(backup_space)],
                                     "cannot inspect the backup space ownership")
    require(space_owner == "root:root:755",
            f"backup space must be root:root 0755, got {space_owner}")
    backup_entry = require_command_ok(["getent", "passwd", backup_account],
                                      "the backup account was not created")
    backup_fields = backup_entry.split(":")
    require(backup_fields[5] == str(backup_space),
            f"the backup account home is {backup_fields[5]}, not {backup_space}")
    require(backup_fields[6] == "/usr/sbin/nologin",
            "the backup account must not have an interactive shell")
    backup_state = require_command_ok(["sudo", "passwd", "-S", backup_account],
                                      "cannot read the backup account password state")
    require(backup_state.split()[1] == "P", "the backup account has no usable password")
    backup_block = managed_sftp_block(sshd_text, backup_account)
    require(f"ChrootDirectory {backup_space}" in backup_block,
            "the backup SFTP chroot is not pinned to the client backup space")
    require("ForceCommand internal-sftp -d /" in backup_block,
            "the backup access must open the root of the backup space")
    # Deux mesures du même fichier de quota : la table `repquota` (tous les
    # comptes) et l'interrogation par utilisateur `quota -u`, qui ne dépend pas de
    # l'alignement des colonnes. Le canari n'accepte que si l'une montre bien les
    # limites de l'offre, et affiche les deux en cas de refus.
    # La limite du compte de sauvegarde vient d'être posée : elle est encore en
    # mémoire avec des quotas journalisés, d'où la synchronisation avant lecture.
    sync_quotas()
    backup_table = require_command_ok(["sudo", "repquota", "-u", "/"],
                                      "cannot read the backup quota table")
    backup_limits = quota_limits(backup_table, backup_account)
    backup_kernel = kernel_quota(backup_account)
    backup_per_user, backup_evidence = quota_for_user(backup_account)
    if not (quota_matches(backup_limits, hosting_blocks)
            or quota_matches(backup_kernel, hosting_blocks)
            or quota_matches(backup_per_user, hosting_blocks)):
        raise LiveTestError(
            f"backup quota soft/hard is {backup_limits} KiB instead of {hosting_blocks} KiB "
            f"(kernel quotactl: {backup_kernel} — quota -u: {backup_per_user} — {backup_evidence})")
    print("PASS: live client backup space (reserved outside the web root, dedicated "
          "read-only account, quota applied, six-month retention)")

    # Sauvegarde réelle : le script quotidien est exécuté pour ce seul client, puis
    # l'instantané est vérifié sur disque et relu par le compte de sauvegarde.
    backup_runner = (
        "from sae_provision.setup_server.client_backups import run_client_backup\n"
        f"saved = run_client_backup(accounts=['{account}'])\n"
        f"assert saved == ['{account}'], saved\n"
    )
    require_command_ok(["sudo", "env", "PYTHONPATH=/usr/local/lib/sae-python",
                        "python3", "-c", backup_runner],
                       "the daily per-client backup did not run")
    backup_day = date.today().isoformat()
    snapshot = backup_space / backup_day
    require_root_path(snapshot, "-d", "no dated snapshot was created in the backup space")
    copied = snapshot / "public" / "index.html"
    require_root_path(copied, "-f", "the snapshot does not contain the published file")
    snapshot_mode = require_command_ok(["sudo", "stat", "-c", "%U:%G:%a", str(snapshot)],
                                       "cannot inspect the snapshot ownership")
    require(snapshot_mode == f"{backup_account}:{backup_account}:555",
            f"the dated snapshot must be {backup_account} 0555 (read-only), got {snapshot_mode}")
    copied_mode = require_command_ok(["sudo", "stat", "-c", "%U:%G:%a", str(copied)],
                                     "cannot inspect the snapshot file ownership")
    require(copied_mode == f"{backup_account}:{backup_account}:440",
            f"the snapshot file must be {backup_account} 0440 (read-only), got {copied_mode}")
    snapshot_text = require_command_ok(["sudo", "cat", str(copied)],
                                       "cannot read the snapshot content")
    require(snapshot_text.strip() == marker,
            "the snapshot does not hold the content published by the client")
    print(f"PASS: live per-client backup (rsync {account} → {snapshot}, read-only 0555/0440)")

    backup_listing = sftp_listing("", user=backup_account, secret=backup_secret)
    if backup_listing.returncode == 0:
        backup_entries = parse_listing(backup_listing.stdout)
        require(backup_day in backup_entries,
                f"the backup SFTP root does not list today's snapshot: {backup_entries}")
        inside = sftp_listing(f"{backup_day}/public/", user=backup_account,
                              secret=backup_secret)
        require(inside.returncode == 0,
                f"the client cannot read its snapshot over SFTP (curl exit {inside.returncode})")
        require("index.html" in parse_listing(inside.stdout),
                "the client cannot see the backed-up files inside its snapshot")
        print("PASS: live client backup read (SFTP as the backup account lists the dated snapshot)")
    elif ("Unsupported protocol" in (backup_listing.stderr or "")
          or "not built-in" in (backup_listing.stderr or "")):
        print("SKIP: this curl has no SFTP support; backup access not exercised")
    else:
        detail = " ".join((backup_listing.stderr or "").split()).replace(backup_secret, "***")[:300]
        raise LiveTestError(
            f"backup SFTP login failed (curl exit {backup_listing.returncode}): "
            f"{detail or '(stderr vide)'}")

    database = call_helper({
        "version": 1, "kind": "database", "client_id": client_id,
        "service_id": service_id, "quota_mb": 0, "local_name": "",
    })
    require(database.get("database") == TEST_DB and database.get("username") == account,
            "database canary did not target sae_prov_test with the expected test login")
    require(bool(database.get("password")), "database canary returned no credential")
    db_secret = secret_root / f"{TEST_DB}.json"
    require_root_path(db_secret, "-f", "test database secret file missing")
    require_root_secret_mode(db_secret, "600", "test database secret is not root-owned mode 0600")
    schema = require_command_ok(
        ["sudo", "mariadb", "--protocol=socket", "-uroot", "--batch", "--skip-column-names",
         "-e", "SELECT SCHEMA_NAME FROM INFORMATION_SCHEMA.SCHEMATA WHERE SCHEMA_NAME='sae_prov_test';"],
        "cannot verify the isolated test schema",
    )
    require(schema == TEST_DB, "the sae_prov_test schema was not created")
    grant_query = f"SELECT COUNT(*) FROM mysql.db WHERE Db='{TEST_DB}' AND User='{account}';"
    grant_count = require_command_ok(
        ["sudo", "mariadb", "--protocol=socket", "-uroot", "--batch", "--skip-column-names", "-e", grant_query],
        "cannot verify the test database grant",
    )
    require(grant_count == "1", "the test database user is not scoped to sae_prov_test")
    print("PASS: live database canary targets sae_prov_test (credential withheld)")

    mailbox = call_helper({
        "version": 1, "kind": "mailbox", "client_id": client_id,
        "service_id": service_id, "quota_mb": 50, "local_name": "", "mailbox_index": 1,
    })
    mailbox_home = mail_root / mailbox_account
    require(mailbox.get("username") == mailbox_account, "mailbox username mismatch")
    require(mailbox.get("address") == f"{mailbox_account}@{LAB_ZONE}", "mailbox address mismatch")
    require_root_path(mailbox_home / "Maildir" / "new", "-d", "mailbox Maildir was not created")
    require(mailbox.get("quota_mb") == 50, "mailbox result does not carry the requested quota")
    require(len(str(mailbox.get("password") or "")) >= 32,
            "mailbox canary returned no initial password")
    # Le helper ne persiste plus de mot de passe de boîte mail : le secret est
    # renvoyé une seule fois dans la réponse, et les fichiers en clair laissés par
    # les versions antérieures sont supprimés. Le canari vérifie donc l'absence de
    # fichier, pas sa présence.
    mail_secret = secret_root / f"{mailbox_account}.mail.json"
    require_root_absent(mail_secret, "a cleartext mailbox secret was written to disk")
    # Le compte doit réellement porter un mot de passe haché (sans jamais lire ni
    # afficher le hachage lui-même).
    require(mailbox_password_state(mailbox_account) == "set",
            "mailbox account has no usable password hash in /etc/shadow")
    # Le quota demandé doit être appliqué, en blocs de 1 Kio comme le helper.
    blocks = str(50 * 1024)
    sync_quotas()
    quota_line = require_command_ok(["sudo", "repquota", "-u", "/"],
                                    "cannot read the mailbox quota table")
    limits = quota_limits(quota_line, mailbox_account)
    mailbox_kernel = kernel_quota(mailbox_account)
    require(quota_matches(limits, blocks) or quota_matches(mailbox_kernel, blocks),
            f"mailbox quota soft/hard is {limits} KiB instead of {blocks} KiB "
            f"(kernel quotactl: {mailbox_kernel})")
    # PROV-40 : l'adresse et le mot de passe doivent ouvrir une vraie session de
    # messagerie. Le mot de passe n'est jamais journalisé ; seule la forme de login
    # acceptée par le serveur est affichée.
    mail_password = str(mailbox.get("password") or "")
    mail_usernames = [mailbox_account, f"{mailbox_account}@{LAB_ZONE}"]
    try:
        imap_user, imap_note = imap_login(LAB_IP, mail_usernames, mail_password)
    except LiveTestError as error:
        # Le diagnostic utile est côté serveur de messagerie : identité réellement
        # attribuée au compte, que Dovecot filtre (`first_valid_uid`, `passdb`).
        identity = pwd.getpwnam(mailbox_account)
        raise LiveTestError(
            f"{error} — compte uid {identity.pw_uid}, shell {identity.pw_shell}, "
            f"home {identity.pw_dir} ; si l'authentification est refusée, contrôler "
            "`dovecot -n` (first_valid_uid, passdb, mail_location) plutôt que le provisioning"
        ) from error
    require(imap_user in mail_usernames, "IMAP accepted an unexpected login")
    print(f"PASS: live mailbox IMAP over TLS as {imap_user} ({imap_note})")

    # Le port de soumission n'est pas garanti sur un hôte de labo partagé : son
    # absence est signalée, pas transformée en échec du provisioning.
    submission = smtp_submission_login(LAB_IP, mail_usernames, mail_password)
    if submission is None:
        print("SKIP: no SMTP submission port (587/465) listening; SMTP auth not exercised")
    else:
        print(f"PASS: live mailbox SMTP submission auth ({submission})")

    # §4.7 du cahier : « mail ≤ 5 Mo ». La valeur configurée ne prouve rien ; on
    # lit celle que Postfix applique, puis on soumet un message de 6 Mio au compte
    # canari et on exige le refus. Sans port de soumission, la mesure est signalée
    # comme non faite — jamais comptée comme réussie.
    size_limit = postfix_message_size_limit()
    require(size_limit == SMTP_MESSAGE_LIMIT,
            f"postconf message_size_limit is {size_limit} instead of {SMTP_MESSAGE_LIMIT} "
            "(5 MiB): the configured cap is not what the host applies")
    print(f"PASS: live SMTP message size limit is {size_limit} bytes on the host (postconf)")
    if submission is None:
        print("SKIP: no SMTP submission port listening; oversized message not exercised")
    else:
        refusal = smtp_oversized_refusal(LAB_IP, mail_usernames, mail_password, size_limit)
        require(refusal is not None, "no submission port accepted the oversized probe")
        code = refusal.split(" ", 1)[0]
        require(code.isdigit() and 500 <= int(code) < 600,
                f"the oversized message was not refused with a 5xx code: {refusal}")
        print(f"PASS: live SMTP refuses a {size_limit + 1024 * 1024} byte message ({refusal})")

    # La boîte doit être atteignable **et** inscriptible par son titulaire : un
    # répertoire racine non traversable rend la boîte inutilisable, alors que le
    # helper, Dovecot et `Maildir` semblent tous corrects vus de root.
    for directory in path_chain(mailbox_home):
        traversable = command(["sudo", "-n", "-u", mailbox_account, "test", "-x", str(directory)])
        if traversable.returncode != 0:
            observed = command(["sudo", "stat", "-c", "%U:%G:%a", str(directory)])
            raise LiveTestError(
                f"the mailbox owner cannot traverse {directory} "
                f"({observed.stdout.strip() or 'stat indisponible'}) : la boîte serait "
                "inutilisable depuis le compte lui-même")
    writable = command(["sudo", "-n", "-u", mailbox_account, "test", "-w", str(mailbox_home)])
    require(writable.returncode == 0,
            f"the mailbox owner cannot write into {mailbox_home}")

    # PROV-42 : un quota appliqué doit refuser le dépassement, pas seulement
    # s'afficher. Écriture sous le quota, puis au-delà, en tant que titulaire.
    limit_bytes = 50 * 1024 * 1024
    probe = mailbox_home / "quota-probe.bin"
    try:
        inside = command(["sudo", "-n", "-u", mailbox_account, "dd", "if=/dev/zero",
                          f"of={probe}", "bs=1M", "count=1", "status=none"])
        require(inside.returncode == 0,
                "a 1 MiB write inside the mailbox quota failed: "
                f"{' '.join((inside.stderr or '').split())[:200]}")
        beyond = command(["sudo", "-n", "-u", mailbox_account, "dd", "if=/dev/zero",
                          f"of={probe}", "bs=1M", "count=60", "status=none"])
        size = int(require_command_ok(["sudo", "stat", "-c", "%s", str(probe)],
                                      "cannot measure the quota probe file"))
        problem = quota_overflow_problem(beyond.returncode, size,
                                         (beyond.stderr or ""), limit_bytes)
        require(problem is None, problem or "")
    finally:
        command(["sudo", "rm", "-f", str(probe)])
    print("PASS: live mailbox quota refuses the overflow (1 MiB accepted, 60 MiB cut short)")

    # §4.7 : « boîte ≤ 1 Go ». Le quota système vérifié ci-dessus est la première
    # couche ; la seconde est le plugin Dovecot (`quota_rule = *:storage=1G`), qui
    # n'avait jamais été vu refuser. On lit sa limite active, puis on le fait
    # refuser sous une limite de 2 Mio — la même règle, plus petite — pour ne pas
    # écrire un gigaoctet sur la VM. L'override `-o` ne touche pas l'hôte.
    table = dovecot_quota_table(mailbox_account)
    dovecot_limit = dovecot_quota_limit_from_table(table)
    require(dovecot_limit == DOVECOT_MAILBOX_LIMIT_KIB,
            f"Dovecot STORAGE limit of {mailbox_account} is {dovecot_limit} KiB instead of "
            f"{DOVECOT_MAILBOX_LIMIT_KIB} KiB (1 GiB); table: {table.strip()!r}")
    print(f"PASS: live Dovecot mailbox quota is {dovecot_limit} KiB (1 GiB) for {mailbox_account}")

    override_table = dovecot_quota_table(mailbox_account, rule=CANARY_QUOTA_RULE)
    override_limit = dovecot_quota_limit_from_table(override_table)
    require(override_limit == 2048,
            f"the -o plugin/quota_rule override is not honoured (limit read {override_limit} KiB "
            f"instead of 2048 KiB), so a refusal under it would prove nothing; "
            f"table: {override_table.strip()!r}")
    accepted = dovecot_save_probe(mailbox_account, 1024 * 1024, rule=CANARY_QUOTA_RULE)
    require(accepted.returncode == 0,
            "a 1 MiB write under a 2 MiB Dovecot limit was refused: "
            + (" ".join((accepted.stderr or "").split())[:200] or "(stderr vide)"))
    refused = dovecot_save_probe(mailbox_account, 3 * 1024 * 1024, rule=CANARY_QUOTA_RULE)
    detail = " ".join(((refused.stderr or "") + (refused.stdout or "")).split())[:200]
    require(refused.returncode != 0,
            "the Dovecot quota plugin accepted a 3 MiB write under a 2 MiB limit")
    require("quota" in detail.lower(),
            f"the 3 MiB write failed, but not on quota: {detail or '(sortie vide)'}")
    print("PASS: live Dovecot quota plugin refuses 3 MiB under a 2 MiB limit "
          "(1 MiB accepted); the host applies storage=1G")
    cleanup = command(["sudo", "-n", "doveadm", "expunge", "-u", mailbox_account,
                       "mailbox", "INBOX", "subject", QUOTA_PROBE_SUBJECT])
    if cleanup.returncode == 0:
        print(f"PASS: quota probe messages expunged from {mailbox_account} INBOX")
    else:
        print("WARN: quota probe messages left in the canary mailbox (doveadm expunge failed): "
              + (" ".join((cleanup.stderr or "").split())[:160] or "(stderr vide)"))
    print("PASS: live mailbox canary (Maildir, password hash, IMAP login and quota verified; "
          "credential withheld)")

    print("\nLIVE CANARIES COMPLETED. Resources remain on the disposable VM; revert its snapshot to clean up.")


def main() -> int:
    try:
        run_live_suite()
    except LiveTestError as error:
        print(f"REFUSED/FAILED SAFELY: {error}", file=sys.stderr)
        return 2
    except Exception as error:
        # Ne jamais recracher une sortie de sous-processus ni un objet de réponse :
        # ils peuvent porter des identifiants. Le nom de la classe seul, en
        # revanche, ne sert à rien : « FAILED: PermissionError » (26/12/2026) a
        # coûté un run complet pour être localisé. On dit donc où et pourquoi,
        # sans empiler les cadres.
        frames = traceback.extract_tb(error.__traceback__)
        where = ""
        if frames:
            last = frames[-1]
            where = f" at {Path(last.filename).name}:{last.lineno} in {last.name}"
        detail = " ".join(str(error).split())[:300] or "(message vide)"
        print(f"FAILED{where}: {type(error).__name__}: {detail}", file=sys.stderr)
        print("inspect the VM manually and revert its snapshot.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
