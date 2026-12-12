# Cas d’utilisation garantis par le code livré

**Projet :** DataMining — SAÉ S3.01<br>
**État du dépôt examiné :** 11 décembre 2026<br>
**Périmètre :** pages de `projet/front/`, scripts JavaScript associés et routes/contrôleurs de `projet/back/`.

> **Précision sur « garantis ».** Ici, un cas est recensé parce qu’une action ou une réponse correspondante existe dans le code livré. Cela ne signifie ni que le parcours complet a été testé, ni que le service est opérationnel sur un déploiement donné. Les vérifications de code, la présence d’une route API, les essais locaux avec API simulée et les tests réels contre le serveur sont distingués. Un scénario prévu dans un cahier des charges ou seulement décrit dans une page commerciale n’est pas considéré comme une fonctionnalité opérationnelle.

## Légende

### Niveau d’implémentation

- **UI intégrée** : l’interface expose l’action et le JavaScript appelle l’API ou réalise l’interaction.
- **UI limitée** : une partie de l’action est présente, mais l’interface s’arrête avant l’objectif annoncé (par exemple, la configuration d’un serveur renvoie à la connexion).
- **API seulement** : une route existe dans le backend, mais aucune page du front ne propose ce parcours.
- **Incohérent / non garanti** : le code est présent, mais son contrat ou une dépendance empêche de garantir l’action.
- **Non livré** : aucune action utilisable correspondante n’a été trouvée dans le code livré.

### Niveau de vérification

- **Réussi en local** : observation dans la prévisualisation locale du front. Quand l’API est simulée, cela valide l’interface, pas le backend distant.
- **Partiel** : seule une partie du parcours ou un endpoint isolé a été vérifié.
- **Non exécuté** : statut figurant dans la matrice de recette au 11 décembre 2026.
- **Conditionnel** : la réussite dépend d’un composant ou d’un service qui n’a pas été vérifié.

Les cas non exécutés ne sont pas des échecs, mais ils ne peuvent pas être présentés comme validés. Le plan de recette contient aussi des tests prévus pour des fonctionnalités non livrées ; leur présence dans le plan ne prouve pas leur disponibilité.

## A. Cas d’utilisation par l’interface

