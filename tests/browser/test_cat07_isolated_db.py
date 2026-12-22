#!/usr/bin/env python3
"""Run CAT-07 using a disposable DB and a temporary least-exposed test MySQL account.

No production API is called. The script prompts locally for an existing MySQL administrator
(or accepts CAT07_ADMIN_DB_USER / CAT07_ADMIN_DB_PASS from a secure local environment), creates
one uniquely named test database plus a temporary role with ALL privileges only on that DB,
starts a local PHP API using that role, runs a selected CAT/DOM/AUTH scenario, then drops temporary resources.
The app's ordinary DB_USER cannot grant itself privileges; an existing MySQL administrator is
required for the short setup/cleanup operations.
"""
from __future__ import annotations

import getpass
import hashlib
import json
import os
import re
import secrets
import shutil
import socket
import subprocess
import sys
import time
import tempfile
import urllib.error
import urllib.parse
import urllib.request
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCHEMA = ROOT / "projet/back/config/database.sql"
CONFIG = ROOT / "projet/back/config/config.php"
PUBLIC = ROOT / "projet/back/public"


class TestFailure(RuntimeError):
    pass


def read_database_config(php: str) -> dict[str, str]:
    code = (
        'require $argv[1]; '
        'echo json_encode(["host" => DB_HOST, "port" => DB_PORT]);'
    )
    result = subprocess.run(
        [php, "-r", code, str(CONFIG)], capture_output=True, text=True,
        env=os.environ.copy(), check=False,
    )
    if result.returncode:
        raise TestFailure("Impossible de lire la configuration DB PHP: " + result.stderr.strip())
    try:
        values = json.loads(result.stdout)
    except json.JSONDecodeError as error:
        raise TestFailure("Configuration DB PHP illisible.") from error
    return {key: str(value) for key, value in values.items()}


