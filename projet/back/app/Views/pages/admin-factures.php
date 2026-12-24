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
  <link rel="stylesheet" href="/assets/css/design-system.css?v=notification-icons-1"><link rel="stylesheet" href="/assets/css/pages.css">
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
    .invoice-table-card .table th:first-child{border-top-left-radius:14px}.invoice-table-card .table th:last-child{border-top-right-radius:14px}.invoice-table-card .table th:last-child,.invoice-table-card .table td:last-child{min-width:650px}
    .invoice-action-groups{display:grid;gap:10px;min-width:610px}.invoice-action-group{display:grid;gap:9px;padding:11px 12px;border:1px solid var(--border);border-radius:11px;background:var(--surface)}.invoice-action-group h3{margin:0;color:var(--text-muted);font-size:11px;font-weight:750;letter-spacing:.045em;text-transform:uppercase}
    .invoice-workflow-fields{display:grid;grid-template-columns:auto minmax(170px,220px) auto;align-items:end;gap:10px}.invoice-credit-fields{display:grid;grid-template-columns:minmax(140px,.65fr) minmax(220px,1fr) auto;align-items:end;gap:10px}.invoice-inline-field{display:grid;gap:5px;min-width:0;color:var(--text-muted);font-size:11px;font-weight:650}.invoice-inline-field .input{width:100%;min-width:0;height:38px;padding:0 10px;border:1px solid var(--border-strong);border-radius:8px;background:var(--surface);color:var(--text);font:inherit;font-size:13px}
    .invoice-table-card .btn{min-height:38px;padding:0 14px;border:1px solid var(--border-strong);border-radius:9px;background:var(--surface);color:var(--text);font-weight:650;white-space:nowrap;transition:background .15s,border-color .15s,color .15s,box-shadow .15s}.invoice-table-card .btn:hover{border-color:#93c5fd;background:#eff6ff;color:#1d4ed8;box-shadow:0 2px 6px rgba(37,99,235,.1)}.invoice-table-card .btn:focus-visible{outline:3px solid rgba(37,99,235,.25);outline-offset:2px}
    .invoice-admin-status{min-height:20px;margin:2px 0 0;color:var(--text-muted);font-size:13px}
    .invoice-filters button.btn,.invoice-detail-dialog button.btn{display:inline-flex;align-items:center;justify-content:center;min-height:40px;padding:0 16px;border:1px solid var(--border-strong);border-radius:10px;background:var(--surface);color:var(--text);font:650 13px/1 system-ui,sans-serif;text-decoration:none;white-space:nowrap;box-shadow:0 1px 2px rgba(15,23,42,.06);cursor:pointer;transition:background .16s,border-color .16s,color .16s,box-shadow .16s,transform .16s}
    .invoice-filters button.btn:hover,.invoice-detail-dialog button.btn:hover{border-color:#93c5fd;background:#eff6ff;color:#1d4ed8;box-shadow:0 3px 8px rgba(37,99,235,.13);transform:translateY(-1px)}
    .invoice-filters button.btn:focus-visible,.invoice-detail-dialog button.btn:focus-visible{outline:3px solid rgba(37,99,235,.25);outline-offset:2px}
    .invoice-filters button.btn:active,.invoice-detail-dialog button.btn:active{transform:translateY(0);box-shadow:none}
    .invoice-detail-dialog{position:fixed;top:50%;left:50%;right:auto;bottom:auto;margin:0;transform:translate(-50%,-50%);overflow:auto;overscroll-behavior:contain}

    .invoice-pagination{display:flex;align-items:center;justify-content:flex-end;gap:12px;padding:12px 4px;color:var(--text-muted);font-size:13px}
    .invoice-pagination .btn{min-height:38px;padding:0 14px;border:1px solid var(--border-strong);border-radius:9px;background:var(--surface);color:var(--text);font:650 13px system-ui,sans-serif;cursor:pointer}
    .invoice-pagination .btn:hover:not(:disabled){border-color:#93c5fd;background:#eff6ff;color:#1d4ed8}
    .invoice-pagination .btn:disabled{opacity:.5;cursor:not-allowed}

    .invoice-filters{display:grid;grid-template-columns:minmax(220px,1.5fr) repeat(4,minmax(135px,1fr)) auto;gap:12px;align-items:end;margin-top:20px;padding:16px;border:1px solid var(--border);border-radius:14px;background:var(--surface)}
    .invoice-filter-field{display:grid;gap:6px;color:var(--text-muted);font-size:12px;font-weight:650}.invoice-filter-field .input{width:100%;min-height:40px;padding:0 10px;border:1px solid var(--border-strong);border-radius:9px;background:var(--surface);color:var(--text);font:inherit}
    .invoice-filter-range{display:grid;grid-template-columns:1fr 1fr;gap:7px}.invoice-filter-result{margin:10px 2px 0;color:var(--text-muted);font-size:13px}
    .invoice-view-actions{display:flex;gap:8px;flex-wrap:wrap}.invoice-detail-dialog{width:min(620px,calc(100vw - 28px));max-height:85vh;padding:0;border:1px solid var(--border);border-radius:16px;background:var(--surface);color:var(--text);box-shadow:0 24px 80px rgba(15,23,42,.28)}.invoice-detail-dialog::backdrop{background:rgba(15,23,42,.5)}.invoice-detail-head{display:flex;justify-content:space-between;align-items:center;gap:12px;padding:18px 22px;border-bottom:1px solid var(--border)}.invoice-detail-head h2{margin:0;font-size:20px}.invoice-detail-body{display:grid;grid-template-columns:1fr 1fr;gap:0 20px;padding:16px 22px}.invoice-detail-item{padding:12px 0;border-bottom:1px solid var(--border)}.invoice-detail-item dt{color:var(--text-muted);font-size:12px}.invoice-detail-item dd{margin:4px 0 0;font-weight:650;overflow-wrap:anywhere}.invoice-detail-foot{display:flex;justify-content:flex-end;gap:9px;padding:14px 22px;border-top:1px solid var(--border)}
    @media(max-width:760px){.invoice-filters{grid-template-columns:1fr 1fr}.invoice-filters .invoice-filter-query{grid-column:1/-1}}
    @media(max-width:480px){.invoice-filters{grid-template-columns:1fr}.invoice-filters .invoice-filter-query{grid-column:auto}.invoice-detail-body{grid-template-columns:1fr}}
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
    <section class="invoice-filters" aria-label="Filtres des factures">
      <label class="invoice-filter-field invoice-filter-query" for="invoice-search">Recherche facture / client<input class="input" id="invoice-search" type="search" autocomplete="off" placeholder="N° de facture, nom ou courriel…"></label>
      <label class="invoice-filter-field" for="invoice-status-filter">Statut<select class="input" id="invoice-status-filter"><option value="">Tous les statuts</option><option value="payee">Payée</option><option value="en_attente">En attente</option><option value="impayee">Impayée</option></select></label>
      <label class="invoice-filter-field" for="invoice-due-from">Échéance à partir du<input class="input" id="invoice-due-from" type="date"></label>
      <label class="invoice-filter-field" for="invoice-due-to">Échéance jusqu’au<input class="input" id="invoice-due-to" type="date"></label>
      <label class="invoice-filter-field" for="invoice-amount-min">Montant TTC (€)<span class="invoice-filter-range"><input class="input" id="invoice-amount-min" type="number" min="0" step="0.01" placeholder="Min" aria-label="Montant minimum"><input class="input" id="invoice-amount-max" type="number" min="0" step="0.01" placeholder="Max" aria-label="Montant maximum"></span></label>
      <button class="btn btn-secondary" id="invoice-filters-reset" type="button">Effacer</button>
    </section>
    <p id="invoice-filter-result" class="invoice-filter-result" role="status" aria-live="polite"></p>
    <div class="invoice-table-card"><table class="table">
      <thead><tr><th>Facture</th><th>Client</th><th>Échéance</th><th>TTC</th><th>Statut</th><th>Relances</th><th>Actions</th></tr></thead>
      <tbody id="admin-invoices"><tr><td colspan="7">Saisissez le jeton et chargez la liste.</td></tr></tbody>
    </table></div>
    <nav class="invoice-pagination" aria-label="Pagination des factures"><button class="btn" id="invoice-page-prev" type="button">Précédent</button><span id="invoice-page-label" aria-live="polite">Page 1 sur 1</span><button class="btn" id="invoice-page-next" type="button">Suivant</button></nav>
    <dialog class="invoice-detail-dialog" id="invoice-detail-dialog" aria-labelledby="invoice-detail-title">
      <div class="invoice-detail-head"><h2 id="invoice-detail-title">Détail de la facture</h2><button class="btn btn-secondary" id="invoice-detail-close" type="button" aria-label="Fermer le détail">Fermer</button></div>
      <dl class="invoice-detail-body" id="invoice-detail-body"></dl>
      <div class="invoice-detail-foot"><button class="btn btn-secondary" id="invoice-detail-pdf" type="button">Ouvrir le PDF</button></div>
    </dialog>
  </main>
  <script src="/admin/factures.js?v=invoice-filters-detail-3"></script>
</body>
</html>
