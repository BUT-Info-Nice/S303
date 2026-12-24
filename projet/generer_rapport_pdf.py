#!/usr/bin/env python3
"""Build the academic PDF from RAPPORT_SAE_S303.md using ReportLab.

Run from any directory: python3 projet/generer_rapport_pdf.py
Requires reportlab (pip install reportlab). This script intentionally supports
only the Markdown constructs used by the report: headings, paragraphs, lists,
links, images, code fences, blockquotes, and pipe tables.
"""
from __future__ import annotations

import html
import os
import re
import textwrap
from pathlib import Path

# Keep PDF metadata consistent with the report edition, not the lab VM clock.
os.environ.setdefault("SOURCE_DATE_EPOCH", "1797768000")  # 2026-12-20T12:00:00Z

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    BaseDocTemplate, Flowable, Frame, Image, PageBreak, PageTemplate, Paragraph,
    Preformatted, Spacer, Table, TableStyle, NextPageTemplate, KeepTogether,
)
from reportlab.platypus.tableofcontents import TableOfContents

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "projet" / "RAPPORT_SAE_S303.md"
OUTPUT = ROOT / "projet" / "RAPPORT_SAE_S303.pdf"
NAVY = colors.HexColor("#14283F")
BLUE = colors.HexColor("#2867A8")
PALE = colors.HexColor("#EDF3F8")
INK = colors.HexColor("#202833")
GRAY = colors.HexColor("#667085")
GREEN = colors.HexColor("#27825F")
RED = colors.HexColor("#B42318")


def inline_markup(text: str) -> str:
    """Translate the small safe Markdown inline subset into ReportLab markup."""
    text = html.escape(text, quote=False)
    # Protect inline code from emphasis parsing (e.g. the `*` in `*:443`).
    code_values: list[str] = []
    def hold_code(match):
        code_values.append(match.group(1))
        return f"ZZCODE{len(code_values) - 1}ZZ"
    text = re.sub(r"`([^`]+)`", hold_code, text)
    # Links remain clickable in the PDF.
    text = re.sub(r"\[([^\]]+)\]\(([^)]+)\)",
                  lambda m: f'<link href="{html.escape(m.group(2), quote=True)}" color="#2867A8"><u>{m.group(1)}</u></link>', text)
    text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text)
    text = re.sub(r"(?<!\*)\*([^*]+)\*(?!\*)", r"<i>\1</i>", text)
    for index, value in enumerate(code_values):
        text = text.replace(f"ZZCODE{index}ZZ", f'<font name="DejaVuMono">{value}</font>')
    return text


def split_table_row(line: str) -> list[str]:
    raw = line.strip().strip("|")
    return [part.strip().replace(r"\|", "|") for part in re.split(r"(?<!\\)\|", raw)]


def find_font() -> tuple[str, str]:
    candidates = [
        ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
        ("/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf", "/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf"),
    ]
    for regular, bold in candidates:
        if Path(regular).is_file() and Path(bold).is_file():
            return regular, bold
    return "", ""


