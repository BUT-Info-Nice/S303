/* Behaviour for the PHP-rendered shared site header (cart and notification shortcuts). */
(function (window, document) {
  'use strict';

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
        // Keep the bell filled only while there is something unread; read history must not leave it filled.
        var hasNotifications = count > 0;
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

  initCartShortcut();
  initNotificationShortcut();
})(window, document);
