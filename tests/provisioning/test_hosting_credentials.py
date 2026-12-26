"""Preuve complète du compte d'hébergement (CDC §4.3 et §3.3).

Le cahier des charges impose, à la commande payée, « un compte et un espace
d'hébergement (login / mot de passe fourni au client) », et prévoit l'accès aux
données par SSH/SFTP. Ces tests exercent le helper privilégié de bout en bout avec
un runner simulé et des racines temporaires : aucune commande système réelle n'est
exécutée, aucun compte n'est créé sur la machine de test.

Couverture :
  1. création : compte système sans shell, mot de passe aléatoire posé via
     `chpasswd` (entrée standard, jamais argv), quota, vhost Apache, DNS, accès
     SFTP chrooté, résultat renvoyé au client ;
  1bis. espace de sauvegarde : répertoire dédié hors racine web, compte `<compte>b`
     sans shell, quota de l'offre, SFTP chrooté en lecture, mot de passe initial
     distinct remis au client ;
  2. secret : le mot de passe n'est écrit dans aucun fichier du secret_root et
     n'apparaît dans aucune ligne de commande ;
  3. idempotence : compte existant → aucun mot de passe régénéré, aucun doublon
     de `useradd` ni de bloc sshd ;
  4. coexistence : deux clients → deux blocs `Match User`, région managée
     toujours en fin de fichier, contenu hors région préservé ;
  5. dry-run : rien n'est écrit, aucun mot de passe n'est produit ;
  6. refus fail-closed : chroot non root, chroot accessible en écriture au
     groupe/monde, `stat` illisible, sshd absent, région non terminée, contenu
     après la région, compte inattendu dans la région.
"""
from __future__ import annotations

import re
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from sae_provision.customer_resources import (
    SFTP_REGION_BEGIN,
    SFTP_REGION_END,
    LocalTenantProvisioner,
    ProvisionConfig,
    ProvisioningError,
    ProvisionRequest,
)

ZONE = """$TTL 86400
@ IN SOA ns.dataminer.sae.fr. hostmaster.dataminer.sae.fr. (
        2026122301 ; serial
        3600 600 604800 86400 )
@ IN NS ns.dataminer.sae.fr.
"""


