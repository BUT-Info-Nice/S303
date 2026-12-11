/* =====================================================================
   api.js — Client API centralisé du front-end
   Gère fetch, le CSRF, les erreurs et la validation des réponses.
   Les méthodes métier renvoient directement des données normalisées.
   ===================================================================== */
(function(global){
  'use strict';

  var API_BASE = ((global.DATAMINING_CONFIG && global.DATAMINING_CONFIG.apiBase) || '/api')
    .replace(/\/+$/, '');
  var csrfToken = null;

  function ApiError(message, status, data){
    Error.call(this, message);
    this.name = 'ApiError';
    this.message = message;
    this.status = typeof status === 'number' ? status : 0;
    this.data = data || null;
    if(Error.captureStackTrace){ Error.captureStackTrace(this, ApiError); }
  }
  ApiError.prototype = Object.create(Error.prototype);
  ApiError.prototype.constructor = ApiError;

  function unavailable(){
    return new ApiError('Impossible de contacter l’API.', 0);
  }

  function invalidResponse(data){
    return new ApiError('Réponse API invalide.', 200, data || null);
  }

  function parseResponse(response){
    if(response.status === 401 && global.DATAMINING && typeof global.DATAMINING.onUnauthorized === 'function'){
      global.DATAMINING.onUnauthorized();
    }

    return response.text().then(function(text){
      var json = null;
      if(text){
        try{ json = JSON.parse(text); }
        catch(error){ json = null; }
      }

      if(!response.ok){
        throw new ApiError(
          json && json.error ? json.error : 'Erreur ' + response.status,
          response.status,
          json || { raw: text }
        );
      }
      if(text && !json){ throw invalidResponse({ raw: text }); }
      return json;
    });
  }

  function fetchCsrf(){
    if(csrfToken){ return Promise.resolve(csrfToken); }
    if(typeof fetch !== 'function'){ return Promise.reject(unavailable()); }

    return fetch(API_BASE + '/csrf', {
      credentials: 'same-origin',
      headers: { 'Accept': 'application/json' }
    }).then(parseResponse).then(function(data){
      csrfToken = data && data.csrfToken ? data.csrfToken : null;
      if(!csrfToken){ throw new ApiError('Jeton CSRF indisponible.', 0); }
      return csrfToken;
    }).catch(function(error){
      if(error instanceof ApiError){ throw error; }
      throw unavailable();
    });
  }

  function request(method, path, data){
    method = String(method || 'GET').toUpperCase();
    path = String(path || '');
    if(path.charAt(0) !== '/'){ path = '/' + path; }

    var mutating = ['POST', 'PUT', 'PATCH', 'DELETE'].indexOf(method) !== -1;
    var options = {
      method: method,
      headers: { 'Accept': 'application/json' },
      credentials: 'same-origin'
    };
    if(data !== undefined){
      options.headers['Content-Type'] = 'application/json';
      options.body = JSON.stringify(data);
    }

    function send(){
      if(typeof fetch !== 'function'){ return Promise.reject(unavailable()); }
      return fetch(API_BASE + path, options).then(parseResponse).catch(function(error){
        if(error instanceof ApiError){ throw error; }
        throw unavailable();
      });
    }

    if(!mutating){ return send(); }
    return fetchCsrf().then(function(token){
      options.headers['X-CSRF-Token'] = token;
      return send();
    });
  }

  function expectArray(payload, key){
    if(!payload || !Array.isArray(payload[key])){ throw invalidResponse(payload); }
    return payload[key];
  }

  function expectObject(payload, key){
    if(!payload || !payload[key] || typeof payload[key] !== 'object' || Array.isArray(payload[key])){
      throw invalidResponse(payload);
    }
    return payload[key];
  }

  function expectCart(payload){
    if(!payload
      || !Object.prototype.hasOwnProperty.call(payload, 'cart')
      || !payload.cart
      || typeof payload.cart !== 'object'){
      throw invalidResponse(payload);
    }
    return payload.cart;
  }

  function expectDashboard(payload){
    if(!payload
      || !payload.client || typeof payload.client !== 'object' || Array.isArray(payload.client)
      || !Array.isArray(payload.services)
      || !Array.isArray(payload.invoices)
      || !payload.stats || typeof payload.stats !== 'object' || Array.isArray(payload.stats)){
      throw invalidResponse(payload);
    }
    return payload;
  }

  function expectDomain(payload){
    if(!payload || typeof payload.available !== 'boolean'){ throw invalidResponse(payload); }
    return payload;
  }

  function listOffers(){
    return request('GET', '/offers').then(function(payload){
      return expectArray(payload, 'offers');
    });
  }

  function getOffer(id){
    return request('GET', '/offers/' + encodeURIComponent(id)).then(function(payload){
      return expectObject(payload, 'offer');
    });
  }

  function errorMessage(error, fallback){
    fallback = fallback || 'l’API est indisponible.';
    if(!error){ return fallback; }
    if(error.status === 0){ return 'l’API est indisponible.'; }
    return error.message || fallback;
  }

  function reportError(error){
    if(global.console && typeof global.console.error === 'function'){
      global.console.error(error);
    }
  }

  global.API = {
    base: API_BASE,

    /* Accès générique pour une future route non encore encapsulée. */
    request: request,
    get: function(path){ return request('GET', path); },
    post: function(path, data){ return request('POST', path, data); },
    put: function(path, data){ return request('PUT', path, data); },
    patch: function(path, data){ return request('PATCH', path, data); },
    delete: function(path){ return request('DELETE', path); },

    /* Utilitaires d'erreur partagés par toutes les pages. */
    error: {
      message: errorMessage,
      report: reportError,
      isUnauthorized: function(error){ return !!error && error.status === 401; },
      isUnavailable: function(error){ return !!error && error.status === 0; }
    },

    auth: {
      login: function(email, password){
        return request('POST', '/auth/login', { email: email, password: password })
          .then(function(payload){
            var client = expectObject(payload, 'client');
            csrfToken = null;
            return client;
          });
      },
      me: function(){
        return request('GET', '/auth/me').then(function(payload){
          return expectObject(payload, 'client');
        });
      },
      logout: function(){
        return request('POST', '/auth/logout').then(function(payload){
          csrfToken = null;
          return payload;
        });
      }
    },

    offers: {
      list: listOffers,
      get: getOffer,
      find: function(id){
        return listOffers().then(function(offers){
          return offers.find(function(offer){ return offer.id === id; }) || null;
        });
      },
      byType: function(type){
        return listOffers().then(function(offers){
          return offers.filter(function(offer){ return offer.type === type; });
        });
      }
    },

    services: {
      list: function(){
        return request('GET', '/services').then(function(payload){
          return {
            services: expectArray(payload, 'services'),
            domains: expectArray(payload, 'domains')
          };
        });
      },
      domains: function(){
        return request('GET', '/services/domains').then(function(payload){
          return expectArray(payload, 'domains');
        });
      },
      checkDomain: function(name){
        if(typeof name !== 'string' || !name.trim()){
          return Promise.reject(new ApiError('Nom de domaine invalide.', 400));
        }
        return request('GET', '/services/domains/check?name=' + encodeURIComponent(name.trim()))
          .then(expectDomain);
      }
    },

    cart: {
      get: function(){
        return request('GET', '/cart').then(expectCart);
      },
      add: function(offerId, options){
        return request('POST', '/cart', { offerId: offerId, options: options || {} }).then(expectCart);
      },
      remove: function(itemId){
        return request('DELETE', '/cart/' + encodeURIComponent(itemId)).then(expectCart);
      },
      clear: function(){
        return request('DELETE', '/cart').then(expectCart);
      }
    },

    orders: {
      create: function(){
        return request('POST', '/orders').then(function(payload){
          expectObject(payload, 'order');
          return payload;
        });
      },
      list: function(){
        return request('GET', '/orders').then(function(payload){
          return expectArray(payload, 'orders');
        });
      },
      get: function(id){
        return request('GET', '/orders/' + encodeURIComponent(id)).then(function(payload){
          return expectObject(payload, 'order');
        });
      }
    },

    dashboard: {
      get: function(){
        return request('GET', '/dashboard').then(expectDashboard);
      }
    },

    invoices: {
      list: function(){
        return request('GET', '/invoices').then(function(payload){
          return expectArray(payload, 'invoices');
        });
      },
      get: function(id){
        return request('GET', '/invoices/' + encodeURIComponent(id)).then(function(payload){
          return expectObject(payload, 'invoice');
        });
      },
      pdfUrl: function(id){
        return API_BASE + '/invoices/' + encodeURIComponent(id) + '/pdf';
      }
    },

    search: {
      list: function(query){
        return request('GET', '/search?q=' + encodeURIComponent(query || '')).then(function(payload){
          return expectArray(payload, 'results');
        });
      }
    }
  };
})(window);
