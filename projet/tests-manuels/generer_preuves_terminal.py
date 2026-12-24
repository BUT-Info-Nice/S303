#!/usr/bin/env python3
"""Execute the repository's safe provisioning test suite and render its real output.

No recorded matrix rows are replayed or restyled as execution results. This
program runs one existing, non-live suite and captures its actual stdout,
stderr, and exit code. Configuration files are linked from PREUVES_TERMINAL.md,
not copied into fake `cat` transcripts.

Run from the repository root (Pillow required):
  python3 projet/tests-manuels/generer_preuves_terminal.py
Optional:
  python3 projet/tests-manuels/generer_preuves_terminal.py --output /path/to/pngs
  SAE_TERMINAL_PROMPT='pj509414@univ-server-vm-sae$' python3 projet/tests-manuels/generer_preuves_terminal.py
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
# Background #FFFFFF, foreground #241F31, blue #1C71D8, green #26A269,
# red #C01C28, brown #B5835A, light grey #DEDDDA.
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
                # Preserve long tokens (paths, test names) but break them to fit.
                while draw.textlength(word, font=font) > max_width:
                    cut = max(1, int(len(word) * max_width / draw.textlength(word, font=font)))
                    lines.append(word[:cut])
                    word = word[cut:]
                line = word
        if line:
            lines.append(line)
    return lines


def render_terminal_pages(output: Path, command: str, transcript: str, exit_code: int,
                          prompt: str) -> list[Path]:
    width, margin, font_size, line_height = 1800, 38, 18, 29
    font = load_font(font_size)
    small = load_font(15)
    shell_line = f"{prompt} {command}"
    scratch = Image.new("RGB", (1, 1), BG)
    scratch_draw = ImageDraw.Draw(scratch)
    content = wrap_output(transcript.rstrip() or "(aucune sortie)", font, scratch_draw,
                          width - 2 * margin)
    # Split long test logs into terminal-sized pages; no invented run banners.
    page_lines = 48
    pages = [content[i:i + page_lines] for i in range(0, len(content), page_lines)] or [[]]
    results: list[Path] = []
    for index, lines in enumerate(pages, 1):
        show_command = index == 1
        footer = f"Processus terminé — code retour {exit_code}." if index == len(pages) else "Suite du résultat dans la page suivante."
        height = 63 + (1 if show_command else 0) * line_height + max(1, len(lines)) * line_height + 64
        image = Image.new("RGB", (width, height), BG)
        draw = ImageDraw.Draw(image)
        # GNOME-like light header bar; deliberately no title/banner text.
        draw.rounded_rectangle((14, 12, width - 14, height - 12), radius=12,
                               fill=BG, outline=BORDER, width=2)
        draw.rounded_rectangle((15, 13, width - 15, 46), radius=11, fill=HEADER)
        draw.rectangle((15, 33, width - 15, 46), fill=HEADER)
        for x, color in [(36, RED), (58, BROWN), (80, GREEN)]:
            draw.ellipse((x - 6, 26 - 6, x + 6, 26 + 6), fill=color)
        y = 61
        if show_command:
            draw.text((margin, y), shell_line, font=font, fill=BLUE)
            y += line_height + 3
        for line in lines:
            fill = TEXT
            upper = line.upper()
            if upper.startswith(("OK:", "PASS:", "ALL SAFE", "SUCCESS")):
                fill = GREEN
            elif upper.startswith(("FAIL:", "FAILED:", "ERROR:", "TRACEBACK")):
                fill = RED
            draw.text((margin, y), line, font=font, fill=fill)
            y += line_height
        draw.line((margin, y + 3, width - margin, y + 3), fill=(222, 221, 218), width=1)
        footer_color = GREEN if exit_code == 0 else RED
        draw.text((margin, y + 13), footer, font=small, fill=footer_color)
        file = output / f"terminal-{index:02d}.png"
        file.parent.mkdir(parents=True, exist_ok=True)
        image.save(file, "PNG", optimize=True, dpi=(150, 150))
        results.append(file)
    return results


def write_markdown(manual: Path, images: list[Path], exit_code: int) -> Path:
    lines = [
        "# Preuves terminal — configuration et exécution",
        "",
        "> Les PNG montrent la sortie stdout/stderr réelle de la suite sûre lancée par le programme, avec son code retour. Aucune ligne de la matrice CSV n’est présentée comme une nouvelle exécution. Les configurations sont des liens vers les sources du dépôt; aucun `cat` de configuration n’est simulé.",
        "",
        "## Exécution",
        "",
        "Commande lancée par le programme : `python3 -m unittest discover -s tests/provisioning -p 'test_*.py' -v`.",
        "Cette capture couvre uniquement les tests Python unitaires/dry-run. Les contrôles de configuration/services sur VM ne sont pas inclus par défaut; ils nécessitent le helper de laboratoire et sont séparés de cette suite.",
        f"Code retour de cette exécution : **{exit_code}**.",
        "",
    ]
    for i, image in enumerate(images, 1):
        rel = os.path.relpath(image, manual).replace(os.sep, "/")
        lines.extend([f"### Exécution terminal — page {i}", "", f"![Sortie réelle de la suite sûre — page {i}](./{rel})", ""])
    lines.extend(["## Configurations et définitions — sources du dépôt", ""])
    for label, href in CONFIG_LINKS:
        target = (manual / href).resolve()
        if target.exists():
            lines.append(f"- [{label}](<{href}>)")
    lines.append("")
    destination = manual / "PREUVES_TERMINAL.md"
    destination.write_text("\n".join(lines), encoding="utf-8")
    return destination


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUT,
                        help="dossier pour les captures PNG (défaut : preuves-terminal/<date>_execution)")
    args = parser.parse_args()

    if not UNIT_TESTS.is_dir():
        parser.error(f"suite de tests provisioning introuvable : {UNIT_TESTS}")
    python = shutil.which("python3")
    if not python:
        parser.error("python3 est requis")

    prompt = os.environ.get("SAE_TERMINAL_PROMPT", "pj509414@univ-server-vm-sae$")
    command = [python, "-m", "unittest", "discover", "-s", "tests/provisioning", "-p", "test_*.py", "-v"]
    display_command = "python3 -m unittest discover -s tests/provisioning -p 'test_*.py' -v"
    env = os.environ.copy()
    env["PYTHONUNBUFFERED"] = "1"
    env["PYTHONPATH"] = str(ROOT) + (os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")

    print(f"Exécution réelle : {display_command}", flush=True)
    print("Suite sûre uniquement; l’option --live n’est pas utilisée.", flush=True)
    try:
        completed = subprocess.run(command, cwd=ROOT, env=env, stdout=subprocess.PIPE,
                                   stderr=subprocess.STDOUT, text=True, errors="replace", check=False)
        transcript = completed.stdout
        exit_code = completed.returncode
    except OSError as exc:
        transcript = f"Impossible de démarrer la commande : {exc}"
        exit_code = 127

    out = args.output.resolve()
    # Clear only previous PNG pages from this exact output folder to avoid stale pages.
    out.mkdir(parents=True, exist_ok=True)
    for old in out.glob("terminal-*.png"):
        old.unlink()
    images = render_terminal_pages(out, display_command, transcript, exit_code, prompt)
    markdown = write_markdown(MANUAL, images, exit_code)
    print(f"Captures PNG : {len(images)} (sortie réelle; code retour {exit_code})")
    print(f"Markdown avec liens de configuration : {markdown.relative_to(ROOT)}")
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
