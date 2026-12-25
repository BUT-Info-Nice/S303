from __future__ import annotations

import json
import re
from pathlib import Path

from .context import Context


def check_front_api(ctx: Context) -> None:
    ctx.section("Front, API et permissions")
    index = ctx.front_dir / "index.html"
    if not index.is_file():
        ctx.fail(f"Front absent : {ctx.front_dir}")
    elif "Déployez les dossiers" in index.read_text(errors="replace"):
        ctx.warn("Le front contient encore la page placeholder : déployer projet/front.")
    else:
        ctx.ok(f"Front présent dans {ctx.front_dir}.")
    if (ctx.back_dir / "public").is_dir():
        ctx.ok("Répertoire public du backend présent.")
    else:
        ctx.fail(f"Répertoire public absent : {ctx.back_dir}/public")
    api = ctx.command("curl", "-k", "-fsS", "--connect-timeout", "4", "--max-time", "12", ctx.api_url)
    if api.returncode:
        ctx.fail(f"API HTTP inaccessible : {ctx.api_url}")
    else:
        try:
            payload = json.loads(api.stdout)
            offers = payload.get("offers")
            if isinstance(offers, list) and offers:
                ctx.ok(f"API HTTP 200, JSON valide, {len(offers)} offres retournées.")
            else:
                ctx.fail("API répond, mais le JSON offres est invalide ou vide.")
        except (json.JSONDecodeError, AttributeError):
            ctx.fail("API répond, mais son JSON est invalide.")
    storage = ctx.back_dir / "storage"
    central_storage = ctx.server_root / "storage"
    if storage.is_symlink():
        if storage.resolve() == central_storage.resolve():
            ctx.ok("Lien back/storage vers le stockage centralisé valide.")
        else:
            ctx.warn("Lien back/storage présent, mais sa cible est inattendue.")
    else:
        ctx.warn("Lien symbolique back/storage non trouvé.")
    invoices = central_storage / "invoices"
    if invoices.is_dir() and __import__("os").access(invoices, __import__("os").W_OK):
        ctx.ok("Stockage des factures accessible en écriture.")
    else:
        ctx.warn("storage/invoices absent ou non inscriptible.")


def check_database(ctx: Context) -> None:
    ctx.section("MariaDB et schéma")
    login = ctx.command("mariadb", "-uroot", "-Nse", "SELECT 1")
    if login.returncode:
        ctx.warn("Connexion root locale MariaDB indisponible : contrôles SQL ignorés.")
        return
    ctx.ok("Connexion locale MariaDB root par socket.")
    count = ctx.command("mariadb", "-uroot", "-Nse",
                        f"SELECT COUNT(*) FROM information_schema.tables WHERE table_schema='{ctx.db_name}'")
    if count.returncode:
        ctx.fail(f"Base {ctx.db_name} absente ou inaccessible.")
    else:
        try:
            tables = int(count.stdout.strip())
        except ValueError:
            tables = 0
        (ctx.ok if tables >= 8 else ctx.fail)(
            f"Schéma {ctx.db_name} présent ({tables} tables)." if tables >= 8 else
            f"Schéma {ctx.db_name} incomplet : {tables} tables, 8 attendues."
        )
    offers = ctx.command("mariadb", "-uroot", "-Nse",
                         f"SELECT COUNT(*) FROM `{ctx.db_name}`.offres WHERE actif=1")
    if offers.returncode:
        ctx.fail(f"Table {ctx.db_name}.offres absente ou inaccessible.")
    else:
        try:
            active = int(offers.stdout.strip())
        except ValueError:
            active = 0
        (ctx.ok if active > 0 else ctx.fail)(
            f"Catalogue DB contient {active} offres actives." if active > 0 else "Aucune offre active en base."
        )
