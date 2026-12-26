#!/usr/bin/env python3
"""Isolated REG lifecycle checks: real browser/API/DB, cleanup proof, and migration.

Only creates uniquely named dm_reg_* schemas and SQL users, then removes them in
finally. Never points application traffic at the configured/shared DB.
"""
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
import threading
import time
import urllib.error
import urllib.request
import uuid
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

from headed_display import DisplayUnavailable, ensure_display
from test_card_isolated_db.terminal import orange, red

ROOT = Path(__file__).resolve().parents[2]
FRONT = ROOT / "projet/front"
BACK = ROOT / "projet/back"
SCHEMA = BACK / "config/database.sql"
PASSWORD_HASH = "$2y$12$FqcrgGpxQd/mMeL2RyjyBOTse7z5K3mgxsg7znwSvBiq29WqL2xNy"


class CheckFailure(RuntimeError):
    pass


class BlockedPrerequisite(RuntimeError):
    pass


def php_db_config(php: str) -> dict[str, str]:
    code = 'require $argv[1]; echo json_encode(["host"=>DB_HOST,"port"=>DB_PORT]);'
    result = subprocess.run([php, "-r", code, str(BACK / "config/config.php")], capture_output=True, text=True)
    if result.returncode:
        raise CheckFailure("Lecture de la configuration DB PHP impossible: " + result.stderr.strip())
    return {k: str(v) for k, v in json.loads(result.stdout).items()}


def free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def wait_port(port: int, process: subprocess.Popen, label: str) -> None:
    deadline = time.monotonic() + 12
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise CheckFailure(f"{label} s'est arrêté au démarrage (code {process.returncode}).")
        try:
            with socket.create_connection(("127.0.0.1", port), timeout=.2):
                return
        except OSError:
            time.sleep(.1)
    raise CheckFailure(f"{label} indisponible après 12 secondes.")


class AppProxy(SimpleHTTPRequestHandler):
    """Serve real static front files and proxy /api to the isolated PHP server."""
    api_origin = ""
    api_trace: list[tuple[str, str, int, str]] = []

    def __init__(self, *args, directory=None, **kwargs):
        super().__init__(*args, directory=str(FRONT), **kwargs)

    def log_message(self, *_args):
        pass

    def _proxy(self):
        target = self.api_origin + self.path
        body = None
        length = int(self.headers.get("Content-Length", "0"))
        if length:
            body = self.rfile.read(length)
        headers = {k: v for k, v in self.headers.items()
                   if k.lower() in {"accept", "content-type", "cookie", "x-csrf-token", "authorization"}}
        request = urllib.request.Request(target, data=body, headers=headers, method=self.command)
        try:
            response = urllib.request.urlopen(request, timeout=20)
            status, payload, response_headers = response.status, response.read(), response.headers
        except urllib.error.HTTPError as error:
            status, payload, response_headers = error.code, error.read(), error.headers
        except (OSError, urllib.error.URLError) as error:
            status, payload, response_headers = 502, json.dumps({"error": str(error)}).encode(), {}
        self.send_response(status)
        for key, value in response_headers.items():
            if key.lower() in {"content-type", "set-cookie", "cache-control", "x-content-type-options"}:
                self.send_header(key, value)
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        if urlsplit(self.path).path.startswith("/api/"):
            AppProxy.api_trace.append((self.command, self.path, status, payload[:400].decode("utf-8", errors="replace")))
        try:
            self.wfile.write(payload)
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            # Browser navigation can cancel in-flight fetches; this is not an API
            # failure and should not dump a handler traceback over the test result.
            return

    def do_GET(self):
        path = urlsplit(self.path).path
        if path.startswith("/api/"):
            return self._proxy()
        if (FRONT / path.lstrip("/")).is_file():
            return SimpleHTTPRequestHandler.do_GET(self)
        # Les pages ne sont pas des fichiers statiques : elles sont rendues par le front
        # controller PHP (`PageController` → back/app/Views). Ancien comportement : réécriture
        # vers `/index.html`, absent de projet/front, donc 404 et attente de sélecteur vaine.
        return self._proxy()

    do_POST = _proxy
    do_PUT = _proxy
    do_DELETE = _proxy


