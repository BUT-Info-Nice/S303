#!/usr/bin/env python3
"""Build an auditable terminal-style digest from recorded test reports.

IMPORTANT: This script DOES NOT execute or replay the tests. It renders the
results already recorded in MATRICE_EXECUTION.csv and labels every PNG as a
generated transcription, never as an original screenshot/log.

Usage:
  python projet/tests-manuels/generer_preuves_terminal.py
  python projet/tests-manuels/generer_preuves_terminal.py --output /path/to/evidence
Requires Pillow for PNG output: python -m pip install Pillow
"""
from __future__ import annotations

import argparse
import csv
import math
from collections import Counter, defaultdict
from pathlib import Path
import textwrap

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
MANUAL = ROOT / "projet" / "tests-manuels"
MATRIX = MANUAL / "MATRICE_EXECUTION.csv"
DEFAULT_OUT = MANUAL / "preuves-terminal" / "2026-12-20_synthese"

# The requested terminal identity is rendered as a prompt, not a fake app title.
GROUPS = [
    ("01-deploiement-web", "client-vm", ["DEP", "WEB", "PAGE"]),
    ("02-catalogue-domaines", "client-vm", ["CAT", "DOM"]),
    ("03-auth-panier", "server-vm", ["AUTH", "CART"]),
    ("04-commande-client", "server-vm", ["ORD", "CLI"]),
    ("05-factures-admin", "server-vm", ["FACT", "ADMIN"]),
    ("06-messagerie-sauvegarde", "host", ["MAIL", "BACKUP"]),
    ("07-non-fonctionnel", "client-vm", ["NF"]),
    ("08-regression", "server-vm", ["REG"]),
]
PROMPTS = {
    "client-vm": "pj509414@univ-client-vm-sae$",
    "server-vm": "pj509414@univ-server-vm-sae$",
    "host": "pj509414@univ-host-sae$",
}
# GNOME Terminal light palette (GNOME 3.32 icon palette):
# background #FFFFFF, foreground #241F31; ANSI blue #1C71D8,
# green #26A269, red #C01C28, brown #B5835A, light gray #DEDDDA.
# Source: https://mail.gnome.org/archives/commits-list/2020-March/msg07314.html
BG = (255, 255, 255)
PANEL = (255, 255, 255)
HEADER = (246, 245, 244)
BORDER = (192, 191, 188)
TEXT = (36, 31, 49)
BLUE = (28, 113, 216)
GREEN = (38, 162, 105)
AMBER = (181, 131, 90)
MUTED = (94, 92, 100)
RED = (192, 28, 40)
FONT_PATHS = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
    "/usr/share/fonts/truetype/liberation2/LiberationMono-Regular.ttf",
]


def load_font(size: int):
    for path in FONT_PATHS:
        try:
            return ImageFont.truetype(path, size)
        except OSError:
            continue
    return ImageFont.load_default()


def load_rows():
    with MATRIX.open(encoding="utf-8-sig", newline="") as source:
        rows = list(csv.DictReader(source, delimiter=";"))
    required = {"ID", "Statut", "Resultat_reel", "Anomalie", "Testeur", "Date"}
    if not rows or not required.issubset(rows[0]):
        raise SystemExit(f"Matrice absente ou colonnes requises manquantes: {MATRIX}")
    return rows


def wrap_record(row: dict[str, str], width: int = 124) -> list[str]:
    result = " ".join((row.get("Resultat_reel") or "").split())
    anomaly = " ".join((row.get("Anomalie") or "").split())
    source = " ".join((row.get("Testeur") or "").split())
    line = f"{row.get('ID','?'):<10} {row.get('Statut','?'):<12} {result}"
    if source:
        line += f" | source: {source}"
    if anomaly:
        line += f" | réserve: {anomaly}"
    return textwrap.wrap(line, width=width, subsequent_indent="             ",
                         break_long_words=False, break_on_hyphens=False) or [line]


