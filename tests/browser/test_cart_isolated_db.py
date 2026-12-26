#!/usr/bin/env python3
"""Run one CART scenario against a disposable MySQL schema and local PHP API only."""
from __future__ import annotations

import argparse
from datetime import date
import getpass
import json
import os
import re
import secrets
import shutil
import signal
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

from test_card_isolated_db.terminal import orange, red

ROOT = Path(__file__).resolve().parents[2]
SCHEMA = ROOT / "projet/back/config/database.sql"
CONFIG = ROOT / "projet/back/config/config.php"
PUBLIC = ROOT / "projet/back/public"
SQL_CONFORMITE = ROOT / "projet/back/tests/sql/test_conformite.sql"
MIGRATION_SGBD = ROOT / "projet/back/config/migrations/2026-12-26-sgbd-offers.sql"
PASSWORD_HASH = "$2y$12$FqcrgGpxQd/mMeL2RyjyBOTse7z5K3mgxsg7znwSvBiq29WqL2xNy"  # sae2026
# SQL-01 vérifie que la base interrogée s'appelle « datamining » : un schéma jetable
# `dm_*` ne peut pas y répondre, ce contrôle est donc ignoré et signalé.
SQL_CONTROLES_LIES_AU_NOM = {"SQL-01"}


def parse_sql_controls(output: str) -> tuple[list[str], list[str]]:
    """Lit la sortie du fichier SQL (id, contrôle, PASS/FAIL, détails, tabulés).

    Retourne (contrôles conformes, contrôles en échec) sous forme de libellés
    « SQL-NN — contrôle ».
    """
    passed: list[str] = []
    failed: list[str] = []
    for line in output.splitlines():
        fields = line.split("\t")
        if len(fields) < 3:
            continue
        identifier, label, result = fields[0].strip(), fields[1].strip(), fields[2].strip().upper()
        if not re.fullmatch(r"SQL-\d+", identifier):
            continue
        entry = f"{identifier} — {label}"
        if result == "PASS":
            passed.append(entry)
        elif result == "FAIL":
            details = fields[3].strip() if len(fields) > 3 else ""
            failed.append(f"{entry} ({details})" if details else entry)
    return passed, failed


def split_ignored_controls(failed: list[str]) -> tuple[list[str], list[str]]:
    """Sépare les contrôles bloquants de ceux qui dépendent du nom de la base."""
    blocking: list[str] = []
    ignored: list[str] = []
    for item in failed:
        target = ignored if item.split(" ", 1)[0] in SQL_CONTROLES_LIES_AU_NOM else blocking
        target.append(item)
    return blocking, ignored


class TestFailure(RuntimeError):
    pass


class NonImplementedFeature(RuntimeError):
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