| ID | Acteur et cas | Ce que le code permet réellement | Niveau | Vérification consignée |
|---|---|---|---|---|
| UC-PUB-01 | Visiteur/client — naviguer dans le site | Parcourir les pages publiques (Accueil, Offres, Serveurs, Domaines, Docs, Contact, Connexion) par les liens disponibles. Le Tableau de bord est atteint après une connexion réussie; il n’est pas un espace anonyme. | UI intégrée | Liens de navigation `WEB-02` réussis en prévisualisation locale. Les huit pages et leurs ressources ont chargé localement en HTTP 200 ; cela ne valide pas le déploiement distant après les changements. |
| UC-PUB-02 | Visiteur ou client — changer le thème | Basculer entre les thèmes clair et sombre. Le choix est enregistré dans `localStorage` sous `dm-theme` et réappliqué lors d’une navigation/recharge. | UI intégrée | `WEB-03` réussi en local, y compris la persistance observée après navigation et rechargement. Aucun audit WCAG de contraste n’est inclus. |
| UC-PUB-03 | Visiteur — consulter les offres et tarifs | L’accueil affiche les offres mises en avant présentes dans le catalogue; Offres charge les données de l’API, présente un tableau comparatif des offres espace/serveur et des prix d’autres services. Les montants et périodes viennent de l’API; les textes de présentation restent en partie statiques. En cas d’erreur, un message remplace les données indisponibles. | UI intégrée | `GET /api/offers` a répondu 200 depuis le client de recette. Les cartes avec réponse API simulée ont été contrôlées sur plusieurs largeurs en local. Les vérifications manuelles détaillées `CAT-02` à `CAT-04`, `CAT-08` à `CAT-10` restent non exécutées; `CAT-12` est échoué : l’API renvoie une période mensuelle pour l’offre `domaine`, alors que le plan prévoit une périodicité annuelle. |
| UC-PUB-04 | Visiteur — consulter les serveurs dédiés | La page Serveurs filtre les offres de type serveur et affiche tarif, période et caractéristiques disponibles. « Configurer » ouvre une modale nommant l’offre; fermer/Échap annule et « Continuer » mène à la connexion. Aucune configuration n’est enregistrée et l’offre choisie n’est pas transmise à une commande. | UI limitée | Mise en page des cartes avec données simulées contrôlée en local; action de configuration et CTA `CAT-09` non exécutés. Les valeurs serveur incomplètes de l’API ont une anomalie `CAT-11` non exécutée. |
| UC-PUB-05 | Visiteur — demander la disponibilité d’un nom de domaine | Saisir un nom et demander un résultat. L’interface affiche disponibilité, indisponibilité ou erreur et charge le tarif depuis l’offre `domaine`. Le backend compare le nom à la table locale `domaines`; il ne contacte aucun registre externe et ne réserve/n’achète pas le domaine. | UI intégrée, résultat limité aux données locales | Prix et états d’erreur contrôlés localement avec API simulée; `DOM-09` (indisponibilité) est marqué réussi dans la matrice. Les cas de disponibilité/préexistence `DOM-01`/`DOM-02` et les variantes de validation restent non exécutés. |
| UC-PUB-06 | Visiteur — rechercher une rubrique | Saisir un terme dans la recherche globale; après une courte temporisation, consulter les pages renvoyées par `/api/search?q=…` et ouvrir un résultat. Les résultats ne sont pas une recherche de commande ou de contenu complet; en cas d’erreur, un message est affiché. | UI intégrée | `WEB-04` à `WEB-06` (résultats, absence de résultat, clavier) non exécutés. Le test automatique API de recherche est présent dans le dépôt, mais sa présence ne vaut pas compte rendu d’exécution. |
| UC-PUB-07 | Visiteur — lire l’aide et utiliser le sommaire | Lire la documentation HTML et ouvrir ses onze ancres de sommaire. Les contenus décrivent les informations publiées et certaines routes API; ils ne rendent pas disponibles les fonctions absentes du front. | UI intégrée | Les onze ancres/sommaire ont été vérifiées en prévisualisation locale (`WEB-07`, réussi). |
| UC-PUB-08 | Visiteur — préparer une demande au support | Consulter les coordonnées, horaires, conseils et FAQ de Contact, puis ouvrir un lien `mailto:` vers le client de messagerie. Le site n’envoie pas de formulaire ni de ticket. | UI intégrée, envoi externe hors application | Page, FAQ et lien `mailto:` vérifiés en local. Le lancement du logiciel de messagerie et l’envoi d’un message n’ont pas été vérifiés. |
| UC-CLI-01 | Client existant — se connecter | Saisir courriel et mot de passe sur la page Connexion. Le formulaire appelle `POST /api/auth/login` avec le mécanisme CSRF du client API; en cas de succès, il redirige vers le tableau de bord; sinon, il affiche une erreur. Un compte préexistant est requis. | UI intégrée | Connexion valide/invalide et déconnexion `AUTH-01` à `AUTH-08` non exécutées dans la matrice. Le formulaire et les scripts ont chargé localement, ce qui ne valide pas l’authentification réelle. |
| UC-CLI-02 | Client connecté — consulter la synthèse du compte | Le tableau de bord demande `/api/dashboard` et affiche les informations du compte, les statistiques disponibles, les services, le nombre de factures impayées et les onglets de l’espace client. Si l’API renvoie 401, le JavaScript retourne à la connexion avec un message de session expirée. | UI intégrée, données protégées par session | `CLI-01` à `CLI-03` et `CLI-15`/`CLI-16` non exécutés. Le chargement local avec réponses simulées ne valide ni les données réelles ni le contrôle d’accès distant. |
| UC-CLI-03 | Client connecté — consulter ses services | Lire l’aperçu des services actifs ou ouvrir l’onglet Services pour afficher la liste renvoyée dans le tableau de bord. L’aperçu est paginé par cinq services; l’onglet Services présente la liste complète. Le bouton « Nouveau service » renvoie au catalogue, sans ajouter de service. | UI intégrée, consultation seule | `CLI-03` à `CLI-06`, `CLI-11` et `CLI-13` non exécutés. |
| UC-CLI-04 | Client connecté — consulter ses factures et demander un PDF | Lire les factures présentes dans le tableau de bord. Pour une facture dotée d’un identifiant, le lien PDF ouvre `/api/invoices/{id}/pdf`; l’accès est associé à la session du client. La génération/téléchargement dépend de TCPDF et de la configuration de stockage. | UI intégrée, PDF conditionnel | `CLI-07`, `CLI-08` et `DEP-05` non exécutés; disponibilité de TCPDF et conformité du fichier non validées. |
| UC-CLI-05 | Client connecté — consulter ses coordonnées | Ouvrir Paramètres et lire nom, courriel, téléphone et adresse. Les champs HTML sont `readonly`; la page renvoie vers Contact pour demander une modification. | UI intégrée, lecture seule | `CLI-09` non exécuté. La modification des coordonnées n’est pas livrée. |
| UC-CLI-06 | Client connecté — se déconnecter | Cliquer sur Déconnexion; le front appelle `POST /api/auth/logout`, puis revient à la page Connexion si l’appel réussit. | UI intégrée | `AUTH-08`, `CLI-10` et `CLI-20` non exécutés dans la matrice. |

