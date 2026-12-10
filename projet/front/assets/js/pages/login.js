/* login.js — Authentification exclusivement via l'API */
(function(){
  'use strict';

  var form = document.getElementById('login-form');
  var alertBox = document.getElementById('login-alert');
  var submit = form ? form.querySelector('button[type="submit"]') : null;

  function showAlert(message){
    if(!alertBox){ return; }
    alertBox.textContent = message;
    alertBox.classList.remove('hide');
  }

  function hideAlert(){
    if(alertBox){
      alertBox.textContent = '';
      alertBox.classList.add('hide');
    }
  }

  if(window.URLSearchParams && new URLSearchParams(window.location.search).get('session') === 'expired'){
    showAlert('Votre session a expiré. Veuillez vous reconnecter.');
  }

  if(!form){ return; }

  form.addEventListener('submit', function(event){
    event.preventDefault();
    hideAlert();

    var email = document.getElementById('email').value.trim();
    var password = document.getElementById('password').value;
    if(!email || !password){
      showAlert('Renseignez votre adresse courriel et votre mot de passe.');
      return;
    }
    if(!window.API || !window.API.auth){
      showAlert('Connexion impossible : l’API est indisponible.');
      return;
    }

    if(submit){
      submit.disabled = true;
      submit.textContent = 'Connexion…';
    }

    window.API.auth.login(email, password).then(function(data){
      if(!data || !data.client){
        throw new Error('Réponse API invalide.');
      }
      document.getElementById('password').value = '';
      window.location.assign('dashboard.html');
    }).catch(function(error){
      var message = error && error.message ? error.message : 'l’API est indisponible.';
      showAlert('Connexion impossible : ' + message);
    }).finally(function(){
      if(submit){
        submit.disabled = false;
        submit.textContent = 'Se connecter';
      }
    });
  });
})();
