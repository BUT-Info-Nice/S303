# Scénarios utilisateurs de l’application DataMining

**État du code et des essais consultés :** 11 décembre 2026<br>
**Références :** vues PHP `back/app/Views/pages/`, scripts statiques `front/assets/js/`, API PHP et campagne de recette du dépôt.

> Ce document décrit des scénarios fondés sur l’application livrée, pas les parcours idéaux du cahier des charges. Les scénarios d’interface sont séparés des opérations accessibles uniquement par API. Un scénario marqué « présent dans le code » n’est pas réputé testé tant que la campagne ne le confirme pas.

## Acteurs

- **Visiteur** : personne qui consulte le site public sans session client.
- **Client existant** : personne disposant déjà d’un compte et pouvant ouvrir une session.
- **Consommateur de l’API** : outil ou personne qui appelle directement les routes REST; ce n’est pas une interface proposée au grand public.
- **Support externe** : destinataire d’un courriel préparé par le client de messagerie de l’utilisateur; l’application ne reçoit pas la demande.

## SC-01 — Découvrir les services et comparer le catalogue

**Acteur :** visiteur.<br>
**Précondition :** les pages sont accessibles; pour charger les tarifs, l’API du catalogue répond.

1. Le visiteur ouvre `/`, rendu depuis `back/app/Views/pages/home.php`.
2. L’accueil charge les offres depuis `GET /api/offers`, affiche les offres mises en avant et calcule des statistiques de catalogue à partir des données reçues.
3. Il ouvre Offres pour consulter le tableau comparatif des offres espace/serveur, les périodes et les prix fournis par l’API.
4. Il peut ouvrir Serveurs ou Domaines pour lire les informations spécifiques.
5. Le CTA « Choisir » d’une offre renvoie vers Connexion; « Configurer » sur la page Serveurs ouvre une modale dont le bouton Continuer renvoie lui aussi vers Connexion.

**Résultat réel :** le visiteur peut examiner les informations publiées et se rendre sur la connexion. La sélection n’est pas ajoutée au panier, transmise à la connexion ou conservée pour un achat. Le scénario s’arrête avant commande et paiement.

**Branches et erreurs :** si le catalogue ne répond pas, les pages prévues affichent un message d’indisponibilité; elles ne peuvent pas promettre une valeur de prix récupérée du backend. Les descriptions de services et certains éléments de présentation restent statiques.

**État de test :** `GET /api/offers` a été vérifié en HTTPS depuis le client de recette. Les cartes ont été vérifiées localement avec une API simulée et à plusieurs largeurs. Les cas manuels d’affichage/comparaison `CAT-02` à `CAT-04` et les appels à l’action `CAT-09` ne sont pas exécutés; `CAT-12` est échoué (l’offre domaine est renvoyée mensuelle alors que le plan attend une période annuelle).

## SC-02 — Rechercher une rubrique depuis le site

**Acteur :** visiteur ou client.<br>
**Précondition :** la page comporte le champ global de recherche et l’API de recherche est accessible.

1. L’utilisateur saisit un mot-clé dans « Rechercher un service… ».
2. Après une temporisation, le front interroge `GET /api/search?q=…`.
3. Le menu affiche les résultats autorisés par la réponse; sélectionner un résultat ouvre sa page.
4. Cliquer hors du menu le ferme. La flèche bas permet de placer le focus sur le premier résultat.

**Résultat réel :** la recherche renvoie les pages internes indexées dans `pages_recherche`. Lorsqu’un client est connecté, elle inclut aussi ses propres services (nom et statut) et mène à l’onglet Services du tableau de bord. Elle ne recherche pas dans les commandes ou les factures et n’expose pas les services d’un autre client.

**Branches et erreurs :** aucun résultat affiche un état vide; une indisponibilité de l’API affiche un message d’erreur. Les cibles sont filtrées pour éviter les URL externes dans les résultats.

**État de test :** `WEB-04`, `WEB-05` et `WEB-06` sont non exécutés. Aucun résultat fonctionnel n’est affirmé.

