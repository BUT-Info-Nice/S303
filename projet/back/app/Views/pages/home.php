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
    <meta
      name="description"
      content="Société de Data Mining : espaces web, bases de données, serveurs dédiés, noms de domaine et envoi de mails par lots."
    />
    <link rel="stylesheet" href="/assets/css/design-system.css?v=notification-icons-1" />
    <link rel="stylesheet" href="/assets/css/pages.css" />
  </head>
  <body>
    <!-- ===================== TOP BAR ===================== -->
    <div data-site-header data-root="." data-page="home" data-audience="public" data-search="true"></div>

    <main class="layout">
      <!-- ===== HERO ===== -->
      <section class="section">
        <div class="hero">
          <span class="badge badge-info"
            ><span class="dot"></span>Disponibilité 24/7 · sauvegarde quotidienne</span
          >
          <h1 style="margin-top: 16px">
            L'hébergement web, les bases de données et les serveurs dédiés, en toute confiance.
          </h1>
          <p>
            Des espaces web, des bases MySQL/PostgreSQL, des serveurs dédiés, des noms de domaine et
            l'envoi de mails par lots — provisionnés automatiquement dès le paiement.
          </p>
          <div class="row">
            <a class="btn btn-primary btn-lg" href="/offres">Voir les offres</a>
            <a class="btn btn-secondary btn-lg" href="/serveurs">Serveurs dédiés</a>
          </div>
        </div>
      </section>

      <!-- ===== OFFRES PHARE ===== -->
      <section class="section">
        <div class="sec-title"><span class="idx">1</span> Offres</div>
        <div class="sec-sub">
          Choisissez la formule adaptée à vos besoins. Toutes incluent la sauvegarde quotidienne
          (rsync).
        </div>
        <div class="grid3" id="offers-grid">
          <!-- rempli par JS depuis l'API, avec skeletons en attendant -->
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

      <!-- ===== ARCHITECTURE ===== -->
      <section class="section">
        <div class="sec-title"><span class="idx">2</span> Architecture & fiabilité</div>
        <div class="sec-sub">Une infrastructure maîtrisée, du DNS au stockage.</div>
        <div class="grid2">
          <div class="card card-with-icon">
            <div class="c-body">
              <div class="card-title"><b>Serveurs Apache + PHP 8</b></div>
              <ul class="card-bullets">
                <li>Hébergement web MVC</li>
                <li>phpMyAdmin inclus</li>
                <li>Bases MySQL/PostgreSQL</li>
                <li>Performance optimisée (PHP 8.3)</li>
              </ul>
            </div>
            <span class="card-icon" style="color: var(--accent)" aria-hidden="true"
              ><svg
                class="icon"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                stroke-width="2"
                stroke-linecap="round"
                stroke-linejoin="round"
              >
                <rect width="20" height="8" x="2" y="2" rx="2" ry="2" />
                <rect width="20" height="8" x="2" y="14" rx="2" ry="2" />
                <line x1="6" y1="6" x2="6.01" y2="6" />
                <line x1="6" y1="18" x2="6.01" y2="18" /></svg
            ></span>
          </div>
          <div class="card card-with-icon">
            <div class="c-body">
              <div class="card-title"><b>Sauvegarde quotidienne</b></div>
              <ul class="card-bullets">
                <li>Sauvegarde rsync quotidienne</li>
                <li>Entre le compte client et le compte backup</li>
                <li>Conservation des données pendant 6 mois</li>
              </ul>
            </div>
            <span class="card-icon" style="color: var(--green)" aria-hidden="true"
              ><svg
                class="icon"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                stroke-width="2"
                stroke-linecap="round"
                stroke-linejoin="round"
              >
                <line x1="22" y1="12" x2="2" y2="12" />
                <path
                  d="M5.45 5.11 2 12v6a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2v-6l-3.45-6.89A2 2 0 0 0 16.76 4H7.24a2 2 0 0 0-1.79 1.11z"
                />
                <line x1="6" y1="16" x2="6.01" y2="16" />
                <line x1="10" y1="16" x2="10.01" y2="16" /></svg
            ></span>
          </div>
          <div class="card card-with-icon">
            <div class="c-body">
              <div class="card-title"><b>DNS & noms de domaine</b></div>
              <ul class="card-bullets">
                <li>BIND9 avec DNSSEC</li>
                <li>Enregistrement .fr / .com / .eu</li>
                <li>Résolution de noms</li>
              </ul>
            </div>
            <span class="card-icon" style="color: var(--indigo)" aria-hidden="true"
              ><svg
                class="icon"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                stroke-width="2"
                stroke-linecap="round"
                stroke-linejoin="round"
              >
                <circle cx="12" cy="12" r="10" />
                <path d="M2 12h20" />
                <path
                  d="M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z"
                /></svg
            ></span>
          </div>
          <div class="card card-with-icon">
            <div class="c-body">
              <div class="card-title"><b>Mail & campagnes</b></div>
              <ul class="card-bullets">
                <li>Postfix/Dovecot</li>
                <li>Boîtes aux lettres</li>
                <li>Envoi de mails par lots (par 1000)</li>
              </ul>
            </div>
            <span class="card-icon" style="color: var(--amber)" aria-hidden="true"
              ><svg
                class="icon"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                stroke-width="2"
                stroke-linecap="round"
                stroke-linejoin="round"
              >
                <rect width="20" height="16" x="2" y="4" rx="2" />
                <path d="m22 7-8.97 5.7a1.94 1.94 0 0 1-2.06 0L2 7" /></svg
            ></span>
          </div>
        </div>
      </section>

      <!-- ===== STATS ===== -->
      <section class="section">
        <div class="sec-title"><span class="idx">3</span> En chiffres</div>
        <div class="grid3">
          <div class="stat stat-with-icon">
            <span class="card-icon" style="color: var(--accent)" aria-hidden="true"
              ><svg
                class="icon"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                stroke-width="2"
                stroke-linecap="round"
                stroke-linejoin="round"
              >
                <path
                  d="m12.83 2.18a2 2 0 0 0-1.66 0L2.6 6.08a1 1 0 0 0 0 1.83l8.58 3.91a2 2 0 0 0 1.66 0l8.58-3.9a1 1 0 0 0 0-1.83z"
                />
                <path d="m22 17.65-9.17 4.16a2 2 0 0 1-1.66 0L2 17.65" />
                <path d="m22 12.65-9.17 4.16a2 2 0 0 1-1.66 0L2 12.65" /></svg
            ></span>
            <div class="k">Formules d'espace web</div>
            <div class="v num" id="stat-space-count">—</div>
            <div class="sub" id="stat-space-range">—</div>
          </div>
          <div class="stat stat-with-icon">
            <span class="card-icon" style="color: var(--green)" aria-hidden="true"
              ><svg
                class="icon"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                stroke-width="2"
                stroke-linecap="round"
                stroke-linejoin="round"
              >
                <rect width="20" height="8" x="2" y="2" rx="2" ry="2" />
                <rect width="20" height="8" x="2" y="14" rx="2" ry="2" />
                <line x1="6" y1="6" x2="6.01" y2="6" />
                <line x1="6" y1="18" x2="6.01" y2="18" /></svg
            ></span>
            <div class="k">Serveurs dédiés</div>
            <div class="v num" id="stat-server-count">—</div>
            <div class="sub" id="stat-server-names">—</div>
          </div>
          <div class="stat stat-with-icon">
            <span class="card-icon" style="color: var(--indigo)" aria-hidden="true"
              ><svg
                class="icon"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                stroke-width="2"
                stroke-linecap="round"
                stroke-linejoin="round"
              >
                <path d="M3 12a9 9 0 1 0 9-9 9.75 9.75 0 0 0-6.74 2.74L3 8" />
                <path d="M3 3v5h5" />
                <path d="M12 7v5l4 2" /></svg
            ></span>
            <div class="k">Conservation sauvegarde</div>
            <div class="v num">6 mois</div>
            <div class="sub">rsync quotidien</div>
          </div>
        </div>
        <div id="home-stats-status" class="muted mt-3" role="status" aria-live="polite">
          Chargement des statistiques…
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
    <script src="/assets/js/pages/home/dom.js"></script>
    <script src="/assets/js/pages/home/catalog.js"></script>
    <script src="/assets/js/pages/home/render.js?v=offer-cart-session-1"></script>
    <script src="/assets/js/pages/home/load.js"></script>
    <script src="/assets/js/pages/home.js"></script>
  </body>
</html>
