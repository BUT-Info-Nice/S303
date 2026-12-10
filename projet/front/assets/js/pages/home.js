/* home.js — Page d'accueil et tarification : chargement des offres depuis l'API */
(function(){
  'use strict';

  var grid = document.getElementById('offers-grid');
  var HOME_OFFER_IDS = ['hw-s', 'xxl', 'sd-x'];

  // Spécifications de secours pour les serveurs, absentes de certaines bases de démo.
  var SERVER_SPECS = {
    'sd-s': { cpus: 2, ram: 8, storage: 100 },
    'sd-l': { cpus: 4, ram: 16, storage: 250 },
    'sd-x': { cpus: 8, ram: 64, storage: 500 }
  };

  // Offres par défaut (fallback si l'API back n'est pas disponible).
  var FALLBACK = [
    { id:'hw-s', type:'espace', tier:'Hébergement web', name:'HW-S', price:'5', unit:'€ HT/mois', featured:false,
      features:['10 Mo d\'espace web', '3 adresses courriel'], cta:'Choisir', href:'offres.html' },
    { id:'xxl', type:'espace', tier:'Hébergement web', name:'XXL', price:'100', unit:'€ HT/mois', featured:true,
      features:['1000 Mo d\'espace web', '200 adresses courriel', '5 bases MySQL/PostgreSQL', 'Sauvegarde rsync'], cta:'Choisir', href:'offres.html' },
    { id:'sd-x', type:'serveur', tier:'Serveur dédié', name:'SD-X', price:'400', unit:'€ HT/mois', featured:false,
      features:['8 cœurs / 64 Go', 'Dedicated & root', 'Bases & mail inclus'], cta:'Configurer', href:'serveurs.html' }
  ];

  function iconCheck(){
    return '<svg class="icon icon-sm" viewBox="0 0 24 24" fill="none" stroke="var(--green)" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"/><path d="m9 11 3 3L22 4"/></svg>';
  }

  function formatPrice(value){
    var number = Number(value);
    return Number.isFinite(number)
      ? number.toLocaleString('fr-FR', { maximumFractionDigits: 2 })
      : String(value);
  }

  function normalizeOffer(raw){
    var type = raw.type || 'espace';
    var featured = raw.featured === 1 || raw.featured === '1' || raw.featured === true;
    var specs = SERVER_SPECS[raw.id] || {};
    var features = [];

    if(type === 'espace'){
      var espace = Number(raw.espace_mo) || 0;
      var courriels = Number(raw.courriels) || 0;
      var bases = Number(raw.bases) || 0;
      if(espace){ features.push(espace + ' Mo d\'espace web'); }
      if(courriels){ features.push(courriels + ' adresses courriel'); }
      if(bases){ features.push(bases + ' base' + (bases > 1 ? 's' : '') + ' MySQL/PostgreSQL'); }
      if(raw.id === 'xxl'){ features.push('Sauvegarde rsync'); }
    } else if(type === 'serveur'){
      var cpus = raw.cpus || specs.cpus;
      var ram = raw.ram_go || specs.ram;
      if(cpus && ram){ features.push(cpus + ' cœurs / ' + ram + ' Go'); }
      features.push('Dedicated & root');
      features.push('Bases & mail inclus');
    } else if(raw.description){
      features.push(raw.description);
    }

    return {
      id: raw.id,
      type: type,
      tier: type === 'espace' ? 'Hébergement web' : (type === 'serveur' ? 'Serveur dédié' : 'Service'),
      name: raw.nom || raw.name,
      price: formatPrice(raw.prix_ht !== undefined ? raw.prix_ht : raw.price),
      unit: raw.periode === 'annuel' ? '€ HT/an' : '€ HT/mois',
      featured: featured,
      features: features,
      cta: type === 'serveur' ? 'Configurer' : 'Choisir',
      href: type === 'serveur' ? 'serveurs.html' : 'offres.html'
    };
  }

  function render(offers){
    if(!grid){ return; }
    grid.innerHTML = '';
    offers.forEach(function(o){
      var card = document.createElement('div');
      card.className = 'card offer-card' + (o.featured ? ' featured' : '');
      var reco = o.featured ? '<span class="badge badge-primary"><span class="dot"></span>Recommandée</span>' : '';
      var feats = o.features.map(function(f){
        return '<li>' + iconCheck() + '<span>' + f + '</span></li>';
      }).join('');

      card.innerHTML =
        '<div class="c-body">'+
          '<div class="c-heading"><div class="tier'+(o.type === 'serveur' ? ' tier-server' : '')+'">'+o.tier+'</div>'+reco+'</div>'+
          '<div class="name">'+o.name+'</div>'+
          '<div class="price num">'+o.price+' <small>'+o.unit+'</small></div>'+
          '<ul>'+feats+'</ul>'+
        '</div>'+
        '<div class="c-foot"><a class="btn '+(o.featured ? 'btn-primary' : 'btn-secondary')+' btn-md" href="'+(o.href || 'offres.html')+'">'+o.cta+'</a></div>';

      grid.appendChild(card);
    });
  }

  function updateTariffTable(offers){
    var body = document.getElementById('tariff-body');
    if(!body){ return; }

    var comparable = offers.filter(function(offer){
      return offer.type === 'espace' || offer.type === 'serveur';
    });
    if(!comparable.length){ return; }

    body.innerHTML = '';

    function addCell(row, text, className){
      var cell = document.createElement('td');
      cell.textContent = text;
      if(className){ cell.className = className; }
      row.appendChild(cell);
      return cell;
    }

    comparable.forEach(function(raw){
      var featured = raw.featured === 1 || raw.featured === '1' || raw.featured === true;
      var row = document.createElement('tr');
      row.setAttribute('data-offer', raw.id);
      if(featured){ row.className = 'current'; }

      var nameCell = document.createElement('td');
      var name = document.createElement('b');
      name.textContent = raw.nom || raw.name || raw.id;
      nameCell.appendChild(name);
      if(featured){
        nameCell.appendChild(document.createTextNode(' '));
        var badge = document.createElement('span');
        badge.className = 'badge badge-primary';
        badge.textContent = 'Recommandée';
        nameCell.appendChild(badge);
      }
      row.appendChild(nameCell);

      if(raw.type === 'espace'){
        addCell(row, (Number(raw.espace_mo) || 0) + ' Mo');
        addCell(row, Number(raw.courriels) || 0, 'num-col');
        addCell(row, Number(raw.bases) || '—', 'num-col');
      } else {
        addCell(row, 'Serveur dédié');
        addCell(row, '∞', 'num-col');
        addCell(row, '∞', 'num-col');
      }

      addCell(row, formatPrice(raw.prix_ht) + ' €', 'num-col');

      var actionCell = document.createElement('td');
      actionCell.className = 'center';
      var action = document.createElement('a');
      action.className = 'btn ' + (featured ? 'btn-primary' : 'btn-secondary') + ' btn-sm';
      action.href = raw.type === 'serveur' ? 'serveurs.html' : 'client/login.html';
      action.textContent = raw.type === 'serveur' ? 'Configurer' : 'Choisir';
      actionCell.appendChild(action);
      row.appendChild(actionCell);

      body.appendChild(row);
    });
  }

  function loadOffers(){
    if(window.API && window.API.offers){
      window.API.offers.list().then(function(data){
        var offers = (data && data.offers) ? data.offers : [];
        updateTariffTable(offers);

        var selected = offers.filter(function(offer){
          return HOME_OFFER_IDS.indexOf(offer.id) !== -1;
        });
        if(selected.length !== HOME_OFFER_IDS.length){
          throw new Error('Offres principales incomplètes');
        }
        render(selected.map(normalizeOffer));
      }).catch(function(){
        render(FALLBACK);
      });
    } else {
      render(FALLBACK);
    }
  }

  loadOffers();
})();
