/* Services API endpoints */
(function (window) {
  'use strict';
  var API = window.API;
  API.services = {
    list: function () {
      return API.request('GET', '/services').then(function (payload) {
        return {
          services: API.validate.array(payload, 'services'),
          domains: API.validate.array(payload, 'domains'),
        };
      });
    },
    domains: function () {
      return API.request('GET', '/services/domains').then(function (payload) {
        return API.validate.array(payload, 'domains');
      });
    },
    checkDomain: function (name) {
      if (typeof name !== 'string' || !name.trim()) {
        return Promise.reject(new API.Error('Nom de domaine invalide.', 400));
      }
      return API.request(
        'GET',
        '/services/domains/check?name=' + encodeURIComponent(name.trim()),
      ).then(API.validate.domain);
    },
  };
})(window);
