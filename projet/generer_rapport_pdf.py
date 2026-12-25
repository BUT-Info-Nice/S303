#!/usr/bin/env python3
"""Generate the SAÉ report PDF with WeasyPrint from its Markdown source.

Run from any working directory:
  .venv-weasyprint/bin/python projet/generer_rapport_pdf.py

The WeasyPrint runtime needs Pango/Cairo libraries; see projet/sysenv/README.md.
"""
from __future__ import annotations

import argparse
import html
import re
from pathlib import Path

import markdown

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "projet" / "RAPPORT_SAE_S303.md"
OUTPUT = ROOT / "projet" / "RAPPORT_SAE_S303.pdf"
HTML_PREVIEW = ROOT / "projet" / "RAPPORT_SAE_S303.preview.html"

MARKDOWN_EXTENSIONS = ["tables", "fenced_code", "toc", "attr_list", "sane_lists"]
MARKDOWN_EXTENSION_CONFIGS = {
    "toc": {"title": "", "toc_depth": "1-3", "permalink": False},
}


def anchor_for_number(number: str) -> str:
    return "ref-" + number.replace(".", "-")


def link_cross_references(line: str) -> str:
    """Link chapter/section/appendix references without changing inline code."""
    pieces = re.split(r"(`[^`]*`)", line)
    for index in range(0, len(pieces), 2):
        text = pieces[index]

        def ref(number: str) -> str:
            return f"[{number}](#{anchor_for_number(number)})"

        text = re.sub(
            r"\b(chapitres?)\s+(\d+)\s+(et|,)\s+(\d+)\b",
            lambda m: f"{m.group(1)} {ref(m.group(2))} {m.group(3)} {ref(m.group(4))}",
            text,
            flags=re.IGNORECASE,
        )
        text = re.sub(
            r"\b(chapitre|chapitres|section|sections)\s+(\d+(?:\.\d+)*)",
            lambda m: f"{m.group(1)} {ref(m.group(2))}",
            text,
            flags=re.IGNORECASE,
        )
        text = re.sub(
            r"\b(annexe|annexes)\s+([A-H])\b",
            lambda m: f"{m.group(1)} [{m.group(2)}](#annexe-{m.group(2).upper()})",
            text,
            flags=re.IGNORECASE,
        )
        pieces[index] = text
    return "".join(pieces)


def heading_with_anchor(line: str) -> str:
    match = re.match(r"^(#{1,6})\s+(.+?)\s*$", line)
    if not match:
        return line
    marks, title = match.groups()
    number = re.match(r"^(\d+(?:\.\d+)*)\b", title)
    if number:
        anchor = anchor_for_number(number.group(1))
        return f"{marks} {title} {{#{anchor}}}"
    appendix = re.match(r"^Annexe\s+([A-H])\b", title, re.IGNORECASE)
    if appendix:
        return f"{marks} {title} {{#annexe-{appendix.group(1).upper()}}}"
    return line


def process_figures(lines: list[str]) -> tuple[list[str], list[tuple[str, str]]]:
    """Convert Markdown image + caption pairs to semantic figures and collect a list."""
    output: list[str] = []
    figure_entries: list[tuple[str, str]] = []
    index = 0
    cursor = 0
    image_pattern = re.compile(r"^!\[([^\]]*)\]\(([^)]+)\)\s*$")
    while cursor < len(lines):
        image_match = image_pattern.match(lines[cursor].strip())
        if not image_match:
            output.append(lines[cursor])
            cursor += 1
            continue
        alt, target = image_match.groups()
        index += 1
        figure_id = f"figure-{index}"
        caption = alt
        if cursor + 1 < len(lines):
            possible_caption = lines[cursor + 1].strip()
            if possible_caption.startswith("*") and possible_caption.endswith("*"):
                caption = possible_caption.strip("*").strip()
                cursor += 1
        safe_alt = html.escape(alt, quote=True)
        safe_target = html.escape(target, quote=True)
        safe_caption = html.escape(caption)
        output.extend([
            "",
            f'<figure id="{figure_id}"><img src="{safe_target}" alt="{safe_alt}">',
            f'<figcaption>{safe_caption}</figcaption></figure>',
            "",
        ])
        figure_entries.append((figure_id, caption))
        cursor += 1
    return output, figure_entries


