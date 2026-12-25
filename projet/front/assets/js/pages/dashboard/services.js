/* Shared dashboard namespace; files are loaded in order by pages/dashboard.js. */
(function (window) {
  'use strict';
  var D = (window.SAEDashboard = window.SAEDashboard || {});
  D.offerNames = function () {
    var names = Object.create(null);
    D.state.offers.forEach(function (offer) {
      names[offer.id] = offer.nom || offer.name || offer.id;
    });
    return names;
  };

  D.emptyRow = function (body, colspan, message) {
    body.innerHTML = '';
    var row = D.el('tr');
    var cell = D.el('td', 'center muted', message);
    cell.colSpan = colspan;
    row.appendChild(cell);
    body.appendChild(row);
  };

  D.serviceRow = function (service, names) {
    var row = D.el('tr');
    row.appendChild(D.el('td', '', service.nom || 'Service'));
    row.appendChild(D.el('td', '', names[service.offre_id] || service.offre_id || '—'));
    var statusCell = D.el('td');
    statusCell.appendChild(D.statusBadge(service.statut));
    row.appendChild(statusCell);
    row.appendChild(D.el('td', 'num-col', D.formatDate(service.renouvellement)));
    return row;
  };

  D.renderPagination = function (totalPages) {
    var container = document.getElementById('services-pagination');
    var pagination = document.getElementById('pg');
    var range = document.getElementById('pg-range');
    if (!container || !pagination || !range) {
      return;
    }

    if (totalPages <= 1) {
      container.hidden = true;
      pagination.innerHTML = '';
      return;
    }
    container.hidden = false;
    pagination.innerHTML = '';
    range.textContent =
      'Page ' +
      D.state.page +
      ' sur ' +
      totalPages +
      ' — ' +
      D.state.services.length +
      ' service' +
      (D.state.services.length > 1 ? 's' : '');

    function arrow(label, title, target, disabled) {
      var link = D.el('a', 'arrow' + (disabled ? ' disabled' : ''), label);
      link.href = '#';
      link.title = title;
      link.setAttribute('aria-label', title);
      if (disabled) {
        link.setAttribute('aria-disabled', 'true');
      }
      link.addEventListener('click', function (event) {
        event.preventDefault();
        if (disabled) {
          return;
        }
        D.state.page = target;
        D.renderServicesPage();
      });
      return link;
    }

    pagination.appendChild(arrow('«', 'Première page', 1, D.state.page === 1));
    pagination.appendChild(arrow('‹', 'Page précédente', D.state.page - 1, D.state.page === 1));

    var start = Math.max(1, D.state.page - 1);
    var end = Math.min(totalPages, D.state.page + 1);
    for (var page = start; page <= end; page++) {
      var link = D.el('a', page === D.state.page ? 'active' : '', page);
      link.href = '#';
      if (page === D.state.page) {
        link.setAttribute('aria-current', 'page');
      }
      link.addEventListener('click', function (event) {
        event.preventDefault();
        var requested = Number(event.currentTarget.textContent);
        if (requested !== D.state.page) {
          D.state.page = requested;
          D.renderServicesPage();
        }
      });
      pagination.appendChild(link);
    }

    pagination.appendChild(
      arrow('›', 'Page suivante', D.state.page + 1, D.state.page === totalPages),
    );
    pagination.appendChild(arrow('»', 'Dernière page', totalPages, D.state.page === totalPages));
  };

  D.renderServicesPage = function () {
    var overviewBody = document.getElementById('dashboard-services-body');
    var allBody = document.getElementById('all-services-body');
    if (!overviewBody || !allBody) {
      return;
    }

    var names = D.offerNames();
    if (!D.state.services.length) {
      D.emptyRow(overviewBody, 4, 'Aucun service rattaché à votre compte.');
      D.emptyRow(allBody, 4, 'Aucun service rattaché à votre compte.');
      D.renderPagination(0);
      return;
    }

    allBody.innerHTML = '';
    D.state.services.forEach(function (service) {
      allBody.appendChild(D.serviceRow(service, names));
    });

    var totalPages = Math.ceil(D.state.services.length / D.PAGE_SIZE);
    D.state.page = Math.max(1, Math.min(D.state.page, totalPages));
    var start = (D.state.page - 1) * D.PAGE_SIZE;
    overviewBody.innerHTML = '';
    D.state.services.slice(start, start + D.PAGE_SIZE).forEach(function (service) {
      overviewBody.appendChild(D.serviceRow(service, names));
    });
    D.renderPagination(totalPages);
  };

  D.renderInvoices = function () {
    var body = document.getElementById('invoices-body');
    if (!body) {
      return;
    }
    if (!D.state.invoices.length) {
      D.emptyRow(body, 6, 'Aucune facture disponible.');
      return;
    }

    body.innerHTML = '';
    D.state.invoices.forEach(function (invoice) {
      var row = D.el('tr');
      row.appendChild(D.el('td', '', invoice.numero || '—'));
      row.appendChild(D.el('td', 'num-col', D.formatDate(invoice.date_emission)));
      row.appendChild(D.el('td', 'num-col', D.formatDate(invoice.echeance)));
      row.appendChild(D.el('td', 'num-col', D.formatMoney(invoice.montant_ttc)));
      var statusCell = D.el('td');
      statusCell.appendChild(D.statusBadge(invoice.statut));
      row.appendChild(statusCell);
      var actionCell = D.el('td', 'center');
      if (invoice.id) {
        var actions = D.el('div', 'invoice-actions');
        var pdf = D.el('a', 'btn btn-ghost btn-sm', 'PDF');
        pdf.href = D.api.invoices.pdfUrl(invoice.id);
        pdf.target = '_blank';
        pdf.rel = 'noopener';
        actions.appendChild(pdf);
        var send = D.el('button', 'btn btn-secondary btn-sm', 'Envoyer par courriel');
        send.type = 'button';
        send.addEventListener('click', function () {
          send.disabled = true;
          D.api.invoices.send(invoice.id).then(function (result) {
            D.setText('invoice-action-status', 'Notification enregistrée pour ' + result.notification.recipient + '.');
          }).catch(function (error) {
            D.setText('invoice-action-status', D.api.error.message(error, 'Envoi de la facture impossible.'));
          }).finally(function () { send.disabled = false; });
        });
        actions.appendChild(send);
        actionCell.appendChild(actions);
      } else {
        actionCell.textContent = '—';
      }
      row.appendChild(actionCell);
      body.appendChild(row);
    });
  };
})(window);
