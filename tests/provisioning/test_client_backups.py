"""Preuve de la sauvegarde quotidienne par client (CDC §3.1, §4.2, §4.7).

Chaque client possède son propre espace `/var/backups/sae/clients/<compte>`,
réservé au provisioning, hors racine web, et un compte `<compte>b` qui en est
propriétaire (quota de l'offre, accès SFTP en lecture). Ces tests vérifient :

  1. chaque compte client est copié dans SON espace, et nulle part ailleurs ;
  2. l'instantané est en lecture seule (répertoires 0555, fichiers 0440) ;
  3. `latest` désigne le dernier instantané ;
  4. la rétention de 180 jours ne purge que les instantanés trop vieux ;
  5. aucun espace n'est créé implicitement pour un compte sans réservation ;
  6. les commandes installées (shim, cron 03:30, logrotate) sont conformes, et
     l'option `--chown` place bien les copies sous le compte de sauvegarde.

Tout est exécuté dans un répertoire temporaire : aucune écriture hors du test.
"""
from __future__ import annotations

import os
import subprocess
import tempfile
import unittest
from datetime import date, datetime, timezone
from pathlib import Path
from unittest.mock import patch

from sae_provision.setup_server.common import SetupState
from sae_provision.setup_server.client_backups import (
    ACCOUNT_PATTERN,
    CRON,
    SHIM,
    _lock_down,
    _prune,
    _sync_client_tree,
    backup_account,
    configure_client_backups,
    retention_days,
    run_client_backup,
)


def copy_tree(source: Path, destination: Path, owner: str) -> None:
    """Synchronisation simulée : copie récursive + enregistrement du propriétaire."""
    for path in sorted(source.rglob("*")):
        target = destination / path.relative_to(source)
        if path.is_dir():
            target.mkdir(parents=True, exist_ok=True)
        else:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(path.read_bytes())
    (destination / ".owner").write_text(owner, encoding="utf-8")


