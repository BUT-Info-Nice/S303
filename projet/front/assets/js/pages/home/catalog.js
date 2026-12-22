/* Shared home page namespace. Modules are loaded by home.js. */
(function (window) {
  'use strict';
  var H = (window.SAEHome = window.SAEHome || {});
  H.updateStats = function (offers) {
    var spaces = offers.filter(function (offer) {
      return offer.type === 'espace';
    });
    var servers = offers.filter(function (offer) {
      return offer.type === 'serveur';
    });
    var sizes = spaces
      .map(function (offer) {
        return Number(offer.espace_mo);
      })
      .filter(function (size) {
        return Number.isFinite(size) && size > 0;
      });

    H.setText('stat-space-count', spaces.length);
    H.setText('stat-server-count', servers.length);
    H.setText(
      'stat-space-range',
      sizes.length
        ? 'De ' + Math.min.apply(null, sizes) + ' Mo à ' + Math.max.apply(null, sizes) + ' Mo'
        : '—',
    );
    H.setText(
      'stat-server-names',
      servers.length
        ? servers
            .map(function (offer) {
              return offer.nom || offer.name || offer.id;
            })
            .join(' · ')
        : '—',
    );
    H.setStatsStatus('', false);
  };

  H.updateOfferPrices = function (offers) {
    document.querySelectorAll('[data-offer-price]').forEach(function (node) {
      var id = node.getAttribute('data-offer-price');
      var offer = offers.find(function (item) {
        return item.id === id;
      });
      node.textContent = offer
        ? H.formatNumber(offer.prix_ht) + ' ' + H.periodLabel(offer)
        : 'Indisponible';
    });
  };

  H.normalizeOffer = function (raw) {
    var features = [];

    if (raw.type === 'espace') {
      if (Number(raw.espace_mo) > 0) {
        features.push(H.formatNumber(raw.espace_mo) + " Mo d'espace web");
      }
      if (Number(raw.courriels) > 0) {
        features.push(H.formatNumber(raw.courriels) + ' adresses courriel');
      }
      if (Number(raw.bases) > 0) {
        features.push(
          H.formatNumber(raw.bases) +
            ' base' +
            (Number(raw.bases) > 1 ? 's' : '') +
            ' MySQL/PostgreSQL',
        );
      }
    } else if (raw.type === 'serveur') {
      if (Number(raw.cpus) > 0 && Number(raw.ram_go) > 0) {
        features.push(H.formatNumber(raw.cpus) + ' cœurs / ' + H.formatNumber(raw.ram_go) + ' Go');
      }
      if (Number(raw.stockage_go) > 0) {
        features.push(H.formatNumber(raw.stockage_go) + ' Go SSD');
      }
    }

    if (raw.description) {
      features.push(raw.description);
    }
    if (!features.length) {
      features.push('Caractéristiques non renseignées.');
    }

    return {
      id: raw.id,
      type: raw.type,
      tier:
        raw.type === 'espace'
          ? 'Hébergement web'
          : raw.type === 'serveur'
            ? 'Serveur dédié'
            : 'Service',
      name: raw.nom || raw.name || raw.id,
      price: H.formatNumber(raw.prix_ht),
      unit: H.periodLabel(raw),
      featured: raw.featured === 1 || raw.featured === '1' || raw.featured === true,
      features: features,
      cta: raw.type === 'serveur' ? 'Configurer' : 'Choisir',
      href: raw.type === 'serveur' ? 'serveurs.html' : 'client/login.html',
    };
  };

  H.checkIcon = function () {
    var svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
    svg.setAttribute('class', 'icon icon-sm');
    svg.setAttribute('viewBox', '0 0 24 24');
    svg.setAttribute('fill', 'none');
    svg.setAttribute('stroke', 'var(--green)');
    svg.setAttribute('stroke-width', '2');
    svg.setAttribute('stroke-linecap', 'round');
    svg.setAttribute('stroke-linejoin', 'round');
    svg.setAttribute('aria-hidden', 'true');
    ['M22 11.08V12a10 10 0 1 1-5.93-9.14', 'm9 11 3 3L22 4'].forEach(function (d) {
      var path = document.createElementNS('http://www.w3.org/2000/svg', 'path');
      path.setAttribute('d', d);
      svg.appendChild(path);
    });
    return svg;
  };

  H.recommendedBadge = function () {
    var badge = H.el('span', 'badge badge-primary');
    badge.appendChild(H.el('span', 'dot'));
    badge.appendChild(document.createTextNode('Recommandée'));
    return badge;
  };
})(window);
