(function () {
  'use strict';
  var tokenInput = document.getElementById('admin-token');
  var body = document.getElementById('admin-invoices');
  var statusNode = document.getElementById('admin-status');
  var token = '';

  function request(path, data) {
    var options = { method: data ? 'POST' : 'GET', headers: { Accept: 'application/json', Authorization: 'Bearer ' + token } };
    if (data) { options.headers['Content-Type'] = 'application/json'; options.body = JSON.stringify(data); }
    return fetch('/api/' + path, options).then(function (response) {
      return response.json().then(function (payload) {
        if (!response.ok) throw new Error(payload.error || 'HTTP ' + response.status);
        return payload;
      });
    });
  }
  function cell(row, text) { var node = document.createElement('td'); node.textContent = String(text == null ? '' : text); row.appendChild(node); return node; }
  function statusCell(row, status) { var labels={payee:'Payée',impayee:'Impayée',en_attente:'En attente'};var tones={payee:'success',impayee:'danger',en_attente:'warning'};var td=document.createElement('td');var badge=document.createElement('span');badge.className='badge badge-'+(tones[status]||'neutral');var dot=document.createElement('span');dot.className='dot';dot.setAttribute('aria-hidden','true');badge.appendChild(dot);badge.appendChild(document.createTextNode(labels[status]||String(status).replace(/_/g,' ')));td.appendChild(badge);row.appendChild(td);return td; }
  function actionButton(parent, label, handler) {
    var button = document.createElement('button'); button.className = 'btn btn-secondary btn-sm'; button.type = 'button'; button.textContent = label;
    button.addEventListener('click', function () { button.disabled = true; Promise.resolve().then(handler).then(load).catch(function (e) { statusNode.textContent = e.message; }).finally(function () { button.disabled = false; }); });
    parent.appendChild(button); return button;
  }
  function render(invoices) {
    body.replaceChildren();
    invoices.forEach(function (invoice) {
      var row = document.createElement('tr');
      cell(row, invoice.numero); cell(row, invoice.client_nom + ' — ' + invoice.client_email);
      cell(row, invoice.echeance); cell(row, new Intl.NumberFormat('fr-FR',{style:'currency',currency:'EUR'}).format(Number(invoice.montant_ttc||0))); statusCell(row,invoice.statut); cell(row, Number(invoice.rappel_count||0)+' / 3');
      var actions = document.createElement('td');
      actionButton(actions, 'Relancer', function () { return request('admin/invoices/' + invoice.id + '/reminders', {}); });
      var status = document.createElement('select'); status.className = 'input';
      [['payee','Payée'],['impayee','Impayée'],['en_attente','En attente']].forEach(function (option) {
        var item = document.createElement('option'); item.value = option[0]; item.textContent = option[1]; status.appendChild(item);
      }); status.value = invoice.statut; actions.appendChild(status);
      actionButton(actions, 'Mettre à jour', function () { return request('admin/invoices/' + invoice.id + '/status', { statut: status.value }); });
      var amount = document.createElement('input'); amount.type = 'number'; amount.min = '0.01'; amount.step = '0.01'; amount.max = String(invoice.montant_ttc); amount.value = String(invoice.montant_ttc); amount.className = 'input'; amount.setAttribute('aria-label','Montant TTC de l’avoir'); actions.appendChild(amount);
      var reasonLabel = document.createElement('label'); reasonLabel.className = 'sr-only'; reasonLabel.htmlFor = 'credit-reason-' + invoice.id; reasonLabel.textContent = 'Motif de l’avoir'; actions.appendChild(reasonLabel);
      var reason = document.createElement('input'); reason.id = 'credit-reason-' + invoice.id; reason.type = 'text'; reason.maxLength = 500; reason.required = true; reason.placeholder = 'Motif de l’avoir'; reason.className = 'input'; actions.appendChild(reason);
      actionButton(actions, 'Émettre un avoir', function () {
        if (!reason.value.trim()) throw new Error('Indiquez le motif de l’avoir.');
        return request('admin/invoices/' + invoice.id + '/credits', { montant_ttc: Number(amount.value), motif: reason.value.trim() });
      });
      row.appendChild(actions); body.appendChild(row);
    });
    if (!invoices.length) { var row = document.createElement('tr'); cell(row, 'Aucune facture.'); row.firstChild.colSpan = 7; body.appendChild(row); }
  }
  function load() {
    token = tokenInput.value.trim();
    if (!token) return Promise.reject(new Error('Le jeton administrateur est requis.'));
    return request('admin/invoices').then(function (payload) { render(payload.invoices || []); statusNode.textContent = 'Factures chargées.'; });
  }
  document.getElementById('load-invoices').addEventListener('click', function () { load().catch(function (e) { statusNode.textContent = e.message; }); });
})();