class ReportDoc(BaseDocTemplate):
    def __init__(self, filename: str, styles):
        page_w, page_h = A4
        self.styles = styles
        self.toc = TableOfContents()
        self.toc.levelStyles = [styles["TOC1"], styles["TOC2"]]
        self.chapter_num = 0
        self.section_num = 0
        super().__init__(filename, pagesize=A4, leftMargin=24 * mm, rightMargin=22 * mm,
                         topMargin=23 * mm, bottomMargin=20 * mm,
                         title="Rapport SAÉ S3.03 — Société DataMining",
                         author="Rapport de projet — identité de l'étudiant à compléter",
                         subject="Rapport universitaire de développement logiciel et infrastructure de laboratoire")
        body = Frame(self.leftMargin, self.bottomMargin, page_w - self.leftMargin - self.rightMargin,
                     page_h - self.topMargin - self.bottomMargin, id="body", leftPadding=0,
                     rightPadding=0, topPadding=0, bottomPadding=0)
        cover = Frame(0, 0, page_w, page_h, id="cover", leftPadding=0, rightPadding=0,
                      topPadding=0, bottomPadding=0)
        end = Frame(0, 0, page_w, page_h, id="end", leftPadding=0, rightPadding=0,
                    topPadding=0, bottomPadding=0)
        self.addPageTemplates([
            PageTemplate(id="Cover", frames=cover, onPage=self.draw_cover),
            PageTemplate(id="Body", frames=body, onPage=self.draw_body),
            PageTemplate(id="End", frames=end, onPage=self.draw_end),
        ])

    def beforeDocument(self):
        self.__dict__["_hcount"] = 0

    def draw_cover(self, canvas, doc):
        canvas.saveState()
        w, h = A4
        canvas.setFillColor(NAVY)
        canvas.rect(0, h - 14 * mm, w, 14 * mm, fill=1, stroke=0)
        canvas.setFillColor(BLUE)
        canvas.rect(0, h - 17 * mm, w, 3 * mm, fill=1, stroke=0)
        canvas.setStrokeColor(colors.HexColor("#DDE7F0"))
        canvas.setLineWidth(0.8)
        canvas.circle(w - 25 * mm, 38 * mm, 21 * mm, fill=0, stroke=1)
        canvas.circle(w - 25 * mm, 38 * mm, 14 * mm, fill=0, stroke=1)
        canvas.setFont("DejaVu", 8)
        canvas.setFillColor(GRAY)
        canvas.drawString(24 * mm, 18 * mm, "BUT INFORMATIQUE  ·  SAÉ S3.03  ·  RAPPORT DE PROJET")
        canvas.restoreState()

    def draw_body(self, canvas, doc):
        canvas.saveState()
        w, h = A4
        canvas.setStrokeColor(colors.HexColor("#D9E1EA"))
        canvas.line(24 * mm, h - 15 * mm, w - 22 * mm, h - 15 * mm)
        canvas.setFont("DejaVu", 8)
        canvas.setFillColor(GRAY)
        canvas.drawString(24 * mm, h - 11 * mm, "SAÉ S3.03  |  Société DataMining")
        canvas.drawRightString(w - 22 * mm, 11 * mm, f"{doc.page}")
        canvas.drawString(24 * mm, 11 * mm, "Rapport de projet — décembre 2026")
        canvas.restoreState()

    def draw_end(self, canvas, doc):
        canvas.saveState()
        w, h = A4
        canvas.setFillColor(NAVY)
        canvas.rect(0, 0, w, 7 * mm, fill=1, stroke=0)
        canvas.setStrokeColor(colors.HexColor("#DDE7F0"))
        canvas.circle(w / 2, 56 * mm, 25 * mm, fill=0, stroke=1)
        canvas.circle(w / 2, 56 * mm, 17 * mm, fill=0, stroke=1)
        canvas.setFont("DejaVu", 8)
        canvas.setFillColor(GRAY)
        canvas.drawCentredString(w / 2, 17 * mm, "SAÉ S3.03  ·  Société DataMining")
        canvas.restoreState()

    def afterFlowable(self, flowable):
        if isinstance(flowable, Paragraph) and getattr(flowable, "toc_level", None) is not None:
            level = flowable.toc_level
            text = flowable.getPlainText()
            key = f"heading-{self._heading_count}"
            self.canv.bookmarkPage(key)
            self.canv.addOutlineEntry(text, key, level=level, closed=False)
            self.notify("TOCEntry", (level, text, self.page, key))

    @property
    def _heading_count(self):
        self.__dict__["_hcount"] = self.__dict__.get("_hcount", 0) + 1
        return self.__dict__["_hcount"]