def extract_report_body(source: str) -> tuple[str, list[tuple[str, str]]]:
    lines = source.splitlines()
    start = next((i for i, line in enumerate(lines) if line.strip() == "## Remerciements"), 0)
    end = next((i for i in range(start, len(lines)) if lines[i].strip() == "## Fin du rapport"), len(lines))
    body_lines = lines[start:end]

    # Add stable IDs to numbered and annex headings; turn cross-references into links.
    transformed: list[str] = []
    in_fence = False
    for line in body_lines:
        if line.strip().startswith("```"):
            in_fence = not in_fence
            transformed.append(line)
            continue
        if not in_fence:
            line = heading_with_anchor(line)
            line = link_cross_references(line)
        transformed.append(line)

    transformed, figures = process_figures(transformed)
    return "\n".join(transformed), figures


def make_figure_list(entries: list[tuple[str, str]]) -> str:
    if not entries:
        return '<p class="empty-figure-list">Aucune figure illustrée dans cette édition.</p>'
    rows = []
    for figure_id, caption in entries:
        rows.append(
            f'<li><a href="#{figure_id}"><span class="figure-label">{html.escape(caption)}</span>'
            f'<span class="page-number" data-target="#{figure_id}"></span></a></li>'
        )
    return '<ol class="figure-list">' + "".join(rows) + "</ol>"


