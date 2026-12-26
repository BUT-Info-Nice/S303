# Guide complet des pages du site DataMining

**Périmètre :** les pages rendues depuis `projet/back/app/Views/pages/`, leurs scripts JavaScript statiques et les réponses de l’API auxquelles ces scripts sont reliés.<br>
**État décrit :** templates PHP serveur et ressources front statiques du dépôt.

> **Comment lire ce guide.** Il décrit le fonctionnement constaté dans le dépôt, pas toutes les intentions de la direction artistique ni les promesses commerciales affichées à l’écran. Une page peut présenter un service sans permettre de l’acheter ou de l’exécuter. Les éléments **dynamiques** sont alimentés par le code/API; les éléments **informatifs** sont du contenu statique; les limites et tests connus sont précisés page par page.

> La table de `cahier-des-charges/docs/DA.md` § 5.1 est une architecture d’information de conception. Elle mentionne notamment une inscription, un formulaire, un panier ou des fonctions de gestion qui ne sont pas tous présents dans le front livré. Ce guide fait foi pour la description des pages réellement présentes; il ne transforme pas les éléments cibles de la DA en fonctions disponibles.

## 1. Vue d’ensemble

| Page | Fichier | Rôle principal | Script de page | Données/appels principaux |
|---|---|---|---|---|
| Accueil | [`back/app/Views/pages/home.php`](back/app/Views/pages/home.php) | Présenter la société et orienter vers les offres et les pages spécialisées; rendu serveur via `PageController`/`View::render()`. | [`home.js`](front/assets/js/pages/home.js) | `GET /api/offers` |
| Offres / Tarification | [`back/app/Views/pages/offres.php`](back/app/Views/pages/offres.php) | Afficher les offres, prix et tableau comparatif. | [`home.js`](front/assets/js/pages/home.js) | `GET /api/offers` |
| Serveurs dédiés | [`back/app/Views/pages/serveurs.php`](back/app/Views/pages/serveurs.php) | Présenter les offres de serveur et ouvrir une modale qui redirige vers la connexion. | [`serveurs.js`](front/assets/js/pages/serveurs.js) | `GET /api/offers` puis filtrage des offres de type `serveur` |
| Domaines & mail | [`back/app/Views/pages/domaines.php`](back/app/Views/pages/domaines.php) | Afficher le tarif de domaine et vérifier un nom par rapport aux données locales. | [`domaines.js`](front/assets/js/pages/domaines.js) | `GET /api/offers`, `GET /api/services/domains/check?name=…` |
| Documentation | [`back/app/Views/pages/docs.php`](back/app/Views/pages/docs.php) | Fournir des informations, une aide et une référence API dans une page à sommaire. | Code de page intégré + interactions globales | Texte statique; recherche globale si utilisée |
| Contact & support | [`back/app/Views/pages/contact.php`](back/app/Views/pages/contact.php) | Donner les coordonnées et préparer un contact par courriel. | Interactions HTML natives + interactions globales | Aucun envoi de formulaire par l’API |
| Connexion | [`back/app/Views/pages/login.php`](back/app/Views/pages/login.php) | Authentifier un compte client préexistant. | [`login.js`](front/assets/js/pages/login.js) | `GET /api/csrf`, `POST /api/auth/login` |
| Tableau de bord | [`back/app/Views/pages/dashboard.php`](back/app/Views/pages/dashboard.php) | Consulter les données liées à une session client et se déconnecter. | [`dashboard.js`](front/assets/js/pages/dashboard.js) | `GET /api/dashboard`, `GET /api/offers`, `POST /api/auth/logout`; PDF par `/api/invoices/{id}/pdf` |

## 2. Éléments communs aux pages

### En-tête et navigation

Les pages partagent la marque DataMining et un menu vers Accueil, Offres, Serveurs, Domaines, Docs, Contact et Espace client. La page courante est signalée par `aria-current` dans les pages publiques. Depuis la page de connexion, Espace client pointe sur la connexion; depuis le tableau de bord, il pointe sur ce dernier.

