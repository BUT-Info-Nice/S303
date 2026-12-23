#!/usr/bin/env python3
"""Compile legacy HTML content sources into server-rendered PHP view templates."""
from __future__ import annotations

import re
from pathlib import Path

FRONT = Path(__file__).resolve().parents[1]
BACKEND_VIEWS = FRONT.parent / "back" / "app" / "Views" / "pages"
PAGES = {
    "home": "templates/home.html",
    "offres": "offres.html",
    "serveurs": "serveurs.html",
    "domaines": "domaines.html",
    "docs": "docs.html",
    "contact": "contact.html",
    "login": "client/login.html",
    "dashboard": "client/dashboard.html",
    "checkout": "client/checkout.html",
    "register": "client/register.html",
    "admin": "admin/index.html",
    "admin-factures": "admin/factures.html",
}
LINKS = {
    "index.html": "/",
    "offres.html": "/offres",
    "serveurs.html": "/serveurs",
    "domaines.html": "/domaines",
    "docs.html": "/docs",
    "contact.html": "/contact",
    "client/login.html": "/espace-client",
    "client/dashboard.html": "/espace-client/tableau-de-bord",
    "client/checkout.html": "/espace-client/commande",
    "client/register.html": "/inscription",
    "login.html": "/espace-client",
    "factures.html": "/admin/factures",
}


def compile_view(slug: str, relative_source: str) -> None:
    source = (FRONT / relative_source).read_text(encoding="utf-8")
    title = re.search(r"<title>(.*?)</title\s*>", source, re.I | re.S)
    if title is None:
        raise ValueError(f"Missing <title> in {relative_source}")

    source = re.sub(r'(?i)(href|src)="(?:\.\./)+assets/', r'\1="/assets/', source)
    source = re.sub(r'(?i)(href|src)="assets/', r'\1="/assets/', source)
    if slug == "admin":
        source = source.replace('src="admin.js"', 'src="/admin/admin.js"')
    if slug == "admin-factures":
        source = re.sub(r'src="factures\.js([^"]*)"', r'src="/admin/factures.js\1"', source)
    for old, route in LINKS.items():
        source = source.replace(f'href="{old}"', f'href="{route}"')
        source = source.replace(f'href="../{old}"', f'href="{route}"')
    source = re.sub(
        r"<title>.*?</title\s*>",
        "<title><?= htmlspecialchars($pageTitle, ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8') ?></title>",
        source,
        count=1,
        flags=re.I | re.S,
    )
    output = BACKEND_VIEWS / f"{slug}.php"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        "<?php\n// Generated server-side MVC view. Edit the paired HTML source instead.\n?>\n" + source,
        encoding="utf-8",
    )


def main() -> None:
    for slug, source in PAGES.items():
        compile_view(slug, source)
    print(f"Built {len(PAGES)} PHP server-rendered views in {BACKEND_VIEWS}.")


if __name__ == "__main__":
    main()