def render_page(path: Path, title: str, prompt_key: str, rows: list[dict[str, str]],
                page: int, pages: int, status_counts: Counter):
    width, margin, font_size, line_height = 1800, 42, 19, 31
    prompt = f"{PROMPTS[prompt_key]} python projet/tests-manuels/generer_preuves_terminal.py"
    body = []
    for row in rows:
        body.extend(wrap_record(row))
        body.append("")
    font = load_font(font_size)
    footer = "Transcription générée depuis MATRICE_EXECUTION.csv — aucun test rejoué."
    body_height = sum(line_height // 2 if not line.strip() else line_height for line in body)
    height = 64 + line_height + 6 + body_height + 3 + 12 + 20 + 42
    image = Image.new("RGB", (width, height), BG)
    draw = ImageDraw.Draw(image)
    # Minimal GNOME Terminal-like header bar, intentionally without a banner/title.
    draw.rounded_rectangle((16, 14, width - 16, height - 14), radius=12,
                           fill=PANEL, outline=BORDER, width=2)
    draw.rounded_rectangle((17, 15, width - 17, 46), radius=11, fill=HEADER)
    draw.rectangle((17, 34, width - 17, 46), fill=HEADER)
    for x, color in [(38, (192, 28, 40)), (60, (181, 131, 90)), (82, (38, 162, 105))]:
        draw.ellipse((x - 6, 27 - 6, x + 6, 27 + 6), fill=color)

    y = 64
    draw.text((margin, y), prompt, font=font, fill=BLUE)
    y += line_height + 6
    for line in body:
        if line.strip() == "":
            y += line_height // 2
            continue
        if not line.startswith(" "):
            fields = line.split(maxsplit=2)
        else:
            fields = []
        if len(fields) == 3 and fields[1] == "Réussi":
            case_id, status, result = fields
            draw.text((margin, y), case_id, font=font, fill=BLUE)
            x = margin + int(draw.textlength(case_id + "   ", font=font))
            draw.text((x, y), status, font=font, fill=GREEN)
            x += int(draw.textlength(status + "   ", font=font))
            draw.text((x, y), result, font=font,
                      fill=RED if " | réserve:" in result else TEXT)
        else:
            fill = RED if "réserve:" in line else TEXT
            draw.text((margin, y), line, font=font, fill=fill)
        y += line_height
    draw.line((margin, y + 3, width - margin, y + 3), fill=(222, 221, 218), width=1)
    draw.text((margin, y + 12), footer, font=load_font(16), fill=MUTED)
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path, format="PNG", optimize=True, dpi=(150, 150))


def build(output: Path):
    rows = load_rows()
    by_prefix = defaultdict(list)
    for row in rows:
        prefix = (row.get("ID") or "").split("-", 1)[0]
        by_prefix[prefix].append(row)

    all_text = [
        "SYNTHÈSE DES RÉSULTATS DE TERMINAL — TRANSCRIPTION PROGRAMMATIQUE",
        "Les tests n’ont pas été relancés par ce programme. Les résultats ci-dessous sont ceux consignés dans la matrice.",
        f"Matrice: {MATRIX.relative_to(ROOT)}",
        f"Nombre de cas: {len(rows)}",
        "",
    ]
    index = []
    image_total = 0
    for folder, prompt_key, prefixes in GROUPS:
        group_rows = [row for prefix in prefixes for row in by_prefix.get(prefix, [])]
        group_rows.sort(key=lambda item: item.get("ID", ""))
        counts = Counter(row.get("Statut", "Non renseigné") for row in group_rows)
        index.append((folder, len(group_rows), counts))
        all_text.extend([
            "=" * 110,
            f"{folder} | prompt affiché: {PROMPTS[prompt_key]}",
            f"Modules: {', '.join(prefixes)} | cas: {len(group_rows)} | " +
            ", ".join(f"{k}={v}" for k, v in sorted(counts.items())),
            "=" * 110,
        ])
        for row in group_rows:
            all_text.extend(wrap_record(row, width=220))
        all_text.append("")

        target = output / folder
        target.mkdir(parents=True, exist_ok=True)
        # Keep each category far below the 20-file folder limit.
        chunk_size = 24
        pages = max(1, math.ceil(len(group_rows) / chunk_size))
        for page in range(pages):
            batch = group_rows[page * chunk_size:(page + 1) * chunk_size]
            image_path = target / f"terminal-{page + 1:02d}.png"
            render_page(image_path, "+".join(prefixes), prompt_key, batch,
                        page + 1, pages, Counter(r.get("Statut", "") for r in batch))
            image_total += 1
        # A short source note accompanies each category, never more than 20 files.
        (target / "SOURCE.txt").write_text(
            "Transcription générée depuis MATRICE_EXECUTION.csv. "
            "Ce fichier n'est ni une capture originale de run ni la preuve d'un nouveau test.\n",
            encoding="utf-8",
        )

    output.mkdir(parents=True, exist_ok=True)
    (output / "00-resultats-complets.txt").write_text("\n".join(all_text), encoding="utf-8")
    index_text = [
        "PREUVES TERMINAL — INVENTAIRE",
        "PNG: rendus programmatiquement des résultats consignés, pas des screenshots originaux.",
        f"Source: {MATRIX.relative_to(ROOT)} | total cas: {len(rows)} | PNG: {image_total}",
        "",
    ]
    for folder, n, counts in index:
        index_text.append(f"{folder}: {n} cas — " + ", ".join(f"{k}={v}" for k, v in sorted(counts.items())))
    (output / "INDEX.txt").write_text("\n".join(index_text) + "\n", encoding="utf-8")

    print("SYNTHÈSE TERMINAL — TRANSCRIPTION DES RÉSULTATS CONSIGNÉS")
    print("Aucun test n'a été exécuté ou rejoué par ce générateur.")
    print(f"Source: {MATRIX.relative_to(ROOT)} | cas: {len(rows)} | images PNG: {image_total}")
    for folder, n, counts in index:
        print(f"{folder}: {n} cas | " + ", ".join(f"{k}={v}" for k, v in sorted(counts.items())))
    print(f"Sortie: {output.relative_to(ROOT) if output.is_relative_to(ROOT) else output}")
    print("Prompt graphique: pj509414@univ-<client|server>-<vm|host>-sae$")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args()
    build(args.output.resolve())


if __name__ == "__main__":
    main()
