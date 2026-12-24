/* Cart API endpoints */
(function (window) {
  'use strict';
  var API = window.API;
  function changed(cart) {
    window.dispatchEvent(new CustomEvent('datamining:cart-updated'));
    return cart;
  }
  API.cart = {
    get: function () {
      return API.request('GET', '/cart').then(API.validate.cart);
    },
    add: function (offerId, options) {
      return API.request('POST', '/cart', { offreId: offerId, options: options || {} }).then(
        API.validate.cart,
      ).then(changed);
    },
    remove: function (itemId) {
      return API.request('DELETE', '/cart/' + encodeURIComponent(itemId)).then(API.validate.cart).then(changed);
    },
    clear: function () {
      return API.request('DELETE', '/cart').then(API.validate.cart).then(changed);
    },
  };
})(window);
