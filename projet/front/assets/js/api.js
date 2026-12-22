/* =====================================================================
   api.js — Client API centralisé du front-end
   Gère fetch, le CSRF, les erreurs et la validation des réponses.
   Les méthodes métier renvoient directement des données normalisées.
   ===================================================================== */
(function (global) {
  'use strict';

  var API_BASE = ((global.DATAMINING_CONFIG && global.DATAMINING_CONFIG.apiBase) || '/api').replace(
    /\/+$/,
    '',
  );
  var csrfToken = null;

  function ApiError(message, status, data) {
    Error.call(this, message);
    this.name = 'ApiError';
    this.message = message;
    this.status = typeof status === 'number' ? status : 0;
    this.data = data || null;
    if (Error.captureStackTrace) {
      Error.captureStackTrace(this, ApiError);
    }
  }
  ApiError.prototype = Object.create(Error.prototype);
  ApiError.prototype.constructor = ApiError;

  function unavailable() {
    return new ApiError('Impossible de contacter l’API.', 0);
  }

  function invalidResponse(data) {
    return new ApiError('Réponse API invalide.', 200, data || null);
  }

  function parseResponse(response) {
    if (
      response.status === 401 &&
      global.DATAMINING &&
      typeof global.DATAMINING.onUnauthorized === 'function'
    ) {
      global.DATAMINING.onUnauthorized();
    }

    return response.text().then(function (text) {
      var json = null;
      if (text) {
        try {
          json = JSON.parse(text);
        } catch (error) {
          json = null;
        }
      }

      if (!response.ok) {
        throw new ApiError(
          json && json.error ? json.error : 'Erreur ' + response.status,
          response.status,
          json || { raw: text },
        );
      }
      if (text && !json) {
        throw invalidResponse({ raw: text });
      }
      return json;
    });
  }

  function fetchCsrf() {
    if (csrfToken) {
      return Promise.resolve(csrfToken);
    }
    if (typeof fetch !== 'function') {
      return Promise.reject(unavailable());
    }

    return fetch(API_BASE + '/csrf', {
      credentials: 'same-origin',
      headers: { Accept: 'application/json' },
    })
      .then(parseResponse)
      .then(function (data) {
        csrfToken = data && data.csrfToken ? data.csrfToken : null;
        if (!csrfToken) {
          throw new ApiError('Jeton CSRF indisponible.', 0);
        }
        return csrfToken;
      })
      .catch(function (error) {
        if (error instanceof ApiError) {
          throw error;
        }
        throw unavailable();
      });
  }

  function request(method, path, data) {
    method = String(method || 'GET').toUpperCase();
    path = String(path || '');
    if (path.charAt(0) !== '/') {
      path = '/' + path;
    }

    var mutating = ['POST', 'PUT', 'PATCH', 'DELETE'].indexOf(method) !== -1;
    var options = {
      method: method,
      headers: { Accept: 'application/json' },
      credentials: 'same-origin',
    };
    if (data !== undefined) {
      options.headers['Content-Type'] = 'application/json';
      options.body = JSON.stringify(data);
    }

    function send() {
      if (typeof fetch !== 'function') {
        return Promise.reject(unavailable());
      }
      return fetch(API_BASE + path, options)
        .then(parseResponse)
        .catch(function (error) {
          if (error instanceof ApiError) {
            throw error;
          }
          throw unavailable();
        });
    }

    if (!mutating) {
      return send();
    }
    return fetchCsrf().then(function (token) {
      options.headers['X-CSRF-Token'] = token;
      return send();
    });
  }

  function errorMessage(error, fallback) {
    fallback = fallback || 'l’API est indisponible.';
    if (!error) {
      return fallback;
    }
    if (error.status === 0) {
      return 'l’API est indisponible.';
    }
    return error.message || fallback;
  }

  function reportError(error) {
    if (global.console && typeof global.console.error === 'function') {
      global.console.error(error);
    }
  }

  global.API = {
    base: API_BASE,
    Error: ApiError,
    request: request,
    resetCsrf: function () {
      csrfToken = null;
    },
    get: function (path) {
      return request('GET', path);
    },
    post: function (path, data) {
      return request('POST', path, data);
    },
    put: function (path, data) {
      return request('PUT', path, data);
    },
    patch: function (path, data) {
      return request('PATCH', path, data);
    },
    delete: function (path) {
      return request('DELETE', path);
    },
    error: {
      message: errorMessage,
      report: reportError,
      isUnauthorized: function (error) {
        return !!error && error.status === 401;
      },
      isUnavailable: function (error) {
        return !!error && error.status === 0;
      },
    },
  };
})(window);
