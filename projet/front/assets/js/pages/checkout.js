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
    var list = document.createElement('ul');
    rows.forEach(function (item) {
      var row = document.createElement('li');
      row.textContent = item.offre_id + ' — ' + item.qte + ' × ' + money(item.prix_ht) + ' HT';
      list.appendChild(row);
    });
    itemsNode.appendChild(list);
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
    });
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
