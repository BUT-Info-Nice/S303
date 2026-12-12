# Parcours utilisateurs possibles — version réellement livrée

**Périmètre examiné :** application `projet/` et tests consignés au 11 décembre 2026.<br>
**Objet :** décrire les chemins que l’utilisateur peut suivre dans les pages présentes et signaler où ils s’arrêtent. Les parcours de commande figurant dans le cahier des charges ne sont pas assimilés à des parcours livrés.

> Un lien vers une action ne garantit pas que cette action aboutisse : par exemple, « Configurer » ouvre une modale puis la connexion, sans configurer ni commander le serveur. Les appels API disponibles sans écran sont signalés séparément.

## Repère rapide des pages

| Page | Rôle réellement observé dans le code |
|---|---|
| `front/index.html` — Accueil | Présentation, offres mises en avant, statistiques du catalogue, navigation et liens vers Offres/Serveurs. |
| `front/offres.html` — Offres | Tarifs chargés depuis l’API, tableau comparatif des offres espace/serveur et informations statiques sur certains services. Les CTA ne déclenchent pas d’achat. |
| `front/serveurs.html` — Serveurs | Cartes des offres serveur et modale de configuration qui renvoie à la connexion. |
| `front/domaines.html` — Domaines | Tarif de l’offre domaine et vérification d’un nom comparé aux données locales. Les sections mail/campagnes sont de la présentation. |
| `front/docs.html` — Docs | Documentation HTML, sommaire à ancres, informations d’usage et référence API. |
| `front/contact.html` — Contact | FAQ, coordonnées et liens `mailto:`; aucun formulaire serveur. |
| `front/client/login.html` — Connexion | Authentification d’un compte existant. Le lien de mot de passe oublié prépare un courriel; aucune inscription n’est proposée. |
| `front/client/dashboard.html` — Tableau de bord | Synthèse, services, factures, coordonnées en lecture seule et déconnexion, données chargées depuis l’API authentifiée. |

Cette table est un repère de navigation. Pour la description détaillée du contenu, des interactions, des données et des limites de chaque page, voir [`GUIDE_COMPLET_DES_PAGES.md`](GUIDE_COMPLET_DES_PAGES.md). Le tableau de `cahier-des-charges/docs/DA.md` (§ 5.1) reste une vue synthétique de conception.

## Parcours 1 — Découvrir et comparer les offres

1. Ouvrir **Accueil**.
2. Parcourir les offres mises en avant, puis choisir **Voir les offres** ou **Serveurs dédiés**.
3. Dans **Offres**, consulter les cartes, le tableau comparatif et les périodes/prix fournis par l’API.
4. Pour une information spécifique, ouvrir **Serveurs** ou **Domaines**.
5. À partir d’une offre, le bouton **Choisir** mène à la page Connexion; sur une offre serveur, **Configurer** mène à la modale décrite ci-dessous.

**Résultat possible :** consultation et comparaison des informations visibles.<br>
**Fin actuelle :** aucun article n’est sélectionné dans un panier; aucune commande n’est passée. Après connexion, le catalogue ne reprend pas une sélection d’offre et il n’existe pas d’écran de checkout.

**Branches :** en cas d’indisponibilité de l’API, les scripts concernés affichent un état d’erreur. La présence de textes promotionnels sur les sauvegardes, l’hébergement ou les courriels ne lance aucune opération de serveur.

**Vérification :** données API du catalogue accessibles par `GET /api/offers` lors de la campagne; mise en page de cartes contrôlée en local avec API simulée. Les contrôles manuels détaillés de l’affichage catalogue restent pour la plupart non exécutés (`CAT-02` à `CAT-04`); `CAT-12` est échoué, l’offre domaine étant renvoyée avec une période mensuelle alors que le plan attend une période annuelle.

## Parcours 2 — Consulter une offre serveur et ouvrir la modale

1. Aller à **Serveurs** depuis le menu ou l’accueil.
2. Attendre le chargement des offres de type serveur.
3. Cliquer sur **Configurer** sur la carte voulue.
4. Dans la modale, choisir l’une des issues suivantes :
   - **Annuler**, clic sur le fond ou touche Échap : la modale se ferme;
   - **Continuer** : ouverture de `client/login.html`.
5. À la connexion, aucune référence ou configuration du serveur n’est attachée à l’URL ou transmise à un panier.

