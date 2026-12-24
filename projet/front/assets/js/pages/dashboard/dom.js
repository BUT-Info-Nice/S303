/* Shared dashboard namespace; files are loaded in order by pages/dashboard.js. */
(function (window) {
  'use strict';
  var D = (window.SAEDashboard = window.SAEDashboard || {});
  D.el = function (tag, className, text) {
    var node = document.createElement(tag);
    if (className) {
      node.className = className;
    }
    if (text !== undefined) {
      node.textContent = text;
    }
    return node;
  };

  D.setText = function (id, value) {
    var node = document.getElementById(id);
    if (node) {
      if (node.matches('input, textarea, select')) {
        node.value = value == null ? '' : String(value);
      } else {
        node.textContent = value;
      }
    }
  };

  D.numberOrNull = function (value) {
    if (value === null || value === undefined || value === '') {
      return null;
    }
    var number = Number(value);
    return Number.isFinite(number) ? number : null;
  };

  D.formatNumber = function (value) {
    var number = D.numberOrNull(value);
    return number === null ? '—' : number.toLocaleString('fr-FR', { maximumFractionDigits: 2 });
  };

  D.formatMoney = function (value) {
    var number = D.numberOrNull(value);
    return number === null
      ? '—'
      : number.toLocaleString('fr-FR', { style: 'currency', currency: 'EUR' });
  };

  D.formatDate = function (value) {
    if (!value) {
      return '—';
    }
    var match = String(value).match(/^(\d{4})-(\d{2})-(\d{2})/);
    if (!match) {
      return '—';
    }
    var date = new Date(Number(match[1]), Number(match[2]) - 1, Number(match[3]));
    if (Number.isNaN(date.getTime())) {
      return '—';
    }
    return date.toLocaleDateString('fr-FR');
  };

  D.initials = function (name) {
    var parts = String(name || '')
      .trim()
      .split(/\s+/)
      .filter(Boolean);
    if (!parts.length) {
      return '—';
    }
    return parts
      .slice(0, 2)
      .map(function (part) {
        return part.charAt(0).toUpperCase();
      })
      .join('');
  };

  D.statusBadge = function (status) {
    var labels = {
      actif: ['Actif', 'success'],
      suspendu: ['Suspendu', 'danger'],
      en_attente: ['En attente', 'warning'],
      payee: ['Payée', 'success'],
      impayee: ['Impayée', 'danger'],
    };
    var entry = labels[status] || [status ? String(status) : 'Inconnu', 'info'];
    var badge = D.el('span', 'badge badge-' + entry[1]);
    badge.appendChild(D.el('span', 'dot'));
    badge.appendChild(document.createTextNode(entry[0]));
    return badge;
  };

  D.showAlert = function (message, type) {
    var alert = document.getElementById('dashboard-alert');
    if (!alert) {
      return;
    }
    alert.textContent = message;
    alert.className = 'alert ' + (type || 'danger');
    alert.hidden = false;
  };

  D.hideAlert = function () {
    var alert = document.getElementById('dashboard-alert');
    if (alert) {
      alert.hidden = true;
      alert.textContent = '';
    }
  };

  D.renderClient = function (client) {
    D.state.client = client || {};
    D.setText('client-name', D.state.client.nom || 'Compte client');
    D.setText('client-email', D.state.client.email || '—');
    D.setText('client-initials', D.initials(D.state.client.nom));
    D.setText('set-name', D.state.client.nom || '—');
    D.setText('set-email', D.state.client.email || '—');
    D.setText('set-phone', D.state.client.telephone || '—');
    D.setText('set-address', D.state.client.adresse || '—');
  };

  D.renderQuota = function (usedValue, totalValue, unit, valueId, noteId) {
    var used = D.numberOrNull(usedValue);
    var total = D.numberOrNull(totalValue);
    var valueNode = document.getElementById(valueId);
    var noteNode = document.getElementById(noteId);
    if (!valueNode || !noteNode) {
      return;
    }

    var displayUsed = used;
    var displayTotal = total;
    var displayUnit = unit;
    var useGigabytes = unit === 'Mo' && ((used !== null && used > 1000) || (total !== null && total > 1000));
    if (useGigabytes) {
      displayUsed = used === null ? null : used / 1000;
      displayTotal = total === null ? null : total / 1000;
      displayUnit = 'Go';
    }
    var formatQuota = useGigabytes
      ? function (value) {
          return value === null ? 'Non disponible' : new Intl.NumberFormat('fr-FR', {
            minimumFractionDigits: 2,
            maximumFractionDigits: 2,
          }).format(value);
        }
      : function (value) {
          return value === null ? 'Non disponible' : D.formatNumber(value);
        };

    valueNode.textContent = formatQuota(displayUsed) + ' / ' + formatQuota(displayTotal) + ' ' + displayUnit;
    noteNode.innerHTML = '';

    if (total === null) {
      noteNode.appendChild(D.el('span', 'muted', 'Allocation non communiquée par l’API.'));
      return;
    }
    if (total === 0) {
      noteNode.appendChild(D.el('span', 'muted', 'Aucune allocation.'));
      return;
    }
    if (used === null) {
      noteNode.appendChild(D.el('span', 'muted', 'Consommation non communiquée par l’API.'));
      return;
    }

    var percent = Math.max(0, Math.min(100, (used / total) * 100));
    var progress = D.el('div', 'progress' + (percent >= 75 ? ' warn' : ''));
    progress.setAttribute('role', 'progressbar');
    progress.setAttribute('aria-label', 'Espace utilisé');
    progress.setAttribute('aria-valuemin', '0');
    progress.setAttribute('aria-valuemax', '100');
    progress.setAttribute('aria-valuenow', String(Math.round(percent)));
    var bar = D.el('div', 'bar');
    // CSS numeric values require a dot decimal separator; locale formatting yields invalid values such as "65,9%".
    bar.style.width = percent.toFixed(1) + '%';
    progress.appendChild(bar);
    noteNode.appendChild(progress);
    noteNode.appendChild(document.createTextNode(Math.round(percent) + ' % utilisés'));
  };

  D.renderStats = function (stats) {
    D.state.stats = stats || {};
    D.renderQuota(
      D.state.stats.espace_utilise,
      D.state.stats.espace_total,
      'Mo',
      'storage-usage',
      'storage-note',
    );
    D.renderQuota(
      D.state.stats.courriels_utilises,
      D.state.stats.courriels_total,
      '',
      'mail-usage',
      'mail-note',
    );

    var unpaid = D.numberOrNull(D.state.stats.factures_impayees);
    D.setText('unpaid-count', unpaid === null ? '—' : unpaid);
    D.setText(
      'unpaid-note',
      unpaid === null ? 'Donnée indisponible.' : unpaid > 0 ? 'À régler' : 'Aucune facture impayée',
    );

    var warning = document.getElementById('unpaid-warning');
    if (warning) {
      warning.hidden = !(unpaid !== null && unpaid > 0);
      D.setText(
        'unpaid-warning-text',
        unpaid > 0
          ? unpaid +
              ' facture' +
              (unpaid > 1 ? 's' : '') +
              ' impayée' +
              (unpaid > 1 ? 's' : '') +
              '. Consultez l’onglet Factures pour télécharger les documents.'
          : '',
      );
    }
  };
})(window);
