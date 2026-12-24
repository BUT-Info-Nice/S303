/* Shared global application namespace. */
(function (window) {
  'use strict';
  var A = (window.SAEApp = window.SAEApp || {});
  A.initTabs = function () {
    var tabList = document.querySelector('[data-tabs]');
    if (!tabList) {
      return;
    }
    var indicator = tabList.querySelector('.tab-indicator');
    var buttons = tabList.querySelectorAll('button[data-tab]');

    function moveIndicator(button) {
      if (!indicator || !button) {
        return;
      }
      indicator.style.width = button.offsetWidth + 'px';
      indicator.style.transform = 'translateX(' + button.offsetLeft + 'px)';
    }

    function activate(button) {
      if (!button) {
        return;
      }
      buttons.forEach(function (item) {
        item.classList.remove('active');
      });
      button.classList.add('active');
      moveIndicator(button);
      var panelId = button.getAttribute('data-tab');
      document.querySelectorAll('.tab-panel').forEach(function (panel) {
        var active = panel.getAttribute('data-panel') === panelId;
        panel.hidden = !active;
        panel.classList.remove('tab-enter');
        if (active) {
          void panel.offsetWidth;
          panel.classList.add('tab-enter');
        }
      });
    }

    buttons.forEach(function (button) {
      button.addEventListener('click', function () {
        activate(button);
      });
      button.addEventListener('pointerenter', function (event) {
        if (event.pointerType === 'mouse' || event.pointerType === 'pen') {
          moveIndicator(button);
        }
      });
      button.addEventListener('focus', function () {
        moveIndicator(button);
      });
    });
    tabList.addEventListener('pointerleave', function () {
      moveIndicator(tabList.querySelector('button.active'));
    });
    tabList.addEventListener('keydown', function (event) {
      var items = Array.prototype.slice.call(buttons);
      var index = items.findIndex(function (button) {
        return button.classList.contains('active');
      });
      if (event.key === 'ArrowRight' && index < items.length - 1) {
        event.preventDefault();
        activate(items[index + 1]);
        items[index + 1].focus();
      }
      if (event.key === 'ArrowLeft' && index > 0) {
        event.preventDefault();
        activate(items[index - 1]);
        items[index - 1].focus();
      }
    });

    var active = tabList.querySelector('button.active') || buttons[0];
    if (active) {
      activate(active);
    }
    window.addEventListener('resize', function () {
      moveIndicator(tabList.querySelector('button.active'));
    });
  };

  /* ---------- Modale ---------- */
})(window);
