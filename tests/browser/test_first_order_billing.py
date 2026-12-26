#!/usr/bin/env python3
"""ORD-26 — Première commande : parcours Playwright complet, base MySQL jetable.

Règle du cahier des charges (§4.2) vérifiée de bout en bout :

  « Première commande : le client règle un mois d'hébergement (selon espace, SGBD et
    taille), un mois de boîtes mail, et la réservation annuelle du/des noms de domaine. »

Le test pilote un vrai navigateur Chromium sur l'application réellement servie :

  * le front controller PHP (`projet/back/public/index.php`) rend les pages client ;
  * les assets du front (`projet/front`) sont servis depuis le même document root
    temporaire, via un routeur CLI, comme le fait Apache en production ;
  * la base est un schéma jetable `dm_first_test_*` + un compte SQL temporaire,
    supprimés en `finally`. Aucune base partagée n'est lue ni modifiée.

Parcours joué dans le navigateur (aucun appel API direct pour le scénario) :

  1. connexion du client par le formulaire `/espace-client` ;
  2. page `/espace-client/commande` : choix de la périodicité de facture ;
  3. ajout au panier, par l'interface, de l'espace web (taille/petit ou grand),
     du SGBD et du/des nom(s) de domaine ;
  4. contrôle du panier (une ligne par offre, un mois pour le mensuel, prix annuel
     complet pour le domaine) ;
  5. devis (`#make-quote`) : HT, TVA 20 %, TTC et aucune écriture en base ;
  6. confirmation de commande (`#place-order`) : référence, montants, services,
     facture ; panier vidé ;
  7. tableau de bord client : services actifs avec les bonnes dates de renouvellement
     et facture disponible ;
  8. contrôle en base : commande, lignes, services, domaines, facture et PDF.

Deux clients isolés sont créés (petite puis grande taille d'hébergement) afin de
prouver que le montant de la première commande dépend bien de l'espace, du SGBD et
de la taille choisis, domaine annuel compris.

La périodicité est contrôlée ligne par ligne : la colonne « Périodicité de paiement »
du panier affiche celle de chaque offre (un domaine annuel ne peut donc pas apparaître
« mensuel » parce que la facture est mensuelle). La facture est également contrôlée en
base : `facture_lignes` doit contenir une ligne par service, avec sa `periode` et sa
`duree_mois` (12 mois pour un domaine, 1 mois pour l'abonnement), et le PDF doit être
produit à partir de ce détail.

L'option historique `--strict` reste acceptée (commandes déjà enregistrées) mais n'a
plus d'effet : les contrôles de périodicité et de facture détaillée sont bloquants.
`--headed` exige un serveur graphique. Sans `DISPLAY`/`WAYLAND_DISPLAY`, le test se relance
automatiquement sous `xvfb-run -a` (paquet `xvfb`) avec les mêmes arguments : la commande
enregistrée fonctionne donc telle quelle sur un serveur sans écran. Si `xvfb-run` est absent,
la sortie est « BLOQUÉ » (code 2) sans créer de ressource — il suffit alors d'installer
`xvfb` (`sudo apt install -y xvfb`) ou de retirer `--headed` (headless par défaut).

Exécution (depuis la racine du dépôt, dans un environnement virtuel : Debian refuse
les installations pip système, PEP 668) :

    python3 -m venv .venv-playwright
    .venv-playwright/bin/pip install -e '.[browser-test]'
    .venv-playwright/bin/python -m playwright install chromium
    .venv-playwright/bin/python tests/browser/test_first_order_billing.py --admin-via-sudo
    .venv-playwright/bin/python tests/browser/test_first_order_billing.py \
        --admin NOM --headed --slow-mo 250
    .venv-playwright/bin/python tests/browser/test_first_order_billing.py \
        --admin-via-sudo --video            # vidéo du parcours, même sans écran

Contrôle statique sans PHP/MySQL/navigateur (vérifie que ce test est toujours aligné
sur les sélecteurs, les fichiers et la documentation) :

    python tests/browser/test_first_order_billing.py --self-check

Codes de sortie : 0 succès, 1 échec, 2 prérequis bloqués.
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
import time
import uuid
from collections import Counter
from datetime import datetime
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path
from urllib.error import URLError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

from headed_display import DisplayUnavailable, ensure_display

ROOT = Path(__file__).resolve().parents[2]
FRONT = ROOT / "projet/front"
BACK = ROOT / "projet/back"
PUBLIC = BACK / "public"
SCHEMA = BACK / "config/database.sql"
CONFIG = BACK / "config/config.php"
PLAN = ROOT / "projet/tests-manuels/PLAN_TESTS_MANUELS.md"
CASE = "ORD-26"
PASSWORD = "sae2026"
PASSWORD_HASH = "$2y$12$FqcrgGpxQd/mMeL2RyjyBOTse7z5K3mgxsg7znwSvBiq29WqL2xNy"  # sae2026
MONEY_PATTERN = re.compile(r"\d+(?:[\s\u00a0\u202f\u2009]\d{3})*,\d{2}")
CENT = Decimal("0.01")


class CheckFailure(RuntimeError):
    """Assertion métier en échec (sortie 1)."""


class BlockedPrerequisite(RuntimeError):
    """PHP, client MySQL ou Playwright absent (sortie 2)."""


# ---------------------------------------------------------------------------
# Sortie terminal
# ---------------------------------------------------------------------------
def _color(text: str, code: str, stream=None) -> str:
    """Colorise le texte seulement si le flux de destination est un terminal."""
    stream = stream if stream is not None else sys.stdout
    if os.getenv("NO_COLOR") is not None or os.getenv("TERM") == "dumb":
        return text
    try:
        enabled = stream.isatty()
    except (AttributeError, OSError):
        enabled = False
    return f"{code}{text}\033[0m" if enabled else text


def red(text: str, stream=None) -> str:
    return _color(text, "\033[31m", stream)


def orange(text: str, stream=None) -> str:
    return _color(text, "\033[38;5;208m", stream)


def ok(message: str) -> None:
    print(f"OK  {message}", flush=True)


def note(message: str) -> None:
    print(f"    {message}", flush=True)


def warn(message: str) -> None:
    print(orange(f"ATTENTION — {message}"), flush=True)


def title(message: str) -> None:
    print(f"\n===== {message} =====", flush=True)


def require(label: str, condition: bool, detail: str = "") -> None:
    if not condition:
        raise CheckFailure(f"{label} — {detail}" if detail else label)
    ok(label)


# ---------------------------------------------------------------------------
# Aides monétaires et dates
# ---------------------------------------------------------------------------
def dec(value) -> Decimal:
    return Decimal(str(value)).quantize(CENT, rounding=ROUND_HALF_UP)


def with_vat(total_ht: Decimal) -> tuple[Decimal, Decimal]:
    tva = dec(total_ht * Decimal("0.20"))
    return tva, dec(total_ht + tva)


def euro(value: Decimal) -> str:
    return f"{value:.2f}".replace(".", ",") + " €"


def money_values(text: str) -> list[Decimal]:
    """Extrait les montants « 1 234,56 » d'un texte rendu par le navigateur."""
    cleaned = text.replace("\u00a0", "").replace("\u202f", "").replace("\u2009", "")
    cleaned = cleaned.replace(" ", "")
    return [dec(match.replace(",", ".")) for match in MONEY_PATTERN.findall(cleaned)]


def php_dates(php: str) -> dict[str, str]:
    """Dates de renouvellement calculées par PHP, comme le fait Provisionner."""
    code = (
        'echo json_encode(["mois" => date("Y-m-d", strtotime("+1 month")),'
        ' "an" => date("Y-m-d", strtotime("+1 year"))]);'
    )
    result = subprocess.run([php, "-r", code], capture_output=True, text=True, check=False)
    if result.returncode:
        raise CheckFailure(
            "Calcul des dates de renouvellement impossible: " + result.stderr.strip()
        )
    return {key: str(value) for key, value in json.loads(result.stdout).items()}


def fr_date(iso: str) -> str:
    """Format `toLocaleDateString('fr-FR')` utilisé par le tableau de bord."""
    try:
        day = datetime.strptime(iso, "%Y-%m-%d")
    except ValueError:
        return iso
    return f"{day.day:02d}/{day.month:02d}/{day.year}"