class ClientBackupTests(unittest.TestCase):
    def setUp(self):
        self._temporary = tempfile.TemporaryDirectory(prefix="sae-client-backup-")
        self.addCleanup(self._temporary.cleanup)
        self.root = Path(self._temporary.name)
        self.tenants = self.root / "tenants"
        self.backups = self.root / "clients"
        (self.tenants / "saec81s7" / "public").mkdir(parents=True)
        (self.tenants / "saec81s7" / "public" / "index.php").write_text("<?php echo 1;\n",
                                                                       encoding="utf-8")
        (self.tenants / "saec81s7" / "notes.txt").write_text("brouillon client\n", encoding="utf-8")
        (self.backups / "saec81s7").mkdir(parents=True)
        (self.tenants / "saec81s9" / "public").mkdir(parents=True)
        (self.tenants / "saec81s9" / "public" / "index.html").write_text("<h1>9</h1>\n",
                                                                        encoding="utf-8")
        (self.backups / "saec81s9").mkdir(parents=True)

    def test_each_client_is_copied_into_its_own_space(self):
        saved = run_client_backup(date(2026, 12, 26), tenant_root=self.tenants,
                                 backup_root=self.backups, retention=180, sync=copy_tree,
                                 lock=_lock_down, now=datetime(2026, 12, 26, 4, 0,
                                                              tzinfo=timezone.utc).timestamp())
        self.assertEqual(saved, ["saec81s7", "saec81s9"])

        snapshot = self.backups / "saec81s7" / "2026-12-26"
        self.assertEqual((snapshot / "public" / "index.php").read_text(encoding="utf-8"),
                         "<?php echo 1;\n")
        self.assertEqual((snapshot / "notes.txt").read_text(encoding="utf-8"),
                         "brouillon client\n")
        self.assertEqual((snapshot / ".owner").read_text(encoding="utf-8"), "saec81s7b")
        # Le second client a son propre instantané : aucun mélange.
        other = self.backups / "saec81s9" / "2026-12-26"
        self.assertTrue((other / "public" / "index.html").is_file())
        self.assertFalse((other / "notes.txt").exists())
        self.assertEqual((other / ".owner").read_text(encoding="utf-8"), "saec81s9b")

    def test_snapshot_is_read_only_and_latest_points_to_it(self):
        run_client_backup(date(2026, 12, 26), tenant_root=self.tenants, backup_root=self.backups,
                          retention=180, sync=copy_tree, lock=_lock_down,
                          now=datetime(2026, 12, 26, 4, 0, tzinfo=timezone.utc).timestamp())
        snapshot = self.backups / "saec81s7" / "2026-12-26"
        self.assertEqual(snapshot.stat().st_mode & 0o777, 0o555)
        self.assertEqual((snapshot / "public").stat().st_mode & 0o777, 0o555)
        self.assertEqual((snapshot / "notes.txt").stat().st_mode & 0o777, 0o440)
        latest = self.backups / "saec81s7" / "latest"
        self.assertTrue(latest.is_symlink())
        self.assertEqual(latest.resolve(), snapshot.resolve())

    def test_retention_keeps_six_months_and_prunes_older_snapshots(self):
        space = self.backups / "saec81s7"
        now = datetime(2026, 12, 26, 4, 0, tzinfo=timezone.utc).timestamp()
        old = space / "2026-06-01"
        recent = space / "2026-12-01"
        old.mkdir()
        recent.mkdir()
        old_time = now - 181 * 24 * 3600
        recent_time = now - 25 * 24 * 3600
        os.utime(old, (old_time, old_time))
        os.utime(recent, (recent_time, recent_time))

        run_client_backup(date(2026, 12, 26), tenant_root=self.tenants, backup_root=self.backups,
                          retention=180, sync=copy_tree, lock=_lock_down, now=now)
        self.assertFalse(old.exists(), "un instantané de plus de 180 jours doit être purgé")
        self.assertTrue(recent.exists(), "un instantané de moins de 180 jours est conservé")
        self.assertTrue((space / "2026-12-26").is_dir())

    def test_rerunning_the_same_day_replaces_the_locked_snapshot(self):
        # Un instantané en 0555 ne peut pas être resynchronisé : rejouer la
        # sauvegarde le même jour doit repartir d'une copie propre, et non échouer
        # sur un rsync en lecture seule.
        now = datetime(2026, 12, 26, 4, 0, tzinfo=timezone.utc).timestamp()
        run_client_backup(date(2026, 12, 26), tenant_root=self.tenants, backup_root=self.backups,
                          retention=180, sync=copy_tree, lock=_lock_down, now=now)
        (self.tenants / "saec81s7" / "notes.txt").unlink()
        (self.tenants / "saec81s7" / "public" / "index.php").write_text("<?php echo 2;\n",
                                                                       encoding="utf-8")
        run_client_backup(date(2026, 12, 26), tenant_root=self.tenants, backup_root=self.backups,
                          retention=180, sync=copy_tree, lock=_lock_down, now=now)
        snapshot = self.backups / "saec81s7" / "2026-12-26"
        self.assertEqual((snapshot / "public" / "index.php").read_text(encoding="utf-8"),
                         "<?php echo 2;\n")
        self.assertFalse((snapshot / "notes.txt").exists(),
                         "un instantané rejoué ne doit pas conserver un fichier supprimé")
        self.assertEqual(snapshot.stat().st_mode & 0o777, 0o555)

    def test_never_creates_a_space_for_an_unprovisioned_client(self):
        (self.tenants / "saec77s3" / "public").mkdir(parents=True)
        saved = run_client_backup(date(2026, 12, 26), tenant_root=self.tenants,
                                  backup_root=self.backups, retention=180, sync=copy_tree,
                                  lock=_lock_down, now=0.0)
        self.assertEqual(saved, ["saec81s7", "saec81s9"])
        self.assertFalse((self.backups / "saec77s3").exists(),
                         "l'espace est réservé par le provisioning, jamais par la sauvegarde")

    def test_pruning_removes_read_only_snapshots(self):
        space = self.backups / "saec81s7"
        stale = space / "2026-01-02"
        stale.mkdir()
        (stale / "index.php").write_text("vieux\n", encoding="utf-8")
        _lock_down(stale)
        self.assertEqual((stale / "index.php").stat().st_mode & 0o777, 0o440)
        now = datetime(2026, 12, 26, 4, 0, tzinfo=timezone.utc).timestamp()
        aged = now - 200 * 24 * 3600
        os.utime(stale, (aged, aged))
        removed = _prune(space, "2026-12-26", 180, now)
        self.assertEqual(removed, ["2026-01-02"])
        self.assertFalse(stale.exists())

    def test_backup_account_naming_is_consistent_with_the_provisioner(self):
        self.assertEqual(backup_account("saec81s7"), "saec81s7b")
        self.assertTrue(ACCOUNT_PATTERN.fullmatch("saec81s7"))
        self.assertFalse(ACCOUNT_PATTERN.fullmatch("saec81s7b"))
        self.assertFalse(ACCOUNT_PATTERN.fullmatch("latest"))
        self.assertFalse(ACCOUNT_PATTERN.fullmatch("../etc"))

    def test_retention_comes_from_the_provisioning_policy(self):
        policy = self.root / "policy.json"
        policy.write_text('{"backup_retention_days": 90}', encoding="utf-8")
        self.assertEqual(retention_days(policy), 90)
        policy.write_text('{"backup_retention_days": null}', encoding="utf-8")
        self.assertEqual(retention_days(policy), 180)
        policy.write_text("not json", encoding="utf-8")
        self.assertEqual(retention_days(policy), 180)
        self.assertEqual(retention_days(self.root / "absent.json"), 180)

    def test_rsync_keeps_archive_mode_and_puts_copies_under_the_backup_account(self):
        destination = self.backups / "saec81s7" / "2026-12-26"
        with patch("sae_provision.setup_server.client_backups.subprocess.run") as run:
            _sync_client_tree(self.tenants / "saec81s7", destination, "saec81s7b")
        command = run.call_args_list[0].args[0]
        self.assertEqual(command[:2], ["rsync", "-a"])
        self.assertIn("--delete", command)
        # Utilisateur ET groupe : sans le groupe explicite, les fichiers publiés
        # resteraient dans le groupe de la source (www-data).
        self.assertIn("--chown=saec81s7b:saec81s7b", command)
        self.assertEqual(command[-2:], [f"{self.tenants / 'saec81s7'}/", f"{destination}/"])
        self.assertTrue(all(str(self.root) in argument
                            for argument in command if argument.startswith("/")))
        # Le répertoire daté, créé avant la copie, n'est pas couvert par --chown.
        self.assertEqual(run.call_args_list[1].args[0],
                         ["chown", "saec81s7b:saec81s7b", str(destination)])

    def test_scheduled_hook_runs_daily_after_the_global_backup(self):
        self.assertIn("30 3 * * *", CRON)
        self.assertIn("/usr/local/sbin/sae-client-backup.sh", CRON)
        self.assertIn("/var/log/sae-client-backup.log", CRON)
        self.assertIn("python3 -m sae_provision.setup_server.client_backups", SHIM)
        self.assertIn("set -euo pipefail", SHIM)


