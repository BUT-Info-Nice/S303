/* Dashboard page entry point. Feature modules are loaded before this script. */
(function (window) {
  'use strict';
  var D = (window.SAEDashboard = window.SAEDashboard || {});
  D.api = window.API;
  D.PAGE_SIZE = 5;
  D.state = { client: null, stats: {}, services: [], invoices: [], offers: [], page: 1 };

  function start() {
    D.initNavigation();
    D.initLogout();
    D.loadDashboard();
    if (D.loadMailboxes) D.loadMailboxes();
    if (D.loadBackups) D.loadBackups();
  }
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', start);
  } else {
    start();
  }
})(window);
