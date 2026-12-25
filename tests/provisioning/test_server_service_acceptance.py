"""Safe acceptance checks for mail limits and backup retention.

All backup mutations in this module use temporary directories and injected copy/dump
adapters. These tests never touch /var/backups, the production tree, or a database.
They validate the project's configured contract; they are not a live SMTP/IMAP test.
"""
from __future__ import annotations

import gzip
import shutil
import tempfile
import unittest
from datetime import date, datetime, timezone
from pathlib import Path
from unittest.mock import patch

from sae_provision.setup_server.bind import CUSTOMER_DB_ZONE, ZONE as BIND_ZONES
from sae_provision.setup_server.backups import (
    CRON,
    DATABASE_NAME,
    RETENTION_DAYS,
    run_backup,
    _sync_tree,
)
from sae_provision.setup_server.mail import DOVECOT_CONF, MAIL_DOMAIN, POSTFIX_OPTIONS
from sae_provision.setup_server.quotas import (
    QUOTA_SHIM, QUOTA_UNIT, ROOT_QUOTA_OPTIONS, enable_quotas,
)


class MailConfigurationAcceptanceTests(unittest.TestCase):
    def test_customer_zone_is_reconfigured_before_rndc_reload(self):
        source = (Path(__file__).resolve().parents[2] / "sae_provision/setup_server/bind.py").read_text()
        branch = source[source.index('if state.done("bind"):'):source.index('    log("Configuration de BIND9")')]
        self.assertLess(branch.index('run("rndc", "reconfig")'), branch.index('run("rndc", "reload", "dataminer.sae.fr")'))

    def test_customer_mail_domain_is_local_in_postfix_and_bind(self):
        self.assertIn(MAIL_DOMAIN, POSTFIX_OPTIONS["mydestination"])
        self.assertIn('zone "dataminer.sae.fr"', BIND_ZONES)
        self.assertIn("@       IN  MX  10  mail.dataminer.sae.fr.", CUSTOMER_DB_ZONE)
        self.assertRegex(CUSTOMER_DB_ZONE, r"\d{10} ; serial")

    def test_postfix_rejects_messages_above_five_megabytes(self):
        # Postfix message_size_limit includes envelope/queue overhead; configure
        # 5 MiB as required by the assignment and verify the exact value supplied.
        self.assertEqual(POSTFIX_OPTIONS["message_size_limit"], str(5 * 1024 * 1024))

    def test_dovecot_sets_one_gigabyte_mailbox_quota(self):
        self.assertIn("mail_plugins = $mail_plugins quota", DOVECOT_CONF)
        self.assertIn("quota = maildir:User quota", DOVECOT_CONF)
        self.assertIn("quota_rule = *:storage=1G", DOVECOT_CONF)
        self.assertIn("mail_plugins = $mail_plugins imap_quota", DOVECOT_CONF)
        self.assertEqual(POSTFIX_OPTIONS["home_mailbox"], "Maildir/")
        self.assertIn(MAIL_DOMAIN, POSTFIX_OPTIONS["mydestination"])

    def test_mail_configuration_requires_encrypted_authentication(self):
        self.assertIn("disable_plaintext_auth = yes", DOVECOT_CONF)
        self.assertIn("ssl = required", DOVECOT_CONF)
        self.assertEqual(POSTFIX_OPTIONS["smtpd_sasl_auth_enable"], "yes")
        self.assertEqual(POSTFIX_OPTIONS["smtpd_tls_auth_only"], "yes")

    def test_filesystem_quota_bootstrap_is_declared_but_not_per_client_allocation(self):
        self.assertEqual(set(ROOT_QUOTA_OPTIONS), {"usrquota", "grpquota"})
        self.assertIn("sae_provision.setup_server.quotas", QUOTA_SHIM)
        self.assertIn("ExecStart=/usr/local/sbin/sae-enable-quotas.sh", QUOTA_UNIT)
        with tempfile.TemporaryDirectory() as temporary:
            quota_root = Path(temporary)
            with patch("sae_provision.setup_server.quotas.run") as run:
                enable_quotas(quota_root)
            self.assertEqual([call.args for call in run.call_args_list], [
                ("quotacheck", "-cugm", str(quota_root)), ("quotaon", "-av"),
            ])
            (quota_root / "aquota.user").touch()
            (quota_root / "aquota.group").touch()
            with patch("sae_provision.setup_server.quotas.run") as run:
                enable_quotas(quota_root)
            self.assertEqual([call.args for call in run.call_args_list], [("quotaon", "-av")])


class BackupRestoreScriptSafetyTests(unittest.TestCase):
    def test_real_snapshot_restore_script_is_isolated_and_cleans_up(self):
        script = (Path(__file__).resolve().parents[2] / "tests/provisioning/restore_backup_snapshot.sh").read_text(encoding="utf-8")
        for required in (
            "docker network create --internal", "--network \"$NETWORK\"", "$SNAPSHOT_DIR:/backup:ro",
            "MARIADB_ALLOW_EMPTY_ROOT_PASSWORD=1", "trap cleanup EXIT", "trap 'exit 130' INT TERM",
            "cat /proc/1/comm", "== \"mariadbd\"", "docker rm -f", "docker network rm",
            "restore_control.sentinel", "gzip -dc", "docker inspect --format",
            "docker logs --tail 120", "diff -qr", "from sae_provision.setup_server.backups import RETENTION_DAYS, run_backup",
            "older-than-retention", "within-retention", "RETENTION_DAYS + 1", "RETENTION_DAYS - 1",
        ):
            with self.subTest(required=required):
                self.assertIn(required, script)
        self.assertNotIn("docker pull", script)


