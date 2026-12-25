/* API payload shape validation */
(function (window) {
  'use strict';
  var API = window.API;
  function expectArray(payload, key) {
    if (!payload || !Array.isArray(payload[key])) {
      throw new API.Error('Réponse API invalide.', 200, payload || null);
    }
    return payload[key];
  }

  function expectObject(payload, key) {
    if (
      !payload ||
      !payload[key] ||
      typeof payload[key] !== 'object' ||
      Array.isArray(payload[key])
    ) {
      throw new API.Error('Réponse API invalide.', 200, payload || null);
    }
    return payload[key];
  }

  function expectCart(payload) {
    if (
      !payload ||
      !Object.prototype.hasOwnProperty.call(payload, 'cart') ||
      !payload.cart ||
      typeof payload.cart !== 'object'
    ) {
      throw new API.Error('Réponse API invalide.', 200, payload || null);
    }
    return payload.cart;
  }

  function expectDashboard(payload) {
    if (
      !payload ||
      !payload.client ||
      typeof payload.client !== 'object' ||
      Array.isArray(payload.client) ||
      !Array.isArray(payload.services) ||
      !Array.isArray(payload.invoices) ||
      !payload.stats ||
      typeof payload.stats !== 'object' ||
      Array.isArray(payload.stats)
    ) {
      throw new API.Error('Réponse API invalide.', 200, payload || null);
    }
    return payload;
  }

  function expectDomain(payload) {
    if (!payload || typeof payload.available !== 'boolean') {
      throw new API.Error('Réponse API invalide.', 200, payload || null);
    }
    return payload;
  }

  API.validate = {
    array: expectArray,
    object: expectObject,
    cart: expectCart,
    dashboard: expectDashboard,
    domain: expectDomain,
  };
})(window);