La recherche globale apparaît sur toutes ces pages **sauf** `client/login.html`. Le bouton de thème clair/sombre est présent sur les huit pages. Les pages ont aussi un fil d’Ariane; les pages client ajoutent le contexte « Espace client ».

### Recherche globale

`front/assets/js/app.js` attend environ 200 ms après la saisie puis appelle `GET /api/search?q=…`. Le menu affiche une courte liste de pages indexées, pas une recherche plein texte dans les commandes, les factures ou toutes les pages. Cliquer sur un résultat ouvre son chemin interne; cliquer à l’extérieur ferme le menu. La flèche bas place le focus sur le premier résultat. Une réponse vide ou une erreur API produit un état de message.

Cette recherche est distincte des formulaires de catalogue et de disponibilité de domaine. Les cas de recherche sont présents dans l’interface, mais `WEB-04` à `WEB-06` sont non exécutés dans la matrice consultée.

### Thème, onglets, modales et pied de page

- Le thème est basculé par le bouton commun et mémorisé dans `localStorage` sous `dm-theme`; l’icône est synchronisée lors de la navigation/recharge.
- Le script partagé gère les onglets (`data-tabs`), les boutons génériques d’ouverture/fermeture de modale et expose une fonction toast. Les onglets sont effectivement utilisés sur le tableau de bord; la modale de configuration serveur possède son propre branchement. Le toast est un utilitaire partagé, pas une action métier reliée à un parcours d’achat.
- Le pied de page répète la marque, l’adresse de support, les liens de services, ressources et espace client, ainsi que les mentions de projet/TVA.
- Les pages chargent `assets/css/design-system.css` et `assets/css/pages.css`. Les pages client réutilisent ces feuilles avec les chemins relatifs `../assets/css/…`.

### Client API partagé

`front/assets/js/api.js` utilise `window.DATAMINING_CONFIG.apiBase` (valeur posée à `/api` dans les pages). Il centralise `fetch`, les cookies de même origine, l’interprétation des erreurs JSON et l’acquisition automatique du jeton CSRF pour les requêtes de modification. Les méthodes `cart` et `orders` existent dans ce client, mais aucune page HTML ne les appelle pour proposer un panier ou un achat.

## 3. Description détaillée par page

## 3.1 Accueil — `back/app/Views/pages/home.php`

### Objectif et contenu

L’accueil sert de page de présentation et de distribution vers le catalogue :

1. **Bandeau principal (hero)** : badge de disponibilité/sauvegarde, titre sur l’hébergement web, les bases de données et les serveurs, paragraphe de présentation et deux boutons, **Voir les offres** et **Serveurs dédiés**.
2. **Offres mises en avant** : une grille de trois cartes initialement représentées par des squelettes de chargement.
3. **Architecture & fiabilité** : quatre cartes de présentation — Apache/PHP et bases, sauvegarde rsync, DNS/domaines, mail et campagnes.
4. **En chiffres** : nombre/plage des formules web et nombre/noms des serveurs, calculés depuis le catalogue; conservation annoncée de six mois affichée en statique.

### Fonctionnement dynamique

`home.js` demande la liste d’offres via `GET /api/offers`. La grille de l’accueil ne choisit pas automatiquement toutes les offres mises en avant par le backend : elle recherche les identifiants `hw-s`, `hw-xxl` et `sd-x`, puis construit les cartes trouvées. Elle rend le nom, le type, le prix HT, la période et les caractéristiques disponibles. Pour une offre serveur, le CTA mène à Serveurs; pour les autres cartes, il mène à Connexion. Le choix n’est pas transmis à une commande.

Les statistiques comptent les offres de type `espace` et `serveur`; la plage d’espace est calculée sur les tailles renseignées. La carte « Conservation sauvegarde — 6 mois / rsync quotidien » est un texte fixe, pas une métrique interrogée sur un serveur.

### États et limites

Pendant le chargement, les squelettes restent visibles. Si l’API échoue, les cartes et statistiques affichent des messages d’indisponibilité. Les textes d’architecture et les promesses de disponibilité, sauvegardes, DNS ou mail sont informatifs; l’accueil ne crée aucun service.

