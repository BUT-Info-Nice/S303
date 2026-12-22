#!/usr/bin/env python3
"""Run one CART scenario against a disposable MySQL schema and local PHP API only."""
from __future__ import annotations

import argparse
import getpass
import json
import os
import re
import secrets
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
import uuid
from http.cookiejar import CookieJar
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[2]
SCHEMA = ROOT / "projet/back/config/database.sql"
CONFIG = ROOT / "projet/back/config/config.php"
PUBLIC = ROOT / "projet/back/public"
PASSWORD_HASH = "$2y$12$FqcrgGpxQd/mMeL2RyjyBOTse7z5K3mgxsg7znwSvBiq29WqL2xNy"  # sae2026


class TestFailure(RuntimeError):
    pass


def read_database_config(php: str) -> dict[str, str]:
    code = 'require $argv[1]; echo json_encode(["host" => DB_HOST, "port" => DB_PORT]);'
    result = subprocess.run([php, "-r", code, str(CONFIG)], capture_output=True, text=True, check=False)
    if result.returncode:
        raise TestFailure("Impossible de lire la configuration DB PHP: " + result.stderr.strip())
    values = json.loads(result.stdout)
    return {key: str(value) for key, value in values.items()}


def decode_response(response) -> tuple[int, dict]:
    body = response.read().decode("utf-8")
    try:
        return response.status, json.loads(body)
    except json.JSONDecodeError:
        return response.status, {"raw": body[:300]}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", required=True, choices=[f"CART-{n:02d}" for n in range(1, 15)])
    parser.add_argument("--admin", default=os.getenv("CART_ADMIN_DB_USER"), metavar="UTILISATEUR", help="Compte MySQL administrateur TCP.")
    parser.add_argument("--admin-via-sudo", action="store_true", default=os.getenv("CART_ADMIN_VIA_SUDO") == "1", help="Utiliser sudo mysql via socket local.")
    args = parser.parse_args()
    mysql, php = shutil.which("mysql"), shutil.which("php")
    if not mysql or not php:
        print("ERREUR — mysql et PHP CLI sont requis; aucun schéma n’a été créé.", file=sys.stderr)
        return 2
    try:
        config = read_database_config(php)
    except (TestFailure, json.JSONDecodeError) as error:
        print(f"ERREUR — configuration DB illisible: {error}", file=sys.stderr)
        return 2

    if args.admin_via_sudo:
        sudo = shutil.which("sudo")
        if not sudo:
            print("ERREUR — sudo introuvable; aucun schéma n’a été créé.", file=sys.stderr)
            return 2
        admin_cmd = [sudo, mysql, "--user", "root", "--default-character-set=utf8mb4"]
        admin_env = os.environ.copy()
        admin_env.pop("MYSQL_PWD", None)
    else:
        admin_user = args.admin or input("Compte MySQL administrateur TCP : ").strip()
        admin_pass = os.getenv("CART_ADMIN_DB_PASS")
        if admin_pass is None:
            admin_pass = getpass.getpass("Mot de passe administrateur MySQL (saisie masquée) : ")
        if not admin_user or not admin_pass:
            print("ERREUR — identifiants administrateur incomplets; aucun schéma n’a été créé.", file=sys.stderr)
            return 2
        host = os.getenv("DB_HOST", config["host"])
        port = os.getenv("DB_PORT", config["port"])
        admin_cmd = [mysql, "--host", host, "--port", str(port), "--user", admin_user, "--default-character-set=utf8mb4"]
        admin_env = os.environ.copy()
        admin_env["MYSQL_PWD"] = admin_pass

    host = os.getenv("DB_HOST", config["host"])
    port = os.getenv("DB_PORT", config["port"])
    suffix = uuid.uuid4().hex[:12]
    db_name = f"dm_cart_test_{suffix}"
    db_user = f"dm_cart_{suffix}"
    db_pass = secrets.token_hex(24)
    sql_user = db_user.replace("'", "''")
    db_ident = f"`{db_name}`"
    db_env = os.environ.copy()
    db_env["MYSQL_PWD"] = db_pass
    db_cmd = [mysql, "--host", host, "--port", str(port), "--user", db_user, "--default-character-set=utf8mb4"]
    created_db = created_user = False
    server: subprocess.Popen | None = None
    invoice_dir: str | None = None
    outcome = 1

    def admin_sql(sql: str) -> subprocess.CompletedProcess:
        return subprocess.run(admin_cmd + ["--batch"], input=sql, capture_output=True, text=True, env=admin_env, check=False)

    def sql(query: str, *, stdin: str | None = None) -> subprocess.CompletedProcess:
        command = db_cmd + ["--database", db_name]
        if stdin is None:
            command += ["--batch", "--skip-column-names", "--execute", query]
        else:
            command += ["--batch", "--skip-column-names"]
        return subprocess.run(command, input=stdin, capture_output=True, text=True, env=db_env, check=False)

    def request(opener: urllib.request.OpenerDirector, method: str, path: str, payload: dict | None = None, *, csrf: bool = True) -> tuple[int, dict]:
        data = dict(payload) if payload is not None else None
        csrf_token = ""
        if method in {"POST", "PUT", "DELETE"} and csrf:
            with opener.open(urllib.request.Request(base + "/api/csrf", headers={"Accept": "application/json"}), timeout=5) as response:
                csrf_token = json.loads(response.read().decode("utf-8")).get("csrfToken", "")
            if method == "DELETE":
                data = None
            else:
                if data is None:
                    data = {}
                data["_csrf"] = csrf_token
        body = json.dumps(data).encode() if data is not None else None
        headers = {"Accept": "application/json"}
        if method == "DELETE" and csrf:
            headers["X-CSRF-Token"] = csrf_token
        if body is not None:
            headers["Content-Type"] = "application/json"
        req = urllib.request.Request(base + path, data=body, headers=headers, method=method)
        try:
            with opener.open(req, timeout=10) as response:
                return decode_response(response)
        except urllib.error.HTTPError as error:
            return decode_response(error)

    def login(opener: urllib.request.OpenerDirector, email: str) -> None:
        status, payload = request(opener, "POST", "/api/auth/login", {"email": email, "password": "sae2026"})
        if status != 200 or payload.get("client", {}).get("email") != email:
            raise TestFailure(f"Connexion du compte isolé impossible: HTTP {status}, {payload}")

    def cart(opener: urllib.request.OpenerDirector) -> dict:
        status, payload = request(opener, "GET", "/api/cart")
        if status != 200 or not isinstance(payload.get("cart"), dict):
            raise TestFailure(f"GET /api/cart inattendu: HTTP {status}, {payload}")
        return payload["cart"]

    def add(opener: urllib.request.OpenerDirector, offer: str = "hw-s", options=None, *, csrf: bool = True, **extra) -> tuple[int, dict]:
        payload = {"offreId": offer, "options": [] if options is None else options}
        payload.update(extra)
        return request(opener, "POST", "/api/cart", payload, csrf=csrf)

    try:
        print(f"Création des ressources isolées : {db_name} / {db_user}")
        result = admin_sql(f"CREATE DATABASE {db_ident} CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;")
        if result.returncode:
            raise TestFailure("Création de la base jetable impossible: " + (result.stderr.strip() or result.stdout.strip()))
        created_db = True
        result = admin_sql(f"CREATE USER '{sql_user}'@'127.0.0.1' IDENTIFIED BY '{db_pass}'; GRANT ALL PRIVILEGES ON {db_ident}.* TO '{sql_user}'@'127.0.0.1';")
        if result.returncode:
            raise TestFailure("Création/autorisation du compte SQL temporaire impossible: " + (result.stderr.strip() or result.stdout.strip()))
        created_user = True
        schema = SCHEMA.read_text(encoding="utf-8")
        schema = re.sub(r"(?im)^CREATE DATABASE IF NOT EXISTS `datamining`\s+CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;\s*", "", schema)
        schema = re.sub(r"(?im)^USE `datamining`\s*;[^\n]*\n", "", schema)
        imported = sql("", stdin=schema)
        if imported.returncode:
            raise TestFailure("Import du schéma dans la base jetable impossible: " + imported.stderr.strip())

        # Create two known identities in the disposable DB; no shared client is modified.
        email_a = f"cart-a-{suffix}@example.invalid"
        email_b = f"cart-b-{suffix}@example.invalid"
        for email in (email_a, email_b):
            inserted = sql("INSERT INTO clients (nom, email, mot_de_passe, telephone) VALUES "
                           f"('CART isolated test', '{email}', '{PASSWORD_HASH}', '0600000000')")
            if inserted.returncode:
                raise TestFailure("Création du client temporaire impossible: " + inserted.stderr.strip())

        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            api_port = sock.getsockname()[1]
        invoice_dir = tempfile.mkdtemp(prefix="sae-cart-invoices-")
        php_env = os.environ.copy()
        php_env.update({"DB_HOST": host, "DB_PORT": str(port), "DB_NAME": db_name, "DB_USER": db_user, "DB_PASS": db_pass, "APP_DEBUG": "0", "INVOICE_DIR": invoice_dir})
        server = subprocess.Popen([php, "-S", f"127.0.0.1:{api_port}", "-t", str(PUBLIC), str(PUBLIC / "index.php")], cwd=ROOT / "projet/back", env=php_env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        base = f"http://127.0.0.1:{api_port}"
        deadline = time.monotonic() + 12
        ready = False
        while time.monotonic() < deadline:
            if server.poll() is not None:
                raise TestFailure(f"Serveur PHP local arrêté (code {server.returncode}).")
            try:
                req = urllib.request.Request(base + "/api/offers", headers={"Accept": "application/json"})
                with urllib.request.urlopen(req, timeout=2) as response:
                    ready = response.status == 200
                if ready:
                    break
            except (urllib.error.URLError, TimeoutError):
                time.sleep(0.15)
        if not ready:
            raise TestFailure("API locale non disponible après 12 secondes.")

        opener_a = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(CookieJar()))
        opener_b = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(CookieJar()))
        case = args.case
        if case == "CART-01":
            login(opener_a, email_a)
            status, payload = add(opener_a)
            rows = payload.get("cart", {})
            ok = status == 200 and len(rows) == 1 and next(iter(rows.values()), {}).get("offre_id") == "hw-s" and next(iter(rows.values()), {}).get("qte") == 1 and float(next(iter(rows.values()), {}).get("prix_ht", -1)) == 5.0
        elif case == "CART-02":
            login(opener_a, email_a)
            add(opener_a); status, payload = add(opener_a)
            rows = payload.get("cart", {})
            ok = status == 200 and len(rows) == 1 and next(iter(rows.values()), {}).get("qte") == 2
        elif case == "CART-03":
            login(opener_a, email_a)
            add(opener_a, "domaine", {"extension": "fr"}); status, payload = add(opener_a, "domaine", {"extension": "com"})
            rows = payload.get("cart", {})
            opts = {tuple(sorted(row.get("options", {}).items())) for row in rows.values()}
            ok = status == 200 and len(rows) == 2 and opts == {(('extension', 'fr'),), (('extension', 'com'),)}
        elif case == "CART-04":
            login(opener_a, email_a)
            status, _ = add(opener_a, "unknown-offer-id")
            ok = status == 404 and cart(opener_a) == {}
        elif case == "CART-05":
            status, _ = add(opener_a)
            ok = status == 401
        elif case == "CART-06":
            login(opener_a, email_a)
            status, payload = add(opener_a, csrf=False)
            after = cart(opener_a)
            ok = status == 403 and after == {}
            if not ok:
                raise TestFailure(f"CART-06 attendu POST /api/cart sans CSRF -> HTTP 403 et panier vide; reçu HTTP {status}, réponse={payload}, panier={after}")
        elif case in {"CART-07", "CART-08"}:
            login(opener_a, email_a)
            status, payload = add(opener_a)
            rows = payload.get("cart", {})
            key = next(iter(rows), None)
            if status != 200 or not key:
                raise TestFailure("Ajout préalable au panier impossible.")
            encoded_key = quote(key, safe="")
            first_status, first_payload = request(opener_a, "DELETE", "/api/cart/" + encoded_key)
            if case == "CART-07":
                ok = first_status == 200 and first_payload.get("cart") == {}
            else:
                second_status, second_payload = request(opener_a, "DELETE", "/api/cart/" + encoded_key)
                ok = first_status == 200 and second_status == 200 and second_payload.get("cart") == {}
        elif case == "CART-09":
            login(opener_a, email_a)
            add(opener_a, "hw-s"); add(opener_a, "m")
            status, payload = request(opener_a, "DELETE", "/api/cart")
            ok = status == 200 and payload.get("cart") == {}
        elif case == "CART-10":
            login(opener_a, email_a)
            add(opener_a)
            before = cart(opener_a)
            after = cart(opener_a)  # New HTTP request, same persisted server session cookie.
            ok = len(before) == 1 and after == before
        elif case == "CART-11":
            login(opener_a, email_a); login(opener_b, email_b)
            add(opener_a)
            ok = len(cart(opener_a)) == 1 and cart(opener_b) == {}
        elif case == "CART-12":
            login(opener_a, email_a)
            status, payload = add(opener_a, "hw-s", {"tier": "basic"}, prix_ht=0, qte=999)
            rows = payload.get("cart", {})
            row = next(iter(rows.values()), {})
            ok = status == 200 and len(rows) == 1 and float(row.get("prix_ht", -1)) == 5.0 and row.get("qte") == 1
        elif case == "CART-13":
            login(opener_a, email_a)
            hostile = "<script>alert(1)</script>\"; DROP TABLE clients;--"
            clients_before = sql("SELECT COUNT(*) FROM clients")
            before_count = clients_before.stdout.strip() if clients_before.returncode == 0 else "erreur SQL"
            status, payload = add(opener_a, "domaine", {"extension": hostile})
            rows = payload.get("cart", {})
            row = next(iter(rows.values()), {}) if isinstance(rows, dict) else {}
            clients_check = sql("SELECT COUNT(*) FROM clients")
            clients_count = clients_check.stdout.strip() if clients_check.returncode == 0 else "erreur SQL"
            if status in {200, 201}:
                options_safe = len(rows) == 1 and row.get("options", {}).get("extension") == hostile
            elif status in {400, 422}:
                options_safe = cart(opener_a) == {}
            else:
                options_safe = False
            ok = options_safe and before_count != "erreur SQL" and clients_count == before_count
            if not ok:
                raise TestFailure(f"CART-13 options hostiles: HTTP {status}, réponse={payload}, clients avant/après={before_count}/{clients_count}")
        else:  # CART-14
            login(opener_a, email_a)
            status, payload = request(opener_a, "POST", "/api/orders", {})
            count = sql("SELECT COUNT(*) FROM commandes").stdout.strip()
            ok = status == 400 and "panier est vide" in payload.get("error", "").lower() and count == "0"

        if not ok:
            raise TestFailure(f"{case} échoué — statut/réponse inattendus; aucune mutation hors de la base jetable.")
        print(f"OK  {case} — contrôle exécuté dans un schéma et une session isolés")
        outcome = 0
    except (TestFailure, OSError, subprocess.SubprocessError, urllib.error.URLError, json.JSONDecodeError) as error:
        print(f"ÉCHEC {args.case} — {error}", file=sys.stderr)
    finally:
        if server is not None:
            server.terminate()
            try:
                server.wait(timeout=3)
            except subprocess.TimeoutExpired:
                server.kill(); server.wait(timeout=3)
        if invoice_dir:
            shutil.rmtree(invoice_dir, ignore_errors=True)
        if created_db or created_user:
            cleanup_sql = f"DROP DATABASE IF EXISTS {db_ident}; DROP USER IF EXISTS '{sql_user}'@'127.0.0.1';"
            cleaned = admin_sql(cleanup_sql)
            if cleaned.returncode:
                print(f"AVERTISSEMENT — nettoyage incomplet, base={db_name}, utilisateur={db_user}", file=sys.stderr)
                outcome = 1
            else:
                print("OK  base et compte SQL temporaires supprimés; base partagée intacte")
    return outcome


if __name__ == "__main__":
    raise SystemExit(main())
