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
    <link rel="stylesheet" href="/assets/css/pages.css?v=domain-search-align-1" />
  </head>
  <body>
    <div data-site-header data-root="." data-page="domains" data-audience="public" data-search="true"></div>

    <main class="layout">
      <div class="breadcrumb">
        <a href="/">Accueil</a><span class="sep">/</span
        ><span class="crumb-current">Domaines & mail</span>
      </div>

      <section class="section">
        <h1 class="sec-title"><span class="idx" aria-hidden="true">1</span> Noms de domaine</h1>
        <div class="sec-sub">
          Enregistrez votre nom de domaine .fr / .com / .eu. Vérifiez sa disponibilité et consultez
          le tarif en vigueur.
        </div>

        <div class="card mb-5">
          <div class="c-body">
            <form class="domain-search-form" id="domain-form">
              <div class="domain-search-controls">
                <div class="field">
                  <label class="label" for="domain-input">Vérifier un domaine</label>
                  <input class="input" id="domain-input" placeholder="monsite.fr" autocomplete="off" />
                </div>
                <button class="btn btn-primary btn-md" type="submit">Vérifier</button>
              </div>
              <div class="field-hint" id="domain-result" aria-live="polite"></div>
            </form>
          </div>
        </div>

        <div id="domain-api-status" class="alert alert-danger mt-3" role="alert" hidden></div>
        <div class="grid3">
          <div class="card">
            <div class="c-head">
              <b>.fr</b><span class="badge badge-info" data-domain-price>—</span>
            </div>
            <div class="c-body">
              <p class="muted">Pour les entreprises et organisations françaises.</p>
            </div>
          </div>
          <div class="card">
            <div class="c-head">
              <b>.com</b><span class="badge badge-info" data-domain-price>—</span>
            </div>
            <div class="c-body">
              <p class="muted">Extension internationale, reconnue mondialement.</p>
            </div>
          </div>
          <div class="card">
            <div class="c-head">
              <b>.eu</b><span class="badge badge-info" data-domain-price>—</span>
            </div>
            <div class="c-body">
              <p class="muted">Pour l'Europe, présence crédible au niveau européen.</p>
            </div>
          </div>
        </div>
      </section>

      <section class="section">
        <h2 class="sec-title"><span class="idx" aria-hidden="true">2</span> Courriels & campaigns</h2>
        <div class="grid2">
          <div class="card">
            <div class="c-head">
              <b>Boîtes aux lettres</b
              ><span class="badge badge-success"><span class="dot"></span>Postfix/Dovecot</span>
            </div>
            <div class="c-body">
              <div class="service-item">
                <div class="si-ic">
                  <svg
                    class="icon"
                    viewBox="0 0 24 24"
                    fill="none"
                    stroke="currentColor"
                    stroke-width="2"
                    stroke-linecap="round"
                    stroke-linejoin="round"
                  >
                    <rect width="20" height="16" x="2" y="4" rx="2" />
                    <path d="m22 7-8.97 5.7a1.94 1.94 0 0 1-2.06 0L2 7" />
                  </svg>
                </div>
                <div class="si-body">
                  <b>Création automatique</b
                  ><small>Formulaire dédié, ex. prenom.nom@dataminer.sae.fr</small>
                </div>
              </div>
              <div class="service-item">
                <div class="si-ic">
                  <svg
                    class="icon"
                    viewBox="0 0 24 24"
                    fill="none"
                    stroke="currentColor"
                    stroke-width="2"
                    stroke-linecap="round"
                    stroke-linejoin="round"
                  >
                    <path d="M22 11.08V12a10 10 0 1 1-5.93-9.14" />
                    <path d="m9 11 3 3L22 4" />
                  </svg>
                </div>
                <div class="si-body">
                  <b>Quota : ≤ 1 Go / boîte</b><small>Espace maximal dédié à une boîte mail</small>
                </div>
              </div>
            </div>
          </div>
          <div class="card">
            <div class="c-head">
              <b>Envoi par lots</b><span class="badge badge-info">Par 1000</span>
            </div>
            <div class="c-body">
              <div class="service-item">
                <div class="si-ic">
                  <svg
                    class="icon"
                    viewBox="0 0 24 24"
                    fill="none"
                    stroke="currentColor"
                    stroke-width="2"
                    stroke-linecap="round"
                    stroke-linejoin="round"
                  >
                    <path d="M22 11.08V12a10 10 0 1 1-5.93-9.14" />
                    <path d="m9 11 3 3L22 4" />
                  </svg>
                </div>
                <div class="si-body">
                  <b>Quota : ≤ 5 Mo / envoi</b
                  ><small>Taille maximale d'un message de campagne</small>
                </div>
              </div>
              <div class="service-item">
                <div class="si-ic">
                  <svg
                    class="icon"
                    viewBox="0 0 24 24"
                    fill="none"
                    stroke="currentColor"
                    stroke-width="2"
                    stroke-linecap="round"
                    stroke-linejoin="round"
                  >
                    <path d="M22 11.08V12a10 10 0 1 1-5.93-9.14" />
                    <path d="m9 11 3 3L22 4" />
                  </svg>
                </div>
                <div class="si-body">
                  <b>Liste validée</b><small>Liste de départ contrôlée avant envoi</small>
                </div>
              </div>
            </div>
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
    <script src="/assets/js/pages/domaines.js"></script>
  </body>
</html>
