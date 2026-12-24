#!/usr/bin/env python3
"""Run safe tests and read-only network checks; render their real terminal output.

This script executes each listed command on the current VM. PNGs contain the
command's actual stdout/stderr and return code; matrix rows are never converted
into pretend terminal runs. Configuration sources are linked from
PREUVES_TERMINAL.md, not replayed through `cat`.

Run from the repository root:
  python3 projet/tests-manuels/generer_preuves_terminal.py

Optional target overrides:
  SAE_SERVER_IP=100.64.0.4 SAE_BASE_URL=http://dataminer.sae.fr python3 projet/tests-manuels/generer_preuves_terminal.py
"""
from __future__ import annotations

import argparse
import os
import shutil
import subprocess
from datetime import date
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
MANUAL = ROOT / "projet" / "tests-manuels"
UNIT_TESTS = ROOT / "tests" / "provisioning"
DEFAULT_OUT = MANUAL / "preuves-terminal" / f"{date.today().isoformat()}_execution"

# GNOME Terminal light palette (GNOME Terminal's GNOME 3.32 palette).
# Palette source: https://mail.gnome.org/archives/commits-list/2020-March/msg07314.html
BG = (255, 255, 255)
HEADER = (246, 245, 244)
BORDER = (192, 191, 188)
TEXT = (36, 31, 49)
BLUE = (28, 113, 216)
GREEN = (38, 162, 105)
RED = (192, 28, 40)
BROWN = (181, 131, 90)
MUTED = (94, 92, 100)
FONT_CANDIDATES = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
    "/usr/share/fonts/truetype/liberation2/LiberationMono-Regular.ttf",
    "/usr/share/fonts/truetype/freefont/FreeMono.ttf",
]

CONFIG_LINKS = [
    ("SQL initial", "../back/config/database.sql"),
    ("Migration domaine/offre annuelle", "../back/config/migrations/2026-12-22-domain-offer-annual.sql"),
    ("Migration console admin", "../back/migrations/20261220_admin_console.sql"),
    ("Migration notifications client", "../back/migrations/20261220_client_notifications.sql"),
    ("Migration factures/avoirs", "../back/migrations/20261222_facturation_avoirs.sql"),
    ("Règles de réécriture Apache", "../back/public/.htaccess"),
    ("Configuration Apache générée", "../../sae_provision/setup_server/apache.py"),
    ("Configuration DNS BIND générée", "../../sae_provision/setup_server/bind.py"),
    ("Configuration MariaDB générée", "../../sae_provision/setup_server/database.py"),
    ("Configuration des sauvegardes", "../../sae_provision/setup_server/backups.py"),
    ("Configuration mail", "../../sae_provision/setup_server/mail.py"),
    ("Configuration réseau", "../../sae_provision/setup_server/network.py"),
    ("Configuration sécurité", "../../sae_provision/setup_server/security.py"),
    ("Configuration ressources client", "../../sae_provision/customer_resources.py"),
    ("Configuration VM", "../../sae_vm/config.py"),
]


def load_font(size: int):
    for candidate in FONT_CANDIDATES:
        try:
            return ImageFont.truetype(candidate, size)
        except OSError:
            pass
    return ImageFont.load_default()


def wrap_output(text: str, font, draw: ImageDraw.ImageDraw, max_width: int) -> list[str]:
    lines: list[str] = []
    for original in text.splitlines() or [""]:
        if not original:
            lines.append("")
            continue
        words = original.split()
        line = ""
        for word in words:
            candidate = f"{line} {word}".strip()
            if draw.textlength(candidate, font=font) <= max_width:
                line = candidate
            else:
                if line:
                    lines.append(line)
                while draw.textlength(word, font=font) > max_width:
                    cut = max(1, int(len(word) * max_width / draw.textlength(word, font=font)))
                    lines.append(word[:cut])
                    word = word[cut:]
                line = word
        if line:
            lines.append(line)
    return lines


