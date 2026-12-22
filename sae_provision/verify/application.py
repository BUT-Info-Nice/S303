from __future__ import annotations

import json
import re
from pathlib import Path

from .context import Context


def check_apache(ctx: Context) -> None:
    ctx.section("Apache, PHP et TLS")
    test = ctx.command("apache2ctl", "configtest")
    (ctx.ok if test.returncode == 0 else ctx.fail)(
        "Configuration Apache valide (Syntax OK)." if test.returncode == 0 else
        f"Configuration Apache invalide : {test.stderr.strip()}"
    )
    modules = ctx.command("apache2ctl", "-M").stdout
    for name in ("rewrite", "headers", "ssl"):
        (ctx.ok if f"{name}_module" in modules else ctx.fail)(
            f"Module Apache {name} actif." if f"{name}_module" in modules else
            f"Module Apache {name} non activé."
        )
    site = Path("/etc/apache2/sites-available/sae.conf")
    checks = {
        "VirtualHost SAE activé.": Path("/etc/apache2/sites-enabled/sae.conf").exists(),
        "DocumentRoot pointe vers le front statique.": site.is_file() and
            "DocumentRoot /var/www/sae/front" in site.read_text(errors="replace"),
        "Alias /api pointe vers le backend public.": site.is_file() and
            "Alias /api /var/www/sae/back/public" in site.read_text(errors="replace"),
    }
    for label, passed in checks.items():
        (ctx.ok if passed else ctx.fail)(label if passed else f"{label[:-1]} absent ou incorrect.")
    cert = Path("/etc/ssl/certs/ssl-cert-snakeoil.pem")
    key = Path("/etc/ssl/private/ssl-cert-snakeoil.key")
    if cert.is_file() and key.is_file():
        print("[INFO] Certificat HTTPS auto-signé (snakeoil) détecté pour la SAE privée.")
    else:
        ctx.warn("Certificat SSL Apache attendu non détecté.")


def check_architecture(ctx: Context) -> None:
    ctx.section("Architecture applicative MVC")
    required = [
        "public/index.php", "public/.htaccess", "config/config.php", "config/database.sql",
        "app/Core/Router.php", "app/Core/Request.php", "app/Core/Response.php",
        "app/Core/Database.php", "app/Core/Controller.php", "app/Core/Model.php",
        "app/Core/View.php", "app/Controllers/OfferController.php", "app/Models/Offre.php",
        "app/Services/Provisionner.php",
    ]
    for relative in required:
        path = ctx.back_dir / relative
        (ctx.ok if path.is_file() else ctx.fail)(
            f"Élément MVC présent : {relative}." if path.is_file() else f"Élément MVC absent : {path}"
        )
    for layer in ("Core", "Controllers", "Models", "Services"):
        path = ctx.back_dir / "app" / layer
        (ctx.ok if path.is_dir() else ctx.fail)(f"Couche app/{layer} présente." if path.is_dir() else f"Couche app/{layer} absente.")
    entry = ctx.back_dir / "public/index.php"
    content = entry.read_text(errors="replace") if entry.is_file() else ""
    (ctx.ok if "new Router" in content and "dispatch" in content else ctx.fail)(
        "Point d’entrée délègue au routeur maison." if "new Router" in content and "dispatch" in content else
        "Le point d’entrée ne semble pas dispatcher les routes MVC."
    )
    config = ctx.back_dir / "config/config.php"
    autoload = config.is_file() and "spl_autoload_register" in config.read_text(errors="replace")
    (ctx.ok if autoload else ctx.fail)("Autoload PHP maison présent." if autoload else "Autoload maison absent.")
    for manifest in (ctx.back_dir / "composer.json", ctx.back_dir / "composer.lock"):
        if manifest.is_file() and re.search(
            r'"(?:laravel/framework|symfony/[^" ]+|cakephp/cakephp|codeigniter4/framework|slim/slim|yiisoft/yii2|laminas/[^" ]+)"',
            manifest.read_text(errors="replace"), re.I,
        ):
            ctx.fail(f"Dépendance de framework détectée dans {manifest}.")
    lint_files = list(ctx.back_dir.rglob("*.php"))
    for php_file in lint_files:
        result = ctx.command("php", "-l", str(php_file))
        if result.returncode:
            ctx.fail(f"Erreur de syntaxe PHP : {php_file}")
    if lint_files and all(ctx.command("php", "-l", str(f)).returncode == 0 for f in lint_files):
        ctx.ok("Tous les fichiers PHP passent php -l.")
