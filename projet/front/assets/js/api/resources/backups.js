/* Client backup-space listing (read-only SFTP access). */
(function (window) {
  'use strict';
  var API = window.API;
  API.backups = {
    list: function () {
      return API.request('GET', '/backups').then(function (payload) {
        if (!payload || !Array.isArray(payload.spaces)) {
          throw new API.Error('Réponse API invalide.', 200, payload || null);
        }
        return payload;
      });
    },
  };
})(window);
