/* home.js — Page d'accueil : chargement des offres depuis l'API */
(function(){
  'use strict';
  var grid = document.getElementById('offers-grid');

  // Offres par défaut (fallback si l'API back n'est pas disponible)
  var FALLBACK = [
    { id:'hw-s', type:'espace', tier:'Formule', name:'HW-S', price:'5', unit:'€ HT/mois', featured:false,
      features:['10 Mo d\'espace web','3 adresses courriel','1 base MySQL'], cta:'Choisir', href:'offres.html' },
    { id:'xxl', type:'espace', tier:'Formule', name:'XXL', price:'100', unit:'€ HT/mois', featured:true,
      features:['1000 Mo d\'espace web','200 adresses courriel','5 bases MySQL/PostgreSQL','Sauvegarde rsync'], cta:'Choisir', href:'offres.html' },
    { id:'sdx', type:'serveur', tier:'Serveur', name:'SD-X', price:'400', unit:'€ HT/mois', featured:false,
      features:['8 cœurs / 64 Go','Dedicated & root','Bases & mail inclus'], cta:'Configurer', href:'serveurs.html' }
  ];

  function iconCheck(){ return '<svg class="icon icon-sm" viewBox="0 0 24 24" fill="none" stroke="var(--green)" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"/><path d="m9 11 3 3L22 4"/></svg>'; }

  function render(offers){
    if(!grid) return;
    grid.innerHTML = '';
    offers.forEach(function(o){
      var card = document.createElement('div');
      card.className = 'card offer-card' + (o.featured ? ' featured' : '');
      var reco = o.featured ? '<div class="reco"><span class="badge badge-primary"><span class="dot"></span>Recommandée</span></div>' : '<div class="reco"></div>';
      // Pas d'icône décorative dans l'en-tête de la carte.
      var feats = o.features.map(function(f){ return '<li>'+iconCheck()+'<span>'+f+'</span></li>'; }).join('');
      card.innerHTML =
        reco +
        '<div class="c-body">'+
          '<div class="tier">'+o.tier+'</div>'+
          '<div class="name">'+o.name+'</div>'+
          '<div class="price num">'+o.price+' <small>'+o.unit+'</small></div>'+
          '<ul>'+feats+'</ul>'+
        '</div>'+
        '<div class="c-foot"><a class="btn '+(o.featured?'btn-primary':'btn-secondary')+' btn-md" href="'+(o.href||'offres.html')+'">'+o.cta+'</a></div>';
      grid.appendChild(card);
    });
  }

  // Chargement : API d'abord, fallback statique sinon
  if(window.API && window.API.offers){
    window.API.offers.list().then(function(data){
      var list = (data && data.offers) ? data.offers : FALLBACK;
      render(list);
    }).catch(function(){
      render(FALLBACK);
    });
  } else {
    render(FALLBACK);
  }
})();
