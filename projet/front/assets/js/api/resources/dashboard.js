/* Dashboard API endpoints */
(function (window) {
  'use strict';
  var API = window.API;
  API.dashboard = {
    get: function () {
      return API.request('GET', '/dashboard').then(API.validate.dashboard);
    },
  };
})(window);
