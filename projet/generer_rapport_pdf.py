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
import unicodedata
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
CODE_BG = colors.HexColor("#EBEDF0")
CODE_BORDER = colors.HexColor("#D2D6DB")


def install_inline_code_borders():
    """Draw a rounded outline around ReportLab's text-backed code highlights."""
    from reportlab.platypus import paragraph as paragraph_module
    original = paragraph_module._do_post_text
    if getattr(original, "_code_border_patch", False):
        return

    def draw_post_text(tx):
        xs = tx.XtraState
        runs = list(xs.backColors)
        y0 = xs.cur_y
        font_size = xs.f.fontSize
        leading = xs.style.leading
        if xs.autoLeading == "max":
            leading = max(leading, 1.2 * font_size)
        elif xs.autoLeading == "min":
            leading = 1.2 * font_size
        original(tx)
        for x1, x2, bg in runs:
            if bg != CODE_BG:
                continue
            canvas = tx._canvas
            canvas.saveState()
            canvas.setStrokeColor(CODE_BORDER)
            canvas.setLineWidth(0.55)
            pad_x, pad_y = 1.5, 1.0
            y = y0 + font_size - leading
            canvas.roundRect(x1 - pad_x, y - pad_y,
                             x2 - x1 + 2 * pad_x, leading + 2 * pad_y,
                             2.2, fill=0, stroke=1)
            canvas.restoreState()

    draw_post_text._code_border_patch = True
    paragraph_module._do_post_text = draw_post_text


