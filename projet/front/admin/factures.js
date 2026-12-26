(function () {
  'use strict';
  var tokenInput = document.getElementById('admin-token');
  var body = document.getElementById('admin-invoices');
  var statusNode = document.getElementById('admin-status');
  var searchInput = document.getElementById('invoice-search');
  var statusFilter = document.getElementById('invoice-status-filter');
  var dueFrom = document.getElementById('invoice-due-from');
  var dueTo = document.getElementById('invoice-due-to');
  var amountMin = document.getElementById('invoice-amount-min');
  var amountMax = document.getElementById('invoice-amount-max');
  var filterResult = document.getElementById('invoice-filter-result');
  var detailDialog = document.getElementById('invoice-detail-dialog');
  var detailBody = document.getElementById('invoice-detail-body');
  var selectedInvoice = null;
  var currentPage = 1;
  var pageSize = 20;
  var invoiceCache = [];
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
  function normalize(value) {
    return String(value == null ? '' : value).normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLocaleLowerCase('fr');
  }
  function formatMoney(value) { return new Intl.NumberFormat('fr-FR', { style: 'currency', currency: 'EUR' }).format(Number(value || 0)); }
  function formatDate(value) {
    if (!value) return '—';
    var date = new Date(String(value).slice(0, 10) + 'T00:00:00Z');
    return isNaN(date.getTime()) ? String(value) : new Intl.DateTimeFormat('fr-FR', { timeZone: 'UTC', dateStyle: 'long' }).format(date);
  }
  function openDetails(invoice) {
    selectedInvoice = invoice;
    detailBody.replaceChildren();
    var statuses = { payee: 'Payée', impayee: 'Impayée', en_attente: 'En attente' };
    [
      ['Numéro', invoice.numero], ['Client', invoice.client_nom], ['Adresse courriel', invoice.client_email],
      ['Date d’émission', formatDate(invoice.date_emission)], ['Échéance', formatDate(invoice.echeance)],
      ['Type', invoice.type], ['Montant HT', formatMoney(invoice.montant_ht)],
      ['Montant TTC', formatMoney(invoice.montant_ttc)], ['Statut', statuses[invoice.statut] || invoice.statut],
      ['Relances', Number(invoice.rappel_count || 0) + ' / 3'], ['Commande associée', invoice.commande_id || '—'],
    ].forEach(function (pair) {
      var wrapper = document.createElement('div'); wrapper.className = 'invoice-detail-item';
      var term = document.createElement('dt'); term.textContent = pair[0];
      var value = document.createElement('dd'); value.textContent = String(pair[1] == null ? '—' : pair[1]);
      wrapper.append(term, value); detailBody.appendChild(wrapper);
    });
    document.getElementById('invoice-detail-title').textContent = 'Facture ' + invoice.numero;
    detailDialog.showModal();
  }
  function openPdf(invoice) {
    var popup = window.open('about:blank', '_blank');
    return fetch('/api/admin/invoices/' + encodeURIComponent(invoice.id) + '/pdf', {
      headers: { Accept: 'application/pdf', Authorization: 'Bearer ' + token },
    }).then(function (response) {
      if (!response.ok) throw new Error('Impossible de charger le PDF (HTTP ' + response.status + ').');
      return response.blob();
    }).then(function (blob) {
      var url = URL.createObjectURL(blob);
      if (popup) { popup.location.href = url; }
      else {
        var link = document.createElement('a'); link.href = url;
        link.download = 'facture-' + String(invoice.numero).replace(/[^A-Za-z0-9._-]/g, '_') + '.pdf';
        link.click();
      }
      window.setTimeout(function () { URL.revokeObjectURL(url); }, 60000);
    }).catch(function (error) { if (popup) popup.close(); throw error; });
  }
  function render(invoices) {
    body.replaceChildren();
    var query = normalize(searchInput.value.trim());
    var min = amountMin.value === '' ? null : Number(amountMin.value);
    var max = amountMax.value === '' ? null : Number(amountMax.value);
    var visibleInvoices = invoices.filter(function (invoice) {
      var matchesQuery = !query || normalize(invoice.numero + ' ' + invoice.client_nom + ' ' + invoice.client_email).indexOf(query) !== -1;
      var amount = Number(invoice.montant_ttc || 0);
      return matchesQuery && (!statusFilter.value || invoice.statut === statusFilter.value) &&
        (!dueFrom.value || String(invoice.echeance || '') >= dueFrom.value) &&
        (!dueTo.value || String(invoice.echeance || '') <= dueTo.value) &&
        (min === null || amount >= min) && (max === null || amount <= max);
    });
    var pageCount = Math.max(1, Math.ceil(visibleInvoices.length / pageSize));
    currentPage = Math.min(currentPage, pageCount);
    var firstIndex = (currentPage - 1) * pageSize;
    var pageInvoices = visibleInvoices.slice(firstIndex, firstIndex + pageSize);
    filterResult.textContent = invoices.length ? visibleInvoices.length + ' facture(s) correspondent aux filtres.' : '';
    document.getElementById('invoice-page-label').textContent = visibleInvoices.length
      ? 'Page ' + currentPage + ' sur ' + pageCount + ' · ' + (firstIndex + 1) + '–' + Math.min(firstIndex + pageSize, visibleInvoices.length) + ' sur ' + visibleInvoices.length
      : 'Aucune facture';
    document.getElementById('invoice-page-prev').disabled = currentPage <= 1;
    document.getElementById('invoice-page-next').disabled = currentPage >= pageCount;
    pageInvoices.forEach(function (invoice) {
      var row = document.createElement('tr');
      cell(row, invoice.numero); cell(row, invoice.client_nom + ' — ' + invoice.client_email);
      cell(row, invoice.echeance); cell(row, new Intl.NumberFormat('fr-FR',{style:'currency',currency:'EUR'}).format(Number(invoice.montant_ttc||0))); statusCell(row,invoice.statut); cell(row, Number(invoice.rappel_count||0)+' / 3');
      var actions = document.createElement('td'); actions.className='invoice-actions-cell';
      var groups=document.createElement('div');groups.className='invoice-action-groups';
      var viewActions=document.createElement('div');viewActions.className='invoice-view-actions';
      var detailButton=document.createElement('button');detailButton.type='button';detailButton.className='btn btn-secondary';detailButton.textContent='Voir le détail';detailButton.setAttribute('aria-label','Voir le détail de la facture '+invoice.numero);detailButton.addEventListener('click',function(){openDetails(invoice);});viewActions.appendChild(detailButton);
      var pdfButton=document.createElement('button');pdfButton.type='button';pdfButton.className='btn btn-secondary';pdfButton.textContent='Ouvrir le PDF';pdfButton.addEventListener('click',function(){pdfButton.disabled=true;openPdf(invoice).catch(function(error){statusNode.textContent=error.message;}).finally(function(){pdfButton.disabled=false;});});viewActions.appendChild(pdfButton);
      groups.appendChild(viewActions);
      var workflow=document.createElement('section');workflow.className='invoice-action-group';var workflowTitle=document.createElement('h3');workflowTitle.textContent='Gestion de la facture';var workflowFields=document.createElement('div');workflowFields.className='invoice-workflow-fields';
      workflow.appendChild(workflowTitle);workflow.appendChild(workflowFields);
      actionButton(workflowFields, 'Relancer', function () { return request('admin/invoices/' + invoice.id + '/reminders', {}); });
      var statusLabel=document.createElement('label');statusLabel.className='invoice-inline-field';statusLabel.textContent='Nouveau statut';
      var status = document.createElement('select'); status.className = 'input';status.setAttribute('aria-label','Nouveau statut de la facture '+invoice.numero);
      [['payee','Payée'],['impayee','Impayée'],['en_attente','En attente']].forEach(function (option) {
        var item = document.createElement('option'); item.value = option[0]; item.textContent = option[1]; status.appendChild(item);
      }); status.value = invoice.statut;statusLabel.appendChild(status);workflowFields.appendChild(statusLabel);
      actionButton(workflowFields, 'Mettre à jour', function () { return request('admin/invoices/' + invoice.id + '/status', { statut: status.value }); });
      var credit=document.createElement('section');credit.className='invoice-action-group';var creditTitle=document.createElement('h3');creditTitle.textContent='Créer un avoir';var creditFields=document.createElement('div');creditFields.className='invoice-credit-fields';credit.append(creditTitle,creditFields);
      var amountLabel=document.createElement('label');amountLabel.className='invoice-inline-field';amountLabel.textContent='Montant TTC de l’avoir';
      var amount = document.createElement('input'); amount.type = 'number'; amount.min = '0.01'; amount.step = '0.01'; amount.max = String(invoice.montant_ttc); amount.value = String(invoice.montant_ttc); amount.className = 'input'; amountLabel.appendChild(amount);creditFields.appendChild(amountLabel);
      var reasonLabel=document.createElement('label');reasonLabel.className='invoice-inline-field';reasonLabel.textContent='Motif de l’avoir';
      var reason = document.createElement('input'); reason.id = 'credit-reason-' + invoice.id; reason.type = 'text'; reason.maxLength = 500; reason.required = true; reason.placeholder = 'Ex. correction de facturation'; reason.className = 'input';reasonLabel.appendChild(reason);creditFields.appendChild(reasonLabel);
      actionButton(creditFields, 'Émettre un avoir', function () {
        if (!reason.value.trim()) throw new Error('Indiquez le motif de l’avoir.');
        return request('admin/invoices/' + invoice.id + '/credits', { montant_ttc: Number(amount.value), motif: reason.value.trim() });
      });
      groups.append(workflow,credit);actions.appendChild(groups);
      row.appendChild(actions); body.appendChild(row);
    });
    if (!visibleInvoices.length) { var row = document.createElement('tr'); cell(row, 'Aucune facture ne correspond à ces filtres.'); row.firstChild.colSpan = 7; body.appendChild(row); }
  }
  function load() {
    token = tokenInput.value.trim();
    if (!token) return Promise.reject(new Error('Le jeton administrateur est requis.'));
    return request('admin/invoices').then(function (payload) { invoiceCache = payload.invoices || []; render(invoiceCache); statusNode.textContent = 'Factures chargées.'; });
  }
  [searchInput, statusFilter, dueFrom, dueTo, amountMin, amountMax].forEach(function (filter) {
    filter.addEventListener(filter.tagName === 'INPUT' ? 'input' : 'change', function () { currentPage = 1; render(invoiceCache); });
  });
  document.getElementById('invoice-filters-reset').addEventListener('click', function () {
    [searchInput, statusFilter, dueFrom, dueTo, amountMin, amountMax].forEach(function (filter) { filter.value = ''; });
    currentPage = 1;
    render(invoiceCache);
  });
  document.getElementById('invoice-page-prev').addEventListener('click', function () {
    if (currentPage > 1) { currentPage -= 1; render(invoiceCache); }
  });
  document.getElementById('invoice-page-next').addEventListener('click', function () {
    currentPage += 1; render(invoiceCache);
  });
  document.getElementById('invoice-detail-close').addEventListener('click', function () { detailDialog.close(); });
  document.getElementById('invoice-detail-pdf').addEventListener('click', function (event) {
    var button = event.currentTarget;
    if (!selectedInvoice) return;
    button.disabled = true;
    openPdf(selectedInvoice).catch(function (error) { statusNode.textContent = error.message; }).finally(function () { button.disabled = false; });
  });
  detailDialog.addEventListener('click', function (event) { if (event.target === detailDialog) detailDialog.close(); });
  document.getElementById('load-invoices').addEventListener('click', function () { load().catch(function (e) { statusNode.textContent = e.message; }); });
})();