# ---------------------------------------------------------------------------
# Préparatifs : configuration PHP, base et compte SQL jetables
# ---------------------------------------------------------------------------
def read_database_config(php: str) -> dict[str, str]:
    code = 'require $argv[1]; echo json_encode(["host" => DB_HOST, "port" => DB_PORT]);'
    result = subprocess.run(
        [php, "-r", code, str(CONFIG)], capture_output=True, text=True, check=False
    )
    if result.returncode:
        raise CheckFailure(
            "Lecture de la configuration DB PHP impossible: " + result.stderr.strip()
        )
    return {key: str(value) for key, value in json.loads(result.stdout).items()}


def prepare_admin(args, config: dict[str, str], mysql: str) -> tuple[list[str], dict[str, str]]:
    if args.admin_via_sudo:
        sudo = shutil.which("sudo")
        if not sudo:
            raise BlockedPrerequisite("sudo introuvable; aucun schéma créé.")
        env = {key: value for key, value in os.environ.items() if key != "MYSQL_PWD"}
        return [sudo, mysql, "--user", "root", "--default-character-set=utf8mb4"], env
    user = (
        args.admin
        or os.getenv("CART_ADMIN_DB_USER")
        or input("Compte MySQL administrateur TCP : ").strip()
    )
    password = os.getenv("CART_ADMIN_DB_PASS")
    if password is None:
        password = getpass.getpass("Mot de passe administrateur MySQL (saisie masquée) : ")
    if not user or not password:
        raise BlockedPrerequisite("Identifiants MySQL administrateur manquants; aucun schéma créé.")
    return (
        [
            mysql,
            "--host",
            os.getenv("DB_HOST", config["host"]),
            "--port",
            os.getenv("DB_PORT", config["port"]),
            "--user",
            user,
            "--default-character-set=utf8mb4",
        ],
        {**os.environ, "MYSQL_PWD": password},
    )


class DisposableDB:
    """Schéma et compte SQL jetables, limités au préfixe `dm_first_*`."""

    def __init__(self, admin_cmd, admin_env, mysql, host, port):
        suffix = uuid.uuid4().hex[:12]
        self.name = f"dm_first_test_{suffix}"
        self.user = f"dm_first_{suffix}"
        self.password = secrets.token_urlsafe(24)
        self.host, self.port = host, port
        self.admin_cmd, self.admin_env, self.mysql = admin_cmd, admin_env, mysql
        self.created_db = self.created_user = False
        self.env = {**os.environ, "MYSQL_PWD": self.password}
        self.client = [
            mysql,
            "--host",
            host,
            "--port",
            str(port),
            "--user",
            self.user,
            "--default-character-set=utf8mb4",
        ]

    def admin(self, query: str) -> subprocess.CompletedProcess:
        return subprocess.run(
            self.admin_cmd + ["--batch"],
            input=query,
            capture_output=True,
            text=True,
            env=self.admin_env,
        )

    def sql(self, query: str = "", stdin: str | None = None) -> str:
        command = self.client + ["--database", self.name]
        if stdin is None:
            command += ["--batch", "--skip-column-names", "--execute", query]
        else:
            command += ["--batch", "--skip-column-names"]
        result = subprocess.run(command, input=stdin, capture_output=True, text=True, env=self.env)
        if result.returncode:
            raise CheckFailure("Requête SQL isolée impossible: " + result.stderr.strip())
        return result.stdout.strip()

    def rows(self, query: str) -> list[list[str]]:
        output = self.sql(query)
        return [line.split("\t") for line in output.splitlines() if line]

    def create(self) -> None:
        result = self.admin(
            f"CREATE DATABASE `{self.name}` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"
        )
        if result.returncode:
            raise CheckFailure("Création du schéma jetable impossible: " + result.stderr.strip())
        self.created_db = True
        result = self.admin(
            f"CREATE USER '{self.user}'@'127.0.0.1' IDENTIFIED BY '{self.password}';"
            f" GRANT ALL PRIVILEGES ON `{self.name}`.* TO '{self.user}'@'127.0.0.1';"
        )
        if result.returncode:
            raise CheckFailure(
                "Création du compte SQL jetable impossible: " + result.stderr.strip()
            )
        self.created_user = True
        schema = SCHEMA.read_text(encoding="utf-8")
        schema = re.sub(r"(?im)^CREATE DATABASE IF NOT EXISTS `datamining`[^;]*;\s*", "", schema)
        schema = re.sub(r"(?im)^USE `datamining`\s*;[^\n]*\n", "", schema)
        self.sql(stdin=schema)

    def close(self) -> None:
        problems = []
        if self.created_db:
            result = self.admin(f"DROP DATABASE IF EXISTS `{self.name}`;")
            if result.returncode:
                problems.append(result.stderr.strip())
        if self.created_user:
            result = self.admin(f"DROP USER IF EXISTS '{self.user}'@'127.0.0.1';")
            if result.returncode:
                problems.append(result.stderr.strip())
        if problems:
            raise CheckFailure("Nettoyage MySQL incomplet: " + " | ".join(problems))


def create_client(db: DisposableDB, email: str, name: str) -> dict:
    db.sql(
        "INSERT INTO clients(nom,email,mot_de_passe,telephone) VALUES "
        f"('{name}','{email}','{PASSWORD_HASH}','0600000000')"
    )
    client_id = int(db.sql(f"SELECT id FROM clients WHERE email='{email}'"))
    return {"id": client_id, "email": email, "password": PASSWORD, "slug": email.split("@")[0]}


# ---------------------------------------------------------------------------
# Serveur applicatif : document root temporaire, assets du front, base jetable
# ---------------------------------------------------------------------------
ROUTER_PHP = """<?php
// Routeur du serveur PHP de test ORD-26 : assets du front, puis front controller.
$path = parse_url($_SERVER['REQUEST_URI'] ?? '/', PHP_URL_PATH) ?: '/';
if ($path !== '/' && is_file(__DIR__ . $path)) {
    return false; // le serveur CLI sert directement le fichier demandé
}
require __FRONT_CONTROLLER__;
"""


CAPTURES = ROOT / "projet/tests-manuels/captures-rapport"


def build_docroot(runtime: Path) -> Path:
    """Document root temporaire : assets du front copiés, front controller PHP en routeur."""
    docroot = runtime / "docroot"
    docroot.mkdir()
    for name in ("assets", "admin"):
        source = FRONT / name
        if source.is_dir():
            shutil.copytree(source, docroot / name, dirs_exist_ok=True)
    router = docroot / "router.php"
    router.write_text(
        ROUTER_PHP.replace("__FRONT_CONTROLLER__", repr(str(PUBLIC / "index.php"))),
        encoding="utf-8",
    )
    return docroot