## B. Capacités API sans parcours d’interface

Ces actions sont des capacités de l’API, pas des parcours proposés à l’utilisateur dans les huit pages du front. Les contrôleurs présents et les wrappers de `assets/js/api.js` ne constituent pas, à eux seuls, une recette réussie.

| ID | Capacité côté API | Limites observées | Vérification |
|---|---|---|---|
| UC-API-01 | Obtenir le client de la session (`GET /api/auth/me`) | Session requise; l’interface actuelle ne consomme pas cette route pour afficher le tableau de bord. | Non exécutée dans la campagne manuelle. |
| UC-API-02 | Lire le détail d’une offre (`GET /api/offers/{id}`) | Route présente; le front charge surtout la liste puis filtre les offres localement. Il n’existe pas de page de détail d’offre correspondante. | `CAT-05` non exécuté. |
| UC-API-03 | Lire les services et domaines d’un client (`GET /api/services`, `GET /api/services/domains`) | Session requise. Le tableau de bord utilise plutôt `GET /api/dashboard`; les pages du front n’appellent pas directement ces deux routes. | Non exécutée dans la campagne manuelle. |
| UC-API-04 | Lire, ajouter, retirer ou vider un panier (`GET/POST/DELETE /api/cart`) | Session requise; mutations avec CSRF. Aucun écran de panier n’est livré. **Incohérence bloquante à relever :** le wrapper fourni `API.cart.add()` envoie `offerId`, alors que `CartController::add()` lit `offreId`; l’ajout par le wrapper livré n’est donc pas garanti et risque de répondre « Offre introuvable ». Le retrait passe une clé composite encodée dans l’URL; le routeur ne décode pas explicitement ce paramètre avant de l’utiliser comme clé de session, donc le retrait est également à vérifier avant de le qualifier de fiable. | Tous les cas `CART-01` à `CART-14` non exécutés. Ne pas présenter la gestion du panier comme un parcours fonctionnel de l’interface. |
| UC-API-05 | Créer et consulter des commandes (`POST/GET /api/orders`, `/api/orders/{id}`) | Session requise; création avec CSRF et panier non vide. Le backend marque le paiement comme simulé, enregistre des lignes de services en base et vide le panier. Les commandes système de provisionnement sont commentées: aucun hébergement, serveur, DNS ou compte mail réel n’est créé. Aucune page n’appelle `API.orders`. | `ORD-01` à `ORD-25` non exécutés. Le contrat et le parcours complet ne sont pas validés. |
| UC-API-06 | Lister/consulter des factures directement (`GET /api/invoices`, `/api/invoices/{id}`) | Routes protégées par session; l’interface utilise les factures intégrées dans `/api/dashboard`. PDF conditionnel à TCPDF. | `FACT-01` à `FACT-18` et `DEP-05` non exécutés. |