def render_pages(output: Path, key: str, command: str, transcript: str,
                 exit_code: int, prompt: str) -> list[Path]:
    width, margin, font_size, line_height = 1800, 38, 18, 29
    font = load_font(font_size)
    small = load_font(15)
    scratch = ImageDraw.Draw(Image.new("RGB", (1, 1), BG))
    content = wrap_output(transcript.rstrip() or "(aucune sortie)", font, scratch,
                          width - 2 * margin)
    chunk_size = 48
    chunks = [content[i:i + chunk_size] for i in range(0, len(content), chunk_size)] or [[]]
    images = []
    for page_no, lines in enumerate(chunks, 1):
        shell_line = f"{prompt} {command}" if page_no == 1 else f"{prompt} [suite de la sortie]"
        footer = (f"Code retour : {exit_code}" if page_no == len(chunks)
                  else "Suite de la sortie sur la page suivante")
        height = 63 + line_height + 3 + max(1, len(lines)) * line_height + 64
        image = Image.new("RGB", (width, height), BG)
        draw = ImageDraw.Draw(image)
        draw.rounded_rectangle((14, 12, width - 14, height - 12), radius=12,
                               fill=BG, outline=BORDER, width=2)
        draw.rounded_rectangle((15, 13, width - 15, 46), radius=11, fill=HEADER)
        draw.rectangle((15, 33, width - 15, 46), fill=HEADER)
        for x, color in [(36, RED), (58, BROWN), (80, GREEN)]:
            draw.ellipse((x - 6, 20, x + 6, 32), fill=color)
        y = 61
        draw.text((margin, y), shell_line, font=font, fill=BLUE)
        y += line_height + 3
        for line in lines:
            upper = line.upper()
            color = GREEN if upper.startswith(("OK:", "PASS:", "ALL SAFE", "SUCCESS")) else TEXT
            if upper.startswith(("FAIL:", "FAILED:", "ERROR:", "TRACEBACK")):
                color = RED
            draw.text((margin, y), line, font=font, fill=color)
            y += line_height
        draw.line((margin, y + 3, width - margin, y + 3), fill=(222, 221, 218), width=1)
        draw.text((margin, y + 13), footer, font=small,
                  fill=GREEN if exit_code == 0 else RED)
        image_path = output / f"{key}-{page_no:02d}.png"
        image.save(image_path, "PNG", optimize=True, dpi=(150, 150))
        images.append(image_path)
    return images


def execute(command: list[str], cwd: Path, env: dict[str, str]) -> tuple[str, int]:
    try:
        result = subprocess.run(command, cwd=cwd, env=env, stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT, text=True, errors="replace", check=False)
        return result.stdout, result.returncode
    except OSError as exc:
        return f"Impossible de démarrer la commande : {exc}", 127


def build_runs(python: str, server_ip: str, base_url: str) -> list[tuple[str, str, list[str], str]]:
    base_url = base_url.rstrip("/")
    return [
        ("tests", "Tests Python provisioning unitaires et dry-run",
         [python, "-m", "unittest", "discover", "-s", "tests/provisioning", "-p", "test_*.py", "-v"],
         "python3 -m unittest discover -s tests/provisioning -p 'test_*.py' -v"),
        ("interfaces", "Configuration réseau observée",
         ["ip", "-brief", "address"], "ip -brief address"),
        ("routes", "Table de routage observée",
         ["ip", "route"], "ip route"),
        ("ping-server", "Connectivité IP vers la VM serveur",
         ["ping", "-c", "3", "-W", "2", server_ip], f"ping -c 3 -W 2 {server_ip}"),
        ("tailscale-ping", "Connectivité Tailscale vers la VM serveur",
         ["tailscale", "ping", "--timeout=8s", server_ip], f"tailscale ping --timeout=8s {server_ip}"),
        ("dns", "Résolution locale du nom applicatif",
         ["getent", "ahostsv4", "dataminer.sae.fr"], "getent ahostsv4 dataminer.sae.fr"),
        ("http-home", "Réponse HTTP de la page d’accueil",
         ["curl", "--silent", "--show-error", "--output", "/dev/null", "--write-out", "HTTP %{http_code}\\n",
          "--connect-timeout", "5", "--max-time", "12", f"{base_url}/"],
         f"curl --silent --show-error --output /dev/null --write-out 'HTTP %{{http_code}}\\n' {base_url}/"),
        ("http-api", "Réponse HTTP de l’API offres (GET)",
         ["curl", "--silent", "--show-error", "--output", "/dev/null", "--write-out", "HTTP %{http_code}\\n",
          "--connect-timeout", "5", "--max-time", "12", f"{base_url}/api/offers"],
         f"curl --silent --show-error --output /dev/null --write-out 'HTTP %{{http_code}}\\n' {base_url}/api/offers"),
    ]


