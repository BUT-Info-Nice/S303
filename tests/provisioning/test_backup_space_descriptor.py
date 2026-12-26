#!/usr/bin/env python3
"""Descripteur d'espace de sauvegarde côté helper root (§4.2).

Le client doit accéder à son espace de sauvegarde. `/var/backups/sae/clients` est
en `0700 root` : l'application PHP ne peut pas lire le disque, et ne doit pas
pouvoir le faire — un serveur web qui parcourt les sauvegardes de tous les clients
transforme une faille applicative en fuite de données de tout le monde. Le helper
root décrit donc l'espace, et ne publie que des agrégats.

Ces tests fixent les propriétés qui comptent :

* le compte est **dérivé** du couple (client, service) : aucun chemin fourni par
  l'appelant, donc aucun identifiant d'un autre client ne peut désigner son espace ;
* un espace absent n'est pas une erreur (`present: false`) : l'interface distingue
  « rien encore » d'un helper en échec ;
* seuls les répertoires datés comptent — `latest` est un lien symbolique, et un
  fichier parasite à la racine de l'espace n'est pas un instantané ;
* un parcours borné se signale (`complete: false`) au lieu d'afficher un total
  partiel comme une mesure ;
* aucun nom de fichier, aucun chemin interne ne sort du helper.
"""
from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from sae_provision.customer_resources import (
    BACKUP_SPACE_MAX_FILES,
    BACKUP_SPACE_MAX_SNAPSHOTS,
    DISABLED_MESSAGE,
    LocalTenantProvisioner,
    ProvisionConfig,
    ProvisionRequest,
    ProvisioningError,
    backup_account,
    enabled_from_policy,
    require_enabled,
)

ACCOUNT = "saec7s9"


def request(**overrides: object) -> ProvisionRequest:
    payload = {"version": 1, "kind": "backup-space", "client_id": 7, "service_id": 9}
    payload.update(overrides)
    return ProvisionRequest.from_payload(payload)


class BackupSpaceCase(unittest.TestCase):
    def setUp(self) -> None:
        self.root = Path(tempfile.mkdtemp())
        self.config = ProvisionConfig(
            web_root=self.root / "tenants",
            apache_sites=self.root / "sites",
            local_zone="dataminer.sae.fr",
            zone_file=self.root / "zone",
            server_ip="192.168.56.10",
            secret_root=self.root / "secrets",
            backup_root=self.root / "backups",
            backup_retention_days=180,
        )
        self.provisioner = LocalTenantProvisioner(self.config, dry_run=True)
        self.space = self.config.backup_root / ACCOUNT

    def describe(self, **overrides: object) -> dict:
        # Le descripteur est une lecture : on ne teste pas les privilèges ici, mais
        # le fait qu'il refuse de travailler sans root est vérifié plus bas.
        with patch.object(LocalTenantProvisioner, "_require_root", lambda self: None):
            return self.provisioner.describe_backup_space(request(**overrides))

    def snapshot(self, day: str, files: dict[str, int]) -> None:
        directory = self.space / day
        directory.mkdir(parents=True)
        for name, size in files.items():
            (directory / name).write_bytes(b"x" * size)


class AccountDerivationTests(BackupSpaceCase):
    def test_account_is_derived_from_the_ids(self):
        described = self.describe()
        self.assertEqual(described["account"], "saec7s9b")
        self.assertEqual(described["hosting_account"], ACCOUNT)

    def test_the_suffix_is_the_one_the_backup_cron_uses(self):
        self.assertEqual(backup_account("saec1s2"), "saec1s2b")

    def test_a_path_in_the_payload_cannot_move_the_space(self):
        # `local_name` n'est pas validé comme un chemin pour ce type de ressource :
        # le descripteur doit l'ignorer complètement.
        described = self.describe(local_name="../../etc")
        self.assertEqual(described["hosting_account"], ACCOUNT)
        self.assertNotIn("etc", str(described))

    def test_another_client_id_designates_another_space(self):
        # Deux clients ne peuvent pas se retrouver sur le même espace : c'est le
        # sens de « le compte est dérivé, jamais fourni ».
        other = self.describe(client_id=8, service_id=9)
        self.assertEqual(other["account"], "saec8s9b")
        self.assertEqual(other["hosting_account"], "saec8s9")


