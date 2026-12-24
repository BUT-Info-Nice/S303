<?php
// Generated server-side MVC view. Edit the paired HTML source instead.
?>
<!doctype html>
<html lang="fr" data-theme="light">
  <head>
    <script data-theme-bootstrap>
      (function () {
        try {
          var theme = localStorage.getItem('dm-theme');
          if (theme === 'light' || theme === 'dark') {
            document.documentElement.setAttribute('data-theme', theme);
          }
        } catch (_) {}
      })();
    </script>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <title><?= htmlspecialchars($pageTitle, ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8') ?></title>
    <link rel="stylesheet" href="/assets/css/design-system.css?v=notification-icons-1" />
    <link rel="stylesheet" href="/assets/css/pages.css?v=50428dc" />
  </head>
  <body>
    <div data-site-header data-root="." data-page="docs" data-audience="public" data-search="true"></div>

    <main class="layout docs-page">
      <div class="breadcrumb">
        <a href="/">Accueil</a><span class="sep">/</span
        ><span class="crumb-current">Documentation</span>
      </div>

      <header class="docs-heading">
        <div class="docs-eyebrow">Centre d’aide · Guides et référence</div>
        <h1>Documentation DataMining</h1>
        <p class="lead">
          Parcourez les informations sur les offres, les domaines et l’espace client, puis consultez
          la référence API et les pistes de dépannage.
        </p>
      </header>

      <div class="docs-layout">
        <nav class="docs-side" aria-label="Sommaire de la documentation">
          <div class="docs-side-group">
            <span class="docs-nav-title">Bien démarrer</span>
            <a class="active" href="#doc-start">Commencer</a>
            <a href="#doc-catalog">Offres et services</a>
            <a href="#doc-domains">Noms de domaine</a>
          </div>
          <div class="docs-side-group">
            <span class="docs-nav-title">Autres services</span>
            <a href="#doc-data">Bases et courriels</a>
            <a href="#doc-backup">Sauvegardes</a>
          </div>
          <div class="docs-side-group">
            <span class="docs-nav-title">Votre compte</span>
            <a href="#doc-account">Espace client</a>
            <a href="#doc-orders">Commandes et factures</a>
            <a href="#doc-support">Contact et support</a>
          </div>
          <div class="docs-side-group">
            <span class="docs-nav-title">Référence technique</span>
            <a href="#doc-api">API et intégration</a>
            <a href="#doc-security">Sessions et sécurité</a>
            <a href="#doc-troubleshooting">Dépannage</a>
          </div>
        </nav>

        <div class="docs-content">
          <aside class="docs-callout" role="note">
            <strong>À savoir</strong>
            <p>
              Les prix et informations de disponibilité sont fournis par l’API du catalogue. Si une
              donnée n’est pas disponible, consultez le message affiché sur la page concernée ou
              réessayez plus tard.
            </p>
          </aside>

          <section id="doc-start" aria-labelledby="doc-start-title">
            <h2 id="doc-start-title">Commencer</h2>
            <p>
              Le site regroupe les pages de présentation des services et l’accès au compte client.
              Vous pouvez parcourir les ressources dans l’ordre suivant :
            </p>
            <ol>
              <li>
                Consultez <a href="/offres">Offres</a> pour comparer le catalogue actif et ses
                tarifs.
              </li>
              <li>
                Ouvrez <a href="/serveurs">Serveurs</a> ou
                <a href="/domaines">Domaines</a> pour obtenir les informations propres à ces
                services.
              </li>
              <li>
                Connectez-vous depuis <a href="/espace-client">l’Espace client</a> pour accéder
                aux données rattachées à votre session.
              </li>
            </ol>
            <p class="docs-note">
              Les montants, ressources et périodes peuvent varier selon les offres actives
              retournées par le catalogue.
            </p>
          </section>

          <section id="doc-catalog" aria-labelledby="doc-catalog-title">
            <h2 id="doc-catalog-title">Offres et services</h2>
            <p>
              La page <a href="/offres">Offres</a> présente les formules d’hébergement et les
              services du catalogue. La page <a href="/serveurs">Serveurs dédiés</a> détaille
              les offres de serveur. Les contenus tarifaires sont chargés depuis l’API :
              référez-vous aux informations visibles dans le catalogue plutôt qu’à une valeur
              recopiée dans ce guide.
            </p>
            <p>Les points d’entrée principaux de l’interface sont :</p>
            <ul>
              <li><a href="/offres">Offres</a> — formules et tableau comparatif ;</li>
              <li><a href="/serveurs">Serveurs</a> — offres de serveurs dédiés ;</li>
              <li>
                <a href="/domaines">Domaines</a> — prix fourni par le catalogue et vérification
                d’un nom.
              </li>
            </ul>
          </section>

          <section id="doc-domains" aria-labelledby="doc-domains-title">
            <h2 id="doc-domains-title">Noms de domaine</h2>
            <p>
              La page <a href="/domaines">Domaines</a> permet de saisir un nom et de demander sa
              disponibilité pour les extensions présentées par le site (<code>.fr</code>,
              <code>.com</code> et <code>.eu</code>). Le tarif est lu depuis l’offre active de type
              <code>domaine</code> ; la page n’utilise pas de prix de secours codé en dur.
            </p>
            <ol>
              <li>Saisissez le nom avec son extension dans le champ prévu à cet effet.</li>
              <li>Lancez la vérification et lisez le résultat affiché sous le formulaire.</li>
              <li>
                Si le tarif ou la vérification ne peut pas être chargé, le message indique que
                l’information est indisponible ; réessayez ultérieurement.
              </li>
            </ol>
            <p class="docs-note">
              La réponse de disponibilité dépend de l’API du projet et de ses données locales ; elle
              ne constitue pas une confirmation auprès d’un registre externe.
            </p>
          </section>

          <section id="doc-data" aria-labelledby="doc-data-title">
            <h2 id="doc-data-title">Bases de données et courriels</h2>
            <h3>Bases de données</h3>
            <p>
              La page <a href="/offres">Offres</a> présente des bases MySQL ou PostgreSQL. Le
              nombre de bases incluses et les options dépendent de la formule active ; consultez les
              ressources et les conditions affichées dans le catalogue avant de choisir une offre.
            </p>
            <h3>Courriels et envoi par lots</h3>
            <p>
              La présentation des services mentionne les logiciels Postfix/Dovecot, des boîtes aux
              lettres et l’envoi de courriels par lots. Les pages du site indiquent un quota
              présenté de 1 Go par boîte et une taille maximale de 5 Mo par message de campagne,
              avec des envois décrits par blocs de 1 000. Retrouvez ces informations sur
              <a href="/offres">Offres</a> et <a href="/domaines">Domaines</a> ; les limites
              et le périmètre exacts restent ceux indiqués par l’offre.
            </p>
            <p class="docs-note">
              Cette documentation décrit les informations publiées par l’application ; elle ne
              confirme pas l’état opérationnel d’une boîte ou d’un serveur de messagerie donné.
            </p>
          </section>

          <section id="doc-backup" aria-labelledby="doc-backup-title">
            <h2 id="doc-backup-title">Sauvegardes</h2>
            <p>
              La présentation des services du projet décrit des sauvegardes quotidiennes par
              <code>rsync</code> et une conservation annoncée de six mois. Référez-vous au
              descriptif de l’offre et contactez le support pour toute question sur le périmètre ou
              la restauration d’un service particulier.
            </p>
            <p class="docs-note">
              La page client n’expose pas de procédure de restauration dans cette version ; ne
              lancez pas de commande de synchronisation destructive à partir de cet exemple de
              documentation.
            </p>
          </section>

          <section id="doc-account" aria-labelledby="doc-account-title">
            <h2 id="doc-account-title">Espace client</h2>
            <p>
              Ouvrez <a href="/espace-client">la page de connexion</a> pour accéder à l’espace
              client. L’interface utilise une session et affiche les données renvoyées pour le
              compte connecté.
            </p>
            <p>
              Le tableau de bord regroupe la synthèse du compte, les services et domaines, ainsi que
              les factures disponibles. Certaines consommations peuvent être affichées comme non
              renseignées si aucune valeur n’est fournie par les données du service ; elles ne sont
              pas estimées par le front-end.
            </p>
            <p>
              Si vous n’arrivez pas à vous connecter, vérifiez l’adresse saisie et réessayez. Pour
              une assistance sur le compte, utilisez les coordonnées de la page
              <a href="/contact">Contact</a>.
            </p>
          </section>

          <section id="doc-orders" aria-labelledby="doc-orders-title">
            <h2 id="doc-orders-title">Commandes et factures</h2>
            <p>
              L’API gère le panier, les commandes, les services associés et les factures. Selon le
              parcours décrit par l’API du projet, la création d’une commande traite les articles du
              panier, crée les ressources liées et génère une facture PDF lorsqu’elles sont
              disponibles.
            </p>
            <p class="docs-note">
              Dans cet environnement de démonstration, l’étape de paiement est simulée par
              l’application ; aucun prestataire de paiement externe n’est décrit ici.
            </p>
            <p>
              Les factures accessibles depuis le compte peuvent être consultées et téléchargées au
              format PDF. Le statut présenté dans l’espace client est celui retourné par l’API. Pour
              toute question relative à un document, contactez le support en indiquant sa référence,
              sans transmettre de mot de passe ni de jeton de session.
            </p>
          </section>

          <section id="doc-support" aria-labelledby="doc-support-title">
            <h2 id="doc-support-title">Contact et support</h2>
            <p>
              Le formulaire d’envoi de la page Contact n’est pas disponible dans cette version. Pour
              joindre le support, utilisez l’adresse suivante :
            </p>
            <p>
              <a href="mailto:support@dataminer.sae.fr?subject=Demande%20d%27assistance"
                >support@dataminer.sae.fr — écrire au support</a
              >
            </p>
            <p>
              Pour accélérer le diagnostic, précisez la page concernée, l’action effectuée et le
              texte d’erreur visible. Ne joignez pas de mot de passe, de cookie de session ni de
              jeton CSRF.
            </p>
          </section>

          <section id="doc-api" aria-labelledby="doc-api-title">
            <h2 id="doc-api-title">API et intégration</h2>
            <p>
              L’API fournit des réponses JSON en UTF-8 sous le préfixe <code>/api</code>. Le
              front-end utilise le client centralisé <code>assets/js/api.js</code>, qui gère les
              requêtes, le cookie de session, le jeton CSRF et les erreurs HTTP.
            </p>
            <div
              class="docs-table-wrap"
              role="region"
              aria-label="Principales routes de l’API"
              tabindex="0"
            >
              <table class="table">
                <thead>
                  <tr>
                    <th scope="col">Méthode</th>
                    <th scope="col">Route</th>
                    <th scope="col">Usage</th>
                    <th scope="col">Accès</th>
                  </tr>
                </thead>
                <tbody>
                  <tr>
                    <td><code>GET</code></td>
                    <td><code>/api/offers</code></td>
                    <td>Catalogue actif</td>
                    <td>Public</td>
                  </tr>
                  <tr>
                    <td><code>GET</code></td>
                    <td><code>/api/services/domains/check?name=…</code></td>
                    <td>Vérification d’un nom</td>
                    <td>Public</td>
                  </tr>
                  <tr>
                    <td><code>GET</code></td>
                    <td><code>/api/dashboard</code></td>
                    <td>Synthèse du compte</td>
                    <td>Session requise</td>
                  </tr>
                  <tr>
                    <td><code>POST</code></td>
                    <td><code>/api/cart</code></td>
                    <td>Ajouter au panier</td>
                    <td>Session + CSRF</td>
                  </tr>
                  <tr>
                    <td><code>POST</code></td>
                    <td><code>/api/orders</code></td>
                    <td>Créer une commande</td>
                    <td>Session + CSRF</td>
                  </tr>
                  <tr>
                    <td><code>GET</code></td>
                    <td><code>/api/invoices/{id}/pdf</code></td>
                    <td>Télécharger une facture PDF</td>
                    <td>Session requise</td>
                  </tr>
                </tbody>
              </table>
            </div>
            <h3>Session et requêtes de modification</h3>
            <p>
              Les requêtes authentifiées doivent envoyer le cookie de session. Toute modification
              par <code>POST</code>, <code>PUT</code>, <code>PATCH</code> ou
              <code>DELETE</code> doit aussi présenter un jeton obtenu auprès de
              <code>GET /api/csrf</code>, dans l’en-tête <code>X-CSRF-Token</code>. Le client
              JavaScript inclus s’en charge pour les méthodes métier.
            </p>
            <pre><code>// Exemple avec le client API du site
API.offers.list()
  .then(function (offers) { console.log(offers); })
  .catch(function (error) {
    console.error(API.error.message(error));
  });</code></pre>
            <p>
              La référence détaillée des routes et des formats est disponible dans
              <code>projet/DOC.md</code> dans le dépôt du projet.
            </p>
          </section>

          <section id="doc-security" aria-labelledby="doc-security-title">
            <h2 id="doc-security-title">Sessions et sécurité</h2>
            <ul>
              <li>
                Les appels du site utilisent les cookies de session avec des requêtes de même
                origine.
              </li>
              <li>
                Les changements d’état nécessitent un jeton CSRF ; ne partagez pas ce jeton ni vos
                cookies de session.
              </li>
              <li>
                Après expiration de la session, reconnectez-vous avant de reprendre une action.
              </li>
              <li>
                Ne transmettez jamais votre mot de passe dans un message de support ou une capture
                d’écran.
              </li>
            </ul>
            <p>
              Pour le détail des contrôles et de leur périmètre, consultez la documentation de
              sécurité du projet <code>projet/SECURITE_CYBERSECURITE.md</code>.
            </p>
          </section>

          <section id="doc-troubleshooting" aria-labelledby="doc-troubleshooting-title">
            <h2 id="doc-troubleshooting-title">Dépannage</h2>
            <div
              class="docs-table-wrap"
              role="region"
              aria-label="Symptômes et vérifications"
              tabindex="0"
            >
              <table class="table">
                <thead>
                  <tr>
                    <th scope="col">Symptôme</th>
                    <th scope="col">Vérification conseillée</th>
                  </tr>
                </thead>
                <tbody>
                  <tr>
                    <td>Tarif ou catalogue indisponible</td>
                    <td>
                      Rechargez la page et réessayez ; l’API ou l’offre active peut être
                      indisponible.
                    </td>
                  </tr>
                  <tr>
                    <td>Réponse <code>401</code></td>
                    <td>La session est absente ou expirée : retournez à la connexion.</td>
                  </tr>
                  <tr>
                    <td>Réponse <code>403</code> sur une modification</td>
                    <td>
                      Rechargez la page pour renouveler la session et le jeton CSRF, puis réessayez.
                    </td>
                  </tr>
                  <tr>
                    <td>Réponse <code>429</code> à la connexion</td>
                    <td>La limite de tentatives est atteinte ; attendez avant de réessayer.</td>
                  </tr>
                </tbody>
              </table>
            </div>
            <p>
              Si le problème persiste, contactez le <a href="/contact">support</a> en indiquant
              le code HTTP et l’heure approximative. Retirez les données personnelles et les jetons
              avant de partager une capture.
            </p>
            <div class="docs-end-links">
              <a class="btn btn-secondary btn-sm" href="/contact">Contacter le support</a
              ><a class="btn btn-primary btn-sm" href="/espace-client">Ouvrir l’espace client</a>
            </div>
          </section>
        </div>
      </div>
    </main>

    <div data-site-footer data-root="."></div>

    <script>
      window.DATAMINING_CONFIG = { apiBase: '/api' };
      window.DATAMINING = window.DATAMINING || {};
      // Maintenir le repère du sommaire pendant la lecture, y compris au clavier.
      function initDocsSidebar() {
        var links = Array.prototype.slice.call(document.querySelectorAll('.docs-side a'));
        var sections = links.map(function (link) {
          return document.querySelector(link.getAttribute('href'));
        });
        function updateActiveSection() {
          var current = links[0];
          sections.forEach(function (section, index) {
            if (section && section.getBoundingClientRect().top <= 132) {
              current = links[index];
            }
          });
          links.forEach(function (link) {
            var active = link === current;
            link.classList.toggle('active', active);
            if (active) {
              link.setAttribute('aria-current', 'location');
            } else {
              link.removeAttribute('aria-current');
            }
          });
        }
        if (window.docsSidebarScrollHandler) {
          window.removeEventListener('scroll', window.docsSidebarScrollHandler);
        }
        window.docsSidebarScrollHandler = updateActiveSection;
        window.addEventListener('scroll', window.docsSidebarScrollHandler, { passive: true });
        updateActiveSection();
      }
      if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', initDocsSidebar);
      } else {
        initDocsSidebar();
      }
    </script>
    <script src="/assets/js/api.js"></script>
    <script src="/assets/js/api/validation.js"></script>
    <script src="/assets/js/api/resources/auth.js"></script>
    <script src="/assets/js/api/resources/offers.js"></script>
    <script src="/assets/js/api/resources/services.js"></script>
    <script src="/assets/js/api/resources/cart.js?v=cart-shortcut-1"></script>
    <script src="/assets/js/api/resources/orders.js"></script>
    <script src="/assets/js/api/resources/dashboard.js"></script>
    <script src="/assets/js/api/resources/invoices.js"></script>
    <script src="/assets/js/api/resources/search.js"></script>
    <script src="/assets/js/app/theme.js"></script>
    <script src="/assets/js/app/search.js"></script>
    <script src="/assets/js/app/tabs.js"></script>
    <script src="/assets/js/app/overlays.js"></script>
    <script src="/assets/js/app/bootstrap.js"></script>
    <script src="/assets/js/components/site-shell.js?v=site-icons-notifications-1"></script>
    <script src="/assets/js/app.js"></script>
  </body>
</html>
