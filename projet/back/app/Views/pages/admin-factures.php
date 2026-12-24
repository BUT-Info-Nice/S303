<?php
// Generated server-side MVC view. Edit the paired HTML source instead.
?>
<?php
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
  <meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1">
  <title><?= htmlspecialchars($pageTitle, ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8') ?></title>
  <link rel="stylesheet" href="/assets/css/design-system.css?v=checkout-actions-1"><link rel="stylesheet" href="/assets/css/pages.css">
  <style>
    body.invoice-admin-page{min-height:100vh;background:var(--bg)}
    .invoice-admin-layout{max-width:1560px;margin:0 auto;padding:clamp(20px,3vw,42px)}
    .admin-breadcrumb{display:flex;align-items:center;gap:9px;margin-bottom:20px;color:var(--text-muted);font-size:13px}.admin-breadcrumb a{color:var(--text-muted);text-decoration:none}.admin-breadcrumb a:hover{color:var(--primary,#2563eb);text-decoration:underline}.admin-breadcrumb [aria-current=page]{color:var(--text);font-weight:650}.admin-breadcrumb-separator{color:var(--text-muted)}
    .invoice-admin-heading{display:flex;justify-content:space-between;align-items:flex-start;gap:20px;margin-bottom:22px}.invoice-admin-heading h1{margin:0 0 8px;font-size:clamp(28px,3vw,36px);letter-spacing:-.035em}.invoice-admin-heading p{margin:0;color:var(--text-muted);line-height:1.55}
    #admin-dashboard-link{display:inline-flex;align-items:center;gap:8px;flex:0 0 auto;min-height:40px;padding:0 14px;border:1px solid var(--border-strong);border-radius:10px;background:var(--surface);color:var(--text);font-size:13px;font-weight:650;text-decoration:none;transition:background .16s,border-color .16s,color .16s,box-shadow .16s}
    #admin-dashboard-link:hover{border-color:#93c5fd;background:#eff6ff;color:#1d4ed8;box-shadow:0 2px 6px rgba(37,99,235,.12)}#admin-dashboard-link:focus-visible{outline:3px solid rgba(37,99,235,.25);outline-offset:2px}
    .invoice-auth-card,.invoice-table-card{border:1px solid var(--border);border-radius:16px;background:var(--surface);box-shadow:var(--shadow-sm)}
    .invoice-auth-card .c-body{display:grid;gap:12px;padding:22px 24px}.invoice-auth-card .label{margin:0;font-weight:650}.invoice-auth-card .input{width:100%;min-height:46px;border:1px solid var(--border-strong);border-radius:10px;padding:0 13px}
    .invoice-demo-token{display:grid;gap:8px;padding:13px 15px;border:1px solid var(--blue-200);border-radius:11px;background:var(--blue-50);color:var(--text);font-size:13px}.invoice-demo-token code{display:block;padding:10px 12px;border:1px solid var(--border);border-radius:8px;background:var(--surface);font:600 13px var(--mono);overflow-wrap:anywhere;user-select:all}.invoice-demo-token small{color:var(--text-muted);line-height:1.45}
    #load-invoices{justify-self:start;min-height:42px;margin-top:2px;padding:0 18px;border:1px solid #1d4ed8;border-radius:11px;background:#2563eb;color:#fff;font-weight:650;box-shadow:0 2px 4px rgba(30,64,175,.18),inset 0 1px 0 rgba(255,255,255,.18);transition:background .16s,border-color .16s,box-shadow .16s,transform .16s}
    #load-invoices:hover{border-color:#1e40af;background:#1d4ed8;box-shadow:0 4px 10px rgba(37,99,235,.24);transform:translateY(-1px)}#load-invoices:active{background:#1e40af;transform:translateY(0)}#load-invoices:focus-visible{outline:3px solid rgba(37,99,235,.28);outline-offset:2px}
    .invoice-table-card{margin-top:20px;overflow:auto}.invoice-table-card .table{width:100%;min-width:1240px;border-collapse:separate;border-spacing:0}.invoice-table-card .table th{padding:14px 16px;background:var(--bg);color:var(--text-muted);font-size:12px;font-weight:750;letter-spacing:.05em;text-align:left}.invoice-table-card .table td{padding:14px 16px;border-top:1px solid var(--border);vertical-align:middle}.invoice-table-card .table tbody tr:hover{background:var(--blue-50)}
    .invoice-client-search{display:block;width:min(100%,250px);min-width:170px;height:36px;margin-top:9px;padding:0 10px;border:1px solid var(--border-strong);border-radius:8px;background:var(--surface);color:var(--text);font:500 12px system-ui,sans-serif;letter-spacing:normal}.invoice-client-search:focus-visible{outline:3px solid rgba(37,99,235,.22);outline-offset:2px;border-color:#60a5fa}.invoice-client-search::placeholder{color:var(--text-muted);font-weight:400}
    .invoice-table-card .table th:first-child{border-top-left-radius:14px}.invoice-table-card .table th:last-child{border-top-right-radius:14px}.invoice-table-card .table th:last-child,.invoice-table-card .table td:last-child{min-width:650px}
    .invoice-action-groups{display:grid;gap:10px;min-width:610px}.invoice-action-group{display:grid;gap:9px;padding:11px 12px;border:1px solid var(--border);border-radius:11px;background:var(--surface)}.invoice-action-group h3{margin:0;color:var(--text-muted);font-size:11px;font-weight:750;letter-spacing:.045em;text-transform:uppercase}
    .invoice-workflow-fields{display:grid;grid-template-columns:auto minmax(170px,220px) auto;align-items:end;gap:10px}.invoice-credit-fields{display:grid;grid-template-columns:minmax(140px,.65fr) minmax(220px,1fr) auto;align-items:end;gap:10px}.invoice-inline-field{display:grid;gap:5px;min-width:0;color:var(--text-muted);font-size:11px;font-weight:650}.invoice-inline-field .input{width:100%;min-width:0;height:38px;padding:0 10px;border:1px solid var(--border-strong);border-radius:8px;background:var(--surface);color:var(--text);font:inherit;font-size:13px}
    .invoice-table-card .btn{min-height:38px;padding:0 14px;border:1px solid var(--border-strong);border-radius:9px;background:var(--surface);color:var(--text);font-weight:650;white-space:nowrap;transition:background .15s,border-color .15s,color .15s,box-shadow .15s}.invoice-table-card .btn:hover{border-color:#93c5fd;background:#eff6ff;color:#1d4ed8;box-shadow:0 2px 6px rgba(37,99,235,.1)}.invoice-table-card .btn:focus-visible{outline:3px solid rgba(37,99,235,.25);outline-offset:2px}
    .invoice-admin-status{min-height:20px;margin:2px 0 0;color:var(--text-muted);font-size:13px}
    @media(max-width:640px){.invoice-admin-layout{padding:14px}.invoice-auth-card .c-body{padding:17px}.invoice-admin-heading{flex-direction:column;gap:14px}#admin-dashboard-link{align-self:flex-start}}
  </style>
</head>
<body class="invoice-admin-page">
  <main class="invoice-admin-layout">
    <nav class="admin-breadcrumb" aria-label="Fil d’Ariane">
      <a href="/">Accueil</a><span class="admin-breadcrumb-separator" aria-hidden="true">/</span>
      <a href="/admin">Administration</a><span class="admin-breadcrumb-separator" aria-hidden="true">/</span>
      <span aria-current="page">Factures</span>
    </nav>
    <header class="invoice-admin-heading">
      <div><h1>Administration des factures</h1>
        <p>Accès protégé par le jeton administrateur configuré côté serveur. Le jeton reste uniquement en mémoire dans cette page.</p></div>
      <a class="btn btn-secondary" id="admin-dashboard-link" href="/admin" aria-label="Retour au tableau de bord administrateur">← Tableau de bord Admin</a>
    </header>
    <div class="invoice-auth-card"><div class="c-body">
      <label class="label" for="admin-token">Jeton administrateur</label>
      <input class="input" id="admin-token" type="password" autocomplete="off" required>
      <?php if ($demoAdminToken !== ''): ?>
      <div class="invoice-demo-token" role="note" aria-label="Jeton de démonstration autorisé">
        <strong>Jeton de démonstration — VM Tailscale autorisée</strong>
        <code><?= htmlspecialchars($demoAdminToken, ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8') ?></code>
        <small>Visible uniquement sur HTTPS depuis l’adresse Tailscale autorisée, si l’option de démo est activée côté serveur.</small>
      </div>
      <?php endif; ?>
      <button class="btn btn-primary mt-3" id="load-invoices" type="button">Charger les factures</button>
      <p id="admin-status" role="status" aria-live="polite"></p>
    </div></div>
    <div class="invoice-table-card"><table class="table">
      <thead><tr><th>Facture</th><th>Client<label class="sr-only" for="invoice-client-search">Rechercher un client</label><input class="invoice-client-search" id="invoice-client-search" type="search" autocomplete="off" placeholder="Nom ou courriel du client…"></th><th>Échéance</th><th>TTC</th><th>Statut</th><th>Relances</th><th>Actions</th></tr></thead>
      <tbody id="admin-invoices"><tr><td colspan="7">Saisissez le jeton et chargez la liste.</td></tr></tbody>
    </table></div>
  </main>
  <script src="/admin/factures.js?v=client-search-1"></script>
</body>
</html>
