"""Shared read-only domain API checks used by per-case DOM-xx runners."""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

BROWSER_DIR = Path(__file__).resolve().parent
BASE_URL = os.environ.get("SAE_BASE_URL", "http://datamining.sae.fr").rstrip("/")


def request(name: str) -> tuple[int, dict]:
    url = BASE_URL + "/api/services/domains/check?" + urllib.parse.urlencode({"name": name})
    req = urllib.request.Request(url, headers={"Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=15) as response:
            return response.status, json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        try:
            payload = json.loads(error.read().decode("utf-8"))
        except (json.JSONDecodeError, UnicodeDecodeError):
            payload = {}
        return error.code, payload


def dom01() -> None:
    name = f"dom-check-{int(time.time())}.fr"
    status, data = request(name)
    assert status == 200, f"HTTP {status}: {data}"
    assert data.get("name") == name and data.get("available") is True, data
    assert data.get("price") == 10 and data.get("period") == "an", data
    print(f"OK DOM-01 {data}")


def dom03() -> None:
    status, data = request("  MON-SITE.FR  ")
    assert status == 200 and data.get("name") == "mon-site.fr", (status, data)
    assert data.get("price") == 10 and data.get("period") == "an", data
    print(f"OK DOM-03 {data}")


def dom04() -> None:
    status, data = request("monsite.invalid")
    assert status == 400 and data.get("error") == "Extension de domaine invalide.", (status, data)
    print(f"OK DOM-04 HTTP {status}: {data}")


def dom05() -> None:
    payloads = ("monsite.fr;rm -rf /", "../etc/passwd", "test' OR '1'='1.fr")
    for value in payloads:
        status, data = request(value)
        assert status == 400 and data.get("error"), f"Charge acceptée ou erreur inattendue ({status}): {value!r} -> {data}"
        print(f"OK DOM-05 rejet inerte: {value!r} -> HTTP {status}")


def dom06() -> None:
    for value in ("", ".fr", "-test.fr", "!!!"):
        status, data = request(value)
        assert status < 500, f"HTTP {status}: {value!r} -> {data}"
        assert status == 400 or data.get("available") is False, f"Nom invalide non rejeté: {value!r} -> {data}"
        print(f"OK DOM-06 entrée vide/invalide {value!r} -> HTTP {status}, {data}")


def dom07() -> None:
    status, data = request("blog.monsite.fr")
    assert status == 400 and data.get("error"), (status, data)
    print(f"OK DOM-07 multi-label explicitement rejeté: HTTP {status}, {data}")


def browser_domains() -> None:
    command = [sys.executable, str(BROWSER_DIR / "test_domains_content.py")]
    result = subprocess.run(command, cwd=BROWSER_DIR.parents[1], check=False)
    if result.returncode:
        raise RuntimeError(f"PAGE-04 Playwright a terminé avec le code {result.returncode}")


def run_case(case_id: str) -> int:
    cases = {"DOM-01": dom01, "DOM-03": dom03, "DOM-04": dom04, "DOM-05": dom05, "DOM-06": dom06, "DOM-07": dom07}
    try:
        if case_id in cases:
            cases[case_id]()
        elif case_id in {"DOM-08", "DOM-09"}:
            browser_domains()
        elif case_id == "DOM-10":
            print("SKIP DOM-10 — commande/provisionnement réel explicitement interdit; aucune requête d’écriture envoyée.")
            return 0
        else:
            raise ValueError(f"Cas non supporté: {case_id}")
    except (AssertionError, RuntimeError, OSError, urllib.error.URLError, json.JSONDecodeError) as error:
        print(f"ÉCHEC {case_id} — {error}", file=sys.stderr)
        return 1
    return 0