def prepare_admin(args, config, mysql):
    if args.admin_via_sudo:
        sudo = shutil.which("sudo")
        if not sudo:
            raise CheckFailure("sudo non disponible; aucun schéma créé.")
        return [sudo, mysql, "--user", "root", "--default-character-set=utf8mb4"], os.environ.copy()
    user = args.admin or os.getenv("CART_ADMIN_DB_USER") or input("Compte MySQL administrateur TCP : ").strip()
    password = os.getenv("CART_ADMIN_DB_PASS")
    if password is None:
        password = getpass.getpass("Mot de passe administrateur MySQL (saisie masquée) : ")
    if not user or not password:
        raise CheckFailure("Identifiants MySQL administrateur manquants.")
    env = os.environ.copy(); env["MYSQL_PWD"] = password
    return [mysql, "--host", os.getenv("DB_HOST", config["host"]), "--port", os.getenv("DB_PORT", config["port"]), "--user", user, "--default-character-set=utf8mb4"], env


class DisposableDB:
    def __init__(self, admin_cmd, admin_env, mysql, host, port, prefix="reg"):
        suffix = uuid.uuid4().hex[:12]
        self.name = f"dm_{prefix}_test_{suffix}"
        self.user = f"dm_{prefix}_{suffix}"
        self.password = secrets.token_urlsafe(24)
        self.host, self.port = host, port
        self.admin_cmd, self.admin_env, self.mysql = admin_cmd, admin_env, mysql
        self.created_db = self.created_user = False
        self.env = os.environ.copy(); self.env["MYSQL_PWD"] = self.password
        self.client = [mysql, "--host", host, "--port", str(port), "--user", self.user, "--default-character-set=utf8mb4"]

    def admin(self, query: str):
        return subprocess.run(self.admin_cmd + ["--batch"], input=query, capture_output=True, text=True, env=self.admin_env)

    def sql(self, query: str = "", stdin: str | None = None) -> str:
        cmd = self.client + ["--database", self.name]
        if stdin is None:
            cmd += ["--batch", "--skip-column-names", "--execute", query]
        else:
            cmd += ["--batch", "--skip-column-names"]
        result = subprocess.run(cmd, input=stdin, capture_output=True, text=True, env=self.env)
        if result.returncode:
            raise CheckFailure("SQL test isolé échoué: " + result.stderr.strip())
        return result.stdout.strip()

    def create(self, legacy=False):
        result = self.admin(f"CREATE DATABASE `{self.name}` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;")
        if result.returncode:
            raise CheckFailure("Création du schéma jetable impossible: " + result.stderr.strip())
        self.created_db = True
        result = self.admin(f"CREATE USER '{self.user}'@'127.0.0.1' IDENTIFIED BY '{self.password}'; GRANT ALL PRIVILEGES ON `{self.name}`.* TO '{self.user}'@'127.0.0.1';")
        if result.returncode:
            raise CheckFailure("Création du compte SQL jetable impossible: " + result.stderr.strip())
        self.created_user = True
        schema = SCHEMA.read_text(encoding="utf-8")
        schema = re.sub(r"(?im)^CREATE DATABASE IF NOT EXISTS `datamining`[^;]*;\s*", "", schema)
        schema = re.sub(r"(?im)^USE `datamining`\s*;[^\n]*\n", "", schema)
        if legacy:
            schema = re.sub(r"\s*`rappel_count` INT NOT NULL DEFAULT 0,?\s*\n", "\n", schema)
            schema = re.sub(r"(?ims)-- Credit notes issued against invoices\.\s*CREATE TABLE IF NOT EXISTS `avoirs` .*?\n\) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;\s*", "", schema)
            # Force an older, but valid, invoice-type enum; migration expands it.
            schema = schema.replace("ENUM('mensuelle','ponctuelle','annuelle')", "ENUM('mensuelle','ponctuelle')")
        self.sql(stdin=schema)

    def close(self):
        errors = []
        if self.created_db:
            result = self.admin(f"DROP DATABASE IF EXISTS `{self.name}`;")
            if result.returncode: errors.append(result.stderr.strip())
        if self.created_user:
            result = self.admin(f"DROP USER IF EXISTS '{self.user}'@'127.0.0.1';")
            if result.returncode: errors.append(result.stderr.strip())
        if errors: raise CheckFailure("Nettoyage MySQL incomplet: " + " | ".join(errors))


