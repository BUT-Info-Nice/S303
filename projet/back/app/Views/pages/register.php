<?php
// Generated server-side MVC view. Edit the paired HTML source instead.
?>
<?php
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
?>
<!doctype html>
<html lang="fr" data-theme="light">
  <head>
    <script data-theme-bootstrap>
      (function () {
        try {
          var theme = localStorage.getItem('dm-theme');
          if (theme === 'light' || theme === 'dark') {
            document.documentElement.setAttribute('data-theme', theme);
          }
        } catch (_) {}
      })();
    </script>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <title><?= htmlspecialchars($pageTitle, ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8') ?></title>
    <link rel="stylesheet" href="/assets/css/design-system.css?v=notification-icons-1" />
    <link rel="stylesheet" href="/assets/css/pages.css?v=demo-credentials-1" />
  </head>
  <body>
    <div data-site-header data-root="." data-page="register" data-audience="client" data-search="false"></div>

    <main class="layout">
      <div class="breadcrumb">
        <a href="/">Accueil</a><span class="sep">/</span
        ><span class="crumb-current">Espace client</span>
      </div>

      <section class="section">
        <div class="card auth-card">
          <div class="c-head"><b>Créer un compte client</b></div>
          <div class="c-body">
            <div id="register-alert" class="alert alert-danger hide" role="alert"></div>
            <?php if ($demoClientEmail !== '' && $demoClientPassword !== ''): ?>
            <aside class="demo-credential-card" role="note" aria-label="Identifiants du compte de démonstration">
              <div><strong>Compte de démonstration</strong><span>Réservé à la VM Tailscale autorisée</span></div>
              <dl><dt>Adresse courriel</dt><dd><code><?= htmlspecialchars($demoClientEmail, ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8') ?></code></dd>
                <dt>Mot de passe</dt><dd><code><?= htmlspecialchars($demoClientPassword, ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8') ?></code></dd></dl>
            </aside>
            <?php endif; ?>
            <form id="register-form">
              <div class="field"><label class="label" for="nom">Nom complet</label><input class="input" id="nom" name="nom" maxlength="120" required autocomplete="name" /></div>
              <div class="field"><label class="label" for="email">Adresse courriel</label><input class="input" type="email" id="email" name="email" maxlength="160" required autocomplete="email" /></div>
              <div class="field"><label class="label" for="telephone">Téléphone (facultatif)</label><input class="input" type="tel" id="telephone" name="telephone" maxlength="30" autocomplete="tel" /></div>
              <div class="field"><label class="label" for="password">Mot de passe</label><input class="input" type="password" id="password" name="password" required minlength="8" autocomplete="new-password" aria-describedby="password-help" /><small id="password-help" class="muted">Au moins 8 caractères, une majuscule, une minuscule et un chiffre.</small></div>
              <div class="field"><label class="label" for="password-confirm">Confirmer le mot de passe</label><input class="input" type="password" id="password-confirm" required autocomplete="new-password" /></div>
              <button class="btn btn-primary btn-md btn-block" type="submit">Créer mon compte</button>
            </form>
            <div class="divider"></div>
            <p class="muted center" style="font-size: 13px">
              Déjà client ? <a href="/espace-client">Connectez-vous</a>.
            </p>
          </div>
        </div>
      </section>
    </main>

    <div data-site-footer data-root="."></div>

    <script>
      window.DATAMINING_CONFIG = { apiBase: '/api' };
      window.DATAMINING = window.DATAMINING || {};
    </script>
    <script src="/assets/js/api.js"></script>
    <script src="/assets/js/api/validation.js"></script>
    <script src="/assets/js/api/resources/auth.js"></script>
    <script src="/assets/js/api/resources/offers.js"></script>
    <script src="/assets/js/api/resources/services.js"></script>
    <script src="/assets/js/api/resources/cart.js?v=cart-shortcut-1"></script>
    <script src="/assets/js/api/resources/orders.js"></script>
    <script src="/assets/js/api/resources/dashboard.js"></script>
    <script src="/assets/js/api/resources/invoices.js"></script>
    <script src="/assets/js/api/resources/search.js"></script>
    <script src="/assets/js/app/theme.js"></script>
    <script src="/assets/js/app/search.js"></script>
    <script src="/assets/js/app/tabs.js"></script>
    <script src="/assets/js/app/overlays.js"></script>
    <script src="/assets/js/app/bootstrap.js"></script>
    <script src="/assets/js/components/site-shell.js?v=site-icons-notifications-1"></script>
    <script src="/assets/js/app.js"></script>
    <script src="/assets/js/pages/register.js"></script>
  </body>
</html>
