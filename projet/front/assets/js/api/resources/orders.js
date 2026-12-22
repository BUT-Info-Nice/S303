/* Orders API endpoints */
(function (window) {
  'use strict';
  var API = window.API;
  API.orders = {
    quote: function () {
      return API.request('POST', '/orders/quote').then(function (payload) {
        var quote = API.validate.object(payload, 'quote');
        if (!Array.isArray(quote.items)) {
          throw new API.Error('Réponse de devis invalide.', 200, payload);
        }
        return quote;
      });
    },
    create: function (invoiceType) {
      return API.request('POST', '/orders', { invoice_type: invoiceType || 'ponctuelle' }).then(function (payload) {
        API.validate.object(payload, 'order');
        return payload;
      });
    },
    list: function () {
      return API.request('GET', '/orders').then(function (payload) {
        return API.validate.array(payload, 'orders');
      });
    },
    get: function (id) {
      return API.request('GET', '/orders/' + encodeURIComponent(id)).then(function (payload) {
        return API.validate.object(payload, 'order');
      });
    },
  };
})(window);
