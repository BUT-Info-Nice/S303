/* Client-side router: JavaScript views, static assets, PHP JSON API only. */
(function (window, document) {
  'use strict';

  var routes = {
    '/': '/assets/js/views/home.js',
    '/offres': '/assets/js/views/offres.js',
    '/serveurs': '/assets/js/views/serveurs.js',
    '/domaines': '/assets/js/views/domaines.js',
    '/docs': '/assets/js/views/docs.js',
    '/contact': '/assets/js/views/contact.js',
    '/espace-client': '/assets/js/views/login.js',
    '/espace-client/tableau-de-bord': '/assets/js/views/dashboard.js',
  };
  var aliases = {
    '/index.html': '/', '/offres.html': '/offres', '/serveurs.html': '/serveurs',
    '/domaines.html': '/domaines', '/docs.html': '/docs', '/contact.html': '/contact',
    '/client/login.html': '/espace-client',
    '/client/dashboard.html': '/espace-client/tableau-de-bord',
  };
  var activeRequest = 0;
  var root = document.documentElement;

  function canonicalPath(path) {
    var pathname = path.split(/[?#]/, 1)[0];
    return aliases[pathname] || pathname.replace(/\/$/, '') || '/';
  }

  function loadView(path, requestId) {
    var view = window.SAEViews && window.SAEViews[path];
    if (view) return Promise.resolve(view);
    return new Promise(function (resolve, reject) {
      var script = document.createElement('script');
      script.src = routes[path];
      script.onload = function () {
        if (requestId !== activeRequest) return resolve(null);
        var loaded = window.SAEViews && window.SAEViews[path];
        if (loaded) resolve(loaded);
        else reject(new Error('Vue absente : ' + path));
      };
      script.onerror = function () { reject(new Error('Vue indisponible : ' + path)); };
      document.head.appendChild(script);
    });
  }

  function runScripts(scripts, requestId) {
    return scripts.reduce(function (chain, item) {
      return chain.then(function () {
        if (requestId !== activeRequest) return;
        var script = document.createElement('script');
        if (item.src) {
          script.src = item.src;
          return new Promise(function (resolve, reject) {
            script.onload = resolve;
            script.onerror = function () { reject(new Error('Script indisponible : ' + item.src)); };
            document.body.appendChild(script);
          });
        }
        script.textContent = item.code || '';
        document.body.appendChild(script);
        script.remove();
      });
    }, Promise.resolve());
  }

  function setFailure() {
    document.title = 'Page indisponible — DataMining';
    document.body.innerHTML = '<main class="layout" tabindex="-1"><section class="card" ' +
      'role="alert"><div class="c-body"><h1>Page introuvable</h1>' +
      '<p>Cette page n’existe pas ou n’est pas disponible.</p>' +
      '<a class="btn btn-primary" href="/">Retour à l’accueil</a></div></section></main>';
    var main = document.querySelector('main');
    if (main) main.focus({ preventScroll: true });
  }

  function render(path, view, requestId) {
    if (!view || requestId !== activeRequest) return Promise.resolve();
    document.body.innerHTML = view.html;
    if (view.bodyAttributes) {
      var holder = document.createElement('div');
      holder.innerHTML = '<body ' + view.bodyAttributes + '></body>';
      Array.prototype.slice.call(holder.firstChild.attributes).forEach(function (attribute) {
        document.body.setAttribute(attribute.name, attribute.value);
      });
    }
    document.title = view.title || 'DataMining';
    root.setAttribute('lang', 'fr');
    root.setAttribute('data-theme', window.localStorage.getItem('dm-theme') || 'light');
    return runScripts(view.scripts || [], requestId).then(function () {
      if (requestId !== activeRequest) return;
      var main = document.querySelector('main');
      if (main) {
        main.setAttribute('tabindex', '-1');
        main.focus({ preventScroll: true });
      }
      var hash = window.location.hash.slice(1);
      if (hash) {
        var target = document.getElementById(decodeURIComponent(hash));
        if (target) target.scrollIntoView();
      } else {
        window.scrollTo(0, 0);
      }
      root.removeAttribute('data-route-loading');
      window.dispatchEvent(new CustomEvent('sae:routechange', { detail: { path: path } }));
    });
  }

  function navigate(path, addHistory) {
    var requested = new URL(path, window.location.origin);
    var canonical = canonicalPath(requested.pathname);
    var address = canonical + requested.search + requested.hash;
    var viewScript = routes[canonical];
    if (!viewScript) {
      activeRequest++;
      root.removeAttribute('data-route-loading');
      if (addHistory) window.history.pushState({}, '', address);
      setFailure();
      return Promise.resolve();
    }
    if (addHistory) window.history.pushState({}, '', address);
    else if (window.location.pathname !== canonical) window.history.replaceState({}, '', address);
    var requestId = ++activeRequest;
    root.setAttribute('data-route-loading', 'true');
    return loadView(canonical, requestId)
      .then(function (view) { return render(canonical, view, requestId); })
      .catch(function () {
        if (requestId === activeRequest) {
          root.removeAttribute('data-route-loading');
          setFailure();
        }
      });
  }

  window.SAERouter = {
    navigate: function (path) { return navigate(path, true); },
    canonicalPath: canonicalPath,
  };

  document.addEventListener('click', function (event) {
    if (event.defaultPrevented || event.button !== 0 || event.metaKey || event.ctrlKey ||
        event.shiftKey || event.altKey) return;
    var link = event.target.closest('a[href]');
    if (!link || link.target || link.hasAttribute('download')) return;
    var url = new URL(link.href, window.location.href);
    if (url.origin !== window.location.origin) return;
    var nextPath = canonicalPath(url.pathname);
    if (!routes[nextPath]) return;
    event.preventDefault();
    if (nextPath === canonicalPath(window.location.pathname) && url.hash) {
      window.history.pushState({}, '', nextPath + url.search + url.hash);
      var anchor = document.getElementById(decodeURIComponent(url.hash.slice(1)));
      if (anchor) anchor.scrollIntoView();
      return;
    }
    navigate(url.pathname + url.search + url.hash, true);
  });

  window.addEventListener('popstate', function () {
    navigate(window.location.pathname + window.location.search + window.location.hash, false);
  });

  var initialPath = canonicalPath(window.location.pathname);
  if (routes[initialPath] && initialPath !== window.location.pathname) {
    window.history.replaceState({}, '', initialPath + window.location.search + window.location.hash);
  }
  if (routes[initialPath]) navigate(initialPath, false);
  else setFailure();
})(window, document);
