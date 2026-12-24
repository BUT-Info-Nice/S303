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
    <link rel="stylesheet" href="/assets/css/pages.css?v=contact-stretch-1" />
  </head>
  <body>
    <div data-site-header data-root="." data-page="contact" data-audience="public" data-search="true"></div>

    <main class="layout contact-page">
      <div class="breadcrumb">
        <a href="/">Accueil</a><span class="sep">/</span
        ><span class="crumb-current">Contact</span>
      </div>

      <header class="contact-intro">
        <div class="contact-eyebrow">Contact · Assistance</div>
        <h1>Comment pouvons-nous vous aider&nbsp;?</h1>
        <p class="lead">
          Une question sur un service ou votre compte&nbsp;? Retrouvez ici le moyen de contacter
          l’équipe, ses horaires et les informations utiles avant d’écrire.
        </p>
      </header>

      <section class="contact-hero" aria-labelledby="contact-support-title">
        <article class="card contact-primary">
          <div class="c-head">
            <b>Contacter le support</b><span class="badge badge-info">Par e-mail</span>
          </div>
          <div class="c-body">
            <div class="contact-icon" aria-hidden="true">
              <svg
                class="icon icon-lg"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                stroke-width="2"
                stroke-linecap="round"
                stroke-linejoin="round"
              >
                <rect width="20" height="16" x="2" y="4" rx="2" />
                <path d="m22 7-8.97 5.7a1.94 1.94 0 0 1-2.06 0L2 7" />
              </svg>
            </div>
            <h2 id="contact-support-title">Écrivez-nous directement</h2>
            <p class="muted">
              Le formulaire de contact n’est pas disponible dans cette version. Pour toute question
              sur votre compte ou vos services, préparez un e-mail à l’équipe support.
            </p>
            <a
              class="btn btn-primary btn-md"
              href="mailto:support@dataminer.sae.fr?subject=Demande%20d%27assistance"
              >Préparer un e-mail</a
            >
            <div class="contact-address">
              <span>Adresse du support</span
              ><a href="mailto:support@dataminer.sae.fr">support@dataminer.sae.fr</a>
            </div>
          </div>
        </article>

        <div class="contact-aside">
          <article class="card">
            <div class="c-head"><b>Horaires d’accueil</b></div>
            <div class="c-body">
              <div class="contact-hours-label">Du lundi au vendredi</div>
              <div class="contact-hours">9 h – 18 h</div>
              <p class="muted">Horaires indiqués pour contacter le support.</p>
            </div>
          </article>
          <article class="card">
            <div class="c-head"><b>Temps de réponse</b></div>
            <div class="c-body">
              <div class="contact-response-value">24 h ouvrées</div>
              <p class="muted">Délai indiqué pour les demandes techniques.</p>
              <p class="contact-priority-note">
                En cas de service suspendu, le support prioritaire est indiqué comme disponible pour
                les clients.
              </p>
            </div>
          </article>
        </div>
      </section>

      <section class="contact-next" aria-label="Préparer votre demande et trouver de l’aide">
        <article class="card contact-prep">
          <div class="c-head"><b>Pour faciliter le traitement de votre demande</b></div>
          <div class="c-body">
            <p class="muted">Quelques informations concrètes aident à comprendre le problème :</p>
            <ol class="contact-prep-list">
              <li>
                <span class="contact-step-index">01</span
                ><span
                  ><b>Le service concerné</b><small>Offre, domaine ou espace client.</small></span
                >
              </li>
              <li>
                <span class="contact-step-index">02</span
                ><span
                  ><b>Ce que vous avez essayé</b
                  ><small>Les étapes suivies et le moment où le problème apparaît.</small></span
                >
              </li>
              <li>
                <span class="contact-step-index">03</span
                ><span
                  ><b>Le message affiché</b
                  ><small>Recopiez le texte d’erreur utile, s’il y en a un.</small></span
                >
              </li>
            </ol>
            <p class="contact-privacy">
              <b>À protéger :</b> n’envoyez jamais votre mot de passe, vos cookies de session ou un
              jeton CSRF.
            </p>
          </div>
        </article>

        <aside class="contact-resources" aria-labelledby="contact-resources-title">
          <div class="contact-section-heading">
            <h2 id="contact-resources-title">Liens utiles</h2>
            <p class="muted">Peut-être trouverez-vous la réponse directement.</p>
          </div>
          <div class="contact-resource-list">
            <a class="contact-resource-link" href="/docs">
              <span class="contact-resource-icon" aria-hidden="true"
                ><svg
                  class="icon"
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  stroke-width="2"
                  stroke-linecap="round"
                  stroke-linejoin="round"
                >
                  <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8Z" />
                  <path d="M14 2v6h6M8 13h8M8 17h8" /></svg
              ></span>
              <span><b>Documentation</b><small>Guides et questions fréquentes</small></span>
              <svg
                class="icon icon-sm contact-resource-arrow"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                stroke-width="2"
                stroke-linecap="round"
                stroke-linejoin="round"
                aria-hidden="true"
              >
                <path d="M5 12h14M12 5l7 7-7 7" />
              </svg>
            </a>
            <a class="contact-resource-link" href="/espace-client">
              <span class="contact-resource-icon" aria-hidden="true"
                ><svg
                  class="icon"
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  stroke-width="2"
                  stroke-linecap="round"
                  stroke-linejoin="round"
                >
                  <rect width="18" height="11" x="3" y="3" rx="2" />
                  <path d="M7 21h10M12 14v7" /></svg
              ></span>
              <span><b>Espace client</b><small>Accéder aux services et factures</small></span>
              <svg
                class="icon icon-sm contact-resource-arrow"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                stroke-width="2"
                stroke-linecap="round"
                stroke-linejoin="round"
                aria-hidden="true"
              >
                <path d="M5 12h14M12 5l7 7-7 7" />
              </svg>
            </a>
            <a class="contact-resource-link" href="/offres">
              <span class="contact-resource-icon" aria-hidden="true"
                ><svg
                  class="icon"
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  stroke-width="2"
                  stroke-linecap="round"
                  stroke-linejoin="round"
                >
                  <path d="M20 7h-9M14 17H5M20 17h-2M5 7h2" />
                  <circle cx="17" cy="7" r="3" />
                  <circle cx="8" cy="17" r="3" /></svg
              ></span>
              <span><b>Offres et tarifs</b><small>Consulter le catalogue disponible</small></span>
              <svg
                class="icon icon-sm contact-resource-arrow"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                stroke-width="2"
                stroke-linecap="round"
                stroke-linejoin="round"
                aria-hidden="true"
              >
                <path d="M5 12h14M12 5l7 7-7 7" />
              </svg>
            </a>
            <a class="contact-resource-link" href="/domaines">
              <span class="contact-resource-icon" aria-hidden="true"
                ><svg
                  class="icon"
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  stroke-width="2"
                  stroke-linecap="round"
                  stroke-linejoin="round"
                >
                  <circle cx="12" cy="12" r="10" />
                  <path d="M2 12h20M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10Z" />
                </svg
              ></span>
              <span><b>Noms de domaine</b><small>Découvrir et gérer vos domaines</small></span>
              <svg
                class="icon icon-sm contact-resource-arrow"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                stroke-width="2"
                stroke-linecap="round"
                stroke-linejoin="round"
                aria-hidden="true"
              >
                <path d="M5 12h14M12 5l7 7-7 7" />
              </svg>
            </a>
          </div>
        </aside>
      </section>

      <section class="contact-faq" aria-labelledby="contact-faq-title">
        <div class="contact-section-heading">
          <h2 id="contact-faq-title">Questions fréquentes</h2>
          <p class="muted">Les réponses essentielles avant de nous écrire.</p>
        </div>
        <div class="contact-faq-list">
          <details class="contact-faq-item">
            <summary>Comment vérifier si un nom de domaine est disponible&nbsp;?</summary>
            <p>
              Consultez la page <a href="/domaines">Domaines</a> et recherchez le nom souhaité.
              La disponibilité dépend de l’extension et peut évoluer rapidement.
            </p>
          </details>
          <details class="contact-faq-item">
            <summary>Comment faire pointer mon domaine vers un site ou un serveur&nbsp;?</summary>
            <p>
              Les enregistrements DNS déterminent vers quel service votre domaine dirige les
              visiteurs. Vérifiez les valeurs requises par votre hébergement avant de les modifier.
            </p>
          </details>
          <details class="contact-faq-item">
            <summary>Combien de temps faut-il pour qu’une modification DNS soit visible&nbsp;?</summary>
            <p>
              La propagation n’est pas instantanée et varie selon les caches DNS. Une modification
              peut nécessiter plusieurs heures, parfois jusqu’à 48 heures, avant d’être visible partout.
            </p>
          </details>
          <details class="contact-faq-item">
            <summary>Pourquoi mon site n’est-il pas accessible après l’ajout d’un domaine&nbsp;?</summary>
            <p>
              Vérifiez que le domaine est actif, que ses DNS pointent vers le bon service et que le
              domaine est associé à l’hébergement. Après un changement DNS, prévoyez un délai de
              propagation.
            </p>
          </details>
          <details class="contact-faq-item">
            <summary>Comment consulter mes services et mes factures&nbsp;?</summary>
            <p>
              Connectez-vous à l’<a href="/espace-client">Espace client</a> pour consulter les
              éléments rattachés à votre compte.
            </p>
          </details>
          <details class="contact-faq-item">
            <summary>Où trouver les offres et les tarifs&nbsp;?</summary>
            <p>
              Consultez le <a href="/offres">catalogue des offres</a>, la page
              <a href="/serveurs">Serveurs</a> ou la page <a href="/domaines">Domaines</a>.
            </p>
          </details>
          <details class="contact-faq-item">
            <summary>Le formulaire de contact est-il disponible&nbsp;?</summary>
            <p>
              Non. Dans cette version, contactez directement le support par e-mail à
              <a href="mailto:support@dataminer.sae.fr?subject=Demande%20d%27assistance"
                >support@dataminer.sae.fr</a
              >.
            </p>
          </details>
        </div>
      </section>
    </main>

    <div data-site-footer data-root="."></div>

    <script>
      window.DATAMINING_CONFIG = { apiBase: '/api' };
      window.DATAMINING = window.DATAMINING || {};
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
