/* Browser entry point and stable global API. */
(function (window) {
  'use strict';
  var A = (window.SAEApp = window.SAEApp || {});
  var DATAMINING = (window.DATAMINING = window.DATAMINING || {});
  DATAMINING.toggleTheme = A.toggleTheme;
  DATAMINING.openModal = A.openModal;
  DATAMINING.closeModal = A.closeModal;
  DATAMINING.toast = A.toast;
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', A.init);
  } else {
    A.init();
  }
})(window);
