/* Client self-service registration. */
(function () {
  'use strict';
  var form = document.getElementById('register-form');
  var alertBox = document.getElementById('register-alert');
  if (!form || !window.API || !window.API.auth) return;

  function show(message) {
    alertBox.textContent = message;
    alertBox.classList.remove('hide');
  }

  form.addEventListener('submit', function (event) {
    event.preventDefault();
    alertBox.textContent = '';
    alertBox.classList.add('hide');
    var password = document.getElementById('password').value;
    var confirmation = document.getElementById('password-confirm').value;
    if (password !== confirmation) {
      show('Les deux mots de passe ne correspondent pas.');
      return;
    }
    var submit = form.querySelector('button[type="submit"]');
    submit.disabled = true;
    window.API.auth.register({
      nom: document.getElementById('nom').value.trim(),
      email: document.getElementById('email').value.trim(),
      telephone: document.getElementById('telephone').value.trim(),
      password: password,
    }).then(function () {
      window.location.assign('/espace-client/tableau-de-bord');
    }).catch(function (error) {
      show(window.API.error.message(error, 'Création du compte impossible.'));
    }).finally(function () {
      submit.disabled = false;
    });
  });
})();
