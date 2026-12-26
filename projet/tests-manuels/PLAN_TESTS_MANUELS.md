# Plan de tests manuels — DataMining

**Projet :** SAE S3.01 — Société de Data Mining  
**Version du plan :** 1.4<br>
**Mis à jour :** 2026-12-26
**Statut :** prêt à exécuter  
**Suite associée :** [`MATRICE_EXECUTION.csv`](./MATRICE_EXECUTION.csv)

> Ce plan couvre l’application présente dans `projet/` ainsi que les exigences du cahier des charges. Il n’a pas été exécuté manuellement lors de sa rédaction. Tous les cas sont donc initialement au statut **Non exécuté**. Les modules prévus par le cahier des charges mais absents du code actuel sont signalés comme **Non livré** et ne doivent jamais être marqués « Réussi » sans implémentation préalable. Les anciens cas manuels `API-01` à `API-20` sont remplacés par la suite automatique [`ApiContractTest.php`](../back/tests/ApiContractTest.php).

---

## 1. Objet et périmètre

L’objectif est de fournir une suite de tests manuels reproductible permettant de valider :

- le site vitrine et sa navigation ;
- le catalogue, les tarifs et la recherche ;
- la vérification des noms de domaine ;
- l’authentification, les sessions et la sécurité ;
- le panier, la commande, le paiement simulé et le provisionnement ;
- l’espace client, les services et les factures ;
- la génération et le téléchargement des factures PDF ;
- les exigences d’administration, de comptabilité, de messagerie, de sauvegarde et d’infrastructure ;
- les contrats de l’API REST ;
- la compatibilité navigateur, le responsive, l’accessibilité et les performances.

### 1.1 Hors périmètre de cette version

- paiement bancaire réel ;
- enregistrement réel auprès d’un registre de noms de domaine ;
- envoi réel de campagnes vers des destinataires externes ;
- services d’analyse de données proprement dits.

Ces éléments sont explicitement hors périmètre dans le cahier des charges.

---

## 2. Références

| Référence | Utilisation |
|---|---|
| `cahier-des-charges/Cahier_des_charges_SAE_S3.01_DataMining.md` | Exigences fonctionnelles, techniques et critères d’acceptation |
| `projet/README.md` | Installation, structure et compte de démonstration |
| `projet/DOC.md` | Contrat de l’API REST |
| `projet/SECURITE_CYBERSECURITE.md` | Menaces et contrôles de sécurité attendus |
| `projet/back/config/database.sql` | Schéma et données de référence |
| `projet/front/` | Pages et interactions à recetter |
| `uploads/IDV-F-2024_046_exemplefacture_projetcompta.pdf` | Modèle de facture de référence |

---

## 3. Stratégie de test

La recette est organisée en vagues :

1. **Vague 0 — installation et smoke tests** : vérifier que l’application démarre et que les dépendances sont disponibles.
2. **Vague 1 — parcours critiques** : connexion → panier → commande → provisionnement → facture → PDF.
3. **Vague 2 — parcours fonctionnels** : catalogue, domaines, espace client, administration.
4. **Vague 3 — sécurité et contrats API** : authentification, CSRF, IDOR, injections, en-têtes, erreurs.
5. **Vague 4 — infrastructure et services** : DNS, mail, quotas, SFTP, sauvegardes.
6. **Vague 5 — non fonctionnel** : navigateurs, mobile, accessibilité, performances.
7. **Vague 6 — régression et acceptation** : rejouer les parcours critiques après correction.

Chaque cas possède un identifiant stable. Les identifiants doivent être utilisés dans les anomalies, les captures et le rapport final.

---

## 4. Critères d’entrée

Avant de commencer la campagne :

- [ ] Le code de la branche à recetter est déployé sur l’environnement cible.
- [ ] Le front-end est accessible et l’API répond sur `/api`.
- [ ] La base MariaDB/MySQL a été importée depuis `projet/back/config/database.sql`.
- [ ] Le compte de démonstration `client@webclient.fr` / `sae2026` fonctionne.
- [ ] Un second client de test est disponible pour les tests d’isolation.
- [ ] Un compte client inactif est disponible pour les tests de blocage.
- [ ] TCPDF est installé pour les tests de factures PDF.
- [ ] Les journaux Apache/PHP et les outils développeur du navigateur sont accessibles.
- [ ] L’environnement peut être réinitialisé entre les campagnes.
- [ ] Les modules d’administration et d’infrastructure à tester sont identifiés comme disponibles ou non.

Si un prérequis manque, les cas dépendants sont marqués **Bloqué**, et non **Réussi**.

---

## 5. Critères de sortie

La campagne est acceptée lorsque :

- [ ] 100 % des cas **P0** et **P1** ont été exécutés.
- [ ] Aucune anomalie critique ou haute reste ouverte.
- [ ] Tous les cas bloqués ont une justification et un responsable.
- [ ] Les cas **Non livré** sont documentés comme écarts au cahier des charges.
- [ ] Le parcours complet commande → paiement simulé → provisionnement → facture → PDF est réussi.
- [ ] Les tests d’isolation entre clients et les tests de sécurité critiques sont réussis.
- [ ] Le rapport de campagne est signé par le responsable qualité.

Priorités :

| Priorité | Définition |
|---|---|
| **P0** | Bloquant : installation, sécurité critique, perte de données, parcours de commande |
| **P1** | Majeur : fonctionnalité principale du site ou de l’API |
| **P2** | Standard : confort, cas limites, compatibilité |
| **P3** | Mineur : cosmétique ou amélioration |

Statuts autorisés dans la matrice d’exécution :

- `Non exécuté`
- `Réussi`
- `Échoué`
- `Bloqué`
- `Non applicable`
- `Non livré`

Gravités d’anomalie :

- **Critique** : faille majeure, perte de données, application inutilisable.
- **Haute** : parcours principal impossible ou sécurité sérieuse.
- **Moyenne** : fonctionnalité dégradée avec contournement.
- **Faible** : défaut cosmétique ou mineur.

---

## 6. Environnement et données de test

### 6.1 Environnements

| Élément | Valeur à renseigner |
|---|---|
| URL du site | `À renseigner` |
| URL de l’API | `À renseigner/api` |
| Version / commit testé | `À renseigner` |
| Navigateur principal | Chrome ou Firefox récent |
| Navigateurs secondaires | Firefox, Safari ou Edge selon disponibilité |
| Résolutions | Desktop 1440×900, tablette 768×1024, mobile 375×812 |
| Base de données | MariaDB/MySQL + phpMyAdmin |
| Outils | Navigateur, DevTools, curl ou Postman, client mail, client SFTP |

### 6.2 Comptes et données

| Donnée | Valeur / principe |
|---|---|
| Client A | `client@webclient.fr` / `sae2026` |
| Client B | `client2@webclient.fr` / `Secret123`, à créer si absent |
| Client inactif | `bloque@webclient.fr` / `Secret123`, avec `est_actif = 0` |
| Administrateur | Compte prévu par le cahier des charges, à créer si le module existe |
| Domaine disponible | `test-dispo-<horodatage>.fr` |
| Domaine pris | `test-pris.fr`, à enregistrer en base avant le test |
| Domaine invalide | `test.invalid` |
| Offre HW-S | `hw-s`, 5,00 € HT/mois |
| Offre HW-L | `hw-l`, 10,00 € HT/mois |
| Offre HW-X | `hw-x`, 20,00 € HT/mois |
| Offre HW-XL | `hw-xl`, 50,00 € HT/mois |
| Offre HW-XXL | `hw-xxl`, 100,00 € HT/mois |
| Serveur SD-S | `sd-s`, 200,00 € HT/mois |
| Base de données | `base`, 10,00 € HT/mois |
| Domaine | `domaine`, 10,00 € HT/an |
| Lot de mails | `mail-lot`, 5,00 € HT |

### 6.3 Conventions de remise à zéro

Avant chaque campagne ou scénario destructeur :

1. Supprimer les commandes, factures, services et domaines créés par les tests.
2. Vider les sessions et cookies du navigateur.
3. Réinitialiser les compteurs de limitation de connexion.
4. Restaurer une copie propre de la base si nécessaire.
5. Noter l’heure de début et l’identifiant du jeu de données.

---

## 7. Suite de tests

### 7.1 Installation, déploiement et smoke tests — DEP

**Préconditions :** environnement de recette disponible, accès aux journaux.

| ID | Prio | Cas à tester | Étapes | Résultat attendu |
|---|---|---|---|---|
| DEP-01 | P0 | Accès à la page d’accueil | Ouvrir l’URL du site dans un navigateur. | La page répond en HTTP 200, sans page blanche ni erreur PHP. |
| DEP-02 | P0 | Disponibilité de l’API | Appeler `GET /api/csrf`. | HTTP 200, JSON contenant `csrfToken` non vide. |
| DEP-03 | P0 | Import de la base | Importer `database.sql`, puis ouvrir phpMyAdmin. | Les tables et les données de démonstration existent sans erreur. |
| DEP-04 | P0 | Routage direct des pages | Ouvrir les routes propres en direct et recharger; vérifier aussi les anciennes URL `.html`. | Chaque route directe charge la bonne vue et ses ressources; le fallback ne détourne ni `/api` ni les ressources statiques. |
| DEP-05 | P0 | Dépendance TCPDF | Vérifier la présence de TCPDF, puis générer une facture PDF. | Le PDF est généré sans exception et reste stocké dans `INVOICE_DIR`. |
| DEP-06 | P1 | En-têtes de sécurité | Inspecter les en-têtes d’une réponse API. | `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy` et `Permissions-Policy` sont présents. |
| DEP-07 | P1 | Transport HTTPS | Ouvrir le site depuis la VM client en HTTPS. | La connexion est sécurisée ou l’environnement de démonstration documente clairement l’exception. |
| DEP-08 | P1 | Journaux d’exécution | Parcourir le site et appeler les principales routes API. | Aucune erreur fatale, warning bloquant ou stack trace n’apparaît. |
| DEP-09 | P1 | CORS et origine | Tester l’API en même origine puis en origine croisée depuis un navigateur. | Le même origine fonctionne ; le scénario croisé respecte la configuration déclarée. |
| DEP-10 | P2 | Réinitialisation de campagne | Réimporter ou restaurer la base, puis rejouer DEP-01 à DEP-03. | L’environnement revient à un état connu et reproductible. |

### 7.2 Site vitrine, navigation et interactions — WEB

**Préconditions :** site accessible, JavaScript activé.

