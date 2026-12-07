/* =====================================================================
   api.js — Client API pour le back-end PHP MVC
   Communique avec /api/* du back-end. Utilise fetch.
   ===================================================================== */
(function(global){
  'use strict';

  // URL de base du back-end. En dev local : le back est servi sur un port différent.
  // En production (Apache sur sae-server), l'API est sur le même host.
  var API_BASE = (global.DATAMINING_CONFIG && global.DATAMINING_CONFIG.apiBase)
    ? global.DATAMINING_CONFIG.apiBase
    : '/api';

  // Token CSRF (protége les actions qui modifient l'état : POST/DELETE)
  var csrfToken = null;
  function fetchCsrf(){
    if(csrfToken) return Promise.resolve(csrfToken);
    return fetch(API_BASE + '/csrf', { credentials: 'same-origin' })
      .then(function(r){ return r.json(); })
      .then(function(d){ csrfToken = (d && d.csrfToken) ? d.csrfToken : null; return csrfToken; })
      .catch(function(){ csrfToken = null; return null; });
  }

  function request(method, path, data){
    var mutating = (method === 'POST' || method === 'PUT' || method === 'PATCH' || method === 'DELETE');
    var opts = {
      method: method,
      headers: { 'Accept': 'application/json' },
      credentials: 'same-origin'
    };
    if(mutating){
      return fetchCsrf().then(function(token){
        if(token) opts.headers['X-CSRF-Token'] = token;
        return send(opts, path, data);
      });
    }
    return send(opts, path, data);
  }

  function send(opts, path, data){
    if(data !== undefined){
      opts.headers['Content-Type'] = 'application/json';
      opts.body = JSON.stringify(data);
    }
    return fetch(API_BASE + path, opts)
      .then(function(r){
        if(r.status === 401){ global.DATAMINING && global.DATAMINING.onUnauthorized && global.DATAMINING.onUnauthorized(); }
        return r.text().then(function(t){
          var json = null;
          try{ json = t ? JSON.parse(t) : null; }catch(e){ json = { raw: t }; }
          if(!r.ok){
            var err = new Error((json && json.error) ? json.error : 'Erreur ' + r.status);
            err.status = r.status; err.data = json;
            throw err;
          }
          return json;
        });
      });
  }

  global.API = {
    base: API_BASE,
    // Authentification
    auth: {
      login: function(email, password){ return request('POST','/auth/login',{email:email,password:password}); },
      me: function(){ return request('GET','/auth/me'); },
      logout: function(){ return request('POST','/auth/logout'); }
    },
    // Catalogue d'offres
    offers: {
      list: function(){ return request('GET','/offers'); },
      get: function(id){ return request('GET','/offers/'+id); }
    },
    // Services (domaines, serveurs, bases)
    services: {
      list: function(){ return request('GET','/services'); },
      domains: function(){ return request('GET','/services/domains'); },
      checkDomain: function(name){ return request('GET','/services/domains/check?name='+encodeURIComponent(name)); }
    },
    // Panier & commandes
    cart: {
      get: function(){ return request('GET','/cart'); },
      add: function(offerId, options){ return request('POST','/cart',{offerId:offerId,options:options}); },
      remove: function(itemId){ return request('DELETE','/cart/'+itemId); },
      clear: function(){ return request('DELETE','/cart'); }
    },
    orders: {
      create: function(){ return request('POST','/orders'); },
      list: function(){ return request('GET','/orders'); },
      get: function(id){ return request('GET','/orders/'+id); }
    },
    // Espace client
    dashboard: {
      get: function(){ return request('GET','/dashboard'); }
    },
    // Factures
    invoices: {
      list: function(){ return request('GET','/invoices'); },
      get: function(id){ return request('GET','/invoices/'+id); },
      pdfUrl: function(id){ return API_BASE + '/invoices/'+id+'/pdf'; }
    }
  };
})(window);
