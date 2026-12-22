/* Shared global application namespace. */
(function (window) {
  'use strict';
  var A = (window.SAEApp = window.SAEApp || {});
  A.initSearch = function () {
    var search = document.getElementById('global-search');
    var results = document.getElementById('search-results');
    if (!search || !results) {
      return;
    }

    var timer = null;
    var requestId = 0;
    var api = window.API;

    function message(text, className) {
      var node = document.createElement('div');
      node.className = className || 'search-empty';
      node.textContent = text;
      return node;
    }

    function safeHref(href) {
      return (
        typeof href === 'string' &&
        ((href.charAt(0) === '/' && href.charAt(1) !== '/') || href.charAt(0) === '#')
      );
    }

    function clear() {
      requestId++;
      results.innerHTML = '';
      results.hidden = true;
    }

    function run(query) {
      clear();
      if (!query) {
        return;
      }

      var currentRequest = requestId;
      results.hidden = false;
      results.appendChild(message('Recherche…', 'muted'));

      api.search
        .list(query)
        .then(function (entries) {
          if (currentRequest !== requestId) {
            return;
          }
          results.innerHTML = '';
          if (!entries.length) {
            results.appendChild(message('Aucun résultat pour « ' + query + ' ».'));
            return;
          }
          entries.forEach(function (entry) {
            if (!safeHref(entry.href)) {
              return;
            }
            var button = document.createElement('button');
            button.type = 'button';
            button.className = 'search-result';
            var name = document.createElement('span');
            name.textContent = entry.label || '';
            var keyword = document.createElement('small');
            keyword.textContent = String(entry.keywords || '').split(' ')[0] || '';
            button.appendChild(name);
            button.appendChild(keyword);
            button.addEventListener('click', function () {
              if (window.SAERouter && entry.href.charAt(0) === '/') {
                window.SAERouter.navigate(entry.href);
              } else {
                window.location.href = entry.href;
              }
              results.hidden = true;
              search.blur();
            });
            results.appendChild(button);
          });
          if (!results.children.length) {
            results.appendChild(message('Aucun résultat pour « ' + query + ' ».'));
          }
        })
        .catch(function (error) {
          if (currentRequest !== requestId) {
            return;
          }
          api.error.report(error);
          results.innerHTML = '';
          results.appendChild(message('Recherche indisponible : l’API n’a pas pu être chargée.'));
        });
    }

    search.addEventListener('input', function () {
      clearTimeout(timer);
      var query = search.value.toLowerCase().trim();
      if (!query) {
        clear();
        return;
      }
      timer = setTimeout(function () {
        run(query);
      }, 200);
    });
    search.addEventListener('focus', function () {
      if (search.value.trim()) {
        run(search.value.toLowerCase().trim());
      }
    });
    search.addEventListener('keydown', function (event) {
      var buttons = results.querySelectorAll('button');
      if (event.key === 'ArrowDown' && buttons.length) {
        event.preventDefault();
        buttons[0].focus();
      }
    });
    document.addEventListener('pointerdown', function (event) {
      if (!event.target.closest('.top-search')) {
        results.hidden = true;
      }
    });
  };

  /* ---------- Onglets (indicateur glissant + animation) ---------- */
})(window);