**Script :** `assets/js/pages/home.js`, commun aussi à Offres.<br>
**Vérification consignée :** page et ressources chargées localement; cartes testées avec données d’API simulées et en responsive. L’affichage manuel avec le backend réel reste à distinguer des appels `GET /api/offers` vérifiés isolément.

## 3.2 Offres / Tarification — `back/app/Views/pages/offres.php`

### Objectif et contenu

Cette page détaille les tarifs et services annoncés :

1. **Tarification** : trois cartes d’offres mises en avant (la même sélection d’identifiants que l’accueil), puis un tableau comparatif.
2. **Tableau comparatif** : colonnes Formule, Espace, Courriels, Bases, Prix HT et Action. Les lignes sont construites à partir des offres actives de type `espace` ou `serveur`; les autres types ne sont pas ajoutés à ce tableau.
3. **Services inclus** : cartes informatives Bases de données, Noms de domaine, Envoi de mails par lots et Sauvegarde. Les prix de base et de domaine sont insérés depuis les offres identifiées `base` et `domaine`; les descriptions, quotas et mentions de sauvegarde sont statiques.

### Actions et données

La page utilise le même `home.js` et le même `GET /api/offers` que l’accueil. Dans le tableau, une offre de serveur mène à `serveurs.html` par **Configurer**; une offre espace mène à `client/login.html` par **Choisir**. Aucun CTA ne transmet l’identifiant choisi au formulaire de connexion ni ne déclenche l’API panier/commande.

En cas de données absentes, le script utilise des tirets ou « Indisponible » selon le composant. En cas d’erreur de l’API, il affiche un message pour la grille et le tableau et marque les statistiques comme indisponibles si la page les contient.

**À ne pas confondre :** la mention HT/TVA, les nombres de courriels, les sauvegardes et les services décrits dans les cartes présentent le catalogue; ils ne constituent pas une interface de commande, de création de base, de domaine, de boîte mail ou de sauvegarde.

**Script :** `assets/js/pages/home.js`.<br>
**Vérification consignée :** rendu responsive des cartes avec API simulée; `CAT-02` à `CAT-04` et les CTA restent non exécutés dans la recette manuelle. `CAT-12` est échoué : la période renvoyée pour l’offre `domaine` est mensuelle alors que le plan de recette attend une période annuelle.

## 3.3 Serveurs dédiés — `back/app/Views/pages/serveurs.php`

### Objectif et contenu

La première section présente la grille dynamique des serveurs. La seconde, **Ce qui est inclus**, affiche des informations statiques sur l’accès root, les bases et le mail, la sauvegarde rsync et le provisionnement annoncé.

### Grille et modale

`serveurs.js` charge les offres actives et filtre `type === 'serveur'`. Chaque carte montre le nom, le prix et sa période; elle affiche également cœurs, RAM, stockage SSD et, si l’API la fournit, bande passante. Une caractéristique absente est rendue « Non renseigné ». Si aucune offre serveur ne ressort, la grille affiche un état vide; en cas d’erreur API, elle affiche un message d’erreur.

Le bouton **Configurer** ouvre `#server-config-modal`, remplace le nom générique par le nom de l’offre et propose :

- **Annuler**, fermeture par le bouton commun;
- clic sur l’arrière-plan, fermeture;
- touche Échap, fermeture;
- **Continuer**, navigation vers `client/login.html`.

La modale n’a pas de champs de configuration. La sélection n’est pas ajoutée à un panier et n’est pas conservée dans l’URL de connexion. L’écran ne provisionne pas de serveur.

**Script :** `assets/js/pages/serveurs.js`; données obtenues via `api.offers.byType('serveur')`, qui charge `/api/offers` puis filtre dans le navigateur.<br>
**Vérification consignée :** affichage responsive des cartes avec données simulées; parcours du bouton/modale/CTA non exécuté (`CAT-09`). Les caractéristiques `cpus`, `ram_go` ou `stockage_go` manquantes dans certaines offres sont signalées dans la matrice (`CAT-11`, non exécuté).

