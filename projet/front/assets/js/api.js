/* =====================================================================
   api.js — Client API pour le back-end PHP MVC
   Communique avec /api/* du back-end. Utilise fetch.
   ===================================================================== */
(function(global){
  'use strict';

  var API_BASE = (global.DATAMINING_CONFIG && global.DATAMINING_CONFIG.apiBase)
    ? global.DATAMINING_CONFIG.apiBase
    : '/api';
  var csrfToken = null;

  function parseResponse(response){
    if(response.status === 401 && global.DATAMINING && global.DATAMINING.onUnauthorized){
      global.DATAMINING.onUnauthorized();
    }
    return response.text().then(function(text){
      var json = null;
      if(text){
        try{ json = JSON.parse(text); }
        catch(error){ json = null; }
      }

      if(!response.ok){
        var message = json && json.error ? json.error : 'Erreur ' + response.status;
        var failure = new Error(message);
        failure.status = response.status;
        failure.data = json || { raw: text };
        throw failure;
      }

      if(text && !json){
        var invalid = new Error('Réponse API invalide.');
        invalid.status = response.status;
        invalid.data = { raw: text };
        throw invalid;
      }
      return json;
    });
  }

  function fetchCsrf(){
    if(csrfToken){ return Promise.resolve(csrfToken); }
    return fetch(API_BASE + '/csrf', {
      credentials: 'same-origin',
      headers: { 'Accept': 'application/json' }
    }).then(parseResponse).then(function(data){
      csrfToken = data && data.csrfToken ? data.csrfToken : null;
      if(!csrfToken){ throw new Error('Jeton CSRF indisponible.'); }
      return csrfToken;
    }).catch(function(error){
      if(error && error.status === 0){ throw error; }
      var unavailable = new Error('Impossible de contacter l’API.');
      unavailable.status = 0;
      throw unavailable;
    });
  }

  function request(method, path, data){
    var mutating = method === 'POST' || method === 'PUT' || method === 'PATCH' || method === 'DELETE';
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
      return fetch(API_BASE + path, options).then(parseResponse).catch(function(error){
        if(error && error.status === 0){ throw error; }
        if(error && error.status !== undefined){ throw error; }
        var unavailable = new Error('Impossible de contacter l’API.');
        unavailable.status = 0;
        throw unavailable;
      });
    }

    if(!mutating){ return send(); }
    return fetchCsrf().then(function(token){
      options.headers['X-CSRF-Token'] = token;
      return send();
    });
  }

  global.API = {
    base: API_BASE,
    auth: {
      login: function(email, password){ return request('POST', '/auth/login', { email: email, password: password }); },
      me: function(){ return request('GET', '/auth/me'); },
      logout: function(){ return request('POST', '/auth/logout'); }
    },
    offers: {
      list: function(){ return request('GET', '/offers'); },
      get: function(id){ return request('GET', '/offers/' + encodeURIComponent(id)); }
    },
    services: {
      list: function(){ return request('GET', '/services'); },
      domains: function(){ return request('GET', '/services/domains'); },
      checkDomain: function(name){ return request('GET', '/services/domains/check?name=' + encodeURIComponent(name)); }
    },
    cart: {
      get: function(){ return request('GET', '/cart'); },
      add: function(offerId, options){ return request('POST', '/cart', { offerId: offerId, options: options }); },
      remove: function(itemId){ return request('DELETE', '/cart/' + encodeURIComponent(itemId)); },
      clear: function(){ return request('DELETE', '/cart'); }
    },
    orders: {
      create: function(){ return request('POST', '/orders'); },
      list: function(){ return request('GET', '/orders'); },
      get: function(id){ return request('GET', '/orders/' + encodeURIComponent(id)); }
    },
    dashboard: {
      get: function(){ return request('GET', '/dashboard'); }
    },
    invoices: {
      list: function(){ return request('GET', '/invoices'); },
      get: function(id){ return request('GET', '/invoices/' + encodeURIComponent(id)); },
      pdfUrl: function(id){ return API_BASE + '/invoices/' + encodeURIComponent(id) + '/pdf'; }
    },
    search: {
      list: function(query){ return request('GET', '/search?q=' + encodeURIComponent(query || '')); }
    }
  };
})(window);
