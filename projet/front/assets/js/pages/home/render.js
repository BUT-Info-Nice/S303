/* Shared home page namespace. Modules are loaded by home.js. */
(function (window) {
  'use strict';
  var H = (window.SAEHome = window.SAEHome || {});

  function bindClientOfferAction(link, offerId) {
    var status = H.el('span', 'sr-only');
    status.setAttribute('role', 'status');
    link.parentNode.appendChild(status);
    var originalLabel = link.textContent;
    link.addEventListener('click', function (event) {
      event.preventDefault();
      if (link.getAttribute('aria-disabled') === 'true') return;
      link.setAttribute('aria-disabled', 'true');
      link.textContent = 'Vérification…';
      status.textContent = '';
      H.api.auth.me().then(function () {
        return H.api.cart.add(offerId, {});
      }).then(function () {
        window.location.assign('/espace-client/commande');
      }).catch(function (error) {
        if (H.api.error.isUnauthorized(error)) {
          window.location.assign('/espace-client');
          return;
        }
        link.removeAttribute('aria-disabled');
        link.textContent = originalLabel;
        status.className = 'offer-action-error';
        status.textContent = 'Impossible d’ajouter cette offre au panier : ' + H.api.error.message(error);
      });
    });
  }

  H.render = function (offers) {
    if (!H.grid) {
      return;
    }
    H.grid.innerHTML = '';

    if (!offers.length) {
      H.grid.appendChild(
        H.el('div', 'alert alert-warning', 'Aucune offre mise en avant disponible.'),
      );
      return;
    }

    offers.forEach(function (offer) {
      var card = H.el('div', 'card offer-card' + (offer.featured ? ' featured' : ''));
      var body = H.el('div', 'c-body');
      var heading = H.el('div', 'c-heading');
      heading.appendChild(
        H.el('div', 'tier' + (offer.type === 'serveur' ? ' tier-server' : ''), offer.tier),
      );
      if (offer.featured) {
        heading.appendChild(H.recommendedBadge());
      }
      body.appendChild(heading);
      body.appendChild(H.el('div', 'name', offer.name));

      var price = H.el('div', 'price num', offer.price + ' ');
      price.appendChild(H.el('small', '', offer.unit));
      body.appendChild(price);

      var list = H.el('ul');
      offer.features.forEach(function (feature) {
        var item = H.el('li');
        item.appendChild(H.checkIcon());
        item.appendChild(H.el('span', '', feature));
        list.appendChild(item);
      });
      body.appendChild(list);
      card.appendChild(body);

      var foot = H.el('div', 'c-foot');
      var link = H.el(
        'a',
        'btn ' + (offer.featured ? 'btn-primary' : 'btn-secondary') + ' btn-md',
        offer.cta,
      );
      link.href = offer.href;
      foot.appendChild(link);
      if (offer.type !== 'serveur') bindClientOfferAction(link, offer.id);
      card.appendChild(foot);
      H.grid.appendChild(card);
    });
  };

  H.updateTariffTable = function (offers) {
    var body = document.getElementById('tariff-body');
    if (!body) {
      return;
    }

    var comparable = offers.filter(function (offer) {
      return offer.type === 'espace' || offer.type === 'serveur';
    });
    if (!comparable.length) {
      H.showTableMessage('Aucune offre comparable disponible.');
      return;
    }

    body.innerHTML = '';

    function addCell(row, text, className) {
      var cell = H.el('td', className || '', text);
      row.appendChild(cell);
      return cell;
    }

    comparable.forEach(function (raw) {
      var featured = raw.featured === 1 || raw.featured === '1' || raw.featured === true;
      var row = H.el('tr');
      row.setAttribute('data-offer', raw.id);
      if (featured) {
        row.className = 'current';
      }

      var nameCell = H.el('td');
      nameCell.appendChild(H.el('b', '', raw.nom || raw.name || raw.id));
      if (featured) {
        nameCell.appendChild(document.createTextNode(' '));
        nameCell.appendChild(H.recommendedBadge());
      }
      row.appendChild(nameCell);

      if (raw.type === 'espace') {
        addCell(row, Number(raw.espace_mo) > 0 ? H.formatNumber(raw.espace_mo) + ' Mo' : '—');
        addCell(row, H.formatNumber(raw.courriels), 'num-col');
        addCell(row, H.formatNumber(raw.bases), 'num-col');
      } else {
        addCell(row, 'Serveur dédié');
        addCell(row, '—', 'num-col');
        addCell(row, '—', 'num-col');
      }

      var priceCell = addCell(row, '', 'num-col');
      priceCell.appendChild(document.createTextNode(H.formatNumber(raw.prix_ht) + ' '));
      priceCell.appendChild(H.el('small', '', H.periodLabel(raw)));

      var actionCell = H.el('td', 'center');
      var action = H.el(
        'a',
        'btn ' + (featured ? 'btn-primary' : 'btn-secondary') + ' btn-sm',
        raw.type === 'serveur' ? 'Configurer' : 'Choisir',
      );
      action.href = raw.type === 'serveur' ? 'serveurs.html' : 'client/login.html';
      actionCell.appendChild(action);
      if (raw.type !== 'serveur') bindClientOfferAction(action, raw.id);
      row.appendChild(actionCell);
      body.appendChild(row);
    });
  };
})(window);
