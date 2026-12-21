/* Invoices API endpoints */
(function (window) {
  'use strict';
  var API = window.API;
  API.invoices = {
    list: function () {
      return API.request('GET', '/invoices').then(function (payload) {
        return API.validate.array(payload, 'invoices');
      });
    },
    get: function (id) {
      return API.request('GET', '/invoices/' + encodeURIComponent(id)).then(function (payload) {
        return API.validate.object(payload, 'invoice');
      });
    },
    pdfUrl: function (id) {
      return API.base + '/invoices/' + encodeURIComponent(id) + '/pdf';
    },
  };
})(window);
