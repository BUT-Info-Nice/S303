/* Shared dashboard namespace; files are loaded in order by pages/dashboard.js. */
(function (window) {
  'use strict';
  var D = (window.SAEDashboard = window.SAEDashboard || {});
  D.loadOffers = function () {
    return D.api.offers
      .list()
      .then(function (offers) {
        D.state.offers = offers;
        D.renderServicesPage();
      })
      .catch(function (error) {
        D.api.error.report(error);
        D.showAlert(
          'Les libellés du catalogue sont indisponibles ; les identifiants d’offres restent affichés.',
          'warning',
        );
      });
  };

  D.loadDashboard = function () {
    D.hideAlert();
    window.DATAMINING.onUnauthorized = function () {
      window.location.replace('/espace-client?session=expired');
    };

    D.api.dashboard
      .get()
      .then(function (data) {
        D.renderDashboard(data);
        D.loadNotifications();
        return D.loadOffers();
      })
      .catch(function (error) {
        if (D.api.error.isUnauthorized(error)) {
          window.location.replace('/espace-client?session=expired');
          return;
        }
        D.api.error.report(error);
        D.showAlert('Impossible de charger votre espace client depuis l’API.');
        D.showDataUnavailable();
      });
  };

  D.activateTab = function (name) {
    var button = document.querySelector('[data-tab="' + name + '"]');
    if (button) {
      button.click();
    }
    document.querySelectorAll('[data-sidebar-tab]').forEach(function (link) {
      link.classList.toggle('active', link.getAttribute('data-sidebar-tab') === name);
    });
  };

  D.initNavigation = function () {
    document.querySelectorAll('[data-sidebar-tab]').forEach(function (link) {
      link.addEventListener('click', function (event) {
        event.preventDefault();
        D.activateTab(link.getAttribute('data-sidebar-tab'));
      });
    });
    document.querySelectorAll('[data-tab]').forEach(function (button) {
      button.addEventListener('click', function () {
        document.querySelectorAll('[data-sidebar-tab]').forEach(function (link) {
          link.classList.toggle(
            'active',
            link.getAttribute('data-sidebar-tab') === button.getAttribute('data-tab'),
          );
        });
      });
    });

    var initialTab = window.location.hash.replace('#', '');
    if (['overview', 'services', 'invoices', 'notifications', 'settings'].indexOf(initialTab) !== -1) {
      D.activateTab(initialTab);
    }
  };

  D.initLogout = function () {
    var link = document.getElementById('logout-link');
    if (!link) {
      return;
    }
    link.addEventListener('click', function (event) {
      event.preventDefault();
      link.setAttribute('aria-disabled', 'true');
      D.api.auth
        .logout()
        .then(function () {
          window.location.replace('/espace-client');
        })
        .catch(function (error) {
          link.removeAttribute('aria-disabled');
          if (D.api.error.isUnauthorized(error)) {
            window.location.replace('/espace-client?session=expired');
            return;
          }
          D.showAlert('Déconnexion impossible : ' + D.api.error.message(error));
        });
    });
  };
})(window);
