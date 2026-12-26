#!/usr/bin/env python3
"""La ligne bleue des onglets doit rester visible au-dessus des boutons.

Constaté sur l'instance cliente : `.tab-indicator` est le **premier** enfant de
`.nav-tabs`, et les boutons qui suivent sont positionnés (`position: relative`).
À z-index égal, l'ordre du DOM l'emporte : le fond de survol d'un onglet
(`--blue-50`) recouvrait la ligne de 2 px, qui disparaissait sous le bouton.

Ces contrôles fixent les deux moitiés de la règle : la ligne est peinte au-dessus
des onglets, et elle ne capte aucun clic.
"""
from __future__ import annotations

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CSS = ROOT / "projet/front/assets/css/design-system.css"
VIEW = ROOT / "projet/back/app/Views/pages/dashboard.php"


def rule(css: str, selector: str) -> str:
    """Corps de la règle `selector { ... }` (chaîne vide si absente)."""
    match = re.search(rf"(?m)^{re.escape(selector)}\s*\{{(.*?)\}}", css, re.S)
    return match.group(1) if match else ""


def declarations(body: str) -> dict[str, str]:
    found: dict[str, str] = {}
    for line in body.splitlines():
        line = re.sub(r"/\*.*?\*/", "", line).strip()
        if ":" in line and line.endswith(";"):
            name, _, value = line.partition(":")
            found[name.strip()] = value.strip().rstrip(";")
    return found


class TabIndicatorContract(unittest.TestCase):
    def setUp(self):
        self.css = CSS.read_text(encoding="utf-8")

    def test_the_indicator_is_painted_above_the_buttons(self):
        indicator = declarations(rule(self.css, ".tab-indicator"))
        self.assertEqual(indicator.get("position"), "absolute")
        self.assertIn("z-index", indicator, "sans z-index, les boutons du DOM la recouvrent")
        self.assertGreater(int(indicator["z-index"]), 0)

    def test_the_buttons_do_not_outrank_the_indicator(self):
        buttons = declarations(rule(self.css, ".nav-tabs button"))
        if "z-index" in buttons:
            self.assertLessEqual(int(buttons["z-index"]), 0)

    def test_the_indicator_stays_out_of_the_way(self):
        indicator = declarations(rule(self.css, ".tab-indicator"))
        self.assertEqual(indicator.get("pointer-events"), "none")

    def test_the_markup_still_carries_the_indicator(self):
        view = VIEW.read_text(encoding="utf-8")
        self.assertIn('class="tab-indicator"', view)
        self.assertLess(view.index('class="tab-indicator"'), view.index('data-tab="overview"'))


if __name__ == "__main__":
    unittest.main()
