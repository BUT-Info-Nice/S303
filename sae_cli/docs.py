from __future__ import annotations

from pathlib import Path

from .config import Settings

PDF_DESCRIPTIONS = {
    "cahier-des-charges/Cahier_des_charges_SAE_S3.01_DataMining.pdf": "Cahier des charges SAE : besoins, périmètre et critères.",
    "uploads/IDV-F-2024_046_exemplefacture_projetcompta.pdf": "Exemple de facture PDF fourni dans les ressources.",
    "uploads/ProjetSocieteDataMining-2026-2027.pdf": "Sujet source du projet de société DataMining.",
}


def document_inventory(settings: Settings) -> None:
    print("\n=== Documentation du dépôt (.md et .pdf) ===")
    print(f"{'Rôle / description':94} Fichier")
    print(f"{'-' * 94} -------")
    count = 0
    for path in sorted(p for p in settings.root.rglob("*") if p.is_file() and p.suffix.lower() in {".md", ".pdf"} and ".git" not in p.parts):
        relative = path.relative_to(settings.root).as_posix()
        description = PDF_DESCRIPTIONS.get(relative, "Document PDF de référence / ressource du dépôt.")
        if path.suffix.lower() == ".md":
            try:
                lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
                first = next((line.strip().lstrip("# ").strip() for line in lines if line.strip() and not line.lstrip().startswith((">", "<!--"))), "")
                description = first or "Document de référence du projet."
            except OSError:
                description = "Document Markdown du projet."
        print(f"{description[:92]:94} {relative}")
        count += 1
    print(f"\nTotal : {count} document(s) Markdown/PDF.")


def architecture_summary() -> None:
    print(r"""
Architecture attendue / déployée
  Navigateur (VM cliente) --HTTP/HTTPS--> Apache 2.4 (VM sae-server)
  Front statique : /var/www/sae/front
  API PHP : /api -> /var/www/sae/back/public/index.php
  Routeur maison -> Controllers -> Models/PDO -> MariaDB (datamining)
  Services : BIND9, Postfix, Dovecot, rsync
  Administration : SSH/SFTP; accès de labo isolé par NAT + réseau host-only.

Organisation MVC
  projet/back/public/ : entrée HTTP et réécriture d’URL
  projet/back/app/Core/ : Request, Router, Response, Database et sécurité
  projet/back/app/Controllers/ : orchestration HTTP/métier
  projet/back/app/Models/ : accès aux entités métier
  projet/back/app/Services/ : facture PDF et provisioning
  projet/back/config/ : configuration PHP et schéma SQL
  projet/front/ : HTML/CSS/JavaScript statique consommant /api/*

Écarts à retenir
  - Le code utilise MariaDB/MySQL (pas de backend PostgreSQL alternatif).
  - Le paiement est simulé; le provisioning système réel n’est pas activé partout.
  - La suite de tests serveur ne valide pas à elle seule tous les parcours fonctionnels.
  - Le certificat snakeoil est prévu pour la démo scolaire privée, non publique.
""")
