/* Shared site header/footer for every static front-end page. */
(function (window, document) {
  'use strict';

  function link(_root, path) {
    return path;
  }

  function active(page, name) {
    return page === name ? ' aria-current="page"' : '';
  }

  function refreshCartCount() {
    var linkNode = document.querySelector('[data-cart-shortcut]');
    var countNode = document.querySelector('[data-cart-count]');
    var api = window.API;
    if (!linkNode || !countNode || !api || !api.auth || !api.cart) return;
    api.auth.me().then(function () {
      return api.cart.get();
    }).then(function (cart) {
      var count = Object.keys(cart || {}).reduce(function (sum, key) {
        return sum + Math.max(0, Number(cart[key] && cart[key].qte) || 0);
      }, 0);
      countNode.textContent = count > 99 ? '99+' : String(count);
      countNode.hidden = count === 0;
      linkNode.classList.toggle('has-items', count > 0);
      var outlineIcon = linkNode.querySelector('.cart-icon-outline');
      var filledIcon = linkNode.querySelector('.cart-icon-filled');
      if (outlineIcon) outlineIcon.hidden = count > 0;
      if (filledIcon) filledIcon.hidden = count === 0;
      linkNode.setAttribute('aria-label', count ? 'Panier, ' + count + (count === 1 ? ' article' : ' articles') : 'Panier');
      linkNode.title = count ? 'Panier (' + count + (count === 1 ? ' article)' : ' articles)') : 'Panier';
    }).catch(function () {
      countNode.hidden = true;
      linkNode.classList.remove('has-items');
      var outlineIcon = linkNode.querySelector('.cart-icon-outline');
      var filledIcon = linkNode.querySelector('.cart-icon-filled');
      if (outlineIcon) outlineIcon.hidden = false;
      if (filledIcon) filledIcon.hidden = true;
      linkNode.setAttribute('aria-label', 'Panier');
      linkNode.title = 'Panier';
    });
  }

  function initCartShortcut() {
    var linkNode = document.querySelector('[data-cart-shortcut]');
    var api = window.API;
    if (!linkNode || !api || !api.auth || !api.cart) return;
    linkNode.addEventListener('click', function (event) {
      event.preventDefault();
      api.auth.me().then(function () {
        window.location.assign('/espace-client/commande');
      }).catch(function (error) {
        if (api.error && api.error.isUnauthorized(error)) {
          window.location.assign('/espace-client');
        } else {
          window.location.assign('/espace-client/commande');
        }
      });
    });
    if (!window.__saeCartCountListener) {
      window.addEventListener('datamining:cart-updated', refreshCartCount);
      window.__saeCartCountListener = true;
    }
    refreshCartCount();
  }

  function refreshNotificationCount() {
    var linkNode = document.querySelector('[data-notification-shortcut]');
    var countNode = document.querySelector('[data-notification-count]');
    if (!linkNode || !countNode) return;
    fetch('/api/notifications', { credentials: 'same-origin', headers: { Accept: 'application/json' } })
      .then(function (response) {
        if (!response.ok) throw new Error('Notifications indisponibles');
        return response.json();
      }).then(function (payload) {
        var count = Math.max(0, Number(payload && payload.unread_count) || 0);
        var hasNotifications = !!(payload && Array.isArray(payload.notifications) && payload.notifications.length);
        countNode.textContent = count > 99 ? '99+' : String(count);
        countNode.hidden = count === 0;
        linkNode.classList.toggle('has-notifications', hasNotifications);
        linkNode.classList.toggle('has-unread', count > 0);
        linkNode.setAttribute('aria-label', count ? 'Notifications, ' + count + ' non lue(s)' : 'Notifications');
        linkNode.title = count ? count + ' notification(s) non lue(s)' : 'Notifications';
      }).catch(function () {
        countNode.hidden = true;
        linkNode.classList.remove('has-unread', 'has-notifications');
        linkNode.setAttribute('aria-label', 'Notifications');
        linkNode.title = 'Notifications';
      });
  }

  function initNotificationShortcut() {
    var linkNode = document.querySelector('[data-notification-shortcut]');
    if (!linkNode) return;
    if (!window.__saeNotificationCountListener) {
      window.addEventListener('datamining:notifications-updated', refreshNotificationCount);
      window.__saeNotificationCountListener = true;
    }
    refreshNotificationCount();
  }

  function renderHeader(slot) {
    var root = slot.getAttribute('data-root') || '.';
    var page = slot.getAttribute('data-page') || '';
    var client = slot.getAttribute('data-audience') === 'client';
    var searchable = slot.getAttribute('data-search') !== 'false';
    var tagline = client ? 'Espace client' : 'Société de Data Mining';
    var links = [
      ['home', 'Accueil', '/'],
      ['offers', 'Offres', '/offres'],
      ['servers', 'Serveurs', '/serveurs'],
      ['domains', 'Domaines', '/domaines'],
      ['docs', 'Docs', '/docs'],
      ['contact', 'Contact', '/contact'],
    ];
    var nav = links.map(function (item) {
      return '<a href="' + link(root, item[2]) + '"' + active(page, item[0]) + '>' +
        item[1] + '</a>';
    }).join('');
    var cart = '<a class="cart-shortcut" data-cart-shortcut href="/espace-client/commande" ' +
      'aria-label="Panier" title="Panier">' +
      '<svg class="icon cart-icon-outline" viewBox="0 0 24 24" fill="none" stroke="currentColor" ' +
      'stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' +
      '<circle cx="9" cy="21" r="1"></circle><circle cx="20" cy="21" r="1"></circle>' +
      '<path d="M1 1h4l2.68 13.39a2 2 0 0 0 2 1.61h9.72a2 2 0 0 0 2-1.61L23 6H6"></path></svg>' +
      '<svg class="icon cart-icon-filled" viewBox="0 0 24 24" hidden aria-hidden="true">' +
      '<path fill="currentColor" d="M2 2h3l.5 2H23l-2.3 9.6a2.2 2.2 0 0 1-2.1 1.7H9a2.2 2.2 0 0 1-2.1-1.8L5 4H2V2Zm6.8 15.5a1.8 1.8 0 1 0 0 3.6 1.8 1.8 0 0 0 0-3.6Zm10 0a1.8 1.8 0 1 0 0 3.6 1.8 1.8 0 0 0 0-3.6Z"/></svg>' +
      '<span class="cart-count" data-cart-count hidden></span></a>';
    var notifications = '<a class="notification-shortcut" data-notification-shortcut ' +
      'href="/espace-client/tableau-de-bord#notifications" aria-label="Notifications" title="Notifications">' +
      '<svg class="icon icon-bell" viewBox="0 0 24 24" fill="none" stroke="currentColor" ' +
      'stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' +
      '<path d="M18 8a6 6 0 0 0-12 0c0 7-3 7-3 9h18c0-2-3-2-3-9ZM10 21h4"></path></svg>' +
      '<span class="notification-count-bubble" id="notification-count" data-notification-count hidden></span></a>';
    var search = searchable ? '<label class="top-search">' +
      '<svg class="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" ' +
      'stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' +
      '<circle cx="11" cy="11" r="8"></circle><path d="m21 21-4.3-4.3"></path></svg>' +
      '<input type="search" id="global-search" placeholder="Rechercher" ' +
      'aria-label="Rechercher un service">' +
      '<div class="search-results" id="search-results" hidden></div></label>' : '';
    var login = page === 'dashboard' ? '/espace-client/tableau-de-bord' : '/espace-client';
    var clientCurrent = page === 'login' || page === 'dashboard';

    slot.outerHTML = '<header class="topbar"><div class="topbar-inner">' +
      '<a class="brand" href="' + link(root, '/') + '">' +
      '<span class="mono">DM</span><span class="brand-copy"><b>DataMining</b>' +
      '<span>' + tagline + '</span></span></a>' +
      '<nav class="primary-nav" aria-label="Navigation principale">' + nav +
      '<a href="' + link(root, "/admin") + '" class="btn btn-secondary btn-sm nav-admin"' +
      (page === 'admin' ? ' aria-current="page"' : '') + '>Administration</a>' +
      '<a href="' + link(root, login) + '" class="btn btn-primary btn-sm nav-client"' +
      (clientCurrent ? ' aria-current="page"' : '') + '>Espace client</a></nav>' +
      '<div class="top-actions">' + cart + notifications + search +
      '<button class="btn btn-secondary btn-sm" data-theme-toggle title="Basculer le thème" ' +
      'aria-label="Basculer le thème">' +
      '<svg class="icon icon-sun" viewBox="0 0 24 24" fill="none" stroke="currentColor" ' +
      'stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' +
      '<circle cx="12" cy="12" r="4"></circle><path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41' +
      'M17.66 17.66l1.41 1.41M2 12h2M20 12h2M6.34 17.66l-1.41-1.41' +
      'M19.07 4.93l-1.41 1.41"></path></svg>' +
      '<svg class="icon icon-moon" viewBox="0 0 24 24" fill="none" stroke="currentColor" ' +
      'stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="display:none" ' +
      'aria-hidden="true"><path d="M12 3a6 6 0 0 0 9 9 9 9 0 1 1-9-9Z"></path></svg>' +
      '</button></div></div></header>';
    initCartShortcut();
    initNotificationShortcut();
  }

  function renderFooter(slot) {
    var root = slot.getAttribute('data-root') || '.';
    slot.outerHTML = '<footer class="site"><div class="footer-inner"><div class="footer-main">' +
      '<div class="footer-brand"><a class="brand" href="' + link(root, '/') + '">' +
      '<span class="mono">DM</span><span class="brand-copy"><b>DataMining</b>' +
      '<span>Société de Data Mining</span></span></a>' +
      '<p>Retrouvez les offres, les informations sur les services et les ressources utiles ' +
      'dans un même espace.</p><a class="footer-email" href="mailto:support@dataminer.sae.fr">' +
      'support@dataminer.sae.fr</a></div><div class="footer-links">' +
      '<section aria-labelledby="footer-offres-title"><h2 id="footer-offres-title">Nos services</h2>' +
      '<ul><li><a href="' + link(root, '/offres') + '">Offres d’hébergement</a></li>' +
      '<li><a href="' + link(root, '/serveurs') + '">Serveurs dédiés</a></li>' +
      '<li><a href="' + link(root, '/domaines') + '">Noms de domaine</a></li></ul></section>' +
      '<section aria-labelledby="footer-ressources-title"><h2 id="footer-ressources-title">' +
      'Ressources</h2><ul><li><a href="' + link(root, '/') + '">Accueil</a></li>' +
      '<li><a href="' + link(root, '/docs') + '">Documentation</a></li>' +
      '<li><a href="' + link(root, '/contact') + '">Contact &amp; support</a></li></ul></section>' +
      '<section aria-labelledby="footer-client-title"><h2 id="footer-client-title">Espace client</h2>' +
      '<ul><li><a href="' + link(root, '/espace-client') + '">Connexion au compte</a></li>' +
      '<li><a href="mailto:support@dataminer.sae.fr?subject=Demande%20d%27assistance">' +
      'Écrire au support</a></li></ul></section></div></div>' +
      '<div class="footer-bottom"><span>© 2026–2027 DataMining · Société de Data Mining</span>' +
      '<span>Projet SAE S3.03 · IUT de Nice</span><span>TVA 20&nbsp;%</span></div>' +
      '</div></footer>';
  }

  document.querySelectorAll('[data-site-header]').forEach(renderHeader);
  document.querySelectorAll('[data-site-footer]').forEach(renderFooter);
})(window, document);
