/* =====================================================================
   app.js — Interactions globales du front-end
   Thème clair/sombre, recherche API, onglets, modale et toast.
   ===================================================================== */
(function(global){
  'use strict';

  var DATAMINING = global.DATAMINING = global.DATAMINING || {};

  /* ---------- Thème clair / sombre ---------- */
  function initTheme(){
    var saved = localStorage.getItem('dm-theme');
    if(saved){ document.documentElement.setAttribute('data-theme', saved); }
    syncThemeButtons();
  }

  function toggleTheme(){
    var current = document.documentElement.getAttribute('data-theme') || 'light';
    var next = current === 'light' ? 'dark' : 'light';
    document.documentElement.setAttribute('data-theme', next);
    localStorage.setItem('dm-theme', next);
    syncThemeButtons();
  }

  function syncThemeButtons(){
    var current = document.documentElement.getAttribute('data-theme') || 'light';
    document.querySelectorAll('[data-theme-toggle]').forEach(function(button){
      var sun = button.querySelector('#icon-sun, .icon-sun');
      var moon = button.querySelector('#icon-moon, .icon-moon');
      var label = button.querySelector('.theme-label');
      if(sun && moon){
        sun.style.display = current === 'light' ? 'inline' : 'none';
        moon.style.display = current === 'dark' ? 'inline' : 'none';
      }
      if(label){ label.textContent = current === 'dark' ? 'Mode jour' : 'Mode nuit'; }
    });
  }

  /* ---------- Recherche globale via l'API ---------- */
  function initSearch(){
    var search = document.getElementById('global-search');
    var results = document.getElementById('search-results');
    if(!search || !results){ return; }

    var timer = null;
    var requestId = 0;

    function message(text, className){
      var node = document.createElement('div');
      node.className = className || 'search-empty';
      node.textContent = text;
      return node;
    }

    function safeHref(href){
      return typeof href === 'string'
        && ((href.charAt(0) === '/' && href.charAt(1) !== '/') || href.charAt(0) === '#');
    }

    function clear(){
      requestId++;
      results.innerHTML = '';
      results.hidden = true;
    }

    function run(query){
      clear();
      if(!query){ return; }
      if(!global.API || !global.API.search){
        results.hidden = false;
        results.appendChild(message('Recherche indisponible : l’API n’a pas pu être chargée.'));
        return;
      }

      var currentRequest = requestId;
      results.hidden = false;
      results.appendChild(message('Recherche…', 'muted'));

      global.API.search.list(query).then(function(data){
        if(currentRequest !== requestId){ return; }
        if(!data || !Array.isArray(data.results)){
          throw new Error('Réponse API invalide.');
        }
        results.innerHTML = '';
        if(!data.results.length){
          results.appendChild(message('Aucun résultat pour « ' + query + ' ».'));
          return;
        }
        data.results.forEach(function(entry){
          if(!safeHref(entry.href)){ return; }
          var button = document.createElement('button');
          button.type = 'button';
          button.className = 'search-result';
          var name = document.createElement('span');
          name.textContent = entry.label || '';
          var keyword = document.createElement('small');
          keyword.textContent = String(entry.keywords || '').split(' ')[0] || '';
          button.appendChild(name);
          button.appendChild(keyword);
          button.addEventListener('click', function(){
            window.location.href = entry.href;
            results.hidden = true;
            search.blur();
          });
          results.appendChild(button);
        });
        if(!results.children.length){
          results.appendChild(message('Aucun résultat pour « ' + query + ' ».'));
        }
      }).catch(function(){
        if(currentRequest !== requestId){ return; }
        results.innerHTML = '';
        results.appendChild(message('Recherche indisponible : l’API n’a pas pu être chargée.'));
      });
    }

    search.addEventListener('input', function(){
      clearTimeout(timer);
      var query = search.value.toLowerCase().trim();
      if(!query){ clear(); return; }
      timer = setTimeout(function(){ run(query); }, 200);
    });
    search.addEventListener('focus', function(){
      if(search.value.trim()){ run(search.value.toLowerCase().trim()); }
    });
    search.addEventListener('keydown', function(event){
      var buttons = results.querySelectorAll('button');
      if(event.key === 'ArrowDown' && buttons.length){
        event.preventDefault();
        buttons[0].focus();
      }
    });
    document.addEventListener('pointerdown', function(event){
      if(!event.target.closest('.top-search')){ results.hidden = true; }
    });
  }

  /* ---------- Onglets (indicateur glissant + animation) ---------- */
  function initTabs(){
    var tabList = document.querySelector('[data-tabs]');
    if(!tabList){ return; }
    var indicator = tabList.querySelector('.tab-indicator');
    var buttons = tabList.querySelectorAll('button[data-tab]');

    function moveIndicator(button){
      if(!indicator || !button){ return; }
      indicator.style.width = button.offsetWidth + 'px';
      indicator.style.transform = 'translateX(' + button.offsetLeft + 'px)';
    }

    function activate(button){
      if(!button){ return; }
      buttons.forEach(function(item){ item.classList.remove('active'); });
      button.classList.add('active');
      moveIndicator(button);
      var panelId = button.getAttribute('data-tab');
      document.querySelectorAll('.tab-panel').forEach(function(panel){
        var active = panel.getAttribute('data-panel') === panelId;
        panel.hidden = !active;
        panel.classList.remove('tab-enter');
        if(active){
          void panel.offsetWidth;
          panel.classList.add('tab-enter');
        }
      });
    }

    buttons.forEach(function(button){
      button.addEventListener('click', function(){ activate(button); });
    });
    tabList.addEventListener('keydown', function(event){
      var items = Array.prototype.slice.call(buttons);
      var index = items.findIndex(function(button){ return button.classList.contains('active'); });
      if(event.key === 'ArrowRight' && index < items.length - 1){
        event.preventDefault();
        activate(items[index + 1]);
        items[index + 1].focus();
      }
      if(event.key === 'ArrowLeft' && index > 0){
        event.preventDefault();
        activate(items[index - 1]);
        items[index - 1].focus();
      }
    });

    var active = tabList.querySelector('button.active') || buttons[0];
    if(active){ activate(active); }
    window.addEventListener('resize', function(){ moveIndicator(tabList.querySelector('button.active')); });
  }

  /* ---------- Modale ---------- */
  function openModal(id){
    var overlay = document.getElementById(id);
    if(overlay){ overlay.classList.add('open'); }
  }

  function closeModal(id){
    var overlay = document.getElementById(id);
    if(overlay){ overlay.classList.remove('open'); }
  }

  /* ---------- Toast ---------- */
  function toast(message, type){
    type = type || 'info';
    var wrap = document.getElementById('toast-wrap');
    if(!wrap){
      wrap = document.createElement('div');
      wrap.id = 'toast-wrap';
      wrap.style.cssText = 'position:fixed;bottom:24px;right:24px;z-index:200;display:flex;flex-direction:column;gap:8px';
      document.body.appendChild(wrap);
    }
    var node = document.createElement('div');
    var background = type === 'success' ? 'var(--green)' : type === 'danger' ? 'var(--red)' : type === 'warning' ? 'var(--amber)' : 'var(--accent)';
    node.style.cssText = 'background:' + background + ';color:#fff;padding:12px 18px;border-radius:var(--r-md);box-shadow:var(--shadow-lg);font-size:14px;max-width:340px;animation:toast-in .25s ease';
    node.textContent = message;
    wrap.appendChild(node);
    setTimeout(function(){
      node.style.transition = 'opacity .3s,transform .3s';
      node.style.opacity = '0';
      node.style.transform = 'translateY(-8px)';
      setTimeout(function(){ node.remove(); }, 300);
    }, 3200);
  }

  /* ---------- Init global ---------- */
  function init(){
    initTheme();
    initSearch();
    initTabs();
    document.querySelectorAll('[data-theme-toggle]').forEach(function(button){
      button.addEventListener('click', toggleTheme);
    });
    document.querySelectorAll('[data-open-modal]').forEach(function(button){
      button.addEventListener('click', function(){ openModal(button.getAttribute('data-open-modal')); });
    });
    document.querySelectorAll('[data-close-modal]').forEach(function(button){
      button.addEventListener('click', function(){ closeModal(button.getAttribute('data-close-modal')); });
    });
  }

  DATAMINING.toggleTheme = toggleTheme;
  DATAMINING.openModal = openModal;
  DATAMINING.closeModal = closeModal;
  DATAMINING.toast = toast;

  if(document.readyState === 'loading'){
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})(window);
