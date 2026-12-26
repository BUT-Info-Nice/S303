from __future__ import annotations

import dataclasses
import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from sae_provision import customer_resources
from sae_provision.customer_resources import (
    LocalTenantProvisioner,
    ProvisionConfig,
    ProvisioningError,
    ProvisionRequest,
)


class FakeRunner:
    def __init__(self, *, write_back: bool = False):
        self.calls: list[tuple[tuple[str, ...], str | None]] = []
        self.quotas: dict[str, tuple[str, str]] = {}
        # `write_back` : émule les quotas journalisés de `sae-server` (`quota` au
        # montage). La limite est appliquée par le noyau mais n'est visible qu'après
        # `quotasync` — c'est exactement ce qui a fait refuser un quota présent.
        self.write_back = write_back
        self.visible: dict[str, tuple[str, str]] = {}

    def __call__(self, args, *, input=None, text=None, capture_output=None, check=None):
        self.calls.append((tuple(args), input))
        # Émulation minimale du sous-système de quota : ce que `setquota` pose,
        # `quota -u` le relit (le helper vérifie désormais l'effet réel).
        if args[0] == "setquota" and len(args) > 4:
            self.quotas[args[2]] = (args[3], args[4])
            if not self.write_back:
                self.visible[args[2]] = (args[3], args[4])
            return subprocess.CompletedProcess(args, 0, "", "")
        if args[0] == "quotasync":
            self.visible.update(self.quotas)
            return subprocess.CompletedProcess(args, 0, "", "")
        if args[:2] == ("quota", "-u") and len(args) > 2:
            limits = self.visible.get(args[2])
            line = (f"     /dev/sda1       0   {limits[0]}   {limits[1]}   0 0 0\n"
                    if limits else "no limited resources used\n")
            return subprocess.CompletedProcess(args, 0, line, "")
        if args[:2] == ("getent", "passwd"):
            result = subprocess.CompletedProcess(args, 2, "", "")
        elif args[0] == "stat":
            # Répertoire de chroot simulé : root:root 0755.
            result = subprocess.CompletedProcess(args, 0, "0:755\n", "")
        else:
            result = subprocess.CompletedProcess(args, 0, "", "")
        return result


class PolicyNullTests(unittest.TestCase):
    def test_null_and_absent_keys_fall_back_to_the_default(self):
        for data in ({"mail_root": None}, {"mail_root": ""}, {}):
            self.assertEqual(
                customer_resources.policy_text(data, "mail_root", "/var/mail/sae"),
                "/var/mail/sae")

    def test_explicit_value_wins(self):
        self.assertEqual(
            customer_resources.policy_text({"mail_root": "/srv/mail"}, "mail_root", "/var/mail/sae"),
            "/srv/mail")