def main() -> int:
    parser_msg = "Tests API isolés dans une base jetable, avec utilisateur temporaire limité à son schéma."
    import argparse
    parser = argparse.ArgumentParser(description=parser_msg)
    parser.add_argument("--scenario", choices=("cat07", "dom02", "dom11", "auth06", "auth07", "auth12", "auth19"), default="cat07", help="Scénario isolé à exécuter.")
    parser.add_argument("--admin", "--admin-user", dest="admin_user", default=os.environ.get("CAT07_ADMIN_DB_USER"), metavar="UTILISATEUR", help="Compte MySQL administrateur TCP; le mot de passe sera demandé de façon masquée. Alias: --admin-user.")
    parser.add_argument("--admin-via-sudo", action="store_true", help="Utiliser sudo mysql via socket local (Debian/MariaDB root-auth-socket).")
    args = parser.parse_args()

    mysql = shutil.which("mysql")
    php = shutil.which("php")
    if not mysql or not php:
        print("ERREUR — mysql et PHP CLI sont requis; aucune base n’a été créée.", file=sys.stderr)
        return 2
    try:
        config = read_database_config(php)
    except TestFailure as error:
        print(f"ERREUR — {error}; aucune base n’a été créée.", file=sys.stderr)
        return 2

    if args.admin_via_sudo:
        if not shutil.which("sudo"):
            print("ERREUR — sudo est introuvable; aucune base n’a été créée.", file=sys.stderr)
            return 2
        admin_user = "root"
        admin_pass = None
    else:
        admin_user = args.admin_user or input("Compte MySQL administrateur TCP : ").strip()
        admin_pass = os.environ.get("CAT07_ADMIN_DB_PASS")
        if admin_pass is None:
            admin_pass = getpass.getpass("Mot de passe administrateur MySQL (saisie masquée) : ")
        if not admin_user or not admin_pass:
            print("ERREUR — compte administrateur incomplet; aucune base n’a été créée.", file=sys.stderr)
            return 2

    host = os.environ.get("DB_HOST", config["host"])
    port = os.environ.get("DB_PORT", config["port"])
    suffix = uuid.uuid4().hex[:12]
    auth_emails = [f"auth-{suffix}@example.invalid", f"auth-reset-{suffix}@example.invalid", f"auth-inactive-{suffix}@example.invalid", f"auth-register-{suffix}@example.invalid"]
    db_name = f"dm_cat07_test_{suffix}"
    test_user = f"dm_cat07_{suffix}"
    test_pass = secrets.token_hex(24)
    sql_user = test_user.replace("'", "''")
    db_sql = f"`{db_name}`"
    if args.admin_via_sudo:
        # On Debian/MariaDB, root commonly authenticates over the Unix socket via sudo,
        # not over TCP as root@127.0.0.1 (which is intentionally denied).
        admin_cmd = [shutil.which("sudo") or "sudo", mysql, "--user", "root", "--default-character-set=utf8mb4"]
        admin_env = os.environ.copy()
        admin_env.pop("MYSQL_PWD", None)
    else:
        admin_cmd = [mysql, "--host", host, "--port", str(port), "--user", admin_user, "--default-character-set=utf8mb4"]
        admin_env = os.environ.copy()
        admin_env["MYSQL_PWD"] = admin_pass
    db_cmd = [mysql, "--host", host, "--port", str(port), "--user", test_user, "--default-character-set=utf8mb4"]
    test_env = os.environ.copy()
    test_env["MYSQL_PWD"] = test_pass
    created = False
    server: subprocess.Popen | None = None
    invoice_tmp: str | None = None
    original_active: int | None = None
    outcome = 1

    def admin_sql(statement: str) -> subprocess.CompletedProcess:
        # Feed SQL on stdin so the generated temporary password is not exposed in argv.
        return subprocess.run(admin_cmd + ["--batch"], input=statement, capture_output=True, text=True, env=admin_env, check=False)

    def test_sql(statement: str, *, database: bool = True, stdin: str | None = None) -> subprocess.CompletedProcess:
        command = db_cmd.copy()
        if database:
            command.extend(["--database", db_name])
        if stdin is None:
            command.extend(["--batch", "--skip-column-names", "--execute", statement])
        else:
            command.extend(["--batch", "--skip-column-names"])
        return subprocess.run(command, input=stdin, capture_output=True, text=True, env=test_env, check=False)

    def api_offers(base: str) -> list[dict]:
        req = urllib.request.Request(base + "/api/offers", headers={"Accept": "application/json"})
        with urllib.request.urlopen(req, timeout=5) as response:
            if response.status != 200:
                raise TestFailure(f"GET /api/offers: HTTP {response.status}")
            payload = json.loads(response.read().decode("utf-8"))
        if not isinstance(payload, dict) or not isinstance(payload.get("offers"), list):
            raise TestFailure("Réponse API de liste inattendue (clé offers absente).")
        return payload["offers"]

    def api_auth_status(base: str, email: str, password: str, opener: urllib.request.OpenerDirector) -> tuple[int, dict]:
        csrf_req = urllib.request.Request(base + "/api/csrf", headers={"Accept": "application/json"})
        with opener.open(csrf_req, timeout=5) as response:
            csrf = json.loads(response.read().decode("utf-8")).get("csrfToken", "")
        request = urllib.request.Request(
            base + "/api/auth/login",
            data=json.dumps({"email": email, "password": password, "_csrf": csrf}).encode(),
            headers={"Content-Type": "application/json", "Accept": "application/json"},
            method="POST",
        )
        try:
            with opener.open(request, timeout=5) as response:
                return response.status, json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as error:
            try:
                return error.code, json.loads(error.read().decode("utf-8"))
            except json.JSONDecodeError:
                return error.code, {}

    def api_auth_register(base: str, email: str, opener: urllib.request.OpenerDirector) -> tuple[int, dict]:
        csrf_req = urllib.request.Request(base + "/api/csrf", headers={"Accept": "application/json"})
        with opener.open(csrf_req, timeout=5) as response:
            csrf = json.loads(response.read().decode("utf-8")).get("csrfToken", "")
        request = urllib.request.Request(
            base + "/api/auth/register",
            data=json.dumps({"nom": "AUTH Test Registration", "email": email, "password": "AuthTest2026", "telephone": "", "_csrf": csrf}).encode(),
            headers={"Content-Type": "application/json", "Accept": "application/json"},
            method="POST",
        )
        try:
            with opener.open(request, timeout=5) as response:
                return response.status, json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as error:
            try:
                return error.code, json.loads(error.read().decode("utf-8"))
            except json.JSONDecodeError:
                return error.code, {}

    def api_authenticated_post(base: str, path: str, data: dict, opener: urllib.request.OpenerDirector) -> tuple[int, dict]:
        csrf_req = urllib.request.Request(base + "/api/csrf", headers={"Accept": "application/json"})
        with opener.open(csrf_req, timeout=5) as response:
            csrf = json.loads(response.read().decode("utf-8")).get("csrfToken", "")
        payload = dict(data)
        payload["_csrf"] = csrf
        request = urllib.request.Request(
            base + path, data=json.dumps(payload).encode(),
            headers={"Content-Type": "application/json", "Accept": "application/json"}, method="POST",
        )
        try:
            with opener.open(request, timeout=12) as response:
                return response.status, json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as error:
            try:
                return error.code, json.loads(error.read().decode("utf-8"))
            except json.JSONDecodeError:
                return error.code, {}

    def api_domain_check(base: str, name: str) -> dict:
        query = urllib.parse.urlencode({"name": name})
        req = urllib.request.Request(base + "/api/services/domains/check?" + query, headers={"Accept": "application/json"})
        with urllib.request.urlopen(req, timeout=5) as response:
            if response.status != 200:
                raise TestFailure(f"GET /api/services/domains/check: HTTP {response.status}")
            payload = json.loads(response.read().decode("utf-8"))
        if not isinstance(payload, dict):
            raise TestFailure("Réponse API domaine invalide.")
        return payload

    try:
        print(f"Création des ressources isolées : {db_name} / {test_user}")
        setup_db = admin_sql(
            f"CREATE DATABASE {db_sql} CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"
        )
        if setup_db.returncode:
            raise TestFailure("L’administrateur MySQL n’a pas pu créer le schéma de test: " + (setup_db.stderr.strip() or setup_db.stdout.strip()))
        created = True
        setup_user = admin_sql(
            f"CREATE USER '{sql_user}'@'127.0.0.1' IDENTIFIED BY '{test_pass}';\n"
            f"GRANT ALL PRIVILEGES ON {db_sql}.* TO '{sql_user}'@'127.0.0.1';"
        )
        if setup_user.returncode:
            raise TestFailure("L’administrateur MySQL n’a pas pu créer/autoriser le rôle de test: " + (setup_user.stderr.strip() or setup_user.stdout.strip()))

        schema = SCHEMA.read_text(encoding="utf-8")
        # Do not execute the source file's CREATE DATABASE/USE development directives.
        schema = re.sub(
            r"(?im)^CREATE DATABASE IF NOT EXISTS `datamining`\s+CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;\s*",
            "", schema,
        )
        schema = re.sub(r"(?im)^USE `datamining`\s*;[^\n]*\n", "", schema)
        imported = test_sql("", stdin=schema)
        if imported.returncode:
            raise TestFailure("Import du schéma dans la base dédiée impossible: " + imported.stderr.strip())

        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            api_port = sock.getsockname()[1]
        php_env = os.environ.copy()
        invoice_tmp = tempfile.mkdtemp(prefix="sae-auth-invoices-")
        php_env.update({"DB_HOST": host, "DB_NAME": db_name, "DB_USER": test_user, "DB_PASS": test_pass, "DB_PORT": str(port), "APP_DEBUG": "0", "INVOICE_DIR": invoice_tmp})
        server = subprocess.Popen(
            [php, "-S", f"127.0.0.1:{api_port}", "-t", str(PUBLIC), str(PUBLIC / "index.php")],
            cwd=ROOT / "projet/back", env=php_env,
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        base = f"http://127.0.0.1:{api_port}"
        initial: list[dict] | None = None
        deadline = time.monotonic() + 12
        while time.monotonic() < deadline:
            if server.poll() is not None:
                raise TestFailure(f"Serveur PHP terminé prématurément (code {server.returncode}).")
            try:
                initial = api_offers(base)
                break
            except (urllib.error.URLError, TimeoutError, json.JSONDecodeError):
                time.sleep(0.15)
        if initial is None:
            raise TestFailure("API locale non disponible après 12 secondes.")
        hw_s = next((offer for offer in initial if offer.get("id") == "hw-s"), None)
        if args.scenario in {"auth06", "auth07", "auth12", "auth19"}:
            from http.cookiejar import CookieJar
            opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(CookieJar()))
            email = f"auth-{suffix}@example.invalid"
            if args.scenario == "auth06":
                statuses = [api_auth_status(base, email, "wrong-password", opener)[0] for _ in range(6)]
                if statuses[:5] != [401] * 5 or statuses[5] != 429:
                    raise TestFailure(f"AUTH-06 attendu 5 x HTTP 401 puis HTTP 429, reçu: {statuses}")
                print("OK  AUTH-06 — 5 échecs permis, 6e tentative limitée (HTTP 429)")
            elif args.scenario == "auth07":
                # The known demo password/hash is used only inside the disposable schema,
                # under a freshly generated identity; the shared demo account is untouched.
                test_email = f"auth-reset-{suffix}@example.invalid"
                inserted_client = test_sql(
                    "INSERT INTO clients (nom, email, mot_de_passe, telephone) VALUES "
                    f"('AUTH isolated test', '{test_email}', '$2y$12$FqcrgGpxQd/mMeL2RyjyBOTse7z5K3mgxsg7znwSvBiq29WqL2xNy', '0600000000')"
                )
                if inserted_client.returncode:
                    raise TestFailure("Création du client de test AUTH dans la base jetable impossible: " + inserted_client.stderr.strip())
                isolated_opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(CookieJar()))
                statuses_before = [api_auth_status(base, test_email, "incorrect-auth-test", isolated_opener)[0] for _ in range(3)]
                valid_status, _ = api_auth_status(base, test_email, "sae2026", isolated_opener)
                # Successful authentication clears the per-email limiter; one later bad
                # attempt must therefore be an ordinary credential failure, not a lockout.
                after_success, _ = api_auth_status(base, test_email, "incorrect-auth-test", isolated_opener)
                if statuses_before != [401] * 3 or valid_status != 200 or after_success != 401:
                    raise TestFailure(f"AUTH-07 échec: avant={statuses_before}, succès={valid_status}, après={after_success}")
                print("OK  AUTH-07 — identité jetable: 3 échecs, connexion réussie, nouvel échec accepté")
            elif args.scenario == "auth12":
                test_email = f"auth-inactive-{suffix}@example.invalid"
                inserted_client = test_sql(
                    "INSERT INTO clients (nom, email, mot_de_passe, telephone, est_actif) VALUES "
                    f"('AUTH inactive test', '{test_email}', '$2y$12$FqcrgGpxQd/mMeL2RyjyBOTse7z5K3mgxsg7znwSvBiq29WqL2xNy', '0600000000', 0)"
                )
                if inserted_client.returncode:
                    raise TestFailure("Création du client inactif dans la base jetable impossible: " + inserted_client.stderr.strip())
                status, payload = api_auth_status(base, test_email, "sae2026", opener)
                if status != 401 or "Identifiants invalides" not in json.dumps(payload):
                    raise TestFailure(f"AUTH-12 attendu HTTP 401 générique, reçu HTTP {status}: {payload}")
                print("OK  AUTH-12 — compte inactif isolé refusé avec réponse générique HTTP 401")
            elif args.scenario == "auth19":
                test_email = f"auth-register-{suffix}@example.invalid"
                registration_opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(CookieJar()))
                status, payload = api_auth_register(base, test_email, registration_opener)
                if status != 201 or payload.get("client", {}).get("email") != test_email or "mot_de_passe" in payload.get("client", {}):
                    raise TestFailure(f"AUTH-19 réponse d’inscription inattendue: HTTP {status}, payload={payload}")
                me_req = urllib.request.Request(base + "/api/auth/me", headers={"Accept": "application/json"})
                with registration_opener.open(me_req, timeout=5) as me_response:
                    me_payload = json.loads(me_response.read().decode("utf-8"))
                if me_payload.get("client", {}).get("email") != test_email:
                    raise TestFailure(f"AUTH-19 compte créé mais session non authentifiée: {me_payload}")
                row = test_sql(f"SELECT COUNT(*) FROM clients WHERE email = '{test_email}'")
                if row.returncode or row.stdout.strip() != "1":
                    raise TestFailure("AUTH-19 compte absent de la base temporaire après inscription.")

                # Full acceptance check: one demo offer is ordered in this disposable
                # database only. Provisionner is currently a DB simulation; invoice output
                # is redirected to invoice_tmp and deleted in finally.
                cart_status, cart_payload = api_authenticated_post(base, "/api/cart", {"offreId": "hw-s", "options": {}}, registration_opener)
                if cart_status != 200 or not cart_payload.get("cart"):
                    raise TestFailure(f"AUTH-19 ajout d’offre au panier refusé: HTTP {cart_status}, {cart_payload}")
                order_status, order_payload = api_authenticated_post(base, "/api/orders", {}, registration_opener)
                if order_status != 200 or not order_payload.get("order", {}).get("reference") or not order_payload.get("services"):
                    raise TestFailure(f"AUTH-19 commande/provisionnement simulé attendu, reçu HTTP {order_status}: {order_payload}")
                client_id_row = test_sql(f"SELECT id FROM clients WHERE email = '{test_email}'")
                if client_id_row.returncode or not client_id_row.stdout.strip().isdigit():
                    raise TestFailure("AUTH-19 client temporaire introuvable pour vérifier la commande.")
                client_id = int(client_id_row.stdout.strip())
                order_row = test_sql(f"SELECT COUNT(*) FROM commandes WHERE client_id = {client_id}")
                service_row = test_sql(f"SELECT COUNT(*) FROM services WHERE client_id = {client_id}")
                invoice_row = test_sql(f"SELECT COUNT(*) FROM factures WHERE client_id = {client_id}")
                if any(result.returncode for result in (order_row, service_row, invoice_row)) or order_row.stdout.strip() != "1" or service_row.stdout.strip() != "1" or invoice_row.stdout.strip() != "1":
                    raise TestFailure("AUTH-19 commande, service et facture attendus dans le schéma isolé.")
                print("OK  AUTH-19 — compte créé et connecté; offre hw-s commandée, service provisionné et facture créée dans la base temporaire")
        elif args.scenario == "cat07":
            hw_s = next((offer for offer in initial if offer.get("id") == "hw-s"), None)
            if not hw_s:
                raise TestFailure("hw-s absent du catalogue initial de la base fraîche.")
            original_active = int(hw_s.get("actif", 1))
            if original_active != 1:
                raise TestFailure("La donnée seed hw-s devrait être active initialement.")
            print("OK  base isolée initialisée — hw-s actif")

            changed = test_sql("UPDATE offres SET actif = 0 WHERE id = 'hw-s'")
            if changed.returncode:
                raise TestFailure("Désactivation de hw-s impossible: " + changed.stderr.strip())
            visible = any(offer.get("id") == "hw-s" for offer in api_offers(base))
            if visible:
                raise TestFailure("CAT-07 échoué: hw-s reste visible après désactivation.")
            print("OK  CAT-07 — hw-s inactif absent de GET /api/offers")

            restored = test_sql("UPDATE offres SET actif = 1 WHERE id = 'hw-s'")
            if restored.returncode or not any(offer.get("id") == "hw-s" for offer in api_offers(base)):
                raise TestFailure("Restauration de hw-s non confirmée dans le catalogue API.")
            print("OK  état restauré — hw-s réapparaît dans GET /api/offers")
        elif args.scenario == "dom02":
            client_result = test_sql("SELECT id FROM clients WHERE email = 'client@webclient.fr'")
            if client_result.returncode or not client_result.stdout.strip().isdigit():
                raise TestFailure("Client de démonstration absent du schéma isolé.")
            client_id = int(client_result.stdout.strip())
            domain_label = "cat07check-" + suffix[:8]
            inserted = test_sql(
                "INSERT INTO domaines (client_id, nom, extension, statut) "
                f"VALUES ({client_id}, '{domain_label}', 'fr', 'enregistre')"
            )
            if inserted.returncode:
                raise TestFailure("Insertion du domaine témoin dans la base isolée impossible: " + inserted.stderr.strip())
            answer = api_domain_check(base, domain_label + ".fr")
            if answer.get("name") != domain_label + ".fr" or answer.get("available") is not False:
                raise TestFailure(f"DOM-02 attendu indisponible, réponse reçue: {answer}")
            if answer.get("price") != 10 or answer.get("period") != "an":
                raise TestFailure(f"Tarif/période domaine inattendu dans la réponse: {answer}")
            print(f"OK  DOM-02 — {domain_label}.fr enregistré localement, API available=false, tarif 10 €/an")
            deleted = test_sql(
                f"DELETE FROM domaines WHERE client_id = {client_id} AND nom = '{domain_label}' AND extension = 'fr'"
            )
            if deleted.returncode:
                raise TestFailure("Nettoyage de la ligne domaine témoin impossible.")
            print("OK  ligne domaine témoin supprimée de la base isolée")
        else:
            client_result = test_sql("SELECT id FROM clients WHERE email = 'client@webclient.fr'")
            if client_result.returncode or not client_result.stdout.strip().isdigit():
                raise TestFailure("Client de démonstration absent du schéma isolé.")
            client_id = int(client_result.stdout.strip())
            domain_label = "dom11check-" + suffix[:8]
            inserted = test_sql(
                "INSERT INTO domaines (client_id, nom, extension, statut) "
                f"VALUES ({client_id}, '{domain_label}', 'fr', 'enregistre')"
            )
            if inserted.returncode:
                raise TestFailure("Insertion du domaine de test impossible: " + inserted.stderr.strip())
            same_account = api_domain_check(base, domain_label + ".fr")
            other_account = api_domain_check(base, domain_label + ".fr")
            for label, answer in (("client propriétaire", same_account), ("autre client", other_account)):
                if answer.get("available") is not False:
                    raise TestFailure(f"DOM-11: domaine déjà enregistré déclaré disponible pour {label}: {answer}")
            print("OK  DOM-11 — domaine enregistré déclaré pris pour les vérifications répétées")
            deleted = test_sql(
                f"DELETE FROM domaines WHERE client_id = {client_id} AND nom = '{domain_label}' AND extension = 'fr'"
            )
            if deleted.returncode:
                raise TestFailure("Nettoyage de la ligne domaine témoin impossible.")
            print("OK  domaine témoin supprimé de la base isolée")
        outcome = 0
    except (TestFailure, OSError, subprocess.SubprocessError, urllib.error.URLError) as error:
        case_id = {"cat07": "CAT-07", "dom02": "DOM-02", "dom11": "DOM-11", "auth06": "AUTH-06", "auth07": "AUTH-07", "auth12": "AUTH-12", "auth19": "AUTH-19"}[args.scenario]
        print(f"ÉCHEC {case_id} — {error}", file=sys.stderr)
    finally:
        if server is not None:
            server.terminate()
            try:
                server.wait(timeout=3)
            except subprocess.TimeoutExpired:
                server.kill()
                server.wait(timeout=3)
        for auth_email in auth_emails:
            limiter = ROOT / "projet/back/storage/rate-limits" / (hashlib.sha256(("login:" + auth_email).strip().lower().encode()).hexdigest() + ".json")
            try:
                limiter.unlink(missing_ok=True)
            except OSError as error:
                print(f"AVERTISSEMENT — compteur temporaire à nettoyer manuellement: {limiter} ({error})", file=sys.stderr)
                outcome = 1
        if invoice_tmp:
            shutil.rmtree(invoice_tmp, ignore_errors=True)
        if created:
            cleanup = admin_sql(f"DROP DATABASE IF EXISTS {db_sql}; DROP USER IF EXISTS '{sql_user}'@'127.0.0.1';")
            if cleanup.returncode:
                print("AVERTISSEMENT — nettoyage administrateur incomplet; ressources à supprimer manuellement:", file=sys.stderr)
                print(f"  base: {db_name}; utilisateur: {test_user}@127.0.0.1", file=sys.stderr)
                print(cleanup.stderr.strip(), file=sys.stderr)
                outcome = 1
            else:
                print("OK  base et utilisateur temporaires supprimés; base partagée inchangée")
    if outcome == 0:
        case_id = {"cat07": "CAT-07", "dom02": "DOM-02", "dom11": "DOM-11", "auth06": "AUTH-06", "auth07": "AUTH-07", "auth12": "AUTH-12", "auth19": "AUTH-19"}[args.scenario]
        print(f"SUCCÈS — {case_id} exécuté sur base isolée; aucune mutation de la base partagée.")
    return outcome


if __name__ == "__main__":
    raise SystemExit(main())
