/* Auth API endpoints */
(function (window) {
  'use strict';
  var API = window.API;
  API.auth = {
    register: function (details) {
      return API.request('POST', '/auth/register', details).then(function (payload) {
        var client = API.validate.object(payload, 'client');
        API.resetCsrf();
        return client;
      });
    },
    login: function (email, password) {
      return API.request('POST', '/auth/login', { email: email, password: password }).then(
        function (payload) {
          var client = API.validate.object(payload, 'client');
          API.resetCsrf();
          return client;
        },
      );
    },
    me: function () {
      return API.request('GET', '/auth/me').then(function (payload) {
        return API.validate.object(payload, 'client');
      });
    },
    logout: function () {
      return API.request('POST', '/auth/logout').then(function (payload) {
        API.resetCsrf();
        return payload;
      });
    },
  };
})(window);