def create_identity(db: DisposableDB, email: str, name: str):
    db.sql("INSERT INTO clients(nom,email,mot_de_passe,telephone) VALUES "
           f"('{name}','{email}','{PASSWORD_HASH}','0600000000')")
    return int(db.sql(f"SELECT id FROM clients WHERE email='{email}'"))


def run_reg01_and_17(db: DisposableDB, headless: bool = True, slow_mo: int = 0) -> None:
    suffix = db.name.rsplit("_", 1)[1]
    email = f"reg-{suffix}@example.invalid"
    client_id = create_identity(db, email, "REG disposable journey")
    sentinel_email = f"reg-sentinel-{suffix}@example.invalid"
    sentinel_id = create_identity(db, sentinel_email, "REG cleanup sentinel")
    baseline = {table: int(db.sql(f"SELECT COUNT(*) FROM {table}")) for table in ("clients", "commandes", "services", "factures")}
    invoice_dir = tempfile.mkdtemp(prefix="sae-reg-invoices-")
    session_dir = tempfile.mkdtemp(prefix="sae-reg-sessions-")
    notify_dir = tempfile.mkdtemp(prefix="sae-reg-notifications-")
    php, = [shutil.which("php") or ""]
    if not php: raise CheckFailure("PHP CLI requis.")
    api_port, web_port = free_port(), free_port()
    php_env = os.environ.copy()
    php_env.update({"DB_HOST": db.host, "DB_PORT": db.port, "DB_NAME": db.name, "DB_USER": db.user,
                    "DB_PASS": db.password, "APP_DEBUG": "0", "INVOICE_DIR": invoice_dir,
                    "FACTURE_NOTIFICATION_DIR": notify_dir, "APP_KEY": secrets.token_hex(32),
                    "RATE_LIMIT_DIR": str(Path(session_dir) / "rate-limits")})
    php_process = web_process = None
    php_error_log = Path(session_dir) / "php-error.log"
    generated_pdfs: list[Path] = []
    try:
        php_process = subprocess.Popen([php, "-d", f"session.save_path={session_dir}", "-d", f"error_log={php_error_log}", "-d", "log_errors=1", "-S", f"127.0.0.1:{api_port}", "-t", str(BACK / "public"), str(BACK / "public/index.php")],
                                      cwd=BACK, env=php_env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        wait_port(api_port, php_process, "API PHP")
        AppProxy.api_origin = f"http://127.0.0.1:{api_port}"
        AppProxy.api_trace = []
        handler = lambda *a, **kw: AppProxy(*a, **kw, directory=str(FRONT))
        web_process = ThreadingHTTPServer(("127.0.0.1", web_port), handler)
        threading.Thread(target=web_process.serve_forever, daemon=True).start()
        try:
            from playwright.sync_api import sync_playwright
        except ImportError as error:
            raise BlockedPrerequisite("Playwright requis : pip install playwright && python -m playwright install chromium") from error
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=headless, slow_mo=slow_mo)
            context = browser.new_context()
            page = context.new_page()
            page.goto(f"http://127.0.0.1:{web_port}/espace-client", wait_until="domcontentloaded")
            page.locator("#email").fill(email)
            page.locator("#password").fill("sae2026")
            page.locator('#login-form button[type="submit"]').click()
            page.wait_for_url("**/espace-client/tableau-de-bord", timeout=12000)
            page.goto(f"http://127.0.0.1:{web_port}/espace-client/commande", wait_until="domcontentloaded")
            page.wait_for_function("document.querySelectorAll('#offer-select option').length > 0", timeout=10000)
            page.locator("#offer-select").select_option("hw-s")
            try:
                with page.expect_response(
                    lambda response: urlsplit(response.url).path.rstrip("/") == "/api/cart"
                    and response.request.method == "POST",
                    timeout=12000,
                ) as add_response_info:
                    page.locator("#add-offer").click()
                add_response = add_response_info.value
            except Exception as error:
                raise CheckFailure(
                    "Aucune réponse à POST /api/cart après le clic; "
                    f"alert UI={page.locator('#checkout-alert').inner_text()}; "
                    f"trace API={AppProxy.api_trace[-12:]}"
                ) from error
            if not add_response.ok:
                raise CheckFailure(
                    f"Ajout panier API HTTP {add_response.status}: {add_response.text()}; "
                    f"alert UI={page.locator('#checkout-alert').inner_text()}; "
                    f"trace API={AppProxy.api_trace[-12:]}"
                )
            try:
                added_payload = add_response.json()
            except Exception as error:
                raise CheckFailure(f"Réponse POST /api/cart non JSON: {add_response.text()}") from error
            if not isinstance(added_payload.get("cart"), dict) or not any(
                item.get("offre_id") == "hw-s" for item in added_payload["cart"].values()
                if isinstance(item, dict)
            ):
                raise CheckFailure(f"Réponse POST /api/cart sans HW-S: {added_payload}")
            try:
                page.locator("#cart-items").get_by_text("hw-s", exact=False).wait_for(timeout=8000)
            except Exception as error:
                raise CheckFailure(
                    "API POST /cart a répondu avec succès mais l’article n’apparaît pas; "
                    f"cart UI={page.locator('#cart-items').inner_text()}; trace={AppProxy.api_trace[-8:]}"
                ) from error
            page.locator("#make-quote").click()
            page.locator("#quote-panel").wait_for(state="visible")
            quote = page.locator("#quote-details").inner_text()
            if not all(s in quote for s in ("5,00", "1,00", "6,00")):
                raise CheckFailure("Devis UI ne correspond pas à l’offre HW-S: " + quote)
            try:
                with page.expect_response(
                    lambda response: urlsplit(response.url).path.rstrip("/") == "/api/orders"
                    and response.request.method == "POST",
                    timeout=20000,
                ) as order_response_info:
                    page.locator("#place-order").click()
                order_response = order_response_info.value
            except Exception as error:
                php_log = php_error_log.read_text(encoding="utf-8", errors="replace") if php_error_log.exists() else ""
                raise CheckFailure(
                    "Aucune réponse à POST /api/orders; "
                    f"alert UI={page.locator('#checkout-alert').inner_text()}; "
                    f"trace API={AppProxy.api_trace[-15:]}; logs PHP={php_log[-3000:]}"
                ) from error
            if not order_response.ok:
                php_log = php_error_log.read_text(encoding="utf-8", errors="replace") if php_error_log.exists() else ""
                raise CheckFailure(
                    f"POST /api/orders a répondu HTTP {order_response.status}: {order_response.text()}; "
                    f"alert UI={page.locator('#checkout-alert').inner_text()}; "
                    f"trace API={AppProxy.api_trace[-15:]}; logs PHP={php_log[-3000:]}"
                )
            try:
                order_payload = order_response.json()
            except Exception as error:
                raise CheckFailure(f"Réponse POST /api/orders non JSON: {order_response.text()}") from error
            if not isinstance(order_payload.get("order"), dict) or not isinstance(order_payload.get("invoice"), dict):
                raise CheckFailure(f"Réponse POST /api/orders sans commande/facture: {order_payload}")
            try:
                page.locator("#confirmation").wait_for(state="visible", timeout=15000)
            except Exception as error:
                raise CheckFailure(
                    "API commande réussie mais la confirmation n’est pas rendue; "
                    f"payload={order_payload}; alert UI={page.locator('#checkout-alert').inner_text()}; "
                    f"PHP logs={(php_error_log.read_text(encoding='utf-8', errors='replace') if php_error_log.exists() else '')[-3000:]}"
                ) from error
            summary = page.locator("#confirmation-details").inner_text()
            if "provisionnée" not in summary.lower() and "provisionnee" not in summary.lower():
                raise CheckFailure("Confirmation UI sans statut provisionné: " + summary)
            order_count = int(db.sql(f"SELECT COUNT(*) FROM commandes WHERE client_id={client_id}"))
            services = int(db.sql(f"SELECT COUNT(*) FROM services WHERE client_id={client_id}"))
            invoices = int(db.sql(f"SELECT COUNT(*) FROM factures WHERE client_id={client_id}"))
            if (order_count, services, invoices) != (1, 1, 1):
                raise CheckFailure(f"Résultat DB inattendu: commandes/services/factures={order_count}/{services}/{invoices}")
            order_row = db.sql(f"SELECT id,total_ht,total_ttc,statut,reference FROM commandes WHERE client_id={client_id}").split("\t")
            line_row = db.sql(f"SELECT offre_id,qte,prix_ht FROM commande_lignes WHERE commande_id={int(order_row[0])}").split("\t")
            service_row = db.sql(f"SELECT offre_id,statut FROM services WHERE client_id={client_id}").split("\t")
            invoice_row = db.sql(f"SELECT id,numero,montant_ht,montant_ttc,statut,pdf_path,commande_id FROM factures WHERE client_id={client_id}").split("\t")
            invoice_id, invoice_number = int(invoice_row[0]), invoice_row[1]
            if (float(order_row[1]), float(order_row[2])) != (5.0, 6.0) or order_row[3] != "provisionnee":
                raise CheckFailure(f"Commande DB incorrecte: {order_row}")
            if order_row[4] not in summary:
                raise CheckFailure("La référence de commande DB n’apparaît pas dans la confirmation UI.")
            if line_row[:2] != ["hw-s", "1"] or float(line_row[2]) != 5.0:
                raise CheckFailure(f"Ligne de commande DB incorrecte: {line_row}")
            if service_row != ["hw-s", "actif"]:
                raise CheckFailure(f"Service DB incorrect: {service_row}")
            if (invoice_number not in summary or invoice_row[4] != "payee"
                    or float(invoice_row[2]) != 5.0 or float(invoice_row[3]) != 6.0
                    or int(invoice_row[6]) != int(order_row[0])):
                raise CheckFailure("Facture DB et confirmation UI incohérentes.")
            pdf_path = Path(invoice_row[5])
            if not pdf_path.is_file():
                raise CheckFailure("Le PDF de facture n’existe pas dans le répertoire jetable.")
            generated_pdfs.append(pdf_path)

            # Complete the user-visible journey in the real client dashboard.
            page.goto(f"http://127.0.0.1:{web_port}/espace-client/tableau-de-bord", wait_until="domcontentloaded")
            page.get_by_text(email, exact=True).wait_for(timeout=12000)
            page.locator('[data-tab="services"]').click()
            service_row_ui = page.locator("#all-services-body tr").filter(has_text="HW-S")
            service_row_ui.wait_for(timeout=12000)
            if "actif" not in service_row_ui.inner_text().lower():
                raise CheckFailure("Le tableau de bord n’affiche pas le service actif créé.")
            page.locator('[data-tab="invoices"]').click()
            invoice_row_ui = page.locator("#invoices-body tr").filter(has_text=invoice_number)
            invoice_row_ui.wait_for(timeout=12000)
            pdf_link = invoice_row_ui.get_by_role("link", name="PDF")
            if not pdf_link.count() or not pdf_link.get_attribute("href", timeout=3000).endswith(f"/invoices/{invoice_id}/pdf"):
                raise CheckFailure("Le dashboard n’expose pas le PDF de la facture créée.")
            # The browser session remains authenticated; fetch the linked protected PDF endpoint.
            pdf_b64 = page.evaluate("""async id => { const r=await fetch('/api/invoices/'+id+'/pdf');
                if (!r.ok) throw new Error('PDF HTTP '+r.status); const b=new Uint8Array(await r.arrayBuffer());
                let s=''; for (const x of b) s+=String.fromCharCode(x); return btoa(s); }""", invoice_id)
            import base64
            pdf_bytes = base64.b64decode(pdf_b64)
            if not pdf_bytes.startswith(b"%PDF"):
                raise CheckFailure("Téléchargement PDF depuis l’API invalide.")
            browser.close()
        print("OK REG-01 — parcours Playwright réel front → API PHP → schéma MySQL jetable; dashboard Services/Factures et PDF propriétaire vérifiés.")

        # REG-17: remove only campaign-owned data and prove the baseline sentinel survives.
        for path in generated_pdfs:
            path.unlink(missing_ok=True)
        db.sql(f"DELETE FROM clients WHERE id={client_id}")
        after = {table: int(db.sql(f"SELECT COUNT(*) FROM {table}")) for table in ("clients", "commandes", "services", "factures")}
        expected = {"clients": baseline["clients"] - 1, "commandes": baseline["commandes"],
                    "services": baseline["services"], "factures": baseline["factures"]}
        if after != expected:
            raise CheckFailure(f"REG-17 nettoyage incorrect; avant={baseline}, après={after}, attendu={expected}")
        if int(db.sql(f"SELECT COUNT(*) FROM clients WHERE id={sentinel_id} AND email='{sentinel_email}'")) != 1:
            raise CheckFailure("REG-17 a altéré/supprimé la donnée sentinelle hors campagne.")
        for table in ("commandes", "services", "factures"):
            if int(db.sql(f"SELECT COUNT(*) FROM {table} WHERE client_id={client_id}")) != 0:
                raise CheckFailure(f"REG-17 laisse des données de campagne dans {table}.")
        print("OK REG-17 — nettoyage limité au client de campagne; données liées absentes et sentinelle préservée.")
    finally:
        if web_process:
            web_process.shutdown(); web_process.server_close()
        if php_process:
            php_process.terminate()
            try: php_process.wait(timeout=3)
            except subprocess.TimeoutExpired: php_process.kill(); php_process.wait(timeout=3)
        for folder in (invoice_dir, session_dir, notify_dir):
            shutil.rmtree(folder, ignore_errors=True)


