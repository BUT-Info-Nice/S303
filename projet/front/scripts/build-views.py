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
    theme_bootstrap = '''<script data-theme-bootstrap>
      (function () {
        try {
          var theme = localStorage.getItem('dm-theme');
          if (theme === 'light' || theme === 'dark') {
            document.documentElement.setAttribute('data-theme', theme);
          }
        } catch (_) {}
      })();
    </script>'''
    if 'data-theme-bootstrap' not in source:
        source = re.sub(r'(?i)<head(\s[^>]*)?>', lambda match: match.group(0) + '\n    ' + theme_bootstrap, source, count=1)
    title = re.search(r"<title>(.*?)</title\s*>", source, re.I | re.S)
    if title is None:
        raise ValueError(f"Missing <title> in {relative_source}")

    source = re.sub(r'(?i)(href|src)="(?:\.\./)+assets/', r'\1="/assets/', source)
    source = re.sub(r'(?i)(href|src)="assets/', r'\1="/assets/', source)
    if slug == "admin":
        source = source.replace('src="admin.js"', 'src="/admin/admin.js"')
    if slug == "admin-factures":
        source = re.sub(r'src="factures\.js([^"]*)"', r'src="/admin/factures.js\1"', source)
        guard = '''<?php
$demoAdminToken = '';
$remoteIp = $_SERVER['REMOTE_ADDR'] ?? '';
$allowedDemoIp = $_SERVER['ADMIN_DEMO_ALLOWED_IP'] ?? getenv('ADMIN_DEMO_ALLOWED_IP') ?: '';
$showDemoToken = ($_SERVER['ADMIN_DEMO_SHOW_TOKEN'] ?? getenv('ADMIN_DEMO_SHOW_TOKEN')) === '1';
$remotePacked = is_string($remoteIp) ? @inet_pton($remoteIp) : false;
$allowedPacked = is_string($allowedDemoIp) ? @inet_pton($allowedDemoIp) : false;
$isTailscaleIpv4 = is_string($remotePacked) && strlen($remotePacked) === 4
    && ord($remotePacked[0]) === 100 && (ord($remotePacked[1]) & 0xC0) === 0x40;
$isHttps = (!empty($_SERVER['HTTPS']) && $_SERVER['HTTPS'] !== 'off')
    || (string) ($_SERVER['SERVER_PORT'] ?? '') === '443';
$adminToken = (string) (getenv('FACTURE_ADMIN_TOKEN') ?: '');
if ($showDemoToken && $isHttps && $adminToken !== '' && $isTailscaleIpv4
    && is_string($allowedPacked) && strlen($allowedPacked) === 4
    && hash_equals($allowedDemoIp, $remoteIp)) {
    $demoAdminToken = $adminToken;
}
header('Cache-Control: no-store, no-cache, must-revalidate, private');
header('Pragma: no-cache');
?>'''
        token_slot = '''<?php if ($demoAdminToken !== ''): ?>
      <div class="invoice-demo-token" role="note" aria-label="Jeton de démonstration autorisé">
        <strong>Jeton de démonstration — VM Tailscale autorisée</strong>
        <code><?= htmlspecialchars($demoAdminToken, ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8') ?></code>
        <small>Visible uniquement sur HTTPS depuis l’adresse Tailscale autorisée, si l’option de démo est activée côté serveur.</small>
      </div>
      <?php endif; ?>'''
        source = source.replace('<!-- ADMIN_DEMO_TOKEN_SERVER_GUARD -->', guard)
        source = source.replace('<!-- ADMIN_DEMO_TOKEN_SLOT -->', token_slot)
    if slug in {"login", "register"}:
        guard = '''<?php
$demoClientEmail = '';
$demoClientPassword = '';
$remoteIp = $_SERVER['REMOTE_ADDR'] ?? '';
$allowedDemoIp = $_SERVER['ADMIN_DEMO_ALLOWED_IP'] ?? getenv('ADMIN_DEMO_ALLOWED_IP') ?: '';
$showDemoCredentials = getenv('ADMIN_DEMO_SHOW_CREDENTIALS') !== '0';
$remotePacked = is_string($remoteIp) ? @inet_pton($remoteIp) : false;
$allowedPacked = is_string($allowedDemoIp) ? @inet_pton($allowedDemoIp) : false;
$isTailscaleIpv4 = is_string($remotePacked) && strlen($remotePacked) === 4
    && ord($remotePacked[0]) === 100 && (ord($remotePacked[1]) & 0xC0) === 0x40;
$isHttps = (!empty($_SERVER['HTTPS']) && $_SERVER['HTTPS'] !== 'off')
    || (string) ($_SERVER['SERVER_PORT'] ?? '') === '443';
$configuredDemoEmail = (string) (getenv('ADMIN_DEMO_CLIENT_EMAIL') ?: 'client@webclient.fr');
$configuredDemoPassword = (string) (getenv('ADMIN_DEMO_CLIENT_PASSWORD') ?: 'sae2026');
if ($showDemoCredentials && $isHttps && $isTailscaleIpv4
    && is_string($allowedPacked) && strlen($allowedPacked) === 4
    && hash_equals($allowedDemoIp, $remoteIp)
    && $configuredDemoEmail !== '' && $configuredDemoPassword !== '') {
    $demoClientEmail = $configuredDemoEmail;
    $demoClientPassword = $configuredDemoPassword;
}
header('Cache-Control: no-store, no-cache, must-revalidate, private');
header('Pragma: no-cache');
?>'''
        slot = '''<?php if ($demoClientEmail !== '' && $demoClientPassword !== ''): ?>
            <aside class="demo-credential-card" role="note" aria-label="Identifiants du compte de démonstration">
              <div><strong>Compte de démonstration</strong><span>Réservé à la VM Tailscale autorisée</span></div>
              <dl><dt>Adresse courriel</dt><dd><code><?= htmlspecialchars($demoClientEmail, ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8') ?></code></dd>
                <dt>Mot de passe</dt><dd><code><?= htmlspecialchars($demoClientPassword, ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8') ?></code></dd></dl>
            </aside>
            <?php endif; ?>'''
        source = source.replace('<!-- DEMO_CREDENTIALS_SERVER_GUARD -->', guard)
        source = source.replace('<!-- DEMO_CREDENTIALS_SLOT -->', slot)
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
