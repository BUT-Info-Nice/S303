/* In-app client notification endpoints. */
(function (window) {
  'use strict';
  var API = window.API;
  API.notifications = {
    list: function () {
      return API.request('GET', '/notifications').then(function (payload) {
        API.validate.array(payload, 'notifications');
        return payload;
      });
    },
    markRead: function (id) {
      return API.request('POST', '/notifications/' + encodeURIComponent(id) + '/read', {});
    },
  };
})(window);