def report_css() -> str:
    return r"""
@font-face { font-family: "DejaVu Sans"; src: url("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"); }
@font-face { font-family: "DejaVu Sans"; font-weight: 700; src: url("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"); }
@font-face { font-family: "DejaVu Mono"; src: url("/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"); }
:root { --navy:#14283f; --blue:#2867a8; --ink:#202833; --muted:#667085; --pale:#edf3f8; --line:#d8e1ea; }
* { box-sizing: border-box; }
html { font-family:"DejaVu Sans", sans-serif; color:var(--ink); font-size:9.2pt; line-height:1.48; }
body { margin:0; }
@page {
  size:A4; margin:22mm 22mm 20mm 24mm;
  @top-left { content: element(running-header); }
  @bottom-left { content:"Rapport de projet — décembre 2026"; color:#667085; font-size:7.5pt; }
  @bottom-right { content:counter(page); color:#667085; font-size:8pt; }
}
@page cover { size:A4; margin:0; @top-left{content:none} @bottom-left{content:none} @bottom-right{content:none} }
@page guard { size:A4; margin:0; @top-left{content:none} @bottom-left{content:none} @bottom-right{content:none} }
@page titlepage { size:A4; margin:0; @top-left{content:none} @bottom-left{content:none} @bottom-right{content:none} }
.cover { page:cover; height:297mm; padding:30mm 25mm 22mm; position:relative; page-break-after:always; color:#14283f; }
.cover::before { content:""; position:absolute; inset:0 0 auto; height:20mm; background:#14283f; border-bottom:2mm solid #2867a8; }
.cover-top { margin-top:11mm; color:#2867a8; font-size:9pt; font-weight:700; letter-spacing:.08em; }
.cover h1 { margin:32mm 0 5mm; font-size:39pt; line-height:1.04; color:#14283f; }
.cover .subtitle { max-width:145mm; color:#2867a8; font-size:15pt; line-height:1.42; }
.cover-card { margin-top:17mm; padding:8mm; background:#edf3f8; border-left:3px solid #2867a8; display:grid; grid-template-columns:26mm 1fr 24mm 1fr; gap:6mm 3mm; align-items:center; }
.cover-card strong { color:#14283f; font-size:9pt; }
.cover-card span { color:#14283f; font-size:8.5pt; }
.cover-meta { margin-top:12mm; border-collapse:collapse; width:100%; }
.cover-meta td { padding:5mm 2mm; border-bottom:.4pt solid #e2e8f0; }
.cover-meta td:first-child { width:31mm; color:#14283f; font-size:8.5pt; font-weight:700; }
.cover-meta td:last-child { color:#202833; font-size:8.5pt; }
.cover-line { margin-top:10mm; color:#667085; font-size:8pt; }
.guard { page:guard; height:297mm; page-break-after:always; }
.title-page { page:titlepage; height:297mm; padding:30mm 20mm; display:flex; flex-direction:column; align-items:center; text-align:center; page-break-after:always; }
.title-eyebrow { margin:0 0 20mm; color:#2867a8; font-weight:700; font-size:13pt; letter-spacing:.04em; }
.title-page h1 { margin:0 0 8mm; color:#14283f; font-size:34pt; line-height:1.14; }
.title-page .subtitle { color:#2867a8; font-size:15pt; line-height:1.45; }
.title-page .people { margin-top:18mm; font-size:10pt; line-height:1.8; }
.title-page .date { margin-top:18mm; color:#2867a8; font-size:10pt; }
.running-header { position:running(running-header); color:#667085; font-size:7.5pt; border-bottom:.4pt solid #d9e1ea; width:100%; padding-bottom:3mm; }
.front-section { page-break-before:always; }
.front-section h1 { margin:0 0 7mm; color:#14283f; font-size:20pt; }
#table-of-contents ul { list-style:none; margin:0; padding-left:0; }
#table-of-contents ul ul { padding-left:5mm; }
#table-of-contents li { margin:1.7mm 0; }
#table-of-contents a, .figure-list a { color:inherit; text-decoration:none; display:flex; gap:2mm; align-items:baseline; }
#table-of-contents a::after, .figure-list a::after { content:leader("."); flex:1; color:#9aa8b7; }
#table-of-contents a::after { content:leader(".") " " target-counter(attr(href), page); color:#667085; }
.figure-list a::after { content:leader(".") " " target-counter(attr(href), page); color:#667085; }
.figure-list { list-style:none; padding:0; margin:0; }
.figure-list li { margin:2mm 0; }
#table-of-contents ul ul li { font-size:8.2pt; color:#667085; }
main.report { page-break-before:always; }
h1,h2,h3,h4 { break-after:avoid; color:var(--navy); line-height:1.25; }
h1 { font-size:18pt; margin:11mm 0 5mm; }
h2 { font-size:13pt; color:var(--blue); margin:8mm 0 3mm; }
h3 { font-size:10.5pt; margin:5mm 0 2mm; }
p { margin:0 0 3mm; text-align:left; orphans:3; widows:3; }
strong { color:#14283f; }
a { color:#2867a8; text-decoration:underline; }
code { font-family:"DejaVu Mono",monospace; font-size:8.2pt; color:#2e3338; background:#ebedf0; border:.6pt solid #d2d6db; border-radius:3pt; padding:.6pt 2.4pt; }
pre { white-space:pre-wrap; overflow-wrap:anywhere; padding:4mm; margin:3mm 0 4mm; color:#202833; background:#edf3f8; border:.6pt solid #d4dfe9; border-radius:3pt; font:7.5pt/1.4 "DejaVu Mono",monospace; break-inside:avoid; }
pre code { border:0; padding:0; background:transparent; color:inherit; font-size:inherit; }
ul { list-style:none; padding-left:5mm; margin:2mm 0 3mm; }
ul > li { position:relative; margin:1.1mm 0; }
ul > li::before { content:"–"; position:absolute; left:-4mm; color:#2867a8; }
ol { padding-left:7mm; margin:2mm 0 3mm; }
li { margin:1mm 0; }
table { width:100%; border-collapse:collapse; margin:3mm 0 5mm; font-size:7.7pt; line-height:1.35; break-inside:auto; }
thead { display:table-header-group; }
th { background:#edf3f8; color:#14283f; font-weight:700; text-align:left; }
th,td { border:.5pt solid #d8e0e8; padding:1.6mm 1.8mm; vertical-align:top; }
tr { break-inside:avoid; }
figure { margin:4mm auto 6mm; text-align:center; break-inside:avoid; }
figure img { display:block; max-width:100%; max-height:150mm; object-fit:contain; margin:0 auto 2mm; }
figcaption { color:#667085; font-size:8pt; line-height:1.35; }
blockquote { margin:3mm 0; padding:2mm 4mm; color:#667085; border-left:2px solid #2867a8; }
hr { border:0; border-top:.6pt solid #d8e1ea; margin:5mm 0; }
.end-page { page-break-before:always; min-height:180mm; display:flex; align-items:center; justify-content:center; flex-direction:column; color:#14283f; text-align:center; }
.end-page h1 { font-size:24pt; }
"""


