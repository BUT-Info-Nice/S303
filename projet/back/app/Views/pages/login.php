<?php
// Generated server-side MVC view. Edit the paired HTML source instead.
?>
<!doctype html>
<html lang="fr" data-theme="light">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <title><?= htmlspecialchars($pageTitle, ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8') ?></title>
    <link rel="stylesheet" href="/assets/css/design-system.css" />
    <link rel="stylesheet" href="/assets/css/pages.css" />
  </head>
  <body>
    <div data-site-header data-root=".." data-page="login" data-audience="client" data-search="false"></div>

    <main class="layout">
      <div class="breadcrumb">
        <a href="/">Accueil</a><span class="sep">/</span
        ><span class="crumb-current">Espace client</span>
      </div>

      <section class="section">
        <div class="card auth-card">
          <div class="c-head"><h1>Connexion à l'espace client</h1></div>
          <div class="c-body">
            <div id="login-alert" class="alert alert-danger hide" role="alert"></div>
            <form id="login-form">
              <div class="field">
                <label class="label" for="email">Adresse courriel</label>
                <input
                  class="input"
                  type="email"
                  id="email"
                  name="email"
                  placeholder="vous@dataminer.sae.fr"
                  required
                  autocomplete="email"
                />
              </div>
              <div class="field">
                <label class="label" for="password">Mot de passe</label>
                <input
                  class="input"
                  type="password"
                  id="password"
                  name="password"
                  required
                  autocomplete="current-password"
                />
              </div>
              <div class="row" style="justify-content: flex-end; margin-bottom: 16px">
                <a
                  href="mailto:support@dataminer.sae.fr?subject=R%C3%A9initialisation%20du%20mot%20de%20passe"
                  style="font-size: 13px"
                  >Mot de passe oublié ?</a
                >
              </div>
              <button class="btn btn-primary btn-md btn-block" type="submit">Se connecter</button>
            </form>
            <div class="divider"></div>
            <p class="muted center" style="font-size: 13px">
              Pas encore client ? <a href="/inscription">Créer un compte</a>.
            </p>
          </div>
        </div>
      </section>
    </main>

    <div data-site-footer data-root=".."></div>

    <script>
      window.DATAMINING_CONFIG = { apiBase: '/api' };
      window.DATAMINING = window.DATAMINING || {};
    </script>
    <script src="/assets/js/api.js"></script>
    <script src="/assets/js/api/validation.js"></script>
    <script src="/assets/js/api/resources/auth.js"></script>
    <script src="/assets/js/api/resources/offers.js"></script>
    <script src="/assets/js/api/resources/services.js"></script>
    <script src="/assets/js/api/resources/cart.js"></script>
    <script src="/assets/js/api/resources/orders.js"></script>
    <script src="/assets/js/api/resources/dashboard.js"></script>
    <script src="/assets/js/api/resources/invoices.js"></script>
    <script src="/assets/js/api/resources/search.js"></script>
    <script src="/assets/js/app/theme.js"></script>
    <script src="/assets/js/app/search.js"></script>
    <script src="/assets/js/app/tabs.js"></script>
    <script src="/assets/js/app/overlays.js"></script>
    <script src="/assets/js/app/bootstrap.js"></script>
    <script src="/assets/js/components/site-shell.js?v=admin-nav-eeb8a55"></script>
    <script src="/assets/js/app.js"></script>
    <script src="/assets/js/pages/login.js"></script>
  </body>
</html>
