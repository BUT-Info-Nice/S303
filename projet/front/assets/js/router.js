/* Client-side router: JavaScript views, static assets, PHP JSON API only. */
(function (window, document) {
  'use strict';

  var routes = {
    '/': '/assets/js/views/home.js',
    '/offres': '/assets/js/views/offres.js?v=semantic-headings-1',
    '/serveurs': '/assets/js/views/serveurs.js?v=semantic-headings-1',
    '/domaines': '/assets/js/views/domaines.js?v=semantic-headings-1',
    '/docs': '/assets/js/views/docs.js',
    '/contact': '/assets/js/views/contact.js',
    '/espace-client': '/assets/js/views/login.js',
    '/espace-client/tableau-de-bord': '/assets/js/views/dashboard.js?v=notification-center-filters-2',
    '/espace-client/commande': '/assets/js/views/checkout.js?v=cart-actions-1',
    '/inscription': '/assets/js/views/register.js',
  };
  var aliases = {
    '/index.html': '/', '/offres.html': '/offres', '/serveurs.html': '/serveurs',
    '/domaines.html': '/domaines', '/docs.html': '/docs', '/contact.html': '/contact',
    '/client/login.html': '/espace-client',
    '/client/dashboard.html': '/espace-client/tableau-de-bord',
    '/client/checkout.html': '/espace-client/commande',
    '/client/register.html': '/inscription',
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
    var destinations = [
      { path: '/', title: 'Accueil', description: 'Revenir à la présentation de DataMining.' },
      { path: '/offres', title: 'Offres', description: 'Comparer les offres et les tarifs.' },
      { path: '/serveurs', title: 'Serveurs', description: 'Découvrir les serveurs dédiés.' },
      { path: '/domaines', title: 'Domaines', description: 'Vérifier un nom de domaine et les tarifs.' },
      { path: '/docs', title: 'Documentation', description: 'Consulter les guides et la référence.' },
      { path: '/contact', title: 'Contact et support', description: 'Trouver de l’aide ou écrire au support.' },
      { path: '/espace-client', title: 'Espace client', description: 'Se connecter au compte client.' },
    ];
    document.title = 'Page introuvable — DataMining';
    var robotsMeta = document.querySelector('meta[name="robots"]');
    if (!robotsMeta) {
      robotsMeta = document.createElement('meta');
      robotsMeta.name = 'robots';
      robotsMeta.content = 'noindex, follow';
      robotsMeta.setAttribute('data-router-notfound', 'true');
      document.head.appendChild(robotsMeta);
    }
    document.body.innerHTML =
      '<header class="topbar"><div class="topbar-inner">' +
      '<a class="brand" href="/" aria-label="DataMining — Accueil">' +
      '<span class="mono">DM</span><span class="brand-copy"><b>DataMining</b>' +
      '<span>Société de Data Mining</span></span></a>' +
      '<nav class="primary-nav" aria-label="Navigation principale">' +
      '<a href="/offres">Offres</a><a href="/serveurs">Serveurs</a>' +
      '<a href="/domaines">Domaines</a><a href="/docs">Docs</a>' +
      '<a href="/contact">Contact</a><a href="/admin" class="btn btn-secondary btn-sm nav-admin">' +
      'Administration</a><a href="/espace-client" ' +
      'class="btn btn-primary btn-sm nav-client">Espace client</a></nav></div></header>' +
      '<main class="layout not-found-page" tabindex="-1">' +
      '<div class="breadcrumb"><a href="/">Accueil</a><span class="sep">/</span>' +
      '<span class="crumb-current">Page introuvable</span></div>' +
      '<section class="card not-found-card" aria-labelledby="not-found-title">' +
      '<div class="c-body"><span class="not-found-code">ERREUR 404</span>' +
      '<h1 id="not-found-title">Page introuvable</h1>' +
      '<p class="muted">L’adresse a peut-être changé ou le lien est incomplet. ' +
      'Essayez une recherche ou choisissez une destination ci-dessous.</p>' +
      '<form class="not-found-search" id="not-found-search" role="search">' +
      '<label for="not-found-query">Rechercher sur le site</label>' +
      '<div class="not-found-search-controls"><input class="input" type="search" ' +
      'id="not-found-query" name="q" placeholder="Ex. domaine, serveur, documentation" ' +
      'autocomplete="off"><button class="btn btn-primary" type="submit">Rechercher</button></div>' +
      '</form><div id="not-found-results" class="not-found-results" role="status" ' +
      'aria-live="polite" hidden></div></div></section>' +
      '<section class="not-found-next" aria-labelledby="not-found-next-title">' +
      '<div class="contact-section-heading"><h2 id="not-found-next-title">' +
      'Accès rapides</h2><p class="muted">Poursuivez vers une rubrique utile.</p></div>' +
      '<div class="not-found-links" id="not-found-links"></div>' +
      '<p class="not-found-support">Vous cherchiez une page précise ? ' +
      '<a href="mailto:support@dataminer.sae.fr?subject=Lien%20introuvable">Contactez le support</a>.</p>' +
      '</section></main><div data-site-footer data-root="."></div>';

    var links = document.getElementById('not-found-links');
    destinations.forEach(function (item) {
      var link = document.createElement('a');
      link.className = 'card not-found-link';
      link.href = item.path;
      var heading = document.createElement('b');
      heading.textContent = item.title;
      var description = document.createElement('small');
      description.textContent = item.description;
      link.append(heading, description);
      links.appendChild(link);
    });

    var form = document.getElementById('not-found-search');
    var input = document.getElementById('not-found-query');
    var results = document.getElementById('not-found-results');
    function searchDestinations(event) {
      if (event) event.preventDefault();
      var query = input.value.trim().toLocaleLowerCase('fr');
      results.innerHTML = '';
      results.hidden = true;
      if (!query) return;
      var matches = destinations.filter(function (item) {
        return (item.title + ' ' + item.description + ' ' + item.path)
          .toLocaleLowerCase('fr').includes(query);
      });
      results.hidden = false;
      if (!matches.length) {
        results.textContent = 'Aucun résultat trouvé. Essayez un autre terme ou utilisez les accès rapides.';
        return;
      }
      var list = document.createElement('ul');
      matches.forEach(function (item) {
        var entry = document.createElement('li');
        var link = document.createElement('a');
        link.href = item.path;
        link.textContent = item.title + ' — ' + item.description;
        entry.appendChild(link);
        list.appendChild(entry);
      });
      results.appendChild(list);
    }
    form.addEventListener('submit', searchDestinations);
    input.addEventListener('input', searchDestinations);
    var footerScript = document.createElement('script');
    footerScript.src = '/assets/js/components/site-shell.js?v=site-icons-notifications-1';
    document.body.appendChild(footerScript);
    var main = document.querySelector('main');
    if (main) main.focus({ preventScroll: true });
  }

  function render(path, view, requestId) {
    if (!view || requestId !== activeRequest) return Promise.resolve();
    var notFoundMeta = document.querySelector('meta[data-router-notfound]');
    if (notFoundMeta) notFoundMeta.remove();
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
