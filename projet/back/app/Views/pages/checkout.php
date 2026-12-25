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
  <?php $sitePage = 'checkout'; $siteAudience = 'client'; $siteSearch = true; require __DIR__ . '/../partials/header.php'; ?>
  <main class="layout">
    <div class="breadcrumb"><a href="/">Accueil</a><span class="sep">/</span><a href="/espace-client/tableau-de-bord">Espace client</a><span class="sep">/</span><span class="crumb-current">Panier et commande</span></div>
    <header class="section"><h1>Finaliser votre commande</h1><p class="muted">Vérifiez le panier, obtenez un devis estimatif, puis confirmez la commande. Le paiement est simulé.</p></header>
    <div id="checkout-alert" class="alert alert-danger" role="alert" hidden></div>
    <section class="card mb-5" aria-labelledby="add-offer-title">
      <div class="c-head"><b id="add-offer-title">Ajouter une offre</b></div>
      <div class="c-body form-inline">
        <label class="label" for="offer-select">Offre</label>
        <select class="input" id="offer-select"></select>
        <button class="btn btn-secondary" id="add-offer" type="button">Ajouter au panier</button>
      </div>
      <div class="c-body form-inline">
        <label class="label" for="invoice-type">Périodicité de la facture</label>
        <select class="input" id="invoice-type">
          <option value="ponctuelle">Ponctuelle</option>
          <option value="mensuelle">Mensuelle</option>
          <option value="annuelle">Annuelle</option>
        </select>
      </div>
    </section>
    <section class="card mb-5" aria-labelledby="cart-title">
      <div class="c-head"><b id="cart-title">Votre panier</b></div>
      <div class="c-body">
        <div id="cart-items" aria-live="polite">Chargement du panier…</div>
        <div class="row mt-3" style="gap: 10px">
          <button class="btn btn-secondary" id="make-quote" type="button">Préparer le devis</button>
          <button class="btn btn-primary" id="place-order" type="button">Confirmer et commander</button>
        </div>
      </div>
    </section>
    <section class="card mb-5" id="quote-panel" aria-labelledby="quote-title" hidden>
      <div class="c-head"><b id="quote-title">Devis estimatif</b></div><div class="c-body" id="quote-details"></div>
    </section>
    <section class="card" id="confirmation" aria-labelledby="confirmation-title" hidden>
      <div class="c-head"><b id="confirmation-title">Commande confirmée</b></div><div class="c-body" id="confirmation-details" aria-live="polite"></div>
    </section>
  </main>
  <?php require __DIR__ . '/../partials/footer.php'; ?>
  <script>window.DATAMINING_CONFIG = { apiBase: '/api' }; window.DATAMINING = window.DATAMINING || {};</script>
  <script src="/assets/js/api.js"></script><script src="/assets/js/api/validation.js"></script>
  <script src="/assets/js/api/resources/auth.js"></script><script src="/assets/js/api/resources/offers.js"></script>
  <script src="/assets/js/api/resources/cart.js?v=cart-shortcut-1"></script><script src="/assets/js/api/resources/orders.js"></script>
  <script src="/assets/js/components/site-shell.js?v=notification-bell-empty-3"></script><script src="/assets/js/pages/checkout.js?v=mailbox-provisioning-status-1"></script>
</body>
</html>
