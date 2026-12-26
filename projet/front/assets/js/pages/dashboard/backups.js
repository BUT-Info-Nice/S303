/* Espace client : sauvegardes par service, en lecture seule (SFTP). */
(function (window) {
  'use strict';
  var D = (window.SAEDashboard = window.SAEDashboard || {});

  function text(tag, className, value) {
    var node = document.createElement(tag);
    if (className) node.className = className;
    node.textContent = String(value);
    return node;
  }

  function bytes(value) {
    var size = Number(value);
    if (!isFinite(size) || size < 0) return '—';
    var units = ['o', 'Ko', 'Mo', 'Go'];
    var index = 0;
    while (size >= 1024 && index < units.length - 1) {
      size = size / 1024;
      index += 1;
    }
    var rounded = index === 0 ? String(size) : size.toFixed(size >= 10 || index === 0 ? 0 : 1);
    return rounded.replace('.', ',') + ' ' + units[index];
  }

  function day(iso) {
    if (!/^[0-9]{4}-[0-9]{2}-[0-9]{2}$/.test(String(iso))) return '—';
    var parts = String(iso).split('-');
    return parts[2] + '/' + parts[1] + '/' + parts[0];
  }

  function renderEmpty(container, message) {
    container.replaceChildren();
    container.appendChild(text('p', 'muted', message));
  }

  D.loadBackups = function () {
    var container = document.getElementById('backups-list');
    if (!container || !window.API.backups) return;

    window.API.backups
      .list()
      .then(function (payload) {
        if (payload.mode !== 'system') {
          // Mode simulation : aucun espace n'existe, et l'écran le dit au lieu
          // d'afficher une carte vide qui laisserait croire à une sauvegarde.
          renderEmpty(container, payload.message || 'Aucune sauvegarde en mode simulation.');
          return;
        }
        var spaces = payload.spaces || [];
        if (!spaces.length) {
          renderEmpty(container, 'Aucun service rattaché à ce compte pour le moment.');
          return;
        }
        container.replaceChildren();
        spaces.forEach(function (space) {
          var card = text('article', 'card mb-3');
          var body = text('div', 'c-body');
          body.appendChild(text('h3', '', space.service_name || 'Service'));
          body.appendChild(
            text(
              'p',
              'muted',
              'Statut du service : ' + (space.status || 'actif') + ' — accès en lecture seule',
            ),
          );

          if (!space.available) {
            body.appendChild(
              text(
                'p',
                'alert alert-warning',
                space.error || 'Espace de sauvegarde momentanément indisponible.',
              ),
            );
            card.appendChild(body);
            container.appendChild(card);
            return;
          }
          if (!space.present) {
            body.appendChild(
              text(
                'p',
                'muted',
                'Aucune sauvegarde pour ce service : l’espace sera rempli à la prochaine copie quotidienne.',
              ),
            );
            card.appendChild(body);
            container.appendChild(card);
            return;
          }

          var access = text('p', '');
          access.appendChild(text('span', '', 'Connexion SFTP : '));
          access.appendChild(text('code', '', space.account || '—'));
          access.appendChild(text('span', '', ' @ '));
          access.appendChild(text('code', '', payload.host || '—'));
          access.appendChild(text('span', '', ' port ' + String(payload.port || 22)));
          body.appendChild(access);
          body.appendChild(
            text(
              'p',
              'muted',
              'Sauvegarde la plus récente : ' + day(space.latest) + ' — conservation ' +
                (space.retention_days ? Number(space.retention_days) + ' jours' : 'selon l’offre'),
            ),
          );

          var list = text('ul', '');
          (space.snapshots || []).forEach(function (snapshot) {
            var line =
              day(snapshot.date) + ' — ' + Number(snapshot.files) + ' fichier(s), ' + bytes(snapshot.bytes);
            if (snapshot.complete === false) {
              line += ' (inventaire partiel)';
            }
            list.appendChild(text('li', '', line));
          });
          body.appendChild(list);
          card.appendChild(body);
          container.appendChild(card);
        });
      })
      .catch(function (error) {
        renderEmpty(
          container,
          window.API.error.message(error, error.message || 'Sauvegardes indisponibles.'),
        );
      });
  };
})(window);