def make_styles():
    regular, bold = find_font()
    if regular:
        from reportlab.pdfbase import pdfmetrics
        from reportlab.pdfbase.ttfonts import TTFont
        pdfmetrics.registerFont(TTFont("DejaVu", regular))
        pdfmetrics.registerFont(TTFont("DejaVu-Bold", bold))
        mono_path = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
        if Path(mono_path).exists():
            pdfmetrics.registerFont(TTFont("DejaVuMono", mono_path))
        else:
            pdfmetrics.registerFont(TTFont("DejaVuMono", regular))
        base, bold_name = "DejaVu", "DejaVu-Bold"
    else:
        base, bold_name = "Helvetica", "Helvetica-Bold"
    s = getSampleStyleSheet()
    s.add(ParagraphStyle(name="BodyTextCustom", parent=s["BodyText"], fontName=base, fontSize=9.2,
                         leading=13.4, textColor=INK, alignment=TA_JUSTIFY, spaceAfter=6))
    s.add(ParagraphStyle(name="H1Custom", fontName=bold_name, fontSize=17, leading=21,
                         textColor=NAVY, spaceBefore=13, spaceAfter=8, keepWithNext=True))
    s.add(ParagraphStyle(name="H2Custom", fontName=bold_name, fontSize=12.2, leading=16,
                         textColor=BLUE, spaceBefore=10, spaceAfter=5, keepWithNext=True))
    s.add(ParagraphStyle(name="H3Custom", fontName=bold_name, fontSize=10.2, leading=13,
                         textColor=INK, spaceBefore=7, spaceAfter=3, keepWithNext=True))
    s.add(ParagraphStyle(name="CaptionCustom", fontName=base, fontSize=8, leading=10,
                         textColor=GRAY, alignment=TA_CENTER, spaceAfter=9))
    s.add(ParagraphStyle(name="QuoteCustom", fontName=base, fontSize=9, leading=13,
                         textColor=GRAY, leftIndent=10, borderColor=BLUE, borderWidth=0,
                         borderPadding=4, spaceBefore=4, spaceAfter=8))
    s.add(ParagraphStyle(name="CodeCustom", fontName="DejaVuMono" if regular else "Courier",
                         fontSize=7.4, leading=10, textColor=INK, backColor=PALE,
                         borderColor=colors.HexColor("#D4DFE9"), borderWidth=0.5,
                         borderPadding=7, spaceBefore=4, spaceAfter=8))
    s.add(ParagraphStyle(name="TOC1", fontName=bold_name, fontSize=9.3, leading=14,
                         textColor=NAVY, leftIndent=0, firstLineIndent=0, spaceBefore=3,
                         rightIndent=12, endDots=" ."))
    s.add(ParagraphStyle(name="TOC2", fontName=base, fontSize=8.2, leading=11,
                         textColor=GRAY, leftIndent=12, firstLineIndent=0, spaceBefore=1,
                         rightIndent=12, endDots=" ."))
    s.add(ParagraphStyle(name="CoverTitle", fontName=bold_name, fontSize=30, leading=36,
                         textColor=NAVY, alignment=TA_LEFT, spaceAfter=8))
    s.add(ParagraphStyle(name="CoverSubtitle", fontName=base, fontSize=15, leading=21,
                         textColor=BLUE, spaceAfter=18))
    s.add(ParagraphStyle(name="CoverMeta", fontName=base, fontSize=10.5, leading=17,
                         textColor=INK))
    s.add(ParagraphStyle(name="EndTitle", fontName=bold_name, fontSize=22, leading=28,
                         textColor=NAVY, alignment=TA_CENTER))
    return s