def run_reg18(db: DisposableDB) -> None:
    suffix = db.name.rsplit("_", 1)[1]
    email = f"migration-{suffix}@example.invalid"
    client_id = create_identity(db, email, "REG migration sentinel")
    db.sql(f"INSERT INTO commandes(client_id,total_ht,total_ttc,statut,reference) VALUES ({client_id},5,6,'payee','REG-{suffix}')")
    command_id = int(db.sql(f"SELECT id FROM commandes WHERE reference='REG-{suffix}'"))
    db.sql(f"INSERT INTO factures(commande_id,client_id,numero,montant_ht,montant_ttc,type,statut,date_emission,echeance) VALUES ({command_id},{client_id},'MIG-{suffix}',5,6,'mensuelle','payee',CURRENT_DATE,DATE_ADD(CURRENT_DATE,INTERVAL 30 DAY))")
    before = {
        "clients": int(db.sql(f"SELECT COUNT(*) FROM clients WHERE id={client_id}")),
        "orders": db.sql(f"SELECT id,client_id,total_ht,total_ttc,statut,reference FROM commandes WHERE id={command_id}"),
        "invoice": db.sql(f"SELECT client_id,numero,montant_ht,montant_ttc,type,statut FROM factures WHERE numero='MIG-{suffix}'"),
    }
    migrations = sorted((BACK / "migrations").glob("*.sql"))
    for migration in migrations:
        db.sql(stdin=migration.read_text(encoding="utf-8"))
    if not db.sql("SHOW COLUMNS FROM factures LIKE 'rappel_count'"):
        raise CheckFailure("REG-18 migration: colonne rappel_count absente.")
    if not db.sql("SHOW TABLES LIKE 'avoirs'"):
        raise CheckFailure("REG-18 migration: table avoirs absente.")
    if not db.sql("SHOW TABLES LIKE 'admin_audit_log'") or not db.sql("SHOW TABLES LIKE 'admin_campaign_controls'"):
        raise CheckFailure("REG-18 migration: tables de console admin absentes.")
    if db.sql(f"SELECT id,client_id,total_ht,total_ttc,statut,reference FROM commandes WHERE id={command_id}") != before["orders"]:
        raise CheckFailure("REG-18 migration: commande de référence modifiée/perdue.")
    if db.sql(f"SELECT client_id,numero,montant_ht,montant_ttc,type,statut FROM factures WHERE numero='MIG-{suffix}'") != before["invoice"]:
        raise CheckFailure("REG-18 migration: facture de référence modifiée/perdue.")
    if int(db.sql(f"SELECT COUNT(*) FROM clients WHERE id={client_id} AND email='{email}'")) != 1:
        raise CheckFailure("REG-18 migration: client de référence absent.")
    if int(db.sql(f"SELECT rappel_count FROM factures WHERE numero='MIG-{suffix}'")) != 0:
        raise CheckFailure("REG-18 migration: valeur initiale de rappel_count incorrecte.")
    print(f"OK REG-18 — migrations appliquées sur schéma legacy non vide; données client/commande/facture conservées ({len(migrations)} migration(s)).")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tests", nargs="+", default=["REG-01", "REG-17", "REG-18"], choices=["REG-01", "REG-17", "REG-18"])
    auth = parser.add_mutually_exclusive_group(required=True)
    auth.add_argument("--admin", metavar="USER", help="Compte MySQL admin TCP; mot de passe via CART_ADMIN_DB_PASS ou prompt masqué.")
    auth.add_argument("--admin-via-sudo", action="store_true", help="Utiliser sudo mysql (socket local).")
    parser.add_argument(
        "--headed",
        action="store_true",
        help="Afficher le navigateur (démonstration). Sans DISPLAY, relance sous `xvfb-run -a`.",
    )
    parser.add_argument(
        "--slow-mo", type=int, default=0, metavar="MS", help="Ralentir les actions Playwright."
    )
    args = parser.parse_args()
    try:
        wrapped = ensure_display(
            args.headed, echo=lambda message: print(f"    {message}", flush=True)
        )
    except DisplayUnavailable as error:
        print(
            orange(
                f"BLOQUÉ REG lifecycle — --headed sans serveur graphique ({error}) : "
                "installez `xvfb` (`sudo apt install -y xvfb`) ou retirez --headed; "
                "aucune ressource créée.",
                sys.stderr,
            ),
            file=sys.stderr,
        )
        return 2
    if wrapped is not None:
        return wrapped
    php, mysql = shutil.which("php"), shutil.which("mysql")
    if not php or not mysql:
        print(orange("BLOQUÉ — PHP CLI et client mysql requis; aucune ressource créée.", sys.stderr),
              file=sys.stderr)
        return 2
    try:
        config = php_db_config(php)
        admin_cmd, admin_env = prepare_admin(args, config, mysql)
        host, port = os.getenv("DB_HOST", config["host"]), os.getenv("DB_PORT", config["port"])
        selected = set(args.tests)
        if selected.intersection({"REG-01", "REG-17"}):
            # These are one lifecycle: REG-17 cleans up the artifacts produced by REG-01.
            db = DisposableDB(admin_cmd, admin_env, mysql, host, port)
            try:
                db.create()
                run_reg01_and_17(db, headless=not args.headed, slow_mo=args.slow_mo)
            finally:
                db.close()
        if "REG-18" in selected:
            db = DisposableDB(admin_cmd, admin_env, mysql, host, port, "regmig")
            try:
                db.create(legacy=True)
                run_reg18(db)
            finally:
                db.close()
        return 0
    except BlockedPrerequisite as error:
        print(orange(f"BLOQUÉ REG lifecycle — {error}", sys.stderr), file=sys.stderr)
        return 2
    except (CheckFailure, OSError, subprocess.SubprocessError, json.JSONDecodeError) as error:
        print(red(f"ÉCHEC REG lifecycle — {error}", sys.stderr), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