## SC-03 — Vérifier un nom de domaine

**Acteur :** visiteur.<br>
**Précondition :** l’API de vérification et l’offre de domaine sont disponibles.

1. L’utilisateur ouvre Domaines et saisit un nom, généralement avec une extension visible dans la présentation (`.fr`, `.com` ou `.eu`).
2. Il clique sur Vérifier; un champ vide produit un avertissement local sans appel de recherche.
3. Pour un nom renseigné, le front appelle `GET /api/services/domains/check?name=…` et bloque le bouton pendant la requête.
4. L’API normalise/valide la saisie, puis compare le nom à la table locale `domaines`.
5. Le front affiche soit « disponible », soit « pas disponible », soit une erreur; le prix affiché provient de l’offre active `domaine`.

**Résultat réel :** « disponible » signifie seulement que le nom ne figure pas dans la base locale du projet et passe ses contrôles de format. Cela ne prouve pas sa disponibilité mondiale, ne réserve pas le domaine et ne l’enregistre pas auprès d’un registre.

**Branches et erreurs :** nom vide, saisie invalide, extension refusée par l’API, API en erreur ou tarif absent. Les erreurs ne doivent pas être présentées comme une disponibilité positive.

**État de test :** les états d’erreur et le chargement du tarif ont été observés localement avec réponses simulées; `DOM-09` est marqué réussi dans la matrice. Les tests métier de domaine disponible, déjà enregistré et normalisation (`DOM-01` à `DOM-03`) restent non exécutés.

## SC-04 — Examiner une offre de serveur et tenter de la configurer

**Acteur :** visiteur.<br>
**Précondition :** `GET /api/offers` renvoie des offres de type serveur.

1. L’utilisateur ouvre Serveurs.
2. Les cartes affichent le nom, le prix, la période et les ressources disponibles; une donnée absente est présentée comme non renseignée.
3. Il clique sur Configurer : une modale affiche le serveur choisi.
4. Il peut annuler, cliquer hors de la modale ou appuyer sur Échap pour la fermer.
5. Continuer ouvre `client/login.html`.

**Résultat réel :** la modale est un point de navigation vers l’authentification, pas un configurateur. Aucun choix de ressources, sauvegarde, commande ou provisionnement n’a lieu. La page de connexion ne reçoit pas l’identifiant de l’offre.

**État de test :** cartes testées pour leur rendu responsive avec des données simulées; le parcours de configuration/CTA n’est pas validé (`CAT-09` non exécuté).

## SC-05 — Lire la documentation et contacter l’équipe

**Acteur :** visiteur ou client.

1. Depuis le menu, l’utilisateur ouvre Docs et choisit l’une des onze rubriques du sommaire pour se déplacer dans la page.
2. Il peut ouvrir Contact, consulter les horaires, conseils et FAQ, puis sélectionner Préparer un e-mail ou le lien de support.
3. Le navigateur transmet un lien `mailto:` au logiciel de messagerie éventuellement configuré.
4. L’utilisateur rédige et envoie son message depuis ce logiciel, hors de l’application DataMining.

**Résultat réel :** le site affiche des informations et prépare une adresse/objet d’e-mail. Il n’y a ni formulaire de contact, ni stockage de ticket, ni accusé de réception applicatif. Le délai de réponse annoncé est du contenu éditorial, pas une mesure du système.

**État de test :** les onze ancres, la FAQ et le lien `mailto:` ont été vérifiés en prévisualisation locale. Le lancement d’un client de messagerie et l’envoi d’un courriel n’ont pas été vérifiés.

## SC-06 — Connexion d’un client déjà inscrit

**Acteur :** client existant.<br>
**Précondition :** le client possède un compte valide; l’API, la session et le stockage client sont disponibles.

