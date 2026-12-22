/* Shared home page namespace. Modules are loaded by home.js. */
(function (window) {
  'use strict';
  var H = (window.SAEHome = window.SAEHome || {});
  H.loadOffers = function () {
    H.resetStats();

    H.api.offers
      .list()
      .then(function (offers) {
        H.updateStats(offers);
        H.updateOfferPrices(offers);
        H.updateTariffTable(offers);

        var selected = H.HOME_OFFER_IDS.map(function (id) {
          return offers.find(function (offer) {
            return offer.id === id;
          });
        }).filter(Boolean);
        H.render(selected.map(H.normalizeOffer));
      })
      .catch(function (error) {
        H.api.error.report(error);
        H.updateOfferPrices([]);
        H.showError(H.grid, 'Impossible de charger les offres depuis l’API.');
        H.showTableMessage('Impossible de charger le tableau comparatif depuis l’API.');
        H.setStatsStatus('Statistiques indisponibles : l’API n’a pas pu être chargée.', true);
      });
  };
})(window);
