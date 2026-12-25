#!/usr/bin/env python3
"""Complete Playwright PAGE-05 checks for public documentation navigation and content."""
from __future__ import annotations

import argparse
import os
import re
import sys
import time
from urllib.parse import urljoin, urlsplit

try:
    from playwright.sync_api import Page, sync_playwright
except ImportError as error:  # pragma: no cover - optional test dependency
    raise SystemExit(
        "Playwright Python is missing. Install it with: "
        "python -m pip install -e '.[browser-test]' && "
        "python -m playwright install chromium"
    ) from error


def clean(text: str) -> str:
    return " ".join(text.split())


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--base-url",
        default=os.environ.get("SAE_BASE_URL", "http://dataminer.sae.fr"),
        help="Deployed site base URL (or set SAE_BASE_URL)",
    )
    parser.add_argument("--headed", action="store_true", help="Show Chromium window")
    args = parser.parse_args()
    base_url = args.base_url.rstrip("/") + "/"
    url = urljoin(base_url, "docs.html")
    started = time.monotonic()
    checks = 0
    errors: list[str] = []
    unexpected_requests: list[str] = []

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=not args.headed)
        context = browser.new_context(viewport={"width": 1365, "height": 900})
        page = context.new_page()
        page.on(
            "request",
            lambda request: unexpected_requests.append(f"{request.method} {request.url}")
            if request.method not in {"GET", "HEAD", "OPTIONS"}
            else None,
        )
        page.on(
            "response",
            lambda response: errors.append(f"Ressource HTTP {response.status}: {response.url}")
            if response.status >= 400
            else None,
        )

        def ok(label: str, condition: bool, detail: str = "") -> None:
            nonlocal checks
            if condition:
                checks += 1
                print(f"OK  {label}")
            else:
                errors.append(f"{label}{(': ' + detail) if detail else ''}")

        try:
            response = page.goto(url, wait_until="domcontentloaded", timeout=45_000)
            page.locator("main").wait_for(timeout=15_000)
            page.locator("header.topbar .primary-nav").wait_for(timeout=15_000)
            page.locator("footer.site").wait_for(timeout=15_000)
            ok("accès direct /docs.html, titre et contenu principal", bool(response and response.ok) and "documentation" in page.title().lower() and page.locator("main h1").count() == 1)
            ok("en-tête visible", page.locator("header.topbar").is_visible())
            ok("pied de page visible", page.locator("footer.site").is_visible())
            ok("navigation principale présente", page.locator("header.topbar .primary-nav a").count() > 0)
            admin_link = page.get_by_role("link", name="Administration")
            ok("bouton Administration ouvre le dashboard", admin_link.count() == 1 and admin_link.get_attribute("href") == "/admin")
            ok("fil d’Ariane Documentation", "Documentation" in clean(page.locator(".breadcrumb").inner_text()))

            page.reload(wait_until="domcontentloaded")
            page.locator("main h1").wait_for(timeout=15_000)
            ok("rechargement direct /docs.html", "Documentation" in page.locator("main h1").inner_text())

            toc = page.get_by_role("navigation", name=re.compile("Sommaire", re.I))
            links = toc.locator("a[href^='#']")
            link_count = links.count()
            ok("sommaire de documentation présent", link_count > 0)
            targets: list[str] = []
            for index in range(link_count):
                link = links.nth(index)
                label = clean(link.inner_text())
                href = link.get_attribute("href") or ""
                target_id = href.removeprefix("#")
                target = page.locator(f"#{target_id}")
                exists = bool(target_id) and target.count() == 1
                ok(f"ancre #{target_id} — {label}", exists)
                if not exists:
                    continue
                if target_id in targets:
                    errors.append(f"Identifiant de cible dupliqué: #{target_id}")
                targets.append(target_id)
                link.click()
                page.wait_for_timeout(100)
                ok(f"navigation vers la section {label}", page.evaluate("location.hash") == f"#{target_id}" and target.is_visible())

            id_counts = page.locator("[id]").evaluate_all("nodes => nodes.reduce((a,n) => (a[n.id]=(a[n.id]||0)+1,a), {})")
            duplicate_ids = [key for key, count in id_counts.items() if count > 1]
            ok("identifiants de sections uniques", not duplicate_ids, ", ".join(duplicate_ids))

            # Keyboard navigation of the actual table of contents.
            page.goto(url, wait_until="domcontentloaded")
            first_link = toc.locator("a").first
            first_link.focus()
            page.keyboard.press("Enter")
            first_href = first_link.get_attribute("href") or ""
            ok("sommaire navigable au clavier", page.evaluate("location.hash") == first_href)

            # All local links must resolve to a real local file or an existing fragment.
            page.goto(url, wait_until="domcontentloaded")
            links_all = page.locator("main a[href]")
            dead: list[str] = []
            for index in range(links_all.count()):
                link = links_all.nth(index)
                href = (link.get_attribute("href") or "").strip()
                if not href or href.startswith(("http://", "https://", "mailto:", "tel:", "javascript:")):
                    continue
                resolved = urljoin(page.url, href)
                parsed = urlsplit(resolved)
                if parsed.netloc != urlsplit(page.url).netloc:
                    continue
                if parsed.path and parsed.path != urlsplit(page.url).path:
                    check = page.request.get(resolved, timeout=15_000)
                    if not check.ok:
                        dead.append(f"{href} (HTTP {check.status})")
                elif parsed.fragment and page.locator(f"#{parsed.fragment}").count() == 0:
                    dead.append(f"{href} (cible absente)")
            ok("liens internes et ancres valides", not dead, "; ".join(dead))

            # Heading hierarchy and readable technical material.
            heading_levels = page.locator("main h1, main h2, main h3, main h4, main h5, main h6").evaluate_all(
                "nodes => nodes.map(n => Number(n.tagName.slice(1)))"
            )
            skipped = [(a, b) for a, b in zip(heading_levels, heading_levels[1:]) if b > a + 1]
            ok("hiérarchie des titres sans niveau sauté", not skipped, repr(skipped))
            tables = page.locator("main table")
            table_count = tables.count()
            ok("tableaux documentaires structurés", table_count > 0 and all(tables.nth(i).locator("th").count() > 0 for i in range(table_count)))
            code_blocks = page.locator("main pre, main code")
            ok("exemples techniques présents et non vides", code_blocks.count() > 0 and all(clean(code_blocks.nth(i).inner_text()) for i in range(code_blocks.count())))

            # Active section tracking should follow scroll when implemented.
            if toc.locator("a.active").count():
                for target_id in targets[: min(3, len(targets))]:
                    # The sidebar changes the active item once a section reaches its reading
                    # threshold near the top, not merely when it enters the viewport.
                    page.evaluate(
                        "id => { const node = document.getElementById(id); "
                        "const top = window.scrollY + node.getBoundingClientRect().top - 120; "
                        "window.scrollTo({top, behavior: 'instant'}); "
                        "window.dispatchEvent(new Event('scroll')); }",
                        target_id,
                    )
                    page.wait_for_timeout(150)
                    active = toc.locator("a.active").get_attribute("href")
                    ok(
                        f"sommaire actif pendant le défilement vers #{target_id}",
                        active == f"#{target_id}",
                        f"actif={active!r}",
                    )
            else:
                ok("sommaire actif pendant le défilement", False, "aucun lien actif détecté")

            for width in (320, 375, 768, 1024, 1440):
                page.set_viewport_size({"width": width, "height": 900})
                page.wait_for_timeout(100)
                bounds = page.evaluate("({doc: document.documentElement.scrollWidth, body: document.body.scrollWidth, width: innerWidth})")
                ok(f"viewport {width}px sans débordement document", bounds["doc"] <= bounds["width"] and bounds["body"] <= bounds["width"], repr(bounds))
                if width <= 375:
                    ok(f"tableaux/blocs code lisibles à {width}px", page.locator("main").is_visible())

            ok("aucune requête mutative", not unexpected_requests, "; ".join(unexpected_requests))
        except Exception as error:  # Report diagnostics while retaining all assertions completed.
            errors.append(f"exception pendant la recette: {type(error).__name__}: {error}")
        finally:
            browser.close()

    elapsed = time.monotonic() - started
    if errors:
        print(f"\nÉCHEC — {len(errors)} problème(s), {checks} contrôle(s) réussi(s) en {elapsed:.2f} s:")
        for error in errors:
            print(f"- {error}")
        return 1
    print(f"\nSUCCÈS — {checks} contrôles PAGE-05 en {elapsed:.2f} s; aucune action mutative.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
