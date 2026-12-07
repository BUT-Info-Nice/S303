#!/usr/bin/env python3
"""Génère un PDF « GitHub light » à partir du cahier des charges Markdown.

Pipeline :
  1. Pré-traitement des alertes GitHub (> [!NOTE] ...) en blocs HTML stylés
     avec des ICÔNES SVG inline (pas d'emojis, qui ne s'affichent pas toujours
     selon les libs de rendu / les polices).
  2. Conversion Markdown -> HTML (extensions GitHub Flavored : tables, code…).
  3. Habillage avec le thème github-markdown-light.css + CSS d'impression.
  4. Rendu PDF via WeasyPrint.
"""
import re
import markdown
from weasyprint import HTML

SRC = "Cahier_des_charges_SAE_S3.01_DataMining.md"
CSS = "github-markdown-light.css"
OUT = "Cahier_des_charges_SAE_S3.01_DataMining.pdf"

# Chemins d'icônes "octicon" (viewBox 0 0 16 16) en SVG inline.
ICONS = {
    "NOTE":      "M0 8a8 8 0 1 1 16 0A8 8 0 0 1 0 8Zm8-6.5a6.5 6.5 0 1 0 0 13 6.5 6.5 0 0 0 0-13ZM6.5 7.75A.75.75 0 0 1 7.25 7h1a.75.75 0 0 1 .75.75v2.75h.25a.75.75 0 0 1 0 1.5h-2a.75.75 0 0 1 0-1.5h.25v-2h-.25a.75.75 0 0 1-.75-.75ZM8 6a1 1 0 1 1 0-2 1 1 0 0 1 0 2Z",
    "TIP":       "M8 1.5c-2.363 0-4 1.69-4 3.75 0 .984.424 1.625.984 2.304l.214.253c.223.264.47.556.673.848.284.411.537.896.621 1.49a.75.75 0 0 1-1.484.211c-.04-.282-.163-.547-.37-.847a8.456 8.456 0 0 0-.542-.68c-.084-.1-.173-.205-.268-.32C3.201 7.75 2.5 6.766 2.5 5.25 2.5 2.31 4.863 0 8 0s5.5 2.31 5.5 5.25c0 1.516-.701 2.5-1.328 3.259-.095.115-.184.22-.268.319-.207.245-.383.453-.541.681-.208.3-.33.565-.37.847a.751.751 0 0 1-1.485-.212c.084-.593.337-1.078.621-1.489.203-.292.45-.584.673-.848.075-.088.147-.173.213-.253.561-.679.985-1.32.985-2.304 0-2.06-1.637-3.75-4-3.75ZM5.75 12h4.5a.75.75 0 0 1 0 1.5h-4.5a.75.75 0 0 1 0-1.5ZM6 15.25a.75.75 0 0 1 .75-.75h2.5a.75.75 0 0 1 0 1.5h-2.5a.75.75 0 0 1-.75-.75Z",
    "IMPORTANT": "M8 .25a.75.75 0 0 1 .673.418l1.882 3.815 4.21.612a.75.75 0 0 1 .416 1.279l-3.046 2.97.719 4.192a.751.751 0 0 1-1.088.791L8 12.347l-3.766 1.98a.75.75 0 0 1-1.088-.79l.72-4.194L.818 6.374a.75.75 0 0 1 .416-1.28l4.21-.611L7.327.668A.75.75 0 0 1 8 .25Z",
    "WARNING":   "M6.457 1.047c.659-1.234 2.427-1.234 3.086 0l6.082 11.378A1.75 1.75 0 0 1 14.082 15H1.918a1.75 1.75 0 0 1-1.543-2.575Zm1.763.707a.25.25 0 0 0-.44 0L1.698 13.132a.25.25 0 0 0 .22.368h12.164a.25.25 0 0 0 .22-.368Zm.53 3.996v2.5a.75.75 0 0 1-1.5 0v-2.5a.75.75 0 0 1 1.5 0ZM9 11a1 1 0 1 1-2 0 1 1 0 0 1 2 0Z",
    "CAUTION":   "M4.47.22A.749.749 0 0 1 5 0h6c.199 0 .389.079.53.22l4.25 4.25c.141.14.22.331.22.53v6a.749.749 0 0 1-.22.53l-4.25 4.25A.749.749 0 0 1 11 16H5a.749.749 0 0 1-.53-.22L.22 11.53A.749.749 0 0 1 0 11V5c0-.199.079-.389.22-.53Zm.84 1.28L1.5 5.31v5.38l3.81 3.81h5.38l3.81-3.81V5.31L10.69 1.5ZM8 4a.75.75 0 0 1 .75.75v3.5a.75.75 0 0 1-1.5 0v-3.5A.75.75 0 0 1 8 4Zm0 8a1 1 0 1 1 0-2 1 1 0 0 1 0 2Z",
}