class ClientBackupInstallTests(unittest.TestCase):
    """La tâche planifiée est installée une fois, avec les bons chemins et droits."""

    def test_installation_writes_the_daily_hook_once(self):
        with tempfile.TemporaryDirectory(prefix="sae-client-backup-install-") as temporary:
            backup_root = Path(temporary) / "clients"
            written: list[tuple[str, int]] = []

            def record(path, content, mode):
                written.append((str(path), mode))
                self.assertIn("sae-client-backup", str(path))

            # L'état d'installation vit hors de /var/lib dans ce test : aucune
            # écriture sur l'hôte, même pour un marqueur.
            with patch("sae_provision.setup_server.client_backups.BACKUP_ROOT", backup_root), \
                 patch("sae_provision.setup_server.common.STATE_DIR",
                       Path(temporary) / "state"), \
                 patch("sae_provision.setup_server.client_backups.write_file",
                       side_effect=record):
                (Path(temporary) / "state").mkdir()
                state = SetupState()
                configure_client_backups(state)
                self.assertTrue(state.done("client-backups"))
                self.assertTrue(backup_root.is_dir(), "la racine des sauvegardes est créée")
                first = list(written)
                configure_client_backups(state)

            self.assertEqual(written, first, "une seconde exécution ne réinstalle rien")
            self.assertEqual([path for path, _ in first],
                             ["/usr/local/sbin/sae-client-backup.sh",
                              "/etc/cron.d/sae-client-backup",
                              "/etc/logrotate.d/sae-client-backup"])
            self.assertEqual([mode for _, mode in first], [0o750, 0o644, 0o644])


if __name__ == "__main__":
    unittest.main()