**Limite :** le parcours s’arrête à l’authentification. Il ne permet ni de définir une configuration, ni de réserver le serveur, ni de confirmer une commande. Le nom de serveur est affiché dans la modale seulement.

**Vérification :** cartes contrôlées en responsive avec données API simulées; action de modale et CTA non validés par la recette manuelle (`CAT-09` non exécuté).

## Parcours 3 — Vérifier un nom de domaine

1. Ouvrir **Domaines**.
2. Saisir un nom dans **Vérifier un domaine** puis cliquer **Vérifier**.
3. Le front appelle `GET /api/services/domains/check?name=…`; pendant l’appel, le bouton indique que la vérification est en cours.
4. Lire l’un des résultats :
   - **Disponible** si l’API ne trouve pas ce nom dans sa table locale et accepte le format;
   - **Pas disponible** si ce domaine est déjà enregistré dans les données locales;
   - **Vérification impossible** si l’API renvoie une erreur ou ne répond pas.
5. Si la donnée de prix est disponible, la page affiche le prix correspondant à l’offre active `domaine`.

**Limites :** aucune interrogation d’un registre externe, réservation, achat ou transfert. Un résultat « Disponible » n’est pas une confirmation réelle. Le formulaire ne mène pas au panier.

**Vérification :** états de chargement des prix et erreurs observés en local avec réponses simulées; `DOM-09` marqué réussi. Les cas positifs/négatifs de disponibilité et de normalisation restent non exécutés (`DOM-01` à `DOM-03`).

## Parcours 4 — Utiliser les interactions globales : thème et recherche

**Changer le thème :** depuis une page dotée de l’en-tête, activer le bouton de thème pour passer du mode clair au mode sombre ou inversement. Le choix est sauvegardé dans le `localStorage` du navigateur et reste appliqué après navigation et rechargement sur le même navigateur.

**Vérification du thème :** `WEB-03` réussi en prévisualisation locale; le test ne constitue pas un audit de contraste/accessibilité.

**Rechercher une page :**

1. Depuis une page dotée de l’en-tête, cliquer dans la recherche globale et saisir un terme.
2. Le front attend brièvement, puis interroge `/api/search?q=…`.
3. Choisir un résultat pour ouvrir le chemin interne fourni par l’API.
4. Si la réponse est vide, le menu affiche l’absence de résultat; si l’API échoue, il affiche l’indisponibilité.
5. La touche flèche bas peut déplacer le focus vers le premier résultat; un clic hors de la zone ferme la liste.

**Limite :** la recherche porte sur les pages indexées, pas sur les commandes, le texte complet des pages ou les factures.<br>
**Vérification de recherche :** `WEB-04` à `WEB-06` non exécutés.

## Parcours 5 — Lire l’aide et contacter le support

1. Ouvrir **Docs**.
2. Sélectionner une rubrique du sommaire pour atteindre l’ancre correspondante; revenir au menu ou utiliser les liens intégrés.
3. Ouvrir **Contact**.
4. Consulter FAQ, horaires, adresse et indications de préparation de demande.
5. Cliquer sur **Préparer un e-mail** ou l’adresse de support; rédiger et envoyer le message dans le logiciel de messagerie de l’utilisateur.

**Résultat réel :** une aide statique et une redirection `mailto:`. Le message n’est pas posté au serveur DataMining et l’application ne crée pas de ticket. L’ouverture du client mail et l’envoi externe n’ont pas été vérifiés.

**Vérification :** onze ancres Docs, FAQ et lien `mailto:` vérifiés en prévisualisation locale.

## Parcours 6 — Se connecter à un compte existant

1. Ouvrir **Espace client** ou un CTA d’offre.
2. Sur Connexion, saisir une adresse électronique valide et le mot de passe d’un compte préexistant.
3. Soumettre le formulaire. Le client JavaScript demande le jeton CSRF puis appelle `POST /api/auth/login`.
4. Si l’API confirme l’authentification, le mot de passe est effacé du champ et le navigateur ouvre **Tableau de bord**.
5. En cas d’identifiants refusés ou d’erreur API, rester sur la page et lire le message affiché.
6. Si le tableau de bord rencontre une session expirée (`401`), retour à Connexion avec un avis de session expirée.

**Limites :** aucun parcours d’inscription; « Mot de passe oublié ? » ouvre un courriel au support, sans réinitialisation intégrée. Un lien vers les offres ne crée pas de compte.

