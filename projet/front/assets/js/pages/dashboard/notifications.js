/* In-app client notification center. */
(function (window, document) {
  'use strict';
  var D = (window.SAEDashboard = window.SAEDashboard || {});
  var list = document.getElementById('client-notifications-list');
  var sidebarCount = document.getElementById('notification-unread-count');
  var tabCount = document.getElementById('notification-tab-count');
  var status = null;

  function updateCount(count) {
    [sidebarCount, tabCount].forEach(function (node) {
      if (!node) return;
      node.textContent = count > 99 ? '99+' : String(count);
      node.hidden = count === 0;
      node.setAttribute('aria-label', count + ' notifications non lues');
    });
  }
  function formatDate(value) {
    if (!value) return 'Date inconnue';
    var date = new Date(String(value).replace(' ', 'T'));
    return isNaN(date.getTime()) ? String(value) : new Intl.DateTimeFormat('fr-FR', { dateStyle: 'medium', timeStyle: 'short' }).format(date);
  }
  function render(payload) {
    list.replaceChildren();
    updateCount(Number(payload.unread_count || 0));
    var notifications = payload.notifications || [];
    if (!notifications.length) {
      var empty = document.createElement('p');
      empty.className = 'card c-body center muted';
      empty.textContent = 'Vous n’avez aucune notification pour le moment.';
      list.appendChild(empty);
      return;
    }
    notifications.forEach(function (notification) {
      var card = document.createElement('article');
      card.className = 'client-notification' + (notification.read ? ' is-read' : ' is-unread');
      var heading = document.createElement('div'); heading.className = 'client-notification-heading';
      var title = document.createElement('h3'); title.textContent = notification.title || 'Message de l’administration';
      var badge = document.createElement('span'); badge.className = 'notification-state' + (notification.read ? '' : ' is-unread');
      badge.textContent = notification.read ? 'Lue' : 'Non lue';
      heading.append(title, badge);
      var time = document.createElement('time'); time.className = 'client-notification-date';
      time.dateTime = String(notification.created_at || ''); time.textContent = formatDate(notification.created_at);
      var message = document.createElement('p'); message.className = 'client-notification-message'; message.textContent = notification.message || '';
      card.append(heading, time, message);
      if (!notification.read) {
        var button = document.createElement('button'); button.type = 'button'; button.className = 'btn btn-secondary btn-sm'; button.textContent = 'Marquer comme lue';
        button.addEventListener('click', function () {
          button.disabled = true;
          D.api.notifications.markRead(notification.id).then(D.loadNotifications).catch(function (error) {
            if (status) status.textContent = 'Impossible de mettre à jour cette notification : ' + D.api.error.message(error);
            button.disabled = false;
          });
        });
        card.appendChild(button);
      }
      list.appendChild(card);
    });
  }
  D.loadNotifications = function () {
    if (!list || !D.api || !D.api.notifications) return Promise.resolve();
    if (!status) {
      status = document.createElement('p'); status.className = 'client-notification-status';
      status.setAttribute('role', 'status'); status.setAttribute('aria-live', 'polite');
      list.parentNode.appendChild(status);
    }
    return D.api.notifications.list().then(render).catch(function (error) {
      list.replaceChildren();
      updateCount(0);
      var message = document.createElement('p'); message.className = 'alert alert-danger';
      message.textContent = 'Impossible de charger les notifications : ' + D.api.error.message(error);
      list.appendChild(message);
    });
  };
})(window, document);
