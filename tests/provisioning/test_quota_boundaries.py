#!/usr/bin/env python3
"""Les deux chiffres du §4.7 du cahier, mesurés au lieu d'être lus.

Le cahier impose « mail ≤ 5 Mo, boîte ≤ 1 Go ». Jusqu'ici, la matrice de
traçabilité portait `Partiel` pour cette ligne, et à juste titre : la limite
Postfix n'était qu'une valeur de configuration, et la couche Dovecot du quota de
boîte (`quota_rule = *:storage=1G`) n'avait jamais été vue refuser quoi que ce
soit. Ces tests fixent le contrat des deux mesures ajoutées au canari :

- `postconf -h message_size_limit` doit valoir 5 242 880 octets, et un envoi
  authentifié de 6 Mio doit recevoir un refus 5xx ;
- `doveadm quota get` doit annoncer 1 048 576 Kio pour la boîte, puis le plugin
  doit refuser une écriture de 3 Mio sous une limite ramenée à 2 Mio par `-o`
  (même règle, valeur plus petite : rien n'est écrit en gigaoctet sur la VM).

Les tests ci-dessous n'atteignent ni l'hôte ni le réseau : ils vérifient les
analyseurs, les refus attendus, et que le canari appelle réellement ces mesures
après les contrôles de quota déjà existants.
"""
from __future__ import annotations

import importlib.util
import smtplib
import unittest
from pathlib import Path
from unittest.mock import patch

SCRIPT = Path(__file__).resolve().parents[2] / "projet/tests-manuels/test-provisioning-live.py"
spec = importlib.util.spec_from_file_location("sae_live_canary_quotas", SCRIPT)
assert spec and spec.loader
canary = importlib.util.module_from_spec(spec)
spec.loader.exec_module(canary)

QUOTA_TABLE = """Quota name\tType\tValue\tLimit\t%
User quota\tSTORAGE\t0\t1048576\t0%
User quota\tMESSAGE\t0\t-\t-
"""

OVERRIDE_TABLE = """Quota name\tType\tValue\tLimit\t%
User quota\tSTORAGE\t0\t2048\t0%
User quota\tMESSAGE\t0\t-\t-
"""


class ConstantTests(unittest.TestCase):
    def test_smtp_limit_is_five_mebibytes(self):
        # 5 × 1024 × 1024 : la valeur du cahier, pas 5 000 000.
        self.assertEqual(canary.SMTP_MESSAGE_LIMIT, 5242880)

    def test_mailbox_limit_is_one_gibibyte_in_kib(self):
        self.assertEqual(canary.DOVECOT_MAILBOX_LIMIT_KIB, 1048576)

    def test_override_is_the_same_rule_with_a_smaller_value(self):
        self.assertEqual(canary.CANARY_QUOTA_RULE, "*:storage=2M")


class QuotaTableTests(unittest.TestCase):
    def test_storage_limit_is_read_in_kib(self):
        self.assertEqual(canary.dovecot_quota_limit_from_table(QUOTA_TABLE), 1048576)

    def test_the_override_table_reports_the_smaller_limit(self):
        self.assertEqual(canary.dovecot_quota_limit_from_table(OVERRIDE_TABLE), 2048)

    def test_unlimited_is_none_not_zero(self):
        # `-` veut dire « pas de plafond » : le rendre 0 ferait croire à une
        # boîte bloquée, et un `require(limit == 0)` passerait pour une preuve.
        unlimited = "Quota name\tType\tValue\tLimit\t%\nUser quota\tSTORAGE\t0\t-\t-\n"
        self.assertIsNone(canary.dovecot_quota_limit_from_table(unlimited))

    def test_message_rows_are_not_storage_limits(self):
        self.assertIsNone(canary.dovecot_quota_limit_from_table(
            "User quota\tMESSAGE\t0\t1000\t-\n"))

    def test_garbage_is_none(self):
        for table in ("", "\n\n", "doveadm: command not found\n", "User quota\tSTORAGE\n"):
            self.assertIsNone(canary.dovecot_quota_limit_from_table(table))