ALERT_META = {
    "NOTE":      ("Note",      "#0969da", "#ddf4ff"),
    "TIP":       ("Astuce",    "#1a7f37", "#dafbe1"),
    "IMPORTANT": ("Important", "#8250df", "#fbefff"),
    "WARNING":   ("Attention", "#9a6700", "#fff8c5"),
    "CAUTION":   ("Prudence",  "#cf222e", "#ffebe9"),
}


def render_alerts(md_text: str) -> str:
    lines = md_text.split("\n")
    out, i = [], 0
    while i < len(lines):
        line = lines[i]
        m = re.match(r"^>\s*\[!(\w+)\]\s*$", line.strip())
        if m and m.group(1).upper() in ALERT_META:
            kind = m.group(1).upper()
            label, color, bg = ALERT_META[kind]
            svg = (
                f'<svg class="octicon" viewBox="0 0 16 16" width="16" height="16" '
                f'fill="currentColor" aria-hidden="true" '
                f'style="vertical-align:-2px;margin-right:6px">'
                f'<path d="{ICONS[kind]}"/></svg>'
            )
            body_lines = []
            i += 1
            while i < len(lines) and lines[i].lstrip().startswith(">"):
                body_lines.append(re.sub(r"^>\s?", "", lines[i]))
                i += 1
            inner = markdown.Markdown(
                extensions=["extra", "sane_lists", "attr_list", "md_in_html"]
            ).convert(" ".join(body_lines).strip())
            inner = re.sub(r"^<p>(.*)</p>\s*$", r"\1", inner, flags=re.S)
            block = (
                f'<div class="github-alert" style="border-color:{color};'
                f'background:{bg}">'
                f'<div class="github-alert-title" style="color:{color}">'
                f'{svg}{label}</div>'
                f'<div class="github-alert-body">{inner}</div></div>'
            )
            out.append("")
            out.append(block)
            out.append("")
            continue
        out.append(line)
        i += 1
    return "\n".join(out)


# ---------------------------------------------------------------------------
with open(SRC, encoding="utf-8") as f:
    raw = f.read()

html_body = markdown.Markdown(
    extensions=["extra", "sane_lists", "toc", "attr_list", "md_in_html"]
).convert(render_alerts(raw))

with open(CSS, encoding="utf-8") as f:
    gh_css = f.read()

PAGE_CSS = """
@page {
  size: A4;
  margin: 22mm 20mm 20mm 20mm;
  @bottom-right { content: "Page " counter(page) " / " counter(pages); font-size: 9px; color: #656d76; }
  @bottom-left  { content: "SAé S3.01 — Société de Data Mining"; font-size: 9px; color: #656d76; }
}
body { background: #ffffff; margin: 0; }
.markdown-body {
  max-width: none !important;
  padding: 0 !important;
  font-size: 15px;
  line-height: 1.6;
  color: #1f2328;
}
.markdown-body h1 { border-bottom: 2px solid #d0d7de; padding-bottom: .3em; }
.markdown-body h2 { border-bottom: 1px solid #d8dee4; padding-bottom: .25em; }
.markdown-body table { display: table; width: 100%; font-size: 13.5px; }
.markdown-body pre { white-space: pre-wrap; }
.github-alert {
  border-left: 4px solid;
  border-radius: 6px;
  padding: 10px 14px;
  margin: 16px 0;
}
.github-alert-title { font-weight: 700; margin-bottom: 4px; }
.github-alert-body > :first-child { margin-top: 0; }
.github-alert-body > :last-child  { margin-bottom: 0; }
"""

document = f"""<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="utf-8">
<style>{gh_css}</style>
<style>{PAGE_CSS}</style>
</head>
<body>
<article class="markdown-body">
{html_body}
</article>
</body>
</html>"""

with open("_preview.html", "w", encoding="utf-8") as f:
    f.write(document)

HTML(string=document, base_url=".").write_pdf(OUT)
print("PDF généré :", OUT)
