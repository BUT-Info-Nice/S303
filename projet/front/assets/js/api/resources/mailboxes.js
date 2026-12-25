/* Client mailbox listing and password-reset API. */
(function (window) {
  'use strict';
  var API = window.API;
  API.mailboxes = {
    list: function () {
      return API.request('GET', '/mailboxes').then(function (payload) {
        return API.validate.array(payload, 'mailboxes');
      });
    },
    resetPassword: function (serviceId, mailboxIndex) {
      return API.request(
        'POST',
        '/mailboxes/' + encodeURIComponent(serviceId) + '/' + encodeURIComponent(mailboxIndex) + '/reset-password',
      );
    },
  };
})(window);
