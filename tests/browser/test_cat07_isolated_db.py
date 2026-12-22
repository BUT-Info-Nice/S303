#!/usr/bin/env python3
"""Safely execute CAT-07 against a disposable isolated database and local PHP API.

The script never connects to the configured production API. It creates a uniquely named
MariaDB/MySQL database from the checked-in schema, starts PHP's built-in server with DB_NAME
pointing only at that database, toggles hw-s in a transaction-like restore/cleanup flow, and
always attempts to restore the original active flag and drop the temporary database.

By default, connection settings are read from the project's existing PHP config. Optional
DB_HOST, DB_USER, DB_PASS, DB_PORT environment values override them. The configured DB user must
be allowed to CREATE/DROP databases. The mysql client and PHP CLI with pdo_mysql are required.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCHEMA = ROOT / "projet/back/config/database.sql"
CONFIG = ROOT / "projet/back/config/config.php"
PUBLIC = ROOT / "projet/back/public"


def configured_database(php: str) -> dict[str, str]:
    """Read effective DB constants from the existing PHP config without printing credentials."""
    code = (
        'require $argv[1]; '
        'echo json_encode(["host" => DB_HOST, "name" => DB_NAME, '
        '"user" => DB_USER, "pass" => DB_PASS, "port" => DB_PORT]);'
    )
    result = subprocess.run(
        [php, "-r", code, str(CONFIG)], capture_output=True, text=True,
        env=os.environ.copy(), check=False,
    )
    if result.returncode:
        raise TestFailure("Impossible de lire config.php: " + result.stderr.strip())
    try:
        values = json.loads(result.stdout)
    except json.JSONDecodeError as error:
        raise TestFailure("config.php n’a pas fourni de paramètres DB lisibles.") from error
    return {key: str(value) for key, value in values.items()}


class TestFailure(RuntimeError):
    pass


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--database",
        default=os.environ.get("CAT07_TEST_DB"),
        help="Base de test précréée et vide; sans option, le script en crée une temporaire.",
    )
    args = parser.parse_args()
    mysql = shutil.which("mysql")
    php = shutil.which("php")
    if not mysql or not php:
        print("ERREUR — les exécutables mysql et php sont requis.", file=sys.stderr)
        return 2
    try:
        configured = configured_database(php)
    except TestFailure as error:
        print(f"ERREUR — {error}; aucune base n’a été créée.", file=sys.stderr)
        return 2
    # Explicit environment values override the app config; otherwise reuse its existing local
    # connection settings, keeping the user from having to copy credentials into this script.
    host = os.environ.get("DB_HOST", configured["host"])
    user = os.environ.get("DB_USER", configured["user"])
    password = os.environ.get("DB_PASS", configured["pass"])
    port = os.environ.get("DB_PORT", configured["port"])
    if not user or not password:
        print("ERREUR — config.php ne fournit pas DB_USER/DB_PASS; aucune base n’a été créée.", file=sys.stderr)
        return 2
    if not SCHEMA.is_file() or not PUBLIC.is_dir():
        print(f"ERREUR — dépôt DataMining introuvable depuis {ROOT}.", file=sys.stderr)
        return 2

    db_name = args.database or ("dm_cat07_test_" + uuid.uuid4().hex[:12])
    if not re.fullmatch(r"[a-zA-Z0-9_]+", db_name):
        print("ERREUR — nom de base invalide; seuls lettres, chiffres et underscore sont permis.", file=sys.stderr)
        return 2
    owns_database = args.database is None
    mysql_env = os.environ.copy()
    mysql_env["MYSQL_PWD"] = password
    common = [mysql, "--host", host, "--port", str(port), "--user", user, "--default-character-set=utf8mb4"]
    db_created = False
    server: subprocess.Popen | None = None
    original_active: int | None = None
    result_code = 1

    def mysql_run(sql: str, *, database: str | None = None, stdin: str | None = None) -> subprocess.CompletedProcess:
        command = common.copy()
        if database:
            command.extend(["--database", database])
        command.extend(["--batch", "--skip-column-names", "--execute", sql] if stdin is None else ["--batch", "--skip-column-names"])
        return subprocess.run(command, input=stdin, text=True, capture_output=True, env=mysql_env, check=False)

    def api_offers(base: str) -> list[dict]:
        request = urllib.request.Request(base + "/api/offers", headers={"Accept": "application/json"})
        with urllib.request.urlopen(request, timeout=5) as response:
            if response.status != 200:
                raise TestFailure(f"GET /api/offers: HTTP {response.status}")
            payload = json.loads(response.read().decode("utf-8"))
        if not isinstance(payload, dict) or not isinstance(payload.get("offers"), list):
            raise TestFailure("Réponse API de liste inattendue (clé offers absente).")
        return payload["offers"]

    try:
        print(f"Base isolée temporaire : {db_name}")
        if owns_database:
            created = mysql_run(f"CREATE DATABASE `{db_name}` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
            if created.returncode:
                raise TestFailure("CREATE DATABASE refusé: " + (created.stderr.strip() or created.stdout.strip()))
            db_created = True
        else:
            present = mysql_run(
                "SELECT COUNT(*) FROM information_schema.schemata "
                f"WHERE schema_name = '{db_name}'"
            )
            if present.returncode or present.stdout.strip() != "1":
                raise TestFailure(f"La base précréée {db_name} est introuvable ou inaccessible.")
            tables = mysql_run(
                "SELECT COUNT(*) FROM information_schema.tables "
                f"WHERE table_schema = '{db_name}'"
            )
            if tables.returncode or tables.stdout.strip() != "0":
                raise TestFailure(f"La base précréée {db_name} n’est pas vide; arrêt sans modification.")
            print(f"Utilisation de la base précréée vide : {db_name}")

        # The canonical SQL script names the development database. Omit only its CREATE/USE
        # directives; the mysql client is explicitly connected to the isolated schema below.
        schema = SCHEMA.read_text(encoding="utf-8")
        schema = re.sub(
            r"(?im)^CREATE DATABASE IF NOT EXISTS `datamining`\s+CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;\s*",
            "",
            schema,
        )
        schema = re.sub(r"(?im)^USE `datamining`\s*;[^\n]*\n", "", schema)
        imported = mysql_run("", database=db_name, stdin=schema)
        if imported.returncode:
            raise TestFailure("Import du schéma de test impossible: " + (imported.stderr.strip() or imported.stdout.strip()))

        # Pick a free loopback port, then run the API with DB_NAME pinned to the disposable DB.
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            api_port = sock.getsockname()[1]
        app_env = os.environ.copy()
        app_env.update({"DB_HOST": host, "DB_NAME": db_name, "DB_USER": user, "DB_PASS": password, "DB_PORT": str(port), "APP_DEBUG": "0"})
        server = subprocess.Popen(
            [php, "-S", f"127.0.0.1:{api_port}", "-t", str(PUBLIC), str(PUBLIC / "index.php")],
            cwd=ROOT / "projet/back",
            env=app_env,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        base = f"http://127.0.0.1:{api_port}"
        deadline = time.monotonic() + 12
        initial_offers: list[dict] | None = None
        while time.monotonic() < deadline:
            if server.poll() is not None:
                raise TestFailure(f"Serveur PHP terminé prématurément (code {server.returncode}).")
            try:
                initial_offers = api_offers(base)
                break
            except (urllib.error.URLError, TimeoutError, json.JSONDecodeError):
                time.sleep(0.15)
        if initial_offers is None:
            raise TestFailure("API locale de test non disponible après 12 secondes.")

        initial = next((offer for offer in initial_offers if offer.get("id") == "hw-s"), None)
        if not initial:
            raise TestFailure("hw-s absent du catalogue initial de la base fraîche.")
        original_active = int(initial.get("actif", 1))
        print(f"OK  base neuve — hw-s actif={original_active}")
        if original_active != 1:
            raise TestFailure("La donnée seed hw-s devrait être active initialement.")

        disabled = mysql_run("UPDATE offres SET actif = 0 WHERE id = 'hw-s'", database=db_name)
        if disabled.returncode:
            raise TestFailure("Impossible de désactiver hw-s dans la base temporaire: " + disabled.stderr.strip())
        after_disable = api_offers(base)
        visible_after_disable = any(offer.get("id") == "hw-s" for offer in after_disable)
        if visible_after_disable:
            raise TestFailure("CAT-07 échoué: hw-s apparaît encore dans GET /api/offers après désactivation.")
        print("OK  CAT-07 — hw-s désactivé et absent du catalogue API")

        restored = mysql_run("UPDATE offres SET actif = 1 WHERE id = 'hw-s'", database=db_name)
        if restored.returncode:
            raise TestFailure("Restauration de la ligne temporaire échouée: " + restored.stderr.strip())
        restored_offers = api_offers(base)
        if not any(offer.get("id") == "hw-s" for offer in restored_offers):
            raise TestFailure("hw-s ne réapparaît pas après restauration dans la base de test.")
        print("OK  restauration — hw-s revenu dans le catalogue API")
        result_code = 0
    except (TestFailure, OSError, subprocess.SubprocessError, urllib.error.URLError) as error:
        print(f"ÉCHEC CAT-07 — {error}", file=sys.stderr)
    finally:
        if db_created and original_active is not None:
            # Restore the seed row even on test error before dropping the disposable database.
            mysql_run(f"UPDATE offres SET actif = {original_active} WHERE id = 'hw-s'", database=db_name)
        if server is not None:
            server.terminate()
            try:
                server.wait(timeout=3)
            except subprocess.TimeoutExpired:
                server.kill()
                server.wait(timeout=3)
        if db_created:
            dropped = mysql_run(f"DROP DATABASE IF EXISTS `{db_name}`")
            if dropped.returncode:
                print(f"AVERTISSEMENT — suppression manuelle requise pour {db_name}: {dropped.stderr.strip()}", file=sys.stderr)
                result_code = 1
            else:
                print("OK  base temporaire supprimée; base partagée inchangée")
        elif args.database:
            print(f"Base de test persistante conservée vide : {db_name}")
    if result_code == 0:
        cleanup = "base temporaire supprimée" if db_created else "base isolée précréée conservée"
        print(f"SUCCÈS — CAT-07 exécuté isolément; hw-s restauré; {cleanup}.")
    return result_code


if __name__ == "__main__":
    raise SystemExit(main())
