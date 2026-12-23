#!/usr/bin/env python3
"""Opt-in mail acceptance checks for a dedicated SAE test server.

--local creates a random temporary Unix mailbox account, sends a test message
through authenticated SMTP submission, reads it back over IMAP/TLS, checks the
configured 5 MiB message cap and active Dovecot quota, then removes the account.
--remote-host is intended to run from the separate client VM and checks external
reachability plus SMTP/IMAP TLS handshakes. It never sends mail in remote mode.

Do not run --local on a shared/production mail server. Requires root and creates
one temporary system account which is removed in a finally block.
"""
from __future__ import annotations

import argparse
import getpass
import imaplib
import os
import secrets
import shutil
import smtplib
import socket
import subprocess
import sys
import time
import uuid
from email.message import EmailMessage
from email.parser import BytesParser
from email.policy import default
from pathlib import Path
import ssl

DOMAIN = "webclient.fr"
SMTP_LIMIT = 5 * 1024 * 1024


def require_binary(name: str) -> str:
    path = shutil.which(name)
    if not path:
        raise RuntimeError(f"Prérequis manquant : {name}")
    return path


def run_local_mailbox(domain: str) -> None:
    if not domain or any(ch not in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789.-" for ch in domain):
        raise RuntimeError("Domaine invalide; utiliser uniquement lettres, chiffres, points et tirets.")
    if os.geteuid() != 0:
        raise RuntimeError("--local doit être lancé avec sudo sur un serveur de recette dédié.")
    useradd = require_binary("useradd")
    userdel = require_binary("userdel")
    chpasswd = require_binary("chpasswd")
    doveadm = require_binary("doveadm")

    username = "sae-mail-test-" + secrets.token_hex(5)
    password = secrets.token_urlsafe(24)
    address = f"{username}@{domain}"
    created = False
    print("WARN TLS : certificat non validé en mode local (certificat de labo/loopback).", flush=True)
    print(f"INFO compte système temporaire : {username} (sera supprimé en fin de test).", flush=True)
    try:
        subprocess.run([useradd, "--system", "--create-home", "--shell", "/usr/sbin/nologin", username],
                       check=True, capture_output=True, text=True)
        created = True
        subprocess.run([chpasswd], input=f"{username}:{password}\n", check=True,
                       capture_output=True, text=True)

        marker = "SAE-MAIL-ACCEPTANCE-" + uuid.uuid4().hex
        message = EmailMessage()
        message["From"] = address
        message["To"] = address
        message["Subject"] = marker
        message.set_content(f"Temporary local mailbox acceptance check: {marker}")
        context = ssl._create_unverified_context()  # lab snake-oil certificate; TLS is still negotiated
        with smtplib.SMTP("127.0.0.1", 587, timeout=12) as smtp:
            code, _ = smtp.ehlo()
            if code != 250 or not smtp.has_extn("starttls"):
                raise RuntimeError("Submission SMTP ne propose pas STARTTLS.")
            smtp.starttls(context=context)
            smtp.ehlo()
            smtp.login(username, password)
            refused = smtp.send_message(message)
            if refused:
                raise RuntimeError(f"SMTP a refusé le destinataire de test : {refused}")
        print("OK MAIL-LOCAL-SMTP — authentification TLS sur 587 et envoi local acceptés.")

        deadline = time.monotonic() + 20
        found = False
        while time.monotonic() < deadline:
            imap = imaplib.IMAP4("127.0.0.1", 143, timeout=8)
            try:
                imap.starttls(ssl_context=context)
                imap.login(username, password)
                status, _ = imap.select("INBOX", readonly=True)
                if status != "OK":
                    raise RuntimeError("Impossible d'ouvrir l'INBOX de la boîte temporaire.")
                status, data = imap.search(None, "ALL")
                if status == "OK" and data and data[0]:
                    latest = data[0].split()[-1]
                    status, fetched = imap.fetch(latest, "(RFC822)")
                    if status == "OK":
                        raw = next((part[1] for part in fetched if isinstance(part, tuple)), b"")
                        parsed = BytesParser(policy=default).parsebytes(raw)
                        body = parsed.get_body(preferencelist=("plain",))
                        found = marker in parsed.get("Subject", "") or (body and marker in body.get_content())
            finally:
                try:
                    imap.logout()
                except imaplib.IMAP4.error:
                    pass
            if found:
                break
            time.sleep(1)
        if not found:
            raise RuntimeError("Message envoyé accepté par SMTP mais introuvable via IMAP/INBOX.")
        print("OK MAIL-LOCAL-IMAP — message de test reçu et lu dans la boîte temporaire.")

        quota = subprocess.run([doveadm, "quota", "get", "-u", username],
                                check=True, capture_output=True, text=True)
        if "User quota" not in quota.stdout and "STORAGE" not in quota.stdout.upper():
            raise RuntimeError("doveadm n'affiche pas de quota actif pour le compte de test: " + quota.stdout)
        print("OK MAIL-LOCAL-QUOTA — quota Dovecot interrogé pour la boîte temporaire.")
        print(quota.stdout.rstrip())

        # Exceed the configured 5 MiB cap only in this throwaway local mailbox test.
        oversized = EmailMessage()
        oversized["From"] = address
        oversized["To"] = address
        oversized["Subject"] = "SAE oversized-message acceptance probe"
        oversized.set_content("x" * (SMTP_LIMIT + 64 * 1024))
        rejected = False
        try:
            with smtplib.SMTP("127.0.0.1", 587, timeout=20) as smtp:
                smtp.ehlo()
                smtp.starttls(context=context)
                smtp.ehlo()
                smtp.login(username, password)
                smtp.send_message(oversized)
        except (smtplib.SMTPDataError, smtplib.SMTPSenderRefused) as error:
            rejected = 500 <= error.smtp_code < 600
        except smtplib.SMTPRecipientsRefused as error:
            rejected = bool(error.recipients) and all(500 <= result[0] < 600
                                                       for result in error.recipients.values())
        if not rejected:
            raise RuntimeError("SMTP n'a pas rejeté le message dépassant 5 MiB.")
        print("OK MAIL-LOCAL-LIMIT — message supérieur à 5 MiB rejeté par SMTP.")
    finally:
        if created:
            result = subprocess.run([userdel, "--remove", username], capture_output=True, text=True)
            if result.returncode:
                raise RuntimeError(
                    f"ÉCHEC NETTOYAGE : supprimer immédiatement le compte temporaire {username}: "
                    f"{result.stderr.strip()}"
                )
            print(f"OK MAIL-CLEANUP — compte temporaire {username} et son home supprimés.")


def check_remote_host(host: str, verify_tls: bool = False) -> None:
    """Check client-side SMTP/IMAP reachability and TLS handshakes; sends no mail."""
    context = ssl.create_default_context() if verify_tls else ssl._create_unverified_context()
    if verify_tls:
        print("INFO TLS certificate verification enabled.")
    else:
        print("WARN TLS certificate verification disabled (lab compatibility mode).")
    checks = 0
    with smtplib.SMTP(host, 25, timeout=8) as smtp:
        code, _ = smtp.ehlo()
        if code != 250:
            raise RuntimeError(f"SMTP/25 EHLO inattendu : {code}")
        checks += 1
    print("OK MAIL-REMOTE-25 — serveur SMTP joignable depuis cette machine.")

    with smtplib.SMTP(host, 587, timeout=8) as smtp:
        code, _ = smtp.ehlo()
        if code != 250 or not smtp.has_extn("starttls"):
            raise RuntimeError("SMTP/587 ne répond pas ou STARTTLS absent.")
        smtp.starttls(context=context)
        checks += 1
    print("OK MAIL-REMOTE-587 — submission joignable et négociation STARTTLS réussie.")

    imap = imaplib.IMAP4(host, 143, timeout=8)
    try:
        imap.starttls(ssl_context=context)
        checks += 1
    finally:
        try:
            imap.logout()
        except imaplib.IMAP4.error:
            pass
    print("OK MAIL-REMOTE-143 — IMAP joignable et négociation STARTTLS réussie.")
    print(f"{checks}/3 contrôles réseau réussis. Aucun identifiant ni email n'a été utilisé.")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--local", action="store_true",
                      help="Créer puis supprimer une boîte Unix temporaire; serveur de recette uniquement.")
    mode.add_argument("--remote-host", metavar="HOST",
                      help="Tester ports/STARTTLS depuis la VM cliente, sans authentification ni envoi.")
    parser.add_argument("--domain", default=DOMAIN,
                        help=f"Domaine local des boîtes pour --local (défaut: {DOMAIN}).")
    parser.add_argument("--verify-tls", action="store_true",
                        help="Valider la chaîne et le nom du certificat distant (nécessite un nom DNS/CA approuvés).")
    args = parser.parse_args()
    try:
        if args.local:
            run_local_mailbox(args.domain)
        else:
            check_remote_host(args.remote_host, verify_tls=args.verify_tls)
        return 0
    except (OSError, RuntimeError, subprocess.SubprocessError, smtplib.SMTPException,
            imaplib.IMAP4.error, socket.timeout) as error:
        print(f"ÉCHEC MAIL ACCEPTANCE — {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
