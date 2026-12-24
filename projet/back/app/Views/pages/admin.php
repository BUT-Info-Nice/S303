<?php
// Generated server-side MVC view. Edit the paired HTML source instead.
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
    body.admin-body{min-height:100vh;background:var(--bg);}
    .admin-layout{min-height:100vh;display:grid;place-items:center;padding:clamp(18px,5vw,64px);background:radial-gradient(ellipse at 12% 8%,rgba(37,99,235,.10),transparent 34%),radial-gradient(ellipse at 92% 88%,rgba(79,70,229,.08),transparent 30%),var(--bg)}
    .admin-sidebar{width:min(100%,1000px);display:grid;grid-template-columns:1.05fr .95fr;overflow:hidden;border:1px solid var(--border);border-radius:24px;background:var(--surface);box-shadow:var(--shadow-lg)}
    .admin-brand{grid-column:1/-1;display:flex;align-items:center;gap:12px;padding:22px 30px;border-bottom:1px solid var(--border);color:var(--text);text-decoration:none}
    .admin-brand-mark{display:grid;place-items:center;width:42px;height:42px;border-radius:13px;background:linear-gradient(145deg,#2563eb,#1e3a8a);color:white;font-weight:800;letter-spacing:-.04em;box-shadow:0 6px 16px rgba(37,99,235,.24)}
    .admin-brand-copy{display:grid;gap:2px}.admin-brand-copy strong{font-size:15px}.admin-brand-copy span{font-size:12px;color:var(--text-muted)}
    .admin-gate-copy{padding:56px 48px;background:linear-gradient(155deg,#12254f 0%,#1e3a8a 58%,#2563eb 100%);color:#fff;display:flex;flex-direction:column;justify-content:center;min-height:420px}
    .admin-eyebrow{font-size:11px;font-weight:750;letter-spacing:.14em;text-transform:uppercase;color:#bfdbfe}
    .admin-gate-copy h1{margin:14px 0 12px;font-size:clamp(30px,4vw,44px);line-height:1.08;letter-spacing:-.04em;color:#fff}
    .admin-gate-copy p{max-width:390px;color:#dbeafe;line-height:1.65}
    .admin-benefits{display:grid;gap:14px;margin-top:28px;padding:0;list-style:none;color:#eff6ff;font-size:14px}
    .admin-benefits li{display:flex;align-items:center;gap:11px}.admin-check{display:grid;place-items:center;width:22px;height:22px;border:1px solid rgba(255,255,255,.35);border-radius:50%;font-size:12px}
    .admin-auth-panel{align-self:center;padding:48px 44px}.admin-auth-panel h2{margin:10px 0 8px;font-size:26px;letter-spacing:-.03em}.admin-auth-panel>p{margin-bottom:26px;color:var(--text-muted);line-height:1.55}
    .admin-auth-panel .label{display:block;margin-bottom:8px;color:var(--text);font-weight:650}.admin-auth-panel .input{width:100%;min-height:48px;border:1px solid var(--border-strong);border-radius:11px;background:var(--surface);padding:0 14px;font:inherit;color:var(--text);outline:none;transition:border-color .16s,box-shadow .16s}
    .admin-auth-panel .input:focus{border-color:var(--accent);box-shadow:0 0 0 4px rgba(37,99,235,.13)}
    .admin-token-help{margin:8px 0 0;color:var(--text-muted);font-size:12px;line-height:1.5}
    .admin-demo-token{display:grid;gap:8px;margin-top:14px;padding:13px;border:1px solid var(--blue-200);border-radius:11px;background:var(--blue-50);color:var(--text);font-size:12px}
    .admin-demo-token code{display:block;padding:10px;border-radius:8px;background:var(--surface);font:600 13px var(--mono);overflow-wrap:anywhere;user-select:all}
    #admin-unlock{width:100%;min-height:47px;margin-top:14px;border-radius:11px;font-weight:700}
    #admin-auth-status{min-height:24px;margin-top:12px;color:var(--red);font-size:13px}
    .admin-security-note{display:flex;gap:10px;margin-top:18px;padding:13px;border:1px solid var(--border);border-radius:12px;background:var(--bg);color:var(--text-muted);font-size:12px;line-height:1.5}
    .admin-nav-list{display:none;flex-direction:column;gap:4px;padding:16px}
    .admin-nav-list a{display:flex;align-items:center;gap:10px;padding:10px 12px;border-radius:10px;color:var(--text-muted);text-decoration:none;font-size:14px;font-weight:550;transition:background .15s,color .15s}
    .admin-nav-list a::before{content:"";width:7px;height:7px;border-radius:50%;background:currentColor;opacity:.45}
    .admin-nav-list a[aria-current="page"],.admin-nav-list a:hover{background:var(--blue-50);color:var(--accent)}
    .admin-hidden{display:none!important}
    .admin-layout.is-unlocked{display:grid;grid-template-columns:258px minmax(0,1fr);align-items:start;gap:24px;max-width:1600px;min-height:100vh;margin:0 auto;padding:24px;background:transparent}
    .admin-layout.is-unlocked .admin-sidebar{position:sticky;top:20px;display:flex;flex-direction:column;width:auto;min-height:calc(100vh - 40px);border-radius:18px}
    .admin-layout.is-unlocked .admin-brand{grid-column:auto;padding:20px 18px}
    .admin-layout.is-unlocked .admin-gate-copy,.admin-layout.is-unlocked .admin-auth-panel{display:none}
    .admin-layout.is-unlocked .admin-nav-list{display:flex}
    .admin-content{min-width:0;display:grid;gap:18px;padding:4px 0 48px}
    .admin-breadcrumb{display:flex;align-items:center;gap:9px;margin:0 4px;color:var(--text-muted);font-size:13px}.admin-breadcrumb a{color:var(--text-muted);text-decoration:none}.admin-breadcrumb a:hover{color:var(--accent);text-decoration:underline}.admin-breadcrumb [aria-current=page]{color:var(--text);font-weight:650}.admin-breadcrumb-separator{color:var(--text-muted)}
    .admin-topbar{display:flex;justify-content:space-between;align-items:center;gap:20px;padding:18px 4px 22px}
    .admin-topbar h1{margin:4px 0;font-size:clamp(26px,3vw,34px);letter-spacing:-.035em}.admin-topbar p{color:var(--text-muted);font-size:14px}
    .admin-content section{scroll-margin-top:20px;margin:0;border:1px solid var(--border);border-radius:16px;box-shadow:var(--shadow-sm)}
    .admin-content section>.c-body{padding:24px}.admin-content h2{margin:0 0 16px;font-size:20px;letter-spacing:-.02em}
    .admin-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,190px),1fr));gap:14px}
    .admin-grid>.card{border:1px solid var(--border);border-radius:13px;box-shadow:none}.admin-grid>.card .c-body{padding:18px}.admin-grid>.card h3{font-size:13px;color:var(--text-muted);font-weight:650}.admin-grid>.card .h3{margin-top:8px;font-size:26px;font-weight:750;color:var(--text)}
    .admin-note{font-size:.9rem;color:var(--text-muted);margin:-6px 0 16px}.admin-table-wrap{max-width:100%;overflow:auto;border:1px solid var(--border);border-radius:12px}.admin-table-wrap table{width:100%;min-width:680px;border-collapse:collapse}.admin-table-wrap th{background:var(--bg);color:var(--text-muted);font-size:12px;text-transform:uppercase;letter-spacing:.04em}.admin-table-wrap td,.admin-table-wrap th{padding:12px 14px;vertical-align:middle}.admin-table-wrap tbody tr+tr{border-top:1px solid var(--border)}.admin-table-wrap tbody tr:hover{background:var(--blue-50)}
    .admin-actions{display:flex;gap:8px;flex-wrap:wrap}
    .admin-content .btn-primary{min-height:42px;padding:0 18px;border:1px solid #1d4ed8;border-radius:11px;background:#2563eb;color:#fff;font-weight:650;box-shadow:0 2px 4px rgba(30,64,175,.18),inset 0 1px 0 rgba(255,255,255,.18);transition:background .16s,border-color .16s,box-shadow .16s,transform .16s}
    .admin-content .btn-primary:hover{border-color:#1e40af;background:#1d4ed8;color:#fff;box-shadow:0 4px 10px rgba(37,99,235,.24);transform:translateY(-1px)}
    .admin-content .btn-primary:active{background:#1e40af;box-shadow:inset 0 2px 4px rgba(0,0,0,.16);transform:translateY(0)}
    .admin-content .btn-primary:focus-visible{outline:3px solid rgba(37,99,235,.28);outline-offset:2px}
    #notification-form .btn-primary{margin-top:14px;margin-bottom:12px}
    .admin-content .btn-danger{min-height:42px;padding:0 18px;border:1px solid #b91c1c;border-radius:11px;background:#dc2626;color:#fff;font-weight:650;box-shadow:0 2px 4px rgba(153,27,27,.18),inset 0 1px 0 rgba(255,255,255,.16);transition:background .16s,border-color .16s,box-shadow .16s,transform .16s}
    .admin-content .btn-danger:hover{border-color:#991b1b;background:#b91c1c;color:#fff;box-shadow:0 4px 10px rgba(220,38,38,.22);transform:translateY(-1px)}
    .admin-content .btn-danger:active{background:#991b1b;box-shadow:inset 0 2px 4px rgba(0,0,0,.16);transform:translateY(0)}
    .admin-content .btn-danger:focus-visible{outline:3px solid rgba(220,38,38,.26);outline-offset:2px}
    #campaign-form .btn-danger{margin-top:14px}
    .offer-editor-actions>div{column-gap:12px}
    .admin-content .admin-table-wrap{overflow-x:auto;border:1px solid var(--border-strong);border-radius:12px;background:var(--surface)}
    .admin-content .admin-table-wrap table{width:100%;min-width:0;border-collapse:separate;border-spacing:0}
    .admin-content .admin-table-wrap thead th{padding:12px 16px;border-top:1px solid var(--border-strong);border-bottom:1px solid var(--border);background:var(--bg);font-size:12px;font-weight:700;letter-spacing:.045em;text-align:left}
    .admin-content .admin-table-wrap thead th:first-child{border-top-left-radius:11px}.admin-content .admin-table-wrap thead th:last-child{border-top-right-radius:11px}
    .admin-content .admin-table-wrap tbody td{padding:14px 16px;border-bottom:1px solid var(--border);font-size:14px;line-height:1.45}
    .admin-content .admin-table-wrap tbody tr:last-child td{border-bottom:0}.admin-content .admin-table-wrap tbody tr:hover{background:var(--blue-50)}
    .admin-content #overview .admin-grid.mt-3{grid-template-columns:repeat(2,minmax(0,1fr));gap:18px}
    .admin-content #overview .admin-grid.mt-3>div{min-width:0;padding:16px;border:1px solid var(--border);border-radius:14px;background:var(--surface)}
    .admin-content #overview .admin-grid.mt-3 h3{margin:0 0 12px;font-size:16px;letter-spacing:-.02em}
    .admin-content #risk-clients td[colspan],.admin-content #aging-summary td[colspan]{padding:18px;color:var(--text-muted);text-align:center;background:var(--bg)}
    .admin-table-actions{display:flex;align-items:center;gap:10px;white-space:nowrap}
    #payments .admin-table-wrap a.btn-ghost{min-height:34px;padding:0 12px;border:1px solid var(--border-strong);border-radius:8px;background:var(--surface);color:var(--text);font-size:13px;font-weight:600;transition:background .15s,border-color .15s,color .15s,box-shadow .15s}
    #payments .admin-table-wrap a.btn-ghost:hover{border-color:#93c5fd;background:#eff6ff;color:#1d4ed8;box-shadow:0 2px 6px rgba(37,99,235,.12)}
    #payments .admin-table-wrap a.btn-ghost:focus-visible{outline:3px solid rgba(37,99,235,.25);outline-offset:2px}
    .admin-client-contact{display:grid;gap:5px;min-width:180px}
    .admin-client-contact a{width:fit-content;color:var(--text);text-decoration:none;font-size:13px;overflow-wrap:anywhere}
    .admin-client-contact a:hover{color:var(--accent);text-decoration:underline}.admin-contact-phone{color:var(--text-muted)!important;font-size:12px!important}
    .admin-client-debt{display:grid;grid-template-columns:repeat(2,minmax(105px,1fr));gap:8px;min-width:240px}
    .admin-debt-metric{display:grid;gap:4px;padding:9px 11px;border:1px solid var(--border);border-radius:9px;background:var(--bg)}
    .admin-debt-metric span{color:var(--text-muted);font-size:10px;font-weight:650;letter-spacing:.025em}
    .admin-debt-metric strong{color:var(--text);font-size:13px;font-variant-numeric:tabular-nums;white-space:nowrap}
    @media(max-width:640px){.admin-client-debt{grid-template-columns:1fr;min-width:140px}.admin-debt-metric{padding:8px 9px}}
    #database-status{display:grid;gap:26px}
    .admin-db-connection{display:flex;align-items:center;gap:12px;padding:16px 18px;border:1px solid var(--border);border-radius:12px;background:var(--bg)}
    .admin-db-dot{width:10px;height:10px;flex:0 0 auto;border-radius:50%;background:#dc2626;box-shadow:0 0 0 4px #fee2e2}.admin-db-dot.is-connected{background:#16a36a;box-shadow:0 0 0 4px #dcfce7}
    .admin-db-connection-copy{display:grid;gap:4px}.admin-db-connection-copy strong{font-size:14px;color:var(--text)}.admin-db-connection-copy span{font-size:12px;color:var(--text-muted);overflow-wrap:anywhere}
    .admin-db-inventory,.admin-db-logical{display:grid;gap:12px}
    .admin-db-section-title{margin:0!important;font-size:17px!important;letter-spacing:-.02em}
    .admin-db-section-note{margin:0;color:var(--text-muted);font-size:13px;line-height:1.55}
    .admin-db-table-list{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,240px),1fr));gap:10px;margin:2px 0 0;padding:0;list-style:none}
    .admin-db-table-list li{display:flex;align-items:center;justify-content:space-between;gap:12px;min-width:0;padding:12px 14px;border:1px solid var(--border);border-radius:10px;background:var(--surface);transition:border-color .15s,background .15s}
    .admin-db-table-list li:hover{border-color:var(--border-strong);background:var(--bg)}
    .admin-db-table-list code{min-width:0;overflow-wrap:anywhere;color:var(--text);font:600 12px var(--mono)}
    .admin-db-count{flex:0 0 auto;padding:4px 8px;border:1px solid var(--border);border-radius:999px;background:var(--bg);color:var(--text-muted);font-size:11px;font-weight:600;white-space:nowrap}
    .admin-db-logical{padding-top:22px;border-top:1px solid var(--border)}
    #databases #database-logical{margin-top:6px}
    .admin-icon-action{display:inline-grid;place-items:center;width:36px;height:36px;padding:0;border:1px solid transparent;border-radius:10px;cursor:pointer;transition:background .15s,border-color .15s,transform .15s}
    .admin-icon-action:hover{transform:translateY(-1px)}.admin-icon-action:focus-visible{outline:3px solid rgba(37,99,235,.3);outline-offset:2px}
    .admin-icon-action--warning{color:#a84b00;background:#fff4e8;border-color:#f5d3ad}.admin-icon-action--warning:hover{background:#ffead5;border-color:#eebc84}
    .admin-icon-action--danger{color:#b42318;background:#fff0ef;border-color:#f4c4c1}.admin-icon-action--danger:hover{background:#ffe2e0;border-color:#eaa7a2}
    .admin-icon-action--neutral{color:var(--text);background:var(--surface);border-color:var(--border-strong)}.admin-icon-action--neutral:hover{background:var(--blue-50);border-color:var(--accent);color:var(--accent)}
    .admin-switch{display:inline-flex;align-items:center;gap:8px;cursor:pointer;white-space:nowrap;color:var(--text-muted);font-size:12px;font-weight:650}
    .admin-switch input{position:absolute;width:1px;height:1px;opacity:0}.admin-switch-track{position:relative;width:38px;height:22px;flex:none;border:1px solid #cbd5e1;border-radius:999px;background:#e2e8f0;transition:background .16s,border-color .16s}
    .admin-switch-track:after{position:absolute;top:2px;left:2px;width:16px;height:16px;border-radius:50%;background:#fff;box-shadow:0 1px 3px #0003;content:"";transition:transform .16s}
    .admin-switch input:checked+.admin-switch-track{background:#16a36a;border-color:#13895a}.admin-switch input:checked+.admin-switch-track:after{transform:translateX(16px)}
    .admin-switch input:focus-visible+.admin-switch-track{outline:3px solid rgba(37,99,235,.25);outline-offset:2px}.admin-switch input:disabled+.admin-switch-track{opacity:.55;cursor:wait}
    .admin-switch-label{min-width:42px}.admin-status-badge{display:inline-flex;align-items:center;gap:7px;padding:5px 10px;border:1px solid;border-radius:999px;font-size:12px;font-weight:650}
    .admin-status-badge:before{width:7px;height:7px;border-radius:50%;background:currentColor;content:""}.admin-status-badge.is-active{color:#087443;background:#ecfdf3;border-color:#b7ebcd}.admin-status-badge.is-inactive{color:#a33d35;background:#fff1f0;border-color:#f3c6c2}
    @media(max-width:760px){.admin-content #overview .admin-grid.mt-3{grid-template-columns:1fr}.admin-table-actions{gap:7px}}
    .offer-editor{display:grid;gap:14px}
    .offer-editor-grid{display:grid;grid-template-columns:minmax(0,1.3fr) minmax(280px,.7fr);gap:14px;align-items:start}
    .offer-fieldset{min-width:0;margin:0;padding:17px;border:1px solid var(--border);border-radius:13px;background:var(--surface)}
    .offer-fieldset legend{padding:0 7px;color:var(--text);font-size:14px;font-weight:700;letter-spacing:-.01em}
    .offer-fields{display:grid;gap:14px}
    .offer-fields-general{grid-template-columns:repeat(2,minmax(0,1fr))}
    .offer-fields-price{grid-template-columns:repeat(2,minmax(0,1fr))}
    .offer-fields-resources{grid-template-columns:repeat(6,minmax(0,1fr))}
    .offer-fields-description{grid-template-columns:minmax(0,1fr) minmax(220px,.42fr);align-items:stretch}
    .offer-editor .label{display:block;min-width:0;color:var(--text-muted);font-size:13px;font-weight:600}
    .offer-editor .input{width:100%;min-width:0;min-height:43px;margin-top:7px;padding:9px 11px;border:1px solid var(--border-strong);border-radius:9px;background:var(--surface);color:var(--text);font:inherit;font-size:14px}
    .offer-editor .input:focus{outline:0;border-color:var(--accent);box-shadow:0 0 0 3px rgba(37,99,235,.12)}
    .admin-content select.input,.offer-editor select.input{-webkit-appearance:none;appearance:none;padding-right:42px;background-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='16' height='16' viewBox='0 0 24 24' fill='none' stroke='%23475569' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='m7 10 5 5 5-5'/%3E%3C/svg%3E");background-repeat:no-repeat;background-position:right 14px center;background-size:16px 16px;cursor:pointer}
    .admin-content select.input:hover,.offer-editor select.input:hover{border-color:#94a3b8}
    .offer-editor textarea.input{min-height:104px;resize:vertical;line-height:1.5}
    .offer-form-hint{margin-top:12px;color:var(--text-faint);font-size:12px;line-height:1.45}
    .offer-featured{display:flex!important;align-items:center;gap:12px;align-self:stretch;padding:13px;border:1px solid var(--border);border-radius:10px;background:var(--bg);cursor:pointer}
    .offer-featured input{width:18px;height:18px;accent-color:var(--accent);flex:0 0 auto}
    .offer-featured span{display:grid;gap:3px;color:var(--text)}.offer-featured small{color:var(--text-muted);font-size:12px;font-weight:400;line-height:1.4}
    .offer-editor-actions{display:flex;justify-content:space-between;align-items:center;gap:16px;padding-top:4px}
    .offer-editor-actions>p{color:var(--text-faint);font-size:12px}.offer-editor-actions>div{display:flex;gap:10px;flex-wrap:wrap}
    .offer-editor-actions .btn{min-height:42px;padding:0 18px;border-radius:11px;font-size:14px;font-weight:650;transition:background .16s,border-color .16s,box-shadow .16s,transform .16s}
    .offer-editor-actions #offer-save{border:1px solid #1d4ed8;background:#2563eb;color:#fff;box-shadow:0 2px 4px rgba(30,64,175,.18),inset 0 1px 0 rgba(255,255,255,.18)}
    .offer-editor-actions #offer-save:hover{border-color:#1e40af;background:#1d4ed8;box-shadow:0 4px 10px rgba(37,99,235,.24);transform:translateY(-1px)}
    .offer-editor-actions #offer-save:active{background:#1e40af;box-shadow:inset 0 2px 4px rgba(0,0,0,.16);transform:translateY(0)}
    .offer-editor-actions #offer-save:focus-visible,.offer-editor-actions #offer-cancel:focus-visible{outline:3px solid rgba(37,99,235,.28);outline-offset:2px}
    .offer-editor-actions #offer-cancel{border:1px solid var(--border-strong);border-radius:11px;background:var(--surface);color:var(--text)}
    .offer-editor-actions #offer-cancel:hover{border-color:var(--accent);background:var(--blue-50)}
    @media(max-width:1100px){.offer-fields-resources{grid-template-columns:repeat(3,minmax(0,1fr))}}
    @media(max-width:760px){.offer-editor-grid{grid-template-columns:1fr}.offer-fields-description{grid-template-columns:1fr}}
    @media(max-width:520px){.offer-fields-general,.offer-fields-price,.offer-fields-resources{grid-template-columns:repeat(2,minmax(0,1fr))}.offer-fieldset{padding:13px}.offer-editor-actions{align-items:stretch;flex-direction:column}.offer-editor-actions>div{display:grid;grid-template-columns:1fr 1fr}}
    @media(max-width:900px){.admin-layout.is-unlocked{grid-template-columns:1fr;padding:16px}.admin-layout.is-unlocked .admin-sidebar{position:static;min-height:0}.admin-layout.is-unlocked .admin-nav-list{flex-direction:row;overflow:auto;white-space:nowrap;padding:10px}.admin-nav-list a{flex:0 0 auto}.admin-content{padding-top:0}}
    @media(max-width:640px){.admin-layout{padding:14px}.admin-sidebar{grid-template-columns:1fr;border-radius:18px}.admin-brand{padding:16px 20px}.admin-gate-copy{min-height:0;padding:28px 24px}.admin-gate-copy h1{font-size:32px}.admin-benefits{grid-template-columns:1fr 1fr;gap:10px;font-size:12px}.admin-auth-panel{padding:28px 24px}.admin-layout.is-unlocked{padding:10px;gap:12px}.admin-topbar{align-items:flex-start;padding:12px 2px;flex-direction:column}.admin-content section>.c-body{padding:17px}.admin-content h2{font-size:18px}}
  </style>
</head>
<body class="admin-body">
<main class="admin-layout">
  <aside class="admin-sidebar">
    <a class="admin-brand" href="/" aria-label="DataMining — retour à l’accueil">
      <span class="admin-brand-mark" aria-hidden="true">DM</span>
      <span class="admin-brand-copy"><strong>DataMining</strong><span>Console d’administration</span></span>
    </a>
    <div class="admin-gate-copy">
      <span class="admin-eyebrow">Espace sécurisé</span>
      <h1>Votre activité, en un seul endroit.</h1>
      <p>Suivez les comptes, les services et la facturation depuis une console conçue pour les opérations quotidiennes.</p>
      <ul class="admin-benefits" aria-label="Fonctions de la console">
        <li><span class="admin-check" aria-hidden="true">✓</span>Vue d’ensemble financière</li>
        <li><span class="admin-check" aria-hidden="true">✓</span>Gestion des comptes et services</li>
        <li><span class="admin-check" aria-hidden="true">✓</span>Journal des actions sensibles</li>
      </ul>
    </div>
    <section class="admin-auth-panel" aria-labelledby="admin-login-title">
      <span class="admin-eyebrow" style="color:var(--accent)">Connexion administrateur</span>
      <h2 id="admin-login-title">Bienvenue</h2>
      <p>Saisissez votre jeton pour ouvrir la console de gestion.</p>
      <label class="label" for="admin-token">Jeton administrateur</label>
      <input class="input" id="admin-token" type="password" autocomplete="current-password" aria-describedby="admin-token-help" placeholder="Votre jeton sécurisé">
      <p class="admin-token-help" id="admin-token-help">Le jeton est configuré côté serveur et n’est pas inclus dans le site. Demandez-le à l’administrateur.</p>
      <?php if ($demoAdminToken !== ''): ?>
      <div class="admin-demo-token" role="note" aria-label="Jeton de démonstration Tailscale">
        <strong>Jeton de démo — VM Tailscale autorisée</strong>
        <code><?= htmlspecialchars($demoAdminToken, ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8') ?></code>
      </div>
      <?php endif; ?>
      <button class="btn btn-primary" id="admin-unlock" type="button">Ouvrir la console</button>
      <p id="admin-auth-status" role="status" aria-live="polite"></p>
      <div class="admin-security-note"><span aria-hidden="true">🔒</span><span>Le jeton reste en mémoire dans cet onglet et n’est pas enregistré dans le navigateur.</span></div>
    </section>
    <nav id="admin-nav" class="admin-nav-list admin-hidden" aria-label="Navigation administration">
      <a href="#overview">Synthèse</a><a href="#aging">Impayés</a><a href="#clients">Clients</a>
      <a href="#services">Services</a><a href="#catalog">Catalogue</a><a href="#payments">Paiements</a>
      <a href="#credits">Avoirs</a><a href="#notifications">Notifications</a><a href="#campaigns">Mailing</a>
      <a href="#databases">Bases de données</a><a href="#audit">Journal d’audit</a>
    </nav>
  </aside>
  <div id="admin-content" class="admin-content admin-hidden">
    <nav class="admin-breadcrumb" aria-label="Fil d’Ariane">
      <a href="/">Accueil</a><span class="admin-breadcrumb-separator" aria-hidden="true">/</span>
      <span aria-current="page">Administration</span>
    </nav>
    <header class="admin-topbar"><div><span class="admin-eyebrow" style="color:var(--accent)">DataMining · Opérations</span><h1>Console de gestion</h1><p>Les actions sensibles sont journalisées. Le jeton reste en mémoire dans cet onglet.</p></div><button class="btn btn-ghost" id="admin-lock" type="button">Verrouiller</button></header>
    <p id="admin-status" role="status" aria-live="polite"></p>
    <section id="overview" class="card"><div class="c-body"><h2>Synthèse financière et activité</h2><div id="overview-cards" class="admin-grid"><p>Chargement des indicateurs…</p></div><div class="admin-grid mt-3"><div><h3>Clients à risque</h3><div class="admin-table-wrap"><table class="table"><thead><tr><th>Client</th><th>Factures et montant</th></tr></thead><tbody id="risk-clients"></tbody></table></div></div><div><h3>Impayés par ancienneté</h3><div class="admin-table-wrap"><table class="table"><thead><tr><th>Ancienneté</th><th>Factures et montant</th></tr></thead><tbody id="aging-summary"></tbody></table></div></div></div></div></section>
    <section id="aging" class="card"><div class="c-body"><h2>Factures impayées</h2><p class="admin-note">Répartition des montants selon le nombre de jours écoulés depuis l’échéance.</p><div class="admin-table-wrap"><table class="table"><thead><tr><th>Ancienneté</th><th>Nombre de factures</th><th>Montant impayé</th></tr></thead><tbody id="aging-detail"><tr><td colspan="3">Chargement…</td></tr></tbody></table></div></div></section>
    <section id="clients" class="card"><div class="c-body"><h2>Comptes clients</h2><div class="admin-table-wrap"><table class="table"><thead><tr><th>Client</th><th>Coordonnées</th><th>Statut</th><th>Impayés</th><th>Actions</th></tr></thead><tbody id="clients-body"><tr><td colspan="5">Chargement…</td></tr></tbody></table></div></div></section>
    <section id="services" class="card"><div class="c-body"><h2>Services et suspension</h2><p class="admin-note">Suspendre un service n’affecte pas les autres services du client.</p><div class="admin-table-wrap"><table class="table"><thead><tr><th>Service</th><th>Client</th><th>Offre</th><th>Statut</th><th>Action</th></tr></thead><tbody id="services-body"><tr><td colspan="5">Chargement…</td></tr></tbody></table></div></div></section>
    <section id="catalog" class="card"><div class="c-body"><h2>Catalogue des offres</h2>
      <form id="offer-form" class="offer-editor">
        <input type="hidden" id="offer-edit-id">
        <div class="offer-editor-grid">
          <fieldset class="offer-fieldset"><legend>Informations de l’offre</legend>
            <div class="offer-fields offer-fields-general">
              <label class="label" for="offer-id">Identifiant unique<input class="input" id="offer-id" maxlength="30" pattern="[a-z0-9][a-z0-9-]{1,29}" placeholder="ex. espace-pro" autocomplete="off" required></label>
              <label class="label" for="offer-name">Nom affiché<input class="input" id="offer-name" maxlength="60" placeholder="ex. Espace Pro" required></label>
              <label class="label" for="offer-type">Type de service<select class="input" id="offer-type"><option value="espace">Espace</option><option value="serveur">Serveur</option><option value="base">Base de données</option><option value="domaine">Domaine</option><option value="mail">Mail</option></select></label>
            </div>
          </fieldset>
          <fieldset class="offer-fieldset"><legend>Tarification</legend>
            <div class="offer-fields offer-fields-price">
              <label class="label" for="offer-price">Prix hors taxes<input class="input" id="offer-price" type="number" min="0" step="0.01" placeholder="0,00" required></label>
              <label class="label" for="offer-period">Facturation<select class="input" id="offer-period"><option value="mensuel">Mensuelle</option><option value="annuel">Annuelle</option></select></label>
            </div>
            <p class="offer-form-hint">Le prix est exprimé en euros hors taxes par période.</p>
          </fieldset>
        </div>
        <fieldset class="offer-fieldset"><legend>Capacités incluses</legend>
          <div class="offer-fields offer-fields-resources">
            <label class="label" for="offer-space">Espace (Mo)<input class="input" id="offer-space" type="number" min="0" value="0"></label>
            <label class="label" for="offer-mail">Boîtes mail<input class="input" id="offer-mail" type="number" min="0" value="0"></label>
            <label class="label" for="offer-dbs">Bases de données<input class="input" id="offer-dbs" type="number" min="0" value="0"></label>
            <label class="label" for="offer-cpus">CPU<input class="input" id="offer-cpus" type="number" min="0" placeholder="—"></label>
            <label class="label" for="offer-ram">RAM (Go)<input class="input" id="offer-ram" type="number" min="0" placeholder="—"></label>
            <label class="label" for="offer-storage">Stockage (Go)<input class="input" id="offer-storage" type="number" min="0" placeholder="—"></label>
          </div>
        </fieldset>
        <fieldset class="offer-fieldset"><legend>Présentation</legend>
          <div class="offer-fields offer-fields-description">
            <label class="label" for="offer-description">Description<textarea class="input" id="offer-description" maxlength="5000" rows="3" placeholder="Décrivez brièvement ce qui est inclus dans cette offre."></textarea></label>
            <label class="offer-featured" for="offer-featured"><input id="offer-featured" type="checkbox"><span><strong>Mise en avant</strong><small>Afficher cette offre comme recommandée dans le catalogue.</small></span></label>
          </div>
        </fieldset>
        <div class="offer-editor-actions"><p>Les champs marqués comme requis doivent être renseignés.</p><div><button class="btn btn-primary" id="offer-save" type="submit">Ajouter l’offre</button><button class="btn btn-ghost" id="offer-cancel" type="button">Effacer le formulaire</button></div></div>
      </form>
      <div class="admin-table-wrap mt-3"><table class="table"><thead><tr><th>Offre</th><th>Type</th><th>Tarif</th><th>État</th><th>Actions</th></tr></thead><tbody id="offers-body"><tr><td colspan="5">Chargement…</td></tr></tbody></table></div>
    </div></section>
    <section id="payments" class="card"><div class="c-body"><h2>Factures et paiements</h2><label class="label" for="payment-filter">Filtrer par statut</label><select class="input" id="payment-filter"><option value="">Tous</option><option value="payee">Payée</option><option value="en_attente">En attente</option><option value="impayee">Impayée</option></select><div class="admin-table-wrap mt-3"><table class="table"><thead><tr><th>Facture</th><th>Client</th><th>Date</th><th>TTC</th><th>Statut</th><th>Détail</th></tr></thead><tbody id="payments-body"></tbody></table></div></div></section>
    <section id="credits" class="card"><div class="c-body"><h2>Avoirs</h2><p>La création et la numérotation des avoirs sont gérées depuis l’écran dédié.</p><a class="btn btn-primary" href="/admin/factures">Ouvrir la gestion des factures et avoirs</a></div></section>
    <section id="notifications" class="card"><div class="c-body"><h2>Notification client</h2><form id="notification-form"><label class="label" for="notification-client">Client</label><select class="input" id="notification-client" required></select><label class="label mt-2" for="notification-message">Message</label><textarea class="input" id="notification-message" rows="4" maxlength="2000" required></textarea><button class="btn btn-primary mt-2" type="submit">Enregistrer la notification</button></form><p class="admin-note">Le message est journalisé localement. Aucun transport SMTP n’est configuré : le destinataire ne recevra pas de courriel.</p></div></section>
    <section id="campaigns" class="card"><div class="c-body"><h2>Contrôle du mailing de masse</h2><p>Aucune passerelle de mailing n’est connectée. Enregistrer un signalement place l’identifiant de campagne sur la liste de blocage locale ; l’envoi externe doit être arrêté dans le système d’envoi.</p><form id="campaign-form"><label class="label" for="campaign-id">Identifiant de campagne</label><input class="input" id="campaign-id" maxlength="120" required><label class="label mt-2" for="campaign-reason">Motif du blocage</label><textarea class="input" id="campaign-reason" maxlength="1000" required></textarea><button class="btn btn-danger mt-2" type="submit">Signaler et bloquer</button></form></div></section>
    <section id="databases" class="card"><div class="c-body"><h2>Supervision des bases</h2><div id="database-status">Chargement…</div><div class="admin-table-wrap"><table class="table"><thead><tr><th>Client</th><th>Service de base logique</th><th>État</th></tr></thead><tbody id="database-logical"></tbody></table></div></div></section>
    <section id="audit" class="card"><div class="c-body"><h2>Journal des actions administratives</h2><div class="admin-table-wrap"><table class="table"><thead><tr><th>Date UTC</th><th>Opérateur</th><th>Action</th><th>Cible</th><th>Détails</th></tr></thead><tbody id="audit-body"></tbody></table></div></div></section>
  </div>
</main>
<script src="/admin/admin.js?v=admin-scrollspy-8"></script>
</body></html>
