<?php
// Generated server-side MVC view. Edit the paired HTML source instead.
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
    <link rel="stylesheet" href="/assets/css/pages.css" />
  </head>
  <body>
    <div data-site-header data-root="." data-page="servers" data-audience="public" data-search="true"></div>

    <main class="layout">
      <div class="breadcrumb">
        <a href="/">Accueil</a><span class="sep">/</span
        ><span class="crumb-current">Serveurs dédiés</span>
      </div>

      <section class="section">
        <h1 class="sec-title"><span class="idx" aria-hidden="true">1</span> Serveurs dédiés</h1>
        <div class="sec-sub">
          Une machine dédiée, root complet, bases et mail inclus. Provisionnée automatiquement dès
          le paiement.
        </div>

        <div class="grid3" id="servers-grid">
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
      </section>

      <section class="section">
        <h2 class="sec-title"><span class="idx" aria-hidden="true">2</span> Ce qui est inclus</h2>
        <div class="grid2">
          <div class="card">
            <div class="c-body">
              <div class="row" style="margin-bottom: 10px">
                <svg
                  class="icon"
                  style="color: var(--green)"
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  stroke-width="2"
                  stroke-linecap="round"
                  stroke-linejoin="round"
                >
                  <path d="M22 11.08V12a10 10 0 1 1-5.93-9.14" />
                  <path d="m9 11 3 3L22 4" /></svg
                ><b>Accès root</b>
              </div>
              <ul class="card-bullets">
                <li>Contrôle total du serveur</li>
                <li>Installation libre</li>
                <li>Aucun framework imposé</li>
              </ul>
            </div>
          </div>
          <div class="card">
            <div class="c-body">
              <div class="row" style="margin-bottom: 10px">
                <svg
                  class="icon"
                  style="color: var(--green)"
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  stroke-width="2"
                  stroke-linecap="round"
                  stroke-linejoin="round"
                >
                  <path d="M22 11.08V12a10 10 0 1 1-5.93-9.14" />
                  <path d="m9 11 3 3L22 4" /></svg
                ><b>Bases & mail</b>
              </div>
              <ul class="card-bullets">
                <li>MySQL/PostgreSQL préinstallés</li>
                <li>Postfix/Dovecot configurés</li>
              </ul>
            </div>
          </div>
          <div class="card">
            <div class="c-body">
              <div class="row" style="margin-bottom: 10px">
                <svg
                  class="icon"
                  style="color: var(--green)"
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  stroke-width="2"
                  stroke-linecap="round"
                  stroke-linejoin="round"
                >
                  <path d="M22 11.08V12a10 10 0 1 1-5.93-9.14" />
                  <path d="m9 11 3 3L22 4" /></svg
                ><b>Sauvegarde rsync</b>
              </div>
              <ul class="card-bullets">
                <li>Sauvegarde quotidienne</li>
                <li>Vers le compte backup</li>
                <li>Conservation 6 mois</li>
              </ul>
            </div>
          </div>
          <div class="card">
            <div class="c-body">
              <div class="row" style="margin-bottom: 10px">
                <svg
                  class="icon"
                  style="color: var(--green)"
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  stroke-width="2"
                  stroke-linecap="round"
                  stroke-linejoin="round"
                >
                  <path d="M22 11.08V12a10 10 0 1 1-5.93-9.14" />
                  <path d="m9 11 3 3L22 4" /></svg
                ><b>Provisionnement automatique</b>
              </div>
              <ul class="card-bullets">
                <li>Serveur prêt après validation du paiement</li>
                <li>Aucune intervention manuelle</li>
              </ul>
            </div>
          </div>
        </div>
      </section>
    </main>

    <div
      class="overlay"
      id="server-config-modal"
      role="dialog"
      aria-modal="true"
      aria-labelledby="server-config-title"
    >
      <div class="modal">
        <div class="m-head" id="server-config-title">
          Configurer <span data-server-name>ce serveur</span>
        </div>
        <div class="m-body">
          <p class="muted">
            Vous allez configurer le serveur <b data-server-name>ce serveur</b>. Connectez-vous à
            votre espace client pour continuer.
          </p>
        </div>
        <div class="m-foot">
          <button
            type="button"
            class="btn btn-secondary btn-md"
            data-close-modal="server-config-modal"
          >
            Annuler
          </button>
          <a class="btn btn-primary btn-md" href="/espace-client">Continuer</a>
        </div>
      </div>
    </div>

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
    <script src="/assets/js/pages/serveurs.js"></script>
  </body>
</html>