## 3.4 Domaines & mail — `back/app/Views/pages/domaines.php`

### Objectif et contenu

La page comporte deux blocs :

1. **Noms de domaine** : champ de vérification et cartes `.fr`, `.com`, `.eu` présentant chacune un prix et une description d’usage.
2. **Courriels & campaigns** : deux cartes statiques sur les boîtes aux lettres et l’envoi par lots; elles mentionnent Postfix/Dovecot, un quota présenté de 1 Go par boîte, des lots de 1 000 et une taille maximale de message indiquée de 5 Mo.

Le second bloc et la majorité du texte sont informatifs : il n’existe pas ici de formulaire de création de boîte ni d’outil d’envoi de campagne.

### Prix et vérification

`domaines.js` charge l’offre active `domaine` via la liste d’offres et place son même prix/période dans les trois badges d’extension. En l’absence d’offre ou en cas d’erreur, les badges passent à « Indisponible » et une alerte explique que le tarif manque.

Pour vérifier un nom, l’utilisateur saisit une valeur puis clique **Vérifier** :

- une saisie vide produit un avertissement local et redonne le focus au champ;
- pendant l’appel, le bouton est désactivé et affiche « Vérification… »;
- le front appelle `GET /api/services/domains/check?name=…`;
- le résultat affiche « Disponible » ou « Ce nom de domaine n’est pas disponible »; une erreur s’affiche comme « Vérification impossible »;
- modifier le champ efface le résultat précédent.

Le backend normalise/valide l’entrée et compare le nom avec la table locale `domaines`. Ce n’est pas une interrogation d’un registre externe; le site ne réserve, n’achète ni n’enregistre le nom. La page met en avant `.fr`, `.com` et `.eu`, mais le contrôle de format du backend accepte syntaxiquement toute extension alphabétique de deux à six lettres; un nom sans point est traité comme un `.fr`, tandis qu’un nom à plusieurs points est rejeté. Le résultat dépend des données locales et non d’une transaction d’achat.

**Script :** `assets/js/pages/domaines.js`.<br>
**Vérification consignée :** chargement des prix et certaines erreurs testés localement avec réponses simulées; `DOM-09` est marqué réussi. Les cas métier domaine déjà pris/disponible restent non exécutés.

## 3.5 Documentation — `back/app/Views/pages/docs.php`

### Objectif et structure

La page est un centre d’aide HTML en deux zones : un sommaire latéral et le contenu correspondant. Le sommaire est regroupé en quatre catégories et onze ancres :

1. **Bien démarrer** : Commencer, Offres et services, Noms de domaine;
2. **Autres services** : Bases et courriels, Sauvegardes;
3. **Votre compte** : Espace client, Commandes et factures, Contact et support;
4. **Référence technique** : API et intégration, Sessions et sécurité, Dépannage.

Le script intégré met à jour le lien actif pendant le défilement (seuil de lecture autour de 132 px) et synchronise `aria-current="location"`. Le clic sur un lien du sommaire mène à son ancre. Le reste du contenu est statique et n’est pas chargé comme un article depuis l’API.

### Informations apportées

- **Commencer** : ordre conseillé pour visiter Offres, Serveurs/Domaines puis Connexion.
- **Offres et services** : renvoi vers les pages catalogue.
- **Noms de domaine** : explication du formulaire et de la limite du contrôle local.
- **Bases/courriels** et **Sauvegardes** : contenu de présentation, avec une note indiquant qu’il ne confirme pas le fonctionnement réel d’un service donné.
- **Espace client** : session, synthèse et données éventuellement inconnues.
- **Commandes et factures** : description de capacités API, paiement simulé et PDF si disponibles. Cette section ne crée pas un écran panier/checkout qui n’existe pas.
- **Contact/support** : lien `mailto:` et conseils de diagnostic.
- **API et intégration** : table de principales routes, méthodes de session/CSRF et exemple `API.offers.list()`.
- **Sécurité** et **Dépannage** : conseils et tableau des erreurs courantes.