class DovecotTableCommandTests(unittest.TestCase):
    """La valeur lue doit venir de `doveadm`, avec l'override passé en `-o`."""

    def run_with(self, stdout: str, returncode: int = 0, stderr: str = ""):
        calls: list[list[str]] = []

        def fake_command(args, *, input_text=None):
            calls.append(list(args))
            return canary.subprocess.CompletedProcess(args, returncode, stdout, stderr)

        with patch.object(canary, "command", fake_command):
            table = canary.dovecot_quota_table("saec1s2m1")
        return table, calls

    def test_quota_get_is_root_scoped(self):
        table, calls = self.run_with(QUOTA_TABLE)
        self.assertEqual(calls[0], ["sudo", "-n", "doveadm", "quota", "get", "-u", "saec1s2m1"])
        self.assertEqual(canary.dovecot_quota_limit_from_table(table), 1048576)

    def test_override_precedes_the_command(self):
        # `doveadm -o clé=valeur commande` : un `-o` placé après `quota` serait
        # ignoré par Dovecot, et le refus obtenu ne prouverait rien de l'override.
        captured: list[list[str]] = []

        def fake_command(args, *, input_text=None):
            captured.append(list(args))
            return canary.subprocess.CompletedProcess(args, 0, OVERRIDE_TABLE, "")

        with patch.object(canary, "command", fake_command):
            canary.dovecot_quota_table("saec1s2m1", rule="*:storage=2M")
        self.assertEqual(captured[0],
                         ["sudo", "-n", "doveadm", "-o", "plugin/quota_rule=*:storage=2M",
                          "quota", "get", "-u", "saec1s2m1"])

    def test_failure_carries_the_stderr(self):
        with self.assertRaises(canary.LiveTestError) as raised:
            self.run_with("", returncode=1, stderr="doveadm: user not found")
        self.assertIn("user not found", str(raised.exception))

    def test_an_unreadable_quota_is_not_treated_as_zero(self):
        with self.assertRaises(canary.LiveTestError):
            self.run_with("", returncode=1, stderr="pas de quota actif")


class SaveProbeTests(unittest.TestCase):
    """`doveadm save` traverse la livraison : c'est là que le plugin agit."""

    def calls_of(self, size: int, rule: str | None) -> tuple[object, list[str], str]:
        seen: list[tuple[list[str], str]] = []

        def fake_command(args, *, input_text=None):
            seen.append((list(args), input_text or ""))
            return canary.subprocess.CompletedProcess(args, 0, "", "")

        with patch.object(canary, "command", fake_command):
            canary.dovecot_save_probe("saec1s2m1", size, rule=rule)
        args, text = seen[0]
        return canary, args, text

    def test_message_carries_the_probe_subject(self):
        _, _, text = self.calls_of(1024, None)
        self.assertIn(canary.QUOTA_PROBE_SUBJECT, text)

    def test_payload_is_at_least_the_requested_size(self):
        _, _, text = self.calls_of(3 * 1024 * 1024, None)
        self.assertGreaterEqual(len(text), 3 * 1024 * 1024)

    def test_rule_is_passed_before_the_subcommand(self):
        _, args, _ = self.calls_of(1024 * 1024, "*:storage=2M")
        self.assertEqual(args[:5], ["sudo", "-n", "doveadm", "-o", "plugin/quota_rule=*:storage=2M"])
        self.assertEqual(args[5:], ["save", "-u", "saec1s2m1"])

    def test_no_rule_means_the_host_configuration(self):
        _, args, _ = self.calls_of(1024, None)
        self.assertEqual(args, ["sudo", "-n", "doveadm", "save", "-u", "saec1s2m1"])


class PostfixLimitTests(unittest.TestCase):
    def test_value_is_read_from_postconf(self):
        with patch.object(canary, "command",
                          lambda args, **k: canary.subprocess.CompletedProcess(args, 0, "5242880\n", "")):
            self.assertEqual(canary.postfix_message_size_limit(), 5242880)

    def test_sudo_is_tried_before_the_plain_binary(self):
        seen: list[list[str]] = []

        def fake_command(args, **kwargs):
            seen.append(list(args))
            return canary.subprocess.CompletedProcess(args, 0, "5242880", "")

        with patch.object(canary, "command", fake_command):
            canary.postfix_message_size_limit()
        self.assertEqual(seen[0], ["sudo", "-n", "postconf", "-h", "message_size_limit"])

    def test_plain_binary_is_the_fallback(self):
        seen: list[list[str]] = []

        def fake_command(args, **kwargs):
            seen.append(list(args))
            code = 1 if args and args[0] == "sudo" else 0
            return canary.subprocess.CompletedProcess(args, code, "5242880" if code == 0 else "", "")

        with patch.object(canary, "command", fake_command):
            self.assertEqual(canary.postfix_message_size_limit(), 5242880)
        self.assertEqual(seen[1], ["postconf", "-h", "message_size_limit"])

    def test_non_numeric_or_failing_postconf_is_none(self):
        for stdout, code in (("", 1), ("unlimited", 0), ("-", 0)):
            with patch.object(canary, "command",
                              lambda args, s=stdout, c=code, **k:
                              canary.subprocess.CompletedProcess(args, c, s, "")):
                self.assertIsNone(canary.postfix_message_size_limit())

    def test_a_missing_binary_does_not_mask_the_failure(self):
        def fake_command(args, **kwargs):
            if args and args[0] == "sudo":
                return canary.subprocess.CompletedProcess(args, 127, "", "postconf introuvable")
            raise FileNotFoundError("postconf")

        with patch.object(canary, "command", fake_command):
            self.assertIsNone(canary.postfix_message_size_limit())


