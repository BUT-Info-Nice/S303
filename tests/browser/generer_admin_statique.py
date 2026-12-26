#!/usr/bin/env python3
"""Génère la console d'administration statique utilisée par la suite navigateur ADMIN.

La console réelle est servie par PHP (`projet/back/app/Views/pages/admin.php` et
`admin-factures.php`). La suite `tests/browser/run_admin_suite.py` charge la page
depuis un serveur statique local, avec l'API entièrement simulée : elle a donc
besoin d'une copie HTML des mêmes vues, sans PHP.

Plutôt que de maintenir une seconde page à la main, ce script dérive le HTML des
vues PHP :

- il part du `<!doctype html>` ;
- il remplace les deux échos PHP de titre et de jeton de démonstration ;
- il réécrit les liens de navigation `/admin` et `/admin/factures` vers les
  fichiers statiques correspondants ;
- il refuse de produire un fichier si un bloc PHP subsiste (une vue a changé de
  forme : le générateur doit être adapté, pas contourné).

Usage :
    python3 tests/browser/generer_admin_statique.py            # (re)génère
    python3 tests/browser/generer_admin_statique.py --check    # vérifie sans écrire

`run_admin_suite.py --self-check` appelle la vérification : si une vue évolue
sans régénération, la suite échoue au lieu de tester une page périmée.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
VIEWS = ROOT / "projet" / "back" / "app" / "Views" / "pages"
TARGET = ROOT / "projet" / "front" / "admin"

DEMO_TOKEN_PLACEHOLDER = "(jeton de démonstration non exposé dans la page statique)"

# Scripts de la console et page statique correspondante : chaque identifiant DOM
# référencé par le script doit exister dans la page, sinon la suite ADMIN échoue
# avec un « TypeError » obscur dans la console du navigateur.
SCRIPTS = (
    ("admin.js", "index.html"),
    ("factures.js", "factures.html"),
)

PAGES = (
    # vue PHP, fichier statique, titre, liens à réécrire
    (
        "admin.php",
        "index.html",
        "Administration — DataMining",
        {"/admin/factures": "/admin/factures.html", "/admin": "/admin/index.html"},
    ),
    (
        "admin-factures.php",
        "factures.html",
        "Factures et avoirs — DataMining",
        {"/admin": "/admin/index.html"},
    ),
)


class GenerationError(RuntimeError):
    """La vue PHP ne peut pas être convertie sans intervention humaine."""


def render(view: str, static_name: str, title: str, links: dict[str, str]) -> str:
    source = (VIEWS / view).read_text(encoding="utf-8")
    start = source.find("<!doctype html>")
    if start < 0:
        raise GenerationError(f"{view} : balise <!doctype html> introuvable.")
    html = source[start:]

    # Le bloc « jeton de démonstration » n'a aucun sens hors PHP : il est supprimé
    # (la page statique ne contient jamais de jeton).
    html = re.sub(
        r"[ \t]*<\?php if \(\$demoAdminToken !== ''\): \?>.*?<\?php endif; \?>\n?",
        "",
        html,
        flags=re.S,
    )
    html = html.replace(
        "<?= htmlspecialchars($pageTitle, ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8') ?>", title
    )
    html = html.replace(
        "<?= htmlspecialchars($demoAdminToken, ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8') ?>",
        DEMO_TOKEN_PLACEHOLDER,
    )
    for origin, replacement in links.items():
        html = html.replace(f'href="{origin}"', f'href="{replacement}"')

    if "<?php" in html or "<?=" in html:
        raise GenerationError(
            f"{view} : un bloc PHP subsiste après conversion ; adapter generer_admin_statique.py."
        )
    if "<?php" in html or "$pageTitle" in html or "$demoAdminToken" in html:
        raise GenerationError(f"{view} : variable PHP résiduelle dans le rendu.")

    header = (
        "<!-- Page statique générée par tests/browser/generer_admin_statique.py\n"
        f"     depuis projet/back/app/Views/pages/{view} — ne pas éditer à la main.\n"
        "     Sert uniquement la suite navigateur ADMIN (API simulée). -->\n"
    )
    return header + html


def missing_dom_ids(script: str, page_name: str, html: str) -> list[str]:
    """Identifiants DOM utilisés par un script et absents de la page statique."""
    source = (TARGET / script).read_text(encoding="utf-8")
    import re as _re

    used = set(_re.findall(r"getElementById\(['\"]([a-zA-Z0-9_-]+)['\"]\)", source))
    used |= set(_re.findall(r"\$\(['\"]([a-zA-Z0-9_-]+)['\"]\)", source))
    return sorted(identifier for identifier in used if f'id="{identifier}"' not in html)


def build() -> dict[Path, str]:
    return {
        TARGET / static_name: render(view, static_name, title, links)
        for view, static_name, title, links in PAGES
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Vérifier sans écrire (code 1 si périmé).")
    args = parser.parse_args()

    try:
        rendered = build()
    except GenerationError as error:
        print(f"ÉCHEC génération : {error}", file=sys.stderr)
        return 1

    stale = []
    for path, content in rendered.items():
        if args.check:
            current = path.read_text(encoding="utf-8") if path.is_file() else None
            if current != content:
                stale.append(path)
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        print(f"écrit {path.relative_to(ROOT)}")

    if args.check:
        if stale:
            for path in stale:
                print(
                    f"PÉRIMÉ {path.relative_to(ROOT)} : relancer "
                    "python3 tests/browser/generer_admin_statique.py",
                    file=sys.stderr,
                )
            return 1
        for script, page_name in SCRIPTS:
            page = TARGET / page_name
            missing = missing_dom_ids(script, page_name, rendered[page])
            if missing:
                print(
                    f"PÉRIMÉ {page.relative_to(ROOT)} : identifiants attendus par {script} absents : "
                    + ", ".join(missing),
                    file=sys.stderr,
                )
                return 1
        print(f"OK pages statiques administrateur à jour ({len(rendered)})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