class BackupRetentionAcceptanceTests(unittest.TestCase):
    def test_backup_is_scheduled_daily_and_retains_180_days(self):
        self.assertIn("0 3 * * * root /usr/local/sbin/sae-backup.sh", CRON)
        self.assertEqual(RETENTION_DAYS, 180)

    def test_snapshot_copies_source_dumps_database_updates_latest_and_prunes_old_data(self):
        with tempfile.TemporaryDirectory(prefix="sae-backup-acceptance-") as temporary:
            root = Path(temporary)
            source = root / "source"
            backups = root / "backups"
            source.mkdir()
            (source / "sentinel.txt").write_text("isolated test payload", encoding="utf-8")

            previous = backups / "2026-06-01"
            previous.mkdir(parents=True)
            (previous / "old.txt").write_text("previous snapshot", encoding="utf-8")
            (backups / "latest").symlink_to(previous)

            stale = backups / "stale-181-days"
            recent = backups / "recent-179-days"
            stale.mkdir()
            recent.mkdir()
            now = datetime(2026, 12, 23, tzinfo=timezone.utc).timestamp()
            stale_time = now - 181 * 24 * 60 * 60
            recent_time = now - 179 * 24 * 60 * 60
            import os
            os.utime(stale, (stale_time, stale_time))
            os.utime(recent, (recent_time, recent_time))

            seen: dict[str, object] = {}

            def copy_snapshot(source_root: Path, destination: Path, link_dest: Path | None) -> None:
                seen["source"] = source_root
                seen["link_dest"] = link_dest
                shutil.copytree(source_root, destination, dirs_exist_ok=True)

            def write_test_dump(output: Path, database: str) -> None:
                seen["database"] = database
                with gzip.open(output, "wb") as stream:
                    stream.write(b"-- temporary acceptance database dump; no SQL execution")

            backup_date = date(2026, 12, 23)
            run_backup(
                backup_date,
                backup_root=backups,
                source_root=source,
                database="sae_acceptance_only",
                sync_tree=copy_snapshot,
                dump_database=write_test_dump,
                now=now,
            )

            snapshot = backups / backup_date.isoformat()
            self.assertEqual((snapshot / "sentinel.txt").read_text(encoding="utf-8"), "isolated test payload")
            with gzip.open(snapshot / "datamining.sql.gz", "rb") as stream:
                self.assertIn(b"temporary acceptance", stream.read())
            self.assertEqual(seen["source"], source)
            self.assertEqual(seen["link_dest"], previous)
            self.assertEqual(seen["database"], "sae_acceptance_only")
            self.assertTrue((backups / "latest").is_symlink())
            self.assertEqual((backups / "latest").resolve(), snapshot.resolve())
            self.assertFalse(stale.exists(), "snapshot older than 180 days must be pruned")
            self.assertTrue(recent.exists(), "snapshot younger than 180 days must be retained")
            self.assertTrue(previous.exists(), "recent previous snapshot must remain available")

    def test_rsync_uses_archive_mode_and_confines_delete_to_snapshot(self):
        with tempfile.TemporaryDirectory(prefix="sae-rsync-command-") as temporary:
            root = Path(temporary)
            source = root / "source"
            destination = root / "backups" / "snapshot"
            previous = root / "backups" / "previous"
            with patch("sae_provision.setup_server.backups.subprocess.run") as run:
                _sync_tree(source, destination, previous)
            command = run.call_args.args[0]
            self.assertEqual(command[:2], ["rsync", "-a"])
            self.assertIn("--delete", command)
            self.assertIn(f"--link-dest={previous}", command)
            self.assertEqual(command[-2:], [f"{source}/", f"{destination}/"])
            self.assertTrue(all(str(root) in argument for argument in command if argument.startswith("/")))

    def test_dump_failure_does_not_publish_a_new_latest_snapshot(self):
        with tempfile.TemporaryDirectory(prefix="sae-backup-failure-") as temporary:
            root = Path(temporary)
            source = root / "source"
            backups = root / "backups"
            source.mkdir()
            old = backups / "2026-12-22"
            old.mkdir(parents=True)
            latest = backups / "latest"
            latest.symlink_to(old)

            def copy_snapshot(source_root: Path, destination: Path, _previous: Path | None) -> None:
                shutil.copytree(source_root, destination, dirs_exist_ok=True)

            def broken_dump(_output: Path, _database: str) -> None:
                raise RuntimeError("intentional isolated dump failure")

            with self.assertRaisesRegex(RuntimeError, "intentional isolated"):
                run_backup(date(2026, 12, 23), backup_root=backups, source_root=source,
                           sync_tree=copy_snapshot, dump_database=broken_dump)
            self.assertEqual(latest.resolve(), old.resolve())

    def test_production_database_default_is_explicit(self):
        # Guardrail for reviewers: production is the default in the service entrypoint.
        # Tests must always pass a disposable DB name as done above.
        self.assertEqual(DATABASE_NAME, "datamining")


if __name__ == "__main__":
    unittest.main()