class FakeSmtp:
    """Client SMTP minimal : seules les méthodes utilisées par la sonde existent."""

    def __init__(self, behaviour, calls):
        self.behaviour = behaviour
        self.calls = calls

    def starttls(self, context=None):
        self.calls.append("starttls")

    def login(self, username, password):
        self.calls.append("login")

    def sendmail(self, sender, recipients, message):
        self.calls.append(f"sendmail:{len(message)}")
        return self.behaviour()

    def quit(self):
        self.calls.append("quit")


class OversizedRefusalTests(unittest.TestCase):
    def probe(self, behaviour, listening=(587,)):
        calls: list[str] = []

        def fake_smtp(host, port, timeout=None, context=None):
            return FakeSmtp(behaviour, calls)

        with patch.object(canary, "port_listening", lambda host, port, timeout=3.0: port in listening):
            with patch.object(canary.smtplib, "SMTP", fake_smtp):
                with patch.object(canary.smtplib, "SMTP_SSL", fake_smtp):
                    result = canary.smtp_oversized_refusal(
                        "192.168.56.10", ["saec1s2m1"], "secret", 5242880)
        return result, calls

    def test_data_phase_refusal_is_reported_verbatim(self):
        refusal, _ = self.probe(lambda: (_ for _ in ()).throw(
            smtplib.SMTPDataError(552, b"5.3.4 Message size exceeds fixed limit")))
        self.assertEqual(refusal, "552 5.3.4 Message size exceeds fixed limit")

    def test_sender_refusal_counts_because_smtplib_sends_size(self):
        refusal, _ = self.probe(lambda: (_ for _ in ()).throw(
            smtplib.SMTPSenderRefused(552, b"5.3.4 Message size exceeds fixed limit", "a@b")))
        self.assertEqual(refusal, "552 5.3.4 Message size exceeds fixed limit")

    def test_acceptance_is_a_failure(self):
        with self.assertRaises(canary.LiveTestError) as raised:
            self.probe(lambda: {})
        self.assertIn("accepted", str(raised.exception))

    def test_recipient_refusal_is_not_mistaken_for_a_size_refusal(self):
        def refuse_recipient():
            raise smtplib.SMTPRecipientsRefused({"a@b": (550, b"unknown user")})

        with self.assertRaises(canary.LiveTestError) as raised:
            self.probe(refuse_recipient)
        self.assertIn("before the body", str(raised.exception))

    def test_disconnection_without_refusal_is_reported(self):
        def drop():
            raise smtplib.SMTPServerDisconnected("connection reset")

        with self.assertRaises(canary.LiveTestError) as raised:
            self.probe(drop)
        self.assertIn("without an SMTP refusal", str(raised.exception))

    def test_no_submission_port_means_no_measurement(self):
        refusal, calls = self.probe(lambda: {}, listening=())
        self.assertIsNone(refusal)
        self.assertEqual(calls, [])

    def test_the_probe_is_heavier_than_the_limit(self):
        _, calls = self.probe(lambda: (_ for _ in ()).throw(
            smtplib.SMTPDataError(552, b"5.3.4 Message size exceeds fixed limit")))
        sent = int(calls[2].split(":")[1])
        self.assertGreater(sent, 5242880)


class SourceGuardTests(unittest.TestCase):
    """Les mesures doivent être branchées dans la séquence, pas seulement définies."""

    def setUp(self):
        self.source = SCRIPT.read_text(encoding="utf-8")

    def test_oversized_submission_follows_the_submission_login(self):
        submission = self.source.index('live mailbox SMTP submission auth')
        measure = self.source.index('refusal = smtp_oversized_refusal(')
        self.assertLess(submission, measure)

    def test_postconf_is_measured_before_the_send(self):
        limit = self.source.index('size_limit = postfix_message_size_limit()')
        send = self.source.index('refusal = smtp_oversized_refusal(')
        self.assertLess(limit, send)

    def test_dovecot_checks_follow_the_filesystem_quota_proof(self):
        filesystem = self.source.index('live mailbox quota refuses the overflow')
        storage = self.source.index('table = dovecot_quota_table(mailbox_account)')
        self.assertLess(filesystem, storage)

    def test_override_is_validated_before_being_used(self):
        override = self.source.index('override_table = dovecot_quota_table(')
        refusal = self.source.index('refused = dovecot_save_probe(')
        self.assertLess(override, refusal)

    def test_an_ignored_override_stops_the_canary(self):
        self.assertIn('the -o plugin/quota_rule override is not honoured', self.source)

    def test_the_probe_messages_are_removed(self):
        self.assertIn('"subject", QUOTA_PROBE_SUBJECT', self.source)

    def test_no_measurement_is_skipped_silently(self):
        # Le seul cas non mesuré (pas de port de soumission) est annoncé par SKIP.
        self.assertIn('SKIP: no SMTP submission port listening; oversized message not exercised',
                      self.source)


if __name__ == "__main__":
    unittest.main()