def render_html(source: str) -> str:
    markdown_text, figures = extract_report_body(source)
    parser = markdown.Markdown(
        extensions=MARKDOWN_EXTENSIONS,
        extension_configs=MARKDOWN_EXTENSION_CONFIGS,
    )
    body_html = parser.convert(markdown_text)
    toc_html = parser.toc

    # Titles and metadata are the declared facts from the report, not parsed from prose.
    figure_html = make_figure_list(figures)
    return f"""<!doctype html>
<html lang="fr"><head><meta charset="utf-8"><title>Rapport SAÉ S3.03 — Société DataMining</title>
<style>{report_css()}</style></head><body>
<section class="cover">
  <div class="cover-top">BUT INFORMATIQUE&nbsp;&nbsp;/&nbsp;&nbsp;SEMESTRE 3</div>
  <h1>Société<br>DataMining</h1>
  <p class="subtitle">Conception, réalisation et validation d'une application Web et de son laboratoire</p>
  <div class="cover-card">
    <strong>SAÉ</strong><span>S3.03</span><strong>FORMAT</strong><span>Individuel ou en groupe</span>
    <strong>PARCOURS</strong><span>BUT Informatique · S3</span><strong>ANNÉE</strong><span>2026–2027</span>
  </div>
  <table class="cover-meta"><tbody>
    <tr><td>ÉTUDIANT</td><td>Johan Polsinelli</td></tr>
    <tr><td>GROUPE</td><td>3</td></tr>
    <tr><td>ENCADRANT</td><td>Erol Acundeger</td></tr>
    <tr><td>ÉDITION</td><td>Décembre 2026</td></tr>
  </tbody></table>
  <p class="cover-line">PHP MVC · API JSON · MariaDB · Apache · Virtualisation · Tailscale / TLS</p>
</section>
<div class="guard"></div>
<section class="title-page">
  <p class="title-eyebrow">PAGE DE TITRE</p>
  <h1>Rapport de projet<br>Société DataMining</h1>
  <p class="subtitle">SAÉ S3.03 · Développement d'une application Web et de son infrastructure de laboratoire</p>
  <p class="people">Johan Polsinelli · Groupe 3<br>Encadrant : Erol Acundeger<br>Projet réalisé seul par Johan Polsinelli</p>
  <p class="date">BUT Informatique · Semestre 3<br>Décembre 2026</p>
</section>
<div class="running-header">SAÉ S3.03&nbsp;&nbsp;|&nbsp;&nbsp;Société DataMining</div>
<section class="front-section"><h1>Sommaire</h1><nav id="table-of-contents">{toc_html}</nav></section>
<section class="front-section"><h1>Table des figures</h1>{figure_html}</section>
<main class="report">{body_html}</main>
<section class="end-page"><h1>FIN DU RAPPORT</h1><p>SAÉ S3.03 · Société DataMining</p><p>Les annexes, matrices et preuves sources restent disponibles dans le dépôt du projet.</p></section>
</body></html>"""


def main() -> None:
    parser = argparse.ArgumentParser(description="Générer le rapport SAÉ en PDF avec WeasyPrint")
    parser.add_argument("--html-preview", action="store_true", help="Écrire l'HTML paginé sans lancer WeasyPrint")
    args = parser.parse_args()

    if not SOURCE.exists():
        raise SystemExit(f"Markdown source missing: {SOURCE}")
    html_doc = render_html(SOURCE.read_text(encoding="utf-8"))
    if args.html_preview:
        HTML_PREVIEW.write_text(html_doc, encoding="utf-8")
        print(f"HTML de prévisualisation généré : {HTML_PREVIEW.relative_to(ROOT)}")
        return

    try:
        from weasyprint import HTML
    except Exception as exc:
        raise SystemExit(
            "WeasyPrint ne peut pas démarrer. Installez les dépendances natives Pango/Cairo avec "
            "projet/sysenv/setup-debian.sh, puis réessayez.\nDétail: " + str(exc)
        ) from exc

    HTML(string=html_doc, base_url=SOURCE.parent.as_uri() + "/").write_pdf(str(OUTPUT))
    print(f"PDF généré avec WeasyPrint : {OUTPUT.relative_to(ROOT)} ({OUTPUT.stat().st_size:,} octets)")


if __name__ == "__main__":
    main()
