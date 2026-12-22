/* Shared dashboard namespace; files are loaded in order by pages/dashboard.js. */
(function (window) {
  'use strict';
  var D = (window.SAEDashboard = window.SAEDashboard || {});
  D.renderDashboard = function (data) {
    D.state.services = data.services;
    D.state.invoices = data.invoices;
    D.state.page = 1;
    D.renderClient(data.client);
    D.renderStats(data.stats);
    D.renderServicesPage();
    D.renderInvoices();
  };

  D.showDataUnavailable = function () {
    D.setText('client-name', 'Indisponible');
    D.setText('client-email', '—');
    D.setText('client-initials', '—');
    D.setText('storage-usage', '—');
    D.setText('mail-usage', '—');
    D.setText('unpaid-count', '—');
    D.setText('storage-note', 'Indisponible');
    D.setText('mail-note', 'Indisponible');
    D.setText('unpaid-note', 'Indisponible');
    var warning = document.getElementById('unpaid-warning');
    if (warning) {
      warning.hidden = true;
    }
    D.emptyRow(
      document.getElementById('dashboard-services-body'),
      4,
      'Services indisponibles : l’API n’a pas pu être chargée.',
    );
    D.emptyRow(
      document.getElementById('all-services-body'),
      4,
      'Services indisponibles : l’API n’a pas pu être chargée.',
    );
    D.emptyRow(
      document.getElementById('invoices-body'),
      6,
      'Factures indisponibles : l’API n’a pas pu être chargée.',
    );
    D.renderPagination(0);
  };
})(window);
