#!/usr/bin/env python3
"""Read-only DB test of PDF rendering using an in-memory invoice fixture."""
from __future__ import annotations
import os
import shutil
import subprocess
import sys
import tempfile
import unicodedata
from pathlib import Path

from test_card_isolated_db.terminal import orange, red
ROOT = Path(__file__).resolve().parents[2]
CONFIG = ROOT / "projet/back/config/config.php"
SERVICE = ROOT / "projet/back/app/Services/FacturePdf.php"


def main() -> int:
    php = shutil.which("php")
    extractor = shutil.which("pdftotext")
    try:
        from pypdf import PdfReader
    except ImportError:
        PdfReader = None
    if not php:
        print("PHP CLI requis pour FACT-09.", file=sys.stderr)
        return 2
    if not extractor and PdfReader is None:
        print(orange("NON LIVRÉ FACT-09 — installe pypdf dans le venv (`python -m pip install pypdf`) ou Poppler (`pdftotext`) ; aucune base créée ni modifiée"), file=sys.stderr)
        return 3
    temp_dir = tempfile.mkdtemp(prefix="sae-fact09-")
    try:
        code = r'''require $argv[1]; require $argv[2];
$f = ['numero'=>'F-2026-0099','statut'=>'payee','date_emission'=>'2026-12-20','echeance'=>'2027-01-19','montant_ht'=>10.00,'montant_ttc'=>12.00];
$c = ['nom'=>'Demo Invoice Client','email'=>'finance@example.invalid'];
$l = [['description'=>'Service test','qte'=>1,'prix_ht'=>10.00,'total_ht'=>10.00]];
echo (new FacturePdf())->generer($f,$c,$l);'''
        env = {**os.environ, "INVOICE_DIR": temp_dir}
        generated = subprocess.run([php, "-r", code, str(CONFIG), str(SERVICE)], env=env,
                                   capture_output=True, text=True, check=False)
        if generated.returncode:
            raise RuntimeError("Génération locale de fixture PDF impossible: " + generated.stderr.strip())
        pdf_path = Path(generated.stdout.strip())
        if not pdf_path.is_file() or not pdf_path.read_bytes().startswith(b"%PDF"):
            raise RuntimeError("Le générateur n'a pas produit un PDF valide.")
        if PdfReader is not None:
            reader = PdfReader(pdf_path)
            page_count = len(reader.pages)
            text = " ".join((page.extract_text() or "") for page in reader.pages)
        else:
            extracted = subprocess.run([extractor, pdf_path.as_posix(), "-"], capture_output=True,
                                       text=True, check=False)
            if extracted.returncode:
                raise RuntimeError("Extraction du PDF impossible: " + extracted.stderr.strip())
            text = extracted.stdout
            pdfinfo = shutil.which("pdfinfo")
            if not pdfinfo:
                raise RuntimeError("Vérification du nombre de pages requiert pypdf ou pdfinfo (poppler-utils).")
            info = subprocess.run([pdfinfo, pdf_path.as_posix()], capture_output=True, text=True, check=False)
            if info.returncode:
                raise RuntimeError("Lecture des métadonnées PDF impossible: " + info.stderr.strip())
            page_line = next((line for line in info.stdout.splitlines() if line.startswith("Pages:")), "")
            page_count = int(page_line.split(":", 1)[1].strip()) if page_line else 0
        if page_count != 1:
            raise RuntimeError(f"La facture doit tenir sur une page; pages générées: {page_count}.")
        text = unicodedata.normalize("NFKD", " ".join(text.split())).encode("ascii", "ignore").decode().lower()
        expected = ["dm datamining", "f-2026-0099", "demo invoice client", "finance@example.invalid",
                    "emis le", "echeance", "service", "qte", "pu ht", "total ht",
                    "sous-total ht", "tva 20 %", "total ttc"]
        missing = [token for token in expected if token.lower() not in text]
        if missing:
            raise RuntimeError("Champs absents du PDF extrait: " + ", ".join(missing))
        print("OK  FACT-09 — PDF réel généré/extrait, une page, champs du modèle présents; aucune base créée")
        return 0
    except (OSError, RuntimeError, subprocess.SubprocessError) as error:
        print(red(f"ÉCHEC FACT-09 — {error}", sys.stderr), file=sys.stderr)
        return 1
    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)


if __name__ == "__main__":
    raise SystemExit(main())
