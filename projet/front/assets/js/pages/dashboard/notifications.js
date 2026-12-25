/* In-app client notification center with local filters and read-state actions. */
(function (window, document) {
  'use strict';
  var D = (window.SAEDashboard = window.SAEDashboard || {});
  var list = document.getElementById('client-notifications-list');
  var searchInput = document.getElementById('notification-search');
  var statusFilter = document.getElementById('notification-status-filter');
  var sortFilter = document.getElementById('notification-sort');
  var summary = document.getElementById('notification-filter-summary');
  var sidebarCount = document.getElementById('notification-unread-count');
  var tabCount = document.getElementById('notification-tab-count');
  var status = null;
  var notificationData = { notifications: [], unread_count: 0 };

  function updateCount(count) {
    [sidebarCount, tabCount].forEach(function (node) {
      if (!node) return;
      node.textContent = count > 99 ? '99+' : String(count);
      node.hidden = count === 0;
      node.setAttribute('aria-label', count + ' notifications non lues');
    });
  }
  function normalize(value) {
    return String(value == null ? '' : value).normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLocaleLowerCase('fr');
  }
  function formatDate(value) {
    if (!value) return 'Date inconnue';
    var date = new Date(String(value).replace(' ', 'T'));
    return isNaN(date.getTime()) ? String(value) : new Intl.DateTimeFormat('fr-FR', { dateStyle: 'medium', timeStyle: 'short' }).format(date);
  }
  function renderEmpty(title, description) {
    var empty = document.createElement('div'); empty.className = 'notification-empty-state';
    empty.innerHTML = '<svg viewBox="0 0 48 48" aria-hidden="true"><path d="M36 18a12 12 0 0 0-24 0c0 14-6 14-6 18h36c0-4-6-4-6-18ZM20 42h8"/></svg>';
    var heading = document.createElement('h3'); heading.textContent = title;
    var copy = document.createElement('p'); copy.textContent = description;
    empty.append(heading, copy); list.appendChild(empty);
  }
  function visibleNotifications() {
    var query = normalize(searchInput ? searchInput.value.trim() : '');
    return (notificationData.notifications || []).filter(function (notification) {
      var isRead = !!notification.read || !!notification.read_at;
      var matchesState = !statusFilter || statusFilter.value === 'all' ||
        (statusFilter.value === 'read' && isRead) || (statusFilter.value === 'unread' && !isRead);
      var matchesText = !query || normalize((notification.title || '') + ' ' + (notification.message || '')).indexOf(query) !== -1;
      return matchesState && matchesText;
    }).sort(function (a, b) {
      var order = String(a.created_at || '').localeCompare(String(b.created_at || ''));
      return sortFilter && sortFilter.value === 'oldest' ? order : -order;
    });
  }
  function render() {
    if (!list) return;
    list.replaceChildren();
    var notifications = notificationData.notifications || [];
    var unread = Number(notificationData.unread_count || 0);
    updateCount(unread);
    window.dispatchEvent(new CustomEvent('datamining:notifications-updated'));
    var visible = visibleNotifications();
    if (summary) {
      summary.textContent = notifications.length
        ? visible.length + ' sur ' + notifications.length + ' notification(s) · ' + unread + ' non lue(s)'
        : '';
    }
    if (!notifications.length) {
      renderEmpty('Aucune notification pour le moment', 'Les messages de l’administration apparaîtront ici.');
      return;
    }
    if (!visible.length) {
      renderEmpty('Aucun résultat', 'Essayez de modifier les filtres ou la recherche.');
      return;
    }
    visible.forEach(function (notification) {
      var isRead = !!notification.read || !!notification.read_at;
      var card = document.createElement('article');
      card.className = 'client-notification' + (isRead ? ' is-read' : ' is-unread');
      var heading = document.createElement('div'); heading.className = 'client-notification-heading';
      var title = document.createElement('h3'); title.textContent = notification.title || 'Message de l’administration';
      var badge = document.createElement('span'); badge.className = 'notification-state' + (isRead ? '' : ' is-unread');
      badge.textContent = isRead ? 'Lue' : 'Non lue';
      heading.append(title, badge);
      var time = document.createElement('time'); time.className = 'client-notification-date';
      time.dateTime = String(notification.created_at || ''); time.textContent = formatDate(notification.created_at);
      var message = document.createElement('p'); message.className = 'client-notification-message'; message.textContent = notification.message || '';
      card.append(heading, time, message);
      if (!isRead) {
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
    return D.api.notifications.list().then(function (payload) {
      notificationData = payload;
      status.textContent = '';
      render();
    }).catch(function (error) {
      list.replaceChildren();
      updateCount(0);
      var message = document.createElement('p'); message.className = 'alert alert-danger';
      message.textContent = 'Impossible de charger les notifications : ' + D.api.error.message(error);
      list.appendChild(message);
    });
  };
  [searchInput, statusFilter, sortFilter].forEach(function (filter) {
    if (filter) filter.addEventListener(filter.tagName === 'INPUT' ? 'input' : 'change', render);
  });
})(window, document);