**Point de lecture :** les routes panier/commande listées dans la documentation sont des routes backend; aucune page de ce site ne les relie à un parcours complet d’achat. Pour la séparation détaillée entre interface et API, voir [`CAS_UTILISATION_GARANTIS.md`](CAS_UTILISATION_GARANTIS.md).

**Script de page :** petit script intégré pour l’état actif du sommaire; le champ global de recherche et le thème sont gérés par les scripts communs.<br>
**Vérification consignée :** les onze liens/ancres du sommaire ont été activés localement (`WEB-07`, réussi).

## 3.6 Contact & support — `back/app/Views/pages/contact.php`

### Objectif et contenu

La page réunit l’adresse de support et des conseils avant contact :

- **Contacter le support** : lien « Préparer un e-mail » vers `support@datamining.fr` avec objet d’assistance et rappel de l’adresse;
- **Horaires d’accueil** : du lundi au vendredi, 9 h–18 h;
- **Temps de réponse** : délai annoncé de 24 h ouvrées et texte sur le support prioritaire en cas de service suspendu;
- **Préparer la demande** : service concerné, étapes déjà tentées, message d’erreur; avertissement de ne pas envoyer de mot de passe, cookie ou jeton CSRF;
- **Liens utiles** : Docs, Espace client, Offres;
- **FAQ** : trois éléments repliables natifs `<details>` sur le formulaire, l’espace client, les offres et tarifs.

### Fonctionnement et limites

La page ne possède pas de champ de saisie, de `POST` ou d’endpoint de support. Un lien `mailto:` délègue la rédaction/l’envoi au logiciel de messagerie de l’utilisateur; l’application ne reçoit aucun ticket et ne confirme pas l’envoi. Les horaires et délais sont des informations affichées, pas une mesure automatique de disponibilité ou de temps de réponse.

**Script de page :** aucun script métier; les détails FAQ utilisent le comportement HTML natif.<br>
**Vérification consignée :** mise en page responsive, accordéon FAQ et lien `mailto:` contrôlés localement; le lancement du client mail et l’envoi du message ne sont pas vérifiés.

## 3.7 Connexion à l’espace client — `back/app/Views/pages/login.php`

### Objectif et éléments visibles

La page propose un formulaire avec adresse électronique (`type=email`, obligatoire) et mot de passe (`type=password`, obligatoire), un message d’alerte, le bouton **Se connecter**, le lien **Mot de passe oublié ?** et un lien **Pas encore client ? Choisissez une offre**. Le lien de navigation supérieur Espace client reste sur cette page. Cette page ne comporte pas le champ de recherche global, mais conserve le bouton de thème.

### Fonctionnement

`login.js` bloque un envoi avec champs vides, désactive le bouton pendant l’appel, obtient automatiquement un jeton CSRF par le client API, puis envoie les identifiants à `POST /api/auth/login`. En cas de succès, le champ mot de passe est vidé et le navigateur ouvre `dashboard.html`. En cas d’échec, un message est rendu dans la région d’alerte.

Quand l’URL comporte `?session=expired`, la page affiche l’avertissement de session expirée avant une nouvelle tentative. Le lien « Mot de passe oublié ? » est un `mailto:` vers le support avec un objet de réinitialisation; il ne lance pas de procédure de récupération. Le lien d’offre ouvre le catalogue; il ne crée pas un compte.

**Limites :** connexion uniquement à un compte préexistant; pas d’inscription, de réinitialisation intégrée ou d’option de mémorisation du compte.

**Script :** `assets/js/pages/login.js` avec `api.js` et `app.js`.<br>
**Vérification consignée :** page et scripts chargés localement; les tests de connexion valide/invalide ne sont pas exécutés dans la matrice (`AUTH-*`).

## 3.8 Tableau de bord — `back/app/Views/pages/dashboard.php`

### Accès et structure générale