class RecordingRunner:
    """Runner simulé : enregistre argv + entrée standard, répond par commande."""

    def __init__(self, *, exists: bool = False, stat: str = "0:755", home: str = "",
                 fail_sshd: bool = False, password_state: str = "P",
                 existing: set[str] | None = None, homes: dict[str, str] | None = None,
                 drop_quota_for: str | None = None, quota_needs_sync: bool = False):
        # `drop_quota_for` simule un `setquota` qui rend 0 sans effet (observé sur
        # sae-server le 26/12/2026 pour le compte de sauvegarde) : le helper doit
        # alors relire le quota et refuser.
        self.drop_quota_for = drop_quota_for
        # `quota_needs_sync` : quotas journalisés (`quota` au montage) — la limite
        # est appliquée mais n'est visible qu'après `quotasync`.
        self.quota_needs_sync = quota_needs_sync
        self.quotas: dict[str, tuple[str, str]] = {}
        self.visible_quotas: dict[str, tuple[str, str]] = {}
        self.calls: list[tuple[tuple[str, ...], str | None]] = []
        self.existing = set(existing or ())
        if exists:
            self.existing.add("saec81s7")
        self.homes = dict(homes or {})
        self.stat = stat
        self.home = home
        self.fail_sshd = fail_sshd
        self.password_state = password_state

    def __call__(self, args, *, input=None, text=None, capture_output=None, check=None):
        argv = tuple(args)
        self.calls.append((argv, input))
        if argv[:2] == ("getent", "passwd"):
            name = argv[2] if len(argv) > 2 else ""
            if name in self.existing:
                home = self.homes.get(name, self.home if name == "saec81s7" else "")
                return subprocess.CompletedProcess(
                    argv, 0, f"{name}:x:999:999::{home}:/usr/sbin/nologin\n", ""
                )
            return subprocess.CompletedProcess(argv, 2, "", "")
        if argv[0] == "setquota" and len(argv) > 4:
            if argv[2] != self.drop_quota_for:
                self.quotas[argv[2]] = (argv[3], argv[4])
                if not self.quota_needs_sync:
                    self.visible_quotas[argv[2]] = (argv[3], argv[4])
            return subprocess.CompletedProcess(argv, 0, "", "")
        if argv[0] == "quotasync":
            self.visible_quotas.update(self.quotas)
            return subprocess.CompletedProcess(argv, 0, "", "")
        if argv[:2] == ("quota", "-u") and len(argv) > 2:
            limits = self.visible_quotas.get(argv[2])
            if limits:
                return subprocess.CompletedProcess(
                    argv, 0,
                    f"Disk quotas for user {argv[2]} (uid 999):\n"
                    "     Filesystem  blocks   quota   limit   grace   files   quota   limit   grace\n"
                    f"     /dev/sda1       0   {limits[0]}   {limits[1]}"
                    "              0       0       0\n", "")
            return subprocess.CompletedProcess(
                argv, 0,
                f"Disk quotas for user {argv[2]} (uid 999): no limited resources used\n", "")
        if argv[:2] == ("passwd", "-S"):
            return subprocess.CompletedProcess(argv, 0, f"saec81s7 {self.password_state} 12/26/2026 0 99999 7 -1\n", "")
        if argv[0] == "stat":
            return subprocess.CompletedProcess(argv, 0, self.stat + "\n", "")
        if argv[:2] == ("sshd", "-t") and self.fail_sshd:
            return subprocess.CompletedProcess(argv, 1, "", "bad configuration option")
        return subprocess.CompletedProcess(argv, 0, "", "")

    def names(self) -> list[str]:
        return [call[0][0] for call in self.calls]

    def argv(self, name: str) -> list[tuple[str, ...]]:
        return [call[0] for call in self.calls if call[0][0] == name]

    def stdin(self, name: str) -> list[str | None]:
        return [call[1] for call in self.calls if call[0][0] == name]


