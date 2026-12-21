/* Offers API endpoints */
(function (window) {
  'use strict';
  var API = window.API;
  API.offers = {
    list: function () {
      return API.request('GET', '/offers').then(function (payload) {
        return API.validate.array(payload, 'offers');
      });
    },
    get: function (id) {
      return API.request('GET', '/offers/' + encodeURIComponent(id)).then(function (payload) {
        return API.validate.object(payload, 'offer');
      });
    },
    find: function (id) {
      return API.offers.list().then(function (offers) {
        return (
          offers.find(function (offer) {
            return offer.id === id;
          }) || null
        );
      });
    },
    byType: function (type) {
      return API.offers.list().then(function (offers) {
        return offers.filter(function (offer) {
          return offer.type === type;
        });
      });
    },
  };
})(window);