def free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def start_app(
    php: str, docroot: Path, runtime: Path, db: DisposableDB
) -> tuple[subprocess.Popen, str]:
    port = free_port()
    sessions = runtime / "sessions"
    sessions.mkdir()
    error_log = runtime / "php-error.log"
    env = {
        **os.environ,
        "DB_HOST": db.host,
        "DB_PORT": str(db.port),
        "DB_NAME": db.name,
        "DB_USER": db.user,
        "DB_PASS": db.password,
        "APP_DEBUG": "0",
        "APP_KEY": secrets.token_hex(32),
        "INVOICE_DIR": str(runtime / "invoices"),
        "FACTURE_NOTIFICATION_DIR": str(runtime / "notifications"),
        "RATE_LIMIT_DIR": str(runtime / "rate-limits"),
        "PHP_CLI_SERVER_WORKERS": "4",
    }
    process = subprocess.Popen(
        [
            php,
            "-d",
            f"session.save_path={sessions}",
            "-d",
            f"error_log={error_log}",
            "-d",
            "log_errors=1",
            "-S",
            f"127.0.0.1:{port}",
            "-t",
            str(docroot),
            str(docroot / "router.php"),
        ],
        cwd=BACK,
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    base = f"http://127.0.0.1:{port}"
    deadline = time.monotonic() + 20
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise CheckFailure(
                f"Le serveur PHP s'est arrêté au démarrage (code {process.returncode})."
            )
        try:
            with urlopen(
                Request(base + "/api/offers", headers={"Accept": "application/json"}), timeout=2
            ) as response:
                if response.status == 200:
                    return process, base
        except (URLError, OSError, TimeoutError):
            time.sleep(0.15)
    error = error_log.read_text(encoding="utf-8", errors="replace") if error_log.exists() else ""
    process.kill()
    raise CheckFailure("Serveur PHP indisponible après 20 s. Journal: " + error[-2000:])


def stop_app(process: subprocess.Popen | None) -> None:
    if process is None or process.poll() is not None:
        return
    process.terminate()
    try:
        process.wait(timeout=5)
    except subprocess.TimeoutExpired:
        process.kill()
        process.wait(timeout=5)


def fetch_offers(base: str) -> list[dict]:
    with urlopen(
        Request(base + "/api/offers", headers={"Accept": "application/json"}), timeout=10
    ) as response:
        payload = json.loads(response.read().decode("utf-8"))
    offers = payload.get("offers")
    if not isinstance(offers, list) or not offers:
        raise CheckFailure("Catalogue vide: la base jetable n'a pas d'offres actives.")
    return [offer for offer in offers if str(offer.get("actif", 1)) not in {"0", ""}]


# ---------------------------------------------------------------------------
# Composition du panier : espace (taille), SGBD, boîtes mail, domaine(s)
# ---------------------------------------------------------------------------
def choose_plan(offers: list[dict], variant: str) -> dict:
    """Panier de première commande, piloté par le catalogue réel de la base."""
    espaces = sorted((o for o in offers if o["type"] == "espace"), key=lambda o: dec(o["prix_ht"]))
    bases = sorted((o for o in offers if o["type"] == "base"), key=lambda o: str(o["id"]))
    domaines = [o for o in offers if o["type"] == "domaine" and o.get("periode") == "annuel"]
    # Boîtes mail : incluses dans l'offre espace ; une offre « mail » mensuelle avec
    # des boîtes serait facturée comme ligne dédiée si le catalogue en expose une.
    mails = [
        o
        for o in offers
        if o["type"] == "mail"
        and o.get("periode") == "mensuel"
        and int(o.get("courriels") or 0) > 0
    ]
    if not espaces:
        raise BlockedPrerequisite("Aucune offre « espace » active dans le catalogue.")
    if not domaines:
        raise BlockedPrerequisite(
            "Aucune offre de nom de domaine annuelle active dans le catalogue."
        )

    if variant == "petite":
        espace, base, domaines_qte = espaces[0], (bases[0] if bases else None), 1
    else:
        espace = espaces[-1]
        base = bases[-1] if len(bases) > 1 else (bases[0] if bases else None)
        domaines_qte = 2

    items = [{"offre": espace, "qte": 1}]
    if base is not None:
        items.append({"offre": base, "qte": 1})
    items.extend({"offre": offre, "qte": 1} for offre in mails[:1])
    items.append({"offre": domaines[0], "qte": domaines_qte})

    units: list[tuple[str, str]] = []
    for item in items:
        periode = "annuel" if item["offre"].get("periode") == "annuel" else "mensuel"
        units.extend([(item["offre"]["id"], periode)] * int(item["qte"]))
    total = sum(
        (dec(item["offre"]["prix_ht"]) * int(item["qte"]) for item in items), Decimal("0.00")
    )
    return {
        "variant": variant,
        "items": items,
        "units": units,
        "label": variant,
        "mailboxes": int(espace.get("courriels") or 0),
        "espace": espace,
        "total_ht": dec(total),
    }


def plan_summary(plan: dict) -> str:
    parts = []
    for item in plan["items"]:
        offer = item["offre"]
        suffix = "/an" if offer.get("periode") == "annuel" else "/mois"
        parts.append(f"{offer['id']} × {item['qte']} ({euro(dec(offer['prix_ht']))}{suffix})")
    return " · ".join(parts)


def renewal_for(periode: str | None, dates: dict[str, str]) -> str:
    """Échéance appliquée par Provisionner : +1 an pour un domaine, +1 mois sinon."""
    return dates["an"] if periode == "annuel" else dates["mois"]


# ---------------------------------------------------------------------------
# Interactions navigateur
# ---------------------------------------------------------------------------
def wait_cart(page, expected: dict[str, int], timeout: float = 20) -> None:
    deadline = time.monotonic() + timeout
    current: dict[str, int] = {}
    while time.monotonic() < deadline:
        current = page.evaluate(
            """() => {
                const state = {};
                const rows = document.querySelectorAll(
                    '#cart-items table.checkout-cart-table tbody tr');
                rows.forEach(tr => {
                    const cells = Array.from(tr.children).map(td => td.innerText.trim());
                    if (cells.length < 2) return;
                    const qte = parseInt(cells[1], 10);
                    state[cells[0]] = (state[cells[0]] || 0) + (isNaN(qte) ? 0 : qte);
                });
                return state;
            }"""
        )
        if current == expected:
            return
        page.wait_for_timeout(150)
    raise CheckFailure(f"Panier UI inattendu: {current}; attendu: {expected}")


def cart_rows(page) -> list[list[str]]:
    return page.evaluate(
        """() => Array.from(
            document.querySelectorAll('#cart-items table.checkout-cart-table tbody tr'))
            .map(tr => Array.from(tr.children).map(td => td.innerText.trim()))"""
    )


def cart_footer(page) -> str:
    return page.evaluate(
        """() => {
            const cell = document.querySelector('#cart-items table.checkout-cart-table tfoot td');
            return cell ? cell.innerText.trim() : '';
        }"""
    )


def add_to_cart(page, offer_id: str) -> None:
    page.select_option("#offer-select", offer_id)
    with page.expect_response(
        lambda response: (
            urlsplit(response.url).path.rstrip("/") == "/api/cart"
            and response.request.method == "POST"
        ),
        timeout=25000,
    ) as captured:
        page.click("#add-offer")
    response = captured.value
    if not response.ok:
        raise CheckFailure(
            f"Ajout au panier de {offer_id} refusé (HTTP {response.status}): "
            f"{response.text()[:300]}"
        )


def click_and_capture(page, selector: str, path: str, method: str = "POST", timeout: int = 40000):
    with page.expect_response(
        lambda response: (
            urlsplit(response.url).path.rstrip("/") == path and response.request.method == method
        ),
        timeout=timeout,
    ) as captured:
        page.click(selector)
    return captured.value


def login(page, base: str, client: dict) -> None:
    page.goto(base + "/espace-client", wait_until="domcontentloaded")
    page.fill("#email", client["email"])
    page.fill("#password", client["password"])
    page.click('#login-form button[type="submit"]')
    page.wait_for_url("**/espace-client/tableau-de-bord", timeout=25000)
    require(f"connexion navigateur de {client['email']}", True)


def run_journey(
    browser,
    base: str,
    client: dict,
    plan: dict,
    invoice_type: str,
    captures: Path,
    video_dir: Path | None = None,
) -> dict:
    """Joue la première commande entièrement à l'écran et retourne les observations."""
    observations: dict = {"plan": plan, "client": client}
    options: dict = {}
    if video_dir is not None:
        video_dir.mkdir(parents=True, exist_ok=True)
        options["record_video_dir"] = str(video_dir)
        options["record_video_size"] = {"width": 1280, "height": 800}
    context = browser.new_context(**options)
    page = context.new_page()
    page_errors: list[str] = []
    page.on("pageerror", lambda error: page_errors.append(str(error)))
    captures.mkdir(parents=True, exist_ok=True)
    screenshot = captures / f"echec-{client['slug']}.png"
    try:
        login(page, base, client)

        page.goto(base + "/espace-client/commande", wait_until="domcontentloaded")
        page.wait_for_function(
            "() => document.querySelectorAll('#offer-select option').length > 0", timeout=25000
        )
        offered = page.eval_on_selector_all(
            "#offer-select option", "options => options.map(o => o.value)"
        )
        missing = [
            item["offre"]["id"] for item in plan["items"] if item["offre"]["id"] not in offered
        ]
        if missing:
            raise CheckFailure("Offres absentes du sélecteur UI: " + ", ".join(missing))
        ok(f"catalogue visible dans l'interface : {len(offered)} offres")

        page.select_option("#invoice-type", invoice_type)
        observations["invoice_type"] = invoice_type

        for item in plan["items"]:
            for _ in range(int(item["qte"])):
                add_to_cart(page, item["offre"]["id"])
        wait_cart(page, {item["offre"]["id"]: int(item["qte"]) for item in plan["items"]})
        ok(f"panier construit par l'interface : {plan_summary(plan)}")

        observations["cart_rows"] = cart_rows(page)
        observations["cart_total"] = cart_footer(page)

        quote_response = click_and_capture(page, "#make-quote", "/api/orders/quote")
        observations["quote_status"] = quote_response.status
        try:
            observations["quote_payload"] = json.loads(quote_response.text() or "{}")
        except json.JSONDecodeError:
            observations["quote_payload"] = {}
        if not quote_response.ok:
            raise CheckFailure(
                f"POST /api/orders/quote a répondu HTTP {quote_response.status}: "
                f"{quote_response.text()[:300]}"
            )
        page.wait_for_selector("#quote-panel:not([hidden])", timeout=25000)
        expected_quote_lines = len(plan["items"]) + 4  # items + HT + TVA + TTC + note
        page.wait_for_function(
            "n => document.querySelectorAll('#quote-details p').length >= n",
            arg=expected_quote_lines,
            timeout=25000,
        )
        observations["quote_lines"] = page.evaluate(
            "() => Array.from(document.querySelectorAll('#quote-details p'))"
            ".map(p => p.innerText.trim())"
        )

        response = click_and_capture(page, "#place-order", "/api/orders")
        observations["order_status"] = response.status
        observations["order_payload"] = json.loads(response.text()) if response.text() else {}
        if not response.ok:
            raise CheckFailure(
                f"POST /api/orders a répondu HTTP {response.status}: {response.text()[:400]}"
            )
        page.wait_for_selector("#confirmation:not([hidden])", timeout=25000)
        page.wait_for_function(
            "() => document.querySelectorAll('#confirmation-details p').length > 0", timeout=25000
        )
        observations["confirmation"] = page.locator("#confirmation-details").inner_text()
        ok("confirmation de commande affichée")

        page.wait_for_function(
            """() => (document.getElementById('cart-items')?.innerText || '')
                .toLowerCase().includes('vide')""",
            timeout=25000,
        )
        observations["cart_after"] = page.locator("#cart-items").inner_text()

        page.goto(base + "/espace-client/tableau-de-bord", wait_until="domcontentloaded")
        page.locator('[data-tab="services"]').click()
        expected_services = len(plan["units"])
        page.wait_for_function(
            "n => document.querySelectorAll('#all-services-body tr').length === n",
            arg=expected_services,
            timeout=25000,
        )
        observations["dashboard_services"] = page.evaluate(
            """() => Array.from(document.querySelectorAll('#all-services-body tr'))
                .map(tr => Array.from(tr.children).map(td => td.innerText.trim()))"""
        )
        invoice_number = (observations["order_payload"].get("invoice") or {}).get("numero", "")
        page.locator('[data-tab="invoices"]').click()
        page.wait_for_function(
            "n => (document.getElementById('invoices-body')?.innerText || '').includes(n)",
            arg=invoice_number,
            timeout=25000,
        )
        observations["dashboard_invoices"] = page.locator("#invoices-body").inner_text()

        if page_errors:
            raise CheckFailure("Erreurs JavaScript dans la page: " + " | ".join(page_errors[:5]))
        return observations
    except Exception:
        try:
            page.screenshot(path=str(screenshot), full_page=True)
            note(f"capture d'écran de l'échec : {screenshot}")
        except Exception:  # une capture ratée ne doit pas masquer l'erreur d'origine
            pass
        raise
    finally:
        # La vidéo n'est écrite qu'à la fermeture du contexte : le chemin est connu
        # avant la fermeture, le fichier après.
        video_path = page.video.path() if page.video is not None else ""
        context.close()
        if video_path:
            note(f"vidéo du parcours ({client['slug']}) : {video_path}")


# ---------------------------------------------------------------------------
# Vérifications
# ---------------------------------------------------------------------------
def check_cart_ui(observations: dict) -> None:
    plan = observations["plan"]
    rows = observations["cart_rows"]
    require(
        "une ligne de panier par offre ajoutée",
        len(rows) == len(plan["items"]),
        f"{len(rows)} ligne(s) pour {len(plan['items'])} offre(s): {rows}",
    )
    by_offer = {}
    for row in rows:
        if len(row) < 4:
            raise CheckFailure(f"Ligne de panier incomplète: {row}")
        by_offer[row[0]] = row
    for item in plan["items"]:
        offer = item["offre"]
        row = by_offer.get(offer["id"])
        if row is None:
            raise CheckFailure(f"Offre {offer['id']} absente du panier affiché: {rows}")
        qte = int(item["qte"])
        expected_line = dec(dec(offer["prix_ht"]) * qte)
        require(
            f"panier : {offer['id']} × {qte} = {euro(expected_line)} HT (unité du catalogue)",
            int(row[1]) == qte and money_values(row[3]) == [expected_line],
            f"ligne affichée: {row}",
        )
    expected_total = plan["total_ht"]
    require(
        f"panier : total HT {euro(expected_total)}",
        money_values(observations["cart_total"]) == [expected_total],
        f"pied de panier affiché: {observations['cart_total']}",
    )
    # Un mois de boîtes mail : elles sont incluses dans l'offre espace, donc payées une fois.
    require(
        f"panier : un mois d'hébergement ({plan['espace']['id']}) et non douze",
        any(
            row[0] == plan["espace"]["id"]
            and money_values(row[3]) == [dec(plan["espace"]["prix_ht"])]
            for row in rows
        ),
        f"lignes affichées: {rows}",
    )
    domains = [item for item in plan["items"] if item["offre"]["type"] == "domaine"]
    for item in domains:
        offer = item["offre"]
        expected = dec(dec(offer["prix_ht"]) * int(item["qte"]))
        require(
            f"panier : réservation annuelle du domaine au prix de l'année ({euro(expected)} pour "
            f"{item['qte']} domaine(s), sans prorata)",
            any(row[0] == offer["id"] and money_values(row[3]) == [expected] for row in rows),
            f"lignes affichées: {rows}",
        )


def check_quote_ui(observations: dict) -> tuple[Decimal, Decimal, Decimal]:
    plan = observations["plan"]
    lines = observations["quote_lines"]
    values: dict[str, Decimal] = {}
    for line in lines:
        if ":" not in line:
            continue
        label, _, value = line.partition(":")
        amounts = money_values(value)
        if amounts:
            values[label.strip()] = amounts[0]
    total_ht = plan["total_ht"]
    tva, ttc = with_vat(total_ht)
    for item in plan["items"]:
        label = f"{item['offre']['id']} × {item['qte']}"
        expected = dec(dec(item["offre"]["prix_ht"]) * int(item["qte"]))
        require(
            f"devis : ligne {label} = {euro(expected)}",
            values.get(label) == expected,
            f"lignes de devis: {lines}",
        )
    require(
        f"devis : total HT {euro(total_ht)}",
        values.get("Total HT") == total_ht,
        f"lignes de devis: {lines}",
    )
    require(f"devis : TVA 20 % {euro(tva)}", values.get("TVA") == tva, f"lignes de devis: {lines}")
    payload = observations.get("quote_payload") or {}
    quote = payload.get("quote") or {}
    require(
        "devis : réponse serveur HTTP 200",
        observations.get("quote_status") == 200,
        str(observations.get("quote_status")),
    )
    require(
        "devis : montants HT/TVA/TTC calculés par le serveur",
        dec(quote.get("total_ht", "0")) == total_ht
        and dec(quote.get("tva", "0")) == tva
        and dec(quote.get("total_ttc", "0")) == ttc,
        f"devis serveur: {quote}",
    )
    require(
        "devis : aucune commande créée (réponse en lecture seule)",
        observations.get("quote_status") == 200 and "order" not in payload,
        f"réponse de devis: {payload}",
    )
    require(
        f"devis : total TTC {euro(ttc)}",
        values.get("Total TTC") == ttc,
        f"lignes de devis: {lines}",
    )
    return total_ht, tva, ttc


def check_confirmation_ui(observations: dict) -> None:
    plan = observations["plan"]
    payload = observations["order_payload"]
    text = observations["confirmation"]
    order = payload.get("order") or {}
    invoice = payload.get("invoice") or {}
    total_ht = plan["total_ht"]
    _, ttc = with_vat(total_ht)

    require(
        "commande : référence au format DM-XXXXXXXX",
        bool(re.fullmatch(r"DM-[A-F0-9]{8}", str(order.get("reference", "")))),
        str(order),
    )
    require("commande : statut provisionnee", order.get("statut") == "provisionnee", str(order))
    require(
        "commande : panier vidé après succès",
        "vide" in observations["cart_after"].lower(),
        observations["cart_after"],
    )
    require(
        f"confirmation : total HT {euro(total_ht)}",
        money_values(text) and total_ht in money_values(text),
        text[:500],
    )
    require(f"confirmation : total TTC {euro(ttc)}", ttc in money_values(text), text[:500])
    require(
        "confirmation : référence de commande affichée",
        str(order.get("reference", "")) in text,
        text[:500],
    )
    require(
        "confirmation : facture payée affichée",
        str(invoice.get("numero", "")) in text and "payee" in text,
        text[:500],
    )
    require("confirmation : paiement simulé annoncé", "simul" in text.lower(), text[:500])
    mode = payload.get("provisioning_mode")
    require(
        f"confirmation : mode de provisionnement annoncé ({mode})",
        mode in {"simulation", "system"},
        str(mode),
    )
    services = payload.get("services") or []
    require(
        f"confirmation : {len(plan['units'])} service(s) provisionné(s) listés",
        len(services) == len(plan["units"]),
        f"services retournés: {services}",
    )


def check_dashboard_ui(observations: dict, dates: dict[str, str]) -> None:
    plan = observations["plan"]
    rows = observations["dashboard_services"]
    require(
        f"tableau de bord : {len(plan['units'])} service(s) listés",
        len(rows) == len(plan["units"]),
        f"lignes affichées: {rows}",
    )
    for row in rows:
        if len(row) < 4:
            raise CheckFailure(f"Ligne de service incomplète dans le tableau de bord: {row}")
    expected_by_date = Counter()
    for item in plan["items"]:
        for _ in range(int(item["qte"])):
            expected_by_date[fr_date(renewal_for(item["offre"].get("periode"), dates))] += 1
    actual_by_date = Counter(row[3] for row in rows)
    require(
        "tableau de bord : échéances +1 mois (mensuel) et +1 an (domaine) affichées",
        actual_by_date == expected_by_date,
        f"affiché: {actual_by_date}; attendu: {expected_by_date}; lignes: {rows}",
    )
    require(
        "tableau de bord : facture de la première commande affichée",
        (observations["order_payload"].get("invoice") or {}).get("numero", "")
        in observations["dashboard_invoices"],
        observations["dashboard_invoices"][:500],
    )


def check_line_periodicity(observations: dict) -> None:
    """Le panier affiche la périodicité de chaque offre, pas celle de la facture."""
    plan = observations["plan"]
    for item in plan["items"]:
        offer = item["offre"]
        row = next((r for r in observations["cart_rows"] if r[0] == offer["id"]), None)
        if row is None or len(row) < 3:
            raise CheckFailure(
                f"panier : ligne {offer['id']} introuvable dans le tableau; "
                f"lignes affichées: {observations['cart_rows']}"
            )
        attendue = "annuelle" if offer.get("periode") == "annuel" else "mensuelle"
        require(
            f"panier : ligne {offer['id']} — périodicité « {attendue} » "
            f"({item['qte']} × {euro(dec(offer['prix_ht']))} HT)",
            attendue in row[2].lower(),
            f"affiché « {row[2]} » au lieu de « {attendue} » (ligne complète: {row})",
        )


def check_invoice_detail(db: DisposableDB, observations: dict) -> list[dict]:
    """La facture détaille chaque service facturé, avec sa propre périodicité.

    Le détail est lu en base, filtré sur la facture de la commande courante (les deux
    clients du test partagent le même schéma jetable) : une ligne par offre, un mois
    pour l'abonnement, douze mois pour la réservation d'un nom de domaine.
    """
    plan = observations["plan"]
    invoice = observations["order_payload"].get("invoice") or {}
    numero = str(invoice.get("numero", ""))
    invoice_id = int(invoice.get("id") or 0)
    require(
        f"facture : la commande renvoie la facture {numero} (id {invoice_id})",
        invoice_id > 0 and bool(numero),
        f"facture reçue: {invoice}",
    )
    require(
        "schéma : table `facture_lignes` présente (détail de facture)",
        bool(db.sql("SHOW TABLES LIKE 'facture_lignes'")),
        "migration projet/back/config/migrations/2026-12-26-facture-lignes.sql absente",
    )

    detail = db.rows(
        "SELECT id, offre_id, description, qte, prix_unitaire_ht, total_ht, periode, duree_mois "
        f"FROM facture_lignes WHERE facture_id={invoice_id} ORDER BY id"
    )
    require(
        f"facture {numero} : {len(detail)} ligne(s) de facture détaillée en base",
        bool(detail),
        "aucun détail enregistré : la facture reste globale",
    )
    lignes = [
        {
            "offre_id": row[1],
            "description": row[2],
            "qte": int(row[3]),
            "prix_unitaire_ht": dec(row[4]),
            "total_ht": dec(row[5]),
            "periode": row[6],
            "duree_mois": int(row[7]),
        }
        for row in detail
    ]
    for ligne in lignes:
        note(
            f"facture {numero} : « {ligne['description']} » {ligne['qte']} × "
            f"{euro(ligne['prix_unitaire_ht'])} = {euro(ligne['total_ht'])} HT "
            f"({ligne['periode']}, {ligne['duree_mois']} mois)"
        )

    observed = Counter()
    for ligne in lignes:
        observed[(ligne["offre_id"], ligne["periode"])] += ligne["qte"]
    expected = Counter(plan["units"])
    require(
        f"facture {numero} : une ligne par service, avec la périodicité de l'offre "
        f"({len(expected)} service(s) : {dict(sorted(expected.items()))})",
        observed == expected,
        f"détail reçu: {dict(sorted(observed.items()))}",
    )
    require(
        f"facture {numero} : domaines facturés 12 mois, abonnements 1 mois",
        all(
            (ligne["periode"] == "annuel" and ligne["duree_mois"] == 12)
            or (ligne["periode"] == "mensuel" and ligne["duree_mois"] == 1)
            for ligne in lignes
        ),
        "lignes reçues: "
        + str([(ligne["offre_id"], ligne["periode"], ligne["duree_mois"]) for ligne in lignes]),
    )
    total = sum((ligne["total_ht"] for ligne in lignes), Decimal("0.00"))
    require(
        f"facture {numero} : somme des lignes = total HT de la commande ({euro(plan['total_ht'])})",
        total == plan["total_ht"],
        f"somme des lignes: {euro(total)}",
    )
    require(
        f"facture {numero} : montant HT en base identique au détail",
        dec(db.sql(f"SELECT montant_ht FROM factures WHERE id={invoice_id}")) == total,
        "ligne factures: "
        + str(db.rows(f"SELECT montant_ht, montant_ttc FROM factures WHERE id={invoice_id}")),
    )

    pdf_path = str(invoice.get("pdf_path") or "")
    require(
        f"facture {numero} : PDF généré à partir du détail ({pdf_path or 'chemin vide'})",
        bool(pdf_path) and Path(pdf_path).is_file(),
        "pdf_path vide ou fichier absent",
    )
    require(
        f"facture {numero} : PDF valide (en-tête %PDF)",
        Path(pdf_path).read_bytes()[:4] == b"%PDF",
        f"contenu inattendu: {pdf_path}",
    )
    return lignes


def check_database(
    db: DisposableDB, client: dict, plan: dict, invoice_type: str, dates: dict[str, str]
) -> dict:
    client_id = client["id"]
    orders = db.rows(
        "SELECT id,total_ht,total_ttc,statut,reference FROM commandes "
        f"WHERE client_id={client_id} ORDER BY id"
    )
    require(
        "base : une seule commande pour la première commande",
        len(orders) == 1,
        f"commandes: {orders}",
    )
    order_id, total_ht, total_ttc, statut, reference = orders[0]
    expected_ttc = with_vat(plan["total_ht"])[1]
    require(
        f"base : commande {reference} — HT {euro(dec(total_ht))} / TTC {euro(dec(total_ttc))}",
        dec(total_ht) == plan["total_ht"] and dec(total_ttc) == expected_ttc,
        f"attendu HT {plan['total_ht']} TTC {expected_ttc}; reçu {orders[0]}",
    )
    require("base : commande au statut provisionnee", statut == "provisionnee", str(orders[0]))

    lines = db.rows(
        "SELECT offre_id,qte,prix_ht FROM commande_lignes "
        f"WHERE commande_id={int(order_id)} ORDER BY id"
    )
    expected_lines = {
        (item["offre"]["id"], str(item["qte"]), str(dec(item["offre"]["prix_ht"])))
        for item in plan["items"]
    }
    actual_lines = {(row[0], row[1], str(dec(row[2]))) for row in lines}
    require(
        f"base : {len(expected_lines)} ligne(s) de commande au prix du catalogue",
        actual_lines == expected_lines,
        f"attendu {sorted(expected_lines)}; reçu {sorted(actual_lines)}",
    )

    services = db.rows(
        "SELECT offre_id,statut,renouvellement FROM services "
        f"WHERE client_id={client_id} ORDER BY id"
    )
    expected_services = Counter(
        (offer_id, "actif", renewal_for(periode, dates)) for offer_id, periode in plan["units"]
    )
    actual_services = Counter((row[0], row[1], row[2]) for row in services)
    require(
        f"base : {len(plan['units'])} service(s) actif(s) avec les bonnes échéances",
        actual_services == expected_services,
        f"attendu {sorted(expected_services)}; reçu {sorted(actual_services)}",
    )
    monthly = {
        row[2]
        for row in services
        if any(u[0] == row[0] and u[1] == "mensuel" for u in plan["units"])
    }
    annual = {
        row[2]
        for row in services
        if any(u[0] == row[0] and u[1] == "annuel" for u in plan["units"])
    }
    if monthly and annual:
        require(
            "base : périodicités distinctes (+1 mois pour le mensuel, +1 an pour le domaine)",
            monthly != annual,
            f"mensuel {monthly} / annuel {annual}",
        )

    domaines = [item for item in plan["items"] if item["offre"]["type"] == "domaine"]
    if domaines:
        qte = sum(int(item["qte"]) for item in domaines)
        rows = db.rows(
            "SELECT nom,extension,statut,renouvellement FROM domaines "
            f"WHERE client_id={client_id} ORDER BY id"
        )
        require(
            f"base : {qte} domaine(s) enregistré(s) avec réservation annuelle",
            len(rows) == qte
            and all(row[2] == "enregistre" and row[3] == dates["an"] for row in rows),
            f"domaines: {rows}",
        )

    invoices = db.rows(
        "SELECT id,numero,montant_ht,montant_ttc,type,statut,commande_id,pdf_path FROM factures "
        f"WHERE client_id={client_id} ORDER BY id"
    )
    require("base : une facture émise", len(invoices) == 1, f"factures: {invoices}")
    (
        invoice_id,
        numero,
        montant_ht,
        montant_ttc,
        type_facture,
        statut_facture,
        commande_id,
        pdf_path,
    ) = invoices[0]
    require(
        f"base : facture {numero} — HT {euro(dec(montant_ht))} / TTC {euro(dec(montant_ttc))}",
        dec(montant_ht) == plan["total_ht"] and dec(montant_ttc) == expected_ttc,
        f"facture: {invoices[0]}",
    )
    require(
        f"base : facture payée, rattachée à la commande, de type {invoice_type}",
        statut_facture == "payee"
        and int(commande_id) == int(order_id)
        and type_facture == invoice_type,
        f"facture: {invoices[0]}",
    )
    pdf = Path(pdf_path) if pdf_path and pdf_path != "NULL" else None
    require(
        "base : PDF de facture généré et lisible",
        pdf is not None and pdf.is_file() and pdf.read_bytes().startswith(b"%PDF"),
        f"chemin PDF: {pdf_path}",
    )
    return {
        "order_id": int(order_id),
        "reference": reference,
        "invoice_id": int(invoice_id),
        "invoice_numero": numero,
        "services": services,
        "domaines": domaines,
        "pdf": pdf,
        "total_ht": dec(total_ht),
        "total_ttc": dec(total_ttc),
    }


# ---------------------------------------------------------------------------
# Contrôle statique (sans PHP, MySQL ni navigateur)
# ---------------------------------------------------------------------------
def self_check() -> int:
    """Vérifie que le test reste aligné sur l'interface, le code et la documentation."""
    problems: list[str] = []

    def verify(label: str, condition: bool, detail: str = "") -> None:
        if condition:
            ok(label)
        else:
            problems.append(f"{label} — {detail}" if detail else label)

    # Contrat de navigation : pages servies par le front controller PHP.
    request_core = (BACK / "app/Core/Request.php").read_text(encoding="utf-8")
    for route, target in (
        ("'/espace-client' => '/pages/login'", "/pages/login"),
        ("'/espace-client/tableau-de-bord' => '/pages/dashboard'", "/pages/dashboard"),
        ("'/espace-client/commande' => '/pages/checkout'", "/pages/checkout"),
    ):
        verify(f"routes publiques : {target}", route in request_core)
    for view in ("login", "checkout", "dashboard"):
        verify(
            f"vue serveur : pages/{view}.php",
            (BACK / f"app/Views/pages/{view}.php").is_file(),
            "page utilisée par le parcours",
        )
    login_view = (BACK / "app/Views/pages/login.php").read_text(encoding="utf-8")
    for element in ("login-form", "email", "password"):
        verify(f"vue login : #id {element}", f'id="{element}"' in login_view)
    login_js = (FRONT / "assets/js/pages/login.js").read_text(encoding="utf-8")
    verify(
        "login.js : redirection après connexion",
        "/espace-client/tableau-de-bord" in login_js,
        "URL attendue par le test",
    )
    dashboard_view = (BACK / "app/Views/pages/dashboard.php").read_text(encoding="utf-8")
    verify("vue dashboard : onglet Services", 'data-tab="services"' in dashboard_view)
    verify("vue dashboard : onglet Factures", 'data-tab="invoices"' in dashboard_view)
    verify("vue dashboard : tableau des services", 'id="all-services-body"' in dashboard_view)
    verify("vue dashboard : tableau des factures", 'id="invoices-body"' in dashboard_view)
    services_js = (FRONT / "assets/js/pages/dashboard/services.js").read_text(encoding="utf-8")
    verify(
        "dashboard services.js : colonne Renouvellement",
        "formatDate(service.renouvellement)" in services_js,
        "date affichée au format fr-FR",
    )
    api_js = (FRONT / "assets/js/api.js").read_text(encoding="utf-8")
    verify("api.js : jeton CSRF", "/csrf" in api_js)
    verify("front : assets présents", (FRONT / "assets/js/api.js").is_file())

    checkout_view = (BACK / "app/Views/pages/checkout.php").read_text(encoding="utf-8")
    for element in (
        "offer-select",
        "add-offer",
        "invoice-type",
        "cart-items",
        "make-quote",
        "place-order",
        "quote-panel",
        "quote-details",
        "confirmation",
        "confirmation-details",
    ):
        verify(
            f"vue checkout : #id {element}", f'id="{element}"' in checkout_view, "sélecteur du test"
        )

    checkout_js = (FRONT / "assets/js/pages/checkout.js").read_text(encoding="utf-8")
    for token in (
        "orders.quote",
        "orders.create",
        "cart.add",
        "cart.remove",
        "Total HT",
        "TVA",
        "Total TTC",
        "linePeriodicity",
        "Annuelle (12 mois)",
    ):
        verify(f"checkout.js : {token}", token in checkout_js)

    cart_controller = (BACK / "app/Controllers/CartController.php").read_text(encoding="utf-8")
    for token in ("'periode'", "'duree_mois'", "avecPeriodicite"):
        verify(f"CartController : {token}", token in cart_controller)

    order_controller = (BACK / "app/Controllers/OrderController.php").read_text(encoding="utf-8")
    for token in (
        "quote",
        "invoice_type",
        "TVA_RATE",
        "createWithLignes",
        "FacturePdf",
        "lignesFacture",
        "lignesPourPdf",
    ):
        verify(f"OrderController : {token}", token in order_controller)

    facture_model = (BACK / "app/Models/Facture.php").read_text(encoding="utf-8")
    for token in ("facture_lignes", "lignesPourPdf", "enregistrerLignes", "duree_mois"):
        verify(f"modèle Facture : {token}", token in facture_model)
    verify(
        "migration : détail de facture (facture_lignes)",
        (BACK / "config/migrations/2026-12-26-facture-lignes.sql").is_file(),
        "migration 2026-12-26-facture-lignes.sql absente",
    )

    provisionner = (BACK / "app/Services/Provisionner.php").read_text(encoding="utf-8")
    for token in ("'+1 year'", "'+1 month'", "provisionnerCommande", "renouvellement"):
        verify(f"Provisionner : {token}", token in provisionner)

    schema = SCHEMA.read_text(encoding="utf-8")
    for table in (
        "commandes",
        "commande_lignes",
        "services",
        "domaines",
        "factures",
        "facture_lignes",
        "offres",
    ):
        verify(f"schéma : table {table}", f"CREATE TABLE IF NOT EXISTS `{table}`" in schema)
    verify(
        "schéma : détail de facture horodaté par période",
        "`duree_mois` INT NOT NULL DEFAULT 1" in schema,
    )
    verify("schéma : périodicité d'offre mensuel/annuel", "ENUM('mensuel','annuel')" in schema)
    verify(
        "schéma : offre domaine annuelle",
        "('domaine', 'domaine'" in schema and "'annuel'" in schema,
    )

    plan = PLAN.read_text(encoding="utf-8")
    verify("documentation : cas ORD-26 présent", CASE in plan, str(PLAN))
    verify(
        "documentation : --headed sans écran relancé sous xvfb-run",
        "xvfb-run -a" in plan,
        str(PLAN),
    )
    verify(
        "--headed : relance automatique sous xvfb-run",
        "ensure_display" in Path(__file__).read_text(encoding="utf-8")
        and (Path(__file__).parent / "headed_display.py").is_file(),
        "sinon --headed sort en BLOQUÉ faute de serveur graphique",
    )

    verify(
        "montants : « 1 234,56 » lu correctement",
        money_values("Total HT 1 234,56 €") == [Decimal("1234.56")],
    )
    verify("montants : « 5,00 » lu correctement", money_values("5,00 € HT") == [Decimal("5.00")])
    verify(
        "TVA : 25,00 HT → 5,00 / 30,00",
        with_vat(Decimal("25.00")) == (Decimal("5.00"), Decimal("30.00")),
    )
    verify("date : 2027-01-05 → 05/01/2027", fr_date("2027-01-05") == "05/01/2027")

    synthetic = [
        {
            "id": "espace-s",
            "type": "espace",
            "prix_ht": "5.00",
            "periode": "mensuel",
            "courriels": 3,
        },
        {
            "id": "espace-xl",
            "type": "espace",
            "prix_ht": "100.00",
            "periode": "mensuel",
            "courriels": 200,
        },
        {"id": "sgbd-msql", "type": "base", "prix_ht": "10.00", "periode": "mensuel", "courriels": 0},
        {"id": "sgbd-pgsql", "type": "base", "prix_ht": "10.00", "periode": "mensuel", "courriels": 0},
        {
            "id": "domaine",
            "type": "domaine",
            "prix_ht": "10.00",
            "periode": "annuel",
            "courriels": 0,
        },
    ]
    petite = choose_plan(synthetic, "petite")
    grande = choose_plan(synthetic, "grande")
    verify(
        "plan : première commande petite taille = 5 + 10 + 10",
        petite["total_ht"] == Decimal("25.00"),
        str(petite["total_ht"]),
    )
    verify(
        "plan : première commande grande taille = 100 + 10 + 2 × 10",
        grande["total_ht"] == Decimal("130.00"),
        str(grande["total_ht"]),
    )
    verify("plan : boîtes mail incluses dans l'offre espace", petite["mailboxes"] == 3)
    verify(
        "plan : domaine annuel compté une fois par domaine, sans prorata",
        grande["total_ht"] - dec(grande["espace"]["prix_ht"]) - dec("10.00") == Decimal("20.00"),
    )
    verify(
        "plan : unités mensuelles et annuelles distinguées",
        Counter(periode for _, periode in petite["units"]) == Counter({"mensuel": 2, "annuel": 1}),
    )

    # Catalogue réel issu du DDL livré : montants attendus d'une première commande.
    seed = re.search(r"INSERT IGNORE INTO `offres`.*?VALUES(.*?);", schema, re.S)
    tuples = re.findall(
        r"\('([a-z0-9-]+)',\s*'(\w+)',\s*'[^']*',\s*'[^']*',\s*([\d.]+),\s*"
        r"'(\w+)',\s*(\d+),\s*(\d+)",
        seed.group(1) if seed else "",
    )
    catalogue = [
        {
            "id": identifiant,
            "type": type_offre,
            "prix_ht": prix,
            "periode": periode,
            "espace_mo": int(espace_mo),
            "courriels": int(courriels),
            "actif": 1,
        }
        for identifiant, type_offre, prix, periode, espace_mo, courriels in tuples
    ]
    verify("catalogue seed : offres analysées", len(catalogue) >= 8, f"{len(catalogue)} offre(s)")
    catalogue_petite = choose_plan(catalogue, "petite")
    catalogue_grande = choose_plan(catalogue, "grande")
    verify(
        "catalogue seed : deux déclinaisons SGBD commandables (SGBD-MSQL / SGBD-PGSQL)",
        [item["offre"]["id"] for plan in (catalogue_petite, catalogue_grande)
         for item in plan["items"] if item["offre"]["type"] == "base"] == ["sgbd-msql", "sgbd-pgsql"],
    )
    verify(
        "catalogue seed : petite taille = hw-s (5,00) + sgbd-msql (10,00) "
        "+ domaine (10,00/an) = 25,00 €",
        catalogue_petite["espace"]["id"] == "hw-s"
        and catalogue_petite["total_ht"] == Decimal("25.00"),
        f"{plan_summary(catalogue_petite)} = {catalogue_petite['total_ht']}",
    )
    verify(
        "catalogue seed : grande taille = hw-xxl (100,00) + sgbd-pgsql (10,00) "
        "+ 2 domaines (20,00) = 130,00 €",
        catalogue_grande["espace"]["id"] == "hw-xxl"
        and catalogue_grande["total_ht"] == Decimal("130.00"),
        f"{plan_summary(catalogue_grande)} = {catalogue_grande['total_ht']}",
    )
    verify(
        "catalogue seed : boîtes mail de l'espace petite taille (3) déclarées "
        "et facturées avec le mois",
        catalogue_petite["mailboxes"] == 3
        and not any(item["offre"]["type"] == "mail" for item in catalogue_petite["items"]),
        f"{catalogue_petite['mailboxes']} boîte(s), panier {plan_summary(catalogue_petite)}",
    )

    if problems:
        print(red("\nÉCHECS du contrôle statique :"), file=sys.stderr)
        for problem in problems:
            print(red(f"- {problem}"), file=sys.stderr)
        return 1
    print(
        f"\nOK  {CASE} — contrôle statique : interface, contrôleurs, schéma "
        "et documentation alignés"
    )
    return 0


# ---------------------------------------------------------------------------
# Programme principal
# ---------------------------------------------------------------------------
def collect_printer(observations: dict, results: dict) -> None:
    plan = observations["plan"]
    note(f"client {observations['client']['email']} · {plan_summary(plan)}")
    note(
        f"commande {results['reference']} · facture {results['invoice_numero']} · "
        f"HT {euro(results['total_ht'])} / TTC {euro(results['total_ttc'])}"
    )
    for ligne in results.get("invoice_lignes", []):
        note(
            f"détail {results['invoice_numero']} : {ligne['offre_id']} — {ligne['qte']} × "
            f"{euro(ligne['prix_unitaire_ht'])} = {euro(ligne['total_ht'])} HT "
            f"({ligne['periode']})"
        )


def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            f"{CASE} : première commande (un mois d'hébergement, un mois de boîtes mail, "
            "réservation annuelle du/des domaines) — parcours Playwright complet."
        )
    )
    parser.add_argument(
        "--admin",
        metavar="UTILISATEUR",
        help="Compte MySQL admin TCP (mot de passe via CART_ADMIN_DB_PASS ou prompt masqué).",
    )
    parser.add_argument(
        "--admin-via-sudo", action="store_true", help="Utiliser sudo mysql sur le socket local."
    )
    parser.add_argument(
        "--headed",
        action="store_true",
        help=(
            "Afficher le navigateur (démonstration). Sans DISPLAY, relance automatique "
            "sous `xvfb-run -a`."
        ),
    )
    parser.add_argument(
        "--slow-mo", type=int, default=0, metavar="MS", help="Ralentir les actions Playwright."
    )
    parser.add_argument(
        "--invoice-type",
        default="mensuelle",
        choices=("mensuelle", "ponctuelle", "annuelle"),
        help="Périodicité de facture choisie dans l'interface (défaut : mensuelle).",
    )
    parser.add_argument(
        "--video",
        metavar="DOSSIER",
        nargs="?",
        const=str(ROOT / "projet/tests-manuels/captures-video"),
        help=(
            "Enregistrer le parcours en vidéo (WebM) dans DOSSIER — fonctionne aussi sans "
            "écran, contrairement à --headed (défaut : projet/tests-manuels/captures-video)."
        ),
    )
    parser.add_argument(
        "--self-check", action="store_true", help="Contrôle statique sans PHP/MySQL/navigateur."
    )
    parser.add_argument(
        "--keep-db", action="store_true", help="Ne pas supprimer le schéma jetable (diagnostic)."
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help=(
            "Option historique sans effet : la périodicité par ligne et la facture détaillée "
            "sont vérifiées sans condition (sortie 3 supprimée)."
        ),
    )
    args = parser.parse_args()
    if args.admin and args.admin_via_sudo:
        parser.error("--admin et --admin-via-sudo sont exclusifs")

    if args.self_check:
        return self_check()

    php, mysql = shutil.which("php"), shutil.which("mysql")
    try:
        if not php or not mysql:
            raise BlockedPrerequisite("PHP CLI et client mysql requis; aucune ressource créée.")
        try:
            wrapped = ensure_display(args.headed, echo=note)
        except DisplayUnavailable as error:
            raise BlockedPrerequisite(
                f"--headed sans serveur graphique ({error}) : installez `xvfb` "
                "(`sudo apt install -y xvfb`) ou retirez --headed "
                "(headless par défaut); aucune ressource créée."
            ) from error
        if wrapped is not None:
            return wrapped
        try:
            from playwright.sync_api import sync_playwright
        except ImportError as error:
            raise BlockedPrerequisite(
                "Playwright requis dans un venv : python3 -m venv .venv-playwright && "
                ".venv-playwright/bin/pip install -e '.[browser-test]' && "
                ".venv-playwright/bin/python -m playwright install chromium"
            ) from error

        config = read_database_config(php)
        admin_cmd, admin_env = prepare_admin(args, config, mysql)
        host = os.getenv("DB_HOST", config["host"])
        port = os.getenv("DB_PORT", config["port"])
        dates = php_dates(php)

        video_dir = Path(args.video).expanduser().resolve() if args.video else None
        if video_dir is not None:
            video_dir.mkdir(parents=True, exist_ok=True)

        db = DisposableDB(admin_cmd, admin_env, mysql, host, port)
        process = None
        with tempfile.TemporaryDirectory(prefix="sae-first-order-") as tmp:
            runtime = Path(tmp)
            try:
                title(f"{CASE} — préparatifs (base jetable et serveur applicatif)")
                db.create()
                note(f"schéma jetable {db.name} / compte {db.user}")
                docroot = build_docroot(runtime)
                process, base = start_app(php, docroot, runtime, db)
                note(f"application servie sur {base} (front + API, base jetable)")
                if video_dir is not None:
                    note(f"enregistrement vidéo du parcours dans {video_dir}")
                offers = fetch_offers(base)
                note(f"catalogue : {len(offers)} offres actives")

                plans = {
                    "petite": choose_plan(offers, "petite"),
                    "grande": choose_plan(offers, "grande"),
                }
                clients = {
                    "petite": create_client(
                        db,
                        f"first-small-{db.name.rsplit('_', 1)[1]}@example.invalid",
                        "Première commande petite",
                    ),
                    "grande": create_client(
                        db,
                        f"first-large-{db.name.rsplit('_', 1)[1]}@example.invalid",
                        "Première commande grande",
                    ),
                }
                results: dict[str, dict] = {}
                with sync_playwright() as playwright:
                    browser = playwright.chromium.launch(
                        headless=not args.headed, slow_mo=args.slow_mo or 0
                    )
                    try:
                        for variant in ("petite", "grande"):
                            title(
                                f"{CASE} — première commande ({variant} : "
                                f"{plans[variant]['espace']['id']}, {plan_summary(plans[variant])})"
                            )
                            observations = run_journey(
                                browser,
                                base,
                                clients[variant],
                                plans[variant],
                                args.invoice_type,
                                CAPTURES,
                                video_dir,
                            )
                            check_cart_ui(observations)
                            check_quote_ui(observations)
                            check_confirmation_ui(observations)
                            check_dashboard_ui(observations, dates)
                            results[variant] = check_database(
                                db, clients[variant], plans[variant], args.invoice_type, dates
                            )
                            check_line_periodicity(observations)
                            results[variant]["invoice_lignes"] = check_invoice_detail(
                                db, observations
                            )
                            note(
                                "aucune boîte mail réelle n'est créée en mode simulation : "
                                f"{plans[variant]['mailboxes']} boîte(s) déclarée(s) dans "
                                "le service "
                                "espace et facturée(s) avec le mois d'hébergement"
                            )
                    finally:
                        browser.close()

                require(
                    "les deux tailles produisent deux montants distincts (prix selon "
                    "espace/SGBD/taille)",
                    results["petite"]["total_ht"] != results["grande"]["total_ht"],
                    f"{results['petite']['total_ht']} vs {results['grande']['total_ht']}",
                )
                title(f"{CASE} — bilan")
                for variant in ("petite", "grande"):
                    collect_printer(
                        {"plan": plans[variant], "client": clients[variant]},
                        results[variant],
                    )
                print()
                ok(
                    f"{CASE} — première commande vérifiée : un mois d'hébergement "
                    f"({plans['petite']['espace']['id']} puis {plans['grande']['espace']['id']}), "
                    "un mois de boîtes mail (incluses dans l'espace), réservation annuelle du/des "
                    "domaines, TVA 20 %, facture payée, PDF et tableau de bord à jour"
                )
            finally:
                stop_app(process)
                if args.keep_db:
                    warn(
                        f"schéma {db.name} conservé (--keep-db), à supprimer manuellement : "
                        f"mysql -h {db.host} -P {db.port} -u {db.user} -p {db.name}"
                        f" (mot de passe jetable : {db.password})"
                    )
                else:
                    db.close()
                    ok("schéma et compte SQL jetables supprimés")
        return 0
    except BlockedPrerequisite as error:
        # Prérequis manquant : orange, comme les autres états non exécutés de la suite.
        print(orange(f"BLOQUÉ {CASE} — {error}", sys.stderr), file=sys.stderr)
        return 2
    except (CheckFailure, OSError, subprocess.SubprocessError, json.JSONDecodeError) as error:
        print(red(f"ÉCHEC {CASE} — {error}"), file=sys.stderr)
        return 1
    except Exception as error:  # erreur inattendue : message lisible, pas de traceback brute
        print(red(f"ÉCHEC {CASE} — {type(error).__name__}: {error}"), file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print(
            f"INTERRUPTION {CASE} — arrêt demandé; nettoyage des ressources jetables.",
            file=sys.stderr,
        )
        return 130


if __name__ == "__main__":
    raise SystemExit(main())
