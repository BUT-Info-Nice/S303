<?php
// Server-rendered MVC page template.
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
    <link rel="stylesheet" href="/assets/css/design-system.css?v=cart-icon-stack-2" />
    <link rel="stylesheet" href="/assets/css/pages.css" />
  </head>
  <body>
    <?php $sitePage = 'offers'; $siteAudience = 'public'; $siteSearch = true; require __DIR__ . '/../partials/header.php'; ?>

    <main class="layout">
      <div class="breadcrumb">
        <a href="/">Accueil</a><span class="sep">/</span
        ><span class="crumb-current">Tarification</span>
      </div>

      <section class="section">
        <h1 class="sec-title"><span class="idx" aria-hidden="true">1</span> Tarification</h1>
        <div class="sec-sub">
          Formules d'espace web, serveurs dédiés et bases de données. Tous les prix sont HT, TVA 20
          % en sus.
        </div>

        <div class="grid3 mb-5" id="offers-grid">
          <div class="sk sk-card">
            <div class="sk sk-badge"></div>
            <div class="sk sk-name"></div>
            <div class="sk sk-price"></div>
            <div class="sk sk-line" style="width: 80%"></div>
            <div class="sk sk-line" style="width: 65%"></div>
            <div class="sk sk-btn" style="margin-top: 16px; width: 100%"></div>
          </div>
          <div class="sk sk-card">
            <div class="sk sk-badge"></div>
            <div class="sk sk-name"></div>
            <div class="sk sk-price"></div>
            <div class="sk sk-line" style="width: 80%"></div>
            <div class="sk sk-line" style="width: 65%"></div>
            <div class="sk sk-btn" style="margin-top: 16px; width: 100%"></div>
          </div>
          <div class="sk sk-card">
            <div class="sk sk-badge"></div>
            <div class="sk sk-name"></div>
            <div class="sk sk-price"></div>
            <div class="sk sk-line" style="width: 80%"></div>
            <div class="sk sk-line" style="width: 65%"></div>
            <div class="sk sk-btn" style="margin-top: 16px; width: 100%"></div>
          </div>
        </div>

        <h3 class="mb-3">Tableau comparatif</h3>
        <div class="card">
          <div style="overflow-x: auto">
            <table class="table" id="tariff-table">
              <thead>
                <tr>
                  <th>Formule</th>
                  <th>Espace</th>
                  <th class="num-col">Courriels</th>
                  <th class="num-col">Bases</th>
                  <th class="num-col">Prix HT</th>
                  <th class="center">Action</th>
                </tr>
              </thead>
              <tbody id="tariff-body">
                <tr>
                  <td colspan="6" class="center muted">Chargement du tableau comparatif…</td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>
      </section>

      <section class="section">
        <h2 class="sec-title"><span class="idx" aria-hidden="true">2</span> Services inclus</h2>
        <div class="grid2">
          <div class="card">
            <div class="c-head">
              <b>SGBD-MSQL</b><span class="badge badge-info" data-offer-price="sgbd-msql">—</span>
            </div>
            <div class="c-body">
              <ul class="card-bullets">
                <li>Base MySQL dédiée au service</li>
                <li>Un compte SGBD par base</li>
                <li>Accès phpMyAdmin</li>
              </ul>
            </div>
          </div>
          <div class="card">
            <div class="c-head">
              <b>SGBD-PGSQL</b><span class="badge badge-info" data-offer-price="sgbd-pgsql">—</span>
            </div>
            <div class="c-body">
              <ul class="card-bullets">
                <li>Base PostgreSQL dédiée au service</li>
                <li>Un compte SGBD par base</li>
                <li>Une base par unité commandée</li>
              </ul>
            </div>
          </div>
          <div class="card">
            <div class="c-head">
              <b>Noms de domaine</b
              ><span class="badge badge-info" data-offer-price="domaine">—</span>
            </div>
            <div class="c-body">
              <ul class="card-bullets">
                <li>Enregistrement .fr / .com / .eu</li>
                <li>Résolution DNS via BIND9</li>
              </ul>
            </div>
          </div>
          <div class="card">
            <div class="c-head">
              <b>Envoi de mails par lots</b><span class="badge badge-info">Par 1000</span>
            </div>
            <div class="c-body">
              <ul class="card-bullets">
                <li>Envoi par blocs de 1000</li>
                <li>Quota ≤ 5 Mo par message</li>
                <li>Liste validée</li>
              </ul>
            </div>
          </div>
          <div class="card">
            <div class="c-head">
              <b>Sauvegarde</b
              ><span class="badge badge-success"><span class="dot"></span>Incluse</span>
            </div>
            <div class="c-body">
              <ul class="card-bullets">
                <li>rsync quotidien</li>
                <li>Conservation 6 mois</li>
                <li>Espace backup dédié</li>
              </ul>
            </div>
          </div>
        </div>
      </section>
    </main>

    <?php require __DIR__ . '/../partials/footer.php'; ?>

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
    <script src="/assets/js/components/site-shell.js?v=notification-bell-empty-3"></script>
    <script src="/assets/js/app.js"></script>
    <script src="/assets/js/pages/home/dom.js"></script>
    <script src="/assets/js/pages/home/catalog.js"></script>
    <script src="/assets/js/pages/home/render.js?v=offer-cart-session-1"></script>
    <script src="/assets/js/pages/home/load.js"></script>
    <script src="/assets/js/pages/home.js"></script>
  </body>
</html>
