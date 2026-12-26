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
    <link rel="stylesheet" href="/assets/css/design-system.css?v=tab-indicator-z-1" />
    <link rel="stylesheet" href="/assets/css/pages.css?v=notification-center-filters-2" />
  </head>
  <body>
    <?php $sitePage = 'dashboard'; $siteAudience = 'client'; $siteSearch = true; require __DIR__ . '/../partials/header.php'; ?>

    <main class="layout">
      <div class="breadcrumb">
        <a href="/">Accueil</a><span class="sep">/</span
        ><a href="/espace-client">Espace client</a><span class="sep">/</span
        ><span class="crumb-current">Overview</span>
      </div>
      <div id="dashboard-alert" class="alert alert-danger" role="alert" hidden></div>

      <div class="client-shell">
        <nav class="client-side">
          <div class="row" style="gap: 10px; margin-bottom: 16px">
            <div class="avatar"><div class="avatar-fallback" id="client-initials">—</div></div>
            <div>
              <b style="font-size: 14px" id="client-name">Chargement…</b><br /><small
                class="muted"
                id="client-email"
                >—</small
              >
            </div>
          </div>
          <a class="active" href="#overview" data-sidebar-tab="overview"
            ><svg
              class="icon"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              stroke-width="2"
              stroke-linecap="round"
              stroke-linejoin="round"
            >
              <rect x="3" y="3" width="7" height="9" rx="1" />
              <rect x="14" y="3" width="7" height="5" rx="1" />
              <rect x="14" y="12" width="7" height="9" rx="1" />
              <rect x="3" y="16" width="7" height="5" rx="1" />
            </svg>
            Overview</a
          >
          <a href="#services" data-sidebar-tab="services"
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
                d="M2 4.5A1.5 1.5 0 0 1 3.5 3h9A1.5 1.5 0 0 1 14 4.5v7A1.5 1.5 0 0 1 12.5 13h-9A1.5 1.5 0 0 1 2 11.5v-7Z"
              />
              <path
                d="M2 6.5A.5.5 0 0 0 2.5 7v7a.5.5 0 0 0 .5.5h9a.5.5 0 0 0 .5-.5V7a.5.5 0 0 0-.5-.5h-9Z"
              />
              <path d="M6 9h6M6 11.5h4" />
            </svg>
            Services</a
          >
          <a href="#invoices" data-sidebar-tab="invoices"
            ><svg
              class="icon"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              stroke-width="2"
              stroke-linecap="round"
              stroke-linejoin="round"
            >
              <path d="M15 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7Z" />
              <path d="M14 2v4a2 2 0 0 0 2 2h4" />
              <path d="M16 13H8M16 17H8M10 9H8" />
            </svg>
            Factures</a
          >
          <a href="#settings" data-sidebar-tab="settings"
            ><svg
              class="icon"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              stroke-width="2"
              stroke-linecap="round"
              stroke-linejoin="round"
            >
              <line x1="4" x2="4" y1="21" y2="14" />
              <line x1="4" x2="4" y1="10" y2="3" />
              <line x1="12" x2="12" y1="21" y2="12" />
              <line x1="12" x2="12" y1="8" y2="3" />
              <line x1="20" x2="20" y1="21" y2="16" />
              <line x1="20" x2="20" y1="12" y2="3" />
              <line x1="1" x2="7" y1="14" y2="14" />
              <line x1="9" x2="15" y1="8" y2="8" />
              <line x1="17" x2="23" y1="16" y2="16" />
            </svg>
            Paramètres</a
          >
          <a href="#notifications" data-sidebar-tab="notifications">Notifications <span id="notification-unread-count" class="notification-count" hidden></span></a>
          <div class="divider"></div>
          <a href="/espace-client/commande" data-client-checkout>Panier et commande</a>
          <a href="/espace-client" id="logout-link"
            ><svg
              class="icon"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              stroke-width="2"
              stroke-linecap="round"
              stroke-linejoin="round"
            >
              <path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4" />
              <polyline points="16 17 21 12 16 7" />
              <line x1="21" y1="12" x2="9" y2="12" />
            </svg>
            Déconnexion</a
          >
        </nav>

        <div>
          <div data-tabs class="nav-tabs">
            <div class="tab-indicator"></div>
            <button data-tab="overview" class="active" type="button">Overview</button>
            <button data-tab="services" type="button">Services</button>
            <button data-tab="invoices" type="button">Factures</button>
            <button data-tab="notifications" type="button">Notifications <span id="notification-tab-count" class="notification-count" hidden></span></button>
            <button data-tab="settings" type="button">Paramètres</button>
          </div>

          <div class="tab-panel" data-panel="overview">
            <div class="row" style="justify-content: space-between; margin-bottom: 20px">
              <div>
                <h2 style="margin-bottom: 4px">Overview</h2>
                <p class="muted">Synthèse de votre espace client.</p>
              </div>
              <a class="btn btn-primary btn-sm" href="/offres"
                ><svg
                  class="icon icon-sm"
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  stroke-width="2"
                  stroke-linecap="round"
                  stroke-linejoin="round"
                >
                  <path d="M5 12h14M12 5v14" />
                </svg>
                Nouveau service</a
              >
            </div>

            <div class="grid3 mb-5">
              <div class="stat">
                <div class="k">Espace utilisé</div>
                <div class="v num" id="storage-usage">—</div>
                <div class="sub" id="storage-note">Chargement…</div>
              </div>
              <div class="stat">
                <div class="k">Boîtes courriel</div>
                <div class="v num" id="mail-usage">—</div>
                <div class="sub" id="mail-note">Chargement…</div>
              </div>
              <div class="stat">
                <div class="k">Factures impayées</div>
                <div class="v num" id="unpaid-count">—</div>
                <div class="sub" id="unpaid-note">Chargement…</div>
              </div>
            </div>

            <div class="alert alert-warning mb-5" id="unpaid-warning" hidden>
              <svg
                class="icon ic"
                viewBox="0 0 24 24"
                fill="none"
                stroke="var(--amber)"
                stroke-width="2"
                stroke-linecap="round"
                stroke-linejoin="round"
              >
                <path
                  d="m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3Z"
                />
                <path d="M12 9v4M12 17h.01" />
              </svg>
              <div id="unpaid-warning-text"></div>
            </div>

            <h3 class="mb-3">Services actifs</h3>
            <div class="card">
              <div style="overflow-x: auto">
                <table class="table" id="dash-table">
                  <thead>
                    <tr>
                      <th>Service</th>
                      <th>Forfait</th>
                      <th>Statut</th>
                      <th class="num-col">Renouvellement</th>
                    </tr>
                  </thead>
                  <tbody id="dashboard-services-body">
                    <tr>
                      <td colspan="4" class="center muted">Chargement des services…</td>
                    </tr>
                  </tbody>
                </table>
              </div>
            </div>
            <div class="pagination-row mt-3" id="services-pagination" hidden>
              <div class="pagination" id="pg"></div>
              <div class="muted" id="pg-range"></div>
            </div>
          </div>

          <div class="tab-panel" data-panel="services" hidden>
            <h2 style="margin-bottom: 4px">Services</h2>
            <p class="muted">Retrouvez les services rattachés à votre compte.</p>
            <section class="card mt-4 mb-4" aria-labelledby="mailboxes-title">
              <div class="c-head"><b id="mailboxes-title">Mes boîtes mail</b></div>
              <div class="c-body">
                <p class="muted">Les adresses et identifiants restent consultables ici. Un nouveau mot de passe n’est montré qu’une fois après sa création ou sa réinitialisation.</p>
                <div id="mailboxes-list" aria-live="polite"><p class="muted">Chargement des boîtes mail…</p></div>
              </div>
            </section>
            <section class="card mt-4 mb-4" id="sauvegardes" aria-labelledby="backups-title">
              <div class="c-head"><b id="backups-title">Mes sauvegardes</b></div>
              <div class="c-body">
                <p class="muted">
                  Chaque service dispose d’un espace réservé, copié une fois par jour et conservé six mois.
                  L’accès est un compte SFTP en lecture seule, propre au service : la restauration se fait
                  en récupérant les fichiers par ce compte, il n’y a pas de bouton de restauration ici.
                </p>
                <div id="backups-list" aria-live="polite"><p class="muted">Chargement des sauvegardes…</p></div>
              </div>
            </section>
            <div class="row mt-4 mb-4">
              <a class="btn btn-primary btn-md" href="/offres">Découvrir les offres</a>
            </div>
            <div class="card">
              <div style="overflow-x: auto">
                <table class="table">
                  <thead>
                    <tr>
                      <th>Service</th>
                      <th>Forfait</th>
                      <th>Statut</th>
                      <th class="num-col">Renouvellement</th>
                    </tr>
                  </thead>
                  <tbody id="all-services-body">
                    <tr>
                      <td colspan="4" class="center muted">Chargement des services…</td>
                    </tr>
                  </tbody>
                </table>
              </div>
            </div>
          </div>

          <div class="tab-panel" data-panel="invoices" hidden>
            <h2 style="margin-bottom: 4px">Factures</h2>
            <p class="muted">Consultez vos factures. TVA 20 %.</p>
            <div class="invoice-table-card mt-4">
              <div style="overflow-x: auto">
                <table class="table">
                  <thead>
                    <tr>
                      <th>Facture</th>
                      <th>Émis le</th>
                      <th>Échéance</th>
                      <th class="num-col">Montant TTC</th>
                      <th>Statut</th>
                      <th class="center">Action</th>
                    </tr>
                  </thead>
                  <tbody id="invoices-body">
                    <tr>
                      <td colspan="6" class="center muted">Chargement des factures…</td>
                    </tr>
                  </tbody>
                </table>
              </div>
            </div>
            <p id="invoice-action-status" role="status" aria-live="polite"></p>
          </div>

          <div class="tab-panel" data-panel="notifications" hidden>
            <h2 style="margin-bottom: 4px">Notifications</h2>
            <p class="muted">Messages de l’administration pour votre compte.</p>
            <div class="notifications-toolbar" role="search" aria-label="Rechercher et filtrer les notifications">
              <label for="notification-search">Rechercher<input class="input" id="notification-search" type="search" placeholder="Mot dans le titre ou le message…" autocomplete="off"></label>
              <label for="notification-status-filter">Afficher<select class="input" id="notification-status-filter"><option value="all">Toutes</option><option value="unread">Non lues</option><option value="read">Lues</option></select></label>
              <label for="notification-sort">Trier<select class="input" id="notification-sort"><option value="newest">Plus récentes</option><option value="oldest">Plus anciennes</option></select></label>
            </div>
            <p id="notification-filter-summary" class="notification-filter-summary" aria-live="polite"></p>
            <div id="client-notifications-list" class="client-notifications-list" aria-live="polite">
              <p class="center muted">Chargement des notifications…</p>
            </div>
          </div>

          <div class="tab-panel" data-panel="settings" hidden>
            <h2 style="margin-bottom: 4px">Paramètres</h2>
            <p class="muted">Coordonnées enregistrées pour votre compte.</p>
            <div class="card mt-4" style="max-width: 520px">
              <div class="c-body">
                <div class="field">
                  <label class="label" for="set-name">Nom</label
                  ><input class="input" id="set-name" value="—" readonly />
                </div>
                <div class="field">
                  <label class="label" for="set-email">Courriel</label
                  ><input class="input" id="set-email" value="—" readonly />
                </div>
                <div class="field">
                  <label class="label" for="set-phone">Téléphone</label
                  ><input class="input" id="set-phone" value="—" readonly />
                </div>
                <div class="field">
                  <label class="label" for="set-address">Adresse</label
                  ><input class="input" id="set-address" value="—" readonly />
                </div>
                <p class="muted">
                  Pour modifier vos coordonnées, <a href="/contact">contactez le support</a>.
                </p>
              </div>
            </div>
          </div>
        </div>
      </div>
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
    <script src="/assets/js/api/resources/notifications.js?v=client-center-1"></script>
    <script src="/assets/js/api/resources/invoices.js"></script>
    <script src="/assets/js/api/resources/mailboxes.js?v=mailbox-reset-1"></script>
    <script src="/assets/js/api/resources/backups.js?v=client-backup-1"></script>
    <script src="/assets/js/api/resources/search.js"></script>
    <script src="/assets/js/app/theme.js"></script>
    <script src="/assets/js/app/search.js"></script>
    <script src="/assets/js/app/tabs.js"></script>
    <script src="/assets/js/app/overlays.js"></script>
    <script src="/assets/js/app/bootstrap.js"></script>
    <script src="/assets/js/components/site-shell.js?v=notification-bell-empty-3"></script>
    <script src="/assets/js/app.js"></script>
    <script src="/assets/js/pages/dashboard/dom.js?v=quota-bar-scale-1"></script>
    <script src="/assets/js/pages/dashboard/services.js?v=invoice-action-gap-1"></script>
    <script src="/assets/js/pages/dashboard/mailboxes.js?v=mailbox-reset-1"></script>
    <script src="/assets/js/pages/dashboard/backups.js?v=client-backup-1"></script>
    <script src="/assets/js/pages/dashboard/notifications.js?v=notification-ui-2"></script>
    <script src="/assets/js/pages/dashboard/dashboard.js"></script>
    <script src="/assets/js/pages/dashboard/load.js?v=client-notifications-1"></script>
    <script src="/assets/js/pages/dashboard.js?v=client-backup-1"></script>
  </body>
</html>