1. L’utilisateur ouvre Espace client puis la page Connexion.
2. Il saisit son adresse électronique et son mot de passe. Les champs vides sont bloqués côté navigateur.
3. Le client API obtient un jeton CSRF, puis transmet les identifiants à `POST /api/auth/login`.
4. Si l’authentification réussit, le front efface le champ mot de passe et ouvre `dashboard.html`.
5. Si la connexion échoue, un message est affiché. Si la session du tableau de bord expire, le front retourne à Connexion avec un avis de session expirée.

**Résultat réel :** connexion d’un compte existant seulement. Aucun formulaire de création de compte n’est livré.

**Limite du lien « Mot de passe oublié ? » :** il ouvre un `mailto:` destiné au support; il ne déclenche ni vérification d’identité, ni jeton, ni réinitialisation de mot de passe.

**État de test :** les cas de connexion, échec et expiration de session de la matrice (`AUTH-01` à `AUTH-16`) n’ont pas été exécutés dans la campagne consignée. La page et ses scripts ont chargé localement, ce qui n’établit pas qu’un login réel fonctionne.

## SC-07 — Consulter l’espace client

**Acteur :** client connecté.<br>
**Précondition :** une session valide; l’API `/api/dashboard` renvoie des données pour ce compte.

1. Le tableau de bord charge le profil, les statistiques, les services et les factures.
2. Dans Overview, l’utilisateur consulte les allocations/consommations disponibles, les factures impayées et un aperçu paginé (cinq services au plus par page; l’intitulé « Services actifs » ne filtre pas le statut dans le script).
3. Il ouvre Services pour lire toute la liste; l’aperçu peut être parcouru avec les commandes de pagination.
4. « Nouveau service » ouvre le catalogue public; il n’ajoute rien au compte.
5. L’utilisateur peut ouvrir Paramètres pour lire ses coordonnées.

**Résultat réel :** consultation seulement. Les valeurs de consommation absentes restent indiquées comme indisponibles; l’interface ne calcule pas une mesure de consommation réelle à partir d’une simple allocation. Les paramètres sont en lecture seule.

**Branches et erreurs :** une réponse 401 déclenche le retour à Connexion; une autre erreur affiche un message et marque les données comme indisponibles. L’API protège les données par session; l’accès à l’URL HTML seule n’est pas une preuve d’accès aux données.

**État de test :** les cas du tableau de bord et ses données (`CLI-01` à `CLI-17`) sont non exécutés dans la matrice. La page a été chargée localement avec réponses API simulées, sans valider le compte réel ni l’isolation des données.

## SC-08 — Consulter une facture, demander le PDF et quitter la session

**Acteur :** client connecté.<br>
**Précondition :** factures accessibles dans la réponse du tableau de bord; pour le PDF, facture identifiable et TCPDF/configuration backend compatibles.

1. L’utilisateur ouvre l’onglet Factures et lit numéro, dates, montant TTC et statut.
2. Si une ligne possède un identifiant, il clique sur PDF; le navigateur ouvre `/api/invoices/{id}/pdf` dans un nouvel onglet.
3. Il peut revenir au tableau de bord et consulter les autres onglets.
4. Il clique sur Déconnexion; le front appelle l’API avec le jeton CSRF, puis revient à Connexion si l’appel aboutit.

**Limites :** la facture et son statut proviennent de l’application; ils ne prouvent pas qu’un paiement bancaire a été reçu. TCPDF produit le modèle graphique complet; si la dépendance manque, un fallback PDF minimal permet le téléchargement, sans garantir l'habillage de l'annexe A.

**État de test :** `CLI-07`, `CLI-08`, `CLI-10`, `AUTH-08` et `DEP-05` non exécutés.

## SC-09 — Changer l’apparence du site

**Acteur :** visiteur ou client.<br>
**Précondition :** JavaScript actif et stockage local du navigateur disponible.

1. Depuis une page du site, l’utilisateur active le bouton de thème.
2. Le site bascule entre le mode clair et le mode sombre et met à jour l’icône.
3. Après navigation ou rechargement dans le même navigateur, le choix enregistré sous `dm-theme` est réappliqué.

