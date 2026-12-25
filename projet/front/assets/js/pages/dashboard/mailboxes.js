/* Persistent mailbox list and one-time password reset result. */
(function (window) {
  'use strict';
  var D = (window.SAEDashboard = window.SAEDashboard || {});

  function text(tag, className, value) {
    var node = document.createElement(tag);
    if (className) node.className = className;
    node.textContent = String(value);
    return node;
  }

  D.loadMailboxes = function () {
    var container = document.getElementById('mailboxes-list');
    if (!container || !window.API.mailboxes) return;
    window.API.mailboxes.list().then(function (mailboxes) {
      container.replaceChildren();
      if (!mailboxes.length) {
        container.appendChild(text('p', 'muted', 'Aucune boîte mail réelle n’est rattachée à ce compte pour le moment. Les commandes en mode simulation ne créent pas de boîte.'));
        return;
      }
      mailboxes.forEach(function (mailbox) {
        var card = document.createElement('article');
        card.className = 'card mb-3';
        var body = document.createElement('div');
        body.className = 'c-body';
        body.appendChild(text('h3', '', mailbox.address));
        body.appendChild(text('p', '', 'Identifiant de connexion : ' + mailbox.username));
        body.appendChild(text('p', '', 'Quota : ' + Number(mailbox.quota_mb || 1024) + ' Mo — ' + mailbox.service_name));
        var status = text('p', 'muted', 'Statut : ' + (mailbox.status || 'actif'));
        body.appendChild(status);

        var reveal = document.createElement('div');
        reveal.setAttribute('role', 'status');
        reveal.setAttribute('aria-live', 'polite');
        body.appendChild(reveal);

        var reset = text('button', 'btn btn-secondary', 'Réinitialiser le mot de passe');
        reset.type = 'button';
        reset.addEventListener('click', function () {
          if (!window.confirm('L’ancien mot de passe cessera immédiatement de fonctionner. Continuer ?')) return;
          reset.disabled = true;
          reveal.textContent = 'Réinitialisation en cours…';
          window.API.mailboxes.resetPassword(mailbox.service_id, mailbox.mailbox_index).then(function (payload) {
            var result = payload.mailbox || {};
            if (!result.temporary_password || result.username !== mailbox.username || result.address !== mailbox.address) {
              throw new Error('La réponse ne correspond pas à cette boîte. Contactez le support.');
            }
            reveal.replaceChildren();
            reveal.appendChild(text('p', 'alert alert-warning', payload.message || 'Copiez le nouveau mot de passe maintenant.'));
            reveal.appendChild(text('p', '', 'Nouveau mot de passe :'));
            var secret = text('code', '', result.temporary_password);
            secret.style.userSelect = 'all';
            secret.style.overflowWrap = 'anywhere';
            reveal.appendChild(secret);
          }).catch(function (error) {
            reveal.textContent = window.API.error.message(error, error.message || 'Réinitialisation impossible.');
          }).finally(function () {
            reset.disabled = false;
          });
        });
        body.appendChild(reset);
        card.appendChild(body);
        container.appendChild(card);
      });
    }).catch(function (error) {
      container.replaceChildren(text('p', 'alert alert-danger', window.API.error.message(error, 'Chargement des boîtes mail impossible.')));
    });
  };
})(window);
