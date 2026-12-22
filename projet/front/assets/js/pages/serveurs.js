/* serveurs.js — Catalogue des serveurs dédiés exclusivement depuis l'API */
(function () {
  'use strict';

  var api = window.API;
  var grid = document.getElementById('servers-grid');
  var modal = document.getElementById('server-config-modal');

  function el(tag, className, text) {
    var node = document.createElement(tag);
    if (className) {
      node.className = className;
    }
    if (text !== undefined) {
      node.textContent = text;
    }
    return node;
  }

  function formatNumber(value) {
    if (value === null || value === undefined || value === '') {
      return 'Non renseigné';
    }
    var number = Number(value);
    return Number.isFinite(number)
      ? number.toLocaleString('fr-FR', { maximumFractionDigits: 2 })
      : 'Non renseigné';
  }

  function periodLabel(offer) {
    if (offer.periode === 'annuel') {
      return '€ HT/an';
    }
    if (offer.periode === 'mensuel') {
      return '€ HT/mois';
    }
    return '€ HT';
  }

  function spec(label, value) {
    var item = el('div');
    item.appendChild(el('span', '', label));
    item.appendChild(el('span', 'num', value));
    return item;
  }

  function recommendedBadge() {
    var badge = el('span', 'badge badge-primary');
    badge.appendChild(el('span', 'dot'));
    badge.appendChild(document.createTextNode('Recommandée'));
    return badge;
  }

  function render(offers) {
    if (!grid) {
      return;
    }
    grid.innerHTML = '';

    if (!offers.length) {
      grid.appendChild(
        el('div', 'alert alert-warning', 'Aucun serveur dédié disponible actuellement.'),
      );
      return;
    }

    offers.forEach(function (offer) {
      var featured = offer.featured === 1 || offer.featured === '1' || offer.featured === true;
      var card = el('div', 'card offer-card' + (featured ? ' featured' : ''));
      var body = el('div', 'c-body');
      var heading = el('div', 'c-heading');
      heading.appendChild(el('div', 'tier tier-server', 'Serveur dédié'));
      if (featured) {
        heading.appendChild(recommendedBadge());
      }
      body.appendChild(heading);
      body.appendChild(el('div', 'name', offer.nom || offer.name || offer.id));

      var price = el('div', 'price num', formatNumber(offer.prix_ht) + ' ');
      price.appendChild(el('small', '', periodLabel(offer)));
      body.appendChild(price);

      var specs = el('div', 'server-spec');
      specs.style.margin = '16px 0';
      specs.appendChild(
        spec('Cœurs', Number(offer.cpus) > 0 ? formatNumber(offer.cpus) : 'Non renseigné'),
      );
      specs.appendChild(
        spec(
          'RAM',
          Number(offer.ram_go) > 0 ? formatNumber(offer.ram_go) + ' Go' : 'Non renseigné',
        ),
      );
      specs.appendChild(
        spec(
          'Stockage',
          Number(offer.stockage_go) > 0
            ? formatNumber(offer.stockage_go) + ' Go SSD'
            : 'Non renseigné',
        ),
      );
      if (
        offer.bande_passante_gbps !== null &&
        offer.bande_passante_gbps !== undefined &&
        offer.bande_passante_gbps !== ''
      ) {
        specs.appendChild(
          spec('Bande passante', formatNumber(offer.bande_passante_gbps) + ' Gbps'),
        );
      }
      body.appendChild(specs);
      card.appendChild(body);

      var foot = el('div', 'c-foot');
      var button = el(
        'button',
        'btn ' + (featured ? 'btn-primary' : 'btn-secondary') + ' btn-md',
        'Configurer',
      );
      button.type = 'button';
      button.setAttribute('data-server-config', offer.id);
      button.setAttribute('data-server-name', offer.nom || offer.name || offer.id);
      foot.appendChild(button);
      card.appendChild(foot);
      grid.appendChild(card);
    });
  }

  function showError(message) {
    if (!grid) {
      return;
    }
    grid.innerHTML = '';
    var alert = el('div', 'alert alert-danger', message);
    alert.setAttribute('role', 'alert');
    grid.appendChild(alert);
  }

  function initModal() {
    if (!grid || !modal) {
      return;
    }
    grid.addEventListener('click', function (event) {
      var button = event.target.closest('[data-server-config]');
      if (!button) {
        return;
      }
      modal.querySelectorAll('[data-server-name]').forEach(function (node) {
        node.textContent = button.getAttribute('data-server-name') || 'ce serveur';
      });
      if (window.DATAMINING && window.DATAMINING.openModal) {
        window.DATAMINING.openModal('server-config-modal');
      }
    });
    modal.addEventListener('click', function (event) {
      if (event.target === modal && window.DATAMINING && window.DATAMINING.closeModal) {
        window.DATAMINING.closeModal('server-config-modal');
      }
    });
    document.addEventListener('keydown', function (event) {
      if (event.key === 'Escape' && window.DATAMINING && window.DATAMINING.closeModal) {
        window.DATAMINING.closeModal('server-config-modal');
      }
    });
  }

  function loadServers() {
    api.offers
      .byType('serveur')
      .then(render)
      .catch(function (error) {
        api.error.report(error);
        showError('Impossible de charger les serveurs dédiés depuis l’API.');
      });
  }

  initModal();
  loadServers();
})();