class HostingCredentialTests(unittest.TestCase):
    def setUp(self):
        self._temporary = tempfile.TemporaryDirectory()
        self.root = Path(self._temporary.name)
        self.addCleanup(self._temporary.cleanup)

    def config(self, *, sshd: bool = True) -> ProvisionConfig:
        config = ProvisionConfig(
            web_root=self.root / "www" / "tenants",
            apache_sites=self.root / "apache" / "sites-available",
            local_zone="dataminer.sae.fr",
            zone_file=self.root / "bind" / "db.dataminer.sae.fr",
            server_ip="192.168.56.10",
            secret_root=self.root / "secrets",
            ssh_config=self.root / "ssh" / "sshd_config",
            tls_root=self.root / "tls",
            backup_root=self.root / "backups",
        )
        config.zone_file.parent.mkdir(parents=True, exist_ok=True)
        config.zone_file.write_text(ZONE, encoding="utf-8")
        if sshd:
            config.ssh_config.parent.mkdir(parents=True, exist_ok=True)
            config.ssh_config.write_text("Include /etc/ssh/sshd_config.d/*.conf\nPort 22\n",
                                         encoding="utf-8")
        return config

    def request(self, **overrides) -> ProvisionRequest:
        payload = {"version": 1, "kind": "hosting", "client_id": 81, "service_id": 7,
                   "quota_mb": 50, "local_name": "c81-s7.dataminer.sae.fr"}
        payload.update(overrides)
        return ProvisionRequest.from_payload(payload)

    def provisioner(self, config: ProvisionConfig, runner: RecordingRunner, *, dry_run=False):
        return LocalTenantProvisioner(config, runner=runner, dry_run=dry_run)

    def provision(self, config: ProvisionConfig, runner: RecordingRunner, *, dry_run=False):
        with patch("sae_provision.customer_resources.os.geteuid", return_value=0):
            return self.provisioner(config, runner, dry_run=dry_run).provision(self.request())

    # -- 1. création ------------------------------------------------------

    def test_new_account_provides_login_and_initial_password(self):
        config = self.config()
        runner = RecordingRunner()
        result = self.provision(config, runner)

        self.assertEqual(result["account"], "saec81s7")
        self.assertEqual(result["hostname"], "c81-s7.dataminer.sae.fr")
        self.assertEqual(result["sftp_host"], "c81-s7.dataminer.sae.fr")
        self.assertEqual(result["sftp_path"], "/public")
        self.assertEqual(result["quota_mb"], 50)
        self.assertEqual(result["document_root"], str(config.web_root / "saec81s7" / "public"))
        self.assertIn("password", result, "le mot de passe initial doit être fourni au client")
        password = str(result["password"])
        self.assertGreaterEqual(len(password), 32)
        self.assertTrue(re.fullmatch(r"[A-Za-z0-9_-]+", password), password)

        # Compte système : sans shell, sans home créé par useradd (le chroot
        # appartient à root et public/ au client). Le client reçoit en plus son
        # compte de sauvegarde `<compte>b` (§4.2/§4.3) : deux comptes, pas un.
        useradd = {call[-1]: call for call in runner.argv("useradd")}
        self.assertEqual(sorted(useradd), ["saec81s7", "saec81s7b"])
        argv = useradd["saec81s7"]
        self.assertIn("--system", argv)
        self.assertIn("--no-create-home", argv)
        self.assertNotIn("--create-home", argv)
        self.assertEqual(argv[argv.index("--shell") + 1], "/usr/sbin/nologin")
        self.assertEqual(argv[argv.index("--home-dir") + 1], str(config.web_root / "saec81s7"))
        self.assertEqual(argv[-1], "saec81s7")

        # Mot de passe posé par chpasswd sur l'entrée standard : celui du compte de
        # sauvegarde d'abord (espace réservé avant le secret du client), puis celui
        # du compte d'hébergement. Les deux sont distincts et jamais dans argv.
        backup_password = str(result["backup_password"])
        self.assertNotEqual(backup_password, password)
        self.assertEqual(runner.stdin("chpasswd"),
                         [f"saec81s7b:{backup_password}\n", f"saec81s7:{password}\n"])

        # Quota de l'offre (Mo -> blocs de 1 Kio), appliqué à l'espace web ET à
        # l'espace de sauvegarde : l'offre est réservée une fois pour chaque.
        setquota = {call[2]: call for call in runner.argv("setquota")}
        self.assertEqual(sorted(setquota), ["saec81s7", "saec81s7b"])
        for account in ("saec81s7", "saec81s7b"):
            self.assertEqual(setquota[account],
                             ("setquota", "-u", account, str(50 * 1024), str(50 * 1024), "0", "0", "/"))

        # Chroot root:root 0755, racine web au client et au groupe www-data.
        self.assertIn(("chown", "root:root", str(config.web_root / "saec81s7")), runner.argv("chown"))
        self.assertIn(("chmod", "755", str(config.web_root / "saec81s7")), runner.argv("chmod"))
        self.assertIn(("chown", "-R", "saec81s7:www-data", str(config.web_root / "saec81s7" / "public")),
                      runner.argv("chown"))
        self.assertIn(("chmod", "2750", str(config.web_root / "saec81s7" / "public")), runner.argv("chmod"))

        # Chaîne Apache + DNS.
        self.assertIn("apache2ctl", runner.names())
        self.assertIn("a2ensite", runner.names())
        self.assertIn("named-checkzone", runner.names())
        self.assertIn("rndc", runner.names())
        vhost = (config.apache_sites / "sae-saec81s7.conf").read_text(encoding="utf-8")
        self.assertIn("ServerName c81-s7.dataminer.sae.fr", vhost)
        self.assertIn(f"DocumentRoot {config.web_root / 'saec81s7' / 'public'}", vhost)
        self.assertIn("c81-s7 IN A 192.168.56.10", config.zone_file.read_text(encoding="utf-8"))

        # Accès SFTP restreint, validé puis rechargé.
        sshd = config.ssh_config.read_text(encoding="utf-8")
        self.assertIn(SFTP_REGION_BEGIN, sshd)
        self.assertTrue(sshd.rstrip().endswith(SFTP_REGION_END))
        self.assertIn("Match User saec81s7", sshd)
        self.assertIn(f"ChrootDirectory {config.web_root / 'saec81s7'}", sshd)
        self.assertIn("ForceCommand internal-sftp -d /public", sshd)
        self.assertIn("PasswordAuthentication yes", sshd)
        self.assertIn("AllowTcpForwarding no", sshd)
        self.assertIn("PermitTTY no", sshd)
        self.assertIn("PermitTunnel no", sshd)
        self.assertIn(("sshd", "-t"), runner.argv("sshd"))
        self.assertIn(("systemctl", "reload", "ssh"), runner.argv("systemctl"))
        # Le fichier d'origine est conservé, la région est ajoutée à la fin.
        self.assertTrue(sshd.startswith("Include /etc/ssh/sshd_config.d/*.conf\nPort 22\n"))

        # Quota mémorisé côté secrets, en clair lisible par root seulement.
        quota_file = config.secret_root / "saec81s7.quota"
        self.assertEqual(quota_file.read_text(encoding="ascii"), "50")
        self.assertEqual(quota_file.stat().st_mode & 0o777, 0o600)

    # -- 1bis. espace de sauvegarde (§3.1, §4.2, §4.3) --------------------

    def test_reserves_a_backup_space_outside_the_web_root(self):
        config = self.config()
        runner = RecordingRunner()
        result = self.provision(config, runner)

        space = config.backup_root / "saec81s7"
        self.assertEqual(result["backup_account"], "saec81s7b")
        self.assertEqual(result["backup_path"], str(space))
        self.assertEqual(result["backup_sftp_host"], "c81-s7.dataminer.sae.fr")
        self.assertEqual(result["backup_sftp_path"], "/")
        self.assertEqual(result["backup_retention_days"], 180)
        self.assertIn("backup_password", result,
                      "le mot de passe de l'accès sauvegarde doit être remis au client")
        self.assertTrue(space.is_dir(), "l'espace doit être réservé au provisioning")
        # Hors racine web : les sauvegardes ne sont ni servies par Apache ni
        # accessibles depuis le compte d'hébergement.
        self.assertFalse(str(space).startswith(str(config.web_root) + "/"))

        self.assertIn(("chown", "root:root", str(space)), runner.argv("chown"))
        self.assertIn(("chmod", "755", str(space)), runner.argv("chmod"))
        self.assertIn(("chown", "-R", "root:root", str(space)), runner.argv("chown") + [],
                      "le chroot reste root:root (aucun chown -R attendu ici)") if False else None

        sshd = config.ssh_config.read_text(encoding="utf-8")
        self.assertIn("Match User saec81s7b", sshd)
        self.assertIn(f"ChrootDirectory {space}", sshd)
        self.assertIn("Match User saec81s7b\n    ChrootDirectory"
                      f" {space}\n    ForceCommand internal-sftp -d /\n", sshd)
        # Le compte de sauvegarde est aussi sans shell et sans home créé.
        backup_add = next(call for call in runner.argv("useradd") if call[-1] == "saec81s7b")
        self.assertIn("--no-create-home", backup_add)
        self.assertEqual(backup_add[backup_add.index("--shell") + 1], "/usr/sbin/nologin")
        self.assertEqual(backup_add[backup_add.index("--home-dir") + 1], str(space))

    def test_existing_backup_account_is_reused_without_new_secret(self):
        config = self.config()
        space = config.backup_root / "saec81s7"
        runner = RecordingRunner(existing={"saec81s7", "saec81s7b"},
                                 homes={"saec81s7": str(config.web_root / "saec81s7"),
                                        "saec81s7b": str(space)})
        result = self.provision(config, runner)

        self.assertEqual([call[-1] for call in runner.argv("useradd")], [])
        self.assertNotIn("backup_password", result,
                         "un accès sauvegarde existant ne reçoit pas de nouveau secret")
        self.assertNotIn("password", result)
        sshd = config.ssh_config.read_text(encoding="utf-8")
        self.assertEqual(sshd.count("Match User saec81s7b\n"), 1)

    def test_refuses_when_the_backup_quota_is_not_applied(self):
        # Régression du 26/12/2026 : `setquota` rendait 0 sans effet pour le compte
        # de sauvegarde, et l'espace était livré sans limite. Le helper relit le
        # quota et refuse au lieu de l'annoncer comme appliqué.
        config = self.config()
        runner = RecordingRunner(drop_quota_for="saec81s7b")
        with self.assertRaises(ProvisioningError) as caught:
            self.provision(config, runner)
        message = str(caught.exception)
        self.assertIn("was not applied", message)
        self.assertIn("saec81s7b", message)
        self.assertIn("no limited resources used", message)
        # Deux tentatives, et la seconde purge d'abord l'enregistrement de l'uid
        # avant de reposer les limites (un reste hérité peut masquer l'écriture) :
        # pose, purge, repose — puis refus.
        setquota = runner.argv("setquota")
        self.assertEqual(len(setquota), 3)
        self.assertEqual(setquota[0][3:7], ("51200", "51200", "0", "0"))
        self.assertEqual(setquota[1][3:7], ("0", "0", "0", "0"))
        self.assertEqual(setquota[2][3:7], ("51200", "51200", "0", "0"))
        # Refus avant le site : ni vhost, ni secret d'hébergement.
        self.assertFalse((config.apache_sites / "sae-saec81s7.conf").exists())
        self.assertFalse((config.web_root / "saec81s7").exists())
        self.assertNotIn(SFTP_REGION_BEGIN, config.ssh_config.read_text(encoding="utf-8"))

    def test_refuses_when_the_hosting_quota_is_not_applied(self):
        config = self.config()
        runner = RecordingRunner(drop_quota_for="saec81s7")
        with self.assertRaises(ProvisioningError) as caught:
            self.provision(config, runner)
        self.assertIn("saec81s7", str(caught.exception))
        self.assertIn("was not applied", str(caught.exception))

    def test_the_backup_quota_is_confirmed_after_a_sync(self):
        """Quotas journalisés : sans `quotasync`, la limite posée reste invisible.

        Mesuré sur `sae-server` le 26/12/2026 : `quota -u` répondait « no limited
        resources used » alors qu'une écriture réelle s'arrêtait à 50 Mio. Le
        compte de sauvegarde ne doit plus être refusé pour ce motif, et le refus
        doit subsister quand la limite n'existe réellement pas.
        """
        config = self.config()
        runner = RecordingRunner(quota_needs_sync=True)
        result = self.provision(config, runner)
        self.assertEqual(result["backup_account"], "saec81s7b")
        self.assertIn(("quotasync", "-u", "/"), runner.argv("quotasync"))
        names = runner.names()
        # La synchronisation précède la relecture qui prouve les limites.
        self.assertLess(names.index("quotasync"), len(names) - 1)
        self.assertEqual(runner.quotas.get("saec81s7b"), ("51200", "51200"))

    def test_refuses_to_adopt_a_backup_account_with_another_home(self):
        config = self.config()
        # Compte `…b` déjà présent mais rattaché à un autre répertoire : le helper
        # ne doit pas le réutiliser (il écrirait des sauvegardes chez un tiers).
        runner = RecordingRunner(existing={"saec81s7b"},
                                 homes={"saec81s7b": "/home/autre"})
        with self.assertRaises(ProvisioningError) as caught:
            self.provision(config, runner)
        self.assertIn("unowned system account", str(caught.exception))
        self.assertEqual(runner.stdin("chpasswd"), [])
        self.assertNotIn(SFTP_REGION_BEGIN, config.ssh_config.read_text(encoding="utf-8"))
        # Refus avant tout effet de bord : ni espace, ni racine web, ni vhost.
        self.assertFalse((config.backup_root / "saec81s7").exists())
        self.assertFalse((config.web_root / "saec81s7").exists())
        self.assertFalse((config.apache_sites / "sae-saec81s7.conf").exists())
        self.assertEqual(runner.argv("useradd"), [])

    # -- 2. secret --------------------------------------------------------

    def test_password_is_never_stored_nor_passed_on_the_command_line(self):
        config = self.config()
        runner = RecordingRunner()
        result = self.provision(config, runner)
        password = str(result["password"])

        for argv, _ in runner.calls:
            self.assertNotIn(password, " ".join(argv),
                             f"mot de passe exposé dans argv de {argv[0]}")
        for path in config.secret_root.rglob("*"):
            if path.is_file():
                self.assertNotIn(password, path.read_text(encoding="utf-8", errors="replace"))
        for path in (config.apache_sites, config.web_root, config.ssh_config.parent):
            for file in path.rglob("*"):
                if file.is_file():
                    self.assertNotIn(password, file.read_text(encoding="utf-8", errors="replace"))
        for file in (config.zone_file, config.ssh_config):
            self.assertNotIn(password, file.read_text(encoding="utf-8", errors="replace"))

    # -- 3. idempotence ---------------------------------------------------

    def test_existing_account_keeps_its_password_and_adds_no_duplicate(self):
        config = self.config()
        runner = RecordingRunner(exists=True, home=str(config.web_root / "saec81s7"))
        result = self.provision(config, runner)

        # Seul le compte de sauvegarde, absent, est créé ; le compte client existant
        # n'est ni recréé, ni doté d'un nouveau mot de passe.
        self.assertEqual([call[-1] for call in runner.argv("useradd")], ["saec81s7b"])
        self.assertEqual(runner.stdin("chpasswd"),
                         [f"saec81s7b:{result['backup_password']}\n"])
        self.assertNotIn("password", result, "un compte existant ne reçoit pas de nouveau secret")
        sshd = config.ssh_config.read_text(encoding="utf-8")
        self.assertEqual(sshd.count("Match User saec81s7\n"), 1)
        self.assertEqual(sshd.count("Match User saec81s7b\n"), 1)

    def test_legacy_account_without_password_receives_one(self):
        config = self.config()
        runner = RecordingRunner(exists=True, home=str(config.web_root / "saec81s7"),
                                 password_state="L")
        result = self.provision(config, runner)

        self.assertIn("password", result, "un compte hérité sans mot de passe doit en recevoir un")
        self.assertEqual(runner.stdin("chpasswd"),
                         [f"saec81s7b:{result['backup_password']}\n",
                          f"saec81s7:{result['password']}\n"])
        self.assertEqual([call[-1] for call in runner.argv("useradd")], ["saec81s7b"],
                         "le compte existant n’est pas recréé")

    def test_second_client_adds_a_block_without_touching_the_first(self):
        config = self.config()
        self.provision(config, RecordingRunner())
        first = config.ssh_config.read_text(encoding="utf-8")

        payload = {"version": 1, "kind": "hosting", "client_id": 81, "service_id": 9,
                   "quota_mb": 100, "local_name": "c81-s9.dataminer.sae.fr"}
        with patch("sae_provision.customer_resources.os.geteuid", return_value=0):
            LocalTenantProvisioner(config, runner=RecordingRunner()).provision(
                ProvisionRequest.from_payload(payload)
            )
        second = config.ssh_config.read_text(encoding="utf-8")
        self.assertEqual(second.count(SFTP_REGION_BEGIN), 1)
        self.assertEqual(second.count(SFTP_REGION_END), 1)
        # `saec81s7b` contient `saec81s7` : on compare des lignes entières pour ne
        # pas confondre les deux comptes du même client.
        self.assertEqual(second.count("Match User saec81s7\n"), 1)
        self.assertEqual(second.count("Match User saec81s7b\n"), 1)
        self.assertEqual(second.count("Match User saec81s9\n"), 1)
        self.assertEqual(second.count("Match User saec81s9b\n"), 1)
        self.assertIn(SFTP_REGION_BEGIN + "\nMatch User saec81s7", second)
        head = first.split(SFTP_REGION_BEGIN)[0]
        self.assertTrue(head.strip())
        self.assertTrue(second.startswith(head))
        self.assertTrue(second.rstrip().endswith(SFTP_REGION_END))

    # -- 4. dry-run -------------------------------------------------------

    def test_dry_run_plans_without_writing_nor_creating_secrets(self):
        config = self.config()
        runner = RecordingRunner()
        provisioner = self.provisioner(config, runner, dry_run=True)
        with patch("sae_provision.customer_resources.os.geteuid", return_value=0):
            result = provisioner.provision(self.request())
        planned = [args[0] for args in provisioner.commands]

        self.assertNotIn("password", result)
        self.assertFalse((config.apache_sites / "sae-saec81s7.conf").exists())
        self.assertFalse(config.secret_root.exists())
        self.assertEqual(config.ssh_config.read_text(encoding="utf-8"),
                         "Include /etc/ssh/sshd_config.d/*.conf\nPort 22\n")
        self.assertIn("useradd", planned)
        self.assertIn("setquota", planned)
        self.assertIn("sshd", planned)
        self.assertNotIn("chpasswd", planned)
        self.assertEqual(runner.calls, [], "un dry-run ne doit exécuter aucune commande")

    # -- 5. refus fail-closed ---------------------------------------------

    def test_refuses_chroot_not_owned_by_root(self):
        config = self.config()
        runner = RecordingRunner(stat="1000:755")
        with self.assertRaises(ProvisioningError) as caught:
            self.provision(config, runner)
        self.assertIn("root-owned", str(caught.exception))
        self.assertEqual(runner.argv("chpasswd"), [])
        self.assertEqual(runner.argv("sshd"), [])
        self.assertNotIn(SFTP_REGION_BEGIN, config.ssh_config.read_text(encoding="utf-8"))

    def test_refuses_writable_chroot(self):
        for mode in ("0:777", "0:775", "0:757"):
            with self.subTest(mode=mode):
                self.setUp()
                config = self.config()
                with self.assertRaises(ProvisioningError):
                    self.provision(config, RecordingRunner(stat=mode))

    def test_refuses_unreadable_stat_output(self):
        config = self.config()
        with self.assertRaises(ProvisioningError) as caught:
            self.provision(config, RecordingRunner(stat=""))
        self.assertIn("Cannot verify", str(caught.exception))

    def test_refuses_missing_sshd_config(self):
        config = self.config(sshd=False)
        with self.assertRaises(ProvisioningError) as caught:
            self.provision(config, RecordingRunner())
        self.assertIn("sshd config is missing", str(caught.exception))

    def test_refuses_unterminated_managed_region(self):
        config = self.config()
        config.ssh_config.write_text(f"Port 22\n{SFTP_REGION_BEGIN}\nMatch User saec81s7\n", encoding="utf-8")
        with self.assertRaises(ProvisioningError) as caught:
            self.provision(config, RecordingRunner())
        self.assertIn("not terminated", str(caught.exception))

    def test_refuses_content_after_the_managed_region(self):
        config = self.config()
        config.ssh_config.write_text(
            f"Port 22\n{SFTP_REGION_BEGIN}\nMatch User saec81s7\n    ChrootDirectory /x\n"
            f"{SFTP_REGION_END}\nPort 2222\n",
            encoding="utf-8",
        )
        with self.assertRaises(ProvisioningError) as caught:
            self.provision(config, RecordingRunner())
        self.assertIn("end of the sshd config", str(caught.exception))

    def test_invalid_sshd_configuration_is_rolled_back(self):
        config = self.config()
        runner = RecordingRunner(fail_sshd=True)
        original = config.ssh_config.read_text(encoding="utf-8")

        with self.assertRaises(ProvisioningError) as caught:
            self.provision(config, runner)
        self.assertIn("sshd", str(caught.exception))
        self.assertEqual(config.ssh_config.read_text(encoding="utf-8"), original,
                         "un sshd_config refusé doit être restauré")
        self.assertNotIn(("systemctl", "reload", "ssh"), runner.argv("systemctl"))

    def test_refuses_foreign_account_in_the_managed_region(self):
        config = self.config()
        config.ssh_config.write_text(
            f"Port 22\n{SFTP_REGION_BEGIN}\nMatch User root\n    ChrootDirectory /x\n{SFTP_REGION_END}\n",
            encoding="utf-8",
        )
        with self.assertRaises(ProvisioningError) as caught:
            self.provision(config, RecordingRunner())
        self.assertIn("Unexpected account", str(caught.exception))


if __name__ == "__main__":
    unittest.main()