def write_markdown(manual: Path, image_map: list[tuple[str, str, list[Path], int]],
                   server_ip: str, base_url: str) -> Path:
    lines = [
        "# Preuves terminal — exécutions et configuration",
        "",
        "> Chaque PNG est rendu depuis stdout/stderr d’une commande réellement lancée sur la VM et affiche son code retour. Les pings, routes, DNS et HTTP sont des vérifications en lecture seule. Les configs sont liées aux sources du dépôt; aucun contenu de configuration n’est simulé avec `cat`.",
        "",
        f"Cible réseau : serveur `{server_ip}` ; URL applicative : `{base_url}`. Valeurs modifiables via `SAE_SERVER_IP` et `SAE_BASE_URL`.",
        "",
        "## Exécutions terminal",
        "",
    ]
    for key, title, images, result in image_map:
        lines.extend([f"### {title} — code retour {result}", ""])
        for image in images:
            rel = os.path.relpath(image, manual).replace(os.sep, "/")
            lines.extend([f"![{title}](./{rel})", ""])
    lines.extend(["## Fichiers de configuration — liens directs", ""])
    for label, href in CONFIG_LINKS:
        if (manual / href).resolve().exists():
            lines.append(f"- [{label}](<{href}>)")
    lines.extend([
        "",
        "## Portée",
        "",
        "La suite Python est unitaire/dry-run. `ping`, `tailscale ping`, `getent` et les requêtes HTTP GET vérifient la connectivité observée lors de cette exécution; ils ne valident pas le provisioning d’une ressource cliente ni une livraison Internet.",
        "",
    ])
    target = manual / "PREUVES_TERMINAL.md"
    target.write_text("\n".join(lines), encoding="utf-8")
    return target


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUT,
                        help="dossier des PNG; défaut preuves-terminal/<date>_execution")
    args = parser.parse_args()
    if not UNIT_TESTS.is_dir():
        parser.error(f"suite provisioning introuvable : {UNIT_TESTS}")
    python = shutil.which("python3")
    if not python:
        parser.error("python3 est requis")

    server_ip = os.environ.get("SAE_SERVER_IP", "100.64.0.4")
    base_url = os.environ.get("SAE_BASE_URL", "http://dataminer.sae.fr")
    prompt = os.environ.get("SAE_TERMINAL_PROMPT", "pj509414@univ-client-vm-sae$")
    runs = build_runs(python, server_ip, base_url)
    env = os.environ.copy()
    env["PYTHONUNBUFFERED"] = "1"
    env["PYTHONPATH"] = str(ROOT) + (os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")

    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    for old in output.glob("*.png"):
        old.unlink()

    image_map: list[tuple[str, str, list[Path], int]] = []
    for key, label, command, display in runs:
        print(f"Exécution réelle : {display}", flush=True)
        transcript, exit_code = execute(command, ROOT, env)
        images = render_pages(output, key, display, transcript, exit_code, prompt)
        image_map.append((key, label, images, exit_code))
        print(f"  PNG : {len(images)} | code retour : {exit_code}", flush=True)

    markdown = write_markdown(MANUAL, image_map, server_ip, base_url)
    print(f"Markdown : {markdown.relative_to(ROOT)}")
    return 0 if all(result == 0 for _, _, _, result in image_map) else 1


if __name__ == "__main__":
    raise SystemExit(main())