def parse_report(path: Path, styles):
    lines = path.read_text(encoding="utf-8").splitlines()
    story = []
    title = "Rapport de projet"
    subtitle = "SAÉ S3.03 · Société DataMining"
    for line in lines[:8]:
        if line.startswith("# "):
            title = line[2:].strip()
        if "SAÉ S3.03" in line:
            subtitle = "SAÉ S3.03 · Développement d'une application Web et de son infrastructure de laboratoire"
    # Cover content; student identity fields are intentionally marked for completion.
    story += [NextPageTemplate("Cover"), Spacer(1, 55 * mm),
              Paragraph("BUT INFORMATIQUE  /  SEMESTRE 3", ParagraphStyle(
                  "CoverEyebrow", parent=styles["CoverMeta"], textColor=BLUE, fontSize=11, leading=15)),
              Spacer(1, 8 * mm), Paragraph("SOCIÉTÉ<br/>DATAMINING", styles["CoverTitle"]),
              Paragraph("Rapport de projet — conception, application et infrastructure de laboratoire", styles["CoverSubtitle"]),
              Spacer(1, 9 * mm),
              Paragraph("SAÉ S3.03", ParagraphStyle("CoverCode", parent=styles["CoverSubtitle"], fontSize=13, textColor=NAVY)),
              Spacer(1, 10 * mm),
              Paragraph("<b>Auteur</b> : identité à compléter avant remise<br/><b>Groupe</b> : à compléter<br/><b>Encadrant</b> : à compléter<br/><b>Édition</b> : décembre 2026 · travail individuel", styles["CoverMeta"]),
              Spacer(1, 14 * mm),
              Paragraph("Application PHP MVC · API JSON · MariaDB · VM Debian · Apache · Tailscale/TLS", ParagraphStyle(
                  "CoverLine", parent=styles["CoverMeta"], fontSize=9, textColor=GRAY)),
              NextPageTemplate("Body"), PageBreak(), Paragraph("Sommaire", styles["H1Custom"]),
              Paragraph("Le sommaire et les numéros de page sont générés automatiquement à partir des titres ci-dessous.", styles["BodyTextCustom"]),
              Spacer(1, 4 * mm), story_toc(styles), PageBreak()]
    # Begin at the first report body heading, omitting Markdown cover metadata.
    start = next((i for i, line in enumerate(lines) if line.strip() == "## Résumé exécutif"), 0)
    i = start
    in_code = False
    code_lines: list[str] = []
    list_items: list[tuple[int, str]] = []
    image_index = 0

    def flush_list():
        nonlocal list_items
        if not list_items:
            return
        for level, item in list_items:
            prefix = "•" if level == 0 else "–"
            story.append(Paragraph("&nbsp;" * (level * 3) + prefix + "&nbsp; " + inline_markup(item), styles["BodyTextCustom"]))
        list_items = []

    while i < len(lines):
        line = lines[i]
        stripped = line.strip()
        if stripped.startswith("```"):
            flush_list()
            if in_code:
                code = "\n".join(code_lines)
                wrapped = []
                for raw in code.splitlines():
                    wrapped.extend(textwrap.wrap(raw, width=108, subsequent_indent="  ",
                                                 replace_whitespace=False, drop_whitespace=False) or [""])
                story.append(Preformatted("\n".join(wrapped), styles["CodeCustom"], maxLineLength=108))
                code_lines = []
                in_code = False
            else:
                in_code = True
            i += 1
            continue
        if in_code:
            code_lines.append(line)
            i += 1
            continue
        if stripped == "## Fin du rapport":
            flush_list()
            story.extend([NextPageTemplate("End"), PageBreak(), Spacer(1, 70 * mm),
                          Paragraph("FIN DU RAPPORT", styles["EndTitle"]), Spacer(1, 8 * mm),
                          Paragraph("SAÉ S3.03 · Société DataMining", ParagraphStyle(
                              "EndSubtitle", parent=styles["CoverMeta"], alignment=TA_CENTER, textColor=BLUE)),
                          Spacer(1, 8 * mm), Paragraph("Les annexes, matrices et preuves sources restent disponibles dans le dépôt du projet.",
                              ParagraphStyle("EndBody", parent=styles["CoverMeta"], alignment=TA_CENTER, textColor=GRAY))])
            break
        if not stripped or stripped == "---":
            flush_list()
            i += 1
            continue
        if stripped.startswith("!") and re.match(r"!\[[^\]]*\]\([^)]+\)", stripped):
            flush_list()
            match = re.match(r"!\[([^\]]*)\]\(([^)]+)\)", stripped)
            alt, target = match.groups()
            image_path = (path.parent / target).resolve()
            if image_path.is_file():
                image_index += 1
                img = Image(str(image_path))
                max_w = A4[0] - 46 * mm
                max_h = 150 * mm
                scale = min(max_w / img.imageWidth, max_h / img.imageHeight, 1.0)
                img.drawWidth = img.imageWidth * scale
                img.drawHeight = img.imageHeight * scale
                img.hAlign = "CENTER"
                story.append(KeepTogether([img]))
            else:
                story.append(Paragraph(f"[Figure introuvable : {html.escape(target)}]", styles["CaptionCustom"]))
            i += 1
            if i < len(lines) and lines[i].strip().startswith("*") and lines[i].strip().endswith("*"):
                caption = lines[i].strip().strip("*")
                story.append(Paragraph(inline_markup(caption), styles["CaptionCustom"]))
                i += 1
            continue
        if stripped.startswith("|"):
            flush_list()
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                row = split_table_row(lines[i])
                if not all(re.fullmatch(r":?-{3,}:?", c.replace(" ", "")) for c in row):
                    rows.append(row)
                i += 1
            if rows:
                col_count = max(map(len, rows))
                width = A4[0] - 46 * mm
                widths = [width / col_count] * col_count
                data = []
                for r_idx, row in enumerate(rows):
                    row += [""] * (col_count - len(row))
                    cellstyle = styles["TableHead"] if r_idx == 0 else styles["TableCell"]
                    data.append([Paragraph(inline_markup(cell), cellstyle) for cell in row])
                tbl = Table(data, colWidths=widths, repeatRows=1, hAlign="LEFT")
                tbl.setStyle(TableStyle([
                    ("BACKGROUND", (0, 0), (-1, 0), PALE),
                    ("TEXTCOLOR", (0, 0), (-1, 0), NAVY),
                    ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#D8E0E8")),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 5),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 5),
                    ("TOPPADDING", (0, 0), (-1, -1), 4),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ]))
                story.extend([Spacer(1, 2 * mm), tbl, Spacer(1, 3 * mm)])
            continue
        if stripped.startswith("#"):
            flush_list()
            level = len(stripped) - len(stripped.lstrip("#"))
            heading = stripped[level:].strip()
            style_name = "H1Custom" if level <= 2 else ("H2Custom" if level == 3 else "H3Custom")
            p = Paragraph(inline_markup(heading), styles[style_name])
            if level <= 2:
                p.toc_level = 0
                if heading[:1].isdigit() or heading.startswith("Annexe"):
                    p.keepWithNext = True
                story.append(p)
            elif level == 3:
                p.toc_level = 1
                story.append(p)
            else:
                story.append(p)
            i += 1
            continue
        if stripped.startswith(">"):
            flush_list()
            quote = stripped.lstrip("> ")
            story.append(Paragraph(inline_markup(quote), styles["QuoteCustom"]))
            i += 1
            continue
        list_match = re.match(r"^(\s*)(?:[-*+]\s+|\d+\.\s+)(.*)$", line)
        if list_match:
            indent = len(list_match.group(1).expandtabs(2))
            list_items.append((min(indent // 2, 3), list_match.group(2)))
            i += 1
            continue
        flush_list()
        # Join contiguous prose lines to avoid one paragraph per source line.
        para = [stripped]
        i += 1
        while i < len(lines):
            nxt = lines[i].strip()
            if (not nxt or nxt.startswith(("#", "|", ">", "```", "!["))
                    or re.match(r"^(?:[-*+]\s+|\d+\.\s+)", nxt)
                    or nxt == "---"):
                break
            para.append(nxt)
            i += 1
        story.append(Paragraph(inline_markup(" ".join(para)), styles["BodyTextCustom"]))
    return story


def story_toc(styles):
    # TOC styles are registered before the document is built; custom notification
    # is provided by ReportDoc.afterFlowable during multiBuild.
    return TableOfContents()


def main():
    if not SOURCE.exists():
        raise SystemExit(f"Markdown source missing: {SOURCE}")
    styles = make_styles()
    styles.add(ParagraphStyle(name="TableHead", fontName="DejaVu-Bold" if "DejaVu-Bold" in styles["BodyTextCustom"].fontName else "Helvetica-Bold",
                              fontSize=7.2, leading=9, textColor=NAVY))
    styles.add(ParagraphStyle(name="TableCell", fontName=styles["BodyTextCustom"].fontName,
                              fontSize=6.8, leading=8.5, textColor=INK))
    doc = ReportDoc(str(OUTPUT), styles)
    # Use the doc-owned TOC so notification entries are filled over multiBuild passes.
    story = parse_report(SOURCE, styles)
    for item in story:
        if isinstance(item, TableOfContents):
            story[story.index(item)] = doc.toc
            break
    doc.multiBuild(story, maxPasses=5)
    print(f"PDF généré : {OUTPUT.relative_to(ROOT)} ({OUTPUT.stat().st_size:,} octets)")


if __name__ == "__main__":
    main()