class AbsentSpaceTests(BackupSpaceCase):
    def test_no_directory_is_not_an_error(self):
        described = self.describe()
        self.assertFalse(described["present"])
        self.assertEqual(described["snapshots"], [])
        self.assertIsNone(described["latest"])

    def test_an_empty_space_is_present_without_snapshot(self):
        self.space.mkdir(parents=True)
        described = self.describe()
        self.assertTrue(described["present"])
        self.assertEqual(described["snapshots"], [])
        self.assertIsNone(described["latest"])

    def test_retention_comes_from_the_policy(self):
        self.assertEqual(self.describe()["retention_days"], 180)
        shorter = ProvisionConfig(
            web_root=self.config.web_root, apache_sites=self.config.apache_sites,
            local_zone=self.config.local_zone, zone_file=self.config.zone_file,
            server_ip=self.config.server_ip, secret_root=self.config.secret_root,
            backup_root=self.config.backup_root, backup_retention_days=90,
        )
        provisioner = LocalTenantProvisioner(shorter, dry_run=True)
        with patch.object(LocalTenantProvisioner, "_require_root", lambda self: None):
            described = provisioner.describe_backup_space(request())
        self.assertEqual(described["retention_days"], 90)


class SnapshotListingTests(BackupSpaceCase):
    def test_only_dated_directories_are_snapshots(self):
        self.space.mkdir(parents=True)
        self.snapshot("2026-12-26", {"index.html": 8223})
        (self.space / "latest").symlink_to("2026-12-26")
        (self.space / "notes.txt").write_text("pas un instantané")
        (self.space / "2026-12-2").mkdir()
        (self.space / "2026-13-45").mkdir()  # une date impossible reste un nom de dossier
        described = self.describe()
        self.assertEqual([entry["date"] for entry in described["snapshots"]], ["2026-12-26"])

    def test_snapshots_are_listed_newest_first(self):
        self.space.mkdir(parents=True)
        for day in ("2026-12-24", "2026-12-26", "2026-12-25"):
            self.snapshot(day, {})
        described = self.describe()
        self.assertEqual([entry["date"] for entry in described["snapshots"]],
                         ["2026-12-26", "2026-12-25", "2026-12-24"])
        self.assertEqual(described["latest"], "2026-12-26")

    def test_files_and_bytes_are_summed(self):
        self.space.mkdir(parents=True)
        self.snapshot("2026-12-26", {"index.html": 1000, "logo.png": 23})
        described = self.describe()
        entry = described["snapshots"][0]
        self.assertEqual(entry["files"], 2)
        self.assertEqual(entry["bytes"], 1023)
        self.assertTrue(entry["complete"])

    def test_nested_directories_count(self):
        self.space.mkdir(parents=True)
        nested = self.space / "2026-12-26" / "public" / "img"
        nested.mkdir(parents=True)
        (nested / "a.png").write_bytes(b"x" * 10)
        entry = self.describe()["snapshots"][0]
        self.assertEqual(entry["files"], 1)
        self.assertEqual(entry["bytes"], 10)

    def test_no_file_name_leaves_the_helper(self):
        self.space.mkdir(parents=True)
        self.snapshot("2026-12-26", {"secret-client.txt": 12})
        described = self.describe()
        self.assertNotIn("secret-client.txt", str(described))
        self.assertEqual(set(described["snapshots"][0]),
                         {"date", "files", "bytes", "complete"})

    def test_no_internal_path_leaves_the_helper(self):
        self.space.mkdir(parents=True)
        self.snapshot("2026-12-26", {})
        described = self.describe()
        self.assertNotIn(str(self.config.backup_root), str(described))
        self.assertNotIn("backups", str(described))


class TruncationTests(BackupSpaceCase):
    def test_a_bounded_walk_is_flagged_incomplete(self):
        self.space.mkdir(parents=True)
        self.snapshot("2026-12-26", {"a": 1, "b": 1, "c": 1})
        with patch("sae_provision.customer_resources.BACKUP_SPACE_MAX_FILES", 2):
            entry = self.describe()["snapshots"][0]
        self.assertFalse(entry["complete"])
        self.assertEqual(entry["files"], 2)

    def test_the_snapshot_list_is_bounded(self):
        self.space.mkdir(parents=True)
        for day in ("2026-12-20", "2026-12-21", "2026-12-22", "2026-12-23"):
            self.snapshot(day, {})
        with patch("sae_provision.customer_resources.BACKUP_SPACE_MAX_SNAPSHOTS", 2):
            described = self.describe()
        self.assertEqual([entry["date"] for entry in described["snapshots"]],
                         ["2026-12-23", "2026-12-22"])
        self.assertEqual(described["latest"], "2026-12-23")

    def test_the_bounds_are_sane(self):
        # Une borne trop basse cacherait des instantanés légitimes ; une borne
        # absente ferait parcourir un espace entier à chaque affichage de page.
        self.assertGreaterEqual(BACKUP_SPACE_MAX_SNAPSHOTS, 30)
        self.assertLessEqual(BACKUP_SPACE_MAX_SNAPSHOTS, 400)
        self.assertGreaterEqual(BACKUP_SPACE_MAX_FILES, 1000)