**Vérification :** les cas d’authentification de la matrice n’ont pas été exécutés (`AUTH-01` à `AUTH-16`). Le chargement local de la page n’établit pas la réussite d’une connexion distante.

## Parcours 7 — Consulter services, factures et coordonnées

**Précondition :** session client valide et réponse disponible de `GET /api/dashboard`.

1. À l’arrivée au tableau de bord, consulter **Overview** : résumé des allocations/consommations communiquées, factures impayées et aperçu des services.
2. Cliquer **Services** ou son entrée latérale pour consulter la liste complète. Dans l’aperçu, la pagination affiche jusqu’à cinq services à la fois.
3. Cliquer **Factures** pour consulter les factures incluses dans les données du tableau de bord.
4. Si une facture possède un identifiant, cliquer sur **PDF** pour demander `/api/invoices/{id}/pdf` dans un nouvel onglet.
5. Cliquer **Paramètres** pour lire les coordonnées; elles ne sont pas modifiables dans cette page.
6. Cliquer **Déconnexion** pour appeler l’API de logout; si la requête réussit, le navigateur revient à Connexion.

**Limites :** le bouton **Nouveau service** renvoie au catalogue, pas à une commande. Le PDF dépend de TCPDF et de son environnement backend; un statut de facture dans l’application ne prouve aucun paiement bancaire. Il n’y a pas d’édition de profil.

**Vérification :** les cas dédiés du tableau de bord, des factures, du PDF et du logout sont non exécutés (`CLI-01` à `CLI-17`, `FACT-*`, `AUTH-08`, `DEP-05`).

## Parcours 8 — Opérations possibles seulement par API (hors parcours utilisateur du site)

Le backend déclare des routes pour le panier, les commandes et les factures. Aucune page du front ne les relie à un parcours d’achat ou d’historique de commande. Le scénario théorique côté API serait : session → token CSRF → ajouter au panier → créer la commande → consulter l’ordre/facture. Il n’est pas qualifié de parcours utilisateur disponible, pour les raisons suivantes :

1. `API.cart.add()` envoie `offerId`, alors que `CartController::add()` lit `offreId`; l’ajout via le client JavaScript fourni n’est pas garanti.
2. Le retrait utilise une clé composite encodée dans l’URL, mais le routeur ne décode pas explicitement le paramètre avant de l’utiliser comme clé de session; cette action doit aussi être retestée. La route de vidage existe également.
3. Aucun écran du site ne permet de gérer ce panier ou d’appeler `API.orders.create()`.
4. Le paiement est une simulation interne, sans prestataire bancaire.
5. `Provisionner.php` enregistre des données de services, mais les commandes système sont commentées; les ressources techniques annoncées ne sont pas réellement créées par ce code.
6. Les tests `CART-*`, `ORD-*` et `FACT-*` associés sont non exécutés dans la matrice consultée.

Ces routes sont donc des capacités backend à corriger/recetter, pas une suite de clics que l’on peut promettre au client du site.

## Parcours expressément absents

Les chemins suivants ne sont pas réalisables dans l’interface livrée :

- création d’un compte client;
- récupération ou changement de mot de passe;
- sélectionner une offre → panier → paiement → confirmation;
- achat/configuration réelle de serveur, hébergement, base, domaine ou service mail;
- consultation d’un historique de commandes dans l’espace client;
- modification de coordonnées;
- demande de support par formulaire ou suivi d’un ticket;
- vérification/enregistrement d’un nom auprès d’un registre externe;
- gestion de boîtes/campagnes, DNS, restauration ou espace d’administration.

## Références

- Inventaire détaillé des cas et états de test : [`CAS_UTILISATION_GARANTIS.md`](CAS_UTILISATION_GARANTIS.md).
- Scénarios narratifs : [`SCENARIOS_UTILISATEURS.md`](SCENARIOS_UTILISATEURS.md).
- API : [`DOC.md`](DOC.md), [`back/public/index.php`](back/public/index.php) et [`back/app/Controllers/`](back/app/Controllers/).
- Preuves et réserves : [`tests-manuels/SUIVI_CAMPAGNE_2026-12-11.md`](tests-manuels/SUIVI_CAMPAGNE_2026-12-11.md) et [`tests-manuels/MATRICE_EXECUTION.csv`](tests-manuels/MATRICE_EXECUTION.csv).
