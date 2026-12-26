/* Checkout: cart, quote preview, simulated payment and confirmation. */
(function () {
  'use strict';
  var api = window.API;
  var itemsNode = document.getElementById('cart-items');
  var alertNode = document.getElementById('checkout-alert');
  var quotePanel = document.getElementById('quote-panel');
  var quoteDetails = document.getElementById('quote-details');
  var confirmation = document.getElementById('confirmation');
  var confirmationDetails = document.getElementById('confirmation-details');
  var offerSelect = document.getElementById('offer-select');
  var currency = new Intl.NumberFormat('fr-FR', { style: 'currency', currency: 'EUR' });

  function fail(error) {
    alertNode.textContent = api.error.message(error, 'Impossible de charger la commande.');
    alertNode.hidden = false;
  }
  function money(value) { return currency.format(Number(value || 0)); }
  function appendLine(parent, label, value) {
    var row = document.createElement('p');
    var strong = document.createElement('strong');
    strong.textContent = label + ' : ';
    row.append(strong, document.createTextNode(String(value)));
    parent.appendChild(row);
  }
  function renderCart(cart) {
    itemsNode.replaceChildren();
    var rows = Object.values(cart || {});
    if (!rows.length) { itemsNode.textContent = 'Votre panier est vide.'; return; }
    var table = document.createElement('table');
    table.className = 'checkout-cart-table';
    var head = document.createElement('thead');
    var headerRow = document.createElement('tr');
    ['Produit', 'Nb produits', 'Périodicité de paiement', 'Total HT', 'Action'].forEach(function (label) {
      var th = document.createElement('th');
      th.scope = 'col';
      th.textContent = label;
      headerRow.appendChild(th);
    });
    head.appendChild(headerRow);
    table.appendChild(head);
    var body = document.createElement('tbody');
    var total = 0;
    // Repli : la périodicité de la facture ne sert que si l'API n'en fournit pas
    // (chaque ligne porte désormais la sienne : mensuelle ou annuelle).
    var periodicityNode = document.getElementById('invoice-type');
    var fallbackPeriodicity = periodicityNode && periodicityNode.selectedOptions.length
      ? periodicityNode.selectedOptions[0].textContent : 'Ponctuelle';
    function linePeriodicity(item) {
      if (item.periode === 'annuel') { return 'Annuelle (12 mois)'; }
      if (item.periode === 'mensuel') { return 'Mensuelle'; }
      return fallbackPeriodicity;
    }
    Object.entries(cart || {}).forEach(function (entry) {
      var itemId = entry[0];
      var item = entry[1];
      var row = document.createElement('tr');
      var lineTotal = Number(item.qte || 0) * Number(item.prix_ht || 0);
      total += lineTotal;
      [item.offre_id, String(item.qte), linePeriodicity(item), money(lineTotal) + ' HT'].forEach(function (value) {
        var cell = document.createElement('td');
        cell.textContent = value;
        row.appendChild(cell);
      });
      var actionCell = document.createElement('td');
      var removeButton = document.createElement('button');
      removeButton.type = 'button';
      removeButton.className = 'checkout-remove-button';
      removeButton.setAttribute('aria-label', 'Supprimer ' + item.offre_id + ' du panier');
      removeButton.title = 'Supprimer ce produit';
      removeButton.innerHTML = '<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path d="M4 7h16M10 11v6m4-6v6M5 7l1 14h12l1-14M9 7V4h6v3"/></svg>';
      removeButton.addEventListener('click', function () {
        removeButton.disabled = true;
        api.cart.remove(itemId).then(renderCart).catch(function (error) {
          removeButton.disabled = false;
          fail(error);
        });
      });
      actionCell.appendChild(removeButton);
      row.appendChild(actionCell);
      body.appendChild(row);
    });
    table.appendChild(body);
    var foot = document.createElement('tfoot');
    var totalRow = document.createElement('tr');
    var totalLabel = document.createElement('th');
    totalLabel.scope = 'row';
    totalLabel.colSpan = 4;
    totalLabel.textContent = 'Total du panier';
    var totalCell = document.createElement('td');
    totalCell.textContent = money(total) + ' HT';
    totalRow.append(totalLabel, totalCell);
    foot.appendChild(totalRow);
    table.appendChild(foot);
    itemsNode.appendChild(table);
  }
  function loadCart() { return api.cart.get().then(renderCart); }
  function renderQuote(quote) {
    quoteDetails.replaceChildren();
    quote.items.forEach(function (item) {
      appendLine(quoteDetails, item.offre_id + ' × ' + item.qte, money(item.total_ht) + ' HT');
    });
    appendLine(quoteDetails, 'Total HT', money(quote.total_ht));
    appendLine(quoteDetails, 'TVA', money(quote.tva));
    appendLine(quoteDetails, 'Total TTC', money(quote.total_ttc));
    appendLine(quoteDetails, 'Note', quote.message);
    quotePanel.hidden = false;
  }
  function renderConfirmation(payload) {
    var order = payload.order;
    confirmationDetails.replaceChildren();
    appendLine(confirmationDetails, 'Référence', order.reference);
    appendLine(confirmationDetails, 'Total HT', money(order.total_ht));
    appendLine(confirmationDetails, 'Total TTC', money(order.total_ttc));
    appendLine(confirmationDetails, 'Statut de commande', order.statut);
    appendLine(confirmationDetails, 'Paiement', payload.message);
    if (payload.pdf_error) {
      appendLine(confirmationDetails, 'PDF', 'Non généré — ' + payload.pdf_error);
    }
    (payload.services || []).forEach(function (service) {
      appendLine(confirmationDetails, 'Service', service.nom + ' — ' + service.statut);
      (service.provisioning_credentials || []).forEach(function (credential) {
        if (credential.address && credential.password) {
          appendLine(confirmationDetails, 'Adresse de boîte mail', credential.address);
          if (credential.username) {
            appendLine(confirmationDetails, 'Identifiant de connexion au courrier', credential.username);
          }
          appendLine(confirmationDetails, 'Mot de passe initial (à conserver)', credential.password);
        }
        if (credential.account && credential.password) {
          // Cahier des charges §4.3 : le compte et l'espace d'hébergement sont
          // fournis au client avec leur login et leur mot de passe initial.
          appendLine(confirmationDetails, 'Compte d’hébergement (login)', credential.account);
          if (credential.sftp_host) {
            appendLine(confirmationDetails, 'Accès SFTP',
              'sftp://' + credential.account + '@' + credential.sftp_host + (credential.sftp_path || ''));
          }
          if (credential.document_root) {
            appendLine(confirmationDetails, 'Racine web publiée', credential.document_root);
          }
          appendLine(confirmationDetails, 'Mot de passe initial (à conserver)', credential.password);
        }
        if (credential.backup_account && credential.backup_password) {
          // Cahier des charges §3.1/§4.2 : l'espace de sauvegarde du client est
          // réservé au provisioning et livré avec son propre accès en lecture.
          appendLine(confirmationDetails, 'Sauvegardes — compte (lecture seule)',
            credential.backup_account);
          if (credential.backup_sftp_host) {
            appendLine(confirmationDetails, 'Accès SFTP aux sauvegardes',
              'sftp://' + credential.backup_account + '@' + credential.backup_sftp_host
              + (credential.backup_sftp_path || '/'));
          }
          if (credential.backup_path) {
            appendLine(confirmationDetails, 'Espace de sauvegarde', credential.backup_path);
          }
          if (credential.backup_retention_days) {
            appendLine(confirmationDetails, 'Conservation', credential.backup_retention_days + ' jours');
          }
          appendLine(confirmationDetails, 'Mot de passe des sauvegardes (à conserver)',
            credential.backup_password);
        }
      });
    });
    if (payload.provisioning_pending) {
      appendLine(confirmationDetails, 'Provisionnement', 'En attente : aucune boîte n’est confirmée comme créée. Les identifiants ne sont pas affichés.');
    } else if (payload.provisioning_mode !== 'system') {
      appendLine(confirmationDetails, 'Provisionnement', 'Mode simulation : aucune boîte réelle n’a été créée sur le serveur.');
    } else if ((payload.services || []).some(function (service) {
      return (service.provisioning_credentials || []).some(function (credential) {
        return Boolean((credential.address || credential.account) && credential.password)
          || Boolean(credential.backup_account && credential.backup_password);
      });
    })) {
      appendLine(confirmationDetails, 'Sécurité', 'Ces mots de passe initiaux ne seront affichés qu’à cette confirmation. Copiez-les dans un gestionnaire de mots de passe.');
    }
    if (payload.invoice) {
      appendLine(confirmationDetails, 'Facture', payload.invoice.numero + ' — ' + payload.invoice.statut + ' — ' + payload.invoice.type);
    }
    confirmation.hidden = false;
    quotePanel.hidden = true;
    document.getElementById('place-order').disabled = true;
  }

  api.offers.list().then(function (offers) {
    offers.forEach(function (offer) {
      var option = document.createElement('option');
      option.value = offer.id;
      option.textContent = offer.nom + ' — ' + money(offer.prix_ht) + ' HT';
      offerSelect.appendChild(option);
    });
  }).catch(fail);
  loadCart().catch(fail);
  document.getElementById('invoice-type').addEventListener('change', function () {
    loadCart().catch(fail);
  });
  document.getElementById('add-offer').addEventListener('click', function () {
    var offer = offerSelect.value;
    var options = offer === 'domaine' ? { extension: 'fr' } : (offer === 'mail-lot' ? { lot: 1000 } : {});
    api.cart.add(offer, options).then(loadCart).catch(fail);
  });
  document.getElementById('make-quote').addEventListener('click', function () {
    api.orders.quote().then(renderQuote).catch(fail);
  });
  document.getElementById('place-order').addEventListener('click', function (event) {
    var submitButton = event.currentTarget;
    submitButton.disabled = true;
    var invoiceTypeNode = document.getElementById('invoice-type');
    var invoiceType = invoiceTypeNode ? invoiceTypeNode.value : 'ponctuelle';
    api.orders.create(invoiceType).then(renderConfirmation).then(loadCart).catch(function (error) {
      submitButton.disabled = false;
      fail(error);
    });
  });
})();
