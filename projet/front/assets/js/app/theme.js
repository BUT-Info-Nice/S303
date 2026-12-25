/* Shared global application namespace. */
(function (window) {
  'use strict';
  var A = (window.SAEApp = window.SAEApp || {});
  A.initTheme = function () {
    var saved = localStorage.getItem('dm-theme');
    if (saved) {
      document.documentElement.setAttribute('data-theme', saved);
    }
    A.syncThemeButtons();
  };

  A.toggleTheme = function () {
    var current = document.documentElement.getAttribute('data-theme') || 'light';
    var next = current === 'light' ? 'dark' : 'light';
    document.documentElement.setAttribute('data-theme', next);
    localStorage.setItem('dm-theme', next);
    A.syncThemeButtons();
  };

  A.syncThemeButtons = function () {
    var current = document.documentElement.getAttribute('data-theme') || 'light';
    document.querySelectorAll('[data-theme-toggle]').forEach(function (button) {
      var sun = button.querySelector('#icon-sun, .icon-sun');
      var moon = button.querySelector('#icon-moon, .icon-moon');
      var label = button.querySelector('.theme-label');
      if (sun && moon) {
        sun.style.display = current === 'light' ? 'inline' : 'none';
        moon.style.display = current === 'dark' ? 'inline' : 'none';
      }
      if (label) {
        label.textContent = current === 'dark' ? 'Mode jour' : 'Mode nuit';
      }
    });
  };

  /* ---------- Recherche globale via l'API ---------- */
})(window);