Le fichier HTML est servi comme page statique. Les données sont cependant demandées à `/api/dashboard`, route protégée par la session; un accès anonyme à l’API ne doit pas afficher des données client. Le script redirige vers la connexion avec `?session=expired` si la réponse est 401. La page reprend le menu public, la recherche globale, le thème, un fil d’Ariane, une navigation latérale et quatre onglets en haut : Overview, Services, Factures, Paramètres. Le hash d’URL peut sélectionner un onglet au chargement; les flèches gauche/droite du clavier changent l’onglet actif.

### Overview

- Identité : initiales, nom et courriel du client.
- Indicateurs : espace utilisé/alloué, nombre de boîtes courriel utilisées/allouées et nombre de factures impayées.
- Alerte conditionnelle si le nombre de factures impayées est supérieur à zéro.
- Aperçu du tableau de services avec nom, offre, statut et renouvellement.
- Pagination de l’aperçu par cinq services maximum; les commandes première/précédente/suivante/dernière et numéros de page modifient la liste visible.
- **Nouveau service** mène à Offres, sans ajouter d’article ni de service.

Les consommations manquantes sont rendues « Non disponible »; l’interface indique séparément allocation absente, consommation absente ou absence d’allocation. Les chiffres viennent de la réponse `/api/dashboard`; ils ne sont pas mesurés par le navigateur. Le titre « Services actifs » n’est pas un filtre : le script affiche les services reçus et indique leur statut.

### Onglet Services

Affiche tous les services rattachés au compte dans un tableau, avec nom, offre, statut et date de renouvellement. Le bouton **Découvrir les offres** renvoie au catalogue. Cet onglet ne permet ni modification, ni renouvellement, ni suspension, ni ajout.

Le script demande aussi `GET /api/offers` pour remplacer les identifiants d’offres par leurs noms. Si cet appel échoue, les identifiants restent affichés et un avertissement est présenté.

### Onglet Factures

Affiche les factures présentes dans la réponse du tableau de bord : numéro, date d’émission, échéance, montant TTC, statut et action. Si la ligne a un identifiant, le lien **PDF** ouvre `/api/invoices/{id}/pdf` dans un nouvel onglet; sinon, la colonne action contient un tiret. La génération/lecture du PDF dépend du backend et de TCPDF. Il n’y a pas de bouton de paiement ni de mise à jour du statut depuis l’interface.

### Onglet Paramètres

Présente le nom, courriel, téléphone et adresse du compte dans des champs `readonly`. Le lien de modification renvoie à Contact. Aucun formulaire de mise à jour de profil n’est branché.

### Déconnexion et états d’erreur

La navigation latérale et les boutons d’onglet sont synchronisés. Déconnexion appelle `POST /api/auth/logout` avec le CSRF; succès redirige vers Connexion, erreur affiche une alerte et réactive le lien. Si le chargement initial échoue pour une raison autre qu’une session expirée, la page affiche une alerte et des lignes « indisponibles » au lieu de données inventées. Si le compte n’a aucun service ou aucune facture, des états vides sont rendus.

**Scripts :** `assets/js/pages/dashboard.js`, `assets/js/api.js` et `assets/js/app.js`.<br>
**Vérification consignée :** HTML/scripts chargés localement avec API simulée; les essais fonctionnels d’authentification, données réelles, onglets, pagination, factures, PDF et logout restent non exécutés (`CLI-*`, `FACT-*`, `DEP-05`).

## 4. Navigation transversale et points d’arrivée

| Point de départ | Action visible | Destination | Ce qui n’arrive pas |
|---|---|---|---|
| Accueil | Voir les offres | `offres.html` | Aucun produit n’est réservé ni ajouté à un panier. |
| Accueil | Serveurs dédiés | `serveurs.html` | Aucun serveur n’est commandé. |
| Carte d’offre serveur | Configurer | Modale, puis Connexion si Continuer | Pas de paramètres de configuration ni de sélection conservée. |
| Carte d’offre non serveur | Choisir | `client/login.html` | Pas d’offre transmise, inscription ou checkout. |
| Domaines | Vérifier | Résultat local de l’API | Pas de réservation ou de commande du domaine. |
| Connexion | Mot de passe oublié | Logiciel de courriel via `mailto:` | Pas de réinitialisation applicative. |
| Connexion | Pas encore client ? | `offres.html` | Pas d’inscription. |
| Tableau de bord | Nouveau service / Découvrir les offres | `offres.html` | Pas d’ajout direct d’un nouveau service. |
| Tableau de bord | PDF | `/api/invoices/{id}/pdf` | Résultat conditionnel à l’autorisation, aux données et à TCPDF. |
| Contact | Préparer un e-mail | Client de messagerie via `mailto:` | Pas de ticket enregistré par le site. |

