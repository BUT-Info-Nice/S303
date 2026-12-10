/* dashboard.js — Espace client alimenté uniquement par l'API authentifiée */
(function(){
  'use strict';

  var PAGE_SIZE = 5;
  var state = {
    client: null,
    stats: {},
    services: [],
    invoices: [],
    offers: [],
    page: 1
  };

  function el(tag, className, text){
    var node = document.createElement(tag);
    if(className){ node.className = className; }
    if(text !== undefined){ node.textContent = text; }
    return node;
  }

  function setText(id, value){
    var node = document.getElementById(id);
    if(node){ node.textContent = value; }
  }

  function numberOrNull(value){
    if(value === null || value === undefined || value === ''){ return null; }
    var number = Number(value);
    return Number.isFinite(number) ? number : null;
  }

  function formatNumber(value){
    var number = numberOrNull(value);
    return number === null ? '—' : number.toLocaleString('fr-FR', { maximumFractionDigits: 2 });
  }

  function formatMoney(value){
    var number = numberOrNull(value);
    return number === null ? '—' : number.toLocaleString('fr-FR', { style: 'currency', currency: 'EUR' });
  }

  function formatDate(value){
    if(!value){ return '—'; }
    var match = String(value).match(/^(\d{4})-(\d{2})-(\d{2})/);
    if(!match){ return '—'; }
    var date = new Date(Number(match[1]), Number(match[2]) - 1, Number(match[3]));
    if(Number.isNaN(date.getTime())){ return '—'; }
    return date.toLocaleDateString('fr-FR');
  }

  function initials(name){
    var parts = String(name || '').trim().split(/\s+/).filter(Boolean);
    if(!parts.length){ return '—'; }
    return parts.slice(0, 2).map(function(part){ return part.charAt(0).toUpperCase(); }).join('');
  }

  function statusBadge(status){
    var labels = {
      actif: ['Actif', 'success'],
      suspendu: ['Suspendu', 'danger'],
      en_attente: ['En attente', 'warning'],
      payee: ['Payée', 'success'],
      impayee: ['Impayée', 'danger']
    };
    var entry = labels[status] || [status ? String(status) : 'Inconnu', 'info'];
    var badge = el('span', 'badge badge-' + entry[1]);
    badge.appendChild(el('span', 'dot'));
    badge.appendChild(document.createTextNode(entry[0]));
    return badge;
  }

  function showAlert(message, type){
    var alert = document.getElementById('dashboard-alert');
    if(!alert){ return; }
    alert.textContent = message;
    alert.className = 'alert ' + (type || 'danger');
    alert.hidden = false;
  }

  function hideAlert(){
    var alert = document.getElementById('dashboard-alert');
    if(alert){
      alert.hidden = true;
      alert.textContent = '';
    }
  }

  function renderClient(client){
    state.client = client || {};
    setText('client-name', state.client.nom || 'Compte client');
    setText('client-email', state.client.email || '—');
    setText('client-initials', initials(state.client.nom));
    setText('set-name', state.client.nom || '—');
    setText('set-email', state.client.email || '—');
    setText('set-phone', state.client.telephone || '—');
    setText('set-address', state.client.adresse || '—');
  }

  function renderQuota(usedValue, totalValue, unit, valueId, noteId){
    var used = numberOrNull(usedValue);
    var total = numberOrNull(totalValue);
    var valueNode = document.getElementById(valueId);
    var noteNode = document.getElementById(noteId);
    if(!valueNode || !noteNode){ return; }

    valueNode.textContent = (used === null ? 'Non disponible' : formatNumber(used))
      + ' / ' + formatNumber(total) + ' ' + unit;
    noteNode.innerHTML = '';

    if(total === null){
      noteNode.appendChild(el('span', 'muted', 'Allocation non communiquée par l’API.'));
      return;
    }
    if(total === 0){
      noteNode.appendChild(el('span', 'muted', 'Aucune allocation.'));
      return;
    }
    if(used === null){
      noteNode.appendChild(el('span', 'muted', 'Consommation non communiquée par l’API.'));
      return;
    }

    var percent = Math.max(0, Math.min(100, (used / total) * 100));
    var progress = el('div', 'progress' + (percent >= 75 ? ' warn' : ''));
    var bar = el('div', 'bar');
    bar.style.width = percent.toLocaleString('fr-FR', { maximumFractionDigits: 1 }) + '%';
    progress.appendChild(bar);
    noteNode.appendChild(progress);
    noteNode.appendChild(document.createTextNode(Math.round(percent) + ' % utilisés'));
  }

  function renderStats(stats){
    state.stats = stats || {};
    renderQuota(state.stats.espace_utilise, state.stats.espace_total, 'Mo', 'storage-usage', 'storage-note');
    renderQuota(state.stats.courriels_utilises, state.stats.courriels_total, '', 'mail-usage', 'mail-note');

    var unpaid = numberOrNull(state.stats.factures_impayees);
    setText('unpaid-count', unpaid === null ? '—' : unpaid);
    setText('unpaid-note', unpaid === null ? 'Donnée indisponible.' : (unpaid > 0 ? 'À régler' : 'Aucune facture impayée'));

    var warning = document.getElementById('unpaid-warning');
    if(warning){
      warning.hidden = !(unpaid !== null && unpaid > 0);
      setText('unpaid-warning-text', unpaid > 0
        ? unpaid + ' facture' + (unpaid > 1 ? 's' : '') + ' impayée' + (unpaid > 1 ? 's' : '') + '. Consultez l’onglet Factures pour télécharger les documents.'
        : '');
    }
  }

  function offerNames(){
    var names = Object.create(null);
    state.offers.forEach(function(offer){
      names[offer.id] = offer.nom || offer.name || offer.id;
    });
    return names;
  }

  function emptyRow(body, colspan, message){
    body.innerHTML = '';
    var row = el('tr');
    var cell = el('td', 'center muted', message);
    cell.colSpan = colspan;
    row.appendChild(cell);
    body.appendChild(row);
  }

  function serviceRow(service, names){
    var row = el('tr');
    row.appendChild(el('td', '', service.nom || 'Service'));
    row.appendChild(el('td', '', names[service.offre_id] || service.offre_id || '—'));
    var statusCell = el('td');
    statusCell.appendChild(statusBadge(service.statut));
    row.appendChild(statusCell);
    row.appendChild(el('td', 'num-col', formatDate(service.renouvellement)));
    return row;
  }

  function renderPagination(totalPages){
    var container = document.getElementById('services-pagination');
    var pagination = document.getElementById('pg');
    var range = document.getElementById('pg-range');
    if(!container || !pagination || !range){ return; }

    if(totalPages <= 1){
      container.hidden = true;
      pagination.innerHTML = '';
      return;
    }
    container.hidden = false;
    pagination.innerHTML = '';
    range.textContent = 'Page ' + state.page + ' sur ' + totalPages + ' — ' + state.services.length + ' service' + (state.services.length > 1 ? 's' : '');

    function arrow(label, title, target, disabled){
      var link = el('a', 'arrow' + (disabled ? ' disabled' : ''), label);
      link.href = '#';
      link.title = title;
      link.setAttribute('aria-label', title);
      if(disabled){ link.setAttribute('aria-disabled', 'true'); }
      link.addEventListener('click', function(event){
        event.preventDefault();
        if(disabled){ return; }
        state.page = target;
        renderServicesPage();
      });
      return link;
    }

    pagination.appendChild(arrow('«', 'Première page', 1, state.page === 1));
    pagination.appendChild(arrow('‹', 'Page précédente', state.page - 1, state.page === 1));

    var start = Math.max(1, state.page - 1);
    var end = Math.min(totalPages, state.page + 1);
    for(var page = start; page <= end; page++){
      var link = el('a', page === state.page ? 'active' : '', page);
      link.href = '#';
      if(page === state.page){ link.setAttribute('aria-current', 'page'); }
      link.addEventListener('click', function(event){
        event.preventDefault();
        var requested = Number(event.currentTarget.textContent);
        if(requested !== state.page){
          state.page = requested;
          renderServicesPage();
        }
      });
      pagination.appendChild(link);
    }

    pagination.appendChild(arrow('›', 'Page suivante', state.page + 1, state.page === totalPages));
    pagination.appendChild(arrow('»', 'Dernière page', totalPages, state.page === totalPages));
  }

  function renderServicesPage(){
    var overviewBody = document.getElementById('dashboard-services-body');
    var allBody = document.getElementById('all-services-body');
    if(!overviewBody || !allBody){ return; }

    var names = offerNames();
    if(!state.services.length){
      emptyRow(overviewBody, 4, 'Aucun service rattaché à votre compte.');
      emptyRow(allBody, 4, 'Aucun service rattaché à votre compte.');
      renderPagination(0);
      return;
    }

    allBody.innerHTML = '';
    state.services.forEach(function(service){
      allBody.appendChild(serviceRow(service, names));
    });

    var totalPages = Math.ceil(state.services.length / PAGE_SIZE);
    state.page = Math.max(1, Math.min(state.page, totalPages));
    var start = (state.page - 1) * PAGE_SIZE;
    overviewBody.innerHTML = '';
    state.services.slice(start, start + PAGE_SIZE).forEach(function(service){
      overviewBody.appendChild(serviceRow(service, names));
    });
    renderPagination(totalPages);
  }

  function renderInvoices(){
    var body = document.getElementById('invoices-body');
    if(!body){ return; }
    if(!state.invoices.length){
      emptyRow(body, 6, 'Aucune facture disponible.');
      return;
    }

    body.innerHTML = '';
    state.invoices.forEach(function(invoice){
      var row = el('tr');
      row.appendChild(el('td', '', invoice.numero || '—'));
      row.appendChild(el('td', 'num-col', formatDate(invoice.date_emission)));
      row.appendChild(el('td', 'num-col', formatDate(invoice.echeance)));
      row.appendChild(el('td', 'num-col', formatMoney(invoice.montant_ttc)));
      var statusCell = el('td');
      statusCell.appendChild(statusBadge(invoice.statut));
      row.appendChild(statusCell);
      var actionCell = el('td', 'center');
      if(invoice.id && window.API && window.API.invoices){
        var pdf = el('a', 'btn btn-ghost btn-sm', 'PDF');
        pdf.href = window.API.invoices.pdfUrl(invoice.id);
        pdf.target = '_blank';
        pdf.rel = 'noopener';
        actionCell.appendChild(pdf);
      } else {
        actionCell.textContent = '—';
      }
      row.appendChild(actionCell);
      body.appendChild(row);
    });
  }

  function renderDashboard(data){
    if(!data || !data.client || !Array.isArray(data.services) || !Array.isArray(data.invoices)){
      throw new Error('Réponse API invalide.');
    }
    state.services = data.services;
    state.invoices = data.invoices;
    state.page = 1;
    renderClient(data.client);
    renderStats(data.stats);
    renderServicesPage();
    renderInvoices();
  }

  function showDataUnavailable(){
    setText('client-name', 'Indisponible');
    setText('client-email', '—');
    setText('client-initials', '—');
    setText('storage-usage', '—');
    setText('mail-usage', '—');
    setText('unpaid-count', '—');
    setText('storage-note', 'Indisponible');
    setText('mail-note', 'Indisponible');
    setText('unpaid-note', 'Indisponible');
    var warning = document.getElementById('unpaid-warning');
    if(warning){ warning.hidden = true; }
    emptyRow(document.getElementById('dashboard-services-body'), 4, 'Services indisponibles : l’API n’a pas pu être chargée.');
    emptyRow(document.getElementById('all-services-body'), 4, 'Services indisponibles : l’API n’a pas pu être chargée.');
    emptyRow(document.getElementById('invoices-body'), 6, 'Factures indisponibles : l’API n’a pas pu être chargée.');
    renderPagination(0);
  }

  function loadOffers(){
    if(!window.API || !window.API.offers){ return Promise.resolve(); }
    return window.API.offers.list().then(function(data){
      if(!data || !Array.isArray(data.offers)){
        throw new Error('Réponse API invalide.');
      }
      state.offers = data.offers;
      renderServicesPage();
    }).catch(function(error){
      showAlert('Les libellés du catalogue sont indisponibles ; les identifiants d’offres restent affichés.', 'warning');
      if(window.console && window.console.error){ window.console.error(error); }
    });
  }

  function loadDashboard(){
    hideAlert();
    if(!window.API || !window.API.dashboard){
      showAlert('API indisponible : les données de votre espace client ne peuvent pas être chargées.');
      showDataUnavailable();
      return;
    }

    window.DATAMINING.onUnauthorized = function(){
      window.location.replace('login.html?session=expired');
    };

    window.API.dashboard.get().then(function(data){
      renderDashboard(data);
      return loadOffers();
    }).catch(function(error){
      if(error && error.status === 401){
        window.location.replace('login.html?session=expired');
        return;
      }
      showAlert('Impossible de charger votre espace client depuis l’API.');
      showDataUnavailable();
      if(window.console && window.console.error){ window.console.error(error); }
    });
  }

  function activateTab(name){
    var button = document.querySelector('[data-tab="' + name + '"]');
    if(button){ button.click(); }
    document.querySelectorAll('[data-sidebar-tab]').forEach(function(link){
      link.classList.toggle('active', link.getAttribute('data-sidebar-tab') === name);
    });
  }

  function initNavigation(){
    document.querySelectorAll('[data-sidebar-tab]').forEach(function(link){
      link.addEventListener('click', function(event){
        event.preventDefault();
        activateTab(link.getAttribute('data-sidebar-tab'));
      });
    });
    document.querySelectorAll('[data-tab]').forEach(function(button){
      button.addEventListener('click', function(){
        document.querySelectorAll('[data-sidebar-tab]').forEach(function(link){
          link.classList.toggle('active', link.getAttribute('data-sidebar-tab') === button.getAttribute('data-tab'));
        });
      });
    });

    var initialTab = window.location.hash.replace('#', '');
    if(['overview', 'services', 'invoices', 'settings'].indexOf(initialTab) !== -1){
      activateTab(initialTab);
    }
  }

  function initLogout(){
    var link = document.getElementById('logout-link');
    if(!link){ return; }
    link.addEventListener('click', function(event){
      event.preventDefault();
      if(!window.API || !window.API.auth){
        showAlert('Déconnexion impossible : l’API est indisponible.');
        return;
      }
      link.setAttribute('aria-disabled', 'true');
      window.API.auth.logout().then(function(){
        window.location.replace('login.html');
      }).catch(function(error){
        link.removeAttribute('aria-disabled');
        if(error && error.status === 401){
          window.location.replace('login.html?session=expired');
          return;
        }
        showAlert('Déconnexion impossible : ' + (error && error.message ? error.message : 'l’API est indisponible.'));
      });
    });
  }

  if(document.readyState === 'loading'){
    document.addEventListener('DOMContentLoaded', function(){
      initNavigation();
      initLogout();
      loadDashboard();
    });
  } else {
    initNavigation();
    initLogout();
    loadDashboard();
  }
})();