def inline_markup(text: str) -> str:
    """Translate the small safe Markdown inline subset into ReportLab markup."""
    text = html.escape(text, quote=False)
    # Protect inline code from emphasis parsing (e.g. the `*` in `*:443`).
    code_values: list[str] = []
    def hold_code(match):
        code_values.append(match.group(1))
        return f"ZZCODE{len(code_values) - 1}ZZ"
    text = re.sub(r"`([^`]+)`", hold_code, text)

    def chapter_link(number: str) -> str:
        anchor = "ref-" + number.replace(".", "-")
        return f'<link href="#{anchor}" color="#2867A8"><u>{number}</u></link>'

    # Turn cross-references into PDF links to the matching numbered heading.
    text = re.sub(r"\b(chapitres?)\s+(\d+)\s+(et|,)\s+(\d+)\b",
                  lambda m: f'{m.group(1)} {chapter_link(m.group(2))} {m.group(3)} {chapter_link(m.group(4))}',
                  text, flags=re.IGNORECASE)
    text = re.sub(r"\b(chapitre|chapitres|section|sections)\s+(\d+(?:\.\d+)*)",
                  lambda m: f'{m.group(1)} {chapter_link(m.group(2))}', text, flags=re.IGNORECASE)
    text = re.sub(r"\b(annexe|annexes)\s+([A-H])\b",
                  lambda m: f'{m.group(1)} <link href="#annexe-{m.group(2).upper()}" color="#2867A8"><u>{m.group(2)}</u></link>',
                  text, flags=re.IGNORECASE)

    # Links remain clickable in the PDF.
    text = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", 
                  lambda m: f'<link href="{html.escape(m.group(2), quote=True)}" color="#2867A8"><u>{m.group(1)}</u></link>', text)
    text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text)
    text = re.sub(r"(?<!\*)\*([^*]+)\*(?!\*)", r"<i>\1</i>", text)
    for index, value in enumerate(code_values):
        text = text.replace(
            f"ZZCODE{index}ZZ",
            f'<font name="DejaVuMono" size="8.2" color="#2E3338" '
            f'backColor="#EBEDF0">{value}</font>')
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
        self.figures = TableOfContents(notifyKind="FigureEntry")
        self.figures.levelStyles = [styles["TOC1"]]
        self.chapter_num = 0
        self.section_num = 0
        super().__init__(filename, pagesize=A4, leftMargin=24 * mm, rightMargin=22 * mm,
                         topMargin=23 * mm, bottomMargin=20 * mm,
                         title="Rapport SAÉ S3.03 — Société DataMining",
                         author="Johan Polsinelli",
                         subject="Rapport universitaire de développement logiciel et infrastructure de laboratoire")
        body = Frame(self.leftMargin, self.bottomMargin, page_w - self.leftMargin - self.rightMargin,
                     page_h - self.topMargin - self.bottomMargin, id="body", leftPadding=0,
                     rightPadding=0, topPadding=0, bottomPadding=0)
        cover = Frame(25 * mm, 28 * mm, page_w - 50 * mm, page_h - 54 * mm, id="cover",
                      leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
        end = Frame(0, 0, page_w, page_h, id="end", leftPadding=0, rightPadding=0,
                    topPadding=0, bottomPadding=0)
        self.addPageTemplates([
            PageTemplate(id="Cover", frames=cover, onPage=self.draw_cover),
            PageTemplate(id="Blank", frames=body),
            PageTemplate(id="Body", frames=body, onPage=self.draw_body),
            PageTemplate(id="End", frames=end, onPage=self.draw_end),
        ])

    def beforeDocument(self):
        self.__dict__["_hcount"] = 0

    def draw_cover(self, canvas, doc):
        canvas.saveState()
        w, h = A4
        # Restrained editorial cover: strong masthead, left rail and a quiet network motif.
        canvas.setFillColor(colors.white)
        canvas.rect(0, 0, w, h, fill=1, stroke=0)
        canvas.setFillColor(NAVY)
        canvas.rect(0, h - 19 * mm, w, 19 * mm, fill=1, stroke=0)
        canvas.setFillColor(BLUE)
        canvas.rect(0, h - 21 * mm, w, 2 * mm, fill=1, stroke=0)
        canvas.setFont("DejaVu-Bold", 8.5)
        canvas.setFillColor(colors.white)
        canvas.drawString(25 * mm, h - 12 * mm, "BUT INFORMATIQUE  /  SEMESTRE 3")
        canvas.setFont("DejaVu", 8)
        canvas.setFillColor(colors.HexColor("#DCE7F2"))
        canvas.drawRightString(w - 25 * mm, h - 12 * mm, "RAPPORT DE PROJET  ·  2026—2027")

        canvas.setFillColor(NAVY)
        canvas.roundRect(15 * mm, 26 * mm, 3 * mm, h - 56 * mm, 1.5 * mm, fill=1, stroke=0)
        canvas.setFillColor(BLUE)
        canvas.roundRect(15 * mm, h - 48 * mm, 3 * mm, 19 * mm, 1.5 * mm, fill=1, stroke=0)

        # Abstract connected-node motif, intentionally faint so it never competes with text.
        nodes = [(w - 70 * mm, 56 * mm), (w - 48 * mm, 72 * mm),
                 (w - 30 * mm, 50 * mm), (w - 50 * mm, 38 * mm)]
        canvas.setStrokeColor(colors.HexColor("#DCE7F2"))
        canvas.setLineWidth(1.1)
        for a, b in [(0, 1), (1, 2), (0, 3), (3, 2), (1, 3)]:
            canvas.line(*nodes[a], *nodes[b])
        for x, y in nodes:
            canvas.setFillColor(colors.white)
            canvas.setStrokeColor(colors.HexColor("#8FAFD0"))
            canvas.circle(x, y, 2.1 * mm, fill=1, stroke=1)
        canvas.setStrokeColor(colors.HexColor("#D9E1EA"))
        canvas.line(25 * mm, 24 * mm, w - 25 * mm, 24 * mm)
        canvas.setFont("DejaVu", 7.5)
        canvas.setFillColor(GRAY)
        canvas.drawString(25 * mm, 16 * mm, "SAÉ S3.03  ·  SOCIÉTÉ DATAMINING")
        canvas.drawRightString(w - 25 * mm, 16 * mm, "DOSSIER UNIVERSITAIRE")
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
        if not isinstance(flowable, Paragraph):
            return
        text = flowable.getPlainText()
        number_match = re.match(r"^(\d+(?:\.\d+)*)\b", text)
        if number_match:
            anchor = "ref-" + number_match.group(1).replace(".", "-")
            self.canv.bookmarkPage(anchor)
        appendix_match = re.match(r"^Annexe\s+([A-H])\b", text, re.IGNORECASE)
        if appendix_match:
            self.canv.bookmarkPage(f"annexe-{appendix_match.group(1).upper()}")
        if getattr(flowable, "figure_entry", False):
            key = f"figure-{self._heading_count}"
            self.canv.bookmarkPage(key)
            self.notify("FigureEntry", (0, text, self.page, key))
        if getattr(flowable, "toc_level", None) is not None:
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
        pdfmetrics.registerFontFamily("DejaVu", normal="DejaVu", bold="DejaVu-Bold",
                                       italic="DejaVu", boldItalic="DejaVu-Bold")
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
    # Justification can stretch spaces around inline code chips; keep those
    # paragraphs ragged-right so the labels and their text remain compact.
    s.add(ParagraphStyle(name="BodyTextInlineCode", parent=s["BodyTextCustom"],
                         alignment=TA_LEFT))
    s.add(ParagraphStyle(name="H1Custom", fontName=bold_name, fontSize=17, leading=21,
                         textColor=NAVY, spaceBefore=13, spaceAfter=8, keepWithNext=True))
    s.add(ParagraphStyle(name="H2Custom", fontName=bold_name, fontSize=12.2, leading=16,
                         textColor=BLUE, spaceBefore=10, spaceAfter=5, keepWithNext=True))
    s.add(ParagraphStyle(name="H3Custom", fontName=bold_name, fontSize=10.2, leading=13,
                         textColor=INK, spaceBefore=7, spaceAfter=3, keepWithNext=True))
    s.add(ParagraphStyle(name="CaptionCustom", fontName=base, fontSize=8, leading=10,
                         textColor=GRAY, alignment=TA_CENTER, spaceAfter=9))
    s.add(ParagraphStyle(name="GlossaryIntro", fontName=base, fontSize=9.1, leading=13,
                         textColor=GRAY, alignment=TA_LEFT, spaceAfter=8))
    s.add(ParagraphStyle(name="GlossaryLetter", fontName=bold_name, fontSize=9.2, leading=12,
                         textColor=BLUE, backColor=PALE, borderPadding=(3, 6, 3, 6),
                         spaceBefore=7, spaceAfter=4, keepWithNext=True))
    s.add(ParagraphStyle(name="GlossaryEntry", fontName=base, fontSize=8.8, leading=12.2,
                         textColor=INK, alignment=TA_LEFT, leftIndent=8, firstLineIndent=-8,
                         spaceAfter=4))
    s.add(ParagraphStyle(name="QuoteCustom", fontName=base, fontSize=9, leading=13,
                         textColor=GRAY, leftIndent=10, borderColor=BLUE, borderWidth=0,
                         borderPadding=4, spaceBefore=4, spaceAfter=8))
    s.add(ParagraphStyle(name="CodeCustom", fontName="DejaVuMono" if regular else "Courier",
                         fontSize=7.4, leading=10, textColor=INK, backColor=PALE,
                         borderColor=colors.HexColor("#D4DFE9"), borderWidth=0.5,
                         borderPadding=7, spaceBefore=4, spaceAfter=8))
    # Keep TOC page numbers visually distinct: ReportLab's repeated-dot leader
    # can run into the page number with this document's narrow right margin.
    s.add(ParagraphStyle(name="TOC1", fontName=bold_name, fontSize=9.3, leading=14,
                         textColor=NAVY, leftIndent=0, firstLineIndent=0, spaceBefore=3,
                         rightIndent=12))
    s.add(ParagraphStyle(name="TOC2", fontName=base, fontSize=8.2, leading=11,
                         textColor=GRAY, leftIndent=12, firstLineIndent=0, spaceBefore=1,
                         rightIndent=12))
    s.add(ParagraphStyle(name="CoverTitle", fontName=bold_name, fontSize=36, leading=42,
                         textColor=NAVY, alignment=TA_LEFT, spaceAfter=8))
    s.add(ParagraphStyle(name="CoverSubtitle", fontName=base, fontSize=13, leading=19,
                         textColor=BLUE, spaceAfter=8))
    s.add(ParagraphStyle(name="CoverMeta", fontName=base, fontSize=9.5, leading=15,
                         textColor=INK))
    s.add(ParagraphStyle(name="CoverEyebrow", fontName=bold_name, fontSize=8.5, leading=12,
                         textColor=BLUE, spaceAfter=2))
    s.add(ParagraphStyle(name="CoverFieldLabel", fontName=bold_name, fontSize=8.5, leading=12,
                         textColor=NAVY))
    s.add(ParagraphStyle(name="CoverFieldValue", fontName=base, fontSize=8.5, leading=12,
                         textColor=GRAY))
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
    # Formal cover: clear hierarchy, concise academic metadata and real fill-in fields.
    card_value = ParagraphStyle("CoverCardValue", parent=styles["CoverFieldValue"],
                                textColor=NAVY, fontSize=8.2, leading=10)
    course_card = Table([
        [Paragraph("SAÉ", styles["CoverFieldLabel"]), Paragraph("S3.03", card_value),
         Paragraph("FORMAT", styles["CoverFieldLabel"]), Paragraph("Individuel ou en groupe", card_value)],
        [Paragraph("PARCOURS", styles["CoverFieldLabel"]), Paragraph("BUT Informatique · S3", card_value),
         Paragraph("ANNÉE", styles["CoverFieldLabel"]), Paragraph("2026–2027", card_value)],
    ], colWidths=[30 * mm, 48 * mm, 26 * mm, 56 * mm])
    course_card.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), PALE),
        ("LINEBEFORE", (0, 0), (0, -1), 2, BLUE),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
        ("TOPPADDING", (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
    ]))
    fields = Table([
        [Paragraph("ÉTUDIANT", styles["CoverFieldLabel"]), Paragraph("Johan Polsinelli", styles["CoverFieldValue"])],
        [Paragraph("GROUPE", styles["CoverFieldLabel"]), Paragraph("3", styles["CoverFieldValue"])],
        [Paragraph("ENCADRANT", styles["CoverFieldLabel"]), Paragraph("Erol Acundeger", styles["CoverFieldValue"])],
        [Paragraph("ÉDITION", styles["CoverFieldLabel"]), Paragraph("Décembre 2026", styles["CoverFieldValue"])],
    ], colWidths=[34 * mm, 126 * mm])
    fields.setStyle(TableStyle([
        ("LINEBELOW", (0, 0), (-1, -1), 0.35, colors.HexColor("#E2E8F0")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 2),
        ("RIGHTPADDING", (0, 0), (-1, -1), 2),
        ("TOPPADDING", (0, 0), (-1, -1), 7),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
    ]))
    story += [NextPageTemplate("Cover"), Spacer(1, 30 * mm),
              Paragraph("DOSSIER DE PROJET  ·  DÉVELOPPEMENT & INFRASTRUCTURE", styles["CoverEyebrow"]),
              Spacer(1, 5 * mm), Paragraph("Société<br/>DataMining", styles["CoverTitle"]),
              Paragraph("Conception, réalisation et validation d'une application Web et de son laboratoire", styles["CoverSubtitle"]),
              Spacer(1, 5 * mm), course_card, Spacer(1, 12 * mm),
              Paragraph("INFORMATIONS DE REMISE", styles["CoverEyebrow"]), Spacer(1, 2 * mm), fields,
              Spacer(1, 10 * mm),
              Paragraph("PHP MVC  ·  API JSON  ·  MariaDB  ·  Apache  ·  Virtualisation  ·  Tailscale / TLS",
                        ParagraphStyle("CoverLine", parent=styles["CoverMeta"], fontSize=8, textColor=GRAY)),
              # Printed cover, completely blank guard sheet, then a separate title page.
              NextPageTemplate("Blank"), PageBreak(), NextPageTemplate("Body"), PageBreak(),
              Spacer(1, 35 * mm),
              Paragraph("PAGE DE TITRE", ParagraphStyle("TitleEyebrow", parent=styles["CoverEyebrow"], alignment=TA_CENTER)),
              Spacer(1, 6 * mm),
              Paragraph("Rapport de projet<br/>Société DataMining",
                        ParagraphStyle("TitlePageTitle", parent=styles["CoverTitle"], fontName="Helvetica-Bold", fontSize=28, leading=35, alignment=TA_CENTER)),
              Paragraph("SAÉ S3.03 · Développement d'une application Web et de son infrastructure de laboratoire",
                        ParagraphStyle("TitlePageSubtitle", parent=styles["CoverSubtitle"], fontName="Helvetica", alignment=TA_CENTER)),
              Spacer(1, 14 * mm),
              Paragraph("Johan Polsinelli · Groupe 3<br/>Encadrant : Erol Acundeger<br/>Projet réalisé seul par Johan Polsinelli",
                        ParagraphStyle("TitlePageDetails", parent=styles["CoverMeta"], fontName="Helvetica", alignment=TA_CENTER, leading=18)),
              Spacer(1, 16 * mm),
              Paragraph("BUT Informatique · Semestre 3<br/>Décembre 2026", ParagraphStyle("TitlePageDate", parent=styles["CoverMeta"], alignment=TA_CENTER, textColor=BLUE)),
              PageBreak(), Paragraph("Sommaire", styles["H1Custom"]),
              story_toc(styles), PageBreak(),
              Paragraph("Table des figures", styles["H1Custom"]),
              story_figures(styles), PageBreak()]
    # Begin the body with the acknowledgements; the cover and title-page metadata are omitted here.
    start = next((i for i, line in enumerate(lines) if line.strip() == "## Remerciements"), 0)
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
            prefix = "–"
            paragraph_style = styles["BodyTextInlineCode"] if "`" in item else styles["BodyTextCustom"]
            story.append(Paragraph("&nbsp;" * (level * 3) + prefix + "&nbsp; " + inline_markup(item), paragraph_style))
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
            caption = alt
            if i < len(lines) and lines[i].strip().startswith("*") and lines[i].strip().endswith("*"):
                caption = lines[i].strip().strip("*")
                i += 1
            caption_paragraph = Paragraph(inline_markup(caption), styles["CaptionCustom"])
            caption_paragraph.figure_entry = True
            story.append(caption_paragraph)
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
            if heading.casefold() == "glossaire":
                # Render this section as a real, easy-to-scan alphabetical glossary:
                # bold term + plain definition, left aligned, grouped by initial.
                raw_entries = []
                intro_parts = []
                while i < len(lines) and not lines[i].strip().startswith("## "):
                    current = lines[i].strip()
                    if not current:
                        i += 1
                        continue
                    match = re.match(r"^-\s+\*\*(.+?)\*\*\s*:\s*(.*)$", current)
                    if match:
                        raw_entries.append((match.group(1), match.group(2)))
                    elif not current.startswith("#"):
                        intro_parts.append(current)
                    i += 1
                for intro in intro_parts:
                    story.append(Paragraph(inline_markup(intro), styles["GlossaryIntro"]))
                def alpha_key(entry):
                    normalized = unicodedata.normalize("NFKD", entry[0]).casefold()
                    return "".join(char for char in normalized if not unicodedata.combining(char))
                raw_entries.sort(key=alpha_key)
                current_letter = None
                for term, definition in raw_entries:
                    letter = alpha_key((term,))[0][:1].upper()
                    if letter != current_letter:
                        story.append(Paragraph(letter, styles["GlossaryLetter"]))
                        current_letter = letter
                    term_markup = inline_markup(term)
                    definition_markup = inline_markup(definition)
                    story.append(Paragraph(
                        f'<font color="#14283F"><b>{term_markup}</b></font>  —  {definition_markup}',
                        styles["GlossaryEntry"]))
            elif heading.casefold() == "repères de lecture et terminologie":
                # These short terminology cues use the same typographic treatment
                # as glossary entries, without the extra Markdown bullet and inset.
                while i < len(lines) and not lines[i].strip().startswith("## "):
                    current = lines[i].strip()
                    if not current:
                        i += 1
                        continue
                    match = re.match(r"^-\s+\*\*(.+?)\*\*\s*:\s*(.*)$", current)
                    if match:
                        term_markup = inline_markup(match.group(1))
                        definition_markup = inline_markup(match.group(2))
                        story.append(Paragraph(
                            f'<font color="#14283F"><b>{term_markup}</b></font>  —  {definition_markup}',
                            styles["GlossaryEntry"]))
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
        paragraph_text = " ".join(para)
        paragraph_style = styles["BodyTextInlineCode"] if "`" in paragraph_text else styles["BodyTextCustom"]
        story.append(Paragraph(inline_markup(paragraph_text), paragraph_style))
    return story