**Point d’intégration du panier :** le backend lit `offreId`, tandis que le client JavaScript intégré envoie `offerId`. Il faut corriger et retester ce contrat avant de qualifier un parcours de commande d’utilisable depuis le client fourni. Un appel HTTP construit manuellement avec le nom de champ attendu par le contrôleur ne constitue pas une interface utilisateur livrée.

## C. Fonctions non livrées — à ne pas présenter comme des UC disponibles

- Créer un compte client, se faire inscrire depuis le site ou obtenir un compte sans intervention extérieure.
- Réinitialiser un mot de passe : le lien « Mot de passe oublié ? » prépare seulement un courriel `mailto:`; il n’existe pas de flux de réinitialisation dans l’application.
- Modifier les coordonnées depuis Paramètres.
- Ajouter au panier, voir le panier, choisir des options, passer à une confirmation d’achat ou consulter son historique de commandes depuis le front.
- Payer par carte ou utiliser un prestataire de paiement : l’état de paiement côté commande est simulé.
- Provisionner réellement un espace web, un serveur dédié, une base, une boîte aux lettres, un lot de courriels, une zone DNS ou un domaine à partir d’une commande.
- Vérifier un domaine auprès d’un registre, l’enregistrer ou le renouveler réellement. Le contrôle actuel ne consulte que les données locales.
- Envoyer une campagne de courriels, administrer des boîtes mail, restaurer une sauvegarde ou gérer un service depuis l’espace client.
- Envoyer un formulaire de support ou créer un ticket.
- Administrer les clients, les offres, le contenu ou les rôles depuis un portail d’administration.

Les mentions de sauvegardes, quotas, Postfix/Dovecot, DNS ou provisionnement dans les pages sont des contenus de présentation; elles ne prouvent pas qu’une opération correspondante est disponible dans l’interface ou active sur un serveur.

## D. État des vérifications au 11 décembre 2026

- Vérifiés depuis la VM cliente : `GET /api/csrf` et `GET /api/offers` ont répondu HTTP 200; la liste a renvoyé neuf offres actives. Cela valide ces réponses API à la date de campagne, pas le parcours complet du catalogue dans le navigateur.
- Vérifications locales du front : les huit pages, ressources CSS/JS, navigation supérieure, thème, ancres de documentation, rendu responsive des cartes avec données simulées et certains états d’erreur de la page Domaines ont été observés. Les détails et réserves figurent dans [`tests-manuels/SUIVI_CAMPAGNE_2026-12-11.md`](tests-manuels/SUIVI_CAMPAGNE_2026-12-11.md).
- Les statuts individuels restent ceux de [`tests-manuels/MATRICE_EXECUTION.csv`](tests-manuels/MATRICE_EXECUTION.csv). Les parcours d’authentification, de tableau de bord, de panier, de commande et de facture y sont majoritairement **Non exécutés**.
- Le dépôt contient une suite de tests de contrat API, mais une suite écrite ou un plan de test ne constitue pas une preuve d’exécution. Aucun résultat de cette suite n’est revendiqué ici.

## Références de code

- Routes : [`back/public/index.php`](back/public/index.php)
- Contrôleurs : [`back/app/Controllers/`](back/app/Controllers/)
- Client API front : [`front/assets/js/api.js`](front/assets/js/api.js)
- Interactions globales : [`front/assets/js/app.js`](front/assets/js/app.js)
- Scripts de page : [`front/assets/js/pages/`](front/assets/js/pages/)
- Documentation des routes : [`DOC.md`](DOC.md)
- Vue UML synthétique : [`../cahier-des-charges/docs/DIAGRAMMES_UML.md`](../cahier-des-charges/docs/DIAGRAMMES_UML.md)
