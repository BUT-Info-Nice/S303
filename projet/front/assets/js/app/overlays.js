/* Shared global application namespace. */
(function (window) {
  'use strict';
  var A = (window.SAEApp = window.SAEApp || {});
  A.openModal = function (id) {
    var overlay = document.getElementById(id);
    if (overlay) {
      overlay.classList.add('open');
    }
  };

  A.closeModal = function (id) {
    var overlay = document.getElementById(id);
    if (overlay) {
      overlay.classList.remove('open');
    }
  };

  /* ---------- Toast ---------- */

  A.toast = function (message, type) {
    type = type || 'info';
    var wrap = document.getElementById('toast-wrap');
    if (!wrap) {
      wrap = document.createElement('div');
      wrap.id = 'toast-wrap';
      wrap.style.cssText =
        'position:fixed;bottom:24px;right:24px;z-index:200;display:flex;flex-direction:column;gap:8px';
      document.body.appendChild(wrap);
    }
    var node = document.createElement('div');
    var background =
      type === 'success'
        ? 'var(--green)'
        : type === 'danger'
          ? 'var(--red)'
          : type === 'warning'
            ? 'var(--amber)'
            : 'var(--accent)';
    node.style.cssText =
      'background:' +
      background +
      ';color:#fff;padding:12px 18px;border-radius:var(--r-md);box-shadow:var(--shadow-lg);font-size:14px;max-width:340px;animation:toast-in .25s ease';
    node.textContent = message;
    wrap.appendChild(node);
    setTimeout(function () {
      node.style.transition = 'opacity .3s,transform .3s';
      node.style.opacity = '0';
      node.style.transform = 'translateY(-8px)';
      setTimeout(function () {
        node.remove();
      }, 300);
    }, 3200);
  };

  /* ---------- Init global ---------- */
})(window);