class PrivilegeAndKindTests(BackupSpaceCase):
    def test_root_is_required(self):
        with patch.object(LocalTenantProvisioner, "_require_root",
                          side_effect=ProvisioningError("must run as root")):
            with self.assertRaises(ProvisioningError):
                self.provisioner.describe_backup_space(request())

    def test_the_kind_is_accepted_on_the_protocol(self):
        self.assertEqual(request().kind, "backup-space")

    def test_an_impossible_date_is_not_a_snapshot(self):
        from sae_provision.customer_resources import is_snapshot_name
        self.assertTrue(is_snapshot_name("2026-12-26"))
        for name in ("2026-13-45", "2026-02-30", "2026-12-2", "26-12-2026", "latest", ""):
            self.assertFalse(is_snapshot_name(name), name)

    def test_unknown_kinds_stay_rejected(self):
        for kind in ("backup", "backups", "backup-space-all", "backup_space"):
            with self.assertRaises(ProvisioningError):
                request(kind=kind)


class PolicyGateTests(unittest.TestCase):
    """Politique au repos : la lecture passe, l'écriture non.

    Relevé sur `sae-server` le 26/12/2026 : la description de l'espace de
    sauvegarde a répondu `System provisioning is disabled in the root-owned config.`
    — la page cliente serait donc vide dans l'état de rendu, alors que les copies
    existent. Le verrou d'écriture ne doit pas devenir un verrou de lecture ; il ne
    doit pas non plus s'assouplir ailleurs.
    """

    def test_an_enabled_policy_is_reported_as_such(self):
        self.assertTrue(enabled_from_policy({"enabled": True}))

    def test_a_policy_at_rest_is_refused_by_default(self):
        with self.assertRaises(ProvisioningError) as raised:
            enabled_from_policy({"enabled": False})
        self.assertEqual(str(raised.exception), DISABLED_MESSAGE)

    def test_a_policy_at_rest_can_be_read_when_explicitly_tolerated(self):
        self.assertFalse(enabled_from_policy({"enabled": False}, allow_disabled=True))
        self.assertTrue(enabled_from_policy({"enabled": True}, allow_disabled=True))

    def test_a_policy_without_the_flag_is_invalid_not_disabled(self):
        for data in ({}, {"enabled": "true"}, {"enabled": 1}, None, "enabled"):
            with self.assertRaises(ProvisioningError) as raised:
                enabled_from_policy(data, allow_disabled=True)
            self.assertIn("no `enabled` flag", str(raised.exception))

    def test_only_the_backup_space_read_survives_a_resting_policy(self):
        require_enabled("backup-space", False)
        for kind in ("hosting", "database", "mailbox", "mailbox-password-reset",
                     "local-domain", "suspension", "backup", ""):
            with self.assertRaises(ProvisioningError) as raised:
                require_enabled(kind, False)
            self.assertEqual(str(raised.exception), DISABLED_MESSAGE, kind)

    def test_an_enabled_policy_authorises_every_kind(self):
        for kind in ("hosting", "backup-space", "suspension"):
            require_enabled(kind, True)


class RestingPolicyProvisionerTests(BackupSpaceCase):
    """Bout en bout : le descripteur répond, les écritures sont refusées."""

    def resting(self) -> LocalTenantProvisioner:
        config = ProvisionConfig(
            web_root=self.config.web_root, apache_sites=self.config.apache_sites,
            local_zone=self.config.local_zone, zone_file=self.config.zone_file,
            server_ip=self.config.server_ip, secret_root=self.config.secret_root,
            backup_root=self.config.backup_root, enabled=False,
        )
        return LocalTenantProvisioner(config, dry_run=True)

    def test_the_description_still_answers(self):
        self.space.mkdir(parents=True)
        self.snapshot("2026-12-26", {"index.html": 8223})
        with patch.object(LocalTenantProvisioner, "_require_root", lambda self: None):
            described = self.resting().provision(request())
        self.assertTrue(described["present"])
        self.assertEqual(described["latest"], "2026-12-26")

    def test_a_write_is_refused_before_any_system_probe(self):
        for kind in ("hosting", "mailbox", "database", "suspension"):
            payload = {"version": 1, "kind": kind, "client_id": 7, "service_id": 9}
            if kind == "hosting":
                payload["local_name"] = "c7-s9.dataminer.sae.fr"
            if kind == "suspension":
                payload["state"] = "suspendu"
            with patch.object(LocalTenantProvisioner, "_require_root", lambda self: None):
                with patch.object(LocalTenantProvisioner, "_require_commands",
                                  side_effect=AssertionError("aucune sonde ne doit partir")):
                    with self.assertRaises(ProvisioningError) as raised:
                        self.resting().provision(ProvisionRequest.from_payload(payload))
            self.assertEqual(str(raised.exception), DISABLED_MESSAGE, kind)


if __name__ == "__main__":
    unittest.main()
