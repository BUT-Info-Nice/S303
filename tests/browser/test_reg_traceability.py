#!/usr/bin/env python3
"""Validate that every CDC-to-test mapping in PLAN_TESTS_MANUELS exists in the CSV matrix."""
from __future__ import annotations

import csv
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PLAN = ROOT / "projet/tests-manuels/PLAN_TESTS_MANUELS.md"
MATRIX = ROOT / "projet/tests-manuels/MATRICE_EXECUTION.csv"


def expand(reference: str) -> list[str]:
    found: list[str] = []
    for token in re.findall(r"\b([A-Z]+-\d{2})(?:\s+à\s+([A-Z]+-\d{2}))?\b", reference):
        start, end = token
        if end:
            prefix_a, number_a = start.rsplit("-", 1)
            prefix_b, number_b = end.rsplit("-", 1)
            if prefix_a != prefix_b:
                found.extend((start, end))
            else:
                found.extend(f"{prefix_a}-{n:02d}" for n in range(int(number_a), int(number_b) + 1))
        else:
            found.append(start)
    return found


def main() -> int:
    with MATRIX.open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream, delimiter=";"))
    ids = [row["ID"].strip() for row in rows]
    duplicates = sorted({item for item in ids if ids.count(item) > 1})
    known = set(ids)
    text = PLAN.read_text(encoding="utf-8")
    section = text.split("## 8. Matrice de traçabilité exigences → tests", 1)[1].split("\n## ", 1)[0]
    missing: list[tuple[str, str]] = []
    checked = 0
    for line in section.splitlines():
        if not line.startswith("|") or "|---" in line or "Exigence / source" in line:
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if len(cells) < 2:
            continue
        requirement, references = cells[0], cells[1]
        if "ApiContractTest.php" in references:
            if not (ROOT / "projet/back/tests/ApiContractTest.php").is_file():
                missing.append((requirement, "projet/back/tests/ApiContractTest.php absent"))
            else:
                checked += 1
            continue
        refs = expand(references)
        if not refs:
            missing.append((requirement, "aucun identifiant de test reconnu"))
            continue
        absent = [ref for ref in refs if ref not in known]
        if absent:
            missing.append((requirement, ", ".join(absent)))
        else:
            checked += len(refs)
    if duplicates:
        print("ÉCHEC REG-07 — identifiants dupliqués : " + ", ".join(duplicates))
    for requirement, refs in missing:
        print(f"ÉCHEC REG-07 — {requirement}: {refs}")
    if duplicates or missing:
        return 1
    print(f"OK REG-07 — {checked} rattachements d’exigences référencent des tests existants; identifiants uniques.")
    print("INFO Contrôle de cohérence documentaire uniquement; ne valide ni l’exécution ni la conformité fonctionnelle des exigences.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
