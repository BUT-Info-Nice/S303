#!/usr/bin/env python3
"""Complete Playwright PAGE-06 checks for Contact & support."""
from __future__ import annotations

import argparse
import os
import re
import time
from urllib.parse import urljoin, urlsplit, parse_qs

try:
    from playwright.sync_api import sync_playwright
except ImportError as error:  # pragma: no cover - optional dependency
    raise SystemExit(
        "Playwright Python is missing. Install it with: "
        "python -m pip install -e '.[browser-test]' && "
        "python -m playwright install chromium"
    ) from error


def clean(text: str) -> str:
    return " ".join(text.split())


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", default=os.getenv("SAE_BASE_URL", "http://datamining.sae.fr"))
    parser.add_argument("--headed", action="store_true")
    args = parser.parse_args()
    base = args.base_url.rstrip("/") + "/"
    url = urljoin(base, "contact")
    started = time.monotonic()
    checks = 0
    errors: list[str] = []
    mutations: list[str] = []
    http_errors: list[str] = []

    def check(label: str, condition: bool, detail: str = "") -> None:
        nonlocal checks
        if condition:
            checks += 1
            print(f"OK  {label}")
        else:
            errors.append(f"{label}{(': ' + detail) if detail else ''}")

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=not args.headed)
        context = browser.new_context(viewport={"width": 1365, "height": 900})
        page = context.new_page()
        page.on("request", lambda req: mutations.append(f"{req.method} {req.url}") if req.method not in {"GET", "HEAD", "OPTIONS"} else None)
        page.on("response", lambda res: http_errors.append(f"HTTP {res.status}: {res.url}") if res.status >= 400 else None)
        try:
            response = page.goto(url, wait_until="domcontentloaded", timeout=45_000)
            page.locator("main.contact-page h1").wait_for(timeout=15_000)
            page.locator("header.topbar .primary-nav").wait_for(timeout=15_000)
            page.locator("footer.site").wait_for(timeout=15_000)
            check("accès direct /contact, titre et contenu principal", bool(response and response.ok) and "contact" in page.title().lower())
            check("en-tête, pied de page et navigation visibles", page.locator("header.topbar").is_visible() and page.locator("footer.site").is_visible() and page.locator("header.topbar .primary-nav a").count() > 0)
            check("fil d’Ariane Contact", "Contact" in clean(page.locator(".breadcrumb").inner_text()))
            page.reload(wait_until="domcontentloaded")
            page.locator("main.contact-page h1").wait_for(timeout=15_000)
            check("rechargement direct /contact", page.locator("main.contact-page h1").is_visible())

            expected_mailto = "mailto:support@dataminer.sae.fr?subject=Demande%20d%27assistance"
            primary_mail = page.get_by_role("link", name="Préparer un e-mail")
            href = primary_mail.get_attribute("href") or ""
            parsed = urlsplit(href)
            query = parse_qs(parsed.query)
            check("CTA e-mail du support avec destinataire et sujet", parsed.scheme == "mailto" and parsed.path == "support@dataminer.sae.fr" and query.get("subject") == ["Demande d'assistance"], href)
            address = page.locator('.contact-address a[href="mailto:support@dataminer.sae.fr"]')
            check("adresse support visible et exacte", address.is_visible() and clean(address.inner_text()) == "support@dataminer.sae.fr")
            check("horaires affichés sans ambiguïté", clean(page.locator(".contact-hours-label").inner_text()) == "Du lundi au vendredi" and clean(page.locator(".contact-hours").inner_text()) == "9 h – 18 h")
            check("délai de réponse informatif", "24 h ouvrées" in clean(page.locator(".contact-response-value").inner_text()))
            check("aucun formulaire ou faux message d’envoi", page.locator("main form").count() == 0 and not re.search(r"message envoyé|demande transmise|ticket créé", clean(page.locator("main").inner_text()), re.I))
            check("aucun lien téléphonique ou numéro inventé", page.locator('a[href^="tel:"]').count() == 0 and not re.search(r"(?:\+33|0)[1-9](?:[ .-]?\d{2}){4}\b", page.locator("main").inner_text()))
            check("conseil de protection des données sensibles", all(term in clean(page.locator("main").inner_text()).lower() for term in ("mot de passe", "cookies de session", "jeton csrf")))

            faqs = page.locator("details.contact-faq-item")
            faq_count = faqs.count()
            check("questions fréquentes présentes", faq_count >= 5)
            for i in range(faq_count):
                faq = faqs.nth(i)
                summary = faq.locator("summary")
                summary.click()
                # Answers animate into view; wait beyond the documented 280 ms entrance transition.
                page.wait_for_timeout(350)
                check(f"FAQ {i + 1} ouverte au clic", faq.get_attribute("open") is not None and faq.locator("p").is_visible())
                summary.press("Enter")
                check(f"FAQ {i + 1} fermée au clavier", faq.get_attribute("open") is None)
            # Verify the first FAQ also opens from keyboard, independently of mouse activation.
            first_summary = faqs.first.locator("summary")
            first_summary.focus()
            page.keyboard.press("Space")
            check("FAQ navigable au clavier (Espace)", faqs.first.get_attribute("open") is not None)

            # All documented internal destinations should be reachable and resolve.
            local_links = page.locator("main a[href]")
            broken: list[str] = []
            for i in range(local_links.count()):
                link = local_links.nth(i)
                target = (link.get_attribute("href") or "").strip()
                if not target or target.startswith(("mailto:", "tel:", "http://", "https://", "#")):
                    continue
                resolved = urljoin(page.url, target)
                if urlsplit(resolved).netloc != urlsplit(page.url).netloc:
                    continue
                result = page.request.get(resolved, timeout=15_000)
                if not result.ok:
                    broken.append(f"{target}: HTTP {result.status}")
            check("liens internes FAQ et ressources valides", not broken, "; ".join(broken))
            for text, target in (("Documentation", "docs.html"), ("Espace client", "client/login.html"), ("Offres et tarifs", "offres.html"), ("Domaines", "domaines.html")):
                link = page.locator(f'a.contact-resource-link[href="{target}"]')
                check(f"ressource interne {text}", link.count() == 1 and text.lower() in clean(link.inner_text()).lower())

            for width in (320, 375, 768, 1024, 1440):
                page.set_viewport_size({"width": width, "height": 900})
                page.wait_for_timeout(100)
                bounds = page.evaluate("({doc: document.documentElement.scrollWidth, body: document.body.scrollWidth, width: innerWidth})")
                check(f"viewport {width}px sans débordement", bounds["doc"] <= bounds["width"] and bounds["body"] <= bounds["width"], repr(bounds))
            check("aucune action mutative", not mutations, "; ".join(mutations))
            check("aucune ressource HTTP en erreur", not http_errors, "; ".join(http_errors))
        except Exception as error:
            errors.append(f"exception pendant la recette: {type(error).__name__}: {error}")
        finally:
            browser.close()

    elapsed = time.monotonic() - started
    if errors:
        print(f"\nÉCHEC — {len(errors)} problème(s), {checks} contrôle(s) réussi(s) en {elapsed:.2f} s:")
        for error in errors:
            print(f"- {error}")
        return 1
    print(f"\nSUCCÈS — {checks} contrôles PAGE-06 en {elapsed:.2f} s; aucune action mutative.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