Le panier et les commandes disposent de routes backend, mais aucun des parcours ci-dessus n’est relié à ces routes. En outre, le wrapper `API.cart.add()` envoie `offerId`, tandis que le contrôleur lit `offreId`; l’ajout est donc incohérent via le client JavaScript livré. Le paiement est simulé et le code de provisionnement enregistre des lignes en base sans exécuter les commandes système. Voir [`CAS_UTILISATION_GARANTIS.md`](CAS_UTILISATION_GARANTIS.md) pour l’inventaire API/non livré.

## 5. État des tests connu

La campagne du 11 décembre 2026 distingue prévisualisation locale, réponses API simulées et tests distants :

| Vérification | Résultat consigné | Ce que cela ne prouve pas |
|---|---|---|
| Chargement des huit pages et ressources CSS/JS en prévisualisation | Réussi localement, sans 404 ni exception console observée avec réponses simulées valides. | Le rendu avec toutes les vraies données et le déploiement distant après les changements. |
| Navigation, thème et sommaire Docs | Vérifiés localement (`WEB-02`, `WEB-03`, `WEB-07`). | Un audit complet d’accessibilité/contraste. |
| Contact | Responsive, FAQ et lien `mailto:` vérifiés localement. | L’ouverture d’un client mail et l’envoi réel d’un e-mail. |
| Responsive | Huit pages contrôlées à plusieurs largeurs; cartes d’offres également contrôlées avec API simulée. | Compatibilité de tous les navigateurs et données réelles. |
| Domaines | États prix/erreur contrôlés avec API simulée; `DOM-09` marqué réussi. | L’existence réelle d’un domaine auprès d’un registre ou les cas métier de disponibilité. |
| Recherche | `WEB-04` à `WEB-06` non exécutés. | Résultats réels, clavier et état vide sur serveur. |
| Connexion/tableau de bord/factures | Pages chargées localement; suites de scénarios fonctionnels majoritairement non exécutées. | Authentification, isolation des comptes, données réelles et PDF final. |

Consulter [`tests-manuels/SUIVI_CAMPAGNE_2026-12-11.md`](tests-manuels/SUIVI_CAMPAGNE_2026-12-11.md) et [`tests-manuels/MATRICE_EXECUTION.csv`](tests-manuels/MATRICE_EXECUTION.csv) pour les statuts détaillés. Une ligne de test « Non exécuté » ou une fonction présente dans un plan ne vaut pas validation.

## 6. Sources et documents complémentaires

- Pages et assets : [`front/`](front/)
- Scripts partagés : [`front/assets/js/api.js`](front/assets/js/api.js), [`front/assets/js/app.js`](front/assets/js/app.js)
- Pages client : [`front/assets/js/pages/login.js`](front/assets/js/pages/login.js), [`front/assets/js/pages/dashboard.js`](front/assets/js/pages/dashboard.js)
- Référence des routes : [`DOC.md`](DOC.md)
- Cas d’utilisation et statuts : [`CAS_UTILISATION_GARANTIS.md`](CAS_UTILISATION_GARANTIS.md)
- Scénarios : [`SCENARIOS_UTILISATEURS.md`](SCENARIOS_UTILISATEURS.md)
- Parcours : [`PARCOURS_UTILISATEURS.md`](PARCOURS_UTILISATEURS.md)
- Direction artistique / architecture de conception : [`../cahier-des-charges/docs/DA.md`](../cahier-des-charges/docs/DA.md)