**Limite :** le choix est local au navigateur; il n’est pas enregistré dans le compte client. Le test ne constitue pas un audit de contraste ou d’accessibilité.

**État de test :** `WEB-03` réussi en prévisualisation locale, sur les formats/états rapportés dans [`SUIVI_CAMPAGNE_2026-12-11.md`](tests-manuels/SUIVI_CAMPAGNE_2026-12-11.md).

## SC-API-01 — Panier et commande par appels API directs (pas un parcours du site)

**Acteur :** consommateur de l’API.<br>
**Préconditions :** session authentifiée, jeton CSRF valide et environnement de test réinitialisable. Ce scénario ne dispose d’aucun écran de panier ni de validation d’achat dans le front.

1. Le consommateur ouvre une session avec `POST /api/auth/login`.
2. Il appelle `POST /api/cart` avec le champ lu par le contrôleur (`offreId`) et ses options, puis vérifie `GET /api/cart`.
3. Les routes de retrait (`DELETE /api/cart/{id}`) et de vidage (`DELETE /api/cart`) sont déclarées. Le retrait est à vérifier : la clé de ligne est composite/encodée par le wrapper, et le routeur n’effectue pas de décodage explicite du paramètre avant son usage comme clé de session.
4. Avec un panier non vide, il appelle `POST /api/orders`.
5. Le backend crée une commande, marque le paiement comme simulé, enregistre des services en base, tente de créer une facture et vide le panier. Les commandes système nécessaires pour créer les services réels sont commentées.
6. Il peut ensuite consulter ses commandes par `GET /api/orders` et `/api/orders/{id}`.

**Blocage de l’intégration fournie :** `API.cart.add()` envoie le nom `offerId`, tandis que `CartController::add()` lit `offreId`. L’ajout via le wrapper JavaScript livré n’est donc pas garanti. Le scénario ci-dessus décrit le contrat attendu côté contrôleur avec un appel construit manuellement, pas un chemin fiable offert au client web.

**État de test :** `CART-01` à `CART-14` et `ORD-01` à `ORD-25` non exécutés. Ce scénario API n’est pas validé et ne doit pas être présenté comme un achat disponible.

## Scénarios qui ne sont pas disponibles dans cette version

| Demande utilisateur | Comportement réellement trouvé |
|---|---|
| Créer un compte | Aucun formulaire/endpoint d’inscription; le lien « Choisissez une offre » affiche le catalogue. |
| Récupérer un mot de passe | Lien `mailto:` vers le support, sans processus de récupération. |
| Acheter une offre depuis le catalogue | Le CTA mène à la connexion; aucun panier ni checkout n’est relié au front. |
| Configurer/lancer un serveur | La modale est informative et renvoie à Connexion; aucun paramètre n’est appliqué. |
| Enregistrer un domaine | La page vérifie une présence locale; aucune commande de réservation auprès d’un registre. |
| Modifier un profil | Coordonnées affichées en lecture seule. |
| Envoyer un ticket | Adresse `mailto:` uniquement. |
| Gérer les courriels, restaurer des sauvegardes ou administrer le compte | Descriptions de services, sans écrans opératoires correspondants. |

## Sources et statut de recette

- Interfaces et scripts : [`front/`](front/), notamment [`assets/js/pages/`](front/assets/js/pages/).
- Contrat de routes : [`DOC.md`](DOC.md) et [`back/public/index.php`](back/public/index.php).
- Code des contrôleurs : [`back/app/Controllers/`](back/app/Controllers/).
- Statuts précis : [`tests-manuels/MATRICE_EXECUTION.csv`](tests-manuels/MATRICE_EXECUTION.csv) et compte rendu [`tests-manuels/SUIVI_CAMPAGNE_2026-12-11.md`](tests-manuels/SUIVI_CAMPAGNE_2026-12-11.md).
- Inventaire UC et distinctions UI/API : [`CAS_UTILISATION_GARANTIS.md`](CAS_UTILISATION_GARANTIS.md).
