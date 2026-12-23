<?php
// Generated server-side MVC view. Edit the paired HTML source instead.
?>
<!doctype html>
<html lang="fr" data-theme="light">
<head>
  <meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1">
  <title><?= htmlspecialchars($pageTitle, ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8') ?></title>
  <link rel="stylesheet" href=\"/assets/css/design-system.css"><link rel="stylesheet" href=\"/assets/css/pages.css">
  <style>
    .admin-layout{display:grid;grid-template-columns:245px minmax(0,1fr);gap:24px;max-width:1440px;margin:auto;padding:24px}
    .admin-nav{position:sticky;top:16px;align-self:start;max-height:calc(100vh - 32px);overflow:auto}
    .admin-nav a{display:block;padding:9px 12px;border-radius:8px;color:inherit;text-decoration:none}
    .admin-nav a[aria-current="page"],.admin-nav a:hover{background:var(--surface-2,#f1f5f9)}
    .admin-content section{scroll-margin-top:18px;margin-bottom:24px}.admin-content h2{margin-top:0}
    .admin-table-wrap{overflow:auto}.admin-table-wrap table{min-width:680px;width:100%}
    .admin-actions{display:flex;gap:8px;flex-wrap:wrap}.admin-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:12px}
    .admin-note{font-size:.9rem}.admin-hidden{display:none!important}
    @media(max-width:800px){.admin-layout{grid-template-columns:1fr;padding:12px}.admin-nav{position:static;max-height:none}.admin-nav-list{display:flex;overflow:auto;gap:4px}.admin-nav-list a{white-space:nowrap}}
  </style>
</head>
<body>
<main class="admin-layout">
  <aside class="card admin-nav"><div class="c-body">
    <h1 class="h4">Administration</h1>
    <label class="label" for="admin-token">Jeton administrateur</label>
    <input class="input" id="admin-token" type="password" autocomplete="off" placeholder="Saisir le jeton">
    <button class="btn btn-primary mt-2" id="admin-unlock" type="button">Ouvrir la console</button>
    <p id="admin-auth-status" role="status" aria-live="polite"></p>
    <nav id="admin-nav" class="admin-nav-list admin-hidden" aria-label="Navigation administration">
      <a href="#overview">Synthèse</a><a href="#aging">Impayés</a><a href="#clients">Clients</a>
      <a href="#services">Services</a><a href="#catalog">Catalogue</a><a href="#payments">Paiements</a>
      <a href="#credits">Avoirs</a><a href="#notifications">Notifications</a><a href="#campaigns">Mailing</a>
      <a href="#databases">Bases de données</a><a href="#audit">Journal d’audit</a>
    </nav>
  </div></aside>
  <div id="admin-content" class="admin-content admin-hidden">
    <header class="row" style="justify-content:space-between;align-items:center"><div><h1>Console de gestion</h1><p class="muted">Les actions sensibles sont journalisées. Le jeton reste en mémoire dans cet onglet.</p></div><button class="btn btn-ghost" id="admin-lock" type="button">Verrouiller</button></header>
    <p id="admin-status" role="status" aria-live="polite"></p>
    <section id="overview" class="card"><div class="c-body"><h2>Synthèse financière et activité</h2><div id="overview-cards" class="admin-grid"><p>Chargement des indicateurs…</p></div><div class="admin-grid mt-3"><div><h3>Clients à risque</h3><div class="admin-table-wrap"><table class="table"><tbody id="risk-clients"></tbody></table></div></div><div><h3>Impayés par ancienneté</h3><div class="admin-table-wrap"><table class="table"><tbody id="aging-summary"></tbody></table></div></div></div></div></section>
    <section id="aging" class="card"><div class="c-body"><h2>Factures impayées</h2><p class="admin-note">Tranches calculées à partir de l’échéance de chaque facture impayée.</p><div id="aging-detail"></div></div></section>
    <section id="clients" class="card"><div class="c-body"><h2>Comptes clients</h2><div class="admin-table-wrap"><table class="table"><thead><tr><th>Client</th><th>Coordonnées</th><th>Statut</th><th>Impayés</th><th>Actions</th></tr></thead><tbody id="clients-body"><tr><td colspan="5">Chargement…</td></tr></tbody></table></div></div></section>
    <section id="services" class="card"><div class="c-body"><h2>Services et suspension</h2><p class="admin-note">Suspendre un service n’affecte pas les autres services du client.</p><div class="admin-table-wrap"><table class="table"><thead><tr><th>Service</th><th>Client</th><th>Offre</th><th>Statut</th><th>Action</th></tr></thead><tbody id="services-body"><tr><td colspan="5">Chargement…</td></tr></tbody></table></div></div></section>
    <section id="catalog" class="card"><div class="c-body"><h2>Catalogue des offres</h2><form id="offer-form" class="admin-grid">
      <input type="hidden" id="offer-edit-id"><label class="label">Identifiant<input class="input" id="offer-id" maxlength="30" pattern="[a-z0-9][a-z0-9-]{1,29}" required></label>
      <label class="label">Type<select class="input" id="offer-type"><option value="espace">Espace</option><option value="serveur">Serveur</option><option value="base">Base de données</option><option value="domaine">Domaine</option><option value="mail">Mail</option></select></label>
      <label class="label">Nom<input class="input" id="offer-name" maxlength="60" required></label><label class="label">Prix HT<input class="input" id="offer-price" type="number" min="0" step="0.01" required></label>
      <label class="label">Période<select class="input" id="offer-period"><option value="mensuel">Mensuelle</option><option value="annuel">Annuelle</option></select></label>
      <label class="label">Espace (Mo)<input class="input" id="offer-space" type="number" min="0" value="0"></label><label class="label">Courriels<input class="input" id="offer-mail" type="number" min="0" value="0"></label><label class="label">Bases<input class="input" id="offer-dbs" type="number" min="0" value="0"></label><label class="label">CPU<input class="input" id="offer-cpus" type="number" min="0"></label><label class="label">RAM (Go)<input class="input" id="offer-ram" type="number" min="0"></label><label class="label">Stockage (Go)<input class="input" id="offer-storage" type="number" min="0"></label><label class="label"><input id="offer-featured" type="checkbox"> Mise en avant</label>
      <label class="label">Description<input class="input" id="offer-description" maxlength="5000"></label><button class="btn btn-primary" id="offer-save" type="submit">Ajouter l’offre</button><button class="btn btn-ghost" id="offer-cancel" type="button">Effacer le formulaire</button>
    </form><div class="admin-table-wrap mt-3"><table class="table"><thead><tr><th>Offre</th><th>Type</th><th>Tarif</th><th>État</th><th>Actions</th></tr></thead><tbody id="offers-body"><tr><td colspan="5">Chargement…</td></tr></tbody></table></div></div></section>
    <section id="payments" class="card"><div class="c-body"><h2>Factures et paiements</h2><label class="label" for="payment-filter">Filtrer par statut</label><select class="input" id="payment-filter"><option value="">Tous</option><option value="payee">Payée</option><option value="en_attente">En attente</option><option value="impayee">Impayée</option></select><div class="admin-table-wrap mt-3"><table class="table"><thead><tr><th>Facture</th><th>Client</th><th>Date</th><th>TTC</th><th>Statut</th><th>Détail</th></tr></thead><tbody id="payments-body"></tbody></table></div></div></section>
    <section id="credits" class="card"><div class="c-body"><h2>Avoirs</h2><p>La création et la numérotation des avoirs sont gérées depuis l’écran dédié.</p><a class="btn btn-primary" href="/admin/factures">Ouvrir la gestion des factures et avoirs</a></div></section>
    <section id="notifications" class="card"><div class="c-body"><h2>Notification client</h2><form id="notification-form"><label class="label" for="notification-client">Client</label><select class="input" id="notification-client" required></select><label class="label mt-2" for="notification-message">Message</label><textarea class="input" id="notification-message" rows="4" maxlength="2000" required></textarea><button class="btn btn-primary mt-2" type="submit">Enregistrer la notification</button></form><p class="admin-note">Le message est journalisé localement. Aucun transport SMTP n’est configuré : le destinataire ne recevra pas de courriel.</p></div></section>
    <section id="campaigns" class="card"><div class="c-body"><h2>Contrôle du mailing de masse</h2><p>Aucune passerelle de mailing n’est connectée. Enregistrer un signalement place l’identifiant de campagne sur la liste de blocage locale ; l’envoi externe doit être arrêté dans le système d’envoi.</p><form id="campaign-form"><label class="label" for="campaign-id">Identifiant de campagne</label><input class="input" id="campaign-id" maxlength="120" required><label class="label mt-2" for="campaign-reason">Motif du blocage</label><textarea class="input" id="campaign-reason" maxlength="1000" required></textarea><button class="btn btn-danger mt-2" type="submit">Signaler et bloquer</button></form></div></section>
    <section id="databases" class="card"><div class="c-body"><h2>Supervision des bases</h2><div id="database-status">Chargement…</div><p class="admin-note">Cette version utilise un schéma applicatif partagé. Les services « base » sont des ressources logiques ; il n’existe pas de base physique par client à superviser.</p><div class="admin-table-wrap"><table class="table"><thead><tr><th>Client</th><th>Service de base logique</th><th>État</th></tr></thead><tbody id="database-logical"></tbody></table></div></div></section>
    <section id="audit" class="card"><div class="c-body"><h2>Journal des actions administratives</h2><div class="admin-table-wrap"><table class="table"><thead><tr><th>Date UTC</th><th>Opérateur</th><th>Action</th><th>Cible</th><th>Détails</th></tr></thead><tbody id="audit-body"></tbody></table></div></div></section>
  </div>
</main>
<script src="/admin/admin.js"></script>
</body></html>
