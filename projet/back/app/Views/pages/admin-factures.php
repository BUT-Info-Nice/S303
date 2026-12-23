<?php
// Generated server-side MVC view. Edit the paired HTML source instead.
?>
<!doctype html>
<html lang="fr" data-theme="light">
<head>
  <meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1">
  <title><?= htmlspecialchars($pageTitle, ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8') ?></title>
  <link rel="stylesheet" href=\"/assets/css/design-system.css"><link rel="stylesheet" href=\"/assets/css/pages.css">
</head>
<body>
  <main class="layout" style="padding-top:32px">
    <h1>Administration des factures</h1>
    <p class="muted">Accès protégé par le jeton administrateur configuré côté serveur. Le jeton reste uniquement en mémoire dans cette page.</p>
    <div class="card"><div class="c-body">
      <label class="label" for="admin-token">Jeton administrateur</label>
      <input class="input" id="admin-token" type="password" autocomplete="off" required>
      <button class="btn btn-primary mt-3" id="load-invoices" type="button">Charger les factures</button>
      <p id="admin-status" role="status" aria-live="polite"></p>
    </div></div>
    <div class="card mt-4" style="overflow-x:auto"><table class="table">
      <thead><tr><th>Facture</th><th>Client</th><th>Échéance</th><th>TTC</th><th>Statut</th><th>Relances</th><th>Actions</th></tr></thead>
      <tbody id="admin-invoices"><tr><td colspan="7">Saisissez le jeton et chargez la liste.</td></tr></tbody>
    </table></div>
  </main>
  <script src="/admin/factures.js"></script>
</body>
</html>
