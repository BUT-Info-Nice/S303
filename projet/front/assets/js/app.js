/* =====================================================================
   app.js — Interactions globales du front-end
   Thème clair/sombre, recherche globale, onglets, pagination, modale,
   toast. Tout est réutilisable sur toutes les pages.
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
    var cur = document.documentElement.getAttribute('data-theme') || 'light';
    var next = cur === 'dark' ? 'light' : 'dark';
    document.documentElement.setAttribute('data-theme', next);
    localStorage.setItem('dm-theme', next);
    syncThemeButtons();
  }
  function syncThemeButtons(){
    var cur = document.documentElement.getAttribute('data-theme') || 'light';
    document.querySelectorAll('[data-theme-toggle]').forEach(function(btn){
      var sun = btn.querySelector('#icon-sun, .icon-sun');
      var moon = btn.querySelector('#icon-moon, .icon-moon');
      var label = btn.querySelector('.theme-label');
      if(sun && moon){
        sun.style.display = cur === 'light' ? 'inline' : 'none';
        moon.style.display = cur === 'dark' ? 'inline' : 'none';
      }
      if(label){ label.textContent = cur === 'dark' ? 'Mode jour' : 'Mode nuit'; }
    });
  }

  /* ---------- Recherche globale ---------- */
  function initSearch(){
    var search = document.getElementById('global-search');
    var results = document.getElementById('search-results');
    if(!search || !results) return;
    var data = (DATAMINING.searchData) ? DATAMINING.searchData : [];

    function normalize(s){ return (s||'').toString().toLowerCase().trim(); }
    function render(q){
      var matches = q ? data.filter(function(item){
        return normalize(item.label + ' ' + (item.keywords||'')).indexOf(q) !== -1;
      }).slice(0,9) : [];
      results.innerHTML = '';
      if(!q){ results.hidden = true; return; }
      results.hidden = false;
      if(matches.length === 0){
        var empty = document.createElement('div');
        empty.className = 'search-empty';
        empty.textContent = 'Aucun résultat pour « ' + q + ' ».';
        results.appendChild(empty);
        return;
      }
      matches.forEach(function(entry){
        var b = document.createElement('button');
        b.type = 'button';
        b.className = 'search-result';
        var name = document.createElement('span'); name.textContent = entry.label;
        var kw = document.createElement('small'); kw.textContent = (entry.keywords||'').split(' ')[0] || '';
        b.appendChild(name); b.appendChild(kw);
        b.addEventListener('click', function(){
          if(entry.href){ window.location.href = entry.href; }
          results.hidden = true; search.blur();
        });
        results.appendChild(b);
      });
    }
    search.addEventListener('input', function(){ render(normalize(search.value)); });
    search.addEventListener('focus', function(){ if(search.value.trim()) render(normalize(search.value)); });
    search.addEventListener('keydown', function(e){
      var btns = results.querySelectorAll('button');
      if(e.key === 'ArrowDown' && btns.length){ e.preventDefault(); btns[0].focus(); }
    });
    document.addEventListener('pointerdown', function(e){
      if(!e.target.closest('.top-search')) results.hidden = true;
    });
  }

  /* ---------- Onglets (indicateur glissant + animation) ---------- */
  function initTabs(){
    var tabList = document.querySelector('[data-tabs]');
    if(!tabList) return;
    var indicator = tabList.querySelector('.tab-indicator');
    var buttons = tabList.querySelectorAll('button[data-tab]');
    function moveIndicator(btn){
      if(!indicator || !btn) return;
      indicator.style.width = btn.offsetWidth + 'px';
      indicator.style.transform = 'translateX(' + btn.offsetLeft + 'px)';
    }
    function activate(btn){
      buttons.forEach(function(b){ b.classList.remove('active'); });
      btn.classList.add('active');
      moveIndicator(btn);
      var panelId = btn.getAttribute('data-tab');
      document.querySelectorAll('.tab-panel').forEach(function(p){
        p.classList.remove('tab-enter');
        if(p.getAttribute('data-panel') === panelId){
          // ré-anime
          void p.offsetWidth;
          p.classList.add('tab-enter');
        }
      });
    }
    buttons.forEach(function(btn){
      btn.addEventListener('click', function(){ activate(btn); });
    });
    tabList.addEventListener('keydown', function(e){
      var btns = Array.prototype.slice.call(buttons);
      var idx = btns.findIndex(function(b){ return b.classList.contains('active'); });
      if(e.key === 'ArrowRight' && idx < btns.length-1){ e.preventDefault(); activate(btns[idx+1]); btns[idx+1].focus(); }
      if(e.key === 'ArrowLeft' && idx > 0){ e.preventDefault(); activate(btns[idx-1]); btns[idx-1].focus(); }
    });
    var active = tabList.querySelector('button.active') || buttons[0];
    if(active){ activate(active); }
    window.addEventListener('resize', function(){ moveIndicator(tabList.querySelector('button.active')); });
  }

  /* ---------- Pagination (simulation complète) ---------- */
  function initPagination(opts){
    opts = opts || {};
    var pg = document.getElementById('pg');
    if(!pg) return;
    var TOTAL = opts.total || 12;
    var current = opts.current || 1;
    var pgCur = document.getElementById('pg-cur');
    var pgTot = document.getElementById('pg-tot');
    if(pgTot) pgTot.textContent = TOTAL;

    var ICON = {
      superPrev:'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="m11 17-5-5 5-5"/><path d="m18 17-5-5 5-5"/></svg>',
      prev:'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="m15 18-6-6 6-6"/></svg>',
      next:'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="m9 18 6-6-6-6"/></svg>',
      superNext:'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="m6 17 5-5-5-5"/><path d="m13 17 5-5-5-5"/></svg>'
    };
    function makeArrow(cls, html, disabled){
      var a = document.createElement('a');
      a.className = 'arrow ' + cls;
      a.innerHTML = html;
      a.href = '#';
      if(disabled) a.classList.add('disabled');
      a.addEventListener('click', function(e){ e.preventDefault(); });
      return a;
    }
    function makeEllipsis(){
      var s = document.createElement('span'); s.className = 'ellipsis'; s.textContent = '…'; return s;
    }
    function render(){
      var win = [];
      for(var i = current-1; i <= current+1; i++){ if(i>=1 && i<=TOTAL) win.push(i); }
      if(win.indexOf(current) === -1) win.push(current);
      win.sort(function(a,b){return a-b;});

      var sp = makeArrow('super-prev', ICON.superPrev, current<=1); sp.dataset.goto = 'first'; sp.title = 'Première page';
      var pv = makeArrow('prev', ICON.prev, current<=1); pv.dataset.dir = '-1'; pv.title = 'Précédent';
      var nx = makeArrow('next', ICON.next, current>=TOTAL); nx.dataset.dir = '1'; nx.title = 'Suivant';
      var sn = makeArrow('super-next', ICON.superNext, current>=TOTAL); sn.dataset.goto = 'last'; sn.title = 'Dernière page';

      pg.innerHTML = '';
      pg.appendChild(sp); pg.appendChild(pv);
      if(win[0] !== 1) pg.appendChild(makeEllipsis());
      win.forEach(function(p){
        var a = document.createElement('a');
        a.textContent = p; a.href = '#';
        if(p === current){ a.classList.add('active'); a.style.cursor = 'default'; a.addEventListener('click', function(e){ e.preventDefault(); }); }
        else { a.addEventListener('click', function(e){ e.preventDefault(); current = p; render(); updateLabel(); }); }
        pg.appendChild(a);
      });
      if(win[win.length-1] !== TOTAL) pg.appendChild(makeEllipsis());
      pg.appendChild(nx); pg.appendChild(sn);

      if(opts.onChange) opts.onChange(current);
    }
    function updateLabel(){ if(pgCur) pgCur.textContent = current; }
    pg.addEventListener('click', function(e){
      var arrow = e.target.closest('.arrow');
      if(!arrow || arrow.classList.contains('disabled')) return;
      if(arrow.dataset.goto === 'first') current = 1;
      else if(arrow.dataset.goto === 'last') current = TOTAL;
      else if(arrow.dataset.dir){
        var next = current + parseInt(arrow.dataset.dir,10);
        if(next >= 1 && next <= TOTAL) current = next;
      }
      render(); updateLabel();
    });
    render(); updateLabel();
  }

  /* ---------- Modale ---------- */
  function openModal(id){ var o = document.getElementById(id); if(o) o.classList.add('open'); }
  function closeModal(id){ var o = document.getElementById(id); if(o) o.classList.remove('open'); }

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
    var t = document.createElement('div');
    var bg = type === 'success' ? 'var(--green)' : type === 'danger' ? 'var(--red)' : type === 'warning' ? 'var(--amber)' : 'var(--accent)';
    t.style.cssText = 'background:'+bg+';color:#fff;padding:12px 18px;border-radius:var(--r-md);box-shadow:var(--shadow-lg);font-size:14px;max-width:340px;animation:toast-in .25s ease';
    t.textContent = message;
    wrap.appendChild(t);
    setTimeout(function(){ t.style.transition='opacity .3s,transform .3s'; t.style.opacity='0'; t.style.transform='translateY(8px)'; setTimeout(function(){ t.remove(); },300); }, 3200);
  }

  /* ---------- Init global ---------- */
  function init(){
    initTheme();
    initSearch();
    initTabs();
    document.querySelectorAll('[data-theme-toggle]').forEach(function(btn){ btn.addEventListener('click', toggleTheme); });
    document.querySelectorAll('[data-open-modal]').forEach(function(btn){ btn.addEventListener('click', function(){ openModal(btn.getAttribute('data-open-modal')); }); });
    document.querySelectorAll('[data-close-modal]').forEach(function(btn){ btn.addEventListener('click', function(){ closeModal(btn.getAttribute('data-close-modal')); }); });
    document.querySelectorAll('[data-toast]').forEach(function(btn){ btn.addEventListener('click', function(){ toast(btn.getAttribute('data-toast'), btn.getAttribute('data-toast-type')); }); });
  }

  DATAMINING.toggleTheme = toggleTheme;
  DATAMINING.openModal = openModal;
  DATAMINING.closeModal = closeModal;
  DATAMINING.toast = toast;
  DATAMINING.initPagination = initPagination;

  if(document.readyState === 'loading'){ document.addEventListener('DOMContentLoaded', init); }
  else { init(); }
})(window);
