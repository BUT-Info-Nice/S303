/* Search API endpoints */
(function (window) {
  'use strict';
  var API = window.API;
  API.search = {
    list: function (query) {
      return API.request('GET', '/search?q=' + encodeURIComponent(query || '')).then(
        function (payload) {
          return API.validate.array(payload, 'results');
        },
      );
    },
  };
})(window);
