/* Shared global application namespace. */
(function (window) {
  'use strict';
  var A = (window.SAEApp = window.SAEApp || {});
  A.init = function () {
    A.initTheme();
    A.initSearch();
    A.initTabs();
    document.querySelectorAll('[data-theme-toggle]').forEach(function (button) {
      button.addEventListener('click', A.toggleTheme);
    });
    document.querySelectorAll('[data-open-modal]').forEach(function (button) {
      button.addEventListener('click', function () {
        A.openModal(button.getAttribute('data-open-modal'));
      });
    });
    document.querySelectorAll('[data-close-modal]').forEach(function (button) {
      button.addEventListener('click', function () {
        A.closeModal(button.getAttribute('data-close-modal'));
      });
    });
  };
})(window);