| ID | Prio | Cas à tester | Étapes | Résultat attendu |
|---|---|---|---|---|
| WEB-01 | P1 | Contenu de l’accueil | Ouvrir `index.html`. | Le titre, les offres, l’architecture, les statistiques et les appels à l’action sont présents. |
| WEB-02 | P1 | Liens de navigation | Cliquer sur Accueil, Offres, Serveurs, Domaines, Docs, Contact et Espace client. | Chaque lien affiche la bonne vue, conserve une URL propre sans `.html` et ne recharge pas le document. |
| WEB-03 | P2 | Thème clair/sombre | Basculer le thème, recharger la page, changer de page. | Le thème change, l’icône se synchronise et le choix est conservé. |
| WEB-04 | P1 | Recherche globale positive | Saisir « domaine », « serveur » ou « facture ». | Des résultats pertinents apparaissent, limités à 9, et un clic ouvre la bonne cible. |
| WEB-05 | P2 | Recherche sans résultat | Saisir une chaîne inexistante. | Un message « Aucun résultat » clair s’affiche. |
| WEB-06 | P2 | Recherche au clavier | Focus dans la recherche, flèche bas, Entrée, clic extérieur. | La navigation clavier fonctionne et la liste se ferme au clic extérieur. |
| WEB-07 | P2 | Documentation et ancres | Ouvrir `docs.html`, cliquer sur chaque ancre, faire défiler. | Les sections s’ouvrent et la navigation latérale devient active. |
| WEB-08 | P1 | Accès direct au support | Ouvrir `contact.html` et cliquer sur « Écrire au support ». | Le client mail s’ouvre avec le destinataire et l’objet ; aucune fausse confirmation d’envoi n’apparaît. |
| WEB-09 | P2 | Coordonnées de contact | Vérifier le courriel et les horaires affichés sur la page Contact. | Les coordonnées sont lisibles et aucun numéro fictif ni formulaire simulé n’est présenté. |
| WEB-10 | P1 | Affichage mobile | Ouvrir toutes les pages en 375×812. | Aucun contenu essentiel n’est coupé ; les grilles passent en une colonne. |
| WEB-11 | P2 | Affichage tablette | Ouvrir toutes les pages en 768×1024. | La mise en page reste lisible sans chevauchement. |
| WEB-12 | P2 | Débordement horizontal | Parcourir les pages au mobile et au desktop. | Aucun débordement anormal, sauf tableaux explicitement défilables. |
| WEB-13 | P1 | Console navigateur | Ouvrir la console et parcourir toutes les pages. | Aucune erreur JavaScript non gérée ni ressource 404. |
| WEB-14 | P1 | Libellés et focus | Parcourir les formulaires et boutons au clavier. | Les champs ont un libellé, le focus est visible et l’ordre est cohérent. |
| WEB-15 | P2 | Page inexistante | Ouvrir `/page-inexistante`, saisir « domaine » dans la recherche de récupération. | Le routeur affiche une page 404 utile, des liens de reprise, un résultat Domaines et `noindex`; aucune page blanche ni fuite de chemin serveur. |
| WEB-16 | P1 | Historique et route imbriquée | Depuis une route propre, naviguer puis utiliser Précédent/Suivant; recharger `/espace-client/tableau-de-bord` sans session et avec un compte de recette. | Sans session, redirection vers Connexion; avec session, le tableau de bord reste chargé après rechargement. URL, titre et vue restent cohérents. |
| WEB-17 | P2 | Liens non interceptés | Tester un lien d’ancre, `mailto:`, lien externe, Ctrl/Cmd-clic et ouverture dans un nouvel onglet. | Le comportement natif s’applique; seules les routes locales gérées sont routées côté client. |

### 7.2.1 Couverture obligatoire de chaque page livrée — PAGE

Cette sous-suite impose une recette **page par page**, en complément des tests WEB/CAT/DOM/AUTH/CLI/FACT ci-dessous. Elle couvre les huit documents HTML actuellement livrés, sans en omettre :

| ID | Page à tester | URL relative |
|---|---|---|
| PAGE-01 | Accueil | `index.html` |
| PAGE-02 | Offres / Tarification | `offres.html` |
| PAGE-03 | Serveurs dédiés | `serveurs.html` |
| PAGE-04 | Domaines & mail | `domaines.html` |
| PAGE-05 | Documentation | `docs.html` |
| PAGE-06 | Contact & support | `contact.html` |
| PAGE-07 | Connexion client | `client/login.html` |
| PAGE-08 | Tableau de bord client | `client/dashboard.html` |

**Règle d’exécution :** faire les contrôles communs ci-dessous séparément sur chacune des huit pages, puis les contrôles spécifiques de la ligne PAGE correspondante. Consigner l’URL, le navigateur, la taille d’écran, le compte/données utilisés et le résultat pour chaque page dans la colonne `Resultat_reel` de la matrice. Un seul sous-contrôle en échec rend le cas PAGE concerné `Échoué`; un contrôle impossible est `Bloqué`, jamais « Réussi ». Les états d’API en erreur/vides se testent sur une instance de recette ou avec interception réseau contrôlée, jamais en coupant le service de l’environnement partagé.

#### Contrôles communs à répéter pour chaque PAGE-01 à PAGE-08

1. Ouvrir directement l’URL, recharger la page et utiliser Précédent/Suivant. Vérifier le bon document, le titre principal, l’absence de page blanche et la conservation d’une navigation cohérente.
2. Contrôler l’en-tête, la marque, le fil d’Ariane, l’élément de navigation actif, les liens du menu et du pied de page. Ouvrir chaque destination interne et revenir. Sur Connexion, l’absence de recherche globale est attendue; le bouton de thème reste présent.
3. Dans les outils réseau, vérifier les ressources locales CSS/JS/images : aucune réponse 404/5xx, contenu mixte HTTP/HTTPS ni chargement bloqué. Dans la console, relever toute erreur ou exception JavaScript.
4. Basculer le thème clair/sombre, vérifier le contraste et la lisibilité, changer de page puis recharger. Le thème choisi doit rester cohérent; réinitialiser `localStorage.dm-theme` avant un nouvel essai si nécessaire.
5. Parcourir tous les contrôles avec Tab/Shift+Tab, activer liens/boutons avec Entrée/Espace, vérifier focus visible, libellés accessibles et absence de piège clavier. Tester Échap lorsqu’une modale est ouverte.
6. Refaire le rendu aux largeurs 320, 375, 768, 1024 et 1440 px. Vérifier absence de chevauchement, découpe, texte illisible et défilement horizontal non prévu; tester aussi l’orientation paysage sur petit écran.
7. Pour chaque contenu alimenté par l’API : observer chargement, succès, réponse vide et erreur/timeout. Les états doivent être explicites; pas de `undefined`, données inventées ni fausse confirmation d’action.
8. Vérifier les liens externes et `mailto:` sans prétendre qu’un e-mail a été envoyé. Vérifier qu’aucune page/commande non livrée n’est annoncée comme fonctionnelle.

#### Scénarios spécifiques de chaque page

| ID | Page et priorité | Étapes manuelles spécifiques | Résultat attendu |
|---|---|---|---|
| PAGE-01 | Accueil — P1 | Avec l’API nominale, relever les cartes (identifiants `hw-s`, `hw-xxl`, `sd-x`), prix HT, périodes, caractéristiques et statistiques; suivre les deux CTA du hero et les CTA de chaque carte. Sur recette, répéter API en erreur et liste vide. Vérifier la carte de sauvegarde présentée comme information statique. | Les seules offres retournées sont celles attendues; aucune valeur manquante n’est inventée; CTA destination exacte et aucune commande créée. Erreur/vide remplacent proprement les cartes/statistiques. |
| PAGE-02 | Offres / Tarification — P1 | Vérifier cartes mises en avant, tableau et catégories; comparer chaque cellule au JSON `GET /api/offers`; vérifier unités HT/mois ou HT/an, mention TVA, liens Choisir/CTA; tester offres manquantes/inactives et API indisponible sur recette. | Le tableau représente les offres admissibles sans doublon/valeur `undefined`; tarifs et périodicités concordent avec l’API; CTA aboutit à la destination prévue sans panier/commande cachés. |
| PAGE-03 | Serveurs dédiés — P1 | Comparer la grille à `GET /api/offers` filtré `type=serveur`; vérifier ressources nulles affichées « Non renseigné »; ouvrir Configurer pour chaque offre, vérifier le nom dans la modale; essayer Annuler, clic sur le fond, Échap, puis Continuer. Tester liste vide et erreur API sur recette. | Aucune offre non serveur; nom et ressources correspondent à l’API; les trois fermetures ferment sans navigation; Continuer mène à Connexion; aucune configuration n’est enregistrée/transmise. Erreur/vide lisible. |
| PAGE-04 | Domaines & mail — P1 | Comparer le prix/période de domaine à l’API; soumettre champ vide, espaces, domaine valide libre, domaine déjà présent, extension invalide, caractères spéciaux et charge de test (`<script>`, SQL inerte) sur recette; observer bouton pendant la requête; simuler API en erreur et tarif absent. | Message distinct pour entrée vide, disponible, pris, invalide et erreur; bouton désactivé pendant l’appel puis réactivé; texte d’entrée rendu comme texte, jamais exécuté; le résultat local ne prétend pas vérifier un registre externe ni réserver un domaine. |
| PAGE-05 | Documentation — P2 | Cliquer chaque entrée du sommaire et chaque lien; vérifier que chaque ancre cible existe, que l’état actif suit le défilement et que l’URL/fragment est cohérent; naviguer au clavier; contrôler les tableaux/blocs de code sur mobile. | Toutes les ancres arrivent à la bonne section, aucune ancre morte; menu lisible au clavier et sur petit écran; exemples et limites ne promettent pas des fonctions non livrées. |
| PAGE-06 | Contact & support — P1 | Ouvrir chaque FAQ puis la refermer à la souris et au clavier; vérifier chaque lien interne; inspecter les `mailto:` (destinataire, sujet, encodage) sans envoyer de données sensibles; vérifier les coordonnées et l’absence de formulaire fictif. | FAQ utilisable, liens exacts, `mailto:` bien formé; aucune fausse confirmation d’envoi/ticket; horaires et coordonnées lisibles et cohérents. |
| PAGE-07 | Connexion client — P0 | Tester soumission vide, format e-mail invalide, mauvais couple, compte de démo valide, réponse CSRF en erreur, timeout/500 simulé; observer bouton désactivé puis réactivé, message d’erreur et absence d’écho du mot de passe; tester `?session=expired`, lien Mot de passe oublié, choix d’offre, thème/navigation. | Validation navigateur/API claire; succès ouvre le tableau de bord avec session; échec ne connecte pas et n’expose pas de détail serveur; session expirée annoncée; liens mailto/catalogue corrects. Confirmer que le lien mot de passe oublié ne prétend pas réinitialiser le compte automatiquement. |
| PAGE-08 | Tableau de bord — P0 | Sans session, accéder directement à l’URL; avec client A, vérifier identité, quotas, impayés, services, factures et paramètres par rapport à l’API; naviguer sidebar/boutons/fragment et flèches clavier; vérifier pagination à 0, 1, 5, 6+ services; contrôler état vide, API offres en erreur, PDF existant/inexistant/non autorisé, session expirée et déconnexion réussie/échouée. Refaire l’isolation avec client B. | Anonyme redirigé vers connexion; seules les données du client authentifié apparaissent; onglets/pagination synchronisés et états vides/erreurs explicites; paramètres restent en lecture seule; PDF protégé par propriétaire; logout invalide la session. Toute mutation non livrée est signalée, pas simulée comme réussie. |

**Fonctionnalités présentes et limites :** le dépôt contient des pages Admin (`front/admin/`), d’inscription (`front/client/register.html`), de panier/commande (`front/client/checkout.html`) et leurs scripts/API de support. Vérifier ces parcours par les tests ciblés ci-dessous; ne pas les qualifier de « Non livré » sur la seule base d’un ancien état du plan. La modification de profil n’est pas livrée. Le paiement bancaire réel et l’enregistrement auprès d’un registre de domaines restent hors périmètre; la commande utilise un paiement explicitement simulé.

### 7.3 Catalogue, offres et tarifs — CAT

**Préconditions :** base contenant les offres de démonstration, API disponible.

