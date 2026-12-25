/* login.js — Authentification exclusivement via l'API */
(function () {
  'use strict';

  var api = window.API;
  var form = document.getElementById('login-form');
  var alertBox = document.getElementById('login-alert');
  var submit = form ? form.querySelector('button[type="submit"]') : null;

  function showAlert(message) {
    if (!alertBox) {
      return;
    }
    alertBox.textContent = message;
    alertBox.classList.remove('hide');
  }

  function hideAlert() {
    if (alertBox) {
      alertBox.textContent = '';
      alertBox.classList.add('hide');
    }
  }

  if (
    window.URLSearchParams &&
    new URLSearchParams(window.location.search).get('session') === 'expired'
  ) {
    showAlert('Votre session a expiré. Veuillez vous reconnecter.');
  }

  if (!form) {
    return;
  }

  // Si une session est déjà active, ne pas laisser l’utilisateur sur l’écran de connexion.
  api.auth.me().then(function () {
    window.location.replace('/espace-client/tableau-de-bord');
  }).catch(function () {
    // Une session absente ou expirée est normale sur la page de connexion.
    var checkMessage = document.getElementById('login-session-check');
    var loginSection = document.getElementById('login-section');
    if (checkMessage) checkMessage.hidden = true;
    if (loginSection) loginSection.hidden = false;
  });

  form.addEventListener('submit', function (event) {
    event.preventDefault();
    hideAlert();

    var email = document.getElementById('email').value.trim();
    var password = document.getElementById('password').value;
    if (!email || !password) {
      showAlert('Renseignez votre adresse courriel et votre mot de passe.');
      return;
    }
    if (submit) {
      submit.disabled = true;
      submit.textContent = 'Connexion…';
    }

    api.auth
      .login(email, password)
      .then(function () {
        document.getElementById('password').value = '';
        window.location.assign('/espace-client/tableau-de-bord');
      })
      .catch(function (error) {
        if (api.error.isUnauthorized(error)) {
          showAlert('Identifiants invalides ou accès désactivé. Si votre accès a été suspendu par la modération, contactez le support.');
        } else {
          showAlert('Connexion impossible : ' + api.error.message(error));
        }
      })
      .finally(function () {
        if (submit) {
          submit.disabled = false;
          submit.textContent = 'Se connecter';
        }
      });
  });
})();
