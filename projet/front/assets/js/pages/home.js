/* Home page entry point. */
(function (window) {
  'use strict';
  var H = (window.SAEHome = window.SAEHome || {});
  H.api = window.API;
  H.grid = document.getElementById('offers-grid');
  H.statsStatus = document.getElementById('home-stats-status');
  H.HOME_OFFER_IDS = ['hw-s', 'hw-xxl', 'sd-x'];
  function start() {
    H.loadOffers();
  }
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', start);
  } else {
    start();
  }
})(window);