class CustomerResourceProvisioningTests(unittest.TestCase):
    def request(self, kind="hosting", **overrides):
        payload = {"version": 1, "kind": kind, "client_id": 81, "service_id": 7,
                   "quota_mb": 50, "local_name": "c81-s7.dataminer.sae.fr"}
        payload.update(overrides)
        return ProvisionRequest.from_payload(payload)

    def config(self, root: Path) -> ProvisionConfig:
        return ProvisionConfig(
            web_root=root / "www" / "tenants",
            apache_sites=root / "apache" / "sites-available",
            local_zone="dataminer.sae.fr",
            zone_file=root / "bind" / "db.dataminer.sae.fr",
            server_ip="192.168.56.10",
            secret_root=root / "secrets",
            ssh_config=root / "sshd_config",
            tls_root=root / "tls",
            backup_root=root / "backups",
        )

    def test_rejects_unknown_resource_and_malformed_ids(self):
        with self.assertRaises(ProvisioningError):
            self.request(kind="server")
        with self.assertRaises(ProvisioningError):
            self.request(client_id="81")
        with self.assertRaises(ProvisioningError):
            LocalTenantProvisioner(self.config(Path("/tmp")), dry_run=True).provision(
                self.request(kind="hosting", local_name="example.com")
            )
        with self.assertRaises(ProvisioningError):
            self.request(kind="local-domain", local_name="bad..dataminer.sae.fr")

    def test_hosting_builds_allowlisted_commands_and_local_apache_vhost(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            config = self.config(root)
            config.zone_file.parent.mkdir(parents=True)
            config.zone_file.write_text(
                "$TTL 86400\n@ IN SOA ns.dataminer.sae.fr. hostmaster.dataminer.sae.fr. (\n"
                "        2026122301 ; serial\n        3600 600 604800 86400 )\n"
                "@ IN NS ns.dataminer.sae.fr.\n",
                encoding="utf-8",
            )
            config.ssh_config.write_text("Port 22\n", encoding="utf-8")
            runner = FakeRunner()
            with patch("sae_provision.customer_resources.os.geteuid", return_value=0):
                result = LocalTenantProvisioner(config, runner=runner).provision(self.request())
            self.assertEqual(result["account"], "saec81s7")
            self.assertEqual(result["hostname"], "c81-s7.dataminer.sae.fr")
            vhost = config.apache_sites / "sae-saec81s7.conf"
            self.assertIn("Options -Indexes", vhost.read_text(encoding="utf-8"))
            self.assertIn("dataminer.sae.fr", config.zone_file.read_text(encoding="utf-8"))
            command_names = [call[0][0] for call in runner.calls]
            self.assertIn("useradd", command_names)
            self.assertIn("setquota", command_names)
            self.assertIn("apache2ctl", command_names)
            self.assertIn("named-checkzone", command_names)
            self.assertTrue(all("shell" not in call[0] for call in runner.calls))

    def test_lazy_write_back_quota_is_verified_after_quotasync(self):
        """Quotas journalisés : la limite est posée, invisible jusqu'à `quotasync`.

        C'est la situation mesurée sur `sae-server` le 26/12/2026 : une écriture
        réelle s'arrêtait pile à 50 Mio (« user block limit reached ») pendant que
        `quota -u` répondait « no limited resources used ». Le helper doit donc
        synchroniser avant de conclure à l'absence — et non refuser un quota posé.
        """
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            config = self.config(root)
            config.zone_file.parent.mkdir(parents=True)
            config.zone_file.write_text(
                "$TTL 86400\n@ IN SOA ns.dataminer.sae.fr. hostmaster.dataminer.sae.fr. (\n"
                "        2026122301 ; serial\n        3600 600 604800 86400 )\n"
                "@ IN NS ns.dataminer.sae.fr.\n",
                encoding="utf-8",
            )
            config.ssh_config.parent.mkdir(parents=True, exist_ok=True)
            config.ssh_config.write_text("Port 22\n", encoding="utf-8")
            runner = FakeRunner(write_back=True)
            with patch("sae_provision.customer_resources.os.geteuid", return_value=0):
                result = LocalTenantProvisioner(config, runner=runner).provision(
                    self.request("hosting"))
            self.assertEqual(result["account"], "saec81s7")
            names = [call[0][0] for call in runner.calls]
            self.assertIn("quotasync", names)
            # La synchronisation vient après la première lecture vide, et la
            # relecture qui suit est celle qui prouve la limite.
            first_read = next(index for index, call in enumerate(runner.calls)
                              if call[0][:2] == ("quota", "-u"))
            sync = names.index("quotasync")
            self.assertGreater(sync, first_read)
            self.assertIn(("quota", "-u", "saec81s7"), [call[0] for call in runner.calls[sync:]])
            # Deux comptes quotatés : hébergement et sauvegarde.
            self.assertIn(("setquota", "-u", "saec81s7b", "51200", "51200", "0", "0", "/"),
                          [call[0] for call in runner.calls])
            self.assertIn(("setquota", "-u", "saec81s7", "51200", "51200", "0", "0", "/"),
                          [call[0] for call in runner.calls])

    def test_a_quota_proven_by_the_kernel_skips_the_unreliable_commands(self):
        """Quand `quotactl` prouve la limite, `setquota` et `quota` ne sont pas appelés.

        Sur `sae-server` ces commandes rendent 0 / « no limited resources used »
        sans rapport avec l'état réel : s'en servir comme preuve ferait refuser un
        quota que le noyau applique déjà.
        """
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            config = self.config(root)
            config.zone_file.parent.mkdir(parents=True)
            config.zone_file.write_text(
                "$TTL 86400\n@ IN SOA ns.dataminer.sae.fr. hostmaster.dataminer.sae.fr. (\n"
                "        2026122301 ; serial\n        3600 600 604800 86400 )\n"
                "@ IN NS ns.dataminer.sae.fr.\n",
                encoding="utf-8",
            )
            config.ssh_config.parent.mkdir(parents=True, exist_ok=True)
            config.ssh_config.write_text("Port 22\n", encoding="utf-8")
            runner = FakeRunner()
            proven = (True, "quotactl : 51200 Kio souple/stricte relus par le noyau")
            with patch("sae_provision.customer_resources.os.geteuid", return_value=0), \
                    patch("sae_provision.customer_resources.quota_enforce", return_value=proven) as enforce:
                result = LocalTenantProvisioner(config, runner=runner).provision(
                    self.request("hosting"))
            self.assertEqual(result["backup_account"], "saec81s7b")
            # Deux comptes quotatés : hébergement et sauvegarde, tous deux par le noyau.
            self.assertEqual(sorted(call.args[0] for call in enforce.call_args_list),
                             ["saec81s7", "saec81s7b"])
            names = [call[0][0] for call in runner.calls]
            self.assertNotIn("setquota", names,
                             "la preuve du noyau doit dispenser des commandes de quota")
            self.assertNotIn("quota", names)

    def test_a_quota_neither_proven_nor_read_is_refused(self):
        """Ni le noyau ni les commandes ne montrent la limite : refus, jamais d'annonce."""
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            config = self.config(root)
            config.zone_file.parent.mkdir(parents=True)
            config.zone_file.write_text(
                "$TTL 86400\n@ IN SOA ns.dataminer.sae.fr. hostmaster.dataminer.sae.fr. (\n"
                "        2026122301 ; serial\n        3600 600 604800 86400 )\n"
                "@ IN NS ns.dataminer.sae.fr.\n",
                encoding="utf-8",
            )
            config.ssh_config.parent.mkdir(parents=True, exist_ok=True)
            config.ssh_config.write_text("Port 22\n", encoding="utf-8")
            runner = FakeRunner()
            with patch("sae_provision.customer_resources.os.geteuid", return_value=0), \
                    patch("sae_provision.customer_resources.quota_enforce",
                          return_value=(False, "Q_SETQUOTA uid 996 : EPERM")), \
                    patch.object(LocalTenantProvisioner, "_read_quota", return_value=None):
                with self.assertRaises(ProvisioningError) as caught:
                    LocalTenantProvisioner(config, runner=runner).provision(
                        self.request("hosting"))
            message = str(caught.exception)
            self.assertIn("was not applied", message)
            self.assertIn("quotactl: Q_SETQUOTA uid 996 : EPERM", message)

    def test_hosting_serves_https_and_redirects_plain_http(self):
        # CDC §5 « visibilité https:// » : le site hébergé doit être servi en TLS et
        # le port 80 ne doit plus le servir en clair.
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            config = self.config(root)
            config.zone_file.parent.mkdir(parents=True)
            config.zone_file.write_text(
                "$TTL 86400\n@ IN SOA ns.dataminer.sae.fr. hostmaster.dataminer.sae.fr. (\n"
                "        2026122301 ; serial\n        3600 600 604800 86400 )\n"
                "@ IN NS ns.dataminer.sae.fr.\n",
                encoding="utf-8",
            )
            config.ssh_config.parent.mkdir(parents=True, exist_ok=True)
            config.ssh_config.write_text("Port 22\n", encoding="utf-8")
            runner = FakeRunner()
            with patch("sae_provision.customer_resources.os.geteuid", return_value=0):
                result = LocalTenantProvisioner(config, runner=runner).provision(
                    self.request("hosting")
                )
            vhost = (config.apache_sites / "sae-saec81s7.conf").read_text(encoding="utf-8")
            self.assertIn("<VirtualHost *:443>", vhost)
            self.assertIn("SSLEngine on", vhost)
            self.assertIn("Redirect permanent / https://c81-s7.dataminer.sae.fr/", vhost)
            self.assertIn(f"SSLCertificateFile {root / 'tls' / 'saec81s7' / 'cert.pem'}", vhost)
            self.assertNotIn("DocumentRoot", vhost.split("<VirtualHost *:443>")[0],
                             "le port 80 ne doit plus servir le site en clair")
            self.assertEqual(result["https_url"], "https://c81-s7.dataminer.sae.fr/")
            commands = [call[0] for call in runner.calls]
            openssl = next(command for command in commands if command[:3] == ("openssl", "req", "-x509"))
            self.assertIn("-addext", openssl)
            self.assertIn("subjectAltName=DNS:c81-s7.dataminer.sae.fr", openssl)
            self.assertIn(("a2enmod", "ssl"), commands)
            self.assertIn(("chmod", "700", str(root / "tls" / "saec81s7")), commands)
            self.assertIn(("chmod", "600", str(root / "tls" / "saec81s7" / "key.pem")), commands)
            self.assertIn(("chmod", "644", str(root / "tls" / "saec81s7" / "cert.pem")), commands)

    def test_existing_certificate_is_kept_only_when_it_covers_the_name(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            config = self.config(root)
            config.zone_file.parent.mkdir(parents=True)
            config.zone_file.write_text(
                "$TTL 86400\n@ IN SOA ns.dataminer.sae.fr. hostmaster.dataminer.sae.fr. (\n"
                "        2026122301 ; serial\n        3600 600 604800 86400 )\n"
                "@ IN NS ns.dataminer.sae.fr.\n",
                encoding="utf-8",
            )
            config.ssh_config.parent.mkdir(parents=True, exist_ok=True)
            config.ssh_config.write_text("Port 22\n", encoding="utf-8")
            directory = config.tls_root / "saec81s7"
            directory.mkdir(parents=True)
            (directory / "cert.pem").write_text("-----BEGIN CERTIFICATE-----\n", encoding="utf-8")
            (directory / "key.pem").write_text("-----BEGIN PRIVATE KEY-----\n", encoding="utf-8")

            class SanRunner(FakeRunner):
                def __init__(self, san: str):
                    super().__init__()
                    self.san = san

                def __call__(self, args, **kwargs):
                    result = super().__call__(args, **kwargs)
                    if args[:2] == ("openssl", "x509"):
                        return subprocess.CompletedProcess(args, 0, self.san, "")
                    return result

            with patch("sae_provision.customer_resources.os.geteuid", return_value=0):
                matching = SanRunner("X509v3 Subject Alternative Name:\n    DNS:c81-s7.dataminer.sae.fr\n")
                LocalTenantProvisioner(config, runner=matching).provision(self.request("hosting"))
                stale = SanRunner("X509v3 Subject Alternative Name:\n    DNS:autre.dataminer.sae.fr\n")
                LocalTenantProvisioner(config, runner=stale).provision(self.request("hosting"))
            self.assertFalse([c for c in matching.calls if c[0][:2] == ("openssl", "req")],
                             "un certificat qui couvre le nom ne doit pas être régénéré")
            self.assertTrue([c for c in stale.calls if c[0][:2] == ("openssl", "req")],
                            "un certificat qui ne couvre pas le nom doit être remplacé")

    def test_database_uses_generated_identifiers_and_keeps_secret_root_only(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            config = self.config(root)
            runner = FakeRunner()
            with patch("sae_provision.customer_resources.os.geteuid", return_value=0):
                result = LocalTenantProvisioner(config, runner=runner).provision(self.request("database"))
            self.assertEqual(result["database"], "sae_c81_s7")
            self.assertEqual(result["username"], "saec81s7")
            secret_file = config.secret_root / "sae_c81_s7.json"
            self.assertEqual(secret_file.stat().st_mode & 0o777, 0o600)
            stored = json.loads(secret_file.read_text(encoding="utf-8"))
            self.assertEqual(stored["password"], result["password"])
            sql_call = next(call for call in runner.calls if call[0][0] == "mariadb")
            self.assertIn("CREATE DATABASE IF NOT EXISTS `sae_c81_s7`", sql_call[1])

    def test_stored_secret_is_reused_only_by_the_account_it_names(self):
        # La base de test est partagée : un secret laissé par un canari interrompu
        # ne doit jamais servir de mot de passe à un autre compte.
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            config = self.config(root)
            config.secret_root.mkdir(parents=True, exist_ok=True)
            secret_file = config.secret_root / "sae_c81_s7.json"
            secret_file.write_text(json.dumps({"username": "saec99s9", "password": "autre-tenant"}),
                                   encoding="utf-8")
            runner = FakeRunner()
            with patch("sae_provision.customer_resources.os.geteuid", return_value=0):
                with self.assertRaises(ProvisioningError) as caught:
                    LocalTenantProvisioner(config, runner=runner).provision(self.request("database"))
            self.assertIn("another account", str(caught.exception))
            self.assertEqual(json.loads(secret_file.read_text(encoding="utf-8"))["username"], "saec99s9")
            self.assertFalse([call for call in runner.calls if call[0][0] == "mariadb"])

    def test_stored_secret_is_reused_for_the_same_account(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            config = self.config(root)
            config.secret_root.mkdir(parents=True, exist_ok=True)
            secret_file = config.secret_root / "sae_c81_s7.json"
            secret_file.write_text(json.dumps({"username": "saec81s7", "password": "mot-de-passe-conserve"}),
                                   encoding="utf-8")
            runner = FakeRunner()
            with patch("sae_provision.customer_resources.os.geteuid", return_value=0):
                result = LocalTenantProvisioner(config, runner=runner).provision(self.request("database"))
            self.assertEqual(result["password"], "mot-de-passe-conserve")

    def test_database_engine_selects_the_declinaison_provisioned(self):
        # Les deux déclinaisons vendues (SGBD-MSQL, SGBD-PGSQL) sont réellement
        # provisionnables : le moteur validé choisit le client SQL utilisé.
        self.assertEqual(self.request("database").engine, "mysql")
        self.assertEqual(self.request("database", engine="mysql").engine, "mysql")
        self.assertEqual(self.request("database", engine="pgsql").engine, "pgsql")
        with self.assertRaises(ProvisioningError):
            self.request("database", engine="oracle")
        # Le moteur n'a de sens que pour une ressource de type base.
        with self.assertRaises(ProvisioningError):
            self.request("hosting", engine="pgsql")

    def test_postgres_database_creates_role_database_and_grants(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            config = self.config(root)
            runner = FakeRunner()
            with patch("sae_provision.customer_resources.os.geteuid", return_value=0):
                result = LocalTenantProvisioner(config, runner=runner).provision(
                    self.request("database", engine="pgsql")
                )
            self.assertEqual(result["engine"], "pgsql")
            self.assertEqual(result["database"], "sae_c81_s7")
            self.assertEqual(result["username"], "saec81s7")
            secret_file = config.secret_root / "sae_c81_s7.json"
            self.assertEqual(secret_file.stat().st_mode & 0o777, 0o600)
            stored = json.loads(secret_file.read_text(encoding="utf-8"))
            self.assertEqual(stored["password"], result["password"])
            psql_calls = [call for call in runner.calls if call[0][:1] == ("runuser",)]
            self.assertGreaterEqual(len(psql_calls), 4)
            self.assertTrue(all(call[0][:5] == ("runuser", "-u", "postgres", "--", "psql") for call in psql_calls))
            role_sql = psql_calls[0][1] or ""
            self.assertIn('CREATE ROLE "saec81s7" LOGIN PASSWORD', role_sql)
            self.assertIn("ALTER ROLE", role_sql)
            self.assertIn("pg_roles", role_sql)
            catalog_checks = " ".join(
                " ".join(call[0]) + " " + (call[1] or "") for call in psql_calls
            )
            self.assertIn("pg_database", catalog_checks)
            self.assertIn("SELECT 1 FROM pg_database WHERE datname = 'sae_c81_s7'", catalog_checks)
            create_sql = next(
                (call[1] or "") for call in psql_calls
                if (call[1] or "").startswith('CREATE DATABASE "sae_c81_s7"')
            )
            self.assertIn('OWNER "saec81s7"', create_sql)
            self.assertIn("ENCODING 'UTF8'", create_sql)
            grants = " ".join((call[1] or "") for call in psql_calls)
            self.assertIn('GRANT ALL PRIVILEGES ON DATABASE "sae_c81_s7" TO "saec81s7"', grants)
            self.assertIn('GRANT ALL ON SCHEMA public TO "saec81s7"', grants)
            # Le schéma public est accordé en se connectant à la base cliente.
            self.assertTrue(any(call[0][-1] == "sae_c81_s7" for call in psql_calls))
            self.assertFalse(any("-U" in call[0] for call in psql_calls), "auth peer : pas de -U root")
            # Aucun client MySQL n'est sollicité pour une base PostgreSQL.
            self.assertFalse([call for call in runner.calls if call[0][0] in {"mariadb", "mysql"}])
            self.assertTrue(all("shell" not in call[0] for call in runner.calls))

    def test_postgres_identifiers_and_client_are_restricted(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            with self.assertRaises(ProvisioningError):
                LocalTenantProvisioner(
                    ProvisionConfig(
                        web_root=root / "www" / "tenants",
                        apache_sites=root / "apache" / "sites-available",
                        local_zone="dataminer.sae.fr",
                        zone_file=root / "bind" / "db.dataminer.sae.fr",
                        server_ip="192.168.56.10",
                        secret_root=root / "secrets",
                        pgsql_cli="sqlite3",
                    )
                )
            with self.assertRaises(ProvisioningError):
                LocalTenantProvisioner(
                    ProvisionConfig(
                        web_root=root / "www" / "tenants",
                        apache_sites=root / "apache" / "sites-available",
                        local_zone="dataminer.sae.fr",
                        zone_file=root / "bind" / "db.dataminer.sae.fr",
                        server_ip="192.168.56.10",
                        secret_root=root / "secrets",
                        pgsql_runas="postgres;rm -rf /",
                    )
                )
            self.assertTrue(
                ProvisionConfig(
                    web_root=root / "www" / "tenants",
                    apache_sites=root / "apache" / "sites-available",
                    local_zone="dataminer.sae.fr",
                    zone_file=root / "bind" / "db.dataminer.sae.fr",
                    server_ip="192.168.56.10",
                    secret_root=root / "secrets",
                ).pgsql_cli == "psql"
            )

    def test_mail_root_is_traversable_for_the_mailbox_owner(self):
        # En 0750 root:root, le titulaire (uid non privilégié) ne peut pas atteindre
        # sa propre boîte : la racine partagée doit rester traversable.
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            mail_root = root / "mail-sae"
            config = dataclasses.replace(self.config(root), mail_root=mail_root)
            runner = FakeRunner()
            with patch("sae_provision.customer_resources.os.geteuid", return_value=0):
                LocalTenantProvisioner(config, runner=runner).provision(
                    self.request("mailbox", local_name="", mailbox_index=1)
                )
            commands = [call[0] for call in runner.calls]
            self.assertIn(("chown", "root:root", str(mail_root)), commands)
            self.assertIn(("chmod", "755", str(mail_root)), commands)
            self.assertTrue(any(command[:3] == ("chown", "-R", "saec81s7m1:saec81s7m1")
                                for command in commands))

    def test_standard_mail_spool_is_never_remodelled(self):
        # `/var/mail` appartient au système (2775 root:mail chez Debian) : si la
        # politique y place les boîtes, le helper ne doit pas toucher son mode.
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            config = dataclasses.replace(self.config(root), mail_root=Path("/var/mail"))
            runner = FakeRunner()
            with patch("sae_provision.customer_resources.os.geteuid", return_value=0), \
                 patch("sae_provision.customer_resources.Path.mkdir"):
                LocalTenantProvisioner(config, runner=runner).provision(
                    self.request("mailbox", local_name="", mailbox_index=1)
                )
            commands = [call[0] for call in runner.calls]
            self.assertNotIn(("chown", "root:root", "/var/mail"), commands)
            self.assertNotIn(("chmod", "755", "/var/mail"), commands)

    def test_mailbox_password_reset_dry_run_never_reaches_host(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            runner = FakeRunner()
            request = self.request("mailbox-password-reset", mailbox_index=2, local_name="")
            provisioner = LocalTenantProvisioner(self.config(root), runner=runner, dry_run=True)
            result = provisioner.provision(request)
            self.assertEqual(result["username"], "saec81s7m2")
            self.assertEqual(result["address"], "saec81s7m2@dataminer.sae.fr")
            self.assertTrue(result["password"])
            self.assertIn(("chpasswd",), provisioner.commands)
            self.assertEqual(runner.calls, [])
            self.assertEqual(list(root.iterdir()), [])

    def test_missing_system_command_is_refused_before_any_change(self):
        class MissingAclRunner(FakeRunner):
            def __call__(self, args, **kwargs):
                if args[:2] == ["sh", "-c"] and args[-1] == "setfacl":
                    self.calls.append((tuple(args), kwargs.get("input")))
                    return subprocess.CompletedProcess(args, 1, "", "")
                return super().__call__(args, **kwargs)

        with tempfile.TemporaryDirectory() as temporary:
            runner = MissingAclRunner()
            provisioner = LocalTenantProvisioner(self.config(Path(temporary)), runner=runner)
            with patch("sae_provision.customer_resources.os.geteuid", return_value=0):
                with self.assertRaisesRegex(ProvisioningError, "unavailable before any change: setfacl"):
                    provisioner.provision(self.request("hosting"))
            executed = [call[0][0] for call in runner.calls]
            self.assertNotIn("useradd", executed,
                             "a missing system command must be detected before creating anything")
            self.assertEqual(list(Path(temporary).iterdir()), [])

    def test_system_execution_requires_root_and_dry_run_never_invokes_host(self):
        with tempfile.TemporaryDirectory() as temporary:
            runner = FakeRunner()
            provisioner = LocalTenantProvisioner(self.config(Path(temporary)), runner=runner)
            with patch("sae_provision.customer_resources.os.geteuid", return_value=1000):
                with self.assertRaisesRegex(ProvisioningError, "must run as root"):
                    provisioner.provision(self.request("local-domain"))
            dry_run = LocalTenantProvisioner(self.config(Path(temporary)), runner=runner, dry_run=True)
            dry_run.provision(self.request("local-domain"))
            self.assertEqual(runner.calls, [])


if __name__ == "__main__":
    unittest.main()
