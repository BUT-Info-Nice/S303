/* home.js — Accueil et tarisation : données exclusivement issues de l'API */
(function(){
  'use strict';

  var grid = document.getElementById('offers-grid');
  var statsStatus = document.getElementById('home-stats-status');
  var HOME_OFFER_IDS = ['hw-s', 'xxl', 'sd-x'];

  function el(tag, className, text){
    var node = document.createElement(tag);
    if(className){ node.className = className; }
    if(text !== undefined){ node.textContent = text; }
    return node;
  }

  function formatNumber(value){
    if(value === null || value === undefined || value === ''){ return '—'; }
    var number = Number(value);
    return Number.isFinite(number)
      ? number.toLocaleString('fr-FR', { maximumFractionDigits: 2 })
      : '—';
  }

  function periodLabel(offer){
    if(offer.periode === 'annuel'){ return '€ HT/an'; }
    if(offer.periode === 'mensuel'){ return '€ HT/mois'; }
    return '€ HT';
  }

  function setText(id, value){
    var node = document.getElementById(id);
    if(node){ node.textContent = value; }
  }

  function setStatsStatus(message, isError){
    if(!statsStatus){ return; }
    statsStatus.textContent = message || '';
    statsStatus.className = isError ? 'alert alert-danger mt-3' : 'muted mt-3';
    statsStatus.hidden = !message;
  }

  function resetStats(){
    setText('stat-space-count', '—');
    setText('stat-space-range', '—');
    setText('stat-server-count', '—');
    setText('stat-server-names', '—');
    setStatsStatus('Chargement des statistiques…', false);
  }

  function showError(target, message){
    if(!target){ return; }
    target.innerHTML = '';
    target.appendChild(el('div', 'alert alert-danger', message));
    var alert = target.firstChild;
    alert.setAttribute('role', 'alert');
  }

  function showTableMessage(message){
    var body = document.getElementById('tariff-body');
    if(!body){ return; }
    body.innerHTML = '';
    var row = el('tr');
    var cell = el('td', 'center muted', message);
    cell.colSpan = 6;
    row.appendChild(cell);
    body.appendChild(row);
  }

  function updateStats(offers){
    var spaces = offers.filter(function(offer){ return offer.type === 'espace'; });
    var servers = offers.filter(function(offer){ return offer.type === 'serveur'; });
    var sizes = spaces.map(function(offer){ return Number(offer.espace_mo); })
      .filter(function(size){ return Number.isFinite(size) && size > 0; });

    setText('stat-space-count', spaces.length);
    setText('stat-server-count', servers.length);
    setText('stat-space-range', sizes.length
      ? 'De ' + Math.min.apply(null, sizes) + ' Mo à ' + Math.max.apply(null, sizes) + ' Mo'
      : '—');
    setText('stat-server-names', servers.length
      ? servers.map(function(offer){ return offer.nom || offer.name || offer.id; }).join(' · ')
      : '—');
    setStatsStatus('', false);
  }

  function updateOfferPrices(offers){
    document.querySelectorAll('[data-offer-price]').forEach(function(node){
      var id = node.getAttribute('data-offer-price');
      var offer = offers.find(function(item){ return item.id === id; });
      node.textContent = offer
        ? formatNumber(offer.prix_ht) + ' ' + periodLabel(offer)
        : 'Indisponible';
    });
  }

  function normalizeOffer(raw){
    var features = [];

    if(raw.type === 'espace'){
      if(Number(raw.espace_mo) > 0){ features.push(formatNumber(raw.espace_mo) + ' Mo d\'espace web'); }
      if(Number(raw.courriels) > 0){ features.push(formatNumber(raw.courriels) + ' adresses courriel'); }
      if(Number(raw.bases) > 0){ features.push(formatNumber(raw.bases) + ' base' + (Number(raw.bases) > 1 ? 's' : '') + ' MySQL/PostgreSQL'); }
    } else if(raw.type === 'serveur'){
      if(Number(raw.cpus) > 0 && Number(raw.ram_go) > 0){
        features.push(formatNumber(raw.cpus) + ' cœurs / ' + formatNumber(raw.ram_go) + ' Go');
      }
      if(Number(raw.stockage_go) > 0){ features.push(formatNumber(raw.stockage_go) + ' Go SSD'); }
    }

    if(raw.description){ features.push(raw.description); }
    if(!features.length){ features.push('Caractéristiques non renseignées.'); }

    return {
      id: raw.id,
      type: raw.type,
      tier: raw.type === 'espace' ? 'Hébergement web' : (raw.type === 'serveur' ? 'Serveur dédié' : 'Service'),
      name: raw.nom || raw.name || raw.id,
      price: formatNumber(raw.prix_ht),
      unit: periodLabel(raw),
      featured: raw.featured === 1 || raw.featured === '1' || raw.featured === true,
      features: features,
      cta: raw.type === 'serveur' ? 'Configurer' : 'Choisir',
      href: raw.type === 'serveur' ? 'serveurs.html' : 'client/login.html'
    };
  }

  function checkIcon(){
    var svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
    svg.setAttribute('class', 'icon icon-sm');
    svg.setAttribute('viewBox', '0 0 24 24');
    svg.setAttribute('fill', 'none');
    svg.setAttribute('stroke', 'var(--green)');
    svg.setAttribute('stroke-width', '2');
    svg.setAttribute('stroke-linecap', 'round');
    svg.setAttribute('stroke-linejoin', 'round');
    svg.setAttribute('aria-hidden', 'true');
    ['M22 11.08V12a10 10 0 1 1-5.93-9.14', 'm9 11 3 3L22 4'].forEach(function(d){
      var path = document.createElementNS('http://www.w3.org/2000/svg', 'path');
      path.setAttribute('d', d);
      svg.appendChild(path);
    });
    return svg;
  }

  function recommendedBadge(){
    var badge = el('span', 'badge badge-primary');
    badge.appendChild(el('span', 'dot'));
    badge.appendChild(document.createTextNode('Recommandée'));
    return badge;
  }

  function render(offers){
    if(!grid){ return; }
    grid.innerHTML = '';

    if(!offers.length){
      grid.appendChild(el('div', 'alert alert-warning', 'Aucune offre mise en avant disponible.'));
      return;
    }

    offers.forEach(function(offer){
      var card = el('div', 'card offer-card' + (offer.featured ? ' featured' : ''));
      var body = el('div', 'c-body');
      var heading = el('div', 'c-heading');
      heading.appendChild(el('div', 'tier' + (offer.type === 'serveur' ? ' tier-server' : ''), offer.tier));
      if(offer.featured){ heading.appendChild(recommendedBadge()); }
      body.appendChild(heading);
      body.appendChild(el('div', 'name', offer.name));

      var price = el('div', 'price num', offer.price + ' ');
      price.appendChild(el('small', '', offer.unit));
      body.appendChild(price);

      var list = el('ul');
      offer.features.forEach(function(feature){
        var item = el('li');
        item.appendChild(checkIcon());
        item.appendChild(el('span', '', feature));
        list.appendChild(item);
      });
      body.appendChild(list);
      card.appendChild(body);

      var foot = el('div', 'c-foot');
      var link = el('a', 'btn ' + (offer.featured ? 'btn-primary' : 'btn-secondary') + ' btn-md', offer.cta);
      link.href = offer.href;
      foot.appendChild(link);
      card.appendChild(foot);
      grid.appendChild(card);
    });
  }

  function updateTariffTable(offers){
    var body = document.getElementById('tariff-body');
    if(!body){ return; }

    var comparable = offers.filter(function(offer){
      return offer.type === 'espace' || offer.type === 'serveur';
    });
    if(!comparable.length){
      showTableMessage('Aucune offre comparable disponible.');
      return;
    }

    body.innerHTML = '';

    function addCell(row, text, className){
      var cell = el('td', className || '', text);
      row.appendChild(cell);
      return cell;
    }

    comparable.forEach(function(raw){
      var featured = raw.featured === 1 || raw.featured === '1' || raw.featured === true;
      var row = el('tr');
      row.setAttribute('data-offer', raw.id);
      if(featured){ row.className = 'current'; }

      var nameCell = el('td');
      nameCell.appendChild(el('b', '', raw.nom || raw.name || raw.id));
      if(featured){
        nameCell.appendChild(document.createTextNode(' '));
        nameCell.appendChild(recommendedBadge());
      }
      row.appendChild(nameCell);

      if(raw.type === 'espace'){
        addCell(row, Number(raw.espace_mo) > 0 ? formatNumber(raw.espace_mo) + ' Mo' : '—');
        addCell(row, formatNumber(raw.courriels), 'num-col');
        addCell(row, formatNumber(raw.bases), 'num-col');
      } else {
        addCell(row, 'Serveur dédié');
        addCell(row, '—', 'num-col');
        addCell(row, '—', 'num-col');
      }

      var priceCell = addCell(row, '', 'num-col');
      priceCell.appendChild(document.createTextNode(formatNumber(raw.prix_ht) + ' '));
      priceCell.appendChild(el('small', '', periodLabel(raw)));

      var actionCell = el('td', 'center');
      var action = el('a', 'btn ' + (featured ? 'btn-primary' : 'btn-secondary') + ' btn-sm', raw.type === 'serveur' ? 'Configurer' : 'Choisir');
      action.href = raw.type === 'serveur' ? 'serveurs.html' : 'client/login.html';
      actionCell.appendChild(action);
      row.appendChild(actionCell);
      body.appendChild(row);
    });
  }

  function loadOffers(){
    resetStats();

    if(!window.API || !window.API.offers){
      updateOfferPrices([]);
      showError(grid, 'API indisponible : les offres ne peuvent pas être chargées.');
      showTableMessage('API indisponible : le tableau comparatif ne peut pas être chargé.');
      setStatsStatus('Statistiques indisponibles : l’API n’a pas pu être chargée.', true);
      return;
    }

    window.API.offers.list().then(function(data){
      if(!data || !Array.isArray(data.offers)){
        throw new Error('Réponse API invalide.');
      }
      var offers = data.offers;
      updateStats(offers);
      updateOfferPrices(offers);
      updateTariffTable(offers);

      var selected = HOME_OFFER_IDS.map(function(id){
        return offers.find(function(offer){ return offer.id === id; });
      }).filter(Boolean);
      render(selected.map(normalizeOffer));
    }).catch(function(error){
      updateOfferPrices([]);
      showError(grid, 'Impossible de charger les offres depuis l’API.');
      showTableMessage('Impossible de charger le tableau comparatif depuis l’API.');
      setStatsStatus('Statistiques indisponibles : l’API n’a pas pu être chargée.', true);
      if(window.console && window.console.error){ window.console.error(error); }
    });
  }

  loadOffers();
})();