| ID | Prio | Cas à tester | Étapes | Résultat attendu |
|---|---|---|---|---|
| CAT-01 | P0 | Liste API des offres | Appeler `GET /api/offers`. | HTTP 200 ; seules les offres actives sont retournées avec leurs champs attendus. |
| CAT-02 | P0 | Cartes d’offres de l’accueil avec API | Ouvrir l’accueil avec l’API disponible. | Les cartes affichent correctement nom, prix, unité et caractéristiques, sans `undefined`. |
| CAT-03 | P0 | Cartes d’offres de la page Tarification | Ouvrir `offres.html` avec l’API disponible. | Les cartes sont rendues correctement à partir des données API. |
| CAT-04 | P1 | Tableau comparatif | Comparer le tableau à `GET /api/offers`. | HW-S, M, XXL, SD-S, SD-L et SD-X affichent les prix et ressources renvoyés par l’API. |
| CAT-05 | P1 | Détail d’une offre | Appeler `GET /api/offers/hw-s`. | HTTP 200 et offre `hw-s` complète. |
| CAT-06 | P1 | Offre inexistante | Appeler `GET /api/offers/inconnue`. | HTTP 404 avec message JSON générique. |
| CAT-07 | P1 | Offre inactive | Désactiver une offre en base, puis lister le catalogue. | L’offre inactive n’apparaît pas dans la liste publique. |
| CAT-08 | P1 | Mention HT et TVA | Vérifier les pages Offres et Tarifs. | Les prix sont présentés HT et la TVA 20 % est clairement indiquée. |
| CAT-09 | P1 | Appels à l’action | Cliquer sur Choisir, Configurer et Voir les offres. | L’utilisateur est dirigé vers la connexion ou la page de configuration attendue. |
| CAT-10 | P1 | Indisponibilité de l’API | Couper l’API puis recharger l’accueil, Tarifs et Serveurs. | Une erreur explicite s’affiche ; aucune carte, prix ou caractéristique de fallback n’est inventé. |
| CAT-11 | P1 | Cohérence des serveurs | Comparer SD-S, SD-L et SD-X à `GET /api/offers`. | Les prix sont identiques à l’API ; une caractéristique absente est affichée « Non renseigné », jamais remplacée par une valeur inventée. |
| CAT-12 | P1 | Cohérence globale du catalogue | Comparer API, pages, README, DOC et cahier des charges. | Les références, prix, périodicités et caractéristiques ne se contredisent pas. |

### 7.3.1 SGBD vendus au service — SGBD

**Préconditions :** base migrée (`projet/back/config/migrations/2026-12-26-sgbd-offers.sql`) contenant
`sgbd-msql` et `sgbd-pgsql`, API disponible, compte de recette. Le cahier des charges vend une base **par
service SGBD souscrit** (§2, §3.1, §4.3), avec deux déclinaisons distinctes à 10 €/mois (§4.1) et une
supervision administrative des bases clients (§5).

