#!/usr/bin/env python3
"""CLI-01: read-only dashboard API check with a disposable PHP session."""
from __future__ import annotations
import json
import os
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from http.cookiejar import CookieJar
from pathlib import Path

BROWSER_DIR = Path(__file__).resolve().parents[1]
if str(BROWSER_DIR) not in sys.path:
    sys.path.insert(0, str(BROWSER_DIR))
from test_card_isolated_db.terminal import orange, red

ROOT = Path(__file__).resolve().parents[3]
BACK = ROOT / "projet/back"
PUBLIC = BACK / "public"
CONFIG = BACK / "config/config.php"


def decode(response) -> tuple[int, dict]:
    text = response.read().decode("utf-8")
    try:
        return response.status, json.loads(text)
    except json.JSONDecodeError:
        return response.status, {"raw": text[:300]}


def main() -> int:
    php = shutil.which("php")
    if not php:
        print("PHP CLI introuvable; CLI-01 non exécuté.", file=sys.stderr)
        return 2
    session_dir = tempfile.mkdtemp(prefix="sae-cli01-session-")
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    env = os.environ.copy()
    env.update({"APP_DEBUG": "0", "RATE_LIMIT_DIR": str(Path(session_dir) / "rate-limits")})
    server = subprocess.Popen(
        [php, "-d", f"session.save_path={session_dir}", "-S", f"127.0.0.1:{port}", "-t", str(PUBLIC), str(PUBLIC / "index.php")],
        cwd=BACK, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(CookieJar()))
    base = f"http://127.0.0.1:{port}"

    def api(method: str, path: str, data: dict | None = None) -> tuple[int, dict]:
        headers = {"Accept": "application/json"}
        payload = dict(data) if data is not None else None
        if method == "POST":
            with opener.open(urllib.request.Request(base + "/api/csrf", headers=headers), timeout=5) as response:
                token = json.loads(response.read().decode("utf-8"))["csrfToken"]
            headers["X-CSRF-Token"] = token
            payload = payload or {}
        body = json.dumps(payload).encode() if payload is not None else None
        if body is not None:
            headers["Content-Type"] = "application/json"
        request = urllib.request.Request(base + path, data=body, headers=headers, method=method)
        try:
            with opener.open(request, timeout=10) as response:
                return decode(response)
        except urllib.error.HTTPError as error:
            return decode(error)

    try:
        deadline = time.monotonic() + 8
        while time.monotonic() < deadline:
            if server.poll() is not None:
                raise RuntimeError("PHP local s'est arrêté avant le test.")
            try:
                with socket.create_connection(("127.0.0.1", port), timeout=0.2):
                    break
            except OSError:
                time.sleep(0.1)
        else:
            raise RuntimeError("PHP local n'a pas démarré.")

        status, login = api("POST", "/api/auth/login", {"email": "client@webclient.fr", "password": "sae2026"})
        if status != 200:
            raise RuntimeError(f"Compte de démonstration indisponible (HTTP {status}).")
        client_id = login.get("client", {}).get("id")
        status, result = api("GET", "/api/dashboard")
        if status == 404:
            print(orange("NON IMPLÉMENTÉ CLI-01 — endpoint GET /api/dashboard absent", sys.stderr), file=sys.stderr)
            return 3
        client = result.get("client", {})
        stats = result.get("stats", {})
        services = result.get("services")
        invoices = result.get("invoices")
        expected_stats = {"espace_utilise", "espace_total", "courriels_utilises", "courriels_total", "factures_impayees"}
        valid = (
            status == 200 and isinstance(client_id, int) and client.get("id") == client_id
            and "mot_de_passe" not in client and expected_stats.issubset(stats)
            and isinstance(services, list) and isinstance(invoices, list)
            and all(int(row.get("client_id", -1)) == client_id for row in services + invoices)
        )
        if not valid:
            raise RuntimeError(f"GET /api/dashboard incomplet ou fuite inter-client: HTTP {status}, {result}")
        print("OK  CLI-01 — client, statistiques, services et factures retournés; session temporaire isolée; aucune écriture en base")
        return 0
    except (RuntimeError, OSError, urllib.error.URLError, json.JSONDecodeError, KeyError, TypeError, ValueError) as error:
        print(red(f"ÉCHEC CLI-01 — {error}", sys.stderr), file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("Interruption CLI-01 — nettoyage des ressources temporaires.", file=sys.stderr)
        return 130
    finally:
        signal.signal(signal.SIGINT, signal.SIG_IGN)
        server.terminate()
        try:
            server.wait(timeout=3)
        except subprocess.TimeoutExpired:
            server.kill()
            server.wait(timeout=3)
        shutil.rmtree(session_dir, ignore_errors=True)


if __name__ == "__main__":
    raise SystemExit(main())
