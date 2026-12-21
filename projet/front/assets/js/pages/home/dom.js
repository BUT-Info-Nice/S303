/* Shared home page namespace. Modules are loaded by home.js. */
(function (window) {
  'use strict';
  var H = (window.SAEHome = window.SAEHome || {});
  H.el = function (tag, className, text) {
    var node = document.createElement(tag);
    if (className) {
      node.className = className;
    }
    if (text !== undefined) {
      node.textContent = text;
    }
    return node;
  };

  H.formatNumber = function (value) {
    if (value === null || value === undefined || value === '') {
      return '—';
    }
    var number = Number(value);
    return Number.isFinite(number)
      ? number.toLocaleString('fr-FR', { maximumFractionDigits: 2 })
      : '—';
  };

  H.periodLabel = function (offer) {
    if (offer.periode === 'annuel') {
      return '€ HT/an';
    }
    if (offer.periode === 'mensuel') {
      return '€ HT/mois';
    }
    return '€ HT';
  };

  H.setText = function (id, value) {
    var node = document.getElementById(id);
    if (node) {
      node.textContent = value;
    }
  };

  H.setStatsStatus = function (message, isError) {
    if (!H.statsStatus) {
      return;
    }
    H.statsStatus.textContent = message || '';
    H.statsStatus.className = isError ? 'alert alert-danger mt-3' : 'muted mt-3';
    H.statsStatus.hidden = !message;
  };

  H.resetStats = function () {
    H.setText('stat-space-count', '—');
    H.setText('stat-space-range', '—');
    H.setText('stat-server-count', '—');
    H.setText('stat-server-names', '—');
    H.setStatsStatus('Chargement des statistiques…', false);
  };

  H.showError = function (target, message) {
    if (!target) {
      return;
    }
    target.innerHTML = '';
    target.appendChild(H.el('div', 'alert alert-danger', message));
    var alert = target.firstChild;
    alert.setAttribute('role', 'alert');
  };

  H.showTableMessage = function (message) {
    var body = document.getElementById('tariff-body');
    if (!body) {
      return;
    }
    body.innerHTML = '';
    var row = H.el('tr');
    var cell = H.el('td', 'center muted', message);
    cell.colSpan = 6;
    row.appendChild(cell);
    body.appendChild(row);
  };
})(window);