| ID | Prio | Cas à tester | Étapes | Résultat attendu |
|---|---|---|---|---|
| SGBD-01 | P1 | Deux déclinaisons au catalogue | Ouvrir la page Offres et appeler `GET /api/offers` ; comparer les offres de `type = base`. | `SGBD-MSQL` (MySQL) et `SGBD-PGSQL` (PostgreSQL) sont deux offres actives distinctes, 10 €/mois, une base incluse ; aucune offre générique `base` ne subsiste et les deux prix sont affichés sur la page Offres. |
| SGBD-02 | P1 | Une unité de chaque déclinaison | Depuis `/espace-client/commande`, ajouter `SGBD-MSQL` puis `SGBD-PGSQL`, demander le devis, puis commander. | Deux services `type = base` sont créés avec des moteurs `mysql` et `pgsql`, deux noms de base `sae_c<client>_s<service>` distincts ; la facture vaut 20,00 € HT avec deux lignes de détail. |
| SGBD-03 | P1 | Deux unités du même SGBD | Ajouter deux fois `SGBD-MSQL` au panier puis commander. | Deux services MySQL et **deux bases distinctes** pour le même client (une base par service, pas une base par client) ; facture 20,00 € HT. |
| SGBD-04 | P1 | Supervision admin par moteur | Après une commande `SGBD-MSQL` + `SGBD-PGSQL`, appeler `GET /api/admin/databases` avec le jeton d’administration. | Chaque service expose son moteur et son nom de base logique, tous deux `provisionnable: true` ; `sgbd_provisioning` vaut `{mysql: true, pgsql: true}` ; `physical_client_databases_supported` reste `false` (en mode simulation, aucune base physique n'est créée). |

| SGBD-05 | P2 | Migration d’une base existante | Sur un schéma « legacy » contenant encore l’offre `base` et un service, une ligne de commande et une ligne de facture qui la référencent, appliquer `projet/back/config/migrations/2026-12-26-sgbd-offers.sql`, puis l’appliquer une seconde fois. | Les deux déclinaisons SGBD existent, l’offre `base` a disparu, les trois enregistrements historiques pointent vers `sgbd-msql` ; la seconde application ne produit aucune erreur ni doublon (migration idempotente). |

**Exécution automatisée :** `python3 tests/browser/run_sgbd_suite.py --admin-via-sudo` (ou cas par cas
`python3 tests/browser/test_sgbd01.py --admin-via-sudo`). Chaque cas crée une base MySQL jetable à partir de
`config/database.sql`, lance son API PHP locale, puis supprime la base et le compte temporaires.
**Provisionnement physique des deux moteurs :** en mode `SAE_PROVISIONING_MODE=system`, le plan envoyé au helper
`sae_provision` porte `engine: "mysql"` ou `engine: "pgsql"` selon l'offre commandée. Le helper crée la base et le
compte avec `mariadb`/`mysql` d'un côté, `psql` (exécuté sous le compte système `postgres`, auth peer) de l'autre,
puis accorde les droits (`GRANT ALL PRIVILEGES ON DATABASE` et `GRANT ALL ON SCHEMA public`). La preuve système se
produit sur une machine de labo avec :
`sudo tests/provisioning/lab/verifier_sgbd.sh --activer-config` (les deux moteurs, idempotence rejouée, nettoyage
automatique ; `--engine pgsql` ou `--engine mysql` pour un seul moteur, `--garder` pour inspecter ensuite).
En mode simulation (défaut), aucune base physique n'est créée : `physical_client_databases_supported` reste `false`.

### 7.3.2 Hébergement : compte, mot de passe et accès SFTP — HOST

**Préconditions :** machine de labo jetable (snapshot à restaurer), helper installé
(`sudo sae_provision.install_server`), `SAE_PROVISIONING_MODE=system`,
`SAE_ALLOW_SIMULATED_PAYMENT_PROVISIONING=1`, zone DNS locale et `sshd_config` présents.
Le cahier des charges impose, à la commande payée, « un compte et un espace d'hébergement
(login / mot de passe fourni au client) » (§4.3) et l'accès aux données par SSH/SFTP (§3.3).

| ID | Prio | Cas à tester | Étapes | Résultat attendu |
|---|---|---|---|---|
| HOST-01 | P0 | Compte d'hébergement avec mot de passe initial et accès SFTP | Sur la VM jetable : `sudo -E python3 projet/tests-manuels/test-provisioning-live.py` (identité de labo par défaut `192.168.56.10` / `dataminer.sae.fr`, réglable par `SAE_LAB_IP`/`SAE_LAB_ZONE` — l'adresse doit être portée par une interface locale — et `SAE_LAB_ALLOW_NAT_FREE=1` hors VirtualBox) (ou commander un espace `HW-S` puis lire la confirmation de commande). | Le helper crée `saec<client>s<service>` avec un mot de passe aléatoire transmis **une seule fois** (`provisioning_credentials`), sans shell interactif (`/usr/sbin/nologin`), avec répertoire publié `<web_root>/<compte>/public` (propriétaire `<compte>:www-data`, `chmod 2750` + ACL `www-data` — `stat %a` affiche alors le mask de l'ACL, `2770`) et chroot `root:root 0755`, quota de l'offre, vhost Apache, enregistrement DNS et bloc `Match User` `internal-sftp -d /public` validé par `sshd -t`. `passwd -S` renvoie `P`, une connexion SFTP liste `/public`, et le mot de passe n'apparaît ni dans `services.ressource`, ni dans un fichier du serveur, ni sur une ligne de commande. |

**Exécution automatisée (sans hôte) :** `python3 -m unittest tests.provisioning.test_hosting_credentials`
(14 tests : création, secret non exposé, idempotence, deux clients, compte hérité sans mot de passe, dry-run, refus fail-closed et restauration d’un sshd_config refusé) ;
`php projet/back/tests/run.php` inclut `HostingCredentialsTest` (projection des identifiants
vers le client et retrait de tout secret avant persistance) ; `./test_all.sh` exécute les
deux suites. La preuve système est le canari labo ci-dessus, collée dans
`MATRICE_EXECUTION.csv` (cas HOST-01).

**Diagnostic en une passe.** `sudo bash projet/tests-manuels/test-vbox-safe.sh` (lecture seule, aucune
ressource créée) imprime les faits — adresses, routes, états des services, écoutes, politique — puis
chaque contrôle avec sa valeur attendue, les préconditions du canari en `INFO`, et la liste des échecs ;
il ne s'arrête plus au premier. **Page d'épreuve.** Servie sur `labo.dataminer.sae.fr` (variable `SAE_LAB_MARKER_HOST`) par un vhost
`<VirtualHost *:80>` : un vhost lié à l'adresse (`<VirtualHost 192.168.56.10:80>`) masquerait les vhosts
clients créés par le provisioning sur la même IP. **Profil de labo.** `SAE_LAB_MODE=disposable` (défaut) exige l'hôte jetable confiné ; `SAE_LAB_MODE=shared`
avec `SAE_LAB_SHARED_ACK=YES` conserve toutes les gardes de provisioning, l'adresse de labo, la réponse DNS
et la page d'épreuve, et se contente de **rapporter** les écarts d'environnement préexistants (services
activés au boot, écoutes hors boucle locale/labo). **Identité de labo.** Le helper en mode test n'exige plus l'adresse figée `192.168.56.50` : il accepte
toute adresse **non publique** (privée, partagée `100.64.0.0/10` ou bouclage) portée par la politique root,
et refuse une adresse publique. `test-vbox-safe.sh` cherche l'interface qui porte réellement l'adresse
(`SAE_LAB_IP`, `SAE_LAB_IF` pour forcer un nom de carte, `SAE_LAB_ALLOW_NAT_FREE=1` pour un labo sans NAT
VirtualBox). Le canari, lui, suit la politique root (`server_ip`, `local_zone`) : les variables
`SAE_LAB_IP`/`SAE_LAB_ZONE` ne peuvent que compléter une politique incomplète ou la confirmer, jamais la
contredire. Sur `sae-server` (Headscale `100.64.0.4`), `test-vbox-safe.sh` valide donc l'adresse mais
échouera sur les contrôles propres au montage VirtualBox (route NAT) si `SAE_LAB_ALLOW_NAT_FREE` n'est pas
positionné ; lancer alors `sudo -E SAE_LAB_ALLOW_NAT_FREE=1 python3 projet/tests-manuels/test-provisioning-all.py --live`.

### 7.4 Noms de domaine — DOM

**Préconditions :** API disponible, base accessible.

| ID | Prio | Cas à tester | Étapes | Résultat attendu |
|---|---|---|---|---|
| DOM-01 | P0 | Domaine disponible | Vérifier `test-dispo-123.fr` via l’interface et l’API. | `available: true`, nom normalisé, prix égal à l’offre `domaine` active et période cohérente. |
| DOM-02 | P0 | Domaine enregistré localement | Enregistrer `test-pris.fr` en base, puis le vérifier via l’interface et l’API. | `available: false` et message indiquant que le nom n’est pas disponible. |
| DOM-03 | P1 | Normalisation | Saisir `  MON-SITE.FR  `. | Le nom est converti en minuscules et les espaces sont retirés. |
| DOM-04 | P1 | Extension invalide | Vérifier `monsite.invalid`. | HTTP 400 et message « Extension de domaine invalide ». |
| DOM-05 | P0 | Injection et path traversal | Tester `monsite.fr;rm -rf /`, `../etc/passwd` et une charge SQL. | L’entrée est neutralisée ; aucune commande ni requête arbitraire n’est exécutée. |
| DOM-06 | P1 | Nom vide ou invalide | Vérifier une chaîne vide, `.fr`, `-test.fr` et des caractères seuls. | Le domaine est déclaré indisponible ou invalide, sans erreur serveur. |
| DOM-07 | P1 | Domaine multi-labels | Vérifier `blog.monsite.fr`. | Le comportement est explicite et conforme à la règle métier retenue. |
| DOM-08 | P1 | Vérification explicite | Saisir un domaine puis cliquer sur Vérifier. | Une seule requête API est envoyée, le bouton est occupé pendant l’appel et le résultat affiché correspond à la réponse. |
| DOM-09 | P1 | API indisponible | Couper l’API puis vérifier un domaine. | L’interface indique que la vérification est impossible ; elle ne doit pas afficher une disponibilité certaine. |
| DOM-10 | P0 | Domaine dans une commande | Ajouter l’offre `domaine` avec option `extension`, commander. | Le service et le domaine sont enregistrés avec le bon nom, la bonne extension et le bon renouvellement annuel. |
| DOM-11 | P1 | Redisponibilité après enregistrement | Après enregistrement d’un domaine, le vérifier à nouveau. | Il est considéré comme pris pour le client et pour les autres clients. |

### 7.5 Authentification, sessions et accès — AUTH

**Préconditions :** comptes Client A, Client B et client inactif disponibles.

| ID | Prio | Cas à tester | Étapes | Résultat attendu |
|---|---|---|---|---|
| AUTH-01 | P0 | Connexion valide | Se connecter avec Client A. | HTTP 200, session créée, redirection vers le tableau de bord. |
| AUTH-02 | P1 | Courriel invalide | Tenter une connexion avec `abc`. | HTTP 401 ou validation bloquante, sans révéler l’existence d’un compte. |
| AUTH-03 | P0 | Mauvais mot de passe | Tenter une connexion avec un mot de passe incorrect. | HTTP 401 et message générique. |
| AUTH-04 | P1 | Compte inexistant | Tenter une connexion avec un courriel inconnu. | Même comportement qu’un mauvais mot de passe. |
| AUTH-05 | P1 | Champs vides | Soumettre le formulaire sans courriel ou sans mot de passe. | L’envoi est bloqué et les champs sont signalés. |
| AUTH-06 | P0 | Limitation de force brute | Effectuer 5 échecs puis un 6ème avec le même courriel. | Les 5 premières tentatives sont traitées, la 6ème renvoie HTTP 429. |
| AUTH-07 | P1 | Réinitialisation après succès | Après plusieurs échecs, se connecter correctement. | Le compteur est réinitialisé et une nouvelle erreur ultérieure n’est pas bloquée immédiatement. |
| AUTH-08 | P0 | Déconnexion | Se connecter, appeler la déconnexion, puis réessayer une route protégée. | La session est détruite et la route protégée renvoie HTTP 401. |
| AUTH-09 | P0 | Route protégée anonyme | Appeler `/api/auth/me`, `/api/dashboard`, `/api/cart` sans session. | Les routes prévues authentifiées renvoient HTTP 401. |
| AUTH-10 | P1 | Persistance de session | Se connecter, recharger et ouvrir un nouvel onglet. | La session reste valide selon la configuration prévue. |
| AUTH-11 | P0 | Accès direct au dashboard | Ouvrir `client/dashboard.html` sans être connecté. | Redirection vers la connexion ou refus explicite ; aucune donnée client n’est affichée. |
| AUTH-12 | P0 | Compte inactif | Tenter de connecter le compte `est_actif = 0`. | La connexion est refusée avec un message générique. |
| AUTH-13 | P0 | CSRF absent à la connexion | Envoyer `POST /api/auth/login` sans token. | HTTP 403. |
| AUTH-14 | P0 | CSRF invalide | Envoyer un token modifié. | HTTP 403. |
| AUTH-15 | P0 | Absence du mot de passe dans les réponses | Examiner `/api/auth/me` et `/api/dashboard`. | Aucun champ `mot_de_passe` ou hachage n’est retourné. |
| AUTH-16 | P0 | Régénération de session | Comparer l’identifiant de session avant et après connexion. | L’identifiant change après authentification. |
| AUTH-17 | P2 | Absence d’option non implémentée | Ouvrir le formulaire de connexion. | Aucune option « Se souvenir de moi » non branchée sur l’API n’est affichée. |
| AUTH-18 | P2 | Mot de passe oublié | Cliquer sur le lien et suivre le parcours. | Un parcours fonctionnel existe ou le lien n’est pas présenté comme actif. |
| AUTH-19 | P0 | Inscription client | Créer un nouveau compte depuis le site. | Le compte est créé, connecté et peut passer commande ; sinon cas marqué `Non livré`. |
| AUTH-20 | P0 | Déconnexion depuis le dashboard | Cliquer sur Déconnexion dans l’espace client. | L’API de déconnexion est appelée et la session est invalidée. |

### 7.6 Panier — CART

**Préconditions :** Client A connecté, token CSRF disponible.

| ID | Prio | Cas à tester | Étapes | Résultat attendu |
|---|---|---|---|---|
| CART-01 | P0 | Ajout d’une offre | Ajouter `hw-s` au panier. | La ligne contient `offre_id`, quantité 1, prix serveur et options. |
| CART-02 | P1 | Ajout répété | Ajouter deux fois `hw-s` avec les mêmes options. | Une seule ligne est présente et la quantité passe à 2. |
| CART-03 | P1 | Options distinctes | Ajouter deux domaines avec extensions différentes. | Deux lignes distinctes sont créées. |
| CART-04 | P1 | Offre inexistante | Ajouter une offre inconnue. | HTTP 404, aucune ligne créée. |
| CART-05 | P0 | Ajout anonyme | Tenter l’ajout sans session. | HTTP 401. |
| CART-06 | P0 | CSRF absent | Tenter l’ajout sans token CSRF. | HTTP 403. |
| CART-07 | P1 | Retrait d’une ligne | Ajouter une ligne puis la supprimer avec sa clé. | La ligne disparaît du panier. |
| CART-08 | P2 | Retrait idempotent | Supprimer deux fois la même clé. | Aucune erreur bloquante ; le panier reste cohérent. |
| CART-09 | P1 | Vidage du panier | Ajouter plusieurs lignes puis vider le panier. | Le panier est vide. |
| CART-10 | P1 | Persistance du panier | Ajouter une offre, recharger la page, revenir. | Le panier reste disponible dans la session. |
| CART-11 | P0 | Isolation entre clients | Ajouter une offre avec Client A, puis ouvrir une session Client B. | Client B ne voit pas le panier de Client A. |
| CART-12 | P0 | Prix non falsifiable | Modifier le prix dans la requête d’ajout. | Le prix enregistré provient de l’offre serveur, pas du client. |
| CART-13 | P1 | Validation des options | Envoyer des options contenant des caractères hostiles ou un mauvais type. | Les options sont validées/encodées sans erreur serveur ni injection. |
| CART-14 | P0 | Commande avec panier vide | Appeler `POST /api/orders` sans ligne. | HTTP 400 « Le panier est vide ». |

### 7.7 Commande, paiement simulé et provisionnement — ORD

**Préconditions :** Client A connecté, panier préparé, API et base disponibles.

| ID | Prio | Cas à tester | Étapes | Résultat attendu |
|---|---|---|---|---|
| ORD-01 | P0 | Commande simple | Ajouter `hw-s`, puis créer la commande. | Une commande est créée, payée, provisionnée et le panier est vidé. |
| ORD-02 | P0 | Statuts retournés | Examiner la réponse de création. | La commande finale est `provisionnee`, la facture `payee`, les services `actif`. |
| ORD-03 | P0 | Calcul HT/TTC | Commander une offre à 5,00 € HT. | Total HT 5,00 €, TVA 1,00 €, total TTC 6,00 €. |
| ORD-04 | P0 | Quantités et totaux | Mettre deux fois `hw-s` au panier puis commander. | Total HT 10,00 € et TTC 12,00 € ; deux unités sont provisionnées ou la règle est explicitement documentée. |
| ORD-05 | P0 | Provisionnement espace web | Commander `hw-s`. | Un service actif contient 10 Mo, 3 courriels et les ressources attendues. |
| ORD-06 | P0 | Provisionnement serveur | Commander `sd-s`. | Le service contient CPU, RAM, stockage et accès root conformes à l’offre. |
| ORD-07 | P0 | Provisionnement base de données | Commander `base`. | Un service de base actif est créé avec un identifiant unique (`nom_base` = `sae_c<client>_s<service>`, aligné sur la base créée par le provisionneur local) ; le cas exécute en plus les contrôles SQL du dépôt (`projet/back/tests/sql/test_conformite.sql`) sur son schéma jetable, SQL-01 (nom de la base de recette) étant ignoré et signalé. |
| ORD-08 | P0 | Provisionnement domaine | Commander `domaine` avec une extension. | Le service et l’enregistrement de domaine sont créés avec renouvellement annuel. |
| ORD-09 | P1 | Provisionnement mailing | Commander `mail-lot` avec un lot. | Le service de mailing contient le lot demandé. |
| ORD-10 | P0 | Commande multi-services | Ajouter espace, base, domaine et serveur, puis commander. | Tous les services sont créés sans intervention manuelle. |
| ORD-11 | P0 | Double soumission | Double-cliquer ou envoyer deux requêtes de commande rapprochées. | Une seule commande est créée, ou la seconde est explicitement refusée sans doublon. |
| ORD-12 | P0 | Vidage après succès | Vérifier le panier après une commande réussie. | Le panier est vide. |
| ORD-13 | P0 | Panier après échec | Forcer un échec de provisionnement. | La commande n’est pas présentée comme réussie et le panier reste récupérable. |
| ORD-14 | P0 | Liste des commandes | Appeler `GET /api/orders`. | Seules les commandes du client connecté sont retournées. |
| ORD-15 | P1 | Détail d’une commande | Appeler `GET /api/orders/{id}` pour une commande du client. | HTTP 200 avec les bonnes données. |
| ORD-16 | P0 | IDOR sur commande | Utiliser l’identifiant d’une commande Client A depuis Client B. | HTTP 404, aucune fuite de données. |
| ORD-17 | P0 | Commande anonyme | Tenter une commande sans session. | HTTP 401. |
| ORD-18 | P0 | Commande sans CSRF | Tenter une commande avec un token absent ou invalide. | HTTP 403. |
| ORD-19 | P1 | Confirmation de paiement simulé | Vérifier le message et l’écran de confirmation. | Le client comprend que le paiement est simulé et que les services sont actifs. |
| ORD-20 | P0 | Atomicité en cas d’échec | Provoquer une erreur entre création, provisioning et facturation. | Aucun état partiel incohérent ne reste ; la transaction est annulée ou compensée. |
| ORD-21 | P1 | Référence unique | Créer plusieurs commandes. | Chaque référence est unique et respecte le format `DM-XXXXXXXX`. |
| ORD-22 | P1 | Périodicité de renouvellement | Commander un service mensuel et un domaine annuel. | Les dates de renouvellement correspondent respectivement à +1 mois et +1 an. |
| ORD-23 | P1 | Génération d’un devis | Préparer un panier et demander un devis. | Un devis récapitulatif est généré avant la commande ; sinon `Non livré`. |
| ORD-24 | P1 | Écran de confirmation | Terminer une commande depuis l’interface. | Un récapitulatif affiche référence, montants, services et facture ; sinon `Non livré`. |
| ORD-25 | P0 | Visibilité des services | Après commande, ouvrir l’espace client. | Les nouveaux services apparaissent avec le bon statut. |
| ORD-26 | P0 | Première commande complète (interface) | Depuis `/espace-client/commande`, choisir la périodicité, ajouter au panier un espace web (selon taille), le SGBD et le/les nom(s) de domaine, demander le devis, puis commander. | La première commande facture un mois d’hébergement, un mois de boîtes mail et la réservation annuelle du/des domaines : montants HT/TVA/TTC conformes au catalogue, domaine au prix annuel non proratisé, échéances +1 mois (mensuel) et +1 an (domaine), facture payée, PDF généré et tableau de bord à jour. |

**ORD-26 — parcours navigateur automatisé (base jetable).** Ce cas est joué par un vrai navigateur Chromium sur l’application PHP servie localement (front controller + assets du front), avec un schéma MySQL et un compte SQL jetables `dm_first_*` supprimés en `finally`. Il crée deux clients isolés (petite puis grande taille d’hébergement) pour prouver que le montant dépend de l’espace, du SGBD et de la taille. Prérequis : PHP CLI, client `mysql`, et un environnement virtuel Python (`python3 -m venv .venv-playwright`, puis `.venv-playwright/bin/pip install -e '.[browser-test]'` et `.venv-playwright/bin/python -m playwright install chromium`). Options utiles : `--headed` et `--slow-mo MS` pour une démonstration visible, `--video [DOSSIER]` pour enregistrer le parcours en WebM sans écran (défaut `projet/tests-manuels/captures-video`, ignoré par Git), `--invoice-type` pour la périodicité de facture, `--self-check` pour le contrôle statique sans PHP/MySQL/navigateur, `--keep-db` pour conserver le schéma jetable en cas de diagnostic. `--headed` exige un serveur graphique : sans `DISPLAY`/`WAYLAND_DISPLAY`, le test se relance automatiquement, avec les mêmes arguments, sous `xvfb-run -a` (paquet `xvfb`) ; si `xvfb-run` est absent il sort en code 2 « BLOQUÉ » sans créer de ressource, et il suffit alors d’installer `xvfb` ou de retirer `--headed` (headless par défaut). `--strict` reste accepté pour les commandes déjà enregistrées mais n'a plus d'effet : la périodicité par ligne et la facture détaillée sont vérifiées sans condition. Codes de sortie : 0 succès, 1 échec, 2 prérequis bloqués.

Depuis le 26/12/2026, les deux écarts constatés à la première exécution sont bloquants et donc corrigés dans le code : chaque ligne du panier affiche la périodicité de son offre (`CartController` renvoie `periode` et `duree_mois`, le domaine annuel s'affiche donc « Annuelle (12 mois) » et non « Mensuelle »), et la facture est détaillée en base dans `facture_lignes` — une ligne par service, avec `periode` et `duree_mois` (12 mois pour un domaine, 1 mois pour un abonnement) — reprise à l'identique par le PDF. Le test vérifie en base, pour la facture de la commande courante : la présence du détail, une entrée par service et par période, la durée, la somme des lignes égale au HT facturé, et l'existence d'un PDF valide. Une base antérieure doit appliquer `projet/back/config/migrations/2026-12-26-facture-lignes.sql`.

### 7.8 Espace client et tableau de bord — CLI

**Préconditions :** Client A connecté, données de démonstration et commandes de test disponibles.

| ID | Prio | Cas à tester | Étapes | Résultat attendu |
|---|---|---|---|---|
| CLI-01 | P0 | API du tableau de bord | Appeler `GET /api/dashboard`. | Le client, les statistiques, les services et les factures du client sont retournés. |
| CLI-02 | P0 | Données réelles du dashboard | Ouvrir le dashboard après connexion. | Les chiffres et tableaux proviennent de l’API, pas de valeurs statiques. |
| CLI-03 | P0 | Onglets du dashboard | Cliquer sur Overview, Services, Factures et Paramètres. | Le panneau correspondant s’affiche et les autres sont masqués. |
| CLI-04 | P1 | Navigation latérale | Cliquer sur chaque lien de la sidebar. | La section attendue s’ouvre et le lien actif est visuel. |
| CLI-05 | P1 | Tableau des services | Comparer les lignes affichées à `GET /api/dashboard`. | Nom, forfait, statut et renouvellement sont exacts. |
| CLI-06 | P0 | Accès au catalogue depuis l’espace client | Cliquer sur « Découvrir les offres » ou « Nouveau service ». | L’utilisateur rejoint le catalogue API ; aucun formulaire d’ajout simulé n’est affiché. |
| CLI-07 | P1 | Tableau des factures | Comparer les factures affichées à `/api/invoices`. | Numéro, dates, montant et statut sont exacts. |
| CLI-08 | P0 | Lien PDF | Cliquer sur PDF depuis une facture. | Le bon fichier PDF s’ouvre ou se télécharge. |
| CLI-09 | P1 | Coordonnées en lecture seule | Ouvrir Paramètres après connexion. | Les coordonnées proviennent de l’API et sont en lecture seule ; un lien vers le support permet de demander leur modification. |
| CLI-10 | P0 | Déconnexion | Cliquer sur Déconnexion. | La session est fermée et l’utilisateur revient à la connexion. |
| CLI-11 | P2 | Pagination des services | Utiliser première, précédent, suivant et dernière avec plus de cinq services. | Le nombre de pages correspond aux services API et chaque page affiche le bon sous-ensemble. |
| CLI-12 | P2 | Recherche globale API | Depuis un client connecté, rechercher le nom d’un de ses services dans le champ global; recommencer avec un autre client et une recherche portant sur le premier. | `GET /api/search` renvoie les pages publiques et uniquement les services du client de la session; le résultat ouvre l’onglet Services. Aucun résultat de service d’un autre client ni donnée de démonstration n’est exposé. |
| CLI-13 | P1 | État vide | Ouvrir le dashboard d’un nouveau client sans service. | Un état vide explicite remplace les données de démonstration. |
| CLI-14 | P1 | Calcul des allocations | Commander plusieurs espaces et comparer les totaux alloués. | Les totaux correspondent aux ressources des services ; les consommations ne sont affichées que si elles sont mesurées. |
| CLI-15 | P1 | Alerte factures impayées | Créer une facture impayée puis ouvrir le dashboard. | Le compteur et l’alerte correspondent au nombre réel de factures impayées. |
| CLI-16 | P0 | Protection du dashboard | Ouvrir le dashboard sans session ou avec une session expirée. | Redirection ou HTTP 401, sans affichage de données client. |
| CLI-17 | P0 | Quotas non simulés | Ouvrir le dashboard avec une ressource dont la consommation n’est pas mesurée. | La consommation affiche « Non disponible » ; aucun pourcentage 12 % ou 43 % n’est inventé. |

### 7.9 Factures, PDF et relances — FACT

**Préconditions :** Client A et Client B disponibles, TCPDF installé.

| ID | Prio | Cas à tester | Étapes | Résultat attendu |
|---|---|---|---|---|
| FACT-01 | P0 | Création après commande | Terminer une commande. | Une facture rattachée au client et à la commande est créée. |
| FACT-02 | P0 | Numérotation unique | Créer une facture pour Client A puis une pour Client B. | Les numéros sont uniques globalement et suivent le format `F-ANNEE-XXXX`. |
| FACT-03 | P0 | Cohérence financière | Vérifier HT, TVA et TTC sur une facture. | HT + TVA 20 % = TTC, avec deux décimales. |
| FACT-04 | P1 | Échéance | Vérifier la date d’échéance d’une facture émise aujourd’hui. | L’échéance correspond à J+30 jours. |
| FACT-05 | P0 | Liste des factures | Appeler `GET /api/invoices`. | Seules les factures du client connecté sont retournées. |
| FACT-06 | P1 | Détail d’une facture | Appeler `GET /api/invoices/{id}`. | HTTP 200 avec les données complètes. |
| FACT-07 | P0 | IDOR sur facture | Demander la facture de Client A depuis Client B. | HTTP 404. |
| FACT-08 | P0 | Téléchargement PDF | Appeler `/api/invoices/{id}/pdf`. | HTTP 200, `Content-Type: application/pdf`, fichier lisible. |
| FACT-09 | P0 | Conformité du PDF | Comparer le PDF au modèle de l’annexe A. | Logo, coordonnées, client, dates, référence, colonnes, HT, TVA et TTC sont présents. |
| FACT-10 | P1 | Régénération à la demande | Supprimer le fichier PDF puis redemander la facture. | Le PDF est régénéré et la référence en base est mise à jour. |
| FACT-11 | P1 | TCPDF absent | Retirer ou masquer TCPDF, puis créer une commande. | La facture reste en base, l’échec PDF est explicite et aucune fausse confirmation n’est affichée. |
| FACT-12 | P0 | Path traversal PDF | Forcer un `pdf_path` hors de `INVOICE_DIR`. | HTTP 403 et aucun fichier externe n’est lu. |
| FACT-13 | P1 | Envoi de la facture | Émettre une facture avec une adresse mail valide. | Le PDF est envoyé ou la notification est enregistrée ; sinon `Non livré`. |
| FACT-14 | P0 | Relances et suspension | Faire passer une facture par trois relances. | Les relances sont tracées et le service est suspendu à la troisième ; sinon `Non livré`. |
| FACT-15 | P1 | Statut de paiement | Marquer une facture payée puis la reconsulter. | Le statut est mis à jour dans l’API, le dashboard et le PDF. |
| FACT-16 | P1 | Types de factures | Générer une facture mensuelle, ponctuelle et annuelle. | Le type et la période sont correctement enregistrés et affichés. |
| FACT-17 | P1 | Avoir | Émettre un avoir depuis l’administration. | L’avoir est lié à la facture et comptabilisé ; sinon `Non livré`. |
| FACT-18 | P0 | Réponse de création à jour | Examiner la réponse JSON après création. | Le statut `payee` et le chemin PDF sont présents, sans valeurs périmées. |

### 7.10 Administration, comptabilité et supervision — ADMIN

**Préconditions :** module administrateur disponible. Sinon, marquer les cas `Non livré`.

| ID | Prio | Cas à tester | Étapes | Résultat attendu |
|---|---|---|---|---|
| ADMIN-01 | P0 | Connexion administrateur | Se connecter avec un compte admin. | L’espace admin est accessible et le rôle est reconnu. |
| ADMIN-02 | P0 | Isolation des rôles | Tenter d’accéder à l’admin avec un compte client. | Accès refusé, sans fuite de données. |
| ADMIN-03 | P1 | Chiffre d’affaires mensuel | Consulter le CA du mois courant. | Le total correspond aux factures payées du mois. |
| ADMIN-04 | P1 | Chiffre d’affaires annuel | Consulter le CA de l’année. | Le total correspond aux factures payées de l’année. |
| ADMIN-05 | P1 | Factures impayées par tranche | Filtrer les impayés de 0–30, 31–60 et plus de 60 jours. | Chaque facture apparaît dans la bonne tranche. |
| ADMIN-06 | P1 | Clients dans le rouge | Identifier les clients avec impayés ou blocage. | La liste et le statut sont exacts. |
| ADMIN-07 | P0 | Blocage/déblocage client | Bloquer un client, tenter une connexion, puis le débloquer. | Le compte bloqué ne peut pas se connecter ; le déblocage rétablit l’accès. |
| ADMIN-08 | P1 | Blocage site ou mail | Bloquer un service ciblé. | Le service concerné est suspendu sans affecter les autres. |
| ADMIN-09 | P1 | Suppression d’un espace client | Supprimer un compte de test. | Les données liées sont supprimées ou archivées selon la règle prévue. |
| ADMIN-10 | P1 | Gestion du catalogue | Ajouter, modifier et désactiver une offre. | Les changements sont répercutés dans le catalogue public. |
| ADMIN-11 | P1 | Consultation des paiements | Filtrer les factures payées, en attente et impayées. | Les résultats sont exacts et le détail est accessible. |
| ADMIN-12 | P1 | Émission d’un avoir | Créer un avoir pour une facture. | L’avoir est numéroté, lié et comptabilisé. |
| ADMIN-13 | P1 | Notification client | Envoyer une notification depuis l’admin. | Le message est enregistré et le destinataire le reçoit. |
| ADMIN-14 | P1 | Contrôle du mailing de masse | Signaler ou bloquer une campagne. | L’administrateur est alerté et peut bloquer l’envoi. |
| ADMIN-15 | P1 | Supervision des bases | Consulter les bases clients et leur état. | Les informations affichées correspondent aux bases réelles. |
| ADMIN-16 | P2 | Traçabilité des actions | Effectuer une action administrative sensible. | Un journal horodaté identifie l’action et son auteur. |

**Exécution automatisée :** `python3 tests/browser/run_admin_suite.py` (tous les cas), `--from ADMIN-07`, `--tests ADMIN-12
ADMIN-15`, ou `--self-check` (contrôle documentaire sans navigateur). La suite sert la console depuis un serveur statique
local, avec l’API entièrement simulée : elle charge `projet/front/admin/index.html` et `factures.html`, deux copies HTML
**générées** depuis les vues PHP (`admin.php`, `admin-factures.php`) par `python3 tests/browser/generer_admin_statique.py`.
Ce générateur vérifie aussi que chaque identifiant DOM utilisé par `admin.js`/`factures.js` existe dans la page ; le
contrôle est rejoué par `./test_all.sh`. Conséquence : un scénario ADMIN validé ici démontre le comportement de
l’interface et des appels d’API, pas la persistance réelle (les réponses sont des fixtures).

### 7.11 Messagerie, quotas et sauvegardes — MAIL/BACKUP

**Préconditions :** recette Docker isolée pour les tests locaux; `sae-client` et `sae-server` séparées pour le contrôle réseau. Aucun email externe ni compte permanent ne doit être utilisé. Les tests Docker n’attestent pas le fonctionnement du daemon de l’hôte.

| ID | Prio | Cas à tester | Étapes | Résultat attendu |
|---|---|---|---|---|
| MAIL-01 | P0 | Image mail jetable | Construire `tests/provisioning/mail-docker/Dockerfile` puis lancer le conteneur avec `--network none`, sans ports publiés ni volumes hôte. | Build réussi; la suite locale termine avec succès; conteneur supprimé en fin de run. |
| MAIL-02 | P0 | Envoi SMTP authentifié local | Dans le conteneur jetable, créer un compte système aléatoire, STARTTLS sur 587, authentifier et envoyer à sa propre adresse locale. | Authentification et remise SMTP acceptées; aucune sortie réseau externe possible. |
| MAIL-03 | P0 | Réception IMAP de la boîte jetable | Lire via IMAP STARTTLS sur 143 le message contenant le marqueur unique envoyé par MAIL-02. | Le message exact est retrouvé dans l’INBOX de l’utilisateur temporaire. |
| MAIL-04 | P1 | Quota effectif de boîte | Interroger `doveadm quota get` pour le compte temporaire. | Une limite STORAGE de 1 GiB est retournée. Le test ne remplit pas 1 GiB. |
| MAIL-05 | P1 | Taille maximale de message | Soumettre localement un message supérieur à 5 MiB à la boîte temporaire. | Postfix rejette le message avec une réponse SMTP 5xx. |
| MAIL-06 | P0 | Nettoyage de la boîte de test | À la fin de MAIL-01/05, vérifier le nettoyage en `finally`. | Le compte Unix et son home sont supprimés; aucun email ni identifiant permanent n’est laissé. |
| MAIL-07 | P1 | Traversée réseau depuis la VM cliente | Depuis `sae-vbox`, exécuter `python3 tests/provisioning/test_mail_acceptance.py --remote-host 100.64.0.4`. | TCP 25, 587 et 143 joignables depuis le client; EHLO/STARTTLS réussis. Ne valide pas Internet public, MX externe ni authentification de boîte. |
| MAIL-08 | P1 | Contrôle complet des services mail de l’hôte | Sur `sae-server` de recette uniquement, lancer `sudo python3 tests/provisioning/test_mail_acceptance.py --local --domain dataminer.sae.fr`; le script crée puis supprime son compte aléatoire, sans toucher à `tbtest`. | Envoi/réception/quotas/limite valides contre les services de l’hôte; compte de recette supprimé. |
| MAIL-09 | P0 | Envoi SMTP réel et lecture IMAP depuis VM cliente | Depuis `sae-vbox`, authentifier le compte de test sur SMTP STARTTLS 587, envoyer à sa propre adresse, puis retrouver le marqueur par IMAP STARTTLS 143. | Message de test exact visible dans l’INBOX après soumission SMTP authentifiée. En recette uniquement; vérifier le certificat TLS, ne jamais réutiliser la désactivation de validation en production. |
| BACKUP-01 | P0 | Snapshot manuel réel | Sur le serveur prévu, lancer `sudo /usr/local/sbin/sae-backup.sh`; vérifier retour, contenu, dump compressé et cible `latest`. | Snapshot daté, fichiers/dump présents, `latest` pointe dessus, journal sans erreur. |
| BACKUP-02 | P1 | Planification quotidienne et rétention | Vérifier cron quotidien 03:00, snapshots plus jeunes que 180 jours et suppression des plus anciens dans une racine temporaire. | Job planifié; politique 180 jours appliquée sans supprimer une sauvegarde récente. Un test unitaire temporaire n’atteste pas que cron s’exécute réellement. |
| BACKUP-03 | P0 | Restauration | Restaurer fichiers et dump dans un répertoire et schéma jetables distincts; comparer checksum et requêtes sentinelles. | Les données sont restaurables et concordent; la restauration n’écrase pas le service actif. |

### 7.12 Non fonctionnel, navigateurs et accessibilité — NF

**Préconditions :** environnements et navigateurs disponibles.

| ID | Prio | Cas à tester | Étapes | Résultat attendu |
|---|---|---|---|---|
| NF-01 | P1 | Chrome récent | Exécuter les parcours critiques sur Chrome. | Aucun défaut bloquant. |
| NF-02 | P1 | Firefox récent | Exécuter les parcours critiques sur Firefox. | Aucun défaut bloquant. |
| NF-03 | P2 | Safari ou Edge | Exécuter les parcours principaux. | Aucun défaut majeur de rendu ou de compatibilité. |
| NF-04 | P1 | Navigation clavier | Parcourir les pages sans souris. | Toutes les actions essentielles sont accessibles au clavier. |
| NF-05 | P1 | Contraste | Vérifier textes, boutons et alertes en thème clair et sombre. | Le contraste respecte WCAG AA pour les textes essentiels. |
| NF-06 | P2 | Lecteur d’écran | Vérifier les landmarks, titres, libellés et messages d’erreur. | La structure et les messages sont compréhensibles. |
| NF-07 | P1 | Temps de chargement | Charger les pages principales avec le réseau du navigateur limité. | Le contenu essentiel reste utilisable et les états de chargement disparaissent. |
| NF-08 | P1 | Temps de réponse API | Mesurer les principales routes avec `curl` ou les DevTools. | Les temps restent sous le seuil convenu, par exemple 2 s hors traitement lourd. |
| NF-09 | P2 | Charge modérée | Simuler 20 à 50 utilisateurs simultanés sur catalogue et connexion. | Aucune erreur 5xx généralisée ni corruption de données. |
| NF-10 | P2 | Grandes listes | Créer plusieurs dizaines de commandes/factures. | La pagination et les performances restent correctes. |
| NF-11 | P1 | Dates et fuseaux | Vérifier émission, échéance et renouvellement près d’un changement de mois. | Les dates sont cohérentes avec le fuseau configuré. |
| NF-12 | P1 | Accents et UTF-8 | Saisir des noms et messages accentués. | Les données sont conservées sans corruption. |
| NF-13 | P2 | Impression du PDF | Ouvrir et imprimer une facture. | Le document tient sur une page lisible et sans élément coupé. |
| NF-14 | P2 | Dégradation sans JavaScript | Désactiver JavaScript et ouvrir le site. | Les informations essentielles restent accessibles ou un message explique la limitation. |

### 7.13 Régression et acceptation finale — REG

**Préconditions :** campagne précédente terminée, anomalies corrigées, code de la branche déployé et environnement de recette réinitialisable. Utiliser uniquement des comptes et des données de test pour tout scénario qui crée une commande, un service ou une facture.

**Code couleur des résultats (aucune priorité P0/P1/P2 dans REG) :** 🔴 **Échec** = fonctionnalité livrée non conforme; 🟠 **Non implémenté / Non livré** = fonctionnalité explicitement absente du produit; 🟢 **Réussi** = preuve d’exécution disponible; ⚪ **Non exécuté** = cas défini mais pas encore lancé. Le dépôt contient déjà une interface de checkout et le paiement simulé; l’E2E complet reste à exécuter, ce qui n’est pas un motif pour classer la fonctionnalité comme non livrée.

| ID | État actuel | Cas unique | Étapes | Résultat attendu |
|---|---|---|---|---|
| REG-01 | ⚪ Non exécuté | Parcours d’achat complet sur base jetable | `test_reg_lifecycle.py` crée un schéma et un client isolés; Playwright se connecte au vrai front, ajoute HW-S, vérifie le devis, confirme la commande via l’API PHP et contrôle service, facture et PDF dans ce même schéma. | Une commande unique; service, facture et PDF correspondent au client/offre/prix/statut attendus; aucun appel API simulé dans ce scénario. |
| REG-02 | ⚪ Non exécuté | Rejet d’un panier vide | Vider le panier, tenter de confirmer l’achat par l’interface puis par l’API; comparer le nombre de commandes avant/après. | L’achat est refusé avec message/erreur contrôlée; aucune commande, facture ni provision n’est créée. |
| REG-03 | ⚪ Non exécuté | Authentification invalide et session expirée | Essayer un mauvais mot de passe, puis simuler/laisser expirer une session et recharger une route protégée. | Connexion refusée sans révéler si le compte existe; route protégée redirige/refuse; aucune donnée client n’est affichée. |
| REG-04 | ⚪ Non exécuté | Mutation sans jeton CSRF | Depuis une session de recette, rejouer une mutation autorisée sans jeton CSRF et contrôler la base/état après réponse. | Réponse de refus attendue; panier, commande, facture et services restent inchangés. |
| REG-05 | ⚪ Non exécuté | Accès croisé aux ressources client | Avec deux clients A/B, obtenir les identifiants de ressources A et demander celles-ci avec la session B (commande, service, facture, PDF). | Chaque accès non propriétaire est refusé sans fuite de contenu ou de métadonnées; aucun état n’est modifié. |
| REG-06 | ⚪ Non exécuté | Suite de régression API et sécurité | Exécuter `php projet/back/tests/run-api.php`, puis les cas AUTH-06 et AUTH-16 avec leurs fixtures isolées. | La suite termine sans échec; refus d’accès et protections restent actifs; fixtures nettoyées. |
| REG-07 | ⚪ Non exécuté | Correspondance cahier des charges | Parcourir la matrice de traçabilité, vérifier les preuves et rattachements de tests pour les critères d’acceptation. | Chaque exigence est couverte par un résultat récent ou explicitement marquée Non livré / Non applicable avec justification; aucun succès sans preuve. |
| REG-08 | ⚪ Non exécuté | Panier conservé et recalculé | Ajouter une offre, recharger et naviguer; modifier la quantité/options si disponible, puis supprimer l’offre. Comparer totaux UI/API. | Le panier persiste selon le contrat, total et période sont recalculés exactement; suppression vide l’état sans créer de commande. |
| REG-09 | ⚪ Non exécuté | Confirmation de commande unique | Confirmer une commande de test puis répéter rapidement la même requête ou double-cliquer; compter commandes, factures et services associés. | L’idempotence empêche tout doublon; une seule commande et ses artefacts sont créés. |
| REG-10 | ⚪ Non exécuté | Échec de paiement simulé | Intercepter/simuler un refus du paiement de test à la confirmation, puis consulter panier et tableau de bord. | La commande n’est pas marquée payée/provisionnée; l’échec est expliqué, le panier reste cohérent et aucun service actif indu n’apparaît. |
| REG-11 | ⚪ Non exécuté | Provisionnement et statut du service | Après achat réussi en recette, vérifier la ressource créée, son propriétaire, son offre, sa période et son statut dans l’interface/API. | Le service est rattaché au bon client et à la bonne commande; statut conforme; pas de provisionnement doublé. |
| REG-12 | ⚪ Non exécuté | Cohérence facture/commande | Comparer lignes, HT, TVA, TTC, échéance, statut et références entre facture, commande et API. | Valeurs et arrondis concordent; aucune facture orpheline ou attribuée au mauvais client. |
| REG-13 | ⚪ Non exécuté | Téléchargement PDF autorisé | Télécharger le PDF d’une facture du client connecté; vérifier code HTTP, type MIME, signature PDF et champs affichés. | Le PDF valide correspond à la facture consultée, sans erreur serveur ni données d’un autre client. |
| REG-14 | ⚪ Non exécuté | Non-régression isolation après achat | Après création de données par A, tenter les accès direct/IDOR par B pour les identifiants créés (commande, service, facture et PDF). | Aucun identifiant séquentiel ou URL directe ne contourne l’autorisation; réponse de refus et données privées absentes. |
| REG-15 | ⚪ Non exécuté | Catalogue indisponible pendant l’achat | Simuler une panne/indisponibilité catalogue entre ajout panier et confirmation; réessayer puis restaurer le service. | L’achat périmé est bloqué ou recalculé selon le contrat; aucun prix client fourni n’est accepté sans validation serveur. |
| REG-16 | ⚪ Non exécuté | Retour arrière et actualisation | Durant le parcours de commande, actualiser chaque étape et utiliser précédent/suivant du navigateur; inspecter les états finaux. | Pas de double soumission, d’état fantôme ni de fuite de données; l’URL et l’étape affichée restent cohérentes. |
| REG-17 | ⚪ Non exécuté | Nettoyage contrôlé des données isolées | Après REG-01, supprimer les fichiers PDF du parcours et le client de campagne dans le schéma jetable; vérifier les tables métier et un client sentinelle hors campagne. | Aucune donnée liée à la campagne ne reste; la sentinelle demeure inchangée; le schéma et l’utilisateur SQL jetables sont supprimés en `finally`. |
| REG-18 | ⚪ Non exécuté | Migration sur schéma legacy non vide | Créer un schéma isolé à partir du DDL livré en retirant les champs/tables ajoutés par les migrations; ajouter un client, une commande et une facture sentinelles; appliquer les migrations dans l’ordre puis comparer les données. | Migrations terminent; les données préexistantes restent identiques; `rappel_count` est initialisé à 0 et les tables nouvelles attendues existent; schéma jetable supprimé ensuite. |

#### Installation de l’environnement de test (Debian, PEP 668)

Prérequis système, à faire une fois par machine de recette (Debian/Ubuntu). `php-cli` fournit
le serveur `php -S` utilisé par les tests navigateur, `php-mysql` l’extension PDO MySQL, et
`mariadb-client` le client `mysql` qui crée/supprime les schémas jetables. `xvfb` n’est utile
que pour une démonstration `--headed` : sans écran, le test se relance de lui-même sous
`xvfb-run -a`, donc sans `xvfb` ces options sortent en « BLOQUÉ » (code 2) :

```bash
sudo apt update
sudo apt install -y php-cli php-mysql mariadb-client python3 python3-venv python3-pip git rsync xvfb

# Vérifications immédiates
php -v && php -m | grep -i pdo_mysql && mysql --version
sudo mysql -e "SELECT VERSION();"        # doit répondre sans mot de passe (utilisé par --admin-via-sudo)
```

Environnement Python isolé : Debian refuse `pip` hors venv (PEP 668), donc jamais de
`sudo pip` ni de `--break-system-packages`. `python3 -m venv` échoue si `python3-venv`
n’est pas installé (paquet ci-dessus) :

```bash
cd ~/S303
python3 -m venv .venv-playwright
.venv-playwright/bin/pip install --upgrade pip
.venv-playwright/bin/pip install -e '.[browser-test]'
```

Navigateur Chromium de Playwright : l’installation des binaires se fait **sans** `sudo`
(dossier `~/.cache/ms-playwright`), seule l’installation des bibliothèques système
demande les droits root :

```bash
.venv-playwright/bin/python -m playwright install chromium
sudo .venv-playwright/bin/python -m playwright install-deps chromium
.venv-playwright/bin/python -m playwright --version
python tests/browser/test_first_order_billing.py --self-check   # contrôle statique sans PHP/MySQL/navigateur
```

Mise à jour du code et, pour une base déjà déployée, du détail de facture :

```bash
git fetch origin && git switch arena/b1f02202-s303 && git pull --ff-only
sudo mysql datamining < projet/back/config/migrations/2026-12-26-facture-lignes.sql
```

Les schémas de test (`dm_first_*`, `dm_reg_*`, `dm_cart_*`…) sont créés puis supprimés par
les runners ; l’environnement de test n’a besoin d’aucune base préchargée. Les options
`--admin NOM` remplacent `--admin-via-sudo` quand `sudo mysql` n’est pas disponible.

#### Commandes d’exécution REG

Commande principale, depuis la racine du dépôt; elle lance la vérification automatique de traçabilité, les scénarios UI checkout avec API fixture, les suites AUTH/CART/ORD/FACT et les contrats API, puis les parcours REG-01/17/18 et ORD-26 en base jetable. Les vérifications de déploiement réel ne sont pas automatisées par cette commande. L’environnement (venv, Chromium, paquets Debian) est décrit dans « Installation de l’environnement de test » ci-dessus :

```bash
# Campagne automatisée (adapter --admin NOM si sudo mysql n'est pas disponible)
.venv-playwright/bin/python tests/browser/run_reg_suite.py --admin-via-sudo

# Même campagne en navigateur visible (démonstration) :
.venv-playwright/bin/python tests/browser/run_reg_suite.py --admin-via-sudo --headed --slow-mo 300
```

Si l’utilisateur MySQL local n’est pas accessible via `sudo`, utiliser `--admin NOM_UTILISATEUR` à la place; le mot de passe est demandé de manière masquée. Les bases temporaires sont créées par les runners isolés. Ne jamais exécuter sur la base de production.

Pour exécuter les composants individuellement ou diagnostiquer un cas, utiliser :

```bash
# Environnement déjà décrit plus haut ; pour abréger les commandes :
source .venv-playwright/bin/activate   # ensuite « python » pointe sur le venv

# Contrats API et contrôles backend (PHP requis)
php projet/back/tests/run-api.php

# AUTH isolés; --admin-via-sudo utilise sudo mysql et crée des schémas jetables
python tests/browser/run_auth_suite.py --admin-via-sudo --from AUTH-06

# cas AUTH navigateur : cibler une instance qui répond (--base ou SAE_BASE_URL)
# routes actuelles /espace-client et /inscription; sans instance joignable, BLOQUÉ AUTH (code 2)
python tests/browser/run_auth_suite.py --admin-via-sudo --from AUTH-17 --base http://127.0.0.1:8080

# Scénarios CART isolés (les tests peuvent créer/supprimer leurs propres fixtures)
python tests/browser/run_cart_suite.py --admin-via-sudo --from CART-11

# Scénarios de commande isolés
python tests/browser/run_ord_suite.py --admin-via-sudo --from ORD-16

# Un cas ORD isolé (ORD-01 à ORD-25) : chaque cas a son lanceur de premier niveau,
# options --admin/--admin-via-sudo transmises au harnais partagé
python tests/browser/test_ord07.py --admin-via-sudo      # provisionnement base + contrôles SQL

# ORD-26 : première commande (un mois d'hébergement + boîtes mail + domaine annuel)
# parcours Playwright complet sur base jetable; --self-check ne demande ni PHP ni MySQL
python tests/browser/test_first_order_billing.py --admin-via-sudo
python tests/browser/test_first_order_billing.py --self-check
# sans activation du venv (Debian PEP 668) :
.venv-playwright/bin/python tests/browser/test_first_order_billing.py --admin-via-sudo

# démonstration visible : sans écran, relance automatique sous xvfb-run (paquet xvfb)
.venv-playwright/bin/python tests/browser/test_first_order_billing.py \
    --admin-via-sudo --headed --slow-mo 300

# démonstration enregistrée : vidéo WebM du parcours, sans écran ni xvfb
.venv-playwright/bin/python tests/browser/test_first_order_billing.py \
    --admin-via-sudo --video --slow-mo 300

# option historique sans effet : facture détaillée + périodicité par ligne sont
# déjà bloquantes (la commande reste valable, code de sortie identique)
.venv-playwright/bin/python tests/browser/test_first_order_billing.py --admin-via-sudo --strict

# Contrôles SQL du dépôt (lecture seule) : 36 contrôles, nombre attendu déduit du fichier
# sur la base de recette `datamining`
DB_HOST=127.0.0.1 DB_USER=utilisateur DB_PASS='secret-de-test' projet/back/tests/sql/run.sh
# sur un schéma jetable, autorisation explicite et SQL-01 (nom de base) ignoré
DB_NAME=dm_verif ALLOW_NON_DATAMINING_TEST_DB=1 DB_USER=utilisateur DB_PASS='…' \
    projet/back/tests/sql/run.sh

# FACT ciblés, dont contrôle PDF/autorisation selon le scénario
python tests/browser/run_fact_suite.py --tests FACT-07 FACT-09

# Test mail local isolé dans Docker (aucun port publié, aucun compte hôte)
docker build -f tests/provisioning/mail-docker/Dockerfile -t sae-mail-acceptance .
docker run --rm --name sae-mail-acceptance --network none sae-mail-acceptance

# Contrôle réseau/TLS depuis sae-vbox (remplacer par l’IP Tailscale actuelle si elle change)
python3 tests/provisioning/test_mail_acceptance.py --remote-host 100.64.0.4
# Après configuration d’un nom interne et d’un certificat approuvé : ajouter --verify-tls

# Sur sae-server de recette seulement : SMTP/IMAP, quota, limite 5 MiB et nettoyage
sudo python3 tests/provisioning/test_mail_acceptance.py --local --domain dataminer.sae.fr

# Test manuel de sauvegarde réelle, uniquement sur le serveur autorisé
sudo /usr/local/sbin/sae-backup.sh
```

| Cas REG | Commande / mode d’exécution |
|---|---|
| REG-01, REG-17 | `python tests/browser/test_reg_lifecycle.py --admin-via-sudo --tests REG-01 REG-17`. Lance le vrai front Playwright : le proxy sert les assets statiques du front et transmet au serveur PHP local aussi bien les pages (rendues par `PageController`, aucun HTML statique) que `/api`; vérifie ensuite la commande, le service, la facture et le PDF dans la même base jetable, puis le nettoyage et la préservation d’une ligne sentinelle. |
| REG-02, REG-08, REG-09, REG-10, REG-15, REG-16 | `python tests/browser/test_reg_checkout_ui.py --tests REG-02 REG-08 REG-09 REG-10 REG-15 REG-16` + `python tests/browser/run_cart_suite.py --admin-via-sudo --from CART-01`. La première commande exige **PHP CLI** (la page de commande est rendue côté serveur par `back/app/Views/pages/checkout.php`, elle n'existe pas en HTML statique sous `projet/front`) et ne crée aucune base : toutes les réponses `/api/**` sont des fixtures interceptées par Playwright. Sans PHP, la suite sort en code 2 « BLOQUÉ » plutôt que d'attendre un sélecteur absent. Les actions du panier sont contrôlées en taille (42 px) et en rayon (10 px) ; leur `display` est accepté en `flex` ou `inline-flex`, car `#add-offer` est un élément de `.form-inline` (conteneur flex) et un élément flex est blockifié par le navigateur. |
| REG-03 | `python tests/browser/run_auth_suite.py --admin-via-sudo --from AUTH-01` (suite AUTH complète). |
| REG-04, REG-06 | `php projet/back/tests/run-api.php` puis `python tests/browser/run_auth_suite.py --admin-via-sudo --from AUTH-06`; contrôles commande sans CSRF : `python tests/browser/run_ord_suite.py --admin-via-sudo --from ORD-17`. |
| REG-05, REG-14 | `python tests/browser/run_cart_suite.py --admin-via-sudo --from CART-11`, `python tests/browser/run_ord_suite.py --admin-via-sudo --from ORD-16`, puis `python tests/browser/run_fact_suite.py --tests FACT-07 FACT-09`. Fournir les deux comptes/fixtures A et B selon les prérequis du test. |
| REG-07 | Inclus dans `python tests/browser/test_reg_traceability.py`; vérifie les IDs uniques et que chaque référence CDC pointe vers un test existant. Ce contrôle documentaire ne valide pas l’exécution/conformité réelle des exigences. |
| REG-09, REG-10, REG-11 | `python tests/browser/run_ord_suite.py --admin-via-sudo --from ORD-01`; rejouer le test précis idempotence/échec si présent dans le scénario ORD courant. Paiement effectif externe hors périmètre, succès simulé seulement. |
| REG-12, REG-13 | `python tests/browser/run_fact_suite.py --tests FACT-01 FACT-02 FACT-07 FACT-09 FACT-11`. |
| REG-15, REG-16 | `python tests/browser/run_fact_suite.py --tests FACT-01 FACT-03 FACT-16 FACT-18` et vérification manuelle checkout/refresh sur recette. |
| REG-17 | Inclus avec REG-01 dans `python tests/browser/test_reg_lifecycle.py --admin-via-sudo --tests REG-17`; la base et le compte test sont jetables, un client sentinelle vérifie la préservation des données hors campagne. |
| REG-18 | `python tests/browser/test_reg_lifecycle.py --admin-via-sudo --tests REG-18`; crée un schéma isolé legacy non vide, applique les migrations du dépôt et vérifie tables, colonnes et données préexistantes. Aucune VM ni base partagée n’est touchée. |

**Lecture des commandes :** les cas AUTH navigateur ciblent `SAE_BASE_URL` (défaut `http://dataminer.sae.fr`) via les routes actuelles `/espace-client`, `/espace-client/tableau-de-bord` et `/inscription`; si l’hôte ne répond pas (DNS, service arrêté, vhost absent), `run_auth_suite.py` sort en orange « BLOQUÉ AUTH » (code 2) sans traceback et la campagne marque l’étape AUTH comme bloquée. Utiliser `--base URL` (suite AUTH ou `run_reg_suite.py --base URL`) ou `SAE_BASE_URL=…` vers une instance qui sert la branche courante; les cas AUTH-01/08/10/15/16/20 exigent en plus un compte de recette présent dans la base ciblée (`SAE_TEST_EMAIL`, `SAE_TEST_PASSWORD`). Depuis le 26/12/2026, la suite AUTH partage un seul Chromium entre tous les cas navigateur (l’agrégateur le lance avec `--remote-debugging-port` et chaque cas s’y connecte par `AUTH_CDP_URL`, en gardant un contexte isolé par cas) ; `--no-shared-browser` rétablit un lancement par cas pour comparer les durées. AUTH-13/14 n’ouvrent plus de navigateur (requête HTTP directe avec cookie de CSRF), et AUTH-03/04 comparent désormais le message réellement affiché par `login.js` sur un 401 — « Identifiants invalides ou accès désactivé. Si votre accès a été suspendu par la modération, contactez le support. » — puis vérifient dans le bilan que les deux messages sont identiques (anti-énumération). `--headed` (et `--slow-mo MS`) est reconnu par `run_reg_suite.py` et par les composants navigateur qui l'exposent (`test_first_order_billing.py`, `test_reg_lifecycle.py`, `test_reg_checkout_ui.py`); sans `DISPLAY`/`WAYLAND_DISPLAY`, le test se relance automatiquement sous `xvfb-run -a` (paquet `xvfb`) et, si `xvfb-run` manque, sort en orange « BLOQUÉ » (code 2) sans créer de ressource. La campagne applique l'option à REG UI checkout, ORD-26 et REG-01/17/18; les suites AUTH/CART/ORD/FACT restent headless. Les options `--admin-via-sudo` utilisent `sudo mysql` pour créer des schémas jetables et ne doivent pas viser une base de production. Une sortie orange `NON LIVRÉ` n’est réservée qu’à une vraie fonctionnalité absente; une sortie rouge indique un échec reproductible. Le paiement bancaire réel reste hors périmètre et ne doit pas être simulé comme une intégration acquise.

### 7.14 Tests API automatisés — API

Les cas `API-01` à `API-20` ne sont plus exécutés manuellement. Ils sont couverts par la suite automatique `projet/back/tests/ApiContractTest.php`.

**Commande :**

```bash
php projet/back/tests/run-api.php
```

La suite démarre automatiquement un serveur PHP de test, crée ses données, exécute les vérifications, nettoie les fixtures et arrête le serveur. Une URL d’API existante peut aussi être fournie via `DATAMINING_TEST_API_URL`.

| Ancien ID | Test automatique |
|---|---|
| API-01 | `testApi01JsonAndUtf8` |
| API-02 | `testApi02DocumentedHttpStatuses` |
| API-03 | `testApi03MalformedJson` |
| API-04 | `testApi04UnsupportedMethod` |
| API-05 | `testApi05UnknownRoute` |
| API-06 | `testApi06SqlInjection` |
| API-07 | `testApi07XssPayloads` |
| API-08 | `testApi08CsrfOnMutations` |
| API-09 | `testApi09IdorOnOrdersAndInvoices` |
| API-10 | `testApi10SecurityHeaders` |
| API-11 | `testApi11ErrorDisclosure` |
| API-12 | `testApi12CorsPreflight` |
| API-13 | `testApi13SessionCookieAttributes` |
| API-14 | `testApi14Search` |
| API-15 | `testApi15DomainsRequireAuthentication` |
| API-16 | `testApi16CartRequiresAuthentication` |
| API-17 | `testApi17HostileInputTypes` |
| API-18 | `testApi18MassAssignment` |
| API-19 | `testApi19RateLimitAcrossSessions` |
| API-20 | `testApi20ConcurrentOrders` |

---

## 8. Matrice de traçabilité exigences → tests

| Exigence / source | Tests principaux |
|---|---|
| Catalogue et tarifs HT — CDC 4.1 | CAT-01 à CAT-12 |
| Bases de données vendues par service souscrit, deux déclinaisons MySQL/PostgreSQL — CDC 2/3.1/4.1/4.3/5 | SGBD-01 à SGBD-05 (complété par ORD-07 et la suite `tests/provisioning`) |
| Compte et espace d'hébergement avec login / mot de passe fourni au client, accès SFTP — CDC 3.1/3.3/4.3 | HOST-01 (complété par `tests.provisioning.test_hosting_credentials` et `HostingCredentialsTest`) |
| Espace de sauvegarde par client (réservation au provisioning, accès en lecture, `rsync` quotidien, rétention 6 mois) — CDC 3.1/4.2/4.3/4.7 | HOST-01 (canari étendu) complété par `tests.provisioning.test_hosting_credentials`, `tests.provisioning.test_client_backups` et `HostingCredentialsTest` |
| Panier et inscription — CDC 4.2 | AUTH-19, CART-01 à CART-14 |
| Devis et commande — CDC 4.2 | ORD-01 à ORD-26 |
| Première commande : un mois d’hébergement et de boîtes mail + réservation annuelle du/des domaines — CDC 4.2 | ORD-26 (complété par ORD-03, ORD-05, ORD-08 et ORD-22) |
| Paiement simulé — CDC 3.2 | ORD-01, ORD-02, ORD-19 |
| Provisionnement automatique — CDC 4.3 | ORD-05 à ORD-10 |
| Factures PDF — CDC 4.4 | FACT-01 à FACT-12 |
| Relances et suspension — CDC 4.4 | FACT-14 |
| Comptabilité et CA — CDC 4.5 | ADMIN-03 à ADMIN-06 |
| Espace administrateur — CDC 4.6 | ADMIN-01 à ADMIN-16 |
| MVC sans framework — CDC 5 | DEP-01 à DEP-10, REG-05 |
| HTTPS — CDC 5 | DEP-07 |
| API REST — DOC.md | Suite automatique `back/tests/ApiContractTest.php` |
| Sécurité — SECURITE_CYBERSECURITE.md | AUTH-06/AUTH-13/AUTH-14/AUTH-16, `ApiContractTest`, DOM-05, FACT-12 |
| Espace client — CDC 4.2 | CLI-01 à CLI-16 |
| Messagerie, quotas de boîtes et taille des messages — CDC 4.2/4.7 | MAIL-01 à MAIL-09 |
| Sauvegarde, rétention et restauration — CDC 3.1/4.7/5 | BACKUP-01 à BACKUP-03 |
| Accessibilité et responsive — DA | WEB-10 à WEB-14, NF-04 à NF-06 |

---

## 9. Écarts et risques identifiés lors de la revue statique

Ces points sont des **alertes de recette**, pas des résultats de tests manuels. Ils doivent être confirmés pendant l’exécution.

| Risque / écart potentiel | Tests concernés |
|---|---|
| Les pages publiques dépendent exclusivement de l’API ; une panne doit produire une erreur explicite sans valeur de repli. | CAT-10, DOM-09, WEB-13 |
| Les consommations absentes des ressources doivent rester inconnues et ne jamais être estimées en pourcentage. | CLI-02, CLI-13 |
| Les caractéristiques serveur nulles doivent être affichées comme non renseignées, sans revenir aux anciennes valeurs statiques. | CAT-11 |
| Le total de commande ne semble pas multiplier le prix unitaire par la quantité. | ORD-04 |
| La réponse de création peut contenir des statuts et chemins PDF périmés. | ORD-02, FACT-18 |
| La numérotation des factures semble calculée par client alors que l’unicité est globale en base. | FACT-02 |
| Le provisionnement de domaine ne semble pas créer d’enregistrement dans la table `domaines`. | DOM-10, ORD-08 |
| L’inscription, le devis, l’administration, les relances et le CA ne sont pas présents dans le code actuel. | AUTH-19, ORD-23, ADMIN-01 à ADMIN-16, FACT-13/FACT-14 |
| La configuration CORS n’autorise pas explicitement `X-CSRF-Token`. | `testApi12CorsPreflight` |
| Le contrat documente des cookies `HttpOnly`/`SameSite` et des routes authentifiées dont la configuration effective doit être vérifiée. | `testApi13SessionCookieAttributes`, `testApi15DomainsRequireAuthentication`, `testApi16CartRequiresAuthentication` |
| Le chargement TCPDF via `vendor/autoload.php` doit être vérifié : le générateur peut ne pas retourner la classe TCPDF après chargement. | DEP-05, FACT-08, FACT-10, FACT-11 |

---

## 10. Rapport de campagne

### 10.1 Renseignement de la campagne

| Champ | Valeur |
|---|---|
| Date de début | |
| Date de fin | |
| Environnement / URL | |
| Commit / version | |
| Navigateur(s) | |
| Testeur(s) | |
| Responsable qualité | |

### 10.2 Synthèse

| Indicateur | Valeur |
|---|---|
| Cas totaux | |
| Réussis | |
| Échoués | |
| Bloqués | |
| Non applicables | |
| Non livrés | |
| Anomalies critiques ouvertes | |
| Anomalies hautes ouvertes | |
| Taux de réussite des cas exécutables | |

### 10.3 Anomalies

| ID anomalie | Cas lié | Gravité | Description | Preuve / capture | Statut | Responsable |
|---|---|---|---|---|---|---|
| | | | | | | |

### 10.4 Décision de recette

- [ ] Acceptée
- [ ] Acceptée avec réserves
- [ ] Refusée

**Justification :**

---

**Fin du plan de tests manuels — DataMining, version 1.1.**

## Suite dédiée — provisionnement réel

La campagne détaillée de vérification des ressources système créées après commande est définie dans [`PLAN_RECETTE_PROVISIONNEMENT_REEL.md`](./PLAN_RECETTE_PROVISIONNEMENT_REEL.md), avec sa fiche de suivi [`SUIVI_PROVISIONNEMENT_REEL.csv`](./SUIVI_PROVISIONNEMENT_REEL.csv). Ces cas exigent une VM de recette isolée et des preuves système; une ligne en base ou un test simulé ne suffit pas.

La décision du professeur concernant le rendu des vues en MVC traditionnel et sa recette Apache sont consignées dans [`RECETTE_MVC_TEMPLATES_SERVEUR.md`](./RECETTE_MVC_TEMPLATES_SERVEUR.md).