def run_order_unauthenticated_without_db(php: str, config: dict[str, str]) -> int:
    """ORD-17 is HTTP/session-only: exercise it without creating a database."""
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    env = os.environ.copy()
    env.update({"DB_HOST": config["host"], "DB_PORT": config["port"]})
    server = subprocess.Popen(
        [php, "-S", f"127.0.0.1:{port}", "-t", str(PUBLIC), str(PUBLIC / "index.php")],
        cwd=ROOT / "projet/back", env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    try:
        deadline = time.monotonic() + 8
        while time.monotonic() < deadline:
            if server.poll() is not None:
                raise TestFailure("Serveur PHP local arrêté avant ORD-17.")
            try:
                with socket.create_connection(("127.0.0.1", port), timeout=0.2):
                    break
            except OSError:
                time.sleep(0.1)
        else:
            raise TestFailure("Serveur PHP local indisponible pour ORD-17.")
        request = urllib.request.Request(
            f"http://127.0.0.1:{port}/api/orders", data=b"{}",
            headers={"Accept": "application/json", "Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=5) as response:
                status, payload = decode_response(response)
        except urllib.error.HTTPError as error:
            status, payload = decode_response(error)
        if status != 401:
            raise TestFailure(f"ORD-17 attendu HTTP 401 sans session; reçu HTTP {status}: {payload}")
        print("OK  ORD-17 — HTTP 401 sans session (aucun schéma créé ni modifié)")
        return 0
    except (TestFailure, OSError, urllib.error.URLError) as error:
        print(red(f"ÉCHEC ORD-17 — {error}", sys.stderr), file=sys.stderr)
        return 1
    finally:
        server.terminate()
        try:
            server.wait(timeout=3)
        except subprocess.TimeoutExpired:
            server.kill()
            server.wait(timeout=3)


def run_shared_readonly_session_case(php: str, case: str) -> int:
    """Exercise read-only ORD cases with a throwaway PHP session, never a DB schema."""
    session_dir = tempfile.mkdtemp(prefix="sae-ord23-sessions-")
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    server = subprocess.Popen(
        [php, "-d", f"session.save_path={session_dir}", "-S", f"127.0.0.1:{port}",
         "-t", str(PUBLIC), str(PUBLIC / "index.php")],
        cwd=ROOT / "projet/back", env={**os.environ, "APP_DEBUG": "0", "RATE_LIMIT_DIR": str(Path(session_dir) / "rate-limits")},
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(CookieJar()))
    base = f"http://127.0.0.1:{port}"

    def api(method: str, path: str, payload: dict | None = None, *, csrf: bool = True, session=None) -> tuple[int, dict]:
        session = session or opener
        data = dict(payload) if payload is not None else None
        headers = {"Accept": "application/json"}
        if method in {"POST", "PUT", "DELETE"} and csrf:
            with session.open(urllib.request.Request(base + "/api/csrf", headers=headers), timeout=5) as response:
                token = json.loads(response.read().decode("utf-8"))["csrfToken"]
            headers["X-CSRF-Token"] = token
            if method != "DELETE":
                data = data or {}
        body = json.dumps(data).encode() if data is not None else None
        if body is not None:
            headers["Content-Type"] = "application/json"
        request = urllib.request.Request(base + path, data=body, headers=headers, method=method)
        try:
            with session.open(request, timeout=8) as response:
                return decode_response(response)
        except urllib.error.HTTPError as error:
            return decode_response(error)

    try:
        deadline = time.monotonic() + 8
        while time.monotonic() < deadline and server.poll() is None:
            try:
                with socket.create_connection(("127.0.0.1", port), timeout=0.2):
                    break
            except OSError:
                time.sleep(0.1)
        else:
            raise TestFailure("Serveur PHP local indisponible pour ORD-23.")
        status, login_payload = api("POST", "/api/auth/login", {"email": "client@webclient.fr", "password": "sae2026"})
        if status != 200:
            raise TestFailure(f"{case} lecture seule: compte de démonstration absent/inaccessible (HTTP {status}).")
        if case.startswith("FACT-"):
            status, listed = api("GET", "/api/invoices")
            invoices = listed.get("invoices", [])
            if status != 200 or not isinstance(invoices, list):
                raise TestFailure(f"GET /api/invoices inattendu: HTTP {status}, {listed}")
            if case == "FACT-07":
                email_b = os.getenv("FACT_CLIENT_B_EMAIL", "").strip()
                password_b = os.getenv("FACT_CLIENT_B_PASSWORD", "")
                if not email_b or not password_b:
                    raise NonImplementedFeature("définir FACT_CLIENT_B_EMAIL et FACT_CLIENT_B_PASSWORD pour tester l'IDOR sans créer de base")
                if not invoices:
                    raise NonImplementedFeature("client A ne possède pas de facture de référence pour ce contrôle en lecture seule")
                other = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(CookieJar()))
                status, client_b = api("POST", "/api/auth/login", {"email": email_b, "password": password_b}, session=other)
                if status != 200:
                    raise TestFailure(f"Connexion Client B impossible: HTTP {status}")
                invoice_id = int(invoices[0].get("id", 0))
                status, denied = api("GET", f"/api/invoices/{invoice_id}", session=other)
                if status != 404:
                    raise TestFailure(f"FACT-07 attendu HTTP 404 pour la facture de Client A; reçu HTTP {status}: {denied}")
                print("OK  FACT-07 — Client B reçoit HTTP 404 pour la facture de A; aucun schéma créé")
                return 0
            if case == "FACT-05":
                client_id = login_payload.get("client", {}).get("id")
                if any(str(item.get("client_id")) != str(client_id) for item in invoices):
                    raise TestFailure("La liste expose une facture qui n'appartient pas au client connecté.")
                print("OK  FACT-05 — GET factures réel, propriété vérifiée; aucune base recréée")
                return 0
            requested_id = os.getenv("FACT_TEST_INVOICE_ID", "").strip()
            if requested_id:
                invoices = [item for item in invoices if str(item.get("id")) == requested_id]
            if not invoices:
                hint = f" (FACT_TEST_INVOICE_ID={requested_id} absent de la liste)" if requested_id else ""
                print(orange(f"NON LIVRÉ {case} — compte de démonstration sans facture de référence{hint}; aucun schéma créé"))
                return 3
            invoice_id = int(invoices[0].get("id", 0))
            if case == "FACT-06":
                status, detail = api("GET", f"/api/invoices/{invoice_id}")
                invoice = detail.get("invoice", {})
                required = {"id", "client_id", "numero", "montant_ht", "montant_ttc", "type", "statut", "date_emission", "echeance"}
                if status != 200 or not required.issubset(invoice) or str(invoice.get("client_id")) != str(login_payload.get("client", {}).get("id")):
                    raise TestFailure(f"Détail facture incomplet ou mauvais propriétaire: HTTP {status}, {detail}")
                print("OK  FACT-06 — détail facture réel complet; aucune base recréée")
                return 0
            if case in {"FACT-08", "FACT-09"} and not Path(invoices[0].get("pdf_path") or "").is_file():
                print(orange(f"NON LIVRÉ {case} — aucune facture avec PDF déjà présent; pour respecter la lecture seule, aucune génération n'a été déclenchée"))
                return 3
            if case == "FACT-08":
                request = urllib.request.Request(base + f"/api/invoices/{invoice_id}/pdf", headers={"Accept": "application/pdf"})
                try:
                    with opener.open(request, timeout=15) as response:
                        content = response.read()
                        content_type = response.headers.get("Content-Type", "")
                        status = response.status
                except urllib.error.HTTPError as error:
                    status, content_type, content = error.code, error.headers.get("Content-Type", ""), error.read()
                if status != 200 or not content_type.startswith("application/pdf") or not content.startswith(b"%PDF"):
                    raise TestFailure(f"PDF invalide: HTTP {status}, type={content_type}, prefix={content[:20]!r}")
                print("OK  FACT-08 — PDF réel servi et signature vérifiée; aucune base recréée")
                return 0
            if case == "FACT-09":
                request = urllib.request.Request(base + f"/api/invoices/{invoice_id}/pdf", headers={"Accept": "application/pdf"})
                try:
                    with opener.open(request, timeout=15) as response: content = response.read(); status = response.status
                except urllib.error.HTTPError as error: status, content = error.code, error.read()
                if status != 200 or not content.startswith(b"%PDF"):
                    raise TestFailure(f"PDF indisponible pour conformité: HTTP {status}")
                extractor = shutil.which("pdftotext")
                if not extractor:
                    print(orange("NON LIVRÉ FACT-09 — pdftotext absent; PDF reçu mais contenu de l'annexe A non vérifiable"))
                    return 3
                with tempfile.NamedTemporaryFile(suffix=".pdf") as pdf_file, tempfile.NamedTemporaryFile(suffix=".txt") as text_file:
                    pdf_file.write(content); pdf_file.flush()
                    extracted = subprocess.run([extractor, pdf_file.name, text_file.name], capture_output=True, text=True, check=False)
                    text = Path(text_file.name).read_text(errors="replace") if extracted.returncode == 0 else ""
                invoice = invoices[0]
                client_data = login_payload.get("client", {})
                tokens = [invoice.get("numero", ""), client_data.get("nom", ""), client_data.get("email", ""),
                          "DM DataMining", "Émis le", "Échéance", "Service", "Qté", "PU HT",
                          "Total HT", "Sous-total HT", "TVA 20 %", "Total TTC"]
                tokens = [token for token in tokens if token]
                if not all(token.lower() in text.lower() for token in tokens):
                    raise TestFailure("Le contenu PDF ne contient pas les références/montants obligatoires.")
                print("OK  FACT-09 — contenu PDF extrait et champs minimaux vérifiés; aucune base recréée")
                return 0
        status, _ = api("POST", "/api/cart", {"offreId": "hw-s", "options": []})
        if status != 200:
            raise TestFailure(f"{case} session isolée: ajout au panier impossible (HTTP {status}).")
        if case == "ORD-18":
            status, _ = api("POST", "/api/orders", {}, csrf=False)
            cart_status, cart_payload = api("GET", "/api/cart")
            if status != 403 or cart_status != 200 or not cart_payload.get("cart"):
                raise TestFailure(f"ORD-18 attendu HTTP 403 avec panier conservé; reçu HTTP {status}.")
            print("OK  ORD-18 — POST sans CSRF refusé, session jetable supprimée, aucune base recréée")
            return 0
        status, before = api("GET", "/api/orders")
        if status != 200:
            raise TestFailure(f"ORD-23 lecture seule: GET /api/orders -> HTTP {status}.")
        status, payload = api("POST", "/api/orders/quote", {})
        if status == 404:
            print(orange("NON LIVRÉ — endpoint de devis absent (/api/orders/quote -> 404)"))
        quote_data = payload.get("quote", {})
        status_after, after = api("GET", "/api/orders")
        if not (status == 200 and len(quote_data.get("items", [])) == 1
                and float(quote_data.get("total_ht", 0)) == 5
                and float(quote_data.get("tva", 0)) == 1
                and float(quote_data.get("total_ttc", 0)) == 6
                and status_after == 200
                and [o.get("id") for o in before.get("orders", [])] == [o.get("id") for o in after.get("orders", [])]):
            raise TestFailure(f"ORD-23 devis incorrect ou écriture détectée: HTTP {status}, {payload}")
        print("OK  ORD-23 — devis vérifié, aucune écriture DB, session isolée supprimée")
        return 0
    except NonImplementedFeature as error:
        print(orange(f"NON LIVRÉ {case} — {error}", sys.stderr), file=sys.stderr)
        return 3
    except (TestFailure, OSError, urllib.error.URLError, json.JSONDecodeError, KeyError) as error:
        print(red(f"ÉCHEC {case} — {error}", sys.stderr), file=sys.stderr)
        return 1
    finally:
        signal.signal(signal.SIGINT, signal.SIG_IGN)
        server.terminate()
        try:
            server.wait(timeout=3)
        except subprocess.TimeoutExpired:
            server.kill()
            server.wait(timeout=3)
        shutil.rmtree(session_dir, ignore_errors=True)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", required=True, choices=[*(f"CART-{n:02d}" for n in range(1, 15)), *(f"ORD-{n:02d}" for n in range(1, 26)), *(f"FACT-{n:02d}" for n in range(1, 19)), *(f"SGBD-{n:02d}" for n in range(1, 6))])
    parser.add_argument("--admin", default=os.getenv("CART_ADMIN_DB_USER"), metavar="UTILISATEUR", help="Compte MySQL administrateur TCP.")
    parser.add_argument("--admin-via-sudo", action="store_true", default=os.getenv("CART_ADMIN_VIA_SUDO") == "1", help="Utiliser sudo mysql via socket local.")
    args = parser.parse_args()
    mysql, php = shutil.which("mysql"), shutil.which("php")
    if not php:
        print("ERREUR — PHP CLI est requis.", file=sys.stderr)
        return 2
    try:
        config = read_database_config(php)
    except (TestFailure, json.JSONDecodeError) as error:
        print(f"ERREUR — configuration DB illisible: {error}", file=sys.stderr)
        return 2
    if args.case in {"FACT-05", "FACT-06", "FACT-07", "FACT-08"}:
        fixture_env = os.environ.copy()
        fixture_env["FACT_READONLY_CASE"] = args.case
        return subprocess.run([sys.executable, str(ROOT / "tests/browser/test_fact_shared_readonly.py")], cwd=ROOT, env=fixture_env, check=False).returncode
    if args.case == "FACT-09":
        return subprocess.run([sys.executable, str(ROOT / "tests/browser/test_fact_isolated_db_pdf.py")], cwd=ROOT, check=False).returncode
    if args.case == "ORD-17":
        return run_order_unauthenticated_without_db(php, config)
    if args.case in {"ORD-18", "ORD-23"}:
        return run_shared_readonly_session_case(php, args.case)
    if not mysql:
        print("ERREUR — mysql est requis pour ce scénario; aucun schéma n’a été créé.", file=sys.stderr)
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
    prefix = ("fact" if args.case.startswith("FACT-") else ("cart" if args.case.startswith("CART-") else ("sgbd" if args.case.startswith("SGBD-") else "ord")))
    db_name = f"dm_{prefix}_test_{suffix}"
    db_user = f"dm_{prefix}_{suffix}"
    db_pass = secrets.token_hex(24)
    sql_user = db_user.replace("'", "''")
    db_ident = f"`{db_name}`"
    db_env = os.environ.copy()
    db_env["MYSQL_PWD"] = db_pass
    db_cmd = [mysql, "--host", host, "--port", str(port), "--user", db_user, "--default-character-set=utf8mb4"]
    created_db = created_user = False
    server: subprocess.Popen | None = None
    invoice_dir: str | None = None
    notification_dir: str | None = None
    admin_token = secrets.token_hex(32)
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

    def order(opener: urllib.request.OpenerDirector, *, csrf: bool = True, invoice_type: str | None = None) -> tuple[int, dict]:
        payload = {"invoice_type": invoice_type} if invoice_type is not None else {}
        return request(opener, "POST", "/api/orders", payload, csrf=csrf)

    def scalar(query: str) -> str:
        result = sql(query)
        if result.returncode:
            raise TestFailure("Requête de vérification SQL impossible: " + result.stderr.strip())
        return result.stdout.strip()

    def verifier_conformite_sql(nom_base: str) -> None:
        """Joue les contrôles SQL du dépôt sur le schéma jetable (ORD-07).

        Le schéma est créé à partir de `config/database.sql` par le harnais : ces
        contrôles prouvent que la base sur laquelle la commande s'appuie respecte
        les invariants du projet. SQL-01 (nom de la base) est ignoré pour un schéma
        jetable, et `SAE_SQL_CONFORMITE_SOFT=1` rend l'étape non bloquante.
        """
        if not SQL_CONFORMITE.is_file():
            print(orange(f"ATTENTION ORD-07 — {SQL_CONFORMITE} absent; contrôles SQL non exécutés"))
            return
        result = sql("", stdin=SQL_CONFORMITE.read_text(encoding="utf-8"))
        if result.returncode:
            raise TestFailure(
                "Contrôles SQL impossibles sur le schéma jetable: "
                + (result.stderr.strip() or "erreur mysql")
            )
        passed, failed = parse_sql_controls(result.stdout)
        failed, ignores = split_ignored_controls(failed)
        resume = f"contrôles SQL : {len(passed)} conformes, {len(failed)} en échec"
        if ignores:
            resume += f", {len(ignores)} ignoré(s) (nom de base jetable)"
        print("    " + resume + f"; base cliente sae « {nom_base} »")
        if not failed:
            return
        for item in failed[:10]:
            print("    - " + item)
        if len(failed) > 10:
            print(f"    … {len(failed) - 10} autre(s) contrôle(s) en échec")
        if os.getenv("SAE_SQL_CONFORMITE_SOFT") == "1":
            print(orange("ATTENTION ORD-07 — contrôles SQL en échec (SAE_SQL_CONFORMITE_SOFT=1)"))
            return
        raise TestFailure(
            f"ORD-07 — {len(failed)} contrôle(s) SQL en échec sur le schéma jetable: "
            + ", ".join(item.split(" ", 1)[0] for item in failed)
        )

    def admin_request(path: str, payload: dict) -> tuple[int, dict]:
        body = json.dumps(payload).encode()
        req = urllib.request.Request(base + path, data=body, headers={
            "Accept": "application/json", "Content-Type": "application/json",
            "Authorization": "Bearer " + admin_token,
        }, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=12) as response:
                return response.status, json.loads(response.read().decode())
        except urllib.error.HTTPError as error:
            try: result = json.loads(error.read().decode())
            except json.JSONDecodeError: result = {}
            return error.code, result

    def admin_get(path: str) -> tuple[int, dict]:
        req = urllib.request.Request(base + path, headers={
            "Accept": "application/json", "Authorization": "Bearer " + admin_token,
        }, method="GET")
        try:
            with urllib.request.urlopen(req, timeout=12) as response:
                return response.status, json.loads(response.read().decode())
        except urllib.error.HTTPError as error:
            try: result = json.loads(error.read().decode())
            except json.JSONDecodeError: result = {}
            return error.code, result

    def services_par_moteur(client_id: int) -> list[dict]:
        result = sql(f"SELECT offre_id, ressource FROM services WHERE client_id={client_id} ORDER BY id")
        if result.returncode:
            raise TestFailure("Lecture des services SGBD impossible: " + result.stderr.strip())
        rows = []
        for line in result.stdout.strip().splitlines():
            if not line.strip():
                continue
            offre_id, ressource = (line.split("\t") + [""])[:2]
            try:
                data = json.loads(ressource) if ressource.strip() else {}
            except json.JSONDecodeError:
                data = {}
            rows.append({
                "offre_id": offre_id,
                "moteur": str(data.get("type") or ""),
                "nom_base": str(data.get("nom_base") or ""),
            })
        return rows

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
        notification_dir = tempfile.mkdtemp(prefix="sae-fact-notifications-")
        php_env = os.environ.copy()
        php_env.update({"DB_HOST": host, "DB_PORT": str(port), "DB_NAME": db_name, "DB_USER": db_user, "DB_PASS": db_pass, "APP_DEBUG": "0", "INVOICE_DIR": invoice_dir, "FACTURE_NOTIFICATION_DIR": notification_dir})
        if args.case in {"FACT-14", "FACT-15", "FACT-17", "SGBD-04"}:
            php_env["FACTURE_ADMIN_TOKEN"] = admin_token
        if args.case == "FACT-11":
            php_env["FACTURE_PDF_FORCE_FAILURE"] = "1"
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
        if case.startswith("FACT-"):
            number = int(case[-2:])
            login(opener_a, email_a)
            before_invoices = int(scalar("SELECT COUNT(*) FROM factures"))
            if number in {14, 15, 17}:
                if not scalar("SHOW TABLES LIKE 'avoirs'"):
                    raise TestFailure("Table avoirs absente; appliquer la migration facturation_avoirs.sql.")
            if number == 15 and scalar("SELECT COUNT(*) FROM information_schema.columns WHERE table_schema=DATABASE() AND table_name='factures' AND column_name='rappel_count'") != "1":
                raise TestFailure("La colonne factures.rappel_count est absente; appliquer la migration facturation_avoirs.sql.")
            if number == 2:
                add(opener_a); status_a, response_a = order(opener_a)
                login(opener_b, email_b); add(opener_b); status_b, response_b = order(opener_b)
                number_a = response_a.get("invoice", {}).get("numero", "")
                number_b = response_b.get("invoice", {}).get("numero", "")
                ok = (status_a == 200 and status_b == 200 and number_a != number_b
                      and bool(re.fullmatch(r"F-\d{4}-\d{4}", number_a))
                      and bool(re.fullmatch(r"F-\d{4}-\d{4}", number_b)))
            elif number == 16:
                seen_types = []
                statuses = []
                for invoice_type in ("mensuelle", "ponctuelle", "annuelle"):
                    add(opener_a)
                    type_status, type_payload = order(opener_a, invoice_type=invoice_type)
                    statuses.append(type_status)
                    seen_types.append((type_payload.get("invoice") or {}).get("type"))
                ok = statuses == [200, 200, 200] and seen_types == ["mensuelle", "ponctuelle", "annuelle"]
            else:
                add(opener_a)
                status, payload = order(opener_a)
                invoice = payload.get("invoice") or {}
                invoice_id = int(invoice.get("id") or 0)
                order_id = int((payload.get("order") or {}).get("id") or 0)
                if number == 1:
                    owner = scalar(f"SELECT CONCAT(client_id, '|', commande_id) FROM factures WHERE id={invoice_id}") if invoice_id else ""
                    expected = f"{(payload.get('order') or {}).get('client_id')}|{order_id}"
                    ok = status == 200 and invoice_id > 0 and owner == expected
                elif number == 3:
                    ht, ttc = float(invoice.get("montant_ht", 0)), float(invoice.get("montant_ttc", 0))
                    ok = status == 200 and round(ht * 1.2, 2) == ttc and round(ht, 2) == ht and round(ttc, 2) == ttc
                elif number == 4:
                    issued = date.fromisoformat(invoice.get("date_emission", "1900-01-01"))
                    due = date.fromisoformat(invoice.get("echeance", "1900-01-01"))
                    ok = status == 200 and (due - issued).days == 30
                elif number == 10:
                    path = Path(invoice.get("pdf_path") or "")
                    if not path.is_file():
                        raise TestFailure("La commande ne crée aucun PDF, même avec le fallback intégré.")
                    path.unlink()
                    pdf_request = urllib.request.Request(base + f"/api/invoices/{invoice_id}/pdf", headers={"Accept": "application/pdf"})
                    try:
                        with opener_a.open(pdf_request, timeout=15) as response:
                            content = response.read(); pdf_status = response.status
                    except urllib.error.HTTPError as error:
                        content, pdf_status = error.read(), error.code
                    refreshed = scalar(f"SELECT pdf_path FROM factures WHERE id={invoice_id}")
                    ok = pdf_status == 200 and content.startswith(b"%PDF") and bool(refreshed) and Path(refreshed).is_file()
                elif number == 11:
                    invoice_count = int(scalar("SELECT COUNT(*) FROM factures"))
                    db_invoice = scalar(f"SELECT COALESCE(pdf_path, '') FROM factures WHERE id={invoice_id}") if invoice_id else ""
                    ok = (status == 200 and invoice_id > 0 and invoice.get("statut") == "payee"
                          and invoice_count == before_invoices + 1 and not db_invoice
                          and bool(payload.get("pdf_error")))
                elif number == 12:
                    sql_result = sql(f"UPDATE factures SET pdf_path='/etc/passwd' WHERE id={invoice_id}")
                    if sql_result.returncode:
                        raise TestFailure("Impossible de placer le chemin traversant dans la facture isolée.")
                    req = urllib.request.Request(base + f"/api/invoices/{invoice_id}/pdf", headers={"Accept": "application/pdf"})
                    try:
                        with opener_a.open(req, timeout=10) as response: pdf_status, body = response.status, response.read()
                    except urllib.error.HTTPError as error: pdf_status, body = error.code, error.read()
                    ok = pdf_status == 403 and b"CREATE TABLE" not in body
                elif number == 13:
                    send_status, sent = request(opener_a, "POST", f"/api/invoices/{invoice_id}/send", {})
                    log_path = Path(notification_dir) / "factures.jsonl"
                    events = [json.loads(line) for line in log_path.read_text().splitlines()] if log_path.exists() else []
                    ok = (send_status == 201 and sent.get("notification", {}).get("status") == "recorded"
                          and sent.get("notification", {}).get("recipient") == email_a
                          and any(e.get("type") == "invoice_delivery_requested" and e.get("invoice_id") == invoice_id for e in events))
                elif number == 14:
                    sql(f"UPDATE factures SET statut='impayee' WHERE id={invoice_id}")
                    reminders = [admin_request(f"/api/admin/invoices/{invoice_id}/reminders", {}) for _ in range(3)]
                    suspended = int(scalar(f"SELECT COUNT(*) FROM services WHERE client_id=(SELECT client_id FROM factures WHERE id={invoice_id}) AND statut='suspendu'"))
                    last = reminders[-1][1] if reminders else {}
                    ok = ([code for code, _ in reminders] == [200, 200, 200] and last.get("rappel_count") == 3
                          and int(last.get("services_suspended", 0)) >= 1 and suspended >= 1)
                elif number == 15:
                    sql(f"UPDATE factures SET statut='impayee' WHERE id={invoice_id}")
                    old_pdf = Path(invoice["pdf_path"]) if invoice.get("pdf_path") else None
                    admin_status, changed = admin_request(f"/api/admin/invoices/{invoice_id}/status", {"statut":"payee"})
                    reset_path = scalar(f"SELECT COALESCE(pdf_path,'') FROM factures WHERE id={invoice_id}")
                    status_get, detail = request(opener_a, "GET", f"/api/invoices/{invoice_id}")
                    dashboard_status, dash = request(opener_a, "GET", "/api/dashboard")
                    statuses = [row.get("statut") for row in dash.get("invoices", []) if int(row.get("id", 0)) == invoice_id]
                    req = urllib.request.Request(base + f"/api/invoices/{invoice_id}/pdf", headers={"Accept":"application/pdf"})
                    try:
                        with opener_a.open(req, timeout=15) as response: pdf_status, pdf = response.status, response.read()
                    except urllib.error.HTTPError as error: pdf_status, pdf = error.code, error.read()
                    new_path = scalar(f"SELECT COALESCE(pdf_path,'') FROM factures WHERE id={invoice_id}")
                    ok = (admin_status == 200 and changed.get("invoice", {}).get("statut") == "payee"
                          and changed.get("pdf_regeneration_required") is True and reset_path == ""
                          and status_get == 200 and detail.get("invoice", {}).get("statut") == "payee"
                          and dashboard_status == 200 and statuses == ["payee"] and pdf_status == 200
                          and pdf.startswith(b"%PDF") and bool(new_path) and Path(new_path).is_file()
                          and (old_pdf is None or str(old_pdf) == new_path))
                elif number == 17:
                    credit_status, credit_payload = admin_request(f"/api/admin/invoices/{invoice_id}/credits", {"montant_ttc": 6.00, "motif":"Ajustement de test"})
                    credit = credit_payload.get("credit", {})
                    row = scalar(f"SELECT CONCAT(facture_id, '|', montant_ht, '|', montant_ttc, '|', motif) FROM avoirs WHERE id={int(credit.get('id',0))}") if credit.get("id") else ""
                    ok = (credit_status == 201 and credit.get("facture_id") == invoice_id
                          and bool(re.fullmatch(r"A-\d{4}-\d{4}", credit.get("numero", "")))
                          and row == f"{invoice_id}|5.00|6.00|Ajustement de test")
                elif number == 18:
                    ok = status == 200 and invoice.get("statut") == "payee" and "pdf_path" in invoice and bool(invoice.get("numero"))
                else:
                    raise NonImplementedFeature("contrôle non disponible sans altérer l'état réel; cas protégé contre les mutations partagées")
            if not ok:
                details = (f"status A/B={locals().get('status_a')}/{locals().get('status_b')}, "
                           f"numéros={locals().get('number_a')!r}/{locals().get('number_b')!r}, "
                           f"réponses={locals().get('response_a')}/{locals().get('response_b')}") if number == 2 else (
                           f"statut={locals().get('status')}, facture={locals().get('invoice', {})}")
                raise TestFailure(f"{case} — critère non satisfait; {details}")
            print(f"OK  {case} — backend réel vérifié sur schéma jetable; DB partagée intacte")
            outcome = 0
        elif case == "CART-01":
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
            add(opener_a, "hw-s"); add(opener_a, "hw-x")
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
        elif case == "CART-14":
            login(opener_a, email_a)
            status, payload = request(opener_a, "POST", "/api/orders", {})
            count = sql("SELECT COUNT(*) FROM commandes").stdout.strip()
            ok = status == 400 and "panier est vide" in payload.get("error", "").lower() and count == "0"
        elif case.startswith("SGBD-"):
            # Cahier des charges §4.1 / §4.3 : deux déclinaisons distinctes,
            # une base (et un compte SGBD) par unité commandée.
            number = int(case[-2:])
            login(opener_a, email_a)
            client_id = int(scalar("SELECT id FROM clients WHERE email='" + email_a + "'"))
            if number == 1:
                status, payload = request(opener_a, "GET", "/api/offers")
                offers = payload.get("offers") or []
                by_id = {str(offer.get("id")): offer for offer in offers}
                bases = sorted(str(offer.get("id")) for offer in offers if offer.get("type") == "base")
                ok = (status == 200 and bases == ["sgbd-msql", "sgbd-pgsql"] and "base" not in by_id
                      and all(float(by_id[i].get("prix_ht", 0)) == 10.0
                              and by_id[i].get("periode") == "mensuel"
                              and int(by_id[i].get("bases", 0)) >= 1
                              for i in ("sgbd-msql", "sgbd-pgsql")))
                if not ok:
                    raise TestFailure(f"SGBD-01 catalogue SGBD inattendu: HTTP {status}, offres de base={bases}")
            elif number == 2:
                add(opener_a, "sgbd-msql"); add(opener_a, "sgbd-pgsql")
                status, payload = order(opener_a)
                invoice = payload.get("invoice") or {}
                rows = services_par_moteur(client_id)
                moteurs = sorted(row["moteur"] for row in rows)
                nom_bases = [row["nom_base"] for row in rows]
                lignes = int(scalar("SELECT COUNT(*) FROM facture_lignes"))
                ok = (status == 200 and len(rows) == 2 and moteurs == ["mysql", "pgsql"]
                      and len(set(nom_bases)) == 2
                      and all(re.fullmatch(r"sae_c\d+_s\d+", nom) for nom in nom_bases)
                      and float(invoice.get("montant_ht", 0)) == 20.0 and lignes == 2)
                if not ok:
                    raise TestFailure(f"SGBD-02 services/moteurs inattendus: HTTP {status}, {rows}, facture={invoice}")
            elif number == 3:
                # Deux unités de SGBD-MSQL = deux bases distinctes (pas une par client).
                add(opener_a, "sgbd-msql"); add(opener_a, "sgbd-msql")
                status, payload = order(opener_a)
                invoice = payload.get("invoice") or {}
                rows = services_par_moteur(client_id)
                nom_bases = [row["nom_base"] for row in rows]
                ok = (status == 200 and len(rows) == 2 and {row["moteur"] for row in rows} == {"mysql"}
                      and len(set(nom_bases)) == 2
                      and all(re.fullmatch(r"sae_c\d+_s\d+", nom) for nom in nom_bases)
                      and float(invoice.get("montant_ht", 0)) == 20.0)
                if not ok:
                    raise TestFailure(f"SGBD-03 deux bases MySQL attendues: HTTP {status}, {rows}, facture={invoice}")
            elif number == 4:
                add(opener_a, "sgbd-msql"); add(opener_a, "sgbd-pgsql")
                status, _ = order(opener_a)
                admin_status, admin_payload = admin_get("/api/admin/databases")
                logical = admin_payload.get("logical_database_services") or []
                moteurs = sorted(str(item.get("sgbd")) for item in logical)
                nom_bases = {str(item.get("nom_base")) for item in logical}
                ok = (status == 200 and admin_status == 200
                      and (admin_payload.get("sgbd_provisioning") or {}) == {"mysql": True, "pgsql": True}
                      and (admin_payload.get("sgbd_offers") or []) == ["sgbd-msql", "sgbd-pgsql"]
                      and moteurs == ["mysql", "pgsql"] and len(nom_bases) == 2
                      and all(item.get("provisionnable") is True for item in logical)
                      and admin_payload.get("physical_client_databases_supported") is False
                      and (admin_payload.get("connection") or {}).get("driver") == "mysql")
                if not ok:
                    raise TestFailure(f"SGBD-04 API admin inattendue: HTTP {admin_status}, {admin_payload}")
            elif number == 5:
                # Migration d'un schéma « legacy » : ancienne offre générique `base`
                # encore référencée par un service, une ligne de commande et une
                # ligne de facture. La migration doit tout reprendre, puis rester
                # idempotente si on la rejoue.
                if not MIGRATION_SGBD.is_file():
                    raise NonImplementedFeature(f"migration absente : {MIGRATION_SGBD}")
                legacy = sql(
                    "INSERT INTO offres (id,type,nom,description,prix_ht,periode,espace_mo,courriels,bases,featured,actif) "
                    "VALUES ('base','base','Base de données','MySQL ou PostgreSQL',10.00,'mensuel',0,0,1,0,1);"
                    f"INSERT INTO services (client_id,offre_id,nom,ressource,statut,renouvellement) VALUES ({client_id},'base','Base de données sae legacy',JSON_OBJECT('type','mysql'),'actif',CURRENT_DATE);"
                    f"INSERT INTO commandes (client_id,total_ht,total_ttc,statut,reference) VALUES ({client_id},10.00,12.00,'payee','DM-LEGACY01');"
                    "INSERT INTO commande_lignes (commande_id,offre_id,qte,prix_ht) SELECT id,'base',1,10.00 FROM commandes WHERE reference='DM-LEGACY01';"
                    f"INSERT INTO factures (commande_id,client_id,numero,montant_ht,montant_ttc,type,statut,date_emission,echeance) VALUES (NULL,{client_id},'F-LEGACY01',10.00,12.00,'ponctuelle','payee',CURRENT_DATE,CURRENT_DATE);"
                    "INSERT INTO facture_lignes (facture_id,offre_id,description,qte,prix_unitaire_ht,total_ht,periode,duree_mois) SELECT id,'base','Base de données',1,10.00,10.00,'mensuel',1 FROM factures WHERE numero='F-LEGACY01';"
                )
                if legacy.returncode:
                    raise TestFailure("Préparation du schéma legacy impossible: " + legacy.stderr.strip())
                migration = MIGRATION_SGBD.read_text(encoding="utf-8")
                first = sql("", stdin=migration)
                if first.returncode:
                    raise TestFailure("Première application de la migration impossible: " + first.stderr.strip())
                etat_apres = {
                    "base": int(scalar("SELECT COUNT(*) FROM offres WHERE id='base'")),
                    "offres_sgbd": int(scalar("SELECT COUNT(*) FROM offres WHERE id IN ('sgbd-msql','sgbd-pgsql') AND type='base' AND actif=1")),
                    "services": scalar("SELECT GROUP_CONCAT(offre_id ORDER BY offre_id) FROM services"),
                    "commande_lignes": scalar("SELECT GROUP_CONCAT(offre_id ORDER BY offre_id) FROM commande_lignes"),
                    "facture_lignes": scalar("SELECT GROUP_CONCAT(offre_id ORDER BY offre_id) FROM facture_lignes"),
                }
                second = sql("", stdin=migration)
                etat_rejoue = {
                    "base": int(scalar("SELECT COUNT(*) FROM offres WHERE id='base'")),
                    "offres_sgbd": int(scalar("SELECT COUNT(*) FROM offres WHERE id IN ('sgbd-msql','sgbd-pgsql') AND type='base' AND actif=1")),
                }
                ok = (etat_apres["base"] == 0 and etat_apres["offres_sgbd"] == 2
                      and etat_apres["services"] == "sgbd-msql"
                      and etat_apres["commande_lignes"] == "sgbd-msql"
                      and etat_apres["facture_lignes"] == "sgbd-msql"
                      and second.returncode == 0
                      and etat_rejoue == {"base": 0, "offres_sgbd": 2})
                if not ok:
                    raise TestFailure(
                        "SGBD-05 migration legacy inattendue: "
                        f"après={etat_apres}, rejeu code {second.returncode}/{second.stderr.strip()}, rejoué={etat_rejoue}"
                    )
            else:
                raise TestFailure(f"Cas SGBD inconnu: {case}")
        elif case.startswith("ORD-"):
            number = int(case[-2:])
            login(opener_a, email_a)
            before_orders = int(scalar("SELECT COUNT(*) FROM commandes"))
            before_services = int(scalar("SELECT COUNT(*) FROM services"))
            before_invoices = int(scalar("SELECT COUNT(*) FROM factures"))
            before_domains = int(scalar("SELECT COUNT(*) FROM domaines"))
            offer = {1:"hw-s",2:"hw-s",3:"hw-s",4:"hw-s",5:"hw-s",6:"sd-s",7:"sgbd-msql",8:"domaine",9:"mail-lot",10:"hw-s",11:"hw-s",12:"hw-s",13:"hw-s",20:"hw-s",21:"hw-s",22:"domaine",25:"hw-s"}.get(number)
            if number in (17,):
                status, payload = order(opener_a)
                ok = status == 401
            elif number == 18:
                login(opener_a, email_a); add(opener_a)
                status, payload = order(opener_a, csrf=False)
                ok = status == 403 and cart(opener_a) != {}
            elif number == 14:
                login(opener_a, email_a); add(opener_a); order(opener_a)
                login(opener_b, email_b); status, payload = request(opener_b, "GET", "/api/orders")
                client_b_id = scalar("SELECT id FROM clients WHERE email='" + email_b + "'")
                ok = status == 200 and all(int(row["client_id"]) == int(client_b_id) for row in payload.get("orders", []))
            elif number == 16:
                login(opener_a, email_a); add(opener_a); status, created = order(opener_a)
                order_id = created.get("order", {}).get("id")
                login(opener_b, email_b); status, payload = request(opener_b, "GET", f"/api/orders/{order_id}")
                ok = status == 404 and "order" not in payload
            elif number == 15:
                login(opener_a, email_a); add(opener_a); status, created = order(opener_a)
                order_id = created.get("order", {}).get("id")
                status, detail = request(opener_a, "GET", f"/api/orders/{order_id}")
                ok = status == 200 and detail.get("order", {}).get("id") == order_id
            elif number in (19, 23, 24):
                if number == 19:
                    add(opener_a); status, payload = order(opener_a)
                    ok = (status == 200 and "simul" in payload.get("message", "").lower()
                          and bool(payload.get("services")) and all(s.get("statut") == "actif" for s in payload["services"])
                          and payload.get("invoice", {}).get("statut") == "payee")
                elif number == 23:
                    login(opener_a, email_a); add(opener_a)
                    status, payload = request(opener_a, "POST", "/api/orders/quote", {})
                    quote_data = payload.get("quote", {})
                    ok = (status == 200 and len(quote_data.get("items", [])) == 1
                          and float(quote_data.get("total_ht", 0)) == 5
                          and float(quote_data.get("tva", 0)) == 1
                          and float(quote_data.get("total_ttc", 0)) == 6
                          and cart(opener_a) != {}
                          and int(scalar("SELECT COUNT(*) FROM commandes")) == before_orders)
                else:
                    login(opener_a, email_a); add(opener_a); status, payload = order(opener_a)
                    template = ROOT / "projet/back/app/Views/pages/checkout.php"
                    script = ROOT / "projet/front/assets/js/pages/checkout.js"
                    markup = template.read_text(encoding="utf-8") if template.exists() else ""
                    ui = script.read_text(encoding="utf-8") if script.exists() else ""
                    order_data = payload.get("order", {})
                    invoice_data = payload.get("invoice", {})
                    ok = (status == 200 and bool(order_data.get("reference"))
                          and bool(invoice_data.get("numero")) and bool(payload.get("services"))
                          and all(token in markup + ui for token in ("confirmation", "reference", "total_ttc", "invoice", "services")))
            elif number in (13,20):
                # Fail injection: a temporary trigger makes provisioning fail, without touching shared data.
                login(opener_a, email_a); add(opener_a)
                trigger = sql("CREATE TRIGGER fail_service_insert BEFORE INSERT ON services FOR EACH ROW SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='isolated provisioning failure'")
                if trigger.returncode:
                    raise TestFailure("Impossible d'installer le déclencheur d'échec isolé: " + trigger.stderr.strip())
                status, payload = order(opener_a)
                after_cart = cart(opener_a)
                after_orders = int(scalar("SELECT COUNT(*) FROM commandes"))
                after_services = int(scalar("SELECT COUNT(*) FROM services"))
                after_invoices = int(scalar("SELECT COUNT(*) FROM factures"))
                after_domains = int(scalar("SELECT COUNT(*) FROM domaines"))
                ok = (status >= 400 and after_cart != {} and after_orders == before_orders
                      and after_services == before_services and after_invoices == before_invoices
                      and after_domains == before_domains)
            else:
                if offer is None: raise TestFailure(f"{case}: scénario sans procédure automatisable")
                add(opener_a, offer, {"extension":"fr"} if offer == "domaine" else ({"lot":2000} if offer == "mail-lot" else None))
                if number in (4,): add(opener_a)
                if number == 10:
                    add(opener_a,"sgbd-msql"); add(opener_a,"domaine",{"extension":"fr"}); add(opener_a,"sd-s")
                status, payload = order(opener_a)
                result_order = payload.get("order", {})
                services = payload.get("services", [])
                invoice = payload.get("invoice", {})
                if number == 11:
                    second_status, _ = order(opener_a)
                    ok = status == 200 and second_status == 400 and int(scalar("SELECT COUNT(*) FROM commandes")) == before_orders + 1
                elif number == 12:
                    ok = status == 200 and cart(opener_a) == {}
                elif number == 21:
                    ok = status == 200 and bool(re.fullmatch(r"DM-[A-F0-9]{8}", result_order.get("reference", ""))) and int(scalar("SELECT COUNT(DISTINCT reference) FROM commandes")) == int(scalar("SELECT COUNT(*) FROM commandes"))
                elif number == 22:
                    today = date.today()
                    try:
                        next_year = today.replace(year=today.year + 1)
                    except ValueError:
                        next_year = today.replace(year=today.year + 1, day=28)
                    ok = status == 200 and len(services) == 1 and services[0].get("renouvellement") == next_year.isoformat()
                elif number == 3:
                    ok = status == 200 and float(result_order.get("total_ht", 0)) == 5 and float(result_order.get("total_ttc", 0)) == 6 and float(invoice.get("montant_ttc", 0)) == 6
                elif number == 4:
                    ok = status == 200 and float(result_order.get("total_ht", 0)) == 10 and float(result_order.get("total_ttc", 0)) == 12 and len(services) == 2
                elif number == 2:
                    db_status = scalar("SELECT statut FROM commandes WHERE id=" + str(int(result_order.get("id", 0)))) if result_order.get("id") else ""
                    invoice_status = scalar("SELECT statut FROM factures WHERE commande_id=" + str(int(result_order.get("id", 0)))) if result_order.get("id") else ""
                    ok = status == 200 and result_order.get("statut") == "provisionnee" and invoice.get("statut") == "payee" and db_status == "provisionnee" and invoice_status == "payee" and all(s.get("statut") == "actif" for s in services)
                elif number == 5:
                    r = services[0].get("ressource", {})
                    if isinstance(r,str): r=json.loads(r)
                    ok = status == 200 and services[0].get("statut") == "actif" and int(r.get("espace_mo",0)) == 10 and int(r.get("courriels",0)) == 3
                elif number == 6:
                    r=services[0].get("ressource",{}); r=json.loads(r) if isinstance(r,str) else r
                    ok=status==200 and int(r.get("cpus",0))==2 and int(r.get("ram_go",0))==8 and int(r.get("stockage_go",0))==100 and r.get("root") is True
                elif number == 7:
                    r=services[0].get("ressource",{}); r=json.loads(r) if isinstance(r,str) else r
                    ok=status==200 and services[0].get("statut")=="actif" and bool(r.get("nom_base"))
                    if ok:
                        verifier_conformite_sql(str(r.get("nom_base")))
                elif number == 8:
                    r=services[0].get("ressource",{}); r=json.loads(r) if isinstance(r,str) else r
                    domain=scalar("SELECT CONCAT(nom,'|',extension,'|',statut,'|',renouvellement) FROM domaines WHERE client_id=(SELECT id FROM clients WHERE email='"+email_a+"')")
                    today=date.today()
                    try:
                        next_year=today.replace(year=today.year+1)
                    except ValueError:
                        next_year=today.replace(year=today.year+1,day=28)
                    parts=domain.split("|")
                    ok=status==200 and r.get("extension")=="fr" and len(parts)==4 and parts[1]=="fr" and parts[2]=="enregistre" and parts[3]==next_year.isoformat() and r.get("nom")==parts[0] and services[0].get("renouvellement")==parts[3]
                elif number == 9:
                    r=services[0].get("ressource",{}); r=json.loads(r) if isinstance(r,str) else r
                    ok=status==200 and int(r.get("lot",0))==2000
                elif number == 10:
                    ok=status==200 and len(services)==4
                elif number == 1:
                    db_status=scalar("SELECT statut FROM commandes WHERE id="+str(int(result_order.get("id",0)))) if result_order.get("id") else ""
                    ok=status==200 and db_status=="provisionnee" and cart(opener_a)=={} and int(scalar("SELECT COUNT(*) FROM commandes"))==before_orders+1
                elif number == 25:
                    visible=scalar("SELECT COUNT(*) FROM services WHERE client_id=(SELECT id FROM clients WHERE email='"+email_a+"') AND statut='actif'")
                    ok=status==200 and int(visible)>0 and all(s.get("statut")=="actif" for s in services)
                else:
                    ok=False
            if not ok and number == 23 and locals().get("status") == 404:
                print(orange("NON LIVRÉ — endpoint de devis absent (/api/orders/quote -> 404)"))
            if not ok and number == 24:
                print(orange("NON LIVRÉ — écran de confirmation absent ou incomplet"))
            if not ok:
                raise TestFailure(f"{case} attendu selon matrice, reçu HTTP {locals().get('status')}, réponse={locals().get('payload')}")
        else:  # CART-14
            raise TestFailure(f"Cas inconnu: {case}")

        if not ok:
            raise TestFailure(f"{case} échoué — statut/réponse inattendus; aucune mutation hors de la base jetable.")
        print(f"OK  {case} — contrôle exécuté dans un schéma et une session isolés")
        outcome = 0
    except KeyboardInterrupt:
        outcome = 130
        print(f"INTERRUPTION {args.case} — arrêt demandé; nettoyage des ressources temporaires.", file=sys.stderr)
    except NonImplementedFeature as error:
        outcome = 3
        print(orange(f"NON LIVRÉ {args.case} — {error}", sys.stderr), file=sys.stderr)
    except (TestFailure, OSError, subprocess.SubprocessError, urllib.error.URLError, json.JSONDecodeError, IndexError, KeyError, TypeError, ValueError) as error:
        print(red(f"ÉCHEC {args.case} — {error}", sys.stderr), file=sys.stderr)
    finally:
        # Once teardown starts, ignore Ctrl-C so disposable DB/user cleanup can finish.
        signal.signal(signal.SIGINT, signal.SIG_IGN)
        if server is not None:
            server.terminate()
            try:
                server.wait(timeout=3)
            except subprocess.TimeoutExpired:
                server.kill(); server.wait(timeout=3)
        if invoice_dir:
            shutil.rmtree(invoice_dir, ignore_errors=True)
        if notification_dir:
            shutil.rmtree(notification_dir, ignore_errors=True)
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