def story_toc(styles):
    # TOC styles are registered before the document is built; custom notification
    # is provided by ReportDoc.afterFlowable during multiBuild.
    return TableOfContents()


def story_figures(styles):
    return TableOfContents(notifyKind="FigureEntry", levelStyles=[styles["TOC1"]])


def main():
    if not SOURCE.exists():
        raise SystemExit(f"Markdown source missing: {SOURCE}")
    styles = make_styles()
    styles.add(ParagraphStyle(name="TableHead", fontName="DejaVu-Bold" if "DejaVu-Bold" in styles["BodyTextCustom"].fontName else "Helvetica-Bold",
                              fontSize=7.2, leading=9, textColor=NAVY))
    styles.add(ParagraphStyle(name="TableCell", fontName=styles["BodyTextCustom"].fontName,
                              fontSize=6.8, leading=8.5, textColor=INK))
    install_inline_code_borders()
    doc = ReportDoc(str(OUTPUT), styles)
    # Use doc-owned navigation lists so their entries are filled over multiBuild passes.
    story = parse_report(SOURCE, styles)
    for index, item in enumerate(story):
        if isinstance(item, TableOfContents):
            if item._notifyKind == "TOCEntry":
                story[index] = doc.toc
            elif item._notifyKind == "FigureEntry":
                story[index] = doc.figures
    doc.multiBuild(story, maxPasses=5)
    print(f"PDF généré : {OUTPUT.relative_to(ROOT)} ({OUTPUT.stat().st_size:,} octets)")


if __name__ == "__main__":
    main()
