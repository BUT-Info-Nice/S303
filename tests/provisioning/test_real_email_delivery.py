#!/usr/bin/env python3
"""Send one explicitly opted-in real message through a configured SMTP relay.

This tests SMTP transport only; SMTP acceptance does not prove inbox delivery.
No recipient is inferred and no message is sent unless --send is supplied.
"""
from __future__ import annotations

import argparse
import os
import smtplib
import ssl
import sys
import uuid
from email.message import EmailMessage


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--send", action="store_true", help="explicitly authorize sending a real email")
    args = parser.parse_args()
    if not args.send:
        parser.error("refusing to send: pass --send after verifying the recipient")

    host = os.environ.get("SMTP_HOST", "").strip()
    recipient = os.environ.get("SMTP_TEST_RECIPIENT", "").strip()
    sender = os.environ.get("SMTP_FROM", "").strip()
    username = os.environ.get("SMTP_USERNAME", "")
    password = os.environ.get("SMTP_PASSWORD", "")
    port = int(os.environ.get("SMTP_PORT", "587"))
    if not host or not recipient or not sender:
        parser.error("set SMTP_HOST, SMTP_FROM and SMTP_TEST_RECIPIENT explicitly")
    if (username and not password) or (password and not username):
        parser.error("SMTP_USERNAME and SMTP_PASSWORD must be set together")
    if not 1 <= port <= 65535:
        parser.error("SMTP_PORT must be between 1 and 65535")

    token = str(uuid.uuid4())
    message = EmailMessage()
    message["Subject"] = f"SAE real SMTP acceptance test {token}"
    message["From"] = sender
    message["To"] = recipient
    message["X-SAE-Test-ID"] = token
    message.set_content(
        "Message de recette SMTP réel.\n"
        f"Identifiant unique : {token}\n"
        "Si vous recevez ce message, le serveur SMTP l'a accepté pour ce destinataire.\n"
    )

    context = ssl.create_default_context()
    try:
        with smtplib.SMTP(host, port, timeout=20) as smtp:
            smtp.ehlo()
            if not smtp.has_extn("starttls"):
                raise RuntimeError("Le relais SMTP ne propose pas STARTTLS; envoi interrompu.")
            smtp.starttls(context=context)
            smtp.ehlo()
            if username:
                smtp.login(username, password)
            refused = smtp.send_message(message, from_addr=sender, to_addrs=[recipient])
            if refused:
                raise RuntimeError(f"Le serveur a refusé le destinataire : {refused}")
        print(f"SMTP_ACCEPTED id={token} recipient={recipient}")
        print("Confirmer séparément la réception dans la boîte cible; acceptation SMTP seule ne garantit pas la livraison en boîte de réception.")
        return 0
    except (OSError, RuntimeError, smtplib.SMTPException) as exc:
        print(f"SMTP_FAILED: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
