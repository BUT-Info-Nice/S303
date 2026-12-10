/* domaines.js — Vérification et tarifs des domaines exclusivement depuis l'API */
(function(){
  'use strict';

  var form = document.getElementById('domain-form');
  var input = document.getElementById('domain-input');
  var result = document.getElementById('domain-result');
  var priceNodes = document.querySelectorAll('[data-domain-price]');
  var apiStatus = document.getElementById('domain-api-status');
  var submitButton = form ? form.querySelector('button[type="submit"]') : null;

  function el(tag, className, text){
    var node = document.createElement(tag);
    if(className){ node.className = className; }
    if(text !== undefined){ node.textContent = text; }
    return node;
  }

  function formatPrice(value){
    if(value === null || value === undefined || value === ''){ return ''; }
    var number = Number(value);
    return Number.isFinite(number) ? number.toLocaleString('fr-FR', { maximumFractionDigits: 2 }) : '';
  }

  function periodLabel(period){
    if(period === 'an'){ return 'HT/an'; }
    if(period === 'mensuel'){ return 'HT/mois'; }
    if(period === 'annuel'){ return 'HT/an'; }
    return 'HT';
  }

  function badge(text, type){
    var node = el('span', 'badge badge-' + type);
    node.appendChild(el('span', 'dot'));
    node.appendChild(document.createTextNode(text));
    return node;
  }

  function setResult(node){
    if(!result){ return; }
    result.innerHTML = '';
    if(node){ result.appendChild(node); }
  }

  function loadPrices(){
    priceNodes.forEach(function(node){ node.textContent = '—'; });
    if(apiStatus){
      apiStatus.hidden = true;
      apiStatus.textContent = '';
    }

    if(!window.API || !window.API.offers){
      priceNodes.forEach(function(node){ node.textContent = 'Indisponible'; });
      if(apiStatus){
        apiStatus.textContent = 'Tarifs indisponibles : l’API n’a pas pu être chargée.';
        apiStatus.hidden = false;
      }
      return;
    }

    window.API.offers.list().then(function(data){
      if(!data || !Array.isArray(data.offers)){
        throw new Error('Réponse API invalide.');
      }
      var offer = data.offers.find(function(item){ return item.id === 'domaine'; });
      if(!offer){
        priceNodes.forEach(function(node){ node.textContent = 'Indisponible'; });
        if(apiStatus){
          apiStatus.textContent = 'Le tarif des noms de domaine n’est pas disponible dans l’API.';
          apiStatus.hidden = false;
        }
        return;
      }
      var price = formatPrice(offer.prix_ht);
      var label = price ? price + ' € ' + periodLabel(offer.periode) : 'Tarif indisponible';
      priceNodes.forEach(function(node){ node.textContent = label; });
    }).catch(function(error){
      priceNodes.forEach(function(node){ node.textContent = 'Indisponible'; });
      if(apiStatus){
        apiStatus.textContent = 'Tarifs indisponibles : l’API n’a pas pu être chargée.';
        apiStatus.hidden = false;
      }
      if(window.console && window.console.error){ window.console.error(error); }
    });
  }

  function setChecking(checking){
    if(!submitButton){ return; }
    submitButton.disabled = checking;
    submitButton.textContent = checking ? 'Vérification…' : 'Vérifier';
  }

  function check(name){
    setResult(el('span', 'muted', 'Vérification…'));
    if(!window.API || !window.API.services){
      setResult(el('span', 'badge badge-danger', 'Vérification impossible : API indisponible.'));
      return;
    }

    setChecking(true);
    window.API.services.checkDomain(name).then(function(data){
      if(!data || typeof data.available !== 'boolean'){
        throw new Error('Réponse API invalide.');
      }
      if(!data.available){
        setResult(badge('Ce nom de domaine n’est pas disponible.', 'danger'));
        return;
      }
      var price = formatPrice(data.price);
      var label = price ? 'Disponible — ' + price + ' € ' + periodLabel(data.period) : 'Disponible — tarif indisponible';
      setResult(badge(label, 'success'));
    }).catch(function(error){
      var message = error && error.message ? error.message : 'API indisponible.';
      setResult(badge('Vérification impossible : ' + message, 'danger'));
    }).finally(function(){
      setChecking(false);
    });
  }

  if(form && input){
    form.addEventListener('submit', function(event){
      event.preventDefault();
      var name = input.value.trim();
      if(!name){
        setResult(badge('Saisissez un nom de domaine.', 'warning'));
        input.focus();
        return;
      }
      check(name);
    });
    input.addEventListener('input', function(){ setResult(null); });
  }

  loadPrices();
})();
