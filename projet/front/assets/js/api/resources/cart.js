/* Cart API endpoints */
(function (window) {
  'use strict';
  var API = window.API;
  API.cart = {
    get: function () {
      return API.request('GET', '/cart').then(API.validate.cart);
    },
    add: function (offerId, options) {
      return API.request('POST', '/cart', { offerId: offerId, options: options || {} }).then(
        API.validate.cart,
      );
    },
    remove: function (itemId) {
      return API.request('DELETE', '/cart/' + encodeURIComponent(itemId)).then(API.validate.cart);
    },
    clear: function () {
      return API.request('DELETE', '/cart').then(API.validate.cart);
    },
  };
})(window);
