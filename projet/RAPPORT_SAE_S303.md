# Rapport de projet — Société DataMining

**SAÉ S3.03 · Développement d'une application Web et de son infrastructure de laboratoire**
**BUT Informatique · Semestre 3**
**Étudiant :** Johan Polsinelli · **Groupe :** 3
**Encadrant :** Erol Acundeger
**Cadre :** réalisation individuelle · **Édition :** décembre 2026

## Remerciements

Je remercie **Erol Acundeger**, notre encadrant, pour son accompagnement et ses retours au cours de ce projet. Je remercie également les enseignants du BUT Informatique et les personnes qui ont contribué aux échanges et retours utiles à la réalisation de la SAÉ.

## Glossaire

Les définitions ci-dessous précisent le sens des termes techniques dans le contexte de ce rapport. Elles ne prétendent pas remplacer les normes, spécifications ou textes juridiques cités.

- **AIPD (analyse d’impact relative à la protection des données)** : étude à réaliser lorsque le traitement est susceptible d’engendrer un risque élevé pour les droits et libertés; la décision de nécessité relève du responsable du traitement.
- **API (Application Programming Interface)** : interface qui permet à un logiciel d’échanger des données et des opérations avec un autre. Dans ce projet, elle renvoie principalement du JSON.
- **API REST** : API HTTP organisée autour de ressources et de méthodes HTTP. « REST » décrit un style d’architecture; utiliser HTTP ne suffit pas à démontrer une conformité complète à toutes ses contraintes.
- **Apache HTTP Server** : serveur Web utilisé dans le laboratoire pour servir les pages, les ressources et transférer les requêtes vers PHP.
- **Authentification** : vérification de l’identité déclarée d’un utilisateur, par exemple lors de la connexion.
- **Autorisation** : contrôle de ce qu’un utilisateur authentifié a le droit de consulter ou modifier; elle doit être vérifiée pour chaque ressource, pas seulement à l’écran.
- **Avoir** : document qui constate une correction/créance liée à une facture; la table `avoirs` conserve son numéro, son montant, son motif et sa facture associée.
- **Base de données relationnelle** : système organisé en tables et relations, interrogé ici via MariaDB/MySQL et PDO.
- **Backend / back-end** : partie serveur de l’application qui applique les règles métier, traite les requêtes et échange avec la base.
- **Backup / sauvegarde** : copie destinée à la récupération après perte ou altération; la présence d’un fichier de sauvegarde n’est pas une preuve de restauration réussie.
- **BIND9** : serveur DNS utilisé ou prévu dans l’environnement de laboratoire; une zone locale ou un test avec `/etc/hosts` ne prouve pas la résolution DNS publique.
- **CSRF (Cross-Site Request Forgery)** : attaque qui tente de faire exécuter une action avec la session d’un utilisateur à son insu; le projet utilise des jetons CSRF sur des mutations.
- **CRUD** : Create, Read, Update, Delete — création, lecture, modification et suppression d’objets. Les routes concrètes du projet ne proposent pas nécessairement chacune de ces opérations pour chaque ressource.
- **CORS (Cross-Origin Resource Sharing)** : mécanisme navigateur qui encadre les requêtes entre origines différentes; ce n’est pas un contrôle d’authentification.
- **Donnée personnelle** : information se rapportant à une personne physique identifiée ou identifiable au sens du RGPD; un e-mail ou une facture rattachée à un client peut en être une.
- **DDL (Data Definition Language)** : instructions SQL de définition de schéma, par exemple `CREATE TABLE` et contraintes dans `database.sql`.
- **Domaine / DNS** : nom de domaine lisible humainement et système de résolution de noms. L’enregistrement local en base ne réserve pas le nom auprès d’un registre.
- **E2E (End-to-End, test de bout en bout)** : test d’un parcours complet à travers plusieurs composants, par exemple navigateur, API et base.
- **Endpoint / route** : chemin HTTP associé à une méthode et à une fonction serveur, par exemple `GET /api/offers`.
- **Fixture** : donnée préparée pour un test, généralement synthétique, isolée et nettoyée après exécution.
- **FK (Foreign Key, clé étrangère)** : contrainte SQL qui impose une relation entre une colonne et une clé d’une autre table; une convention de nommage ne remplace pas une FK.
- **Frontend / front-end** : interface exécutée dans le navigateur, composée ici principalement de HTML, CSS et JavaScript.
- **Hash de mot de passe** : empreinte produite par une fonction adaptée et stockée à la place du mot de passe en clair; elle doit rester protégée comme donnée de compte.
- **Headscale** : implémentation auto-hébergée du plan de contrôle Tailscale utilisée dans les essais documentés; ce n’est pas un serveur applicatif DataMining.
- **Host-only** : réseau VirtualBox privé entre l’hôte et les VM associées; il n’est pas automatiquement routé vers Internet.
- **HTTP / HTTPS** : protocoles de transfert Web; HTTPS ajoute TLS, mais un serveur qui répond en HTTPS n’a pas nécessairement un certificat approuvé par le client.
- **IDOR (Insecure Direct Object Reference)** : défaut d’autorisation où un utilisateur peut consulter/modifier un objet d’un autre compte en changeant son identifiant.
- **InnoDB** : moteur transactionnel de tables MySQL/MariaDB utilisé dans le DDL pour les relations et transactions.
- **JSON** : format textuel structuré d’échange de données; les routes API du projet l’utilisent pour plusieurs réponses et requêtes.
- **MariaDB** : système de gestion de base relationnelle utilisé par défaut pour l’application. Ce n’est plus le seul moteur possible : voir **pseudo-ORM** et **dialecte SQL**.
- **Migration** : changement versionné du schéma ou de données appliqué à une base existante pour faire évoluer sa structure ; certaines migrations existent en deux variantes (`.sql` pour MySQL, `.pgsql.sql` pour PostgreSQL).
- **Mock (simulation de dépendance)** : réponse ou composant simulé pour isoler un test; un test mocké ne prouve pas le fonctionnement réel de l’API, de la base ou du service tiers.
- **MVC (Model–View–Controller)** : organisation séparant l’accès/modèle de données, le rendu visuel et le traitement des requêtes; le projet met en œuvre une variante PHP maison.
- **NAT (Network Address Translation)** : mode réseau qui permet notamment à la VM d’utiliser la connectivité de l’hôte; il ne crée pas à lui seul un accès entrant public.
- **PDO (PHP Data Objects)** : interface PHP d’accès aux bases de données, utilisée par les modèles ; le pilote (`mysql:` ou `pgsql:`) est choisi par `DB_DRIVER`.
- **PDF** : format de document portable; le service `FacturePdf` génère les factures avec TCPDF ou un fallback minimal.
- **Playwright** : outil d’automatisation des navigateurs; les tests Python concernés simulent des actions réelles de navigateur, tandis que d’autres tests Python peuvent être unitaires ou système.
- **Preseed** : mécanisme Debian qui fournit à l’installateur des réponses préconfigurées; dans ce projet, les fichiers distinguent serveur et poste client.
- **Provisionnement** : création/configuration des ressources qui réalisent un service commandé; ici certaines opérations sont simulées ou enregistrées uniquement en base.
- **Rate limit (limitation de débit/tentatives)** : restriction du nombre de requêtes ou tentatives par période, par exemple les essais de connexion.
- **RGPD** : règlement (UE) 2016/679 relatif à la protection des personnes physiques à l’égard du traitement des données personnelles; le rapport décrit des écarts et ne déclare pas le projet conforme.
- **RPO / RTO** : objectifs de reprise après incident; RPO décrit la perte maximale de données acceptable, RTO le délai cible de remise en service.
- **SaaS** : logiciel fourni en tant que service hébergé; la démonstration DataMining n’est pas à ce stade un SaaS de production.
- **Sauvegarde incrémentale** : copie qui réutilise les fichiers inchangés d’un état précédent; le module utilise `rsync` avec `--link-dest` pour les snapshots.
- **SGBD** : système de gestion de base de données. L’application prend en charge deux moteurs : MariaDB/MySQL (défaut) et PostgreSQL.
- **Pseudo-ORM** : couche d’accès aux données qui fabrique le SQL à partir d’appels de méthodes (construction de requêtes, liaison des paramètres, vocabulaire du moteur) sans offrir le mapping objet complet d’un ORM. Le projet en fournit un, écrit en PHP, dans `back/app/Core/` ; il n’est pas un framework applicatif.
- **Dialecte SQL** : ensemble des différences de syntaxe entre deux moteurs (échappement des identifiants, pagination, expressions de date, `INSERT … RETURNING`). La classe `Core/Dialect` les isole ; le reste du code applicatif ne les connaît pas.
- **SMTP / IMAP** : protocoles courants d’envoi / de consultation de courrier; le dépôt contient des essais et configurations, mais les notifications enregistrées ne prouvent pas un e-mail envoyé.
- **SQL** : langage de définition et d’interrogation des bases relationnelles; les contrôles de conformité SQL ajoutés sont des requêtes de validation en lecture seule.
- **SSH / SFTP** : protocole d’administration distante chiffrée / transfert de fichiers au-dessus de SSH.
- **TCPDF** : bibliothèque PHP de génération de fichiers PDF utilisée si elle est installée; le code prévoit un fallback minimal si elle manque.
- **Tailscale** : réseau privé maillé construit autour de WireGuard, utilisé pour les essais d’accès entre machines du laboratoire.
- **TLS (Transport Layer Security)** : protocole qui protège les échanges et authentifie le serveur si le certificat est validé; les résultats stricts diffèrent selon le client et son magasin de confiance.
- **Transaction SQL** : groupe d’écritures validées ou annulées comme un ensemble selon les propriétés transactionnelles; le parcours de commande utilise une transaction pour ses écritures métier.
- **VirtualBox** : hyperviseur de bureau utilisé pour les VM Debian présentées; le backend QEMU présent dans le dépôt n’a pas été utilisé pour ces VM.
- **VM (machine virtuelle)** : environnement informatique invité simulé par un hyperviseur, utilisé ici pour le serveur et le poste client.
- **XSS (Cross-Site Scripting)** : injection de contenu exécutable dans une page Web; les tests doivent distinguer encodage HTML et validation SQL.

## Résumé exécutif

Ce rapport présente la conception, le développement et la validation du projet DataMining : une application de démonstration pour une société fictive d'hébergement, accompagnée d'un environnement de laboratoire constitué de VM Debian. Le périmètre étudié couvre le site public, l'API PHP, le parcours client et administrateur, la persistance MariaDB, ainsi que les essais d'intégration Apache, réseau Tailscale/Headscale, TLS, messagerie et sauvegarde consignés dans le dépôt.

L'application suit une architecture MVC écrite en PHP sans framework applicatif. Les pages publiques sont rendues par des templates PHP; JavaScript natif apporte les interactions et appelle une API JSON. L’accès aux données passe par un **pseudo-ORM maison** (`Core/Dialect`, `Core/QueryBuilder`, `Core/Database`, `Core/Model`) qui prend en charge **deux SGBD** : MariaDB/MySQL par défaut, PostgreSQL par configuration (`DB_DRIVER=pgsql`), avec deux schémas équivalents versionnés et un provisionnement physique des bases clientes sur les deux moteurs. Le parcours panier–devis–commande–facture est livré au niveau applicatif, avec paiement simulé. Le provisionnement système complet décrit comme cible (création effective d'espaces web, domaines DNS publics, boîtes mail et ressources hébergées) n'est pas à confondre avec l'enregistrement d'un service en base : les opérations sont limitées, simulées ou hors du périmètre de l'environnement.

Les preuves disponibles sont de nature différente : résultats de suites unitaires et de tests navigateur rapportés dans une matrice, captures de parcours, résultats fournis par l'utilisateur et une exécution terminal sur `sae-server`. Lors de cette exécution, 47 tests de provisioning passent, le ping Tailscale vers `100.64.0.3` réussit, Apache valide sa configuration et écoute sur les ports 80 et 443. Les requêtes HTTP `GET /` et `GET /api/offers` répondent toutes deux `200 OK`. La requête HTTPS stricte vers `datamining.sae.fr` répond également `200 OK` et la validation TLS réussit depuis `vbox` comme depuis `sae-server`. Le détail du diagnostic et de la correction est présenté à la section 4.14.6.

Le rapport distingue intention pédagogique, code livré, résultat observé et limite. Les horodatages des VM sont rapportés tels qu’affichés dans les transcriptions (25 décembre 2026); `vbox` et `sae-server` indiquaient une synchronisation NTP active lors des contrôles finaux.

**Mots-clés :** MVC, PHP, API REST, pseudo-ORM, MariaDB/MySQL, PostgreSQL, Apache, VirtualBox, Tailscale, TLS, tests, preuve d'intégration.

## Repères de lecture et terminologie

- **Cible** : comportement attendu par le sujet ou décrit dans l'architecture prévue.
- **Livré** : fonction présente dans le code du dépôt analysé; cela ne prouve pas à lui seul son déploiement ou son exécution.
- **Rapporté** : résultat consigné dans la matrice, un compte-rendu ou un transcript fourni; il n'a pas nécessairement été rejoué pour ce rapport.
- **Observé dans la dernière exécution serveur** : résultat visible dans les captures terminal fournies pour ce rapport.
- **Simulation** : réponse mockée, paiement fictif, données de démonstration ou appel isolé qui n'entraîne pas une action réelle auprès d'un prestataire externe.
- **VM serveur actuelle du transcript** : `sae-server`, adresse Tailscale `100.64.0.4`, `enp0s8=192.168.56.10/24`.
- **VM cliente rapportée** : `sae-client`, adresse Tailscale `100.64.0.3` dans les essais associés. Son interface physique actuelle n'est pas décrite par la dernière capture serveur.

## 1. Introduction

### 1.1 Contexte du projet

La SAÉ met en scène DataMining, une société fictive qui propose des services d'hébergement Web, de bases de données, de serveurs dédiés, de noms de domaine et de messagerie. Le projet consiste à concevoir une application qui matérialise les échanges entre un visiteur, un client et un administrateur, puis à relier cette application à un environnement technique de démonstration. Le « Data Mining » décrit le nom et l'univers de l'entreprise fictive : l'application réalisée porte principalement sur la gestion d'offres d'hébergement, et non sur l'analyse de données.

Le travail associe deux dimensions complémentaires : le produit logiciel (interface, API, règles métier et base relationnelle) et son environnement de laboratoire (machines virtuelles, serveur Web, réseau privé et services de test). La SAÉ peut être réalisée individuellement ou en groupe; j’ai réalisé ce projet seul.

### 1.2 Objectifs pédagogiques

La question directrice est : **comment concevoir et valider une application Web de gestion de services en PHP/MVC, sans framework applicatif, tout en démontrant clairement les limites entre l'application, l'infrastructure de laboratoire et les services réellement opérationnels ?**

Les objectifs pédagogiques sont de :

1. analyser un besoin et le traduire en exigences fonctionnelles, règles métier et critères d'acceptation;
2. concevoir une application Web structurée en MVC maison, avec des pages rendues côté serveur, une API JSON et une base relationnelle;
3. implémenter et relier les parcours de consultation du catalogue, d'authentification, de panier, de commande et de facturation;
4. préparer un environnement client/serveur sous Linux et comprendre les rôles d'Apache, de MariaDB, des réseaux VirtualBox et de l'accès privé Tailscale/Headscale;
5. pratiquer une démarche de validation : tests, captures, commandes de diagnostic, gestion des incidents et traçabilité des résultats;
6. appliquer des principes de sécurité et distinguer ce qui est livré, simulé, rapporté ou encore à vérifier;
7. communiquer une réalisation technique dans un rapport structuré, avec des choix argumentés, des preuves et des perspectives réalistes.

Ces objectifs portent à la fois sur les compétences techniques (développement, données, système, réseau et sécurité) et sur la démarche professionnelle (documentation, tests reproductibles, gestion des risques et présentation fidèle des résultats). Leur niveau d'atteinte est évalué dans les chapitres 4 et 5; la présence d'un objectif dans cette liste ne constitue pas à elle seule une preuve qu'il est entièrement atteint.

### 1.3 Périmètre fonctionnel

**Fonctions incluses dans le projet :**

- site public et présentation des offres et services;
- comptes, authentification et espace client;
- consultation du catalogue, panier, devis/commande et facturation PDF;
- fonctions d'administration, suivi et notifications internes;
- API PHP, modèle de données MariaDB/MySQL, migrations et tests;
- environnement de démonstration à deux VM, serveur Apache/PHP, accès privé, contrôles TLS, essais de messagerie et documentation de sauvegarde;
- recette d'accès bureau distant Guacamole comme outil de laboratoire distinct de l'application DataMining.

**Limites et exclusions explicites :** le paiement bancaire est simulé; l'enregistrement applicatif d'un service ne prouve pas la création effective d'un compte Linux, d'un hébergement public, d'une zone DNS ou d'une boîte mail; les notifications internes ne sont pas des courriels envoyés; la résolution par `/etc/hosts` n'est pas du DNS public; la confiance TLS doit être jugée selon le contrôle strict et le magasin client considéré. La démonstration n'est donc pas présentée comme une plateforme commerciale de production.

Le périmètre de preuve est lui aussi borné : je n’ai pas tenu de fiche de suivi au fur et à mesure des tests. Les erreurs et corrections n’ont donc pas toutes été consignées au moment où elles se sont produites; il n’est pas possible d’attribuer rétrospectivement une date fiable à chaque anomalie, tentative ou correction. Les dates ne sont indiquées que lorsqu’elles sont présentes dans une capture, une transcription ou un document conservé. Les résultats historiques sont rapportés avec leur environnement lorsqu’il est connu, sans être assimilés à une exécution générale de la suite sur le commit de remise. Le commit réellement déployé n'est pas déduit du HEAD Git lorsqu'il n'est pas consigné.

### 1.4 Démarche

Le rapport synthétise l'inspection du dépôt, les documents d'architecture et de conformité, les matrices d'exécution et de traçabilité, les captures d'interface, les rapports VM/TLS et les transcriptions terminal communiquées. Pour chaque conclusion, le niveau de preuve est indiqué. Les commandes sensibles sont décrites comme procédures et les captures sont référencées sans produire de sorties simulées.

## 2. Cahier des charges

Le cahier des charges traduit le besoin pédagogique en contraintes, fonctions attendues, critères d’acceptation et limites. Le sujet décrit une société fictive de Data Mining dont le produit porte principalement sur les services d’hébergement; les traitements de data mining ne constituent pas le cœur de l’application.

### 2.1 Contraintes techniques

1. **PHP et MVC** : le sujet impose PHP et interdit les frameworks applicatifs. Les vues doivent être considérées selon l'interprétation pédagogique retenue dans les audits; le dépôt courant rend les pages au moyen de templates PHP côté serveur, tandis que JavaScript natif traite les interactions/API.
2. **SGBD** : le sujet laisse le choix entre MySQL et PostgreSQL. Le projet l’a traité comme un choix de **configuration** : PDO avec pilote MySQL/MariaDB par défaut ou PostgreSQL (`DB_DRIVER=pgsql`), deux DDL équivalents, un pseudo-ORM qui isole les différences de syntaxe et des tests qui vérifient le SQL produit pour les deux moteurs (§4.6.1 et §4.6.2). Ce qui reste non prouvé est explicite : aucune recette complète n’a été menée sur une instance PostgreSQL réelle.
3. **Infrastructure** : environnement prévu autour de Debian, Apache, base SQL et deux VM; les captures actuelles et anciennes montrent des plans réseau différents. La recette doit enregistrer les IP observées et le rôle de chaque VM.
4. **Sécurité** : protéger comptes, sessions, opérations admin et secrets. Un `curl -k` est un contournement de diagnostic, jamais un test strict de confiance.
5. **Facturation** : séparer prix HT, TVA et TTC, éviter les montants flottants et vérifier le PDF généré.
6. **Réseau** : Tailscale relie les machines de laboratoire dans les essais rapportés; une adresse privée/Tailnet ne constitue pas du DNS ou un service public.
7. **Exploitabilité** : toute modification privilégiée doit avoir préconditions, validation, retour arrière et preuve; le générateur courant fait des contrôles en lecture seule.

Ces contraintes proviennent du sujet, des audits et des choix techniques effectivement examinés. Une technologie citée comme alternative par le sujet n’est pas automatiquement supportée par le code : ici, les deux moteurs SQL sont supportés **au niveau du code, du schéma et des tests**, mais la preuve d’exécution reste asymétrique (MySQL exécuté à plusieurs reprises, PostgreSQL vérifié statiquement et par tests de génération SQL, plus un script de recette système à jouer sur le labo).

### 2.2 Fonctionnalités requises

Le cahier des charges définit les fonctions que la plateforme doit rendre à ses acteurs. Le tableau distingue l’attendu fonctionnel de son état dans le projet; la colonne de vérification renvoie aux preuves détaillées dans les chapitres 4 et 5. L’état « présent » décrit le code ou une recette circonscrite, non une disponibilité commerciale.

| Réf. | Fonction requise | Comportement attendu / critère d’acceptation | État ou preuve dans le projet |
|---|---|---|---|
| F01 | Vitrine et catalogue | Parcourir les pages de présentation et consulter les offres, caractéristiques, périodes et tarifs | Pages et catalogue présents; HTTP et tests de routes rapportés sur les chemins testés |
| F02 | Compte client | S’inscrire, se connecter, terminer une session et accéder à un espace personnel protégé | Contrôleurs/session présents; cas AUTH consignés; à associer au commit et à la base testés |
| F03 | Panier et devis | Ajouter/retirer une offre et obtenir un récapitulatif calculé côté serveur | Fonctionnalité présente; correctif du contrat d’ajout panier et cas REG-01 sont rapportés |
| F04 | Commande et paiement | Transformer un devis en commande et afficher un résultat cohérent; la cible du dépôt simule le règlement | Parcours applicatif présent; paiement bancaire réel absent, simulation annoncée |
| F05 | Facturation | Émettre une facture PDF, afficher HT, TVA et TTC, retrouver l’historique et appliquer les règles de relance prévues | Génération PDF et données présentes; avertissements TCPDF et relances automatiques non démontrées |
| F06 | Services du client | Consulter les services associés au compte et leur état | Données et vues présentes; un service enregistré ne prouve pas sa création système |
| F07 | Administration | Consulter et administrer clients, offres, factures et opérations permises; tracer les actions sensibles | Interface/API et audit présents; plusieurs validations d’interface utilisent des mocks, à distinguer des mutations DB réelles |
| F08 | Provisionnement | Après une commande admissible, préparer les ressources prévues et rendre l’état observable | Enregistrement applicatif présent; création complète des comptes Linux, vhosts, DNS, boîtes et sauvegardes non démontrée |
| F09 | Services d’infrastructure | Fournir dans le laboratoire HTTP(S), accès aux données et services DNS/mail correspondant au scénario | Debian/Apache/MariaDB et accès privé documentés; Bind, TLS strict, mail externe et DNS public restent à qualifier séparément |
| F10 | Sauvegarde et reprise | Sauvegarder les données et fichiers selon la fréquence et la rétention cible, puis permettre une restauration contrôlée | Restauration mesurée le 26/12/2026 sur un instantané réel (13 tables, sentinelle intacte, copie identique — §4.15.8) ; rétention éprouvée en simulation (181/179 jours) et cron seulement indicé ; restitution self-service absente |

Les caractéristiques tarifaires et règles détaillées figurent à la section 2.7. Les tests de réception doivent associer chaque fonction à un compte, des données, une version et une preuve; un écran ne suffit pas à établir un traitement serveur ou une opération externe.

### 2.3 Acteurs et principaux cas d'utilisation

| Acteur | Cas d'utilisation | Résultat fonctionnel attendu |
|---|---|---|
| Visiteur | Parcourir la vitrine, rechercher une page, consulter les offres | Contenu accessible, navigation cohérente, prix/description visibles |
| Client | S'inscrire/se connecter, préparer panier et devis, commander | Session contrôlée et état de commande consultable |
| Client | Voir ses services, factures, PDF et notifications | Données rattachées au compte et protégées par autorisation |
| Administrateur | Suivre clients/services/factures, gérer catalogue et opérations prévues | Actions autorisées, journalisées et validées côté serveur |
| Administrateur système | Installer et vérifier les VM, Apache, accès réseau et sauvegardes | Déploiement de laboratoire documenté et tests reproductibles |

### 2.4 Périmètre et exclusions

**Inclus dans le périmètre pédagogique :**

- vitrine, catalogue, pages de services, documentation et contact;
- authentification et espace client;
- panier, devis, commande, facture et vues de services;
- console d'administration et fonctions de suivi;
- modèle de données, API JSON et tests;
- configuration d'un environnement Debian/VirtualBox, serveur Apache/PHP, base et accès entre VM;
- sécurisation et documentation d'accès de laboratoire, certificat TLS interne, scripts de sauvegarde et scénarios d'acceptation.

**Hors périmètre ou non démontré comme service réel :**

- passerelle de paiement bancaire réelle;
- enregistrement d'un domaine auprès d'un registrar public;
- publication/modification du DNS d'un domaine tiers;
- fourniture commerciale d'hébergement à des clients externes;
- livraison de mail vers Internet garantie;
- démonstration d'un historique de rétention de six mois écoulés;
- création, par le seul clic de commande, de toutes les ressources Linux/DNS/mail décrites dans la cible.

### 2.5 Exigences non fonctionnelles et acceptation

Les exigences transversales sont lisibilité et accessibilité du parcours, sécurité d'accès, validation des données, stabilité des routes, maintien des services, tests reproductibles, conservation d'une trace de version/environnement, et clarté entre simulation et intégration. Les preuves d'acceptation doivent préciser commande/scénario, version ou commit déployé, OS/VM, date et horloge, données utilisées, résultat attendu, résultat constaté et code retour. Une capture d'écran seule démontre ce qui est visible, pas les traitements invisibles ni un service distant.

### 2.6 Livrables et traçabilité

Le rapport, le code, le schéma SQL/migrations, les scripts VM, les diagrammes, les cas de tests et les preuves constituent les livrables de projet. Le cahier des charges source donne une échéance du 25 janvier 2027; elle est rapportée comme une donnée du document du dépôt, pas comme une date confirmée par une consigne distincte. Les liens exigences→code→tests→preuve sont détaillés dans `MATRICE_TRACABILITE_CAHIER_DES_CHARGES.csv`; le statut « Réussi » de la matrice d'exécution est un résultat consigné, pas une garantie de rejeu sur le commit actuel.

### 2.7 Catalogue cible et règles métier principales

Les références et montants ci-dessous reprennent le catalogue décrit par le cahier des charges présent dans le dépôt. Ils sont des **exigences de cadrage** ; la colonne de droite du tableau de livraison (§4.5 et `back/config/database.sql`) indique, elle, ce qui est réellement dans le seed.

| Référence | Service cible | Caractéristiques du sujet | Tarif cible |
|---|---|---|---:|
| HW-S | Espace Web | 10 Mo, 3 boîtes, 1 domaine | 5 €/mois |
| HW-L | Espace Web | 50 Mo, 10 boîtes, 1 domaine | 10 €/mois |
| HW-X | Espace Web | 100 Mo, 30 boîtes, 1 domaine | 20 €/mois |
| HW-XL | Espace Web | 500 Mo, 100 boîtes, 1 domaine | 50 €/mois |
| HW-XXL | Espace Web | 1 000 Mo, 200 boîtes, 1 domaine | 100 €/mois |
| SGBD-MSQL / SGBD-PGSQL | Base MySQL / PostgreSQL | Instance correspondant au moteur choisi | 10 €/mois |
| SD-S | Serveur dédié | 2 cœurs / 8 Go RAM | 200 €/mois |
| SD-L | Serveur dédié | 4 cœurs / 32 Go RAM | 300 €/mois |
| SD-X | Serveur dédié | 8 cœurs / 64 Go RAM | 400 €/mois |
| DD | Domaine | .fr, .com ou .eu | 10 €/an |
| Mailing | Campagne | Facturation par paquet de 1 000 messages | Tarif à définir selon le sujet/catalogue |

**Catalogue livré depuis le 26/12/2026.** Le seed contient les onze références du sujet — `hw-s`, `hw-l`, `hw-x`, `hw-xl`, `hw-xxl` (10/50/100/500/1000 Mo, 3/10/30/100/200 boîtes, 5/10/20/50/100 € HT), `sgbd-msql` et `sgbd-pgsql` (10 €/mois), `sd-s`/`sd-l`/`sd-x` (200/300/400 €), `domaine` (10 €/an) — plus le mailing par lot de 1000 (`mail-lot`, 5 €). Les identifiants historiques `m` et `xxl` ont été remplacés par `hw-x` et `hw-xxl`, avec reprise des services, lignes de commande et lignes de facture par la migration `2026-12-26-hw-offers`. Deux réserves subsistent : le « 1 domaine inclus » n’est pas représenté par une colonne de quota (le domaine reste une offre séparée à 10 €/an) et le prix du lot de 1000 mails n’est pas chiffré par le sujet.

Les règles associées au sujet précisent : tarifs affichés hors taxe; TVA de 20 % à présenter sur la facture globale; première commande avec facturation de la période initiale d'hébergement et de boîtes et réservation annuelle du domaine; facture périodique mensuelle ou annuelle selon le service; relance d'un impayé au-delà d'un mois de l'émission, puis suspension au troisième rappel selon le scénario spécifié. Les quotas indiqués sont un maximum de 5 Mo par mail et 1 Go par boîte. Ces règles doivent être testées à partir d'un cas attendu et d'un résultat réel; leur présence dans le cahier des charges ne prouve pas leur application dans la base ou sur le serveur.

### 2.8 Acceptation du projet et réserves

| Domaine | Preuve minimale attendue | Réserve à documenter |
|---|---|---|
| Pages et navigation | Ouvrir les routes publiques et les routes profondes; vérifier liens, états de chargement/erreur et affichage responsive | Capture seule ne prouve pas le contrat API |
| API et données | Résultat HTTP/JSON, code retour, jeu de données et version de base | Tests mockés séparés des appels réels |
| Commande et facture | Même identifiant de commande entre panier, confirmation, base et PDF; calculs HT/TVA/TTC | Paiement simulé; avertissements TCPDF consignés |
| Authentification | Sessions/roles et accès refusé pour utilisateur non autorisé | Ne jamais publier identifiants ou cookies |
| Infrastructure | Interfaces/routes, ping, service actif, ports écoute, HTTP(S), VHosts | État réseau varie selon VM et date |
| Provisionnement, mail, backup | Effet externe vérifié sur environnement jetable, logs expurgés et restauration | Un état base ou un conteneur seul ne prouve pas production |
| TLS | Certificat/SAN/chaîne, `curl` strict sans `-k`, magasin de confiance explicitement identifié | Strict réussi depuis `vbox`; code 60 depuis `sae-server` : magasins de confiance différents |

Le document de cahier des charges source comporte ses propres ressources, échéances, hypothèses et exigences de validation. La matrice de traçabilité et le rapport de conformité du dépôt donnent le lien vers l'état de code. Le rapport ci-présent expose aussi les écarts afin que les résultats de laboratoire ne soient pas présentés comme une plateforme commerciale complète.

### 2.9 Stack technique retenue pour le projet

Cette section décrit la stack **effectivement observée dans le dépôt et les preuves de laboratoire**, et non une architecture idéale supposée. Les outils sont présentés par couche, avec leur rôle, leur état et leurs limites. « Livré » signifie présent dans le code ou la configuration versionnée; « validé » signifie qu'une preuve d'exécution est rapportée; ces deux statuts ne garantissent pas une disponibilité de production.

#### 2.9.1 Application Web

| Couche | Stack du projet | Utilisation concrète | État et limites |
|---|---|---|---|
| Interface | HTML, CSS et JavaScript natif | Pages de vitrine, catalogue, espace client et console d'administration; appels aux routes API | Interface et code présents. Le comportement dépend aussi des réponses du backend; distinguer les essais mockés des appels réels. |
| Serveur applicatif | PHP, structure MVC maison | Point d'entrée et routage, contrôleurs, modèles, services et templates PHP | Conforme à la contrainte pédagogique sans framework applicatif. Les responsabilités maison demandent discipline de séparation et tests. |
| API | Routes JSON servies par PHP | Échanges entre interface et contrôleurs pour les opérations et données | Routes et tests présents; un test avec simulation/mock ne valide pas à lui seul la base ni une intégration externe. |
| Accès aux données | PDO, MariaDB/MySQL par défaut, PostgreSQL en option (`DB_DRIVER`) | Requêtes préparées et accès aux tables métier via un pseudo-ORM maison (`Core/Dialect`, `Core/QueryBuilder`, `Core/Database`, `Core/Model`, §4.6.1) | Le moteur se choisit par configuration : DSN, port par défaut (3306/5432) et syntaxe SQL suivent le dialecte. Deux schémas équivalents sont versionnés. La compatibilité PostgreSQL est établie au niveau du code et du schéma, pas par une recette complète sur une instance PostgreSQL (voir §4.4). |
| Modèle de données | Schéma SQL et migrations/scripts du dépôt | Comptes, catalogue, panier/commandes, factures et services applicatifs | Versionner et appliquer les changements de schéma de façon cohérente; ne pas confondre enregistrement d'un service en base et création effective de ressources système. |
| Documents | TCPDF | Production de factures PDF | Utilisé dans le parcours applicatif; avertissements rapportés à corriger/vérifier. Une facture générée ne prouve pas l'envoi ou le paiement. |
| Paiement | Simulation dans l'application | Permettre de parcourir le scénario de commande | Aucun prestataire bancaire réel ni transaction financière n'est livré. |

#### 2.9.2 Infrastructure et services de laboratoire

| Domaine | Outil/technologie | Rôle dans la stack | Statut/limite à communiquer |
|---|---|---|---|
| Système invité | Debian GNU/Linux en VM | Environnement serveur et client de démonstration | Configuration de laboratoire. La version exacte doit être relevée avec la preuve d'exécution considérée. |
| Virtualisation | Oracle VirtualBox | Hébergement des VM et réseaux NAT/host-only | Environnement de démonstration, non équivalent à une plateforme haute disponibilité. |
| Serveur Web | Apache 2.4 | VirtualHosts, HTTP/HTTPS, ressources statiques et exécution PHP | Configurations et contrôles sont documentés; le résultat dépend du profil et de l'état des VM au moment du test. |
| Réseau privé | Tailscale; contrôleur Headscale dans les essais/documentation | Connectivité privée entre machines de laboratoire | Connectivité inter-VM rapportée; cela ne publie ni DNS public, ni site accessible au grand public. |
| Base de données | MariaDB/MySQL par défaut, PostgreSQL en option | Stockage relationnel de l'application, moteur choisi par `DB_DRIVER` | Deux pilotes PDO (`mysql:`, `pgsql:`) et deux DDL versionnés ; le moteur non utilisé n’est pas pour autant une recette. Les identifiants et secrets ne doivent pas être intégrés au rapport. |
| TLS | Certificat de laboratoire et outils OpenSSL/curl | Chiffrement et diagnostic du certificat/nom/chaîne | La confiance dépend du magasin client : validation stricte réussie depuis `vbox`, échec curl 60 depuis `sae-server`. `curl -k` est uniquement un diagnostic. |
| Messagerie | Postfix et Dovecot dans les scénarios de service | Transport et accès mail étudiés dans l'infrastructure | Ne pas revendiquer une livraison Internet garantie sans test externe et preuve de réception. |
| Sauvegarde | Scripts et rsync selon les documents du dépôt | Copie de données et procédure de reprise | L'existence d'un script n'atteste pas une restauration vérifiée ni six mois de rétention effectivement écoulés. |

#### 2.9.3 Développement, vérification et exploitation

Le code applicatif s'appuie sur Git pour le versionnement, des scripts de configuration/provisionnement documentés et une suite de tests mêlant contrôles applicatifs, tests d'interface et recettes manuelles d'infrastructure. Les outils d'automatisation étudiés incluent Playwright, Selenium et Cypress; leur présence dans l'étude ne signifie pas que chacun est adopté comme dépendance d'exécution. De même, les commandes `curl`, `openssl`, `ip`, `ping` et les utilitaires Apache servent à vérifier des comportements précis, sans constituer à eux seuls une supervision continue.

Le chemin de démonstration visé est : navigateur → Apache/VirtualHost → PHP (pages et API) → pseudo-ORM → PDO/MySQL (ou PostgreSQL) → réponse à l'interface; les opérations de laboratoire (VM, Tailscale, TLS, messagerie et sauvegarde) sont des couches complémentaires, avec une preuve indépendante pour chaque service. Le provisionnement métier doit être qualifié avec soin : un enregistrement de commande ou de service dans la base peut être livré, tandis que la création automatique d'un compte Unix, d'un site public, d'un DNS réel ou d'une boîte mail peut rester simulée, partielle ou hors périmètre.

**Synthèse de choix.** Cette stack privilégie les technologies présentes et vérifiables dans le dépôt, satisfait l'exigence PHP/MVC sans framework applicatif et reste adaptée à une démonstration en VM. Ses limites principales sont l'absence de paiement réel, la portée laboratoire de l'infrastructure, la preuve PostgreSQL encore partielle (code et schéma testés, recette serveur à joindre), les résultats dépendant de la configuration réseau et les intégrations de provisionnement qui ne doivent pas être extrapolées au-delà des preuves disponibles.

#### 2.9.4 Logiciels du cahier des charges et correspondance avec la stack

Le tableau fait correspondre les logiciels et services explicitement cités par ce document aux choix/configurations du projet. Les préseeds et scripts décrivent une installation reproductible prévue; ils ne constituent pas, à eux seuls, un inventaire `dpkg` de la VM actuellement utilisée. Le statut « installé prévu » signifie donc déclaré dans la configuration d'installation, tandis que « vérifié » renvoie uniquement aux contrôles ou traces effectivement mentionnés.

| Besoin/logiciel du cahier des charges | Stack retenue / paquet ou outil déclaré | Poste/rôle | Statut dans le projet |
|---|---|---|---|
| Système serveur Linux et deux VM | Debian 12; VirtualBox; VM cliente + VM serveur | Hôte et invités | Topologie de laboratoire documentée et utilisée; VirtualBox est l'hyperviseur de la recette, pas un service d'application. |
| Site Web et serveur HTTP | Apache 2.4 + modules PHP; HTML/CSS/JavaScript natif | Serveur | Apache/PHP configurés et contrôlés par `configtest`; le dernier transcript valide la configuration et HTTP sur les chemins testés. |
| Langage serveur, MVC sans framework | PHP + MVC maison (routeur, contrôleurs, modèles, services, templates) | Serveur / dépôt | Stack implémentée; aucun framework applicatif n'est retenu. |
| SGBD MySQL ou PostgreSQL | MariaDB/MySQL par défaut, PostgreSQL via `DB_DRIVER=pgsql` ; PDO `mysql:` ou `pgsql:` | Serveur; clients `mariadb` et `psql` pour diagnostic | Les deux moteurs sont pris en charge par le pseudo-ORM (SQL généré et schémas testés, §4.6.2). MariaDB est le moteur effectivement exécuté dans les recettes rapportées ; PostgreSQL est couvert par tests statiques et par le script de recette `tests/provisioning/lab/verifier_sgbd.sh`. |
| Administration Web du SGBD | phpMyAdmin | Hébergé serveur, utilisé via navigateur client | Prévu/configuré par les scripts serveur; disponibilité effective à vérifier sur la VM et à protéger par ACL/réseau. Ce n'est pas un logiciel client local. |
| DNS (Bind) | Bind9 (`bind9`); outils `bind9-utils`/`dnsutils` | Service serveur et diagnostics client | Cité dans le cahier des charges et le preseed; ne pas conclure à une zone publique active. Le nom `datamining.sae.fr` testé via `/etc/hosts` est local, pas DNS public. |
| Mail et client mail | Postfix + Dovecot; Thunderbird; `mailutils` | Serveur / VM cliente | Paquets présents dans la définition d'installation; essais de recette de messagerie documentés. Livraison externe non garantie; notifications applicatives internes n'envoient pas de courriel. |
| Accès distant et transfert | OpenSSH (`openssh-server`/`openssh-client`), SFTP, FileZilla | Serveur / client | Inclus dans les configurations d'installation; usage SSH et tests réseau documentés. L'accès doit rester limité aux comptes autorisés. |
| Sauvegarde et rétention | rsync, dumps MariaDB et scripts de sauvegarde | Serveur / comptes de sauvegarde | Scripts/procédures documentés; la rétention cible de six mois ne représente pas six mois observés et une restauration réelle doit être prouvée séparément. |
| Navigateur Web | Firefox ESR et Brave Browser | VM cliente | Firefox ESR est prévu au preseed; Brave est ajouté dans le `late_command`. Brave est utilisé dans certaines validations. État exact des paquets à confirmer sur chaque VM. |
| Éditeur et outils de développement | VSCodium (`codium`), extension Codeium, Neovim/NVChad, Git, Kitty | VM cliente / développeur | Déclarés dans le preseed client; Codeium exige une connexion utilisateur. Outils de confort, non requis par l'architecture de production. |
| Environnement de développement / tests | Node.js/npm, PHP CLI, MariaDB/PostgreSQL clients, DNS/mail utils, `curl`, `git` | Principalement VM cliente | Paquets/outils d'atelier déclarés pour développer et tester; leur présence n'implique pas que Node.js serve l'application en production. |
| Factures PDF | TCPDF | Serveur applicatif | Bibliothèque utilisée par le code de génération; avertissements de recette consignés et à traiter. |
| Accès réseau privé inter-VM | Tailscale dans les VM; Headscale comme serveur de contrôle dans les essais | Client + serveur, contrôleur sur environnement associé | Connexion inter-VM et requêtes HTTP rapportées; ajout complémentaire au cahier des charges, non substitut à Bind/DNS ou à une publication publique. |
| HTTPS | Apache TLS et certificat de laboratoire; OpenSSL/curl pour diagnostic | Serveur / clients | HTTPS répond; le contrôle strict réussit depuis `vbox`, mais échoue depuis `sae-server` (code 60). La confiance n’est pas uniforme entre clients. |
| Quotas et provisioning de services | `quota`, scripts de provisioning et passerelles contrôlées | Serveur | Quotas documentés/configurés selon les scripts; des tests unitaires ne prouvent pas chaque effet système réel. Paiement simulé et provisioning externe partiel/hors périmètre restent à expliciter. |

**À ne pas confondre avec la stack installée :** Apache Guacamole, Playwright, Selenium et Cypress figurent dans les études, recettes ou plans de test; leur mention ne prouve pas qu'ils sont installés comme services permanents sur les VM. De même, un logiciel déclaré dans un script peut avoir échoué à l'installation (certaines étapes optionnelles du preseed sont tolérantes aux erreurs). Pour un état exact à la date de livraison, joindre une sortie datée de `dpkg-query -W` sur chaque VM et préciser le nom d'hôte, la date et le rôle; aucune liste de paquets inventée n'est substituée à cette preuve.

**Sources internes :** `cahier-des-charges/Cahier_des_charges_SAE_S3.01_DataMining.md` (services, logiciels et environnement attendus), `cahier-des-charges/scripts/preseed-server.cfg`, `cahier-des-charges/scripts/preseed.cfg` et `cahier-des-charges/docs/PRESEED_SERVER.md` (logiciels déclarés pour les VM), ainsi que `cahier-des-charges/docs/BASE_DE_DONNEES.md` (moteur réellement ciblé par le backend).

## 3. Étude de l'existant et benchmark des solutions

### 3.0 Méthode comparative et limites

L'étude compare les produits selon leur rôle, adéquation au besoin, compatibilité avec le dépôt, administration, sécurité, portabilité, coût/licence et intégration. Elle sépare trois types de résultats :

- **mesure externe publiée** : résultat repris d'un des benchmarks du dépôt, obtenu dans des conditions différentes; il est contextualisé et n'est pas attribué au serveur SAE;
- **test d'intégration local fourni** : mesure/observation vérifiée dans les sorties d'exécution ci-jointes;
- **benchmark non exécuté** : comparaison fonctionnelle de critères ou protocole futur, sans chiffres inventés.

Les scores `++ / + / 0 / –` utilisés dans les matrices ci-dessous sont des appréciations qualitatives pour le contexte du projet, non des notes de performance. `++` signifie très adapté, `+` adapté, `0` neutre ou à confirmer, `–` moins adapté dans ce contexte. Les contraintes éliminatoires du sujet priment sur le score. Les mesures publiées dans `cahier-des-charges/docs/benchmarks/BENCHMARKS.md` proviennent de sources et protocoles différents.

| Critère décisionnel | Poids pratique dans ce projet | Raison |
|---|---:|---|
| Conformité au sujet et compatibilité avec le code | Très fort | Les contraintes PHP/MVC/0 framework et l'environnement de déploiement sont prioritaires |
| Sécurité et cycle de maintenance | Très fort | Comptes, VM, certificat, réseau privé et dépendances doivent rester maintenables |
| Reproductibilité et facilité d'installation | Fort | Le projet s'appuie sur scripts, VM et preuves reproductibles |
| Coût et simplicité d'exploitation | Moyen/fort | Contexte pédagogique, petit nombre de VM et ressources limitées |
| Performance brute | Conditionnelle | À mesurer seulement si la charge et le seuil d'acceptation sont définis |

### 3.1 Système d'exploitation

**Solutions comparées :** Debian (12 dans les VM de laboratoire, 13 sur les hôtes physiques rapportés), Ubuntu Server LTS, Rocky Linux/AlmaLinux et Alpine Linux. La comparaison porte sur installation automatisée, disponibilité des paquets, documentation, compatibilité avec les scripts et maintenance; aucun benchmark de débit/CPU de ces distributions n'a été exécuté sur la même machine.

| Critère | Debian | Ubuntu Server | Rocky/AlmaLinux | Alpine |
|---|---:|---:|---:|---:|
| Parité avec VM/scripts présents | ++ | + | – | – |
| Familiarité et documentation des services | ++ | ++ | + | 0 |
| Installation préseed/autoinstall | ++ | ++ | + | 0 |
| Simplicité de maintenance pour SAE | ++ | + | + | 0 |
| Adéquation conteneur minimal | + | + | + | ++ |
| Décision pour environnement existant | **Retenue** | Alternative acceptable | Non retenue pour ce dépôt | Non retenue pour serveur VM complet |

**Analyse.** Debian est retenue pour la parité aux images/scripts des VM et la disponibilité des services. Les hôtes physiques rapportés sont Debian 13, tandis que le profil VM du dépôt vise Debian 12; les scripts ne sont pas supposés interchangeables sans test. Ubuntu LTS offre une expérience proche et un cycle d'installation automatisée équivalent, mais n'apporte pas ici d'avantage démontré. Rocky/Alma sont plausibles dans un environnement RHEL, mais demanderaient de réécrire les scripts apt/systemd/politiques. Alpine est léger, mais musl et les paquets rendent l'usage direct moins identique à l'environnement testé. Ces appréciations ne remplacent pas un test de provisionnement et de mise à jour par distribution.

**Benchmark pertinent.** Pour isoler l'OS, même matériel/VM et mêmes services sont nécessaires : temps de boot, temps d'installation, taille disque après mise à jour, RAM idle, consommation sous le même workload, durée des patchs et taux de réussite après reboot. Aucun de ces chiffres n'est consigné pour un comparatif Debian/Ubuntu/Rocky/Alpine. La distribution n'est pas un « vainqueur » basé sur une mesure de ce projet.

### 3.2 Virtualisation

**Solutions comparées :** VirtualBox 7 pour le laboratoire local, KVM/QEMU (libvirt/virt-manager), VMware Workstation et Hyper-V. Le besoin SAE est d'installer deux VM, snapshots/clones, réseau NAT/host-only et de reproduire des systèmes invités. Le serveur HP EliteDesk de production envisagé est une machine physique distincte; la présence de VirtualBox dans le laboratoire ne veut pas dire que l'API de production s'exécute nécessairement dans VirtualBox.

| Critère | VirtualBox | KVM/QEMU | VMware Workstation | Hyper-V |
|---|---:|---:|---:|---:|
| Portabilité entre postes OS différents | ++ | – | + | – |
| Facilité GUI pour étudiant | ++ | + | ++ | + |
| Automatisation/import d'images | + | ++ | + | + |
| Réseau/snapshots de labo | ++ | ++ | ++ | + |
| Parité avec scripts actuels | **++** | 0 | 0 | 0 |
| Coût/licence pour ce dépôt | + | ++ | 0 | + |

Le benchmark documentaire Phoronix repris dans `BENCHMARKS.md` mentionne un essai CPU où la compilation noyau prend 143 s sous VirtualBox, 137 s sous VMware et 132 s sous KVM; les résultats associés indiquent aussi Redis à 121k, 132k et 141k opérations, et ApacheBench à 4 970, 5 220 et 5 510 req/s. Le document indique un avantage moyen d'environ 10 % pour KVM sur ces essais. **Ces chiffres externes ne sont pas une mesure des VM SAE**, l'hôte/versions/configurations et le protocole détaillé sont différents; ils ne doivent pas être utilisés pour prédire le débit de notre API. Avant toute citation quantitative, valider les sources et options exactes dans les références du benchmark.

**Décision.** VirtualBox demeure le choix de laboratoire pour le déploiement reproductible multi-OS et les snapshots. KVM serait naturellement intéressant sur un hôte Linux dédié, surtout pour automatisation et performance, mais sa migration n'est pas justifiée par un test local comparatif ni nécessaire à la recette existante.

Le HP EliteDesk 805 G6 est l’hôte physique de la VM serveur `sae-server`. Il est équipé d’un Ryzen 3 PRO 4350GE, de huit processeurs logiques et d’environ 15 Gio de mémoire, d’après l’inventaire `fastfetch` rapporté. Ce relevé n’est pas un benchmark; le document matériel propose des essais à exécuter pour Apache/PHP, base, réseau Tailscale et sauvegarde. Aucun débit ou score matériel propre à cet hôte n’est rapporté. Les caractéristiques complètes et le protocole sont dans `HARDWARE_BENCHMARK_SERVEUR_API.md`.

### 3.3 Serveurs Web

**Solutions comparées :** Apache HTTP Server 2.4, Nginx et Caddy. Cette sous-section concerne **Apache HTTP Server**, et non le passerelle Bureau à distance Apache Guacamole traitée plus loin.

| Critère | Apache | Nginx | Caddy |
|---|---:|---:|---:|
| Compatibilité avec setup/VirtualHosts actuel | **++** | – | – |
| Réécriture et règles `.htaccess` du dépôt | **++** | – (traduction à faire) | – (traduction à faire) |
| Service de fichiers statiques sous forte concurrence | + | ++ | + |
| Configuration TLS intégrée/simple | + | + | ++ |
| Maintien et familiarité équipe/VM | **++** | + | 0 |
| Risque de migration pour la SAÉ | Faible | Moyen/fort | Moyen/fort |

Les mesures externes rapportées dans `BENCHMARKS.md` comparent Nginx 1.30 et Apache 2.4.66 (event MPM) sur AWS c7i.2xlarge avec statique 10 KB et 1 000 connexions : 118 400 vs 29 750 req/s en statique, puis 9 640 vs 8 910 req/s en dynamique PHP-FPM. Cela montre uniquement que dans **ce protocole rapporté**, l'écart statique est important et l'écart PHP-FPM beaucoup plus faible. Cela ne prouve pas un résultat équivalent sous mod_php, sur la VM 2 vCPU/2 Go ou avec les routes SQL de DataMining. Les sources sont dans `BENCHMARKS.md` et doivent être vérifiées avant de présenter ces chiffres comme référence robuste.

**Résultat réel SAE.** Sur `sae-server`, `apache2ctl configtest` renvoie `Syntax OK`, `apachectl -S` identifie les VHosts, Apache écoute sur 80/443 dans le diagnostic fourni et les GET HTTP `/` et `/api/offers` forcés à `100.64.0.4` donnent 200. Ces constats établissent la validité et la réponse de l'instance Apache observée; ils ne comparent pas sa performance à Nginx/Caddy. HTTPS répond également, mais la vérification stricte échoue pour la confiance de chaîne, voir la section 4.15.

**Décision.** Conserver Apache pour compatibilité avec les VirtualHosts et règles du dépôt, sans migration de serveur Web tant qu'un benchmark même machine/même PHP/mêmes règles n'indique pas un besoin. Un protocole valide comparerait chaque serveur avec le même TLS, le même `DocumentRoot`, règles de réécriture équivalentes, PHP-FPM de même version, jeu de requêtes et connexions, avec `wrk`/`ab` contrôlé et métriques p50/p95/p99, req/s, erreurs, CPU/RAM. Ce test comparatif n'a pas été exécuté.

### 3.4 Services DNS

**Solutions comparées :** BIND9 (autoritatif et résolveur configurable), Knot DNS et NSD (serveurs autoritatifs), Unbound (résolveur récursif/caching). Ces produits n'occupent pas exactement la même fonction : comparer une autorité DNS à un résolveur récursif sans préciser le rôle donne un benchmark trompeur.

| Besoin | Choix typique | Positionnement dans le projet |
|---|---|---|
| Zones autoritatives et administration générale | BIND9 | Service retenu par les scripts de laboratoire et documenté dans le dépôt |
| DNS autoritatif à haut débit | Knot DNS ou NSD | Alternatives crédibles si la volumétrie/charge justifie une étude dédiée |
| Résolution récursive/cache | Unbound | Rôle différent; ne remplace pas automatiquement l'autorité BIND |

Le benchmark `BENCHMARKS.md`, citant les travaux DNS/RFC 8219, rapporte des chiffres de qps largement supérieurs pour NSD/Knot sur certaines charges et configurations, et rappelle une montée en charge de BIND dépendante du réglage. Les valeurs exactes et la provenance (jeu DNS, matériel, threads, version, cache, autoritatif/récursif) doivent être vérifiées dans la référence avant toute comparaison quantitative. Aucune charge DNS SAE n'a été mesurée.

**Décision.** BIND est gardé pour continuité du profil infrastructure, lisibilité des zones et faible volumétrie de laboratoire. Si l'application n'héberge aucune zone active, il faut le considérer comme service de démonstration, pas une dépendance de l'API. Benchmark propre : utiliser le même jeu de requêtes, autorité/cache définis, `dnsperf` ou outil conforme, taux d'erreur et qps par nombre de workers; isoler cache chaud/froid. Ce test reste à exécuter.

### 3.5 Systèmes de gestion de bases de données

**Solutions comparées :** MariaDB, MySQL, PostgreSQL et SQLite pour un scénario local mono-processus. Le moteur livré est MariaDB/MySQL via PDO; PostgreSQL est cité par le cahier des charges mais ne correspond pas au DSN/DDL courant. SQLite n'est qu'une alternative de test légère et n'est pas une substitution de production multi-utilisateur sans adaptation.

| Critère | MariaDB / MySQL | PostgreSQL | SQLite |
|---|---:|---:|---:|
| Compatibilité avec PDO/DDL actuel | **++** | – (port requis) | – (port requis) |
| Parité avec schéma déployé rapporté | **++** | – | – |
| Transactions et usage serveur | + | ++ | 0 à + selon charge |
| Coût/licence du serveur communautaire | + | + | ++ |
| Facilité migration dans cette SAÉ | **++** | – | – |

Le tableau sysbench repris dans `BENCHMARKS.md` (Rocky Linux 10, quatre cœurs selon la source) donne les débits rapportés suivants, MariaDB 10.11 / PostgreSQL 17.9 / MySQL 8.4 : R/W 2 758/2 886/436 TPS; read-only 6 949/5 628/5 400 TPS; insert 8 093/7 255/2 206 TPS; point-select 62 944/72 664/49 889 QPS. L'en-tête narratif du même document parle aussi de PostgreSQL 16; cette incohérence de version doit être résolue avant citation. Conditions et versions externes ne correspondent pas au serveur de la SAÉ. Ils ne permettent pas de conclure que MariaDB est « le plus rapide » pour nos requêtes.

**Décision.** Garder MariaDB pour compatibilité immédiate; toute étude PostgreSQL doit porter schéma, requêtes, migrations, contraintes, jeux de données et résultats identiques. Mesurer les requêtes réelles de dashboard/catalogue/commande, latence p95, verrouillage, plan d'exécution, mémoire et restauration. Aucun benchmark comparatif DB n'a été exécuté sur le matériel SAE.

### 3.6 Langages de développement Web côté serveur

**Solutions comparées :** PHP (imposé), Node.js, Python et Java. Frameworks (Symfony/Laravel/Django/Express/Spring) sont des couches séparées; le sujet interdit les frameworks applicatifs, donc les scores framework ne sont pas des candidats conformes pour ce rendu.

| Critère | PHP | Node.js | Python | Java |
|---|---:|---:|---:|---:|
| Conformité directe au sujet | **++** | – | – | – |
| Compatibilité Apache/linserv visée | **++** | 0 | 0 | 0 |
| Parité du code et des compétences du dépôt | **++** | – | – | – |

Les mesures PHP 8.x issues de benchmarks externes reprises dans `BENCHMARKS.md` comparent certaines versions PHP (p. ex. test Symfony/PHP et calcul synthétique) et rapportent une amélioration de PHP 8.3 par rapport à PHP 7.4. Ce n'est pas un benchmark PHP vs Node/Python/Java, ni un débit de l'API DataMining. L'interprétation quantitative doit rester attachée aux versions et charges source.

**Décision.** PHP est un critère imposé, pas le résultat d'un concours de performances. Le choix à améliorer est la version runtime précise, OPcache, configuration Apache/PHP et validation des dépendances. Le dépôt comporte une architecture PHP maison et MariaDB PDO; le port vers un autre langage serait une réécriture non conforme à la contrainte pédagogique.

**Benchmark décisionnel backend existant.** `BENCHMARK_BACKEND_PHP.md` note PHP maison **75,9/100**, contre **48,0/100** pour Symfony et Laravel dans une grille qualitative, avec performances marquées non mesurées. Les deux frameworks sont en plus interdits par le sujet; les chiffres évaluent la conformité et les compromis de conception de la grille, pas une supériorité de vitesse ou de coût. `BENCHMARK_MVC.md` donne un score historique de **67,4/100**, mais sa description technique précède les templates PHP côté serveur présents dans l'état courant. Ce score est donc un instantané antérieur, pas une note actuelle; il ne doit pas être fusionné avec le score 75,9 ni présenté comme mesure indépendante. Les grilles et leurs critères sont liés en références.

### 3.7 Services de messagerie

**Solutions comparées :** Postfix, Exim et Sendmail pour le MTA SMTP; Dovecot et Cyrus IMAP pour la remise/accès aux boîtes. Un relais SMTP hébergé est une alternative opérationnelle, mais pas équivalent à administrer les boîtes localement.

| Critère | Postfix + Dovecot | Exim + Dovecot | Sendmail + Cyrus |
|---|---:|---:|---:|
| Compatibilité avec scripts Debian du projet | **++** | + | – |
| Séparation MTA / serveur IMAP | **++** | ++ | + |
| Documentation/connaissance Linux actuelle | **++** | + | 0 |
| Complexité initiale | + | 0 | – |
| Besoin SAE (faible volume de test) | **++** | + | 0 |

Les mesures Postfix/Sendmail consignées dans `BENCHMARKS.md` rapportent des écarts de message/s et de consommation DNS pour des essais de relais. Leur protocole, charge, CPU, configuration anti-spam et versions ne sont pas les mêmes que l'environnement de SAE; aucun chiffre propre au mail SAE n'est déduit. L'efficacité de livraison dépend aussi de SPF/DKIM/DMARC, réputation IP, DNS public et règles des fournisseurs; les req/s du MTA ne prouvent pas la réception d'un mail.

**Décision et limite.** Postfix/Dovecot restent la pile de laboratoire documentée. Il faut démontrer l'envoi et la réception sur les services concernés. Le parcours commande actuel ne crée pas automatiquement de boîtes externes; l'existence d'un service mail installé ou de tests Docker n'est pas une preuve de livraison vers Internet.

### 3.8 Synthèse des choix technologiques

| Famille du plan | Choix de référence | Alternatives évaluées | Nature de la preuve | Décision actuelle |
|---|---|---|---|---|
| OS | Debian 12 VM / Debian 13 hôtes rapportés | Ubuntu Server, Rocky/Alma, Alpine | Comparaison qualitative; pas de test OS A/B local | Conserver scripts Debian, clarifier version par cible |
| Virtualisation | VirtualBox | KVM/QEMU, VMware, Hyper-V | Benchmark externe Phoronix rapporté, non reproductible ici | Conserver pour VM pédagogique |
| Serveur Web | Apache 2.4 | Nginx, Caddy | Tests de config et HTTP locaux; chiffres HTTP externes non mesurés sur SAE | Conserver Apache |
| DNS | BIND9 | Knot, NSD, Unbound selon rôle | Benchmarks externes DNS; pas de charge SAE | Garder pour labo si besoin DNS confirmé |
| SGBD | MariaDB/MySQL | PostgreSQL, SQLite | Sysbench externe et validation d'intégration partielle | Garder le moteur compatible avec le code |
| Langage | PHP sans framework | Node.js, Python, Java (contrefactuels) | PHP imposé; pas de comparaison de runtime locale | Garder PHP, version précise à maintenir |
| Messagerie | Postfix/Dovecot | Exim/Cyrus/Sendmail/relais hébergé | Résultats MTA documentaires; tests d'acceptation spécifiques | Garder pour laboratoire seulement |

**Conclusion de l'étude :** l'essentiel des choix est guidé par les contraintes du sujet et par la compatibilité du dépôt, et non par un benchmark réalisé de bout en bout. Les mesures comparatives générales fournies par les documents du dépôt sont un contexte, non une preuve de la performance de notre application. Les protocoles Tailscale, Guacamole, navigateur et autres outils complémentaires sont détaillés ci-dessous.

### 3.9 Réseau privé et accès distant : Tailscale, Headscale et alternatives

Tailscale et Headscale ne sont pas deux produits concurrents au même niveau : Tailscale fournit le client/overlay et, selon le mode, un plan de contrôle hébergé; Headscale est un plan de contrôle auto-hébergé compatible avec des clients Tailscale. Il faut donc comparer les **architectures de contrôle** et les solutions overlay : Tailscale SaaS; client Tailscale avec Headscale auto-hébergé; WireGuard configuré manuellement; NetBird ou ZeroTier. OpenSSH reste le service SSH au-dessus de ce réseau, pas un VPN concurrent.

| Critère | Tailscale (contrôle hébergé) | Tailscale + Headscale | WireGuard manuel | NetBird / ZeroTier |
|---|---:|---:|---:|---:|
| Mise en service et NAT traversal | ++ | + (serveur de contrôle à exploiter) | – (configuration/routage manuels) | + à ++ selon modèle |
| Contrôle de plan auto-hébergé | – | **++** | ++ (pas de service control-plane intégré) | + / options selon édition |
| Gestion ACL/identités centralisée | ++ | + (fonctionnalités/versions Headscale à contrôler) | – à 0 (outils à assembler) | + |
| Dépendance fournisseur/service externe | + (présente) | ++ (contrôle chez l'opérateur; coordination reste à configurer) | ++ | dépend du mode |
| Simplicité SAE deux VM | **++** | + | 0 | + |
| Performance mesurée sur SAE | Non | Pas de débit mesuré; ping uniquement | Non testée | Non testée |

Dans l'environnement rapporté, les VM ont rejoint Headscale et utilisent Tailscale : serveur `.4`, client `.3`. Les captures fournissent des pings réussis, l'un via DERP dans le rapport historique et un ping de 3/3 réponses dans le dernier transcript. Les temps ICMP ne sont pas un benchmark de débit. Les flux HTTP sont testés séparément. Le `100.64.0.4` est un réseau Tailnet utilisé dans ce laboratoire, pas une adresse Internet publique.

**Décision.** Garder Tailscale/Headscale pour les VM déjà inscrites et autorisées; conserver OpenSSH et SCP au-dessus du Tailnet. Éviter SSH public; maintenir des clés/identités et ACL distinctes. Headscale auto-hébergé demande mises à jour et sauvegarde de son état; un outil managé est plus simple mais ajoute une dépendance au fournisseur.

### 3.10 Bureau distant Web : Apache Guacamole et alternatives

Apache Guacamole est une passerelle clientless de bureau distant accessible dans le navigateur, dont le serveur `guacd` traduit RDP, VNC ou SSH vers l'interface Web. Il est distinct d'Apache HTTP Server qui sert les pages SAE. Le document local `projet/GUACAMOLE_BUREAU_DISTANT.md` décrit un déploiement personnel de laboratoire (Guacamole/guacd, PostgreSQL, Authentik et accès RDP des VM). Il ne faut pas le confondre avec un composant intégré au backend DataMining ni déclarer tous les postes testés si une connexion de bureau n'a pas été validée séparément.

| Solution | Accès navigateur | Protocoles principaux | Contrôle/auto-hébergement | Atouts | Limites dans ce contexte |
|---|---:|---|---|---|---|
| Apache Guacamole | ++ | RDP, VNC, SSH via gateway | ++ | Centralise accès et connexions; pas de client lourd sur le poste; s'intègre à un fournisseur d'identité | Déploiement multi-service; sécuriser proxy, Authentik/OIDC, guacd, DB et stockage des secrets |
| RDP direct (xfreerdp/Remmina) | – | RDP | ++ | Chemin direct simple pour une VM cliente; moins de composants | Installe un client; exposition réseau doit rester privée; pas de portail HTML partagé |
| RustDesk | + | Remote desktop propre à RustDesk | +/0 selon infra relayée | Expérience bureau intégrée et client disponible | Modèle/protocole et relais différents; à évaluer pour contrôle/auto-hébergement |
| MeshCentral | ++ | RDP/VNC/SSH et agents d'administration selon cas | ++ | Console de gestion multi-machines et accès distant | Fonctionnalités plus larges que le besoin; agents/permissions et durcissement supplémentaires |
| NoMachine | +/– | NX et accès distant propriétaire | + | Bonne expérience interactive de bureau dans certains contextes | Client/stack spécifique et compatibilité/licence à vérifier |
| SSH seul | terminal Web ou client | SSH | ++ | Très faible consommation et bon pour administration CLI | Ne donne pas un bureau graphique RDP |

Cette grille est une **comparaison fonctionnelle qualitative**, pas un score de qualité produit ni un benchmark de latence. Dans les notes locales, Guacamole est déployé avec Authentik/Traefik et PostgreSQL; le chemin RDP vers `100.64.0.3:3389` est rapporté joignable, et XFCE a demandé une configuration de session `.xsession`. Ces preuves doivent être associées au document de recette Guacamole, non à l'exécution de l'application SAE.

**Décision.** Guacamole est pertinent si le besoin est un portail Web multi-protocoles centralisé; pour une simple administration SSH ou un seul RDP de VM, SSH/Remmina peuvent réduire les composants. La pile Guacamole n'est pas une dépendance requise du site SAE.

### 3.11 Navigateur client : Brave Browser et alternatives

Brave et Firefox ne sont pas seulement deux noms d'interface : Brave/Chromium utilisent le moteur Blink/V8, tandis que Firefox utilise Gecko/SpiderMonkey. Chromium non-Brave et Google Chrome servent de témoins du même écosystème de moteur; Edge est également un navigateur Chromium. Pour la compatibilité, un test Firefox apporte davantage de diversité moteur qu'un second navigateur Chromium.

| Critère | Brave | Firefox | Chromium | Google Chrome / Edge |
|---|---:|---:|---:|---:|
| Vérification d'un moteur distinct (Gecko) | – | **++** | – | – |
| Compatibilité avec pages Chromium | ++ | + (à vérifier) | **++** | **++** |
| Protections/paramètres de confidentialité intégrés | ++ (à configurer) | + (à configurer) | 0/+ selon distribution | dépend édition/paramètres |
| Reproductibilité du test sans bloqueurs | 0 (Shields/extension à contrôler) | + (protections/extensions à contrôler) | ++ en profil propre | + |
| Pertinence comme poste de validation multi-browser | + | **++** (complémentaire) | + | + |
| Performance du site DataMining mesurée | Non | Non | Non | Non |

**Interprétation.** Brave est un navigateur de travail candidat et utile pour tester Chromium avec les protections activées. Pour une validation fonctionnelle, il faut un profil propre connu, régler ou désactiver les protections qui bloquent les requêtes locales quand elles constituent un facteur, puis répéter dans Firefox. Une capture du site dans Brave ne remplace pas la recette multi-navigateur. Les rapports TLS historiques montrent aussi que la confiance CA dépend du magasin utilisé par `curl`, NSS/Brave ou le navigateur : importer une CA dans un magasin ne valide pas automatiquement les autres.

**Décision.** Utiliser le navigateur demandé/connu pour le travail mais inclure au minimum une validation de parcours dans un moteur différent. Pour le test strict TLS, préférer les commandes `curl` sans `-k` et vérifier séparément le magasin du navigateur ciblé.

### 3.12 Sauvegardes et reprise

`rsync` est l'outil présent dans la cible et les scripts; alternatives considérées dans le benchmark existant : Borg, Restic, rclone et mécanisme de snapshots du fournisseur. Ces produits couvrent des besoins différents : synchronisation/mirror, sauvegarde dédupliquée/chiffrée versionnée, stockage objet, ou snapshot d'infrastructure.

| Critère | rsync | Borg/Restic | rclone | Snapshot fournisseur |
|---|---:|---:|---:|---:|
| Synchronisation des fichiers / compatibilité script | **++** | + | + | 0 |
| Versioning/chiffrement/déduplication natifs | – à 0 | **++** | 0 à + selon backend | + |
| Stockage objet/cloud | 0 (via transport/outil externe) | + | **++** | + |
| Restauration granulaire contrôlée | + | ++ | + | 0/+ |
| Couverture par recette locale | Scripts et tests d'acceptation rapportés | Non comparée sur mêmes données | Bench externe rapporté | Non comparé |

Les chiffres rsync/rclone/Borg cités dans `BENCHMARKS.md` sont des mesures externes sur des datasets et réseaux propres aux sources. L'unique protocole pertinent ici doit inclure copie initiale, delta, nombreuses petites modifications, dump SQL et restauration réelle dans une VM jetable. Mesurer octets transférés, espace consommé, durée et intégrité checksums, puis tester une sauvegarde hors hôte. La rétention configurée à 180 jours ne prouve pas qu'une rétention de six mois s'est écoulée ni que la restauration est testée en production.

### 3.13 Administration du SGBD : phpMyAdmin, Adminer et CLI

| Option | Intégration PHP/MySQL | Surface exposée | Atout | Risque/limite |
|---|---:|---|---|---|
| phpMyAdmin | ++ | Web | Exigé/attendu dans le sujet et connu dans l'environnement | Ne doit pas être exposé publiquement sans restriction, auth forte et mises à jour |
| Adminer | + | Web, paquet/fichier léger | Installation compacte | Petit fichier PHP exposé demeure une surface d'attaque; gestion de versions à maîtriser |
| CLI `mariadb` + SSH | ++ | Aucun portail DB public | Faible surface et scripts contrôlables | Moins visuel; demande accès shell et compétences SQL |

Un benchmark de débit n'a pas de sens pour un outil d'administration interactive. Le comparatif utile porte sur contrôle d'accès, journalisation, facilité de mise à jour, exposition réseau et audit. Décision : favoriser CLI via SSH pour opérations d'exploitation; phpMyAdmin uniquement si le sujet/usage le requiert et derrière un accès limité. Les tests SQL de rapport doivent rester en lecture seule ou sur une base jetable.

### 3.14 Génération de factures PDF

Le dépôt utilise TCPDF si la dépendance est disponible; les comparatifs de choix incluent FPDF et une bibliothèque HTML→PDF comme Dompdf. Ces moteurs ont des capacités et contraintes différentes; ils ne sont pas des frameworks applicatifs.

| Critère | TCPDF | FPDF | Dompdf |
|---|---:|---:|---:|
| Maîtrise de placement PDF/texte | ++ | + | 0/+ |
| Mise en page à partir de HTML/CSS | + | – | ++ |
| Facilité de factures tabulaires | ++ | + | ++ |
| Dépendances / intégration courante | Déjà appelé dans projet | Nécessite adaptation éventuelle | Dépendances et rendu HTML à valider |
| Benchmark même contenu dans projet | Non mesuré | Non mesuré | Non mesuré |

La suite de comparaison doit générer la même facture et tester les caractères accentués, pagination, entête, numéros, montants HT/TVA/TTC, taille, temps et mémoire. Vérifier également accès propriétaire, signature `%PDF` et warnings PHP. Les avertissements TCPDF déjà rapportés doivent être résolus indépendamment du choix de bibliothèque. Aucun résultat comparatif TCPDF/FPDF/Dompdf n'est inventé dans ce rapport.

### 3.15 Frontend et bibliothèques JavaScript

Le sujet demande HTML/CSS/JavaScript et ne demande aucun framework. Le code actuel utilise JavaScript natif pour l'interactivité et les appels API; jQuery est une bibliothèque optionnelle dans les documents de stack, tandis que React/Vue/Angular seraient des frameworks et changeraient l'architecture.

| Option | Respect contrainte projet | Taille/dépendances | Adaptation au dépôt |
|---|---:|---:|---:|
| JavaScript natif | **++** | faible si code ciblé | **++** |
| jQuery | + (bibliothèque optionnelle; confirmer lecture de la consigne) | dépendance supplémentaire | À conserver seulement si déjà nécessaire |
| React/Vue/Angular | – selon l'interdiction de framework | runtime/bundle/build à gérer | Non retenus pour le rendu sans framework |

Mesures pertinentes : poids initial transféré, coût JS, temps d'interaction, accessibilité clavier, compatibilité, complexité de build et temps de maintenance. Aucun benchmark de bundle ou comparatif framework n'est nécessaire pour justifier l'absence de framework imposée par le sujet.

### 3.16 Éditeurs et outils de développement

Le benchmark du dépôt compare Brave, Neovim, VS Code/Codeium et Tailscale; Neovim et VS Code sont complémentaires plutôt que des logiciels serveur concurrents. Une grille d'outils doit inclure version, extensions/plugins, ressources consommées, temps sur des tâches identiques et risque de confidentialité pour les assistants connectés. Aucun essai comparatif n'a été exécuté.

Git sert au versionnage et aux PR. Le choix de Git est standard et déjà intégré; le benchmark de performance du système VCS n'est pas pertinent à cette échelle. Les critères sont branches, review, historique, reproduction d'un commit et tests.

### 3.17 Conteneurisation et orchestration légère

Docker Compose, Podman/Quadlet et installation native sont les options décrites par les benchmarks d'optimisation. Le dépôt contient des profils/scripts d'installation native; certains tests d'acceptation mail utilisent des conteneurs isolés. Un test Docker d'un composant n'établit pas que le site de production est conteneurisé.

| Option | Atout | Coût/risque | Mesure requise |
|---|---|---|---|
| Installation native Debian | Parité avec scripts actuels, simple à inspecter | Conflits dépendances, changements système | Durée install/upgrade, rollback et restore |
| Docker Compose | Environnements versionnés et services isolés | Images/secrets/volumes/réseaux, runtime à maintenir | RAM/CPU idle/charge, démarrage, restore et patch |
| Podman/Quadlet | Options rootless/systemd selon configuration | Compatibilité Compose/ports et stockage à vérifier | Même workload/config; droits et reprise après reboot |

Aucun benchmark natif vs Docker/Podman du projet n'a été exécuté sur les VM SAE. L'architecture ne doit pas être changée sur la base d'une « légèreté » supposée; comparer mêmes images, limites, services, volumes et traces.

### 3.18 Automatisation de tests : Playwright, Selenium et Cypress

Le dépôt utilise des tests Playwright navigateur et des suites PHP/Python; ils couvrent des couches différentes. Selenium/WebDriver et Cypress sont des alternatives de test UI/E2E, tandis que `unittest`/PHPUnit couvrent des tests unitaires ou d'intégration côté code. Il ne serait pas pertinent de prétendre que l'outil E2E remplace les tests métier PHP.

| Critère | Playwright (présent dans le dépôt) | Selenium/WebDriver | Cypress |
|---|---:|---:|---:|
| Tests des parcours navigateur | ++ | ++ | ++ |
| Tests multi-navigateur | ++ (configuration/version à relever) | ++ (drivers/grille à maintenir) | + (support précis selon versions à vérifier) |
| Mise en place dans ce dépôt | **++** | – (nouveau framework de tests à intégrer) | – (nouvel outillage/runtime à intégrer) |
| Tests unitaires backend | – (compléter avec PHPUnit/unittest) | – | – |
| Comparaison locale de durée/flakiness | Non mesurée | Non exécutée | Non exécutée |

Les résultats Playwright consignés dans la matrice (routes, tests navigateur et responsive) sont des résultats historiques rapportés, pas un benchmark Playwright/Selenium/Cypress sur les mêmes scénarios. Pour une comparaison, fixer un commit, des navigateurs et versions, une base de test identique, le même parcours, répétitions à froid/chaud, durée, taux de flakiness, erreurs console/réseau et coûts de maintenance du runner. Les expériences doivent employer un backend de test ou des fixtures explicites; les mocks doivent être étiquetés. Décision : conserver les tests Playwright existants, compléter par tests PHP/Python et ne migrer que si un besoin mesuré le justifie.

### 3.19 Diagnostic TLS et certificats : OpenSSL, magasin système et NSS

OpenSSL est l'outil en ligne de commande utilisé pour générer ou inspecter un certificat et effectuer un handshake; `curl` vérifie le chemin TLS qu'utilise son magasin configuré; `certutil` administre la base NSS employée par certains navigateurs. Ces outils ne sont pas interchangeables : ils testent des magasins et fonctions différents.

| Outil / niveau | Fonction dans le diagnostic | Ce qu'un succès signifie | Limite |
|---|---|---|---|
| `openssl s_client` + `openssl x509` | Observer handshake, SNI, sujet, émetteur, dates, SAN | Certificat reçu et champs lisibles | Inspection seule ne valide pas la chaîne ni le nom |
| `openssl verify -purpose sslserver -verify_hostname` | Vérification explicite selon CA fournie, usage serveur et nom | Chaîne et identité acceptées avec les options/CA du test | Dépend de la CA fournie et du fichier analysé |
| `curl` strict | Vérifier l'endpoint HTTP(S) et trust store de curl | TLS accepté par ce curl; statut HTTP ensuite lisible | Peut différer du navigateur et de NSS |
| `curl -k` | Diagnostic de réponse malgré erreur de confiance | L'endpoint répond en HTTPS en ignorant la vérification | Ne prouve aucune confiance, identité ou sécurité de chaîne |
| `certutil` / NSS | Lister/importer/valider une CA ou feuille dans une base NSS | La base NSS ciblée reconnaît le certificat selon les drapeaux | Ne configure pas automatiquement curl ou le magasin système |

La preuve serveur actuelle montre OpenSSL capable d'inspecter le certificat mais curl strict échoue avec le code 60 et la chaîne locale introuvable; `-k` renvoie HTTP 200. Cela confirme le besoin de valider la confiance de bout en bout. Un benchmark de vitesse OpenSSL n'est pas pertinent : le critère est une vérification fonctionnelle/sécurité. La recette doit contrôler heure UTC, SAN, chaîne, usages, empreinte obtenue par un canal sûr, version de TLS, absence de `-k`, et répéter depuis le client concerné après installation correcte de la CA. Ne jamais copier une clé privée dans les clients ou le dépôt.

### 3.20 Matrice de synthèse de l'ensemble logiciel étudié

| Composant / logiciel | Choix du projet ou contexte | Alternatives couvertes | Mesure propre au projet disponible ? | Décision |
|---|---|---|---|---|
| Debian OS | Debian 12 VM / Debian 13 hôtes rapportés | Ubuntu, Rocky/Alma, Alpine | Non en A/B | Conserver parité des scripts |
| VirtualBox | VM de laboratoire | KVM/QEMU, VMware, Hyper-V | Non; seulement benchmark externe cité | Garder pour le labo |
| Apache HTTP | Serveur Web actuel | Nginx, Caddy | Configtest, VHosts et HTTP réussis; pas req/s comparatif | Garder, benchmark A/B si besoin |
| BIND9 | DNS de laboratoire | Knot, NSD, Unbound | Pas de qps SAE | Garder uniquement si DNS requis |
| MariaDB | SGBD réel de code | MySQL, PostgreSQL, SQLite | Tests/recettes séparés; pas A/B de DB contrôlé | Garder selon PDO/DDL présents |
| PHP | Langage backend imposé | Node/Python/Java | Tests PHP rapportés mais pas A/B langages | Garder PHP |
| Postfix/Dovecot | Stack mail documentée | Exim, Sendmail, Cyrus, relais | Suites mail isolées/recettes rapportées; aucune garantie email public | Maintenir en labo si besoin |
| rsync | Scripts/sauvegardes | Borg, Restic, rclone, snapshot | Acceptation rapportée; pas mesure A/B sur hôte | Garder script, tester restore/hors-site |
| Tailscale/Headscale | Réseau privé observé | WireGuard manuel, NetBird, ZeroTier | Ping réussis; pas débit comparatif | Conserver accès Tailnet |
| Apache Guacamole | Portail distant documenté à part | RDP client direct, RustDesk, MeshCentral, NoMachine, SSH | Des tests d'accès Guac sont rapportés; aucun benchmark comparatif | Utiliser si portail Web requis; hors cœur SAE |
| Brave Browser | Navigateur Chromium candidat | Firefox, Chromium, Chrome/Edge | Pas de browser benchmark local; recette TLS séparée | Brave + Firefox de contrôle |
| phpMyAdmin | Outil de gestion BDD attendu | Adminer, CLI | Pas de benchmark de performance | Limiter accès, préférer CLI pour admin |
| TCPDF | Génération PDF appelée | FPDF, Dompdf | Génération PDF rapportée, pas A/B | Corriger warnings, maintenir dépendance |
| JS natif | Front du dépôt | jQuery, React/Vue/Angular | Tests UI rapportés, pas de poids comparatif | Garder natif selon contrainte |
| Playwright | Tests navigateur dans dépôt | Selenium, Cypress | Plusieurs suites rapportées, pas comparaison d'outils | Garder suites actuelles |
| Git | VCS et branche PR | SVN/solutions VCS | Pas de benchmark pertinent | Garder et versionner les preuves |
| Playwright | Tests navigateur du dépôt | Selenium/WebDriver, Cypress | Résultats de tests consignés; aucun A/B de runner | Garder le runner actuel et compléter tests backend |
| OpenSSL / curl / certutil | Inspection/validation de chaîne TLS selon magasin | GnuTLS et outils de magasin navigateur | Tests fonctionnels récents; pas benchmark de vitesse | Employer chaque outil pour le magasin/rôle approprié; valider sans `-k` |
| Docker/Podman | Conteneurs pour certains tests | Installation native | Pas de mesure de déploiement SAE A/B | Conserver isolation de tests, ne pas sur-étendre |
| Budget/hardware | HP EliteDesk relevé; coûts cloud Scaleway hypothétiques | Déploiement local, une VM vs deux VM | Inventaire matériel rapporté; aucune mesure de performance ni facture réelle | Mesurer sur l'hôte visé et ne pas confondre hypothèse de coût avec économie réalisée |

Cette matrice est un inventaire décisionnel de logiciels repérés dans le dépôt ou ses notes. Elle ne signifie pas que chacun est installé dans la même VM ni qu'ils font partie du cœur applicatif. Les sections spécialisées indiquent leurs limites et protocoles.

### 3.21 Conclusion de l'étude de l'existant

Les choix qui restent les plus défendables aujourd'hui sont ceux imposés ou déjà intégrés : PHP sans framework, Apache, MariaDB, Debian, VirtualBox pour les VM de formation, Tailscale/Headscale pour la liaison privée du laboratoire, et outils de test versionnés. Apache Guacamole peut compléter l'accès distant graphique lorsqu'un portail Web est utile; Brave sert un contexte navigateur Chromium mais Firefox reste nécessaire pour la diversité des moteurs. Les benchmarks chiffrés du dépôt sont des références externes à vérifier, tandis que les mesures SAE réellement disponibles sont principalement des tests fonctionnels : 47 tests provisioning dans une capture, ping, HTTP 200, validation de configuration Apache, réponse HTTPS 200 et validation TLS stricte depuis `vbox` et `sae-server`. Aucun benchmark de débit comparatif du réseau SAE n’a été effectué.

Aucun benchmark de performance propre à la SAE ne compare actuellement Tailscale à WireGuard/NetBird, Guacamole à RustDesk/MeshCentral, Brave à Firefox, ou les logiciels serveurs sur une charge commune. Le résultat professionnel est donc de documenter les critères, les alternatives, les performances publiées avec leurs limites, et les protocoles reproductibles; il serait incorrect de fabriquer un « gagnant » chiffré sans les exécuter.

### 3.22 Benchmark matériel et financier déjà documenté

Les documents `OPTIMISATION_INFRASTRUCTURE.md` et `HARDWARE_BENCHMARK_SERVEUR_API.md` présentent deux éléments différents : un inventaire de l’hôte matériel et un modèle hypothétique de coûts Scaleway. Aucun benchmark de charge n’a été exécuté sur l’hôte, et les montants cloud ne sont ni une facture réelle ni un coût actuellement payé.

**Comparaison des environnements et scénarios**

| Option | Configuration comparée | Coût connu | État et interprétation |
|---|---|---:|---|
| Hôte physique du laboratoire | HP EliteDesk 805 G6, Ryzen 3 PRO 4350GE, 8 processeurs logiques, environ 15 Gio RAM; hôte de la VM serveur selon l’inventaire rapporté | Non calculé : prix d’achat, électricité et amortissement inconnus | Matériel relevé via `fastfetch`; ce n’est pas un résultat de performance. |
| VM serveur de laboratoire | 2 vCPU, 2 Go RAM, 20 Go disque; services du projet dans l’environnement VirtualBox | Pas de coût mensuel isolé calculé | Configuration de laboratoire; les ressources physiques sont partagées avec l’hôte. Aucun débit local de l’application n’est rapporté ici. |
| Scénario cloud A — API, base et front sur une instance | DEV1-S (2 vCPU, 2 Go), volume Block Storage 20 Go, une IPv4 publique; copie indicative de 20 Go en Object Storage | **11,53–12,26 € HT/mois** avant le 1er janvier 2027; **12,28–13,01 € HT/mois** aux nouveaux tarifs estimés | Modèle Scaleway Paris, 730 h/mois. Le stockage objet est une hypothèse séparée, pas une sauvegarde actuellement déployée. |
| Scénario cloud B — instance supplémentaire pour le front | Scénario A + STARDUST1-S (1 vCPU, 1 Go), volume 10 Go et deuxième IPv4 | **15,84–17,30 € HT/mois** avant le 1er janvier 2027; **16,64–18,10 € HT/mois** ensuite | Hypothèse de deux instances. Le projet actuel sert déjà le front et l’API ensemble; cette instance front distincte n’existe pas dans le déploiement observé. |
| Surcoût de B par rapport à A | Instance statique supplémentaire, son volume et une IPv4 | **+4,31–5,04 € HT/mois** avant le 1er janvier 2027; **+4,36–5,09 € HT/mois** ensuite | Écart arithmétique dans le modèle, pas une économie réellement réalisée. Cela correspond environ à **51,68–60,44 € HT/an** avant changement et **52,29–61,05 € HT/an** après. |

Les scénarios cloud excluent TVA, main-d’œuvre, support, frais additionnels, disponibilité garantie et coûts non listés. La plage vient de deux tarifs horaires possibles pour l’IPv4 (`0,004–0,005 €/h`); le tarif applicable est à confirmer avant toute commande. Le modèle ne permet pas de comparer directement un coût cloud à l’hôte physique tant que ses coûts d’achat, d’énergie, de réseau et d’amortissement ne sont pas calculés.

**Comparaison des mesures de performance**

| Indicateur | HP / VM locale | Scénario cloud A | Scénario cloud B | Conclusion permise |
|---|---|---|---|---|
| CPU/RAM et stockage | Inventaire matériel et ressources VM relevés; charge non mesurée | Profil cloud hypothétique (2 vCPU/2 Go + 20 Go) | Profils hypothétiques (2 vCPU/2 Go + 1 vCPU/1 Go, volumes 20/10 Go) | Les capacités nominales sont connues pour le modèle, mais aucune mesure ne permet de dire quelle option est plus rapide. |
| Latence et débit de l’application | Non mesurés comparativement | Non mesurés | Non mesurés | Aucun gagnant de performance ne peut être annoncé. |
| Charge API / base | Mesure locale prévue sur l’EliteDesk | À mesurer après déploiement | À mesurer après déploiement | Le document matériel propose p50/p95/p99, débit, erreurs, CPU/RAM et I/O; ces essais restent à réaliser. |
| Sauvegarde / restauration | Volume réel et coûts inconnus; un stockage local distinct n’est pas une sauvegarde externe | Copie objet indicative de 20 Go seulement | Même hypothèse de copie objet; pas de scénarios de versioning inclus dans le coût de base | Le stockage 180 jours dépend des données modifiées et des dumps; le modèle détaillé est illustratif, pas une mesure du volume réel. |

Les hypothèses, formules, tarifs unitaires et protocole de mesure figurent dans [`OPTIMISATION_INFRASTRUCTURE.md`](../cahier-des-charges/docs/benchmarks/OPTIMISATION_INFRASTRUCTURE.md) et [`HARDWARE_BENCHMARK_SERVEUR_API.md`](../cahier-des-charges/docs/benchmarks/HARDWARE_BENCHMARK_SERVEUR_API.md).

## 4. Travail réalisé

Ce chapitre présente les réalisations par grands domaines, comme dans un dossier de réalisation professionnel : besoin couvert, conception et mise en œuvre, éléments de vérification, puis périmètre restant. Il décrit l’état soutenu par le dépôt et les preuves disponibles; les éléments prévus ou simulés ne sont pas présentés comme des services effectivement livrés.

### 4.1 Machines virtuelles et environnement de travail

**Objectif.** Disposer d’un environnement isolé où le poste client peut accéder aux services de démonstration hébergés sur une VM serveur, sans exposer le laboratoire comme une plateforme publique.

**Réalisation.** Les documents de déploiement et les recettes décrivent deux invités Debian sous VirtualBox, `sae-client` et `sae-server`. La VM serveur héberge la pile web et les services de test; la VM cliente fournit navigateur, clients réseau et outils de validation. Les cartes NAT, host-only et Tailscale ont des rôles différents : NAT pour l’accès sortant, host-only pour un réseau local aux VM d’un même hôte, et Tailscale pour relier les invités répartis sur des hôtes distincts. La recette serveur récente a relevé `10.0.2.15/24` en NAT, `192.168.56.10/24` en host-only et `100.64.0.4/32` sur Tailscale; l’adresse Tailscale cliente était `100.64.0.3` dans le test de ping. D’autres captures montrent `192.168.100.0/24`; elles sont d’un autre instantané et ne sont pas fusionnées.

**Vérification et résultat.** Le ping client→serveur Tailscale est rapporté avec 3 réponses sur 3 dans la dernière preuve serveur; les essais de connexion HTTP sont détaillés aux sections suivantes et dans `RAPPORT_CONNEXION_VM_HEADSCALE.md`. Un incident graphique sur la VM cliente a été résolu par le passage du contrôleur vidéo VirtualBox à `vmsvga` avec accélération 3D désactivée; l’utilisateur a confirmé le rétablissement de l’affichage.

**Limites.** Les IP dépendent de la configuration réellement démarrée. Les VM sont un environnement de TP; elles ne prouvent ni haute disponibilité ni capacité de production.

### 4.2 Service Web Apache2 et HTTPS

**Objectif.** Servir le site, les pages PHP et les API par des noms de VirtualHost, avec HTTP pour la recette fonctionnelle et HTTPS pour le canal chiffré.

**Réalisation.** Apache 2.4 est le serveur HTTP documenté. Les configurations déclarent des VirtualHosts nommés et des alias pour les noms de démonstration; Apache remet les requêtes applicatives à PHP, sert aussi des ressources statiques et applique les règles de routage du projet. La configuration effective capturée sur `sae-server` comporte notamment les sites `datamining.fr`, `webclient.fr` et l’alias local `datamining.sae.fr`. L’adresse et le nom envoyés par le client déterminent le choix du VirtualHost; pour HTTPS, SNI sélectionne le contexte TLS.

**Vérification et résultat.** Lors de la dernière exécution serveur, `apache2ctl configtest` a retourné `Syntax OK`, `apachectl -S` a affiché les hôtes déclarés, et deux requêtes HTTP (`/` et `/api/offers`) ont retourné 200 depuis le contexte de test. Ces preuves sont des requêtes précises, pas une vérification de toutes les routes ni du DNS public.

**HTTPS et statut.** Le certificat présenté porte le SAN `datamining.sae.fr`. Le contrôle strict échouait initialement depuis `sae-server` (curl 60), alors qu’il réussissait depuis `vbox`. Après comparaison de l’empreinte et installation du certificat public dans le magasin local de `sae-server`, curl strict affiche `SSL certificate verify ok` et reçoit HTTP 200 depuis les deux VM. L’avertissement de doublon de `update-ca-certificates --fresh` reste à investiguer, sans empêcher ces validations. `curl -k` demeure un diagnostic uniquement.

**Sites hébergés : HTTPS par site (ajout du 26/12/2026).** Le cahier des charges (§5) demande une « visibilité `https://` » et (§3.4) la sécurité par défaut. Jusqu'ici seul le site de la société était servi en TLS ; un site client répondait en clair sur le port 80. Le provisioning d'un hébergement produit maintenant **deux vhosts** : un `*:80` qui ne sert plus le site mais renvoie `Redirect permanent / https://<fqdn>/`, et un `*:443` qui sert le répertoire publié en TLS. Chaque site reçoit son **propre certificat auto-signé**, avec son nom dans le SAN, rangé sous `/etc/sae/tenant-tls/<compte>/` : répertoire `0700` root, **clé privée `0600` root**, certificat `0644` — Apache lit la clé en root au démarrage, aucun autre compte n'y accède. Un certificat qui ne couvre pas le nom du site est régénéré au passage suivant : un site recréé sous un autre label ne peut pas hériter d'un SAN faux. Le choix d'un certificat auto-signé, plutôt que d'une autorité publique, est assumé : le laboratoire n'a pas de domaine public ; en revanche le certificat est **par site**, donc un site ne peut pas se faire passer pour un autre. Aucun en-tête HSTS n'est envoyé — avec un certificat non signé par une autorité de confiance, une politique stricte enfermerait le navigateur du client hors du site. Le canari vérifie les trois propriétés qui, prises séparément, peuvent mentir : `301` de HTTP vers `https://<fqdn>/`, **succès** d'une requête HTTPS avec `--cacert <certificat du site>` (donc vérification de chaîne *et* de nom), et présence du marqueur dans la page servie en TLS. **Mesuré le 26/12/2026** sur `sae-server` (identifiants `9093/7019`, commit `b0ebd0c`, onze `PASS` puis `LIVE CANARIES COMPLETED`) : `301 → https://canari13-…-host.dataminer.sae.fr/` et certificat du site couvrant son nom, clé privée `0600` root.

**Sites hébergés : espace de sauvegarde par client (ajout du 26/12/2026).** Le cahier des charges demande un « espace de sauvegarde réservé » mis à jour quotidiennement et conservé six mois (§3.1), un accès du client à cet espace (§4.2) et sa réservation au moment du provisionnement (§4.3) ; la sauvegarde livrée jusqu'ici était **globale** (`/var/backups/sae/<date>`), donc sans espace ni accès client. Le provisioning d'un hébergement réserve désormais `/var/backups/sae/clients/<compte>`, **hors racine web** — Apache ne le sert pas et le compte d'hébergement ne peut pas l'atteindre — en `root:root 0755`, avec un compte système dédié `<compte>b` (`saec<client>s<service>b`) sans shell, dont le home *est* cet espace : les copies lui appartiennent, donc le quota de l'offre s'y applique réellement, et il dispose de son propre chroot SFTP (`ForceCommand internal-sftp -d /`) protégé par un **mot de passe initial distinct** de celui de l'hébergement. Le résultat du helper expose `backup_account`, `backup_path`, `backup_sftp_host`, `backup_sftp_path`, `backup_retention_days` (180) et, à la création, `backup_password` ; l'application les affiche une seule fois avec les autres identifiants et retire **toute** clé contenant `password` avant de persister la ressource (auparavant seule la clé exacte `password` était filtrée : `backup_password` serait resté en base). La réservation a lieu **avant** la création du site : un compte `…b` qui n'appartient pas à cet espace fait échouer la commande sans vhost, sans compte et sans secret à moitié provisionnés. Le quota de l'offre est **posé deux fois** (compte d'hébergement et compte de sauvegarde) et **relu** à chaque fois : `_apply_quota()` exécute `setquota` sur `espace_mo × 1024` blocs de 1 Kio, fait confirmer la limite par le noyau (`quotactl Q_GETQUOTA`), rejoue l'opération une fois après `quotasync` en purgeant d'abord l'enregistrement de l'uid, et **refuse** si la limite n'est pas établie — il ne l'annonce jamais sur la seule valeur de retour d'une commande. Ce garde-fou vient de mesures du 26/12/2026 sur `sae-server`, qui ont demandé quatre corrections successives, toutes dans l'outillage : (1) `quota -u` et `repquota` n'y relisent pas les limites (`/` est monté avec l'option `quota`, quotas journalisés) alors qu'une écriture réelle du compte est bien arrêtée à 52428800 octets — le noyau, lui, répond `51200/51200` ; (2) ces limites se comptent en **blocs de 1 Kio** (51200 pour 50 Mio), et non en octets : écrire 52428800 n'a aucun effet et comparer à cette valeur fait refuser un quota pourtant appliqué ; (3) `Q_SETQUOTA` avec `dqb_valid = 0` rend 0 **sans rien changer** — c'est la commande `setquota`, qui remplit ce masque, qui écrit ; (4) la relecture fiable est donc `quotactl Q_GETQUOTA`, et elle est acceptée dans les deux écritures de la même limite (51200 blocs ou 52428800 octets). Le canari juge de même les trois quotas (hébergement, espace de sauvegarde, boîte) sur cette lecture du noyau, et conserve `quotasync`/`repquota` en témoins secondaires. La sauvegarde quotidienne est un module séparé (`sae_provision/setup_server/client_backups.py`, cron `03:30`, après la sauvegarde globale de `03:00`) : `rsync -a --delete --chown=<compte>b:<compte>b` de `/var/www/sae/tenants/<compte>/` vers `<espace>/<AAAA-MM-JJ>/`, puis verrouillage en lecture seule (répertoires `0555`, fichiers `0440`) et lien `latest` ; la rétention ne purge que les instantanés du client concerné, et un compte sans espace réservé est ignoré plutôt que doté implicitement. Preuves automatisées hors hôte (150 tests verts au total) : `tests/provisioning/test_hosting_credentials.py` (17 tests, dont espace réservé hors racine web, quota du compte `…b`, refus d'un compte homonyme, réutilisation sans nouveau secret) et `tests/provisioning/test_client_backups.py` (10 tests : copie par client, lecture seule, `latest`, rétention 180 jours, purge d'instantanés non inscriptibles, aucune création implicite, cron/shim). Le canari `test-provisioning-live.py` étendu vérifie l'espace réel, le quota du compte `…b`, un `rsync` réel, les droits `0555/0440` de l'instantané et sa **relecture SFTP par le client** ; le nettoyage `nettoyer-canari.sh` retire les deux comptes, les deux blocs SFTP et l'espace, en purgeant aussi l'enregistrement de quota de l'uid supprimé.

### 4.3 Service DNS (BIND9) et résolution des noms

**Objectif.** Permettre de résoudre les noms des services du laboratoire et préparer une architecture où les noms peuvent correspondre aux VirtualHosts et certificats.

**Réalisation.** J’ai créé une configuration BIND9 pour une zone de laboratoire et j’en ai vérifié la syntaxe et la résolution dans la recette `UT-14`. Les commandes `named-checkconf` et `named-checkzone` ont réussi; `dig` interrogé explicitement sur `192.168.56.50` a renvoyé une réponse autoritative pour `dataminer.sae.fr`, avec l’adresse `192.168.56.50`. La recette rapporte aussi un serveur DNS à l’écoute sur `127.0.0.1` et le réseau host-only, sans écoute sur l’interface NAT. Le suivi détaillé se trouve dans [`SUIVI_PROVISIONNEMENT_REEL.csv`](tests-manuels/SUIVI_PROVISIONNEMENT_REEL.csv), ligne `UT-14`.

**Distinction avec l’essai TLS.** Le nom `datamining.sae.fr` utilisé pour HTTPS sur `sae-server` (`100.64.0.4`) était résolu par une entrée `/etc/hosts` sur la VM cliente; cet essai-là ne passait pas par BIND9. La configuration BIND testée concerne un autre nom (`dataminer.sae.fr`) et un autre réseau (host-only, `192.168.56.50`). Les deux preuves ne doivent donc pas être confondues. La recette BIND valide une zone privée de laboratoire, pas le DNS public ni l’enregistrement auprès d’un registrar; le code de commande n’effectue pas ces opérations externes.

### 4.4 SGBD MariaDB et outil d’administration choisi

**Choix initial.** Le sujet propose MySQL ou PostgreSQL comme choix de SGBD. J’ai retenu MariaDB, compatible avec le pilote MySQL utilisé par l’application. Le schéma et les migrations sont écrits pour MariaDB/MySQL, l’application se connecte avec PDO, et les scripts serveur du dépôt prévoient phpMyAdmin. Les clients MariaDB/PostgreSQL du preseed client sont des outils distincts et ne rendent pas, à eux seuls, le backend compatible avec ces deux moteurs.

**Catalogue livré.** Le seed contient les onze références du cahier §4.1 plus le mailing par lot (`mail-lot`) : `hw-s`, `hw-l`, `hw-x`, `hw-xl`, `hw-xxl` (10/50/100/500/1000 Mo, 3/10/30/100/200 boîtes, 5/10/20/50/100 € HT), `sgbd-msql`, `sgbd-pgsql`, `sd-s`, `sd-l`, `sd-x`, `domaine`. Les identifiants historiques `m` et `xxl` sont repris par `hw-x` et `hw-xxl` (migration `2026-12-26-hw-offers`).

**Ajout du 26/12/2026 — le moteur devient un choix de configuration.** Pour ne pas figer le projet sur un DSN `mysql:`, l’accès aux données passe désormais par un **pseudo-ORM maison** (§4.6.1) et par la variable `DB_DRIVER` :
- `DB_DRIVER=mysql` (défaut) : DSN `mysql:`, port 3306, schéma `back/config/database.sql` ;
- `DB_DRIVER=pgsql` (alias `postgres`, `postgresql`) : DSN `pgsql:`, port 5432, schéma équivalent `back/config/database.pgsql.sql` (mêmes 13 tables, mêmes colonnes, mêmes données de démonstration).

Le moteur ne change donc plus le code : échappement des identifiants (`` `col` `` / `"col"`), pagination, `LIMIT/OFFSET`, `INSERT … RETURNING` au lieu de `lastInsertId()` et expressions de date (`DATE_FORMAT`/`DATE_TRUNC`, `YEAR`/`EXTRACT`, `DATEDIFF`/soustraction de dates) sont choisis par le dialecte actif.

**Ce qui est prouvé, et ce qui ne l’est pas.** Les tests unitaires vérifient le SQL produit pour les deux moteurs et la parité des deux schémas sans aucune connexion : `QueryBuilderTest` (58 assertions), `SchemaParityTest` (26 assertions, échec si une colonne n’existe que d’un côté), `SgbdTest` (145 assertions). Le **provisionnement physique des bases clientes** couvre lui aussi les deux moteurs : le plan envoyé au helper `sae_provision` porte `engine: "mysql"` ou `engine: "pgsql"`, et le helper crée la base et le compte avec `mariadb`/`mysql` d’un côté, `psql` de l’autre (rôle, base, `GRANT ALL PRIVILEGES ON DATABASE`, `GRANT ALL ON SCHEMA public`), de façon rejouable. Enfin, l’agent n’a **pas** exécuté l’application sur une instance PostgreSQL réelle (aucun serveur PostgreSQL ni client PHP natif dans son environnement) : la compatibilité PostgreSQL est établie au niveau du code, du schéma et des tests de génération SQL ; la preuve d’exécution système se produit sur le labo avec `sudo tests/provisioning/lab/verifier_sgbd.sh --activer-config`, qui crée et vérifie les deux bases puis nettoie. phpMyAdmin reste l’outil d’administration de MariaDB ; les bases PostgreSQL se supervisent avec `psql`.

**Vérification dans le dépôt.** Le code PDO, le schéma versionné, les migrations et les scripts d’installation sont présents. Des résultats de tests de base sont rapportés, mais ils ne prouvent pas que phpMyAdmin soit installé et accessible sur chaque VM. Le nombre de tables peut varier selon les migrations appliquées à une base préexistante.

**Vérification communiquée sur `vbox` (poste client).** Le contrôle transmis indique que PostgreSQL et phpPgAdmin ne sont pas installés sur cette VM : `systemctl is-active postgresql` renvoie `inactive`, l’utilisateur système `postgres` est absent, et `/usr/share/phppgadmin` n’existe pas. La liste de pilotes PDO retournée par le PHP local est vide. Ce résultat concerne `vbox` seulement; il ne décrit pas l’état de `sae-server` ni ne contredit le choix MariaDB de l’application. PostgreSQL/phpPgAdmin ne sont pas nécessaires à la configuration retenue. Références : `BASE_DE_DONNEES.md` et `PRESEED_SERVER.md`.

### 4.5 Base de données métier DataMining

Dans mon projet, la base `datamining` est construite par défaut avec MariaDB/MySQL (13 tables InnoDB, `utf8mb4`). Un schéma PostgreSQL équivalent est versionné (`config/database.pgsql.sql`, mêmes 13 tables et mêmes colonnes) : le choix du moteur, la parité des schémas et le pseudo-ORM qui porte les deux sont détaillés aux sections 4.6.1 et 4.6.2. Le détail de l’architecture, des types, des clés, des relations et des requêtes se trouve dans la note [`BASE_DE_DONNEES.md`](../cahier-des-charges/docs/BASE_DE_DONNEES.md); l’annexe E de ce rapport décrit chaque table champ par champ.

| Table | Rôle dans l’application | Clés et relations principales |
|---|---|---|
| `clients` | Comptes clients et coordonnées | Clé `id`; parent des commandes, services, domaines, factures et notifications |
| `offres` | Catalogue et tarifs HT | Clé textuelle `id`; période, prix décimal, type et quotas; les références d’offre dans les tables enfants ne sont pas des FK |
| `commandes` | Référence, état et totaux de commande | `client_id` référence `clients`; montants HT/TTC en `DECIMAL` |
| `commande_lignes` | Offres, quantités, prix et options figés à la commande | `commande_id` référence `commandes`; `offre_id` est une référence logique sans FK |
| `services` | Services applicatifs associés au client | `client_id` référence `clients`; `ressource` contient des données JSON; `offre_id` sans FK |
| `domaines` | Noms de domaine et renouvellement enregistré | `client_id` référence `clients`; unicité de `(nom, extension)` |
| `factures` | Montants, dates, échéance, état et rappels | `client_id` référence `clients`; `commande_id` nullable sans FK |
| `facture_lignes` | Détail facturé : un service, une quantité, une période | `facture_id` référence `factures`; `periode` et `duree_mois` distinguent l’abonnement mensuel du domaine annuel; `offre_id` sans FK |
| `avoirs` | Avoirs rattachés à une facture | `facture_id` référence `factures` |
| `client_notifications` | Messages affichés dans l’espace client | `client_id` référence `clients`; leur présence ne signifie pas un e-mail envoyé |
| `admin_audit_log` | Journal des opérations d’administration | Identifiant d’acteur et détails JSON; pas de FK vers l’acteur |
| `admin_campaign_controls` | État de blocage d’une campagne | `campaign_id` unique; suivi applicatif, sans transport d’e-mail |
| `pages_recherche` | Index des pages proposées par la recherche | `label` unique; mots-clés et cible du site |

Le DDL déclare huit clés étrangères. Il ne crée pas de tables séparées pour les boîtes mail, les sauvegardes ou les bases des clients; certaines informations de service sont décrites dans `services.ressource`, et les opérations système correspondantes restent distinctes des données applicatives. Les résultats de tests de commandes et factures sont rapportés dans la matrice; ils ne constituent pas une validation de chaque table ni de toutes les bases déployées.

### 4.6 Application PHP — interface avec la base de données (MySQL/MariaDB et PostgreSQL)

**Objectif.** Relier les pages du client et de l’administration aux règles métier et aux données, tout en respectant l’architecture MVC maison imposée sans framework applicatif.

**Architecture réalisée.** Apache transmet les requêtes au point d’entrée PHP. Le routeur associe chemins et méthodes aux contrôleurs; les contrôleurs valident l’accès et orchestrent les opérations, les modèles/services portent les traitements réutilisables et PDO communique avec le moteur configuré (MariaDB/MySQL ou PostgreSQL) à travers le pseudo-ORM décrit ci-dessous. Les pages publiques et vues sont rendues par templates PHP; les routes API répondent en JSON aux interactions JavaScript. Les migrations et le DDL versionnent la structure.

**Fonctions couvertes.** Le code comprend catalogue, authentification/session, espace client, panier, commandes, facturation PDF, vues d’administration, audit et centre de notifications. Les factures sont produites via TCPDF ou un chemin de repli limité selon la configuration. Le paiement est simulé. Les notifications peuvent être enregistrées en base et consultées dans l’application; elles ne déclenchent pas de courriel SMTP actuellement.

**Contrôles et tests.** Le dépôt fournit des tests d’API, d’intégration/contrat, de provisioning et des recettes navigateur. La matrice compile plusieurs générations et environnements; une partie des essais d’administration est mockée : la suite ADMIN charge `projet/front/admin/index.html` (copie générée des vues PHP par `tests/browser/generer_admin_statique.py`) et simule `/api/admin/*` par des fixtures. Les résultats rapportés doivent donc être associés à leur date, commit et nature de test, pas considérés comme une validation globale du HEAD courant.

**Limites et qualité.** L’audit identifie une séparation MVC perfectible, du SQL encore directement présent dans certains contrôleurs et des effets système qui restent simulés ou limités. `Provisionner` peut inscrire un service applicatif en base sans constituer à lui seul la création effective d’un compte Linux, d’un VirtualHost, d’un DNS, d’une boîte mail ou d’une sauvegarde. Les interfaces et parcours sont détaillés en section 4.13; l’architecture et le modèle sont exposés en section 4.12.

### 4.6.1 Pseudo-ORM maison — ce qui a été créé

**Définition.** Un ORM (*Object-Relational Mapper*) est une couche qui fait correspondre les tables d’une base relationnelle à des objets du langage applicatif, et qui fabrique le SQL à partir d’appels de méthodes plutôt qu’à partir de chaînes écrites à la main. Un ORM complet gère relations, migrations et chargement paresseux. Le terme **pseudo-ORM** désigne ici une version volontairement minimale : elle automatise la construction, la liaison des paramètres et le dialecte des requêtes sur les opérations courantes, mais **ne fait pas** de mapping objet complet ni de relations automatiques. Les requêtes métier complexes restent du SQL explicite, écrit dans les modèles.

**Pourquoi l’écrire, et pourquoi « maison ».** Deux contraintes se rejoignent. D’une part le cahier des charges impose un développement **sans framework applicatif** : on ne peut pas importer Doctrine ou Eloquent. D’autre part l’ajout de PostgreSQL (section 4.4) rendait intenable la duplication : chaque requête écrite deux fois, une par moteur, avec un risque de divergence à chaque évolution. Le pseudo-ORM centralise ce qui dépend du moteur — échappement des identifiants, pagination, expressions de date, `RETURNING` — en un seul endroit, et laisse le reste du code inchangé. C’est aussi un choix pédagogique : le SQL reste visible et relisible, au lieu d’être masqué par une boîte noire.

**Pièces créées.** Quatre classes dans `projet/back/app/Core/`, plus un service de catalogue :

| Fichier | Rôle | Points concrets |
|---|---|---|
| `Core/Dialect.php` | Décrit un moteur : ce qui change d’un SGBD à l’autre | `SUPPORTED = ['mysql','pgsql']`; `defaultPort()` (3306/5432); `quoteIdentifier()` (`` `col` `` / `"col"`); `limitOffset()` (`LIMIT n OFFSET m`); `supportsReturning()`; `currentDatabaseSql()` (`DATABASE()` / `current_database()`); `monthBounds()`; `columnOrKeyword()` (une colonne ou un mot-clé comme `CURRENT_DATE`); `yearExpr()` (`YEAR(col)` / `EXTRACT(YEAR …)`); `daysBetween()` (`DATEDIFF(a,b)` / `(a::date - b::date)`); `tablesCatalog()` (`information_schema` lu différemment selon le moteur) |
| `Core/QueryBuilder.php` | Construit une requête paramétrée | `table()`, `select()`, `where()` (condition + paramètres liés), `whereEquals()` (critères nommés), `orderBy()` (colonne validée), `limit()`, puis `toSelect()` / `toInsert()` / `toUpdate()` / `toDelete()` qui renvoient `[sql, params]` |
| `Core/Database.php` | Point d’accès PDO unique et opérations transverses | `driver()` et `dsn()` construits depuis `DB_DRIVER` ; `instance()` (PDO partagé, options d’erreur et d’encodage); `quote()` ; `queryBuilder()` ; `insertGetId()` (dernier identifiant via `lastInsertId()` **ou** `INSERT … RETURNING` selon le moteur) ; `upsert()` (repli portable à la place de `ON DUPLICATE KEY UPDATE`, absent de PostgreSQL) |
| `Core/Model.php` | Classe mère des modèles applicatifs | `find()`, `all()`, `where()`, `create()`, `update()`, `delete()` passent tous par `QueryBuilder` ; `query()` reste disponible pour le SQL métier explicite. Sept modèles en héritent : `Client`, `Commande`, `Facture`, `Avoir`, `Domaine`, `Offre`, `Service`. |
| `Services/Sgbd.php` | Rappelle quel moteur chaque offre du catalogue vend | `offers()`, `engineForOffer()`, `isCatalogOffer()`, `catalogOffersFor()`, `normalize()`, `label()`, `provisionable()` / `provisionableMap()` (MySQL et PostgreSQL provisionnables côté labo) |

**Garde-fous.** Les noms de tables et de colonnes ne sont jamais concaténés depuis une entrée utilisateur : ils passent par `quoteIdentifier()`, qui n’accepte que `[A-Za-z_][A-Za-z0-9_]*` et lève une exception sinon. Les valeurs sont **toujours** liées (`?`) et jamais interpolées. Un `UPDATE` ou un `DELETE` sans clause `WHERE` est refusé par le constructeur : l’erreur est levée à la construction, pas au moment de l’exécution en production. Le tri (`orderBy`) est validé de la même façon, ce qui ferme l’injection par `ORDER BY` que les tests de sécurité vérifient.

**Usage réel (extrait).** L’ajout d’un service commandé s’écrit désormais de la même manière sur les deux moteurs :

```php
// Provisionner.php — création d’un service commandé, via le modèle Service
$id = $this->serviceModel->create([
    'client_id' => $clientId,
    'offre_id'  => $offre['id'],        // « sgbd-msql » ou « sgbd-pgsql »
    'nom'       => $nom,
    'ressource' => json_encode($ressource, JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES),
    'statut'    => $systemMode ? 'en_attente' : 'actif',
    'renouvellement' => $renouvellement,
]);
```

`Model::create()` appelle `Database::insertGetId()` : sur MySQL l’identifiant vient de `lastInsertId()`, sur PostgreSQL de `INSERT … RETURNING id`.

**Lecture filtrée (extrait).** Une même construction renvoie le SQL et ses paramètres, prêts pour `prepare()`/`execute()` :

```php
[$sql, $params] = Database::queryBuilder('offres')
    ->where('type = ?', ['base'])
    ->orderBy('prix_ht', 'ASC')
    ->toSelect();
```

**Ce que la bascule a réellement changé dans le code existant.** Les requêtes de l’administration qui dépendaient de fonctions MySQL ont été portées : bornes du mois pour les statistiques (`monthBounds`), extraction de l’année (`yearExpr`), ancienneté des factures (`daysBetween`), nom de la base courante (`currentDatabaseSql`) et inventaire des tables (`tablesCatalog`). `Database::upsert()` remplace `ON DUPLICATE KEY UPDATE` là où le code en avait besoin (par exemple le blocage d’une campagne dans `admin_campaign_controls`), en restant portable. L’amorçage du catalogue et la migration des offres `SGBD-MSQL` / `SGBD-PGSQL` ne sont pas des appels PHP mais deux jeux SQL parallèles, `config/database.sql` et `config/database.pgsql.sql` (plus `config/migrations/`, avec une variante `.pgsql.sql`) ; la migration legacy est écrite pour être rejouable sans doublon, ce que le cas SGBD-05 vérifie. Le détail des offres est en section 4.5.

**Vérifications.** Le lanceur `php projet/back/tests/run.php` exécute **374 assertions sur la base de recette** (349 hors base, `IntegrationTest` se limitant alors à ses 10 contrôles sans connexion) et les passe toutes, dont `QueryBuilderTest` 58/58 (SQL produit, échappement des identifiants, `LIMIT/OFFSET`, refus des `UPDATE`/`DELETE` sans `WHERE`, `RETURNING`), `SchemaParityTest` 26/26 (les deux DDL doivent déclarer exactement les mêmes tables et colonnes) et `SgbdTest` 145/145 (catalogue du cahier §4.1, moteur par offre, capacités de provisionnement par moteur, application effective des migrations par `test_all.sh`). Dernière exécution complète (26/12/2026, `./test_all.sh` sur `sae-server`) : 65 fichiers PHP vérifiés, **374/374** côté PHP (dont `HostingCredentialsTest` 29/29 et `IntegrationTest` 35/35), **128/128** côté API, **74 tests** de provisionnement, pages admin à jour — « étapes exécutées : 5, étapes en échec : 0 ». Côté provisioning, `python3 -m unittest discover -s tests/provisioning` exécute **84 tests** et les passe tous (74 lors du run du 26/12, plus 8 tests d'identité de labo du canari réel ajoutés ensuite), dont la création PostgreSQL simulée : rôle (`CREATE ROLE`/`ALTER ROLE`), test d’existence dans `pg_database`, `CREATE DATABASE … OWNER … ENCODING 'UTF8'`, `GRANT` sur la base et sur le schéma `public`, mot de passe conservé au rejeu, et absence de tout client MySQL sur ce chemin. Les tests de ces trois classes s’exécutent **sans connexion à une base** : ils valident la génération SQL et la parité des schémas, pas le comportement d’un serveur réel.

La déclinaison moteur par moteur (syntaxes, configuration, ce qui est vérifié et ce qui ne l’est pas) est détaillée en **§4.6.2**.

**Limites assumées.** (1) Pas de relations automatiques, d’`eager loading`, de migrations automatiques ni de gestion de transactions imbriquées : ce n’est pas un ORM complet. (2) Les requêtes complexes restent en SQL explicite ; elles doivent rester dans le sous-ensemble commun aux deux moteurs, ce qui est une contrainte de relecture et non une garantie du code. (3) Le SQL métier n’est pas vérifié par un analyseur : une requête PostgreSQL invalide ne serait détectée qu’à l’exécution. (4) Le provisionnement physique des bases clientes couvre les deux moteurs, mais les outils de développement du dépôt (`deploy.sh --seed-sql`, `tests/sql/run.sh`, 36 contrôles SQL) restent branchés sur le client MariaDB. (5) Aucune recette complète n’a été faite sur une instance PostgreSQL réelle : la compatibilité est établie par le code, le schéma et les tests de génération, et la preuve d’exécution système reste à joindre via `tests/provisioning/lab/verifier_sgbd.sh`. Ces limites sont reprises dans l’audit de conformité.

### 4.6.2 Prise en charge des deux SGBD (MySQL/MariaDB et PostgreSQL)

**Principe.** Il n’existe qu’**une seule base de code** : mêmes contrôleurs, mêmes modèles, mêmes routes, mêmes règles métier. Le moteur est une donnée de configuration lue par `Core/Database`, et tout ce qui dépend du moteur est isolé dans `Core/Dialect` (§4.6.1). Le cahier des charges cite « MySQL ou PostgreSQL » ; le projet répond donc aux deux, avec deux schémas versionnés, plutôt que de simuler l’un des deux.

**Choix du moteur.** Par variables d’environnement, sans modification de code :

```bash
# MariaDB/MySQL (défaut)
DB_DRIVER=mysql DB_HOST=127.0.0.1 DB_PORT=3306 ./test_all.sh --init-db
# PostgreSQL
DB_DRIVER=pgsql DB_HOST=127.0.0.1 DB_PORT=5432 ./test_all.sh --init-db
```

`DB_DRIVER` accepte `mysql` (défaut) et `pgsql` (alias `postgres`, `postgresql`) ; `DB_PORT` prend 3306 ou 5432 par défaut ; `./test_all.sh --init-db` importe le bon schéma (`config/database.sql` ou `config/database.pgsql.sql`) avec `mysql` ou `psql` (`PSQL_BIN`), **puis applique `config/migrations/`** dans l’ordre des noms de fichiers, en ne retenant que le dialecte du moteur (`*.sql` hors `*.pgsql.sql`, ou `*.pgsql.sql`). Sur une base déjà initialisée, `./test_all.sh --migrate` rejoue les seules migrations. Toutes étant idempotentes (upsert, `CREATE TABLE IF NOT EXISTS`, `UPDATE` conditionnel), cette étape remet une base de recette ancienne au catalogue courant — offre `base` supprimée, `hw-*` et `sgbd-*` présentes — sans repartir de zéro ni perdre les données clients. Le contrôle PHP correspondant est `SgbdTest::testApplicationMigrations()` : il échoue si `--init-db` n’enchaîne plus l’import et les migrations.

**Ce qui diffère, et où c’est traité.**

| Point technique | MySQL/MariaDB | PostgreSQL | Traitement et preuve |
|---|---|---|---|
| DSN et port par défaut | `mysql:host=…;port=3306;dbname=…;charset=utf8mb4` (ou `unix_socket` si `DB_SOCKET`) | `pgsql:host=…;port=5432;dbname=…` | `Database::dsn()`, `Database::driver()` et `Dialect::defaultPort()` |
| Échappement des identifiants | `` `colonne` `` | `"colonne"` | `Dialect::quoteIdentifier()` : nom validé par expression régulière, exception sinon |
| Pagination | `LIMIT n OFFSET m` | `LIMIT n OFFSET m` | `Dialect::limitOffset()` (centralisé, jamais concaténé) |
| Identifiant d’une insertion | `lastInsertId()` | `INSERT … RETURNING id` | `Database::insertGetId()` ; `Model::create()` en hérite |
| Upsert | `ON DUPLICATE KEY UPDATE` | `ON CONFLICT … DO UPDATE` | **Interdit dans les modèles** : `Database::upsert()` fait lecture puis écriture, portable |
| Bornes du mois (statistiques) | `DATE_FORMAT` | `date_trunc` / `to_char` | `Dialect::monthBounds()` |
| Année d’une date | `YEAR(col)` | `EXTRACT(YEAR FROM col)` | `Dialect::yearExpr()` |
| Ancienneté d’une facture | `DATEDIFF(a, b)` | `a::date - b::date` | `Dialect::daysBetween()` |
| Base courante | `DATABASE()` | `current_database()` | `Dialect::currentDatabaseSql()` |
| Catalogue des tables | `information_schema.tables` | `pg_class`/`pg_namespace` + `pg_total_relation_size` et `pg_indexes_size` | `Dialect::tablesCatalog()`, mêmes clés de sortie (`table_name`, `table_rows`, `data_length`, `index_length`) |
| Colonnes JSON | `JSON` | `JSONB` | Décodage applicatif identique par `json_decode()`, aucune requête JSON propriétaire |
| DDL et données de démonstration | `config/database.sql` | `config/database.pgsql.sql` | 13 tables et mêmes colonnes (contrôlé par `SchemaParityTest`) ; mêmes données de démonstration écrites dans les deux scripts |
| Migrations | `2026-12-26-*.sql` | `2026-12-26-*.pgsql.sql` | Deux variantes quand la syntaxe diffère (`INSERT … ON CONFLICT`, `ON DUPLICATE KEY`) |
| Bases clientes (provisionnement) | `mariadb`/`mysql` (`CREATE DATABASE`, `CREATE USER`, `GRANT`) | `psql` sous le compte `postgres` (rôle, `CREATE DATABASE … OWNER`, `GRANT` base et schéma `public`) | `sae_provision/customer_resources.py` ; recette `tests/provisioning/lab/verifier_sgbd.sh` |

**Ce qui est identique.** Les modèles (`find`, `all`, `where`, `create`, `update`, `delete`), les contrôleurs, les routes API, le panier, la facturation, l’administration et les règles métier ne contiennent aucune branche par moteur : elles appellent le pseudo-ORM. Les tests d’API et d’intégration s’exécutent avec la même base de cas sur le moteur configuré.

**Ce qui est vérifié, moteur par moteur.**

| Contrôle | MySQL/MariaDB | PostgreSQL | Nature |
|---|---|---|---|
| SQL généré (échappement, `LIMIT/OFFSET`, refus `UPDATE`/`DELETE` sans `WHERE`, `RETURNING`) | oui | oui | `QueryBuilderTest`, 58 assertions, **sans base** |
| Parité des deux DDL (tables, colonnes) | oui | oui | `SchemaParityTest`, 26 assertions, **sans base** |
| Catalogue, moteur par offre, capacités de provisionnement | oui | oui | `SgbdTest`, 145 assertions, **sans base** |
| Création d’une base cliente (rôle, base, `GRANT`, idempotence) | oui | oui | `tests/provisioning` (84 tests, runner simulé) |
| Recette applicative des SGBD vendus (catalogue, une base par service, supervision admin, migration legacy) | oui | **non** | SGBD-01 à SGBD-05, exécutés le 26/12/2026 sur `sae-server` en schémas jetables MySQL |
| Recette complète de l’application sur une instance réelle | oui (recettes rapportées) | **non** | Aucun serveur PostgreSQL dans l’environnement de l’agent |

**Limites assumées.** (1) La prise en charge PostgreSQL est établie par le code, les deux schémas, la parité et le SQL généré ; elle n’a pas été validée par une exécution complète de l’application sur une instance PostgreSQL, faute d’un tel serveur dans l’environnement de travail — la recette système à joindre est `sudo tests/provisioning/lab/verifier_sgbd.sh --activer-config`. (2) Les outils de développement du dépôt (`tests/sql/run.sh` et ses 36 contrôles, `deploy.sh --seed-sql`) restent branchés sur le client MariaDB. (3) Les requêtes métier écrites en SQL explicite dans les modèles doivent rester dans le sous-ensemble commun aux deux moteurs : c’est une contrainte de relecture, pas une garantie automatique. (4) phpMyAdmin administre MariaDB ; PostgreSQL s’administre en `psql`.

### 4.7 Service mail — Postfix / Dovecot

**Objectif.** Déployer un service de laboratoire permettant d’étudier la soumission SMTP et l’accès aux boîtes par IMAP/POP, et de tester les clients de messagerie.

**Pile déclarée.** Les scripts de configuration serveur citent Postfix comme MTA et Dovecot comme service d’accès aux boîtes; Thunderbird est présent dans le scénario client. Les paramètres TLS, noms utilisés, certificats et ports doivent être considérés par service : une exception IMAP sur 143 ne vaut pas automatiquement pour SMTP submission sur 587.

**Recettes documentées.** Les rapports décrivent un test Thunderbird vers une boîte locale, des empreintes TLS comparées côté Postfix/Dovecot et des échanges SMTP/IMAP. L’utilisateur a confirmé le retour du dossier Sent après changement de destination depuis `Local Folders` vers le dossier du compte. Les tests n’attestent pas une livraison Internet, une réputation de domaine ou une disponibilité continue.

**Statut applicatif et limites.** Depuis le 26/12/2026, une commande d'espace web **crée réellement** les boîtes prévues par l'offre (autant que `offres.courriels`) en mode `system` : compte système, `Maildir`, mot de passe initial, quota. Ce qui reste faux serait de dire que le centre de notification client envoie des courriels : il enregistre des notifications internes (§4.8). L'activation effective de Postfix/Dovecot dépend de la VM ; sur l'hôte de labo, elle est mesurée et non supposée (session IMAP sur 993, soumission authentifiée sur 587). La validation TLS stricte et la recette finale Thunderbird gardent leurs réserves documentées (`RAPPORT_INCIDENTS_THUNDERBIRD_SMTP.md`, `NOTE_CERTIFICAT_TLS_THUNDERBIRD.md`). Le détail des mécanismes de quota, des preuves et des limites est en §4.7.1.

### 4.7.1 Messagerie et quotas — réalisation, contrôles et preuves

Cette sous-section détaille la partie « mails et quotas » du cahier des charges (§4.7 : message ≤ 5 Mo, boîte ≤ 1 Go, espace disque selon l'offre) : ce qui est réellement configuré, ce qui est réellement créé par une commande, ce qui a été mesuré, et ce qui reste hors preuve.

**Deux quotas distincts, souvent confondus.** Le projet applique deux limites de nature différente, et il faut les tenir séparées pour lire correctement les résultats :

| Limite | Mécanisme | Valeur appliquée | Défini dans |
|---|---|---|---|
| Taille d'un **message** SMTP | Postfix `message_size_limit` | `5242880` octets (5 MiB) | `sae_provision/setup_server/mail.py` |
| Stockage d'une **boîte**, vue IMAP | plugin Dovecot `quota`, `quota_rule = *:storage=1G` | 1 GiB par boîte | `sae_provision/setup_server/mail.py` |
| Stockage d'une **boîte**, vue système | `setquota -u <compte> 1024 MiB` souple **et** strict sur `/` | 1024 MiB par boîte | `sae_provision/customer_resources.py` (`provision_mailbox`, `quota_mb = 1024`) |
| **Espace web** d'un hébergement | `setquota -u <compte>` = `espace_mo` de l'offre × 1024 blocs, plus un fichier `.quota` (0600) pour l'audit | 10 à 1000 Mo selon l'offre | `provision_hosting`, catalogue `offres.espace_mo` |
| **Activation** des quotas | racine ext4 montée `usrquota,grpquota`, unité `sae-quota.service` (`quotacheck -cugm` puis `quotaon -av`) | — | `sae_provision/setup_server/quotas.py` |

Les deux murs de la boîte (Dovecot 1 GiB et système 1024 MiB) valent la même quantité : si l'un des deux change, l'autre doit suivre, sinon la boîte se remplit jusqu'à la limite la plus basse sans que l'interface IMAP l'annonce. Ce point est explicite ici parce qu'il n'est pas détectable par un test unitaire.

**Ce qu'une commande crée réellement.** En mode `system`, `Provisionner.php` construit un plan de provisioning : un ordre `hosting` (quota = `espace_mo` de l'offre) et, pour chaque boîte prévue par l'offre (`offres.courriels` : 3, 10, 30, 100 ou 200 selon HW-S…HW-XXL), un ordre `mailbox` avec `mailbox_index` de 1 à N et `quota_mb = 1024`. Le helper root crée alors le compte système `saec<client>s<service>m<index>` (shell `/usr/sbin/nologin`, home `/var/mail/sae/<compte>` en 0700), l'arborescence `Maildir/{cur,new,tmp}` en 0700, un mot de passe aléatoire de 32 caractères posé par `chpasswd` **en entrée standard** (jamais en argument, jamais journalisé), puis applique `setquota` sur `/`. Le mot de passe n'est pas écrit sur le disque : il est renvoyé une seule fois dans la réponse du helper, qui supprime au passage les fichiers en clair laissés par les versions antérieures. La réinitialisation passe par l'endpoint dédié `/mailboxes/{service_id}/{mailbox_index}/reset-password`, qui vérifie d'abord que le compte et son `Maildir` sont bien ceux attendus avant de changer le mot de passe.

**Côté serveurs.** Postfix sert le MTA local (`mydestination` inclut la zone du labo, `home_mailbox = Maildir/`) et expose une soumission authentifiée sur le port 587 (`submission/inet`, SASL délégué à Dovecot via `/var/spool/postfix/private/auth`, `smtpd_tls_auth_only = yes`). Dovecot expose IMAP et POP3, avec `ssl = required`, `disable_plaintext_auth = yes` et `auth_mechanisms = plain login` : un client ne peut pas s'authentifier en clair. Les certificats utilisés sont ceux du laboratoire (snakeoil), donc la preuve porte sur l'authentification et le chiffrement, pas sur une chaîne de confiance publique.

**Ce qui a été mesuré sur l'hôte de labo.** Le canari `test-provisioning-live.py` (hôte `sae-server`, profil `SAE_LAB_MODE=shared`) a produit lors du run final du 26/12/2026 (identifiants `9091/7017`, commit `975f7f6`) huit `PASS` successifs puis `LIVE CANARIES COMPLETED` :

| Contrôle | Preuve observée |
|---|---|
| Quotas utilisateurs actifs sur `/` | `quotaon -p -u /` contient `is on` ; un quota non actif fait refuser le canari **avant** toute création |
| Espace web : quota de l'offre appliqué | lecture du noyau (`quotactl Q_GETQUOTA`) : limites souple **et** stricte = `51200` blocs de 1 Kio (= 50 Mo) ; `quota -u` et `repquota` sont muets sur cet hôte, d'où cette source |
| Boîte : structure et identité | `Maildir/new` présent, adresse `<compte>@dataminer.sae.fr` conforme, mot de passe réellement haché dans `/etc/shadow` (le hachage n'est jamais lu ni affiché) |
| Boîte : aucun secret en clair | absence de `<compte>.mail.json` dans le dépôt root ; un fichier présent est traité comme un échec |
| Boîte : accès réel en IMAP | session authentifiée en TLS implicite sur 993 avec le mot de passe initial |
| Boîte : authentification d'envoi | authentification SMTP sur la soumission 587, mécanisme SASL servi par Dovecot |
| Boîte : quota réellement refusé | écriture de 1 Mio acceptée, écriture de 60 Mio refusée par le quota, fichier resté sous la limite ; le noyau accompagne le refus par `sda1: write failed, user block limit reached.` et le fichier de sonde est supprimé |

Ces mesures complètent, sans les remplacer, les contrôles statiques et unitaires déjà versionnés : `tests/provisioning/test_server_service_acceptance.py` vérifie la déclaration Dovecot 1 GiB, la limite Postfix 5 MiB et le bootstrap des quotas (`usrquota`, `grpquota`, `quotacheck -cugm`, `quotaon -av`) ; `tests/provisioning/test_hosting_credentials.py` vérifie que `setquota` reçoit bien `espace_mo × 1024` blocs et que le mot de passe n'est jamais persisté. Les cas MAIL-04 (quota runtime 1 GiB), MAIL-05 (limite SMTP 5 MiB) et MAIL-08 (boîte réelle sur les services de l'hôte) du plan de tests manuels sont couverts respectivement par l'image mail jetable et par le canari.

**Défauts réels trouvés en cherchant cette preuve.** Trois corrections ont porté sur le produit, pas sur les tests. (1) Deux canaris successifs pouvaient se voir attribuer le même mot de passe : le helper relisait le secret stocké sans vérifier à quel compte il appartenait, si bien qu'un secret laissé par un canari interrompu servait de mot de passe au suivant ; il compare désormais les deux et refuse explicitement de prêter le mot de passe d'un client à un autre. (2) La racine des boîtes `/var/mail/sae` était créée en 0750 `root:root` : le titulaire, uid non privilégié absent du groupe `root`, ne pouvait pas traverser la racine partagée pour atteindre **sa propre** boîte, alors que le compte, le `Maildir` et Dovecot semblaient corrects vus de root ; elle est maintenant en 0755 `root:root`, les boîtes restant en 0700 `user:user`, et le spool système `/var/mail` n'est jamais modifié. (3) Une clé de politique présente mais à `null` (`mail_root`) faisait construire des chemins `None/...` silencieusement faux : les clés absentes, vides **ou** nulles retombent désormais sur leur défaut, des deux côtés (helper et canari).

**Limites et réserves, à ne pas confondre avec des preuves.** La réception d'un message depuis Internet, la réputation du domaine et SPF/DKIM/DMARC ne sont pas démontrés : la preuve s'arrête à la soumission authentifiée et à l'accès IMAP sur l'hôte de labo. L'offre `mail-lot` (envoi par blocs de 1000) n'est pas provisionnée localement, le provisioning local refusant explicitement les ressources confiées à un fournisseur externe. Rien n'automatise la suppression d'une boîte ni la libération de son quota : le nettoyage d'un canari est un geste d'exploitant explicite (`nettoyer-canari.sh <compte> --apply`), par conception. Le quota est appliqué **par uid** : il protège chaque boîte et chaque espace web, pas la somme consommée par un client. Enfin, l'activation des quotas suppose une racine ext4 ; sur un autre système de fichiers, le bootstrap le signale et les canaris refusent de démarrer plutôt que de créer des ressources sans quota.

### 4.8 Envoi automatique de mails et tâches planifiées

**Exigence cible.** Des relances d’impayés ou notifications périodiques pourraient être déclenchées par un ordonnanceur (cron ou worker), qui sélectionne les échéances, évite les doublons, enregistre les tentatives et transmet les messages par SMTP.

**État réellement livré.** Les audits du dépôt indiquent qu’aucune tâche cron/worker applicative n’automatise actuellement les relances au-delà d’un mois. Les opérations d’administration peuvent enregistrer une relance ou une notification; le backend signale un mode journal seul lorsqu’aucun transport n’est configuré. Le centre de notifications client est interne à l’application et ne constitue pas l’envoi de courriels. Des scripts système de sauvegarde planifiée ne sont pas à confondre avec un ordonnanceur de mails.

**Résultat et statut.** La fonction est **non livrée/non démontrée en automatique**. Il n’existe pas de preuve d’un cron fonctionnel qui envoie des messages réels ni d’un journal d’envoi avec reprise/idempotence. La formulation correcte dans l’application et le rapport est « notification enregistrée » ou « relance préparée », pas « courriel envoyé ».

**Plan de réalisation professionnel.** Pour compléter cette fonction, il faudrait : (1) définir les règles d’échéance et de nombre de relances, (2) créer une tâche CLI idempotente avec verrouillage, (3) intégrer un transport SMTP configuré par secrets, (4) tracer chaque tentative et statut sans stocker de secrets, (5) gérer échecs, reprises et doublons, puis (6) tester en bac à sable mail et prouver la réception d’un message unique. Ce plan est une proposition et non une réalisation de ce projet.

### 4.9 Outils client — SFTP, TLS et Thunderbird

**SFTP/SSH.** OpenSSH fournit le canal d’administration et de transfert de fichiers prévu entre le poste client et le serveur; FileZilla est cité dans l’environnement client comme outil graphique complémentaire. Les clés, comptes et droits doivent être limités. La présence de paquets dans le preseed ou d’une procédure ne garantit pas qu’un accès soit ouvert dans chaque état de VM; les preuves doivent indiquer le pair et le nom d’hôte testés.

**TLS.** OpenSSL et curl servent à inspecter le certificat et à vérifier nom, période, usage et chaîne de confiance. Les tests stricts sont la référence. `curl -k` ne sert qu’au diagnostic du service chiffré et désactive une partie essentielle de la validation. Le certificat interne/auto-signé et l’installation d’une CA de laboratoire ne valent pas certificat public de confiance.

**Thunderbird.** Le client a été utilisé pour éprouver IMAP et SMTP. Les incidents documentés ont montré l’importance du nom SAN plutôt que de l’IP, de l’empreinte vérifiée, d’une exception liée au couple hôte/port et du dossier Sent configuré sur le compte. Le succès final complet (une seule copie reçue et envoyée, fenêtre fermée, aucun nouvel avertissement) reste une recette à terminer selon le rapport d’incident.

**Synthèse.** Ces outils permettent d’exploiter et d’observer le laboratoire; ils ne remplacent ni une preuve de sécurité à jour ni une validation de disponibilité. Le suivi doit archiver commande, machine, date, code retour et version logicielle sans inclure de secrets.

### 4.10 Bureau distant Web des VM — Apache Guacamole

**Besoin et périmètre.** Le bureau distant permet à un opérateur de travailler dans l’environnement graphique des VM depuis un navigateur, sans publier directement le protocole RDP sur Internet. Cette brique est distincte du site DataMining : Guacamole est hébergé sur l’hôte personnel `hpEliteServer` dans Coolify, et non comme une fonction du backend PHP/DataMining. Elle donne une session graphique Linux via RDP; elle ne contrôle pas l’interface VirtualBox ni l’hyperviseur.

**Architecture observée.** Le chemin documenté est : navigateur HTTPS → Traefik/Coolify → Forward Auth Authentik → interface Guacamole → `guacd` → serveur RDP `xrdp` de la VM. Guacamole persiste comptes, connexions et permissions dans PostgreSQL 16; le service `guacd` relaie les protocoles. Les conteneurs Guacamole, guacd et PostgreSQL partagent le réseau Docker privé `coolify`; les ports RDP, Guacamole, guacd et PostgreSQL ne sont pas publiés directement sur l’hôte. Authentik est configuré à deux niveaux : contrôle d’accès proxy (Forward Auth) et SSO OpenID Connect dans Guacamole. Les secrets OAuth et mots de passe restent hors du rapport.

| Cible RDP documentée | Adresse depuis le service Guacamole | Prérequis |
|---|---|---|
| VM serveur SAE | `192.168.56.10:3389` | Réseau host-only atteignable depuis l’hôte/containeur selon la route configurée; xrdp actif |
| VM cliente du laptop | `100.64.0.3:3389` | Laptop, VM cliente et Tailscale actifs; route overlay disponible |

Les deux VM utilisent XFCE, xrdp/xorgxrdp et D-Bus pour les sessions graphiques. Pour la VM cliente, le fichier de session `~/.xsession` lance `startxfce4` dans `dbus-run-session`; la configuration a corrigé une session qui se fermait rapidement. Le compte de service `xrdp` doit pouvoir lire sa clé TLS via le groupe `ssl-cert`; il ne faut pas rendre la clé lisible par tous.

**Sécurité d’exploitation.** Ne pas publier TCP/3389 sur Internet ni créer un port-forward public VirtualBox. Restreindre l’accès web avec Authentik et les autorisations Guacamole, conserver RDP sur le réseau privé, limiter les comptes Linux et protéger les secrets dans Coolify. L’option d’ignorer le certificat RDP auto-signé ne doit être considérée que dans ce réseau de recette et ne prouve pas une chaîne TLS de confiance.

**Vérifications et statut.** Le rapport Guacamole indique que l’URL HTTPS est protégée par Authentik, que le module OpenID et PostgreSQL ont été chargés, et que `guacd` a pu joindre `100.64.0.3:3389`. L’utilisateur a confirmé l’accès graphique XFCE à la VM cliente après configuration de `.xsession`. Le démarrage graphique de la VM serveur et sa connexion RDP doivent être vérifiés séparément avant de déclarer les deux bureaux validés de bout en bout. La disponibilité de la VM cliente dépend du laptop éveillé et connecté à Tailscale.

**Diagnostic opérationnel.** Si l’authentification échoue, contrôler Outpost, route Forward Auth, callback et issuer OpenID sans partager cookies ou secrets. Si RDP échoue, tester d’abord le TCP 3389 depuis `guacd`, puis `xrdp` et ses journaux dans l’invité; si l’authentification Linux réussit mais que la session se ferme, examiner XFCE/D-Bus plutôt que le mot de passe. La procédure complète et les preuves sont dans [`GUACAMOLE_BUREAU_DISTANT.md`](GUACAMOLE_BUREAU_DISTANT.md).

### 4.11 Communication entre postes physiques (Tailscale)

Cette réalisation relie les VM client et serveur alors qu’elles sont hébergées par deux ordinateurs physiques différents. Tailscale fournit le réseau overlay chiffré; Headscale est le serveur de contrôle auto-hébergé utilisé pour inscrire les nœuds. Les hôtes physiques et les VM sont des nœuds distincts : le fait que les deux hôtes soient présents dans le tailnet ne connecte pas automatiquement leurs invités.

#### 4.11.1 Étude des modes réseau VirtualBox

| Mode | Portée utile | Limite pour les deux postes physiques |
|---|---|---|
| NAT | Sortie réseau de l’invité via l’hôte; accès entrant possible avec redirection de ports | Les adresses NAT usuelles (`10.0.2.15`) se répètent entre VM; ne fournissent pas une adresse pair-à-pair stable entre deux hôtes |
| Host-only | Échanges hôte↔VM et entre VM rattachées au même réseau host-only | `vboxnet0` est local à un hôte VirtualBox; deux réseaux portant la même plage sur deux PC ne sont pas un même segment Ethernet |
| Accès par pont (bridged) | L’invité rejoint le LAN physique comme un appareil séparé | Dépend du Wi-Fi/LAN, des règles de l’établissement et du pare-feu; ne garantit pas la connectivité entre deux réseaux différents |
| Réseau interne VirtualBox | Échanges isolés entre VM configurées sur le même hôte | Ne traverse pas les hôtes physiques et n’est pas destiné à l’accès externe |
| Overlay Tailscale | Réseau privé logique entre nœuds inscrits, y compris invités sur hôtes différents | Requiert Tailscale dans chaque invité, inscription au même control server, ACL et connectivité du service |

Le choix d’un overlay évite de supposer que les deux PC sont sur le même LAN. NAT et host-only restent utiles pour l’accès local, l’installation et les diagnostics; ils ne sont pas remplacés pour tous les usages par Tailscale.

#### 4.11.2 Configuration réseau effective des VM

Les observations ne représentent pas toutes le même instantané. Dans le rapport de connexion Headscale, l’état historique du serveur indique `enp0s3=10.0.2.15/24` (NAT), `enp0s8=192.168.56.10/24` (host-only) et `tailscale0=100.64.0.4`; l’invité client a reçu `100.64.0.3`. Les captures supplémentaires du 24 décembre décrivent un autre host-only, `192.168.100.1/.2`, sans interface Tailscale visible dans ces images. La preuve serveur plus récente du rapport principal retrouve `100.64.0.4` et `192.168.56.10/24`. Ces vues ne sont pas fusionnées en une configuration unique sans preuve.

| Nœud | Rôle observé | IP Tailnet consignée | État/attention |
|---|---|---:|---|
| `hpelite` | Hôte HP; Headscale/Coolify | `100.64.0.1` | Adresse de l’hôte, non celle de la VM serveur SAE |
| `pc-distant-2` | Hôte ThinkPad | `100.64.0.2` | Adresse de l’hôte qui héberge la VM cliente |
| `sae-client` (nom Linux invité parfois `vbox`) | VM cliente | `100.64.0.3` | Inscrite; une ancienne étiquette `sae-server-vm` était incohérente, l’IP distinguait le nœud |
| `sae-server` | VM serveur Web | `100.64.0.4` | Adresse utilisée par les tests HTTP et ping |

Les adresses NAT identiques relevées sur des invités ne permettent pas d’identifier un pair distant. Il faut relever séparément hostname, `ip -br addr`, `ip route` et `tailscale ip -4` dans chacun des invités et sur chaque hôte, en notant date et contexte.

#### 4.11.3 Solution retenue : maillage Tailscale/Headscale

Tailscale est installé et activé dans les VM, puis chaque VM est inscrite auprès de `https://headscale.dress-shot.app`. Headscale fournit le plan de contrôle auto-hébergé; les nœuds reçoivent leurs propres adresses Tailnet. Les hôtes physiques `.1` et `.2` sont déjà membres, mais la connexion des VM exige leur inscription individuelle.

La procédure consignée crée une clé d’inscription temporaire distincte par appareil (dans l’essai : expiration d’une heure), lance `tailscale up` depuis l’invité concerné avec l’URL du serveur Headscale, puis vérifie `tailscale status` et `tailscale ip -4`. Les clés préauthentifiées sont à usage unique par défaut : elles ne doivent jamais être recopiées dans le rapport ou le dépôt, et toute clé qui a été exposée doit être expirée/révoquée. Les choix DNS sont séparés (`--accept-dns=false` dans la procédure documentée); l’overlay réseau ne signifie pas que MagicDNS ou une zone BIND est configurée.

Le chemin peut passer par DERP lorsqu’un chemin direct n’est pas disponible; le rapport décrit un ping via `DERP(maison)`, puis des essais Guacamole/Tailscale où un chemin direct a été observé. Le relais fonctionnel peut augmenter la latence; aucune mesure comparative de latence n’est revendiquée dans ce chapitre.

#### 4.11.4 Vérification de bout en bout

Les validations doivent partir de la VM cliente vers la VM serveur, et non d’un terminal serveur qui ping sa propre IP. Les commandes principales documentées sont :

```bash
# Dans la VM cliente
 tailscale status
 tailscale ping 100.64.0.4
 curl -i --connect-timeout 5 http://100.64.0.4/
 curl -i --connect-timeout 5 http://100.64.0.4/api/offers
```

Les essais rapportés reçoivent des réponses `pong` de `sae-server-vm`, puis HTTP 200 pour la page et `/api/offers`; le catalogue JSON retournait neuf offres dans la recette Headscale. Cela établit le trajet réseau et l’accès HTTP/API à cet instant, pas l’accessibilité publique, l’authentification de tous les parcours ni la conformité TLS.

La résolution par nom a été testée séparément en ajoutant `100.64.0.4 datamining.sae.fr` au `/etc/hosts` de la VM cliente. HTTP et l’API ont alors répondu 200 avec le nom. Cette méthode est locale à ce poste : le serveur, un autre client et le DNS public n’héritent pas de l’entrée. Le rapport de connexion indique explicitement HTTPS par ce nom comme non validé dans cette recette historique.

#### 4.11.5 Adaptation de la configuration applicative

La connectivité overlay seule ne suffit pas : le client doit également envoyer le bon nom HTTP `Host`, et en HTTPS le bon SNI, afin qu’Apache sélectionne le VirtualHost correspondant. Pour la recette HTTP, `datamining.sae.fr` a été ajouté à l’alias du VirtualHost `*:80`, puis `apachectl configtest` a retourné `Syntax OK` et le service a été rechargé. Le navigateur du client résolvait le nom via son `/etc/hosts` vers `100.64.0.4`.

L’alias `*:443`, le nom contenu dans le SAN du certificat et la chaîne de confiance doivent être alignés séparément. L’alias HTTP ou un succès obtenu avec `curl -k` ne valide pas HTTPS. Dans une autre recette récente, Apache répondait sur les ports 80/443 et les requêtes HTTP rendaient 200, mais `curl` strict échouait avec le code 60; cette preuve plus récente prévaut pour le statut TLS actuel. Aucun changement à un DNS public n’a été effectué ou autorisé par cette procédure.

#### 4.11.6 Problèmes rencontrés et corrections

| Symptôme / erreur | Diagnostic | Action / résultat rapporté |
|---|---|---|
| Paquet `tailscale` absent et `tailscaled.service` introuvable | Dépôt APT de la VM serveur incomplet pour ce paquet | Installation via la procédure officielle, activation de `tailscaled`; la VM a ensuite été inscrite |
| `authkey already used` | Clé préauthentifiée déjà consommée | Générer une clé neuve et distincte pour l’invité restant; ne pas réutiliser la précédente |
| `tailscale up` lancé sur `root@hpEliteServer` | Mauvais niveau : commande exécutée sur l’hôte physique au lieu de la VM | Se connecter au bon invité et y exécuter l’inscription |
| `100.64.0.4 is local Tailscale IP` | Ping lancé depuis le serveur lui-même | Lancer le test depuis `sae-client` vers `.4` |
| Timeout vers `100.127.64.111` | Adresse absente du `tailscale status` partagé; adresse serveur observée `.4` | Remplacer la cible par l’IP réellement inscrite; ping vers `.4` et HTTP réussis |
| Nom introuvable sur le serveur | `/etc/hosts` modifié sur le seul client | Résoudre séparément côté machine concernée; pour le navigateur client, entrée client suffisante |
| `datamining.sae.fr` répond en HTTP mais pas en TLS vérifié | Alias HTTP testé, TLS/SAN/trust non démontrés dans cette recette | Ne pas annoncer HTTPS validé; vérifier alias TLS, certificat/CA et curl strict |
| Étiquettes Headscale de client/serveur confondues | Renommage non reflété comme prévu dans l’interface | Identifier les appareils avec `tailscale ip -4` et hostname local; corriger le nom et vérifier le statut depuis chaque VM |

Le statut des rapports reste différencié selon la date des essais : la connexion VM→VM et HTTP/API sont validées dans la recette Headscale; les premiers contrôles TLS stricts variaient selon le magasin client, puis l’ajout du certificat public au magasin de `sae-server` a permis une validation stricte depuis les deux VM. Toute clé divulguée doit être révoquée et les sorties contenant cookies ou secrets expurgées.

#### 4.11.7 Workflow de développement par SSH (de VM à VM)

Les transferts SSH ont également des rôles qui ne doivent pas être confondus avec le ping Tailnet : dans la procédure rapportée, l’hôte HP accède à `sae-server` par redirection NAT locale `ssh -p 2222 sae@127.0.0.1`; l’hôte ThinkPad accède à la VM cliente par `ssh -p 2232 sae@127.0.0.1`. Une fois les invités inscrits, le réseau Tailnet offre aussi un chemin privé entre VM pour les services explicitement autorisés. Les ports 2222 et 2232 sont des redirections locales observées dans l’environnement documenté, pas des ports universels du projet.

Workflow reproductible recommandé :

1. Vérifier quel terminal est utilisé (hôte HP, hôte ThinkPad, VM cliente ou VM serveur) et noter `hostnamectl --static`.
2. Confirmer l’IP Tailnet du pair et sa connectivité (`tailscale status`, `tailscale ping`).
3. Ouvrir SSH avec un compte non privilégié et une clé autorisée; vérifier l’empreinte de l’hôte via un canal sûr.
4. Transférer uniquement les fichiers requis par SSH/SFTP ou `rsync`; ne pas transférer secrets, clés privées Headscale ou cookies dans le rapport.
5. Tester les changements côté serveur (`apachectl configtest`, contrôles HTTP/API) puis archiver date, commit déployé, commande et code retour.

Le document de connexion décrit des accès SSH NATisés entre hôte et invité et des tests de réseau invité; il ne fournit pas de preuve d’une session SSH complète client-VM→serveur-VM avec un commit de déploiement identifié. Le rapport décrit donc ce workflow comme une méthode d’exploitation recommandée, pas comme un déploiement de code réalisé de bout en bout.

#### 4.11.8 Bilan de la solution

La solution Tailscale/Headscale répond au problème de connectivité entre VM placées sur deux hôtes physiques : chaque invité devient un nœud distinct et la VM cliente peut joindre la VM serveur sans dépendre d’un LAN commun ni exposer directement le service au public. Les preuves les plus fortes sont le ping Tailnet, le HTTP 200 du site et de l’API, puis les requêtes par nom local résolu sur le client.

Elle ne transforme pas le nom `datamining.sae.fr` en domaine public, ne remplace pas le DNS, et ne garantit ni HTTPS approuvé ni accès si les appareils sont arrêtés. La solution doit être évaluée comme un réseau privé de laboratoire. La recette Guacamole constitue un usage complémentaire de l’overlay pour atteindre le port RDP de la VM cliente; elle ne rend pas RDP public et son succès concerne les cibles précises testées. Les rapports détaillés restent [`RAPPORT_CONNEXION_VM_HEADSCALE.md`](../cahier-des-charges/docs/RAPPORT_CONNEXION_VM_HEADSCALE.md), [`RAPPORT_VALIDATION_TLS_TAILSCALE.md`](../cahier-des-charges/docs/RAPPORT_VALIDATION_TLS_TAILSCALE.md) et [`GUACAMOLE_BUREAU_DISTANT.md`](GUACAMOLE_BUREAU_DISTANT.md).

### 4.12 Architecture et conception

#### 4.12.1 Architecture logique

Le système s'organise autour d'un navigateur qui reçoit des pages rendues par PHP et appelle les routes JSON. Apache dirige les URI vers le point d'entrée PHP et sert les ressources statiques. Le routeur distribue les requêtes aux contrôleurs; les modèles et services encapsulent les accès métier et base; PDO communique avec MariaDB. Les dépendances et les frontières sont simples et écrites dans le projet, sans framework MVC externe.

![Architecture logique MVC du projet](tests-manuels/uml/png/03-composants-mvc.png)

*Figure 1 — Vue MVC as-built issue du diagramme versionné du projet; les tâches système non démontrées sont décrites séparément.*

#### 4.12.2 Architecture de déploiement et réseau

Le modèle pédagogique distingue la VM client de la VM serveur. Le serveur de l'exécution récente utilise `enp0s3=10.0.2.15/24`, `enp0s8=192.168.56.10/24` et `tailscale0=100.64.0.4/32`. Sa route par défaut est via `10.0.2.2`; le réseau local host-only `192.168.56.0/24` est attaché à `enp0s8`. Le client répond au serveur par Tailscale sur `100.64.0.3` lors du ping fourni.

Des captures réseau antérieures séparées montraient `192.168.100.1` et `.2`, tandis que la dernière exécution serveur montre `192.168.56.10`. Ces observations ne sont pas fusionnées : elles correspondent à des configurations différentes ou à des captures distinctes. L'adresse NAT `10.0.2.15` apparaissait dans les deux captures antérieures; la dernière sortie serveur montre aussi cette adresse. Elle n'est pas utilisée comme identifiant de pair. Le transport Tailscale fournit le chemin inter-VM utilisé lors du test réussi.

![Architecture de déploiement](tests-manuels/uml/png/02-deploiement.png)

*Figure 2 — Diagramme de déploiement versionné; il représente la topologie de laboratoire, tandis que les adresses concrètes sont rapportées séparément.*

#### 4.12.3 Composants et technologies

| Couche | Technologie observée dans le dépôt | Rôle et réserve |
|---|---|---|
| Frontend | HTML, CSS, JavaScript natif | Pages, composants et interactions; pas de framework JS applicatif requis par le code examiné |
| Backend | PHP, routeur et composants MVC maison | Pages rendues par templates PHP et routes API JSON |
| Web | Apache 2.4 | VirtualHosts HTTP/HTTPS, réécriture et exécution PHP selon profil de VM |
| Données | MariaDB/MySQL via PDO | Le code courant utilise un DSN `mysql:`; PostgreSQL n'est pas démontré comme moteur interchangeable |
| PDF | TCPDF | Génération de factures; des avertissements ont été relevés dans une recette |
| Réseau privé | Tailscale raccordé à Headscale dans les essais rapportés | Liaison entre les deux VM, distincte du NAT/host-only |
| Messagerie et sauvegarde | Postfix/Dovecot et rsync décrits par les tests/documents d'infrastructure | Niveau de déploiement/réalité à attribuer au test isolé correspondant; pas une preuve de livraison à un tiers |

#### 4.12.4 Architecture physique observée

La sortie Apache récente indique deux VirtualHosts sur chaque port. `datamining.fr` est le VirtualHost par défaut sur `*:80` et `*:443`; `webclient.fr` est un VirtualHost nommé. `datamining.sae.fr` apparaît comme alias de `webclient.fr` sur les deux ports. Les fichiers sont `/etc/apache2/sites-enabled/sae-domain-datamining-fr.conf` et `/etc/apache2/sites-enabled/sae.conf`. Les commandes `apache2ctl configtest` et `apachectl -S` ont réussi dans cette exécution.

La capture antérieure qui montrait `www.example.com`, `www.exemple1.fr` et `www.exemple2.eu` appartient à un autre contexte; elle n'est pas retenue comme configuration actuelle de `sae-server`.

![VirtualHosts du serveur](tests-manuels/preuves-terminal/2026-12-24_server/apache-vhosts-01.png)

*Figure 3 — Sortie réelle de `apachectl -S` sur `sae-server`.*

#### 4.12.5 Modèle de données

Le schéma SQL du dépôt et ses migrations matérialisent les comptes, offres, commandes, lignes, services, domaines, factures et extensions d'administration. Les extensions de notifications, avoirs, audit et campagnes apparaissent notamment dans les migrations. La base observée lors de certaines recettes peut être plus ancienne ou distincte du schéma actuel. Il convient de préciser le script SQL/migration et l'environnement utilisé pour chaque test.

![Modèle de données](tests-manuels/uml/png/06-modele-donnees.png)

*Figure 4 — Modèle de données projet; le schéma réel et les migrations priment sur la cible théorique.*

Le modèle comporte des identifiants, des relations déclarées et des états métier. Les notes de conception signalent des limites : certaines références applicatives ne sont pas des clés étrangères SQL; des opérations d'administration contiennent encore des accès SQL directs; le modèle générique doit garder des clés de colonnes contrôlées. Les montants monétaires sont à traiter avec précision décimale et les changements de valeurs d'ENUM exigent une évolution coordonnée du code et du schéma.

#### 4.12.6 Direction artistique et système visuel

Cette section expose la démarche et les décisions de direction artistique dans un format adapté à un rapport de projet : contexte et public, objectifs, méthode de conception, choix visuels argumentés, traduction dans l'interface puis vérification et limites. Une direction artistique ne se réduit pas à une palette : elle organise les éléments graphiques pour soutenir la marque et l'usage. Les guides consultés recommandent de relier objectifs, cible et contraintes aux choix de couleurs, typographies, iconographie et composants, puis de formaliser et tester ces choix sur les supports concernés [16–18]. Le document interne `cahier-des-charges/docs/DA.md` constitue la spécification de conception détaillée; la présente section en synthétise les décisions en les distinguant de leur réalisation effective.

##### 4.12.6.1 Contexte, cible et objectifs

Le produit est une plateforme de démonstration pour une société fictive qui propose des services d'hébergement, des bases de données, des serveurs dédiés, des domaines et des services associés. L'interface s'adresse d'abord à des visiteurs qui comparent des offres, puis à des clients qui consultent leurs commandes, factures et services, et à des administrateurs qui gèrent les données. La tâche visuelle centrale est donc de rendre les caractéristiques et tarifs faciles à comparer, puis de présenter clairement les états et limites d'un compte.

La marque cherche à communiquer trois attributs :

- **Sérieux** : interface maîtrisée et prévisible, plutôt que décorative;
- **Clarté** : prix, unités, quotas, TVA et états exprimés sans ambiguïté;
- **Maîtrise technique** : hiérarchie de l'information, repères de données et composants cohérents.

Ces attributs guident la conception; ils ne constituent pas des résultats d'étude utilisateur. Aucun test formel de préférence de marque ni enquête de personas n'est consigné dans les preuves consultées.

##### 4.12.6.2 Démarche de conception

La démarche retenue peut se lire en cinq étapes :

1. **Analyser le besoin** : repérer les profils et tâches (découvrir une offre, comparer un tarif, commander, consulter un service ou une facture) à partir du cahier des charges et des parcours documentés.
2. **Définir une intention visuelle** : traduire sérieux, clarté et maîtrise en sobriété, contraste, alignements et éléments techniques discrets.
3. **Formaliser les règles** : palette avec fonctions distinctes, typographie, échelle d'espacement, composants, densité et comportements responsive, documentés dans `docs/DA.md` et `design-system.css`.
4. **Décliner sur les écrans** : appliquer les règles aux pages publiques, au catalogue, aux formulaires, au tableau de bord et aux états de confirmation/erreur; le PDF de facture relève aussi de cette cohérence, sous réserve de validation du rendu réel.
5. **Vérifier et corriger** : comparer les pages aux règles, contrôler les états et résolutions, puis corriger les écarts observés. Les rapports de correction visuelle servent de preuves ponctuelles, pas de validation exhaustive de toutes les pages.

Cette présentation suit une logique de rapport : chaque décision est reliée à une intention et à un artefact vérifiable, et les intentions non évaluées sont signalées comme telles.

##### 4.12.6.3 Positionnement visuel et palette

Le parti pris est une interface de service numérique sobre, avec une base neutre et une accentuation bleue. Le bleu profond sert l'identification et les actions principales; le bleu plus vif indique liens et actions; les teintes neutres structurent surfaces, textes et séparateurs. Les couleurs vert, ambre et rouge sont réservées aux états de succès, d'attention et d'erreur. Un motif inspiré de la donnée peut être utilisé avec discrétion, sans concurrencer le contenu.

La palette de conception est explicitée par les variables présentes dans `projet/front/assets/css/design-system.css` :

| Rôle | Valeur prévue | Fonction d'interface |
|---|---|---|
| Fond global | `#F7F8FA` | Contraste doux pour les zones de page |
| Surface | `#FFFFFF` | Cartes et zones de contenu |
| Texte principal | `#1F2430` | Lecture courante et titres |
| Texte secondaire | `#5B6470` | Libellés et informations d'accompagnement |
| Primaire | `#1E3A8A` | Repères de marque et éléments principaux |
| Accent | `#2563EB` | Liens, actions et états actifs |
| Succès | `#16A34A` / fond `#DCFCE7` | Confirmation, toujours accompagnée d'un libellé |
| Avertissement | `#D97706` / fond `#FEF3C7` | Attention, quota ou action à contrôler |
| Erreur | `#DC2626` / fond `#FEE2E2` | Échec et danger, accompagné d'un texte explicite |
| Bordure | `#E5E7EB` | Séparation des cartes et tableaux |

La palette est un système sémantique : une couleur seule ne doit pas porter une information indispensable. Les ratios de contraste indiqués dans le document DA sont des valeurs de conception; ils ne sont pas présentés ici comme un audit exhaustif. Pour conclure à une conformité WCAG, chaque combinaison réellement rendue, état interactif, focus clavier et thème doit être mesuré et contrôlé.

##### 4.12.6.4 Typographie, composition et imagerie

La spécification privilégie **Inter** avec des polices système de repli (`system-ui`, `Segoe UI`, `Roboto`, Helvetica/Arial). Les chiffres tarifaires sont prévus en chiffres tabulaires afin d'aligner les montants dans les comparatifs. Une police monospace est réservée aux identifiants ou contenus techniques. L'échelle typographique et l'usage concret doivent être vérifiés sur les templates et sur le PDF : la déclaration CSS ou l'intention « Inter » ne prouve pas que tous les environnements chargent effectivement cette police.

La composition suit une largeur de contenu maximale et une échelle d'espacement par multiples de quatre, avec des cartes, tableaux et formulaires réutilisables. Le catalogue doit aligner noms, quotas, périodes et prix; les interfaces d'administration peuvent être plus denses que la vitrine, tout en gardant une hiérarchie stable. Les breakpoints et règles responsive documentés sont des contraintes de conception : les captures/tests disponibles ne couvrent pas nécessairement toutes les largeurs et tous les composants.

L'imagerie privilégie captures d'écran, diagrammes et illustrations fonctionnelles plutôt que des photos génériques de « technologie ». Cette approche rend visibles des éléments du service et limite les ornements sans fonction. Les captures incorporées dans le rapport ont valeur de preuve d'affichage à une date donnée, pas de validation d'accessibilité ou de fonctionnement métier.

##### 4.12.6.5 Identité et composants d'interface

Le document DA propose un monogramme « DM », des variantes monochromes et une iconographie linéaire cohérente. Ces propositions sont des règles de marque; leur présence, lisibilité en petit format, version PDF et zone de protection doivent être confirmées sur les fichiers finaux. Les icônes doivent compléter des libellés plutôt que remplacer seules les intitulés d'action.

Le système d'interface couvre les composants suivants :

| Composant | Règle visuelle et fonctionnelle | Usage du projet |
|---|---|---|
| Bouton principal / secondaire / danger | Hiérarchie d'action claire; état focus et désactivé visibles | Choix d'offre, formulaires, opérations sensibles |
| Carte | Surface claire, bordure et espacement récurrents | Offre, service, facture et notification |
| Tableau tarifaire | Colonnes et chiffres alignés; unités et période explicites | Comparaison des formules et caractéristiques |
| Badge d'état | Texte d'état explicite et contraste suffisant | Service, commande, facture, lecture de notification |
| Alerte | Icône et texte associés à la couleur | Quota, erreur de validation, confirmation ou avertissement |
| Formulaire | Libellés persistants, erreurs proches du champ, aide contextualisée | Inscription, connexion, commande et administration |
| Navigation | Repère de page active, libellés compréhensibles et navigation clavier | Vitrine, documentation et espace client |

Les propriétés exactes (tailles, rayons, espacements et styles) sont précisées dans le fichier DA et les variables CSS. Les composants décrits ne signifient pas que tous les écrans les partagent déjà sans écart; l'audit doit se faire sur les vues livrées.

##### 4.12.6.6 Déclinaison sur les parcours du projet

| Parcours/écran | Priorité de direction artistique | Critère de vérification |
|---|---|---|
| Accueil et vitrine | Comprendre rapidement l'activité et trouver le catalogue | Titre, contenu, navigation et action principale visibles |
| Catalogue et offres | Comparer sans erreur les quotas, périodes, montants HT et options | Colonnes alignées, unité/période claire, prix lisible et cohérent avec les données |
| Inscription et connexion | Réduire l'incertitude et faciliter la saisie | Libellés, focus, erreurs utiles et retours d'état compréhensibles |
| Panier, commande et facture | Montrer la progression et distinguer simulation de résultat réel | Récapitulatif cohérent; paiement simulé clairement présenté; document PDF vérifié |
| Espace client | Donner priorité aux services, factures et notifications | Navigation et état vide/non lu lisibles; données rattachées au bon compte |
| Console d'administration | Favoriser lecture, repérage et prudence des actions | Tableaux lisibles, actions sensibles différenciées et confirmations explicites |
| Documentation et contact | Faciliter recherche et compréhension | Hiérarchie des titres, alignement, liens identifiables et responsive |

Le parcours de commande décrit une cible de conception; les limites fonctionnelles exposées dans les chapitres 4 et 5 demeurent prioritaires pour qualifier ce qui est réellement intégré.

##### 4.12.6.7 Accessibilité, responsive et performance

Les principes à contrôler sont : contraste texte/fond suffisant, focus visible, parcours clavier, labels associés aux champs, messages d'erreur textuels, information non transmise par la couleur seule, structure de titres cohérente et adaptation aux petits écrans. La performance visuelle est soutenue par une palette limitée, des composants réutilisables et une imagerie fonctionnelle; les gains réels de poids ou de temps de chargement nécessiteraient des mesures qui ne sont pas revendiquées ici.

L'accessibilité est une exigence de vérification, pas une qualité automatiquement acquise parce qu'elle figure dans la DA. Une validation complète demanderait des outils de contraste, navigation clavier, lecteur d'écran et essais sur plusieurs tailles d'écran; les éléments disponibles ne justifient pas une déclaration de conformité complète.

##### 4.12.6.8 Évaluation, cohérence réelle et limites

Le design system versionné expose des variables CSS pour palette, typographie, espacements, rayons, ombres et largeur maximale. Une correction documentée de la page Documentation a supprimé le centrage du titre et ajouté un paramètre de version pour éviter le cache CSS; après redéploiement, l'utilisateur a confirmé visuellement l'alignement. C'est une preuve d'itération et de correction ciblée, pas un audit de toutes les pages.

L'écart entre spécification et produit doit rester visible : la DA décrit une identité unifiée, mais l'application a connu des différences de composants, comportements responsives, routes, données simulées et génération PDF. Les critères de clôture proposés sont donc : (1) contrôler chaque page livrée avec une capture/version datée, (2) comparer les composants à la palette et à l'échelle définies, (3) vérifier les états normal/erreur/focus et les principales largeurs, (4) comparer les montants affichés à la source de données, et (5) vérifier séparément l'identité du PDF. En l'absence de ces preuves exhaustives, le rapport conclut à une **direction artistique définie et partiellement implémentée**, non à une conformité visuelle totale.

**Documents de conception utilisés :** `cahier-des-charges/docs/DA.md` (intentions, charte et composants), `projet/front/assets/css/design-system.css` (variables et styles réalisés), `projet/front/assets/css/pages.css` (règles de pages) et `cahier-des-charges/docs/RAPPORT_AJUSTEMENT_ALIGNEMENT_DOCUMENTATION.md` (correction visuelle attestée).

### 4.13 Réalisation de l'application

#### 4.13.1 Site public et navigation

Le site expose les pages d'accueil, catalogue, serveurs, domaines, documentation, contact et espace client. Les routes propres sont gérées par le backend; les templates sont sélectionnés via une liste blanche et rendus côté serveur. JavaScript natif gère les interactions et appels asynchrones. La recherche globale renvoie des résultats conduisant aux pages concernées.

Les captures pleine page illustrent le rendu d'interface. Elles démontrent la présentation visible à l'instant de capture; elles ne suffisent pas seules à prouver l'état de l'API, la validité des données ou le succès d'un processus externe.

#### 4.13.2 Authentification et espace client

Le backend comporte des contrôleurs d'authentification, des mécanismes de session et des contrôles de rôles. Le tableau de bord réunit les informations du client, ses services, factures et notifications. Les matrices font état de validations AUTH, CLI et FACT; leurs détails et environnement doivent être consultés pour réexécution. Aucune donnée de connexion ni mot de passe n'est repris dans ce rapport.

![Vue de l'espace client après commande](tests-manuels/captures-rapport/recu-2026-12-24/02-espace-client/apres-commande-tableau-de-bord.png)

*Figure 5 — Espace client après le scénario de commande; la capture est une preuve d'interface.*

**Accès du client à ses sauvegardes (26/12/2026).** L'espace client portait une case vide au titre du §4.2 : le compte `<compte>b` fonctionnait — le canari l'a prouvé en lisant les instantanés par SFTP — mais rien dans l'interface ne le montrait, et le client n'avait aucun moyen de savoir qu'il disposait d'un espace ni quelles dates étaient conservées. Une section « Mes sauvegardes » comble cet écart dans l'onglet Services.

Ce qu'elle affiche, service par service : le compte de connexion SFTP, l'hôte et le port, la sauvegarde la plus récente, la rétention, et la liste des instantanés datés avec leur nombre de fichiers et leur taille. Ce qu'elle n'affiche pas, et dit explicitement : **aucun bouton de restauration**. La restauration se fait en récupérant les fichiers par le compte SFTP, en lecture seule.

La contrainte technique dicte l'architecture : `/var/backups/sae/clients` appartient à root en `0700`. Donner au serveur web l'accès à cette arborescence reviendrait à exposer les sauvegardes de tous les clients dès la première faille applicative. La page ne lit donc jamais le disque : elle interroge le helper root, qui dérive le compte du couple (client, service) reçu de la session et ne renvoie que des agrégats — date, nombre de fichiers, octets — jamais un nom de fichier ni un chemin interne. Un espace absent est une réponse (`present: false`), pas une erreur : « rien encore » et « helper en échec » restent distincts à l'écran, et un plan d'inventaire tronqué est signalé comme partiel au lieu d'être affiché comme une mesure.

Les contrats sont posés de deux côtés : `tests/provisioning/test_backup_space_descriptor.py` (vingt contrôles sur le descripteur : compte dérivé, dates réelles uniquement, bornes de parcours, aucune fuite de nom ou de chemin) et `projet/back/tests/BackupSpaceTest.php` (huit contrôles sur la mise en forme côté application, dont le refus de convertir une chaîne en entier). `tests/provisioning/test_client_backup_ui_contract.py` vérifie le câblage : route en lecture seule, identité prise dans la session, aucune lecture disque dans le contrôleur, aucune promesse de restauration. **Ce que le premier relevé sur l'hôte a corrigé.** Le helper refusait la lecture d'un espace de sauvegarde avec `System provisioning is disabled in the root-owned config.` : le verrou de la politique — qui existe pour empêcher toute action système — barrait aussi une lecture d'agrégats. La page serait donc restée vide dans l'état de rendu, alors que les copies existaient. Le verrou est désormais **dissocié** : `enabled_from_policy()` gouverne la lecture (tolérance explicite, réservée à `backup-space`) et `require_enabled()` gouverne l'écriture, appelée avant toute sonde du système pour tous les autres types. Huit contrôles supplémentaires vérifient qu'aucune sonde ne part quand la politique est au repos, et que la lecture seule reste possible. **Le relevé sur l'hôte, et ce qu'il vaut comme preuve.** L'outil `relever-espace-sauvegarde.sh` appelle le même point d'entrée que la page, avec l'identité `www-data` d'Apache, et rend la réponse brute. Exécuté le 26/12/2026 sur le service du canari `9098/7024` (`canari21-1711`), **après** la remise au repos de la politique :

```text
/etc/sae/customer-provisioning.json : enabled=false test_mode=true base='sae_prov_test' mode=0600 propriétaire=0:0
Relevé de l’espace de sauvegarde : client 9098, service 7024, compte attendu saec9098s7024b

{"ok": true, "resource": {"kind": "backup-space", "account": "saec9098s7024b", "hosting_account": "saec9098s7024", "present": true, "read_only": true, "retention_days": 180, "latest": "2026-12-26", "snapshots": [{"date": "2026-12-26", "files": 1, "bytes": 31, "complete": true}]}}

Espace présent — instantanés : 2026-12-26
```

Trois choses sont établies par cette sortie, et une seule ne l'est pas. Établies : le helper installé connaît le type `backup-space` ; la règle sudoers laisse passer `www-data` ; le compte `saec9098s7024b` est dérivé du couple (9098, 7024) sans qu'aucun chemin soit fourni. Établi aussi, et c'est le point du correctif : la **politique est au repos** (`enabled=false`) et la lecture passe quand même — le verrou d'écriture ne barre plus la lecture. Non établie : l'affichage lui-même, qui demande un navigateur et une capture.

**Limite actuelle** : la page n'a pas encore été capturée dans un navigateur sur `sae-server`.

#### 4.13.3 Panier, devis, commande et facturation

Le parcours applicatif inclut un panier, des lignes de commande, un devis et une confirmation. Le paiement montré est simulé; le parcours ne se connecte pas à une passerelle bancaire réelle. La commande de démonstration rapportée porte la référence `DM-F08260DB`; le service « Espace web HW-S » apparaît actif et la facture `F-2026-0002` est rapportée payée pour 6,00 € TTC. Ces éléments sont le scénario de démonstration consigné, pas une transaction commerciale.

##### Exemples d’implémentation des règles métier

Les extraits ci-dessous montrent où certaines règles sont codées. Ils illustrent l’implémentation, mais ne remplacent pas les tests ni ne prouvent les effets auprès d’un fournisseur externe.

**Calcul du devis HT, TVA et TTC.** Dans [`OrderController.php`](back/app/Controllers/OrderController.php), la TVA est calculée au taux configuré (`TVA_RATE`, défini à 20 %) et les montants sont renvoyés séparément :

```php
$tva = round($totalHt * TVA_RATE / 100, 2);
$this->json(['quote' => [
    'total_ht' => round($totalHt, 2),
    'tva' => $tva,
    'total_ttc' => round($totalHt + $tva, 2),
]]);
```

Le scénario `ORD-03` de la [matrice d’exécution](tests-manuels/MATRICE_EXECUTION.csv) rapporte 5,00 € HT, 1,00 € de TVA et 6,00 € TTC; `ORD-23` rapporte également un devis de 5,00/1,00/6,00 sans écriture de commande. Les scénarios correspondants sont définis dans [`test_cart_isolated_db.py`](../tests/browser/test_cart_isolated_db.py); ces résultats sont rapportés dans la matrice, pas rejoués pour cette édition.

**Renouvellement selon le type de service.** Dans [`Provisionner.php`](back/app/Services/Provisionner.php), la date de renouvellement diffère pour le domaine et les autres services :

```php
$renouvellement = date(
    'Y-m-d',
    strtotime($offre['type'] === 'domaine' ? '+1 year' : '+1 month')
);
```

Les scénarios `ORD-08` et `ORD-22` de la [matrice d’exécution](tests-manuels/MATRICE_EXECUTION.csv) sont rapportés réussis pour le renouvellement annuel du domaine; le code de scénario est dans [`test_cart_isolated_db.py`](../tests/browser/test_cart_isolated_db.py). Cela décrit l’enregistrement applicatif de la période; le provisionnement auprès d’un registrar externe n’est pas réalisé par cette opération.

**Troisième relance et suspension.** Dans [`AdminInvoiceController.php`](back/app/Controllers/AdminInvoiceController.php), le nombre de rappels est borné à trois et les services actifs du client sont suspendus au troisième. Jusqu'au 26/12/2026, cette suspension n'était qu'une colonne : le site du client continuait d'être servi, et l'écart était réel (un impayé n'arrêtait rien). Le système est désormais traité **avant** l'écriture en base, par un point unique, [`ServiceState`](back/app/Services/ServiceState.php) :

```php
if ($count === 3) {
    $services = $db->prepare(
        "SELECT id, client_id, ressource FROM services WHERE client_id=? AND statut='actif'"
    );
    $services->execute([(int) $invoice['client_id']]);
    foreach ($services->fetchAll() as $service) {
        ServiceState::apply($service, 'suspendu');   // helper root, avant la base
    }
    $suspend = $db->prepare(
        "UPDATE services SET statut='suspendu' WHERE client_id=? AND statut='actif'"
    );
    $suspend->execute([(int) $invoice['client_id']]);
}
```

`ServiceState::apply()` ne fait rien en simulation ni pour un service jamais provisionné (comportement historique conservé) ; en mode système, il envoie au helper une demande `kind: "suspension"` avec l'état voulu. Côté serveur, le helper **réécrit le vhost** : en suspension, le nom répond `403` avec la raison écrite en `ErrorDocument` littéral (marqueur `SAE-SERVICE-SUSPENDU`, aucune donnée du client exposée, TLS conservé) au lieu du site. Le `DocumentRoot` ne désigne plus celui du client mais un répertoire de refus vide dédié (`/var/www/sae/suspended`, `DirectoryIndex disabled`, `Require all denied`), que le helper crée avant d'écrire le vhost : un `DocumentRoot` absent fait répondre `404` et non `403` (constaté le 26/12/2026 sur le canari `9096/7022`, label `canari17-1626`, puis corrigé et repassé le même jour : label `canari18-1635`, commit `67f95ed`, quinze `PASS` dont `HTTPS refused in 403 with a reason, SFTP access closed` puis `site and SFTP access restored`). Le bloc `Match User` du client est retiré de `sshd_config` (accès SFTP fermé). Le retour à `actif` réécrit le vhost de service et rétablit le bloc SFTP, sans recréer compte, quota ni certificat ; les comptes de sauvegarde restent en place, la suspension portant sur le service d'hébergement. Si le helper refuse, l'API d'administration répond `502` et le statut reste inchangé, et la relance de facture est annulée (rien n'est tracé qui n'a pas eu lieu). Le vhost existant est la source de vérité du nom servi : sans lui, la commande refuse plutôt que d'inventer un nom ; sans certificat, elle refuse aussi plutôt que de servir le nom sans TLS. Enfin, le helper ne se contente pas d'écrire un fichier : après le rechargement d'Apache, il interroge le vhost (`curl --resolve <nom>:443:<adresse de labo> --cacert <certificat du site>`) et exige `403` avec la page de refus en suspension, `200` sans elle au rétablissement ; un site qui ne reflète pas le changement fait échouer la commande (« the suspension could not be proven ») et le résultat renvoyé porte cette preuve (`verified`). Après correction, la suite complète a été relancée sur `sae-server` le 26/12/2026 et est verte (394 tests PHP, 164 tests Python de provisionnement, 5 étapes sur 5, 0 échec) ; et le canari `9096/7022` du même jour (label `canari18-1635`, commit `67f95ed`) a établi l'effet sur un vrai site : `PASS: live hosting suspension (HTTPS refused in 403 with a reason, SFTP access closed)` puis `PASS: live hosting reactivation (site and SFTP access restored)`, quinze `PASS` au total et `LIVE CANARIES COMPLETED`. Les preuves automatisées sont `tests/provisioning/test_service_suspension.py` (17 tests : refus sans site, vhost de refus et répertoire de refus, retrait puis rétablissement du bloc SFTP, refus sans certificat, refus d'un `404` au lieu d'un `403` avec le diagnostic, simulation sans effet, restauration d'`sshd_config` si `sshd -t` échoue, idempotence), `ServiceStateTest.php` (simulation, service non provisionné, refus sans opt-in) et le contrat statique de [`test_php_order_provisioning_contract.py`](../tests/provisioning/test_php_order_provisioning_contract.py) qui fige l'ordre « système puis base ». Le canari réel `test-provisioning-live.py` suspend puis rétablit le site du run et exige trois effets mesurés : `403` avec la page d'explication, page du client absente, connexion SFTP refusée — puis `200` et SFTP de nouveau opérationnel.

Le scénario backend `FACT-14` de la [matrice d’exécution](tests-manuels/MATRICE_EXECUTION.csv), défini dans [`test_cart_isolated_db.py`](../tests/browser/test_cart_isolated_db.py), vérifie trois réponses positives, un compteur à trois et au moins un service suspendu. Le contrôle de l’échéance d’un mois doit rester distingué de cette logique de déclenchement manuel.

**Quotas de messagerie.** Le provisionneur attribue 1 024 Mo à une boîte dans son plan local; en revanche, le code cité ne démontre pas la limite de 5 Mo par message ni l’application de quotas par un serveur mail réel. Ces points ne sont donc pas présentés comme validés de bout en bout.

La génération de PDF est présente et un essai de facture par TCPDF est rapporté. Des avertissements PHP TCPDF relatifs à une conversion tableau-chaîne et à une clé d'index absente ont été consignés dans une recette; une génération valide ne supprime pas ces avertissements. La cohérence HT/TVA/TTC doit être vérifiée sur le document et les données du scénario retenu.

![Confirmation de commande](tests-manuels/captures-rapport/recu-2026-12-24/03-commande/commande-confirmee.png)

*Figure 5 — Confirmation de commande de démonstration; elle ne représente pas un paiement bancaire réel.*

#### 4.13.4 Console d'administration

Les captures reçues couvrent synthèse, clients, services, catalogue, paiements, avoirs, notifications, campagnes, base, audit et impayés. Elles documentent l'interface des sections. La matrice de couverture indique que plusieurs essais admin utilisaient des réponses d'API simulées et n'ont pas modifié une base réelle. Par conséquent, les captures sont décrites comme preuve d'affichage et de flux de test; elles ne prouvent pas seules que chaque opération admin persiste dans l'environnement serveur.

![Console d'administration — vue synthèse](tests-manuels/captures-rapport/recu-2026-12-24/04-administration/administration-overview.png)

*Figure 5 — Vue de synthèse de l'administration.*

#### 4.13.5 Provisionnement : livré, simulé et cible

Le code applicatif sait enregistrer un service et relier celui-ci à une commande. Des composants de provisionnement et une passerelle système existent, avec contrôles d'opt-in et garde-fous. Les tests du dépôt vérifient notamment qu'un mode dry-run n'appelle pas l'hôte et que des opérations dangereuses demandent une confirmation.

En mode `system`, la commande payée déclenche réellement la création locale suivante : compte et espace d'hébergement (compte système sans shell, **mot de passe aléatoire fourni une seule fois au client**, répertoire publié, quota de l'offre, vhost Apache en `https://`, enregistrement DNS local, **accès SFTP chrooté**), **espace de sauvegarde du client** (`/var/backups/sae/clients/<compte>`, compte `…b` en lecture seule avec son propre mot de passe, sauvegarde quotidienne par `rsync`, rétention de six mois), boîtes mail du quota de l'offre (1 Go chacune, mot de passe initial unique) et base cliente sur le moteur commandé (MySQL ou PostgreSQL). Restent hors de cette livraison les ressources confiées à un fournisseur externe (domaines, serveurs dédiés, mailing), explicitement refusées par le provisioning local. Le code et les tests couvrent ces créations hors hôte (runner simulé) ; la preuve d'exécution sur la VM de labo reste à joindre via `test-provisioning-live.py`, qui vérifie mot de passe, absence de shell, bloc `sshd`, chroot et connexion SFTP réelle.

| Niveau | État présenté dans ce rapport |
|---|---|
| Modélisation et enregistrement applicatif d'un service | Présent dans le backend; tests unitaires/dry-run rapportés |
| Paiement externe | Non livré comme paiement réel; simulé dans le parcours |
| Création par la commande d'un hébergement local (compte + mot de passe + SFTP + vhost HTTPS + DNS + espace de sauvegarde réservé), des boîtes et de la base cliente | Livrée en code, testée hors hôte et **prouvée sur l'hôte de labo** : canari complet du 26/12/2026 sur `sae-server` (compte réel, SFTP réel, vhost + DNS + HTTP→HTTPS, base `sae_prov_test`, boîte mail réelle) ; volet sauvegarde par client couvert par les tests hors hôte et par le canari étendu, à rejouer sur l'hôte |
| Hébergement public sur Internet, domaines et serveurs dédiés | Non démontré; hors périmètre (fournisseur externe) |
| Outils et scripts d'administration locale | Présents, protégés par conditions et tests; déploiement à vérifier dans le contexte exact |

### 4.14 Infrastructure et exploitation de laboratoire

#### 4.14.1 Installation des VM Debian par preseed

**Choix réellement utilisé : Oracle VirtualBox, et non QEMU.** J’ai installé et utilisé les VM du projet dans VirtualBox. Les preuves d’adressage, d’affichage et de tests décrites dans ce rapport concernent les VM VirtualBox. Le dépôt contient aussi un chemin QEMU optionnel, mais je ne l’ai pas utilisé pour cette installation ni comme environnement de validation présenté ici.

Pour préparer le laboratoire, le dépôt automatise la création de deux machines virtuelles Debian 12 : `sae-server` (serveur) et `sae-client` (poste graphique de test). Le mécanisme choisi est le **preseed Debian** : les réponses debconf sont réunies dans un fichier versionné afin que l’installateur puisse configurer l’OS sans répondre manuellement à chaque écran. La procédure ci-dessous décrit ce que les scripts du dépôt réalisent et fournit les commandes de reproduction; les scripts sont une recette d’installation, tandis qu’une capture d’installation complète ou un journal d’exécution précis reste nécessaire pour affirmer que chaque étape a été exécutée exactement ainsi sur une VM donnée.

**1. Préparer l’hôte et vérifier les prérequis.** Le backend par défaut est VirtualBox. L’hôte doit disposer de VirtualBox 7+, `xorriso`, `wget`, d’un accès aux miroirs Debian et d’espace temporaire suffisant pour l’ISO source et sa copie préseedée. Le script `doctor` contrôle les exécutables sans rien installer ni modifier :

```bash
python3 -m sae_vm.cli doctor --backend virtualbox
```

Le dépôt fournit aussi `./cahier-des-charges/scripts/install-vm.sh server|client` comme façade de compatibilité. En interne, elle appelle le package Python `sae_vm`; la commande équivalente et recommandée pour comprendre les options est :

```bash
python3 -m sae_vm.cli install --backend virtualbox --role server --role client
```

Il est possible d’installer un seul rôle en ajoutant seulement `--role server` ou `--role client`. `--dry-run` affiche le plan sans créer/démarrer de VM; `--wait-ssh` permet d’attendre l’ouverture SSH après le démarrage. L’installateur ne recrée pas une VM déjà enregistrée; vérifier d’abord son état et les disques existants afin de ne pas confondre reprise et installation neuve.

**2. Télécharger et préparer l’ISO automatisée.** Si l’image Debian 12.15.0 netinst n’existe pas, le programme la télécharge depuis l’URL source configurée. Il extrait l’ISO avec `xorriso`, sélectionne le fichier correspondant au rôle (`preseed-server.cfg` pour le serveur, `preseed.cfg` pour le client), le copie sous `preseed.cfg`, puis modifie les entrées de démarrage BIOS/UEFI : mode automatique, priorité critique, chemin du preseed et nom d’hôte associé au rôle. Le timeout d’installation est ramené à zéro pour ne pas nécessiter de sélection interactive. L’image hybride amorçable est reconstruite puis vérifiée avant d’être montée dans la VM. Les artefacts temporaires et ISO sont placés sous `cahier-des-charges/scripts/build/`.

Pour le rôle serveur, la préparation ajoute également à l’ISO `setup-server.sh`, `database.sql` et les modules `sae_provision/setup_server`. Cela permet au `late_command` du preseed d’exécuter la configuration de la pile pendant l’installation. Pour le client, le preseed installe XFCE et les outils de poste; les étapes de personnalisation additionnelles peuvent être facultatives et échouer sans annuler toute l’installation.

**3. Réponses préconfigurées dans les preseeds.** Les deux rôles fixent la locale et le clavier français, le fuseau `Europe/Paris`, l’horloge UTC avec synchronisation NTP, l’installation depuis les miroirs Debian et un compte de démonstration `sae` avec privilèges `sudo`. Le partitionnement préconfiguré utilise le disque de la VM (`/dev/sda`) avec une disposition atomique; il faut donc lancer cela uniquement sur le disque virtuel jetable, jamais sur le disque de l’hôte. Le serveur reçoit un nom d’hôte `sae-server` et le client `sae-client`.

Le preseed serveur inclut notamment OpenSSH, Apache/PHP, le pilote PHP MySQL, MariaDB, Bind9/outils DNS, Postfix/Dovecot, phpMyAdmin, outils de sauvegarde et de sécurité. Le preseed client inclut SSH, XFCE, Firefox ESR, Thunderbird, Git, outils de développement et clients MariaDB/PostgreSQL. La présence d’un paquet dans la liste prescrite ne garantit pas son état final : les étapes facultatives et dépôts tiers peuvent échouer; confirmer l’installation par `dpkg-query` sur la VM concernée.

> **Sécurité des identifiants :** les preseeds de démonstration contiennent des valeurs de laboratoire versionnées. Elles ne doivent jamais être réutilisées en production. Le rapport ne reproduit pas le secret; pour une remise réelle, changer le compte/mot de passe et supprimer les secrets du dépôt et des journaux.

**4. Configuration serveur au premier démarrage.** Dans le preseed serveur, `late_command` copie temporairement le script d’installation et le schéma SQL sur le système cible, installe les modules Python de configuration, exécute `setup-server.sh` via `SAE_DB_SCHEMA`, puis supprime les fichiers temporaires. Les modules `sae_provision.setup_server` effectuent par étapes la configuration réseau/SSH, Apache et VirtualHost, MariaDB et initialisation du schéma, Bind, Postfix/Dovecot, quotas, sauvegardes et UFW/sécurité. Le traitement suit un marqueur d’état pour reprendre/éviter de répéter des étapes déjà configurées. Le schéma importé est `projet/back/config/database.sql`; les données de démonstration qu’il contient restent des fixtures, pas des données de production.

L’installation OS et la configuration applicative sont donc deux phases distinctes : le preseed répond à l’installateur Debian; le script post-installation met les services en place. Le code applicatif complet est ensuite copié/déployé séparément (SFTP/rsync selon la procédure de projet); une ISO préseedée n’embarque pas nécessairement la dernière version du site.

**5. Création de la VM et des interfaces VirtualBox.** Les paramètres déclarés dans `sae_vm/virtualbox.py` sont :

| Rôle | Mémoire | vCPU | Disque virtuel | Réseaux VirtualBox |
|---|---:|---:|---:|---|
| `sae-server` | 2 048 Mio | 2 | 20 480 Mio | Carte 1 NAT; carte 2 host-only |
| `sae-client` | 3 072 Mio | 2 | 30 720 Mio | Carte 1 NAT; carte 2 host-only |

Le script crée le réseau host-only `vboxnet0` si absent, adresse l’interface hôte en `192.168.56.1/24`, crée le disque VDI, attache le contrôleur SATA et le lecteur ISO, puis démarre la VM en mode headless sur l’ISO préseedée. La carte NAT donne l’accès sortant et les redirections SSH depuis l’hôte (ports locaux par défaut 2222 serveur et 2232 client); la carte host-only permet le trafic privé hôte/VM. Ces ports et cette topologie sont ceux du profil déclaré dans le code, et ne doivent pas être confondus avec les adresses observées dans une autre exécution ou avec Tailscale.

**6. Finalisation et configuration du poste client.** Après l’installation, la commande suivante configure le client depuis l’hôte par le transport défini dans le module `sae_provision.vm_config` :

```bash
./cahier-des-charges/scripts/config-vm.sh client
```

Pour le serveur, le même script vérifie le marqueur de configuration serveur; il ne remplace pas l’installation preseed :

```bash
./cahier-des-charges/scripts/config-vm.sh server
```

Tailscale et l’inscription au contrôleur Headscale sont des opérations séparées, décrites dans la section connectivité. Elles ne sont pas garanties par la simple réussite de l’installateur Debian. Même si le dépôt contient un backend QEMU alternatif, celui-ci n’a pas été utilisé pour mes VM ni pour les preuves présentées dans ce rapport : toutes les configurations et adresses observées ici sont celles de VirtualBox.

Sur le checkout de rédaction, la commande `python3 -m sae_vm.cli install --backend virtualbox --role server --role client --dry-run` a été lancée et a affiché le plan des deux VM ainsi que les ports SSH 2222/2232. Le mode `--dry-run` ne crée ni ISO ni machine virtuelle : il valide uniquement la construction du plan par le code présent.

**7. Vérifications après installation.** Pour chaque machine, noter nom d’hôte, backend, commit, date/heure UTC, adresses de chaque interface, état du disque, version Debian et services réellement installés. Contrôler notamment `systemctl --failed`, `ip -brief address`, `ip route`, `dpkg-query -W`, `sudo apache2ctl configtest`, `systemctl status apache2 mariadb`, puis tester depuis le client une page et un endpoint API sur le réseau visé. Documenter séparément le statut d’Apache, l’accès MariaDB, le ping inter-VM, HTTP, TLS strict et les services mail/DNS; un test par `curl -k` ne valide pas la confiance TLS. Les preuves terminal de la dernière VM serveur sont rassemblées à l’annexe F; elles montrent un état observé, mais ne constituent pas un transcript intégral de l’installation par preseed.

**Fichiers de référence :** `cahier-des-charges/scripts/preseed-server.cfg`, `preseed.cfg`, `install-vm.sh`; `sae_vm/cli.py`, `installer.py`, `iso_build.py`, `virtualbox.py`; `cahier-des-charges/scripts/setup-server.sh`; `sae_provision/setup_server/`; `cahier-des-charges/docs/PRESEED_SERVER.md`.

#### 4.14.2 Virtualisation et adressage

La documentation décrit deux VM sous VirtualBox, une cliente et une serveur. Il faut distinguer les adresses NAT (`10.0.2.15` souvent attribuée par chaque VM), le réseau host-only et l'interface Tailscale. Dans la dernière sortie `ip a`, le serveur a `192.168.56.10/24` sur `enp0s8`; le réseau host-only vu dans la route est `192.168.56.0/24`. L'interface Tailscale porte `100.64.0.4/32`.

![Configuration IP de sae-server](tests-manuels/preuves-terminal/2026-12-24_server/ip-a-01.png)

*Figure 5 — `ip a` observé sur le serveur; les adresses sont celles de cette exécution.*

![Table de routage du serveur](tests-manuels/preuves-terminal/2026-12-24_server/routes-01.png)

*Figure 5 — `ip route` observé sur le serveur.*

#### 4.14.3 Connectivité Tailscale

Le ping de `sae-server` vers `100.64.0.3` a répondu trois fois, sans perte de paquets, avec des latences rapportées d'environ 18,9 à 25,3 ms. Le ping prouve la réponse ICMP du pair dans ce test, mais pas toutes les politiques de routage ni l'accessibilité de tous les ports.

![Ping Tailscale vers le client](tests-manuels/preuves-terminal/2026-12-24_server/ping-peer-01.png)

*Figure 5 — Ping réel de `100.64.0.3` depuis `sae-server`.*

#### 4.14.4 HTTP et VirtualHosts

Les deux requêtes HTTP à `webclient.fr` forcées vers `100.64.0.4` par `curl --resolve` renvoient `HTTP 200` : accueil et `/api/offers`. `--resolve` permet de conserver le nom HTTP tout en fixant l'adresse IP de connexion. Ce résultat établit une réponse HTTP 200 sur ce serveur pour ces chemins depuis l'environnement d'exécution; il ne démontre pas une résolution DNS publique.

![GET HTTP API](tests-manuels/preuves-terminal/2026-12-24_server/http-api-01.png)

*Figure 5 — GET `/api/offers`, résultat HTTP 200.*

![GET HTTP accueil](tests-manuels/preuves-terminal/2026-12-24_server/http-home-01.png)

*Figure 5 — GET `/`, résultat HTTP 200.*

#### 4.14.5 Validation Apache

`sudo -n apache2ctl configtest` renvoie `Syntax OK`, code retour 0. `sudo -n apachectl -S` renvoie également le code retour 0 et décrit les VHosts, alias, fichiers et ports. Cette commande d'inspection n'applique pas de modification. Les contrôles `systemctl status` et `ss` fournis lors du diagnostic précédent indiquaient Apache actif et des sockets en écoute sur 80/443.

![Syntaxe Apache](tests-manuels/preuves-terminal/2026-12-24_server/apache-configtest-01.png)

*Figure 5 — Validation de la syntaxe Apache.*

#### 4.14.6 HTTPS et certificat

Le GET HTTPS diagnostique avec `-k` retourne `HTTPS 200` et code retour 0. L'option `-k` contourne la vérification de la chaîne; ce succès confirme que le serveur répond au protocole HTTPS et sert une réponse, mais ne valide pas l'identité ni la confiance du certificat.

Le contrôle strict initial renvoyait le code curl 60 (`unable to get local issuer certificate`) depuis `sae-server`; il s’agissait d’un état antérieur, corrigé depuis. L’inspection OpenSSL rapporte `subject=CN=datamining.sae.fr`, `issuer=CN=datamining.sae.fr`, SAN `DNS:datamining.sae.fr` et une validité du 22 décembre 2026 au 26 mars 2029. Après comparaison d’empreinte et ajout du certificat public au magasin système de `sae-server`, le contrôle strict sans `-k` y réussit également. Les transcriptions détaillées des étapes et du résultat final sont dans `tests-manuels/RAPPORT_BUG_TLS_MAGASIN_CONFIANCE.md`.

Le certificat observé porte le SAN `DNS:datamining.sae.fr`, avec une période affichée du 22 décembre 2026 au 26 mars 2029. Les VM ont ensuite indiqué le 25 décembre 2026; `vbox` affichait `System clock synchronized: yes` et le service NTP actif. Le contrôle strict échouait initialement sur `sae-server` par absence d’émetteur reconnu. Après confirmation d’une empreinte identique sur `vbox` et `sae-server`, le certificat public a été installé sous `/usr/local/share/ca-certificates/datamining.sae.fr.crt` puis le magasin reconstruit. Le contrôle strict depuis `sae-server` a alors abouti avec `SSL certificate verify ok` et HTTP 200. Ne pas confondre ce test avec `curl -k`, qui désactive la vérification TLS.

![HTTPS strict — échec de validation de chaîne](tests-manuels/preuves-terminal/2026-12-24_server/https-strict-01.png)

*Figure 5 — HTTPS strict, code curl 60 et absence de code HTTP (`HTTPS 000`).*

![HTTPS diagnostique avec -k](tests-manuels/preuves-terminal/2026-12-24_server/https-diagnostic-01.png)

*Figure 5 — HTTPS répond HTTP 200 en mode diagnostic, sans validation de confiance.*

![Certificat servi par Apache](tests-manuels/preuves-terminal/2026-12-24_server/tls-certificate-01.png)

*Figure 5 — Sujet, émetteur, période et SAN lus sur le certificat présenté avec le SNI `datamining.sae.fr`.*

##### Analyse de l'incident selon la méthode STAR

**Situation.** Le laboratoire contient deux VM reliées par Tailscale : `vbox` (client, `100.64.0.3`) et `sae-server` (`100.64.0.4`). Apache sert `https://datamining.sae.fr/` avec un certificat dont le SAN correspond au nom. Le serveur répond en HTTPS, mais le premier `curl` strict exécuté depuis `sae-server` échoue avec le code 60 (`unable to get local issuer certificate`). Le même contrôle strict avait réussi depuis `vbox`.

**Tâche.** Distinguer un défaut de service, de nom/SNI, d’horloge ou de confiance locale; puis rendre la vérification stricte reproductible sur les deux VM sans recourir à `curl -k`.

**Actions.** Les requêtes HTTP et HTTPS ont été rejouées avec `--resolve datamining.sae.fr:443:100.64.0.4`, ce qui force l’IP tout en conservant le SNI et le nom vérifié. Les horloges ont été contrôlées; `vbox` a ensuite indiqué NTP actif et `System clock synchronized: yes`. OpenSSL a relevé le SAN, les dates et le sujet/émetteur. Les empreintes SHA-256 du certificat présenté depuis les deux VM correspondaient (`3A:6E:ED:CF:04:2F:54:64:D6:AC:5D:78:3E:9E:FE:9E:D4:1E:54:54:C6:53:B7:10:35:A1:0F:B3:AC:D5:FD:F7`). Après installation du certificat public dans `/usr/local/share/ca-certificates/datamining.sae.fr.crt`, `update-ca-certificates --fresh` signalait un doublon. L’audit a trouvé une seconde copie de la même feuille dans `/etc/ssl/certs/datamining.sae.fr-server.crt`, utilisée par Apache comme certificat serveur. Pour ne pas supprimer le certificat actif, une copie a été placée dans `/etc/apache2/ssl/`, le chemin `SSLCertificateFile` de `sae.conf` a été modifié, puis `apache2ctl configtest` a renvoyé `Syntax OK` et Apache a été rechargé. Après vérification TLS, l’ancien fichier sous `/etc/ssl/certs/` a été déplacé dans `/root/tls-audit/`. Aucune commande n’a utilisé `-k` pour les validations strictes.

**Résultat.** Depuis `vbox` et, après ajout du certificat au magasin local, depuis `sae-server`, curl strict affiche `SSL certificate verify ok`, le SAN correspond et Apache renvoie `HTTP/1.1 200 OK`. Les contrôles HTTP `GET /` et `GET /api/offers` ont également répondu `200`; Apache écoute sur 80/443. Le premier problème provenait du magasin de confiance incomplet de `sae-server`, et non d’une panne HTTP ou d’un nom/SNI incorrect. Le doublon a été éliminé du répertoire parcouru par `rehash` en séparant le certificat utilisé par Apache (`/etc/apache2/ssl/datamining.sae.fr-server.crt`) du certificat approuvé dans le magasin (`/usr/local/share/ca-certificates/datamining.sae.fr.crt`). Après déplacement de l’ancienne copie vers `/root/tls-audit/`, `update-ca-certificates --fresh` a affiché `149 added, 0 removed` et aucun avertissement de doublon. Seul l’avertissement indiquant que `ca-certificates.crt` contient plusieurs certificats reste; il concerne le bundle et n’empêche pas le contrôle TLS strict.

**Limite et bonne pratique.** L’installation directe d’une feuille auto-signée est acceptable pour ce laboratoire isolé après comparaison d’empreinte par un canal sûr. Pour plusieurs clients ou un service durable, créer une CA de laboratoire et faire signer une feuille serveur `CA:FALSE` avec SAN et `serverAuth`; distribuer seulement le certificat public de la CA. Ne jamais distribuer la clé privée. `curl -k` reste réservé au diagnostic et ne prouve jamais la confiance.

#### 4.14.7 Messagerie et sauvegarde

Les scripts et les documents du dépôt comprennent des tests d'acceptation mail (SMTP, IMAP/POP, clients) et sauvegarde/restauration. Ces résultats sont rapportés dans leurs environnements d'essai respectifs; les tests isolés en conteneur ne démontrent pas automatiquement une livraison de courriel externe ni un service public permanent. La rétention de six mois est une politique/configuration à tester par accélération ou simulation contrôlée; un essai court ne prouve pas six mois d'exploitation réelle. Les incidents Thunderbird/TLS sont décrits dans les documents annexés.

### 4.15 Tests et résultats

#### 4.15.1 Suite de provisioning

Dans les captures fournies, la commande `python3 -m unittest discover -s tests/provisioning -p 'test_*.py' -v` se termine par `Ran 47 tests` puis `OK`, code retour 0. Le transcript répartit la sortie sur deux images. Ce résultat concerne les tests unitaires/provisionnement du dépôt à l'état exécuté sur la VM; il n'est pas équivalent à la création réelle des ressources système externes.

![Première partie des tests provisioning](tests-manuels/preuves-terminal/2026-12-24_server/tests-01.png)

*Figure 5 — Première partie des tests unitaires; le bas de page indique qu'il s'agit de la suite de sortie.*

![Fin des tests provisioning](tests-manuels/preuves-terminal/2026-12-24_server/tests-02.png)

*Figure 5 — Fin de la suite : 47 tests, résultat `OK`, code retour 0.*

#### 4.15.2 Synthèse de la dernière exécution serveur

| Contrôle capturé | Résultat observé | Ce que cela démontre / ne démontre pas |
|---|---|---|
| Tests provisioning | 47 tests, `OK`, code 0 | Succès des tests unitaires de cette suite; pas preuve de provisioning externe |
| Interfaces et routes | Commandes réussies, détails sur captures | État réseau de la VM serveur pendant l'exécution |
| Ping `100.64.0.3` | 3/3 réponses, 0 % perte, code 0 | Connectivité ICMP inter-VM à cet instant |
| HTTP `webclient.fr/` | HTTP 200, code 0 | Réponse HTTP sur IP forcée via `--resolve` |
| HTTP `/api/offers` | HTTP 200, code 0 | Réponse API HTTP sur le chemin testé |
| HTTPS strict depuis `vbox` | `SSL certificate verify ok`, HTTP 200, sans `-k` | Nom/SAN et confiance validés dans le magasin de cette VM |
| HTTPS strict depuis `sae-server`, avant ajout du certificat | curl 60, `unable to get local issuer certificate` | Échec de confiance dans le magasin initial de cette VM |
| HTTPS strict depuis `sae-server`, après ajout et mise à jour du magasin | `SSL certificate verify ok`, HTTP 200, sans `-k` | Validation réussie après installation du certificat public localement |
| HTTPS `-k` | HTTP 200, code 0 | Réponse de l’endpoint en mode diagnostique; ne valide pas la confiance |
| Apache `configtest` / `-S` | Code 0, `Syntax OK` | Syntaxe et déclaration des VHosts vérifiées |
| Certificat via OpenSSL | Code 0; SAN attendu affiché | Certificat présenté inspecté; seule l'inspection ne rend pas la chaîne fiable |

#### 4.15.3 Résultats de tests rapportés dans la matrice

La matrice d'exécution contient 218 entrées au 26/12/2026, **toutes marquées `Réussi`** : le cas HOST-01 (compte d'hébergement avec mot de passe initial et accès SFTP) a été clos par un **canari complet** exécuté sur `sae-server` le 26/12/2026 (profil `SAE_LAB_MODE=shared`), qui a enchaîné six `PASS` — domaine local, hébergement (compte, quota appliqué, vhost, DNS, HTTP 200 avec marqueur), identifiants, **connexion SFTP réelle avec le mot de passe initial**, base `sae_prov_test`, **boîte mail réelle** (`Maildir`, mot de passe haché, quota, aucun secret en clair) — jusqu'à `LIVE CANARIES COMPLETED`. Un run final (commit `975f7f6`) y ajoute l'usage effectif : session IMAP authentifiée sur 993, authentification de soumission SMTP sur 587, et refus du dépassement de quota (1 Mio accepté, 60 Mio coupés). Les refus rencontrés pendant la séquence de mise au point étaient des défauts de l'outillage de test, corrigés un à un et couverts par des tests, jamais des gardes relâchées. Les cinq derniers cas (SGBD-01 à SGBD-05, deux déclinaisons SGBD du catalogue et migration d’un schéma legacy) ont été exécutés ce jour-là sur `sae-server` : suite `run_sgbd_suite.py --admin-via-sudo` verte, schémas jetables `dm_sgbd_*` créés puis supprimés, base partagée intacte. Ces résultats proviennent de plusieurs dates, outils et contextes. Elle recense notamment des cas de site et navigation, API, authentification, panier/commande, facture, console admin, responsive, mail et sauvegarde. Certaines exécutions ont été faites avec Playwright, d'autres avec tests PHP/Python, des jeux simulés, des environnements Docker ou des vérifications manuelles. Cette diversité est utile, mais le statut uniformisé « Réussi » masque la nature de la preuve si on ne lit pas les colonnes `Resultat_reel` et `Anomalie`.

Exemples de réserves consignées : la console admin comporte des scénarios simulés (la suite ADMIN sert une copie statique des vues PHP et une API en fixtures, ce qui valide l’interface et les appels d’API, pas la persistance réelle); des en-têtes de sécurité apparaissent en double dans une réponse; des avertissements TCPDF persistent; le HTTPS strict varie suivant le magasin de confiance du client; les rapports sont rattachés à des états de déploiement distincts. Les validations d'interface et celles de backend ne sont pas interchangeables.

#### 4.15.4 Procédure de reproduction documentée

Depuis la racine du dépôt, sur `sae-server`, les commandes utilisées dans l'exécution récente étaient :

```bash
SAE_SERVER_IP=100.64.0.4 SAE_CLIENT_IP=100.64.0.3 \
  python3 projet/tests-manuels/generer_preuves_terminal.py --role server
```

Les tests de l'API et les requêtes réseau sont lancés depuis le script. Pour contrôler le TLS sans désactiver sa validation, le GET strict est la référence; `curl -k` est uniquement un diagnostic. Pour diagnostiquer la chaîne et le nom, examiner également la sortie d'OpenSSL avec `-servername datamining.sae.fr` et comparer le certificat à une CA de laboratoire obtenue par un canal sûr.

Le générateur produit un sous-dossier horodaté de rôle et un Markdown de preuves. Les captures de la présente édition ont été fournies comme douze PNG séparés; elles sont conservées dans `tests-manuels/preuves-terminal/2026-12-24_server/`. Les sorties ne doivent pas être modifiées pour cacher un échec; seules la lisibilité et la présentation ont été uniformisées.

**Lancement d'un canari réel : une seule commande.** Le chemin manuel — exporter sept variables, activer la politique, lancer `--live`, la remettre au repos — a coûté trois runs sur quatre le 26/12/2026, et pas sur le code testé. `lancer-canari.sh` fait ces gestes dans l'ordre et les défait à la sortie :

```bash
# contrôle des préconditions, sans root, sans rien créer
bash projet/tests-manuels/lancer-canari.sh 9097 7023 canari20-verif --verifier

# canari réel (instantané de la VM jetable requis)
sudo bash projet/tests-manuels/lancer-canari.sh 9097 7023 canari20-$(date +%H%M) --snapshot-confirme
```

| Ce que le lanceur empêche | Constat du 26/12/2026 |
|---|---|
| Deux identifiants déjà utilisés | refus avant toute écriture si `tenants/<compte>`, l'espace de sauvegarde, le vhost, le marqueur de label ou l'un des deux comptes existent déjà |
| Politique laissée au repos | `1 contrôle(s) en échec : policy: AssertionError: policy must be enabled for the canary` — deux fois, parce que la remise au repos de la fin du run précédent n'était pas suivie d'une réactivation |
| Politique laissée activée | remise au repos par un `trap` de sortie, y compris quand le canari échoue ; `--garder-active` conserve l'état pour un diagnostic |
| Contrôle de la politique illisible | `FAILED: PermissionError` : `root_config()` faisait `stat()` sur `/etc/sae/customer-provisioning.json` depuis le compte `sae`, alors que `/etc/sae` est en `0700`. Le contrôle passe par `sudo stat` et nomme le propriétaire ou le mode fautif |
| Échec inattendu muet | l'handler imprime `fichier:ligne`, la fonction et le message : `FAILED at test-provisioning-live.py:481 in root_config: PermissionError: …` |

À la sortie, le lanceur affiche la commande de nettoyage des ressources qu'il laisse en place pour inspection. Les variables d'environnement documentées plus haut restent utiles pour reproduire un run à la main ; elles ne sont plus le chemin prescrit.

#### 4.15.5 Étude de cas — PROV-50 : un quota appliqué que personne ne savait lire

Le cas **PROV-50** (« espace de sauvegarde réservé avec le quota de l'offre ») a occupé quatre runs de canari et onze corrections successives. Il est détaillé ici parce qu'il est le plus instructif du projet : le défaut n'était pas dans le système, il était dans la manière de l'observer. Trois fois de suite, l'outillage a refusé un service qui fonctionnait : le défaut était dans la mesure, pas dans le système.

**Situation.** Le cahier des charges demande un espace de sauvegarde réservé, mis à jour quotidiennement et conservé six mois (§3.1), un accès client à cet espace (§4.2) et sa réservation au moment du provisionnement (§4.3). L'espace livré est `/var/backups/sae/clients/<compte>`, hors racine web, propriété d'un compte dédié `<compte>b` sans shell, dont le home *est* l'espace : le quota de l'offre s'y applique donc réellement. Le helper pose ce quota deux fois (hébergement et sauvegarde) et refuse la commande s'il ne peut pas le vérifier. C'est cette vérification qui a échoué.

**Symptôme.** Runs 9095/7021 puis 9096/7022 :

```text
REFUSED/FAILED SAFELY: helper rejected/failed a live canary (exit 1); stderr:
The 50 MiB quota of saec9096s7022b was not applied after two attempts
(expected 51200 KiB soft/hard, read nothing
 (Disk quotas for user saec9096s7022b (uid 996): no limited resources used)
 then nothing (...)).; stdout withheld (credentials)
```

Le compte d'hébergement, lui, recevait son quota. La conclusion « `setquota` n'applique rien » semblait donc établie — elle était fausse.

**Tâche.** Obtenir une garantie qui vaille : que le quota soit réellement appliqué *et* que le provisioning sache le prouver, sans jamais annoncer une limite qu'il n'a pas établie. La règle posée est celle du reste du projet : **pas de preuve, pas d'annonce**.

**Ce que quatre mesures ont établi, dans l'ordre.**

| Mesure | Ce qui a été observé | Ce que cela a changé |
|---|---|---|
| 1. Épreuve de contrainte (`sonde-quotactl.py --eprouver`) | Écriture de 60 Mio **en tant que le compte** : `dd` s'arrête à `52428800` octets avec `sda1: write failed, user block limit reached.` | La limite **est** appliquée. Le défaut est dans la lecture, pas dans l'écriture |
| 2. Lecture directe du noyau (`--lire`) | `Q_GETQUOTA` rapporte `souple=51200 stricte=51200` quand `quota -u` répond « no limited resources used » ; `/` est monté avec l'option `quota` (quotas journalisés), `quotaon -p` affiche « is on » en sortant 1 | Le noyau est le seul canal de lecture exact : `quotactl(Q_GETQUOTA)` |
| 3. Unité des valeurs | Une limite de 50 Mio s'écrit `51200` (blocs de 1 Kio) ; `52428800` est ignoré, et comparer la relecture (`51200`) à `52428800` fait refuser un quota juste | Unité mesurée (`--unites`), jamais supposée depuis un commentaire d'en-tête |
| 4. Écriture par appel système | `Q_SETQUOTA` avec `dqb_valid = 0` rend 0 **sans rien changer** (valeur 2048 posée, relecture toujours `51200`), alors que `setquota` écrit réellement | Partage définitif des rôles (ci-dessous) |

**La correction retenue, et pourquoi elle est asymétrique.** Sur cet hôte :

| Rôle | Canal retenu | Preuve qui l'établit |
|---|---|---|
| Écrire la limite | `setquota -u <compte> <blocs> <blocs> 0 0 /` | une limite posée ainsi arrête une écriture réelle à `52428800` octets |
| Relire la limite | `quotactl(Q_GETQUOTA)`, en blocs de 1 Kio | `51200` rapporté par le noyau quand `quota -u` ne voit rien |
| Témoins | `quota -u`, `repquota`, `quotasync` | acceptés quand ils fonctionnent (repli utile hors de cet hôte), jamais seuls |

`_apply_quota()` exécute donc `setquota`, relit par le noyau en acceptant les deux écritures de la même limite (`51200` blocs ou `52428800` octets : la même limite, pas deux valeurs différentes), synchronise et rejoue une fois si nécessaire, puis **refuse** au lieu d'annoncer. Le canari applique la même règle aux trois quotas (hébergement, sauvegarde, boîte) via `quota_matches()`, et son message d'échec porte les trois lectures (noyau, `repquota`, `quota -u`) pour que le diagnostic suivant soit immédiat.

**Résultat.** Chaîne vérifiée sur l'uid 996 avant le run final — la lecture suit l'écriture, donc aucun cache :

```text
limite actuelle          : ['51200', '51200']
après remise à zéro      : None                      # setquota 0 0 0 0 /
après setquota 51200 Kio : ['51200', '51200']
confirmation             : (True, "quotactl : 51200 / 51200 relus par le noyau pour l'uid 996")
```

Canari complet du 26/12/2026 (run `9096/7022`, label `canari16-1616`, commit `38f9648`), onze `PASS` puis `LIVE CANARIES COMPLETED`, dont la ligne qui échouait depuis trois runs et la preuve de contrainte exécutée par le canari lui-même :

```text
PASS: live client backup space (reserved outside the web root, dedicated read-only account, quota applied, six-month retention)
PASS: live per-client backup (rsync saec9096s7022 → /var/backups/sae/clients/saec9096s7022/2026-12-26, read-only 0555/0440)
PASS: live client backup read (SFTP as the backup account lists the dated snapshot)
sda1: write failed, user block limit reached.
PASS: live mailbox quota refuses the overflow (1 MiB accepted, 60 MiB cut short)
LIVE CANARIES COMPLETED. Resources remain on the disposable VM; revert its snapshot to clean up.
```

Le cas est passé de « Partiel » à « Réussi » dans le suivi (`SUIVI_PROVISIONNEMENT_REEL.csv`), avec les quatre mesures, la chaîne ci-dessus et le commit en preuve.

**Ce que cette étude de cas a changé dans la méthode.** Cinq règles sont depuis appliquées partout ailleurs dans le projet :

1. **Le noyau arbitre, pas la commande.** Une commande qui rend 0 ne prouve rien ; on lit l'état réel par l'interface qui l'applique (`quotactl`, `sshd -t`, `apache2ctl configtest`, `dd` sous contrainte).
2. **Une mesure doit pouvoir contredire l'hypothèse.** `--eprouver` a été écrit précisément parce que relire sa propre valeur ne prouve rien. De même pour la suspension d'un site : le helper interroge maintenant le vhost au lieu de croire son fichier.
3. **Les unités se mesurent.** `--unites` existe parce que `51200` et `52428800` désignent la même limite selon la convention, et qu'un facteur 1024 ne se voit pas dans un test unitaire.
4. **Deux canaux valent mieux qu'un, mais un seul décide.** `quota -u`, `repquota` et `quotactl` sont lus ; c'est le noyau qui tranche, et le message d'échec conserve les trois pour ne pas recommencer le diagnostic.
5. **Un correctif non prouvé reste une hypothèse.** Un correctif n'entre dans le code qu'une fois confirmé par une mesure ; tant que ce n'est pas le cas, il reste à l'état d'hypothèse et n'est pas conservé « au cas où ».

**Ce que cette section ne prouve pas.** Le quota est appliqué **par uid** : il protège chaque espace, pas la somme consommée par un client (écart documenté). `quota -u` et `repquota` restent muets sur cet hôte, ce qui est une particularité mesurée de `sae-server` (quotas journalisés) et non une propriété générale ; le partage « `setquota` écrit / `quotactl` relit » a été établi sur cette machine et cette version de noyau, et c'est pourquoi le helper accepte aussi la lecture par commande quand elle fonctionne. Enfin, rien ici ne prouve la rétention à six mois dans la durée : elle est vérifiée par la purge des instantanés au-delà de 180 jours, sur un seul cycle.

**Complément du 26/12/2026 — les deux plafonds de messagerie, mesurés.** Le quota de boîte était prouvé par une écriture qui s'arrête, c'est-à-dire par la couche système de fichiers. Deux chiffres du §4.7 du cahier restaient hors mesure : les **5 Mo par message** (une valeur dans `main.cf`, dont le refus n'était observé que dans l'image mail jetable) et le **1 Go par boîte côté Dovecot** (`quota_rule = *:storage=1G`, jamais vu refuser quoi que ce soit). Le canari `canari20-1701` (run `9097/7023`, `sae-server`) les mesure :

```text
PASS: live SMTP message size limit is 5242880 bytes on the host (postconf)
PASS: live SMTP refuses a 6291456 byte message (552 5.3.4 Message size exceeds fixed limit)
PASS: live Dovecot mailbox quota is 1048576 KiB (1 GiB) for saec9097s7023m1
PASS: live Dovecot quota plugin refuses 3 MiB under a 2 MiB limit (1 MiB accepted); the host applies storage=1G
PASS: quota probe messages expunged from saec9097s7023m1 INBOX
```

| Mesure | Ce qu'elle établit | Ce qu'elle n'établit pas |
|---|---|---|
| `postconf -h message_size_limit` = 5 242 880 | la valeur que l'hôte applique, lue là où Postfix la lit | qu'un message est refusé : une configuration ne refuse rien |
| envoi authentifié de 6 Mio sur 587 | le serveur refuse un message au-delà du plafond, en soumission authentifiée, avec `552 5.3.4` | le comportement entre 5 et 6 Mio, ni le sort d'un message à exactement 5 Mio |
| `doveadm quota get` = 1 048 576 Kio | la limite que le plugin applique réellement à cette boîte | qu'une boîte atteigne un jour 1 Go |
| refus de 3 Mio sous `*:storage=2M` | le plugin refuse, sur la même règle que le 1 Go de l'hôte | le refus *pile à 1 Go* : la valeur n'est pas atteinte |

Le refus Dovecot est provoqué sous une limite de 2 Mio, pas de 1 Go, et c'est un choix explicite : écrire un gigaoctet sur une VM qui dispose de 8,4 Go libres coûterait plus que le mécanisme ne l'exige, alors que la règle est paramétrée. L'override passe par `-o plugin/quota_rule`, donc ni `/etc/dovecot` ni le service ne sont touchés ; la limite obtenue est **relue avant d'être utilisée**, faute de quoi un refus sous un override ignoré ne prouverait rien. Les deux messages de sonde portent un sujet identifiable et sont retirés ensuite (`PASS: quota probe messages expunged`). Le contrôle ne se contente pas d'un refus : une écriture de 1 Mio sous la même limite doit passer, sans quoi le refus pourrait venir d'une boîte cassée plutôt que du quota.

La ligne `CD-4.7-QUOTAS` de la matrice de traçabilité passe de « Partiel » à **« Livré et prouvé »**, avec la réserve nommée : le refus à 1 Go pile n'a pas été atteint, le mécanisme qui l'applique est mesuré, la valeur d'hôte est lue. Contrat de source : `tests/provisioning/test_quota_boundaries.py`, trente-cinq contrôles sur les analyseurs, les refus attendus, l'ordre des mesures et la validation de l'override avant usage.

#### 4.15.6 Étude de cas — suspension d'un service : une colonne qui ne suspendait rien

Le cas **PROV-62** (« suspension d'un service : effet système réel ») est le second cas où le projet a dû apprendre à prouver un effet au lieu de le déclarer. Contrairement à PROV-50, le défaut n'était pas dans la mesure : il était dans le produit. Suspendre un service changeait une colonne et rien d'autre.

**Situation.** Le cahier des charges demande qu'une facture impayée entraîne une suspension du service après relances (§4.4) et que le client dispose d'un accès à son hébergement (§4.2). Jusqu'au 26/12/2026, l'application écrivait `services.statut = 'suspendu'` — à la main par l'API d'administration, ou automatiquement à la troisième relance d'impayé — et s'arrêtait là. Le site du client continuait d'être servi, l'accès SFTP restait ouvert : le client pouvait lire la mention « suspendu » sans qu'aucun de ses moyens d'accès ne change.

**Symptôme.** Deux effets attendus, aucun obtenu :

| Ce qu'exige la suspension | Ce qui se produisait |
|---|---|
| Le site n'est plus servi | `200` avec la page du client, sans interruption |
| L'accès SFTP est fermé | session SFTP authentifiée, `/public` listé |
| La base le dit | `services.statut = 'suspendu'` — la seule chose qui changeait |

Le défaut est donc double : une **capacité absente** côté serveur, et une **trace en base qui affirme un effet qui n'a pas eu lieu**. Le second point est le plus grave : une colonne « suspendu » sur un service qui répond, c'est un mensonge de l'application à son propre sujet.

**Tâche.** Obtenir un effet réel et une preuve de cet effet, en gardant la règle du projet : **pas de preuve, pas d'annonce**. Trois exigences en découlent : (1) le site doit cesser d'être servi ; (2) l'application ne doit rien tracer qu'elle n'ait appliqué ; (3) la preuve ne doit pas être la relecture du fichier que l'on vient d'écrire.

**Ce que le helper fait désormais.** Une ressource `suspension` (`state: "suspendu" | "actif"`) est acceptée par le helper root, à côté des ressources de provisioning :

| Élément | En suspension | Au rétablissement |
|---|---|---|
| vhost `<compte>.conf` | `403` avec la raison en `ErrorDocument` **littéral** (marqueur `SAE-SERVICE-SUSPENDU`), `DocumentRoot` sur un répertoire de refus vide, `DirectoryIndex disabled`, `Require all denied`, TLS conservé | vhost de service réécrit, `Require all granted` |
| `sshd_config` | bloc `Match User <compte>` retiré, `sshd -t` puis rechargement | bloc reconstruit à l'identique |
| compte, quota, certificat, espace de sauvegarde | intacts — rien n'est recréé | intacts |

Le compte de sauvegarde `…b` **reste ouvert** : c'est un choix assumé, le client conserve la lecture de ses archives pendant la suspension de son hébergement. Ce point est écrit ici pour ne pas laisser croire que la suspension coupe tous les accès.

**La preuve retenue : interroger le vhost, pas relire le fichier.** Après le rechargement d'Apache, le helper lance `curl --silent --show-error --max-time 10 --resolve <nom>:443:<adresse de labo> --cacert <certificat du site> --write-out '\n%{http_code}' https://<nom>/` et exige `403` **avec** le marqueur en suspension, `200` **sans** lui au rétablissement. `--resolve` évite de dépendre du résolveur ; `--cacert` vérifie la chaîne et le nom. Le résultat renvoyé porte cette preuve (`verified`), et l'échec est explicite : `the suspension could not be proven`.

**Le défaut que cette preuve a elle-même révélé.** Premier run réel, le 26/12/2026 (identifiants `9096/7022`, label `canari17-1626`) : le vhost répond `404`, pas `403`. Cause : son `DocumentRoot` désignait `/var/www/sae/suspended`, un répertoire de refus qu'aucune étape ne créait. Un `DocumentRoot` absent fait répondre `404` à Apache — le refus n'était donc jamais lu par le visiteur, et la preuve refusait, à juste titre, d'annoncer la suspension. Correction : le helper crée ce répertoire vide (root, `0755`) avant d'écrire le vhost, ajoute `DirectoryIndex disabled` pour qu'aucun index ne prenne la place du refus, refuse la commande s'il ne peut pas le créer, et **nomme le répertoire à vérifier** quand un `404` revient. La leçon est la même qu'en §4.15.5 : un test qui aurait comparé le vhost à lui-même aurait été vert avec ce défaut.

**Deux corrections écartées, et pourquoi.**

| Piste | Pourquoi elle a été écartée |
|---|---|
| Suspension « colonne seule » (`services.statut`) | C'est le défaut d'origine : le client garde ses accès et la base affirme le contraire |
| Page de refus dans un fichier (`suspendu.html`, `chmod 755`) | Le refus dépend alors d'un fichier, d'un droit de traversée et du bon vouloir d'un index ; remplacé par un `ErrorDocument` littéral : aucun fichier, aucun module, aucun repli sur la page par défaut d'Apache |
| Annoncer la suspension sur la foi du vhost réécrit | C'est exactement ce que le `404` a démenti ; remplacé par l'interrogation du site |

**Deux tests qui avaient tort, découverts sur l'hôte.** La suite PHP ne peut pas être exécutée dans l'environnement de rédaction (pas de binaire `php`) ; les tests ont donc été écrits puis lancés sur `sae-server`, et deux d'entre eux étaient faux sans que le code le soit :

| Test | Défaut du test | Effet observé |
|---|---|---|
| `ProvisioningGatewayTest` | l'opt-in de labo `SAE_ALLOW_SIMULATED_PAYMENT_PROVISIONING=1` n'était pas retiré avant le bloc « suspension » | la passerelle **appelait réellement** le helper privilégié au lieu d'être refusée avant lui : `[provisioning] helper failed (exit 1): System provisioning is disabled in the root-owned config.` dans la sortie de la suite |
| `ServiceStateTest` | `"'state' => $status"` écrit entre guillemets doubles : PHP interpolait `$status` | `PHP Warning: Undefined variable $status … on line 48` |

Les deux sont instructifs pour la soutenance : un test de garde n'est un test de garde que s'il s'exécute dans un environnement où l'action interdite est possible et **n'a pas lieu**. Ici, le test croyait éprouver un refus et déclenchait l'appel qu'il devait empêcher.

**Résultat.** Après correction, la suite complète relancée sur `sae-server` est verte (394 tests PHP, 164 tests Python de provisionnement, 5 étapes sur 5, 0 échec), et le canari repassé le 26/12/2026 (identifiants `9096/7022`, label `canari18-1635`, commit `67f95ed`) est entièrement vert — quinze `PASS` puis `LIVE CANARIES COMPLETED` :

```text
PASS: live hosting suspension (HTTPS refused in 403 with a reason, SFTP access closed)
PASS: live hosting reactivation (site and SFTP access restored)
```

La suspension est donc prouvée là où elle doit l'être : sur un vrai site, par une requête réelle, avec un statut et un texte que le visiteur reçoit. Le cas est passé à « Réussi » dans `SUIVI_PROVISIONNEMENT_REEL.csv` (ligne **PROV-62**), avec le run et le commit en preuve.

**L'ordre applicatif, qui est la moitié du problème.** Un effet système ne suffit pas si l'application peut écrire en base un état qu'elle n'a pas appliqué. L'application passe donc par un point unique (`ServiceState::apply()`) qui applique l'état **avant** l'`UPDATE` : l'API d'administration répond `502` et laisse `services.statut` inchangé si le helper refuse, et la troisième relance de facture est annulée plutôt que tracée. En simulation ou pour un service jamais provisionné, rien n'est appelé : la base reste la seule trace, comme avant.

**Ce que cette section ne prouve pas.** (1) Le chemin complet « API d'administration → helper → site » n'a pas été exercé de bout en bout par un run réel : le canari appelle le helper directement, et l'ordre système → base est établi par les tests PHP (`ServiceStateTest`, `ProvisioningGatewayTest`) et par un contrat statique, verts sur `sae-server` mais pas par une commande HTTP réelle. (2) Le `403` dépend de l'existence du répertoire de refus : créé par le helper, il peut être supprimé à la main ; le message d'échec le nomme, mais rien ne l'empêche. (3) Le certificat est auto-signé : le `403` est authentique, la confiance du navigateur ne l'est pas (écart documenté au §4.15). (4) Une seule machine et une seule version d'Apache ont été éprouvées. (5) Le rétablissement n'est pas self-service : le client ne peut pas lever sa propre suspension, seul l'exploitant ou le paiement le fait.

#### 4.15.7 Étude de cas — sauvegarde : la copie existe, la restauration n'est pas prouvée

Troisième étude de cas, de nature différente des deux précédentes : ici le produit n'a pas été pris en défaut par une mesure, c'est **l'état des preuves** qui a été mis à plat. Le cahier des charges demande de « sauvegarder les données et fichiers selon la fréquence et la rétention cible, puis permettre une restauration contrôlée » (F10), et le rapport s'est imposé la règle inverse de l'habitude : **la présence d'un fichier de sauvegarde n'est pas une preuve de restauration réussie**. Cette section indique, pour chaque élément, ce qui est mesuré, ce qui est supposé et ce qui n'est pas prouvé.

**Situation — ce qui est livré.** Le dispositif se lit dans le code, pas dans un discours :

| Élément | Valeur constatée dans le dépôt |
|---|---|
| Planification | `0 3 * * * root /usr/local/sbin/sae-backup.sh` |
| Instantané global | `/var/backups/sae/<date>`, dump `datamining.sql.gz`, `latest` publié par `.latest.new` puis renommage — donc **jamais** sur un échec de dump |
| Espace par client | `/var/backups/sae/clients/<compte>/<date>`, compte `<compte>b` sans shell, répertoires `0555`, fichiers `0440`, `latest` propre à l'espace |
| Rétention | `RETENTION_DAYS = 180` dans les deux modules (`backups.py`, `client_backups.py`) |
| Restauration | `tests/provisioning/restore_backup_snapshot.sh`, lancé à la main, en root |

**Symptôme — ce qui manque pour pouvoir dire F10 tenu.** Le défaut n'est pas un comportement faux : c'est une affirmation qui n'a pas encore de preuve.

| Élément | Niveau | Ce qui l'établit |
|---|---|---|
| Création de l'instantané, dump, `latest` publié seulement après succès | **mesuré** | `test_snapshot_copies_source_dumps_database_updates_latest_and_prunes_old_data` et `test_dump_failure_does_not_publish_a_new_latest_snapshot`, verts |
| Espace de sauvegarde par client, copie réelle, lecture par le client | **mesuré sur l'hôte** | canari `9096/7022` du 26/12/2026 (label `canari18-1635`) : `PASS: live per-client backup (rsync … read-only 0555/0440)` et `PASS: live client backup read (SFTP as the backup account lists the dated snapshot)` |
| Rétention de six mois | **mesuré en simulation** | `test_retention_keeps_six_months_and_prunes_older_snapshots` et `run_backup()` rejoué sur des instantanés synthétiques : 181 jours purgé, 179 conservé |
| Exécution réelle du cron à 03:00 | **mesuré le 26/12/2026** | trois exécutions de `cron` relevées à `03:00:01` les 24, 25 et 26 décembre, et trois instantanés datés correspondants — détail au §4.15.8 |
| Restauration d'un instantané réel | **mesuré le 26/12/2026** | script exécuté sur `sae-server` : 13 tables restaurées, sentinelle intacte, copie identique — détail et transcriptions au §4.15.8 |
| Restauration côté client (self-service) | **absent** | aucune route, aucune commande, aucun bouton : le client lit son historique, il ne peut pas le remettre en place |

Deux colonnes de ce tableau disent des choses différentes, et c'est le cœur de la section : « la copie est prouvée » (elle existe, elle est lisible par son destinataire, elle est en lecture seule) et « la restitution est prouvée » (on remet les données en service) ne sont pas le même fait. Le canari prouve le premier ; le second n'a pas encore de run.

**Le dispositif de restauration, et pourquoi il est aussi contraint.** `restore_backup_snapshot.sh` refuse de tourner sans root, exige un instantané situé sous `/var/backups/sae`, vérifie l'archive (`gzip -t`), et **refuse de télécharger une image Docker** (`docker image inspect`, aucun `docker pull`). Il crée un réseau `--internal` sans port publié, monte l'instantané en lecture seule (`:ro`), attend que le processus 1 du conteneur soit `mariadbd` (l'image démarre d'abord un serveur temporaire pour initialiser ses comptes — d'où les faux verts classiques), importe le dump **uniquement** dans ce conteneur, vérifie qu'il y a des tables dans `datamining`, vérifie une **sentinelle indépendante** (`restore_control.sentinel`) qui ne vient pas du dump, copie l'arborescence en `cp -a` puis la compare par `diff -qr`, rejoue `run_backup()` sur des instantanés temporaires pour la rétention, et nettoie par `trap cleanup EXIT`.

Chaque contrainte répond à un risque précis : importer dans le service actif écraserait les données vivantes (interdit) ; `:ro` empêche la restauration de modifier sa propre source ; la sentinelle distingue « le dump s'est importé » de « le conteneur était déjà initialisé » ; le test du PID 1 évite de valider un import dans le serveur temporaire d'amorçage ; l'absence de `docker pull` garantit qu'aucun hôte sans réseau ne se met à jour tout seul.

**Trois raisonnements écartés.**

| Affirmation tentante | Pourquoi elle est refusée ici |
|---|---|
| « l'instantané existe, pèse N octets, `latest` pointe dessus : la sauvegarde est bonne » | c'est un état du stockage, pas une restitution ; un dump tronqué passe `gzip -t` et échoue à l'import |
| « le script de restauration est écrit et son contrat est testé, donc la restauration est assurée » | le test vérifie la **présence** des gardes dans le script (`--internal`, `:ro`, `trap`, `cat /proc/1/comm`…), pas leur exécution : c'est un test de source, utile et insuffisant |
| « restaurer par-dessus le service actif pour aller plus vite » | cela remplace l'état courant sans retour possible : une erreur de lecture deviendrait une perte de données |

**Ce qu'il fallait pour clore F10, et qui a été fait depuis.** La commande est celle du document d'acceptation, et elle a été lancée le 26/12/2026 sur `sae-server` — la suite est au §4.15.8 :

```bash
sudo bash tests/provisioning/restore_backup_snapshot.sh /var/backups/sae/latest mariadb:10.11.19
```

Les quatre lignes attendues (`PASS : rétention testée…`, `PASS : dump importé; N tables trouvées dans datamining.`, `PASS : sentinelle préservée…`, `PASS : copie des fichiers identique au snapshot.`) ont été obtenues, et le run a produit un résultat supplémentaire que le protocole n'attendait pas : un conteneur résiduel daté du 24/12 (§4.15.8). Il manque en revanche toujours, pour les fichiers du client, une procédure de restitution vers un répertoire cible avec comparaison d'empreintes : le script compare l'arborescence dans un répertoire temporaire, il ne remet rien en service.

**Décision assumée : pas de restauration self-service.** Le client lit son historique (`latest`, en lecture seule) mais ne peut pas écraser son état courant. Motifs : une restitution est destructive par nature ; le compte client n'a ni shell ni droits ; l'opération doit rester auditable et passer par `sudo`. C'est un écart **documenté**, pas un oubli — la matrice de couverture le porte en tant que tel, et le suivi de campagne maintient `BACKUP-03` à « Non exécuté » plutôt que de le passer en « Réussi » sur la foi du script.

**Ce que cette section ne prouve pas.** (1) Aucune restitution de fichiers vers un client ni retour en service : le run du 26/12/2026 valide le dump et la copie, il ne remet rien en place. (2) Aucun historique de six mois écoulés n'existe : la rétention est éprouvée par des `mtime` injectés, ce qui ne teste ni le fuseau horaire, ni les changements de date, ni les instantanés incomplets. (3) Rien ne prouve l'intégrité dans le temps (pas d'empreintes signées, pas de copie hors site) : un stockage local distinct n'est pas une sauvegarde au sens strict. (4) `rsync --delete` peut supprimer une destination erronée ; la garde est que la destination reste le seul instantané du jour, ce qui est une contrainte de code, pas une preuve d'exploitation. (5) Le cron installé n'a été vu s'exécuter par personne : le canari appelle le même code, pas la planification.

#### 4.15.8 Étude de cas — la restauration mesurée : 13 tables, et un résidu de deux jours

Le §4.15.7 laissait la restauration au niveau « non prouvé ». Cette section rapporte le run qui la mesure, sur `sae-server`, le 26/12/2026. Il a établi ce qu'on attendait, et rien de plus : il a aussi trouvé, en vérifiant l'isolat, un conteneur laissé par un run interrompu deux jours plus tôt.

**Situation — ce qu'il fallait exécuter.** Le protocole est celui du document d'acceptation (et non un protocole improvisé le jour du run) : vérifications préalables en lecture seule, création d'un instantané si nécessaire, exécution du script avec conservation intégrale de la sortie, puis contrôle externe que l'isolat n'a rien laissé. La règle appliquée est celle des deux études précédentes : le résultat du script ne vaut que ce que vaut le contrôle qui le suit.

**Ce que les vérifications préalables ont établi (mesuré).**

| Constat | Valeur relevée |
|---|---|
| Instantanés présents | `2026-12-24`, `2026-12-25`, `2026-12-26`, plus le répertoire `clients/` |
| Pointeur stable | `latest -> /var/backups/sae/2026-12-26` |
| Contenu de l'instantané | `back`, `front`, `storage`, `datamining.sql.gz` |
| Image MariaDB | `mariadb:10.11.19` présente **localement** — le script n'a donc rien eu à télécharger |
| Espace disque | 8,4 Go utilisés sur 19 Go, 9,3 Go libres sur `/` |

Un instantané a été réécrit à 16:41 pour dater la mesure (écriture additive sous `/var/backups/sae`, dite dans la preuve) : c'est celui-là qui a été restauré, pas celui de 03:00.

**La mesure.** Dépôt de la VM au commit `a6cadd5`, script de restauration inchangé depuis `a30c7b4` ; instantané de 28 066 698 octets, image locale, et la MariaDB jetable mise en route :

```text
Snapshot : /var/backups/sae/2026-12-26 (28066698 octets)
Image locale : mariadb:10.11.19
MariaDB finale de test démarre… 160/180 s
PASS : rétention testée en espace temporaire (snapshot 181 jours purgé, 179 jours conservé).
PASS : dump importé; 13 tables trouvées dans datamining.
PASS : sentinelle préservée : restore-isolated-ok
PASS : copie des fichiers identique au snapshot.
Nettoyage automatique du conteneur isolé et du répertoire temporaire.
```

Les trois-quarts de l'attente viennent du démarrage de la MariaDB finale du conteneur : l'image démarre d'abord un serveur temporaire pour créer ses comptes, et le script refuse de compter ce serveur-là comme prêt (`cat /proc/1/comm` doit valoir `mariadbd`). C'est précisément le faux vert que cette contrainte évite : un import lancé trop tôt serait accepté par le serveur d'amorçage, puis perdu avec lui.

**L'isolat — et le résidu qu'il a révélé.** Le contrôle externe donne trois zéros et une anomalie :

| Contrôle | Résultat |
|---|---|
| Conteneurs `sae-backup-restore-test-*` | **1** — `sae-backup-restore-test-108393`, état `Created`, créé le 24/12/2026 à 11:33 |
| Réseaux `sae-backup-restore-net*` | 0 |
| Répertoires `/tmp/sae-backup-restore.*` | 0 |
| Service actif | `mariadb` toujours `active` |

Le conteneur résiduel n'appartient pas au run du 26/12 : sa date est celle du 24/12, son état est `Created` (jamais démarré), et son nom **n'a pas** le suffixe aléatoire que le script actuel ajoute (`$$-${RANDOM}`) — alors que les trois essais du 24/12 visibles dans `syslog` (`sae-backup-restore-test-116830-15252`, `-120884-1799`, `-125326-18191`) le portent : c'est un résidu d'une version antérieure du script, laissé par un run interrompu de ce jour-là. Le run du 26 n'a donc rien laissé derrière lui ; mais deux jours durant, personne n'a vu ce conteneur. Il a été retiré à la main (`docker rm -f sae-backup-restore-test-108393`), et le même filtre relu dans la foulée rend `0` : le résidu est un incident d'exploitation du 24/12, pas un défaut du run du 26/12 — mais il a fallu le chercher pour le savoir.

Ce que cela dit du dispositif : le nettoyage du script se termine par `|| true`, donc un échec de suppression ne s'entend pas. C'est pourquoi le contrôle de propreté est **externe** au script : demander au script de prouver sa propreté serait circulaire, et l'étape 4 du protocole est ce qui a trouvé quelque chose.

**Ce que ce run établit (mesuré).**

| Fait | Mesure qui l'établit |
|---|---|
| Le dump d'un instantané réel s'importe intégralement | 13 tables dans `datamining`, code retour 0 |
| L'import n'est pas confondu avec l'initialisation de l'image | sentinelle `restore_control.sentinel` = `restore-isolated-ok` après import |
| La copie des fichiers est fidèle au snapshot | `diff -qr` sans aucune différence |
| La politique de rétention fonctionne sur son code réel | 181 jours purgé, 179 conservé, `latest` repointé |
| Le service actif n'a pas été touché | `mariadb` `active`, base active non réimportée |
| Rien n'a été téléchargé | image locale exigée et utilisée |

**Ce que ce run n'établit pas.**

1. **Aucune restitution de fichiers vers un client** : le script compare l'arborescence dans un répertoire temporaire, il ne remet rien en service, et il n'existe pas de procédure de restauration ciblée d'un fichier ou d'un répertoire client.
2. **Aucun retour arrière réel** : remettre un instantané à la place de `/var/www/sae` ou de la base active n'a été ni conçu ni essayé.
3. **Aucun six mois écoulés** : la rétention est éprouvée par des `mtime` injectés (181 / 179 jours), pas par un historique réel.
4. **Aucune intégrité dans le temps** : pas d'empreintes signées, pas de copie hors site ; un stockage local distinct n'est pas une sauvegarde au sens strict.
5. **Un seul environnement** : un instantané, une VM, une version de MariaDB.
6. **Aucune garantie sur la suite** : une mesure ne fait pas une surveillance ; rien ici n'alerte si le cron cesse de tourner demain.

**Le cron, qui n'était qu'un indice.** Le journal du shim ne porte pas d'horodatage — la ligne cron redirige vers `/var/log/sae-backup.log` par `>>`, donc le fichier ne contient que `[sae-server] Sauvegarde créée : …`. La preuve d'une exécution planifiée vient donc de `cron` lui-même, et elle existe :

```text
déc. 24 03:00:01 sae-server CRON[102588]: (root) CMD (/usr/local/sbin/sae-backup.sh >> /var/log/sae-backup.log 2>&1)
déc. 25 03:00:01 sae-server CRON[136250]: (root) CMD (/usr/local/sbin/sae-backup.sh >> /var/log/sae-backup.log 2>&1)
déc. 26 03:00:01 sae-server CRON[2785]: (root) CMD (/usr/local/sbin/sae-backup.sh >> /var/log/sae-backup.log 2>&1)
```

Trois exécutions, trois jours consécutifs, à `03:00:01`, et six lignes dans le journal du shim — deux par passage, une ligne vide puis le message — pour exactement les trois dates des instantanés. La tâche planifiée cesse donc d'être un indice : elle est mesurée. Ce que cela n'établit pas pour autant : qu'elle continuera de tourner demain sans surveillance (§4.19), ni qu'un échec de dump serait remonté à quelqu'un.

**Un écart interne corrigé au passage.** La matrice d'exécution portait `BACKUP-03` en « Réussi » avec « 10 tables restaurées », **sans date**, alors que le suivi de campagne du 11/12/2026 portait le même cas en « Non exécuté ». Les deux ne pouvaient pas être vrais simultanément. Le relevé du 26/12 en compte **13** ; l'écart de nombre est cohérent avec les migrations ajoutées depuis (`facture_lignes`, offres SGBD), mais ce n'est pas établi par une mesure. La matrice est désormais datée et rattachée à une commande reproductible.

**Conséquences dans les documents.** `BACKUP-03` passe à « Réussi » avec la date, l'instantané, l'image et les quatre lignes `PASS` ; `PROV-52` (« restauration vérifiée ») quitte « Non exécuté » ; `PROV-51` (tâche quotidienne) passe à « Partiel » — le cron est un indice, pas un relevé ; la ligne F10 du tableau des exigences cesse d'être un « non établi » global.

**Décision inchangée : pas de restauration self-service.** Ce run ne la change pas : il valide le dump et la copie, pas la restitution. Rendre au client le pouvoir d'écraser son état courant demanderait une conception (quota de versions, confirmation, journal) qui n'existe pas et qui n'a pas été improvisée.

#### 4.15.9 Bilan de la chaîne de sauvegarde — état des preuves au 26/12/2026

Les deux études précédentes (restauration, planification) ont fermé quatre cas en une journée. Comme ces preuves sont dispersées entre le suivi, la matrice et les annexes, cette section les rassemble en un seul tableau, avec le renvoi qui permet de vérifier chaque ligne plutôt que de la croire.

| Élément de la chaîne | Niveau de preuve | Ce qui l'établit |
|---|---|---|
| Copie globale datée, dump `datamining.sql.gz`, `latest` publié seulement après succès | **mesuré** | tests d'acceptation verts (§4.15.7) ; instantanés `2026-12-24` à `2026-12-26` sur l'hôte |
| Planification quotidienne à `03:00` | **mesuré le 26/12/2026** | `journalctl -u cron` : `03:00:01` les 24, 25 et 26 décembre ; six lignes dans le journal du shim |
| Espace de sauvegarde par client, lecture par le client | **mesuré sur l'hôte** | canari `9096/7022` (label `canari18-1635`) : `read-only 0555/0440`, lecture SFTP de l'instantané daté |
| Rétention de 180 jours | **mesuré en simulation** | 181 jours purgé, 179 conservé, `latest` repointé |
| Restauration du dump dans un isolat | **mesuré le 26/12/2026** | 13 tables dans `datamining`, sentinelle intacte, copie identique, service actif non touché (§4.15.8) |
| Restitution de fichiers à un client | **mesurée le 26/12/2026** | outil `restore_client_files.sh` exercé sur `saec9096s7022` : 1 fichier, 8 223 octets, empreintes du service identiques avant/après, trois refus éprouvés (§4.15.10) |
| Retour arrière réel (remplacer `/var/www/sae` ou la base active) | **non conçu** | aucune procédure, aucun essai |
| Six mois réellement écoulés | **non prouvé** | rétention éprouvée par `mtime` injectés, pas par un historique |
| Intégrité dans le temps (empreintes signées, copie hors site) | **absent** | aucune signature, aucune duplication hors de la machine |
| Supervision : un échec de dump ou de cron alerte quelqu'un | **absent** (constaté §4.15.11) | pas de `MAILTO`, sortie redirigée vers un journal non lu, aucun contrôle de fraîcheur, aucun marqueur d'échec |

**Ce que ce tableau dit en une phrase.** La chaîne est solide de la copie jusqu'à l'import de contrôle, et la restitution vient d'être outillée : on sait prouver qu'une sauvegarde existe, qu'elle est lisible par son destinataire, qu'elle se conserve et qu'elle s'importe dans un isolat ; on sait désormais extraire une copie fidèle des fichiers d'un client sans toucher au site, et le mesurer ; on ne sait toujours pas remettre ces fichiers en place de façon outillée, ni revenir en arrière sur le service actif.

**Pourquoi ce découpage est assumé.** Chaque maillon coûteux a été choisi en fonction du risque réel : la *copie* évite la perte silencieuse, la *rétention* évite la perte différée, la *restauration en isolat* évite le faux vert d'un dump illisible. La *restitution* n'a pas été improvisée parce qu'elle est destructive par nature et qu'elle demande une conception (choix de la version, confirmation, journal) — l'écrire à moitié serait pire que l'absence, puisque le client croirait pouvoir revenir en arrière.

**Ce que ce bilan n'est pas.** Ce n'est pas une conformité : aucune exigence ne s'y trouve « validée » par cette seule section, chaque ligne renvoie à une mesure ou à une absence. Ce n'est pas non plus une garantie dans le temps : une mesure datée du 26/12/2026 ne dit rien du comportement du même dispositif dans trois mois, et rien ici n'alerte si le cron s'arrête.

#### 4.15.10 Étude de cas — restitution des fichiers : du geste non outillé au geste prouvé

Le §4.15.9 laissait une ligne « absent » : la restitution des fichiers d'un client. Ce n'était pas un oubli de documentation, c'était une capacité manquante — le script de restauration comparait une arborescence temporaire, il ne restituait rien. Cette section décrit l'outil écrit pour combler l'écart, et la mesure faite sur `sae-server` le 26/12/2026.

**Situation.** Le client dispose de deux accès SFTP : le sien, confiné à son répertoire publié, et celui de son compte de sauvegarde `…b`, en lecture seule sur ses instantanés. Rien n'empêchait donc un client de télécharger un fichier de la veille et de le redéposer — mais c'était une manipulation manuelle, sans vérification d'intégrité, sans trace, et sans garde contre un écrasement partiel. Côté exploitant, il n'existait aucune commande : pour rendre un fichier, il fallait improviser un `cp` depuis un instantané en `0440`.

**Ce qui a été outillé.** `tests/provisioning/restore_client_files.sh` fait trois choses et en refuse une quatrième :

| Geste | Comportement, et garde associée |
|---|---|
| Lire | instantané `/var/backups/sae/clients/<compte>/<date ou latest>` ; refus si le chemin résolu (`readlink -f`) sort de l'espace du client, y compris par lien symbolique |
| Copier | dans un répertoire cible **absent**, en `cp -a` : modes et liens préservés, donc cible en `0440`/`0555` |
| Vérifier | comparaison de chaque entrée par type, mode et SHA-256, liens comparés à leur cible ; échec à la moindre différence |
| Refuser | cible sous `/var/www/sae`, dans l'espace de sauvegarde, à la racine, ou déjà existante — rien n'est écrasé |
| (Ne pas faire) | remettre les fichiers en place : c'est une décision d'exploitant, pas un bouton |

Le contrat de source (`tests/provisioning/test_client_file_restore_contract.py`, sept contrôles) fige ces gardes : chemins de production écrits en dur, refus d'écriture dans l'arborescence de service, confinement de l'instantané, vérification par empreintes, refus des entrées libres, absence de raccourci destructif (`rsync --delete`, `rm -rf`, `chown -R`).

**La mesure, le 26/12/2026.** Client `saec9096s7022` (celui du canari `canari19-1715`), instantané `2026-12-26` :

| Relevé | Valeur |
|---|---|
| Contenu de l'instantané | 1 fichier, 0 lien symbolique, 8 223 octets |
| Restitution | `PASS : empreintes, modes et liens identiques (1 fichier(s), 0 lien(s), 8223 octets)` |
| Instantané | `PASS : instantané non modifié` |
| Cible | `PASS : cible hors de /var/www/sae et hors de /var/backups/sae/clients` |
| **Empreinte du service avant** | `fb8c9e9d481ccb8f8b8cca5c71be5306fab585754774105ce20e792d5f6803a1` |
| **Empreinte du service après** | `fb8c9e9d481ccb8f8b8cca5c71be5306fab585754774105ce20e792d5f6803a1` |

Les deux empreintes sont **identiques** : c'est le contrôle externe, celui qui ne demande rien au script. Sans lui, le `PASS` du script dirait seulement que le script est content de lui-même.

**Les trois refus, qui comptent autant.** Chacun a été déclenché et a rendu exactement son message :

```text
ERREUR: cible refusée : /var/www/sae/tenants/saec9096s7022/public est sous l'arborescence de service (/var/www/sae).
ERREUR: cible déjà existante : /var/tmp/restitution-saec9096s7022 (donner un répertoire absent, rien n'est écrasé).
ERREUR: le chemin de l'instantané n'est pas un répertoire.
```

Une restitution qui écraserait le site en production n'est pas une restitution, c'est une panne avec un fichier à l'heure. Le refus est donc la partie la plus importante de l'outil, et il est éprouvé plutôt que supposé.

**Le piège de la commande, qui est une leçon à part.** La première vérification lancée, `sudo ls -d /var/backups/sae/clients/*/`, a répondu `Aucun fichier ou dossier de ce type` — alors que le client existait, comme l'a montré la ligne suivante. Explication : le glob est développé par le **shell de l'utilisateur**, avant `sudo` ; `sae` n'a pas le droit de parcourir `/var/backups/sae` (root, `0700`), donc le motif n'est jamais développé et `sudo ls` reçoit un chemin littéral inexistant. La bonne forme est `sudo bash -c 'ls -d /var/backups/sae/clients/*/'`, où le glob est développé par le shell root. Ce détail vaut d'être retenu : une commande qui a l'air de dire « il n'y a rien » peut dire seulement « je n'ai pas le droit de regarder ».

**Ce que cette mesure établit.** Un instantané de client réel se relit, une copie fidèle en est extraite hors du service, l'instantané n'est pas modifié, le site en production n'est pas touché (empreintes identiques), et les gardes d'écrasement fonctionnent.

**Ce qu'elle n'établit pas.** (1) Elle a porté sur **un seul fichier de 8 223 octets** : les arborescences profondes et les liens symboliques ont été éprouvés sur une arborescence synthétique, pas sur l'hôte. (2) La **remise en place** des fichiers sur le site n'est ni outillée ni mesurée : elle reste un geste d'exploitant, à documenter si elle doit devenir reproductible. (3) Rien n'est proposé au client : pas de bouton, pas de route, pas de sélection de version — la restitution est une opération privilégiée. (4) Aucune comparaison n'est faite avec l'état courant du site pour proposer « le fichier de la veille plutôt que celui d'aujourd'hui » : l'exploitant choisit à la main. (5) Un seul client, un seul instantané, une seule machine.

**Conséquences dans les documents.** La ligne « restitution de fichiers » du §4.15.9 passe de « outillée, non mesurée » à « mesurée » ; le suivi de provisionnement gagne le cas **PROV-63** ; la matrice de couverture renvoie à cette section.

#### 4.15.11 Étude de cas — supervision : un échec de sauvegarde ne réveille personne

Dernière ligne « non prouvé » du bilan §4.15.9. Contrairement aux quatre précédentes, cette étude de cas ne rapporte **aucune mesure nouvelle** : elle établit, en lisant le code et les traces déjà relevées, que la supervision n'existe pas — et elle dit ce qu'il faudrait pour qu'elle existe. Aucune annexe de transcriptions ne l'accompagne : il n'y a rien à transcrire, et c'est précisément le constat.

**Situation.** Le cahier des charges demande une sauvegarde quotidienne conservée six mois ; le §4.19 rappelle qu'« aucune preuve d'un SLA, d'un alerting de production, d'une astreinte » n'est fournie. Le cas `BACKUP-04` (« supervision ») est resté « Non exécuté » dans le document d'acceptation. Le §4.15.8 a par ailleurs établi, mesure à l'appui, que la sauvegarde fonctionne : les deux constats ne s'opposent pas — **une sauvegarde qui marche n'est pas une sauvegarde surveillée**.

**Ce qui est solide, et qui relève déjà de l'anti-mensonge (mesuré).**

| Propriété | Preuve |
|---|---|
| Un échec de dump ne publie pas de `latest` | `test_dump_failure_does_not_publish_a_new_latest_snapshot` : le pointeur n'est remplacé qu'après un dump réussi |
| Un dump partiel est supprimé | `_dump_database()` fait `output.unlink(missing_ok=True)` avant de lever |
| Le code retour remonte bien au shim | `run_backup()` lève (`check=True`), le shim sort en erreur |
| L'exécution planifiée est datée | `journalctl -u cron` : `03:00:01` les 24, 25 et 26/12/2026 (§4.15.8) |
| Les journaux tournent | `logrotate` configuré pour les deux journaux de sauvegarde |

Autrement dit, un échec **ne produit pas de fausse sauvegarde**. C'est la propriété la plus importante, et elle tient.

**Ce qui n'existe pas (constat par lecture du code).**

| Manque | Conséquence concrète |
|---|---|
| Aucune alerte : les entrées `cron.d` n'ont pas de `MAILTO`, et la sortie est redirigée vers un fichier (`>> /var/log/sae-backup.log 2>&1`) | `cron` n'a donc rien à envoyer : un échec n'écrit que dans un journal que personne ne lit |
| Aucun contrôle de fraîcheur | rien ne teste l'âge de `latest` ; une sauvegarde figée depuis trois semaines a exactement le même aspect qu'une sauvegarde de la nuit |
| Aucun marqueur d'échec | aucun fichier ne dit « la dernière tentative a échoué » ; l'état est dans la forme du journal, pas dans un objet consultable |
| Aucune supervision externe | ni sonde, ni métrique, ni page de statut ; le suivi repose sur la lecture humaine |
| Aucun essai de panne | on sait ce que fait le code sur échec (test unitaire), on n'a jamais provoqué d'échec réel sur l'hôte |

**Les trois questions qu'il faut distinguer.** Le piège de ce chapitre tient en trois phrases qui se ressemblent : *le cron a-t-il tourné ?* (mesuré le 26/12), *la sauvegarde a-t-elle réussi ?* (déduit du journal et des instantanés), *la sauvegarde est-elle fraîche maintenant ?* (personne ne le vérifie). Les deux premières sont renseignées ; la troisième ne l'est par personne, et c'est celle qui décide si l'on peut restaurer.

**Ce qu'il faudrait pour fermer cet écart — et qui n'est pas fait.** Quatre pièces, dans cet ordre : (1) un **contrôle de fraîcheur** qui échoue si `latest` a plus de 24 h ou si le dernier instantané est vide ; (2) un **marqueur d'échec** écrit par le shim quand `run_backup()` lève, et effacé au succès suivant ; (3) un **canal** qui lit ces deux signaux — un courriel à l'exploitant, ou un fichier consommé par la console d'administration ; (4) un **essai de panne réel** sur la VM (base arrêtée, disque plein) qui montre l'alerte se déclencher. Tant que ces quatre pièces ne sont pas écrites et éprouvées, la ligne « supervision » du bilan reste « non prouvé », et `BACKUP-04` reste « Non exécuté ».

**Ce que cette section ne prouve pas.** Rien de neuf sur le comportement en panne : elle ne démontre aucun échec réel, ne teste aucune alerte, et ne mesure aucune fraîcheur. Elle établit un **état d'absence** par lecture du code et des configurations installées, ce qui suffit à refuser de dire la supervision « assurée », et pas assez à dire quoi que ce soit de son coût de mise en œuvre.

### 4.16 Cybersécurité — analyse, corrections et risques résiduels

Ce chapitre rassemble les risques de sécurité relevés dans le code, les audits et les rapports d’exploitation. Chaque cas suit **STAR** : **S**ituation (faille ou risque observé), **T**âche (propriété de sécurité visée), **A**ction (protection/correction et fichiers concernés), **R**ésultat (preuve disponible et statut). « Corrigé dans le code » ne signifie pas « absence de vulnérabilité »; un test écrit, une exécution rapportée et une vérification de production sont des niveaux de preuve distincts. Aucun test d’intrusion exhaustif ni certification OWASP n’est revendiqué.

#### 4.16.1 Principes appliqués

- Ne pas versionner mot de passe, clé privée, jeton Headscale, secret SMTP, cookie ou jeton OAuth; les sorties de terminal doivent être expurgées.
- Utiliser requêtes paramétrées, validation d’entrées, sessions sécurisées, contrôles de rôle et CSRF sur les mutations.
- Protéger données de chaque client au backend; masquer un bouton côté navigateur ne constitue pas une autorisation.
- Limiter opérations privilégiées à des actions explicites et testables; commandes et noms provenant d’un utilisateur ne doivent jamais être concaténés dans un shell.
- Utiliser TLS avec validation stricte du nom et de la chaîne; `curl -k` est un diagnostic, pas une recette de confiance.
- Restreindre les interfaces d’administration (phpMyAdmin, Authentik/Guacamole, SSH/RDP) au réseau et aux personnes habilitées.
- Distinguer simulation, base locale, test de laboratoire et production; ne pas exécuter les suites mutatrices sur une base réelle.

#### 4.16.2 Vulnérabilités et mesures de traitement — synthèse STAR

Les liens ci-dessous pointent vers les contrôles, tests ou rapports correspondants. Les statuts reflètent les éléments consultés : **traité dans le code** (contrôle présent), **exécution rapportée** (test réussi annoncé dans un compte-rendu), **à corriger/confirmer** (risque encore ouvert). Les suites `ApiContractTest.php` et les rapports de recette ne valent que pour les cas qu’ils exécutent.

##### 4.16.2.1 Injection SQL et validation des données

- **S — Situation :** des champs de connexion, recherche, panier et commandes pourraient être utilisés pour injecter du SQL ou contourner la logique applicative.
- **T — Tâche :** séparer les valeurs utilisateur des instructions SQL et rejeter les entrées invalides.
- **A — Action :** l’accès DB utilise des requêtes préparées dans les chemins examinés; les entrées sont validées avant le traitement. Références : [`Database.php`](back/app/Core/Database.php), [`AuthController.php`](back/app/Controllers/AuthController.php), [`ApiContractTest.php` — API-06](back/tests/ApiContractTest.php), [`IntegrationTest.php`](back/tests/IntegrationTest.php).
- **R — Résultat :** contrôles d’injection écrits; le dernier compte-rendu de sécurité rapporte 128/128 tests API réussis, mais les tests PHP d’intégration `run.php` n’y figurent pas comme exécutés. **Traitement présent, couverture complète non prouvée.**

##### 4.16.2.2 XSS réfléchi, stocké et DOM

- **S :** une valeur contrôlée par l’utilisateur rendue dans HTML/DOM pourrait exécuter du JavaScript.
- **T :** encoder les sorties selon le contexte et éviter l’interprétation HTML non nécessaire.
- **A :** échappement HTML via `Security::escape()` et rendu de notifications en texte (`textContent` selon leur rapport); test API de charge XSS. Références : [`Security.php`](back/app/Core/Security.php), [`ClientNotificationController.php`](back/app/Controllers/ClientNotificationController.php), [`ApiContractTest.php` — API-07](back/tests/ApiContractTest.php), [`RAPPORT_GESTION_NOTIFICATIONS.md`](RAPPORT_GESTION_NOTIFICATIONS.md).
- **R :** le compte-rendu API rapporte un résultat réussi pour le cas testé; tous les contextes DOM, templates et contenus administratifs ne sont pas couverts par ce seul cas. **Contrôle partiel; revue contextuelle à poursuivre.**

##### 4.16.2.3 CSRF et mutations avec session

- **S :** un site tiers pourrait tenter de déclencher une action authentifiée si les requêtes mutatrices reposent seulement sur le cookie de session.
- **T :** exiger un jeton aléatoire associé à la session pour chaque mutation concernée.
- **A :** `Security::csrfToken()`/`csrfOk()` et `Controller::requireCsrf()` sont appliqués aux routes de connexion, panier, commande et lecture de notification; tests de requêtes sans jeton. Références : [`Security.php`](back/app/Core/Security.php), [`Controller.php`](back/app/Core/Controller.php), [`AuthController.php`](back/app/Controllers/AuthController.php), [`OrderController.php`](back/app/Controllers/OrderController.php), [`ApiContractTest.php` — API-08](back/tests/ApiContractTest.php).
- **R :** les suites AUTH/CART/ORD et le compte-rendu API indiquent des cas CSRF réussis. La couverture doit être rejouée pour toute nouvelle mutation et après modification de route. **Contrôle présent; vérification continue requise.**

##### 4.16.2.4 IDOR et accès inter-comptes

- **S :** un client qui change un identifiant de facture ou notification pourrait accéder aux données d’un autre compte.
- **T :** lier chaque lecture/mutation à l’identité authentifiée côté serveur, et retourner un refus sans divulguer l’objet.
- **A :** les factures sont vérifiées avec le propriétaire `client_id`; les notifications incluent simultanément l’identifiant de l’objet et celui du client de session. Références : [`InvoiceController.php`](back/app/Controllers/InvoiceController.php), [`ClientNotificationController.php`](back/app/Controllers/ClientNotificationController.php), [`ApiContractTest.php` — API-09](back/tests/ApiContractTest.php), [`IntegrationTest.php`](back/tests/IntegrationTest.php).
- **R :** des scénarios IDOR existent et des contrôles propriétaires sont visibles dans le code; certains tests nécessitent deux comptes/une base de test et peuvent être sautés si les fixtures manquent. **Protection mise en œuvre; couverture réelle à rattacher au résultat d’exécution.**

##### 4.16.2.5 Authentification, fixation de session et brute force

- **S :** mots de passe faibles ou stockés en clair, fixation d’identifiant de session, cookies réutilisables ou tentatives répétées peuvent compromettre les comptes.
- **T :** protéger les secrets d’authentification, renouveler l’identifiant après login et limiter les essais.
- **A :** `password_hash`/`password_verify`, `session_regenerate_id(true)`, `session.use_strict_mode`, cookie `HttpOnly`, `SameSite=Lax` et `Secure` sous HTTPS; limiteur d’essais avec stockage partagé/lock. Références : [`Auth.php`](back/app/Core/Auth.php), [`AuthController.php`](back/app/Controllers/AuthController.php), [`Security.php`](back/app/Core/Security.php), [`ApiContractTest.php` — API-13 et rate limit](back/tests/ApiContractTest.php).
- **R :** les tests AUTH/API rapportés couvrent des attributs de cookie et le rate limit. Les valeurs de repli de configuration et l’état exact du HTTPS serveur demeurent des facteurs externes; vérifier le cookie sur le déploiement réel. **Contrôles présents; configuration de production à confirmer.**

##### 4.16.2.6 Prix modifiés, mass assignment et double soumission

- **S :** un client pourrait falsifier le prix, l’identifiant d’offre ou des champs de commande soumis par le navigateur, ou répéter une requête.
- **T :** recalculer le montant à partir des offres côté serveur, accepter seulement les champs prévus et préserver cohérence/atomicité.
- **A :** validations serveur du panier/commande, requêtes transactionnelles et contrôles de contrat; un défaut historique de nom de champ offre/API a été corrigé. Références : [`CartController.php`](back/app/Controllers/CartController.php), [`OrderController.php`](back/app/Controllers/OrderController.php), [`ApiContractTest.php`](back/tests/ApiContractTest.php), [`HISTORIQUE_PROBLEMES_GIT.md`](tests-manuels/HISTORIQUE_PROBLEMES_GIT.md).
- **R :** le compte-rendu signale les scénarios CART/ORD, et REG-01 est rapporté réussi sur API et schéma jetable après correction de contrat. Ce résultat ne prouve pas une idempotence complète contre toute répétition réseau. **Traitement fonctionnel présent; tests de non-régression à rejouer.**

##### 4.16.2.7 Traversée de chemins lors du téléchargement PDF

- **S :** un chemin PDF malveillant pourrait sortir du répertoire de factures et exposer un fichier arbitraire.
- **T :** restreindre le fichier réel au répertoire autorisé et vérifier les droits sur la facture.
- **A :** `InvoiceController` vérifie le propriétaire puis compare `realpath()` du fichier et du répertoire `INVOICE_DIR`; l’administration applique également une validation de chemin. Références : [`InvoiceController.php`](back/app/Controllers/InvoiceController.php), [`AdminInvoiceController.php`](back/app/Controllers/AdminInvoiceController.php), [`ApiContractTest.php`](back/tests/ApiContractTest.php).
- **R :** le contrôle est visible dans le code et un résultat FACT-12 antérieur est référencé par la note sécurité; le cas n’était pas sélectionné dans le dernier run REG cité. **Protection présente, test négatif à rejouer après modification de PDF/chemins.**

##### 4.16.2.8 CORS, en-têtes HTTP et politique navigateur

- **S :** origine trop permissive ou en-têtes en double/incorrects peuvent élargir l’accès navigateur ou rendre la politique ambiguë.
- **T :** limiter l’API à la même origine, définir les en-têtes une seule fois et vérifier les réponses HTML, API, erreur et PDF.
- **A :** commentaires/configuration imposent l’usage same-origin sans CORS permissif; le front utilise des URLs relatives. En revanche, DEP-06 a signalé des en-têtes de sécurité dupliqués entre PHP et `.htaccess`. Références : [`config.php`](back/config/config.php), [`index.php`](back/public/index.php), [`.htaccess`](front/.htaccess), [`SECURITE_CYBERSECURITE.md`](SECURITE_CYBERSECURITE.md).
- **R :** CORS restrictif a des contrôles rapportés réussis; les doublons `X-Content-Type-Options`, `X-Frame-Options` et `Referrer-Policy` restent à nettoyer et vérifier. **CORS traité dans les cas testés; headers non clos.**

##### 4.16.2.9 Secrets de démonstration et configuration

- **S :** `config.php` fournit des valeurs par défaut de démonstration pour DB et `APP_KEY`; si l’environnement oublie ses variables, le serveur peut retomber sur ces valeurs connues.
- **T :** empêcher l’usage silencieux de secrets par défaut et séparer configuration locale, test et déploiement.
- **A :** la note de sécurité demande la fourniture de variables d’environnement et l’absence de secrets réels dans Git. Références : [`config.php`](back/config/config.php), [`SECURITE_CYBERSECURITE.md`](SECURITE_CYBERSECURITE.md), [`PRESEED_SERVER.md`](../cahier-des-charges/docs/PRESEED_SERVER.md).
- **R :** les valeurs de repli sont encore visibles dans le code analysé; aucune preuve n’établit ici qu’elles soient bloquées en production. **Risque ouvert :** supprimer les replis dangereux ou faire échouer le démarrage de production si les secrets ne sont pas fournis, puis effectuer une rotation si des valeurs réelles ont été exposées.

##### 4.16.2.10 TLS et confiance des certificats

- **S :** un certificat non reconnu, un SAN inadéquat ou une confiance différente entre curl et navigateur expose à l’usurpation ou à la divulgation d’identifiants.
- **T :** valider chaîne, date, usage et nom sur chaque client sans désactiver la vérification.
- **A :** les diagnostics distinguent HTTP, TLS servi et TLS strict; procédures OpenSSL/curl et gestion de CA sont documentées. Références : [`RAPPORT_VALIDATION_TLS_TAILSCALE.md`](../cahier-des-charges/docs/RAPPORT_VALIDATION_TLS_TAILSCALE.md), [`PREUVES_TERMINAL.md`](tests-manuels/PREUVES_TERMINAL.md), [`NOTE_CERTIFICAT_TLS_THUNDERBIRD.md`](tests-manuels/NOTE_CERTIFICAT_TLS_THUNDERBIRD.md).
- **R :** curl strict réussit depuis `vbox` (SAN correspondant, TLSv1.3, HTTP 200), mais échoue depuis `sae-server` avec code 60. Le certificat semble auto-signé (sujet=émetteur) et sa confiance diffère selon le magasin client. `curl -k` n’est pas une validation. **Résultat client-dépendant; vérifier la configuration de confiance avant toute revendication générale.**

##### 4.16.2.11 Exposition réseau, accès admin et RDP

- **S :** interfaces d’administration ou port RDP exposés publiquement accroîtraient la surface d’attaque; Tailscale ne rend pas automatiquement les services privés.
- **T :** placer SSH, DB et RDP derrière des réseaux privés et protéger les consoles par authentification et ACL.
- **A :** la recette Guacamole documente Traefik/Authentik, réseau Docker privé et absence de ports RDP publiés; Tailscale relie les VM. Références : [`GUACAMOLE_BUREAU_DISTANT.md`](GUACAMOLE_BUREAU_DISTANT.md), [`RAPPORT_CONNEXION_VM_HEADSCALE.md`](../cahier-des-charges/docs/RAPPORT_CONNEXION_VM_HEADSCALE.md), [`PRESEED_SERVER.md`](../cahier-des-charges/docs/PRESEED_SERVER.md).
- **R :** la joignabilité RDP de la VM cliente via `100.64.0.3:3389` et le ping Tailnet sont rapportés; cela ne constitue pas un scan de ports externe ni une preuve que les règles firewall restent correctes. **Mesures documentées; audit réseau de déploiement à refaire.**

##### 4.16.2.12 Notifications, email et preuve de livraison

- **S :** présenter une notification enregistrée comme un email envoyé induirait le client en erreur et pourrait masquer une absence de transport sécurisé.
- **T :** annoncer exactement le canal et conserver une trace sans prétendre à une livraison non vérifiée.
- **A :** le backend enregistre des événements/notifications et documente `journal_only`; le centre client est stocké en base et ne dépend pas de SMTP. Références : [`FactureNotification.php`](back/app/Services/FactureNotification.php), [`RAPPORT_GESTION_NOTIFICATIONS.md`](RAPPORT_GESTION_NOTIFICATIONS.md), [`AUDIT_COMPLET_CONFORMITE_CAHIER_DES_CHARGES.md`](AUDIT_COMPLET_CONFORMITE_CAHIER_DES_CHARGES.md).
- **R :** le comportement est explicitement limité et l’UI doit dire « notification enregistrée ». Aucun email réel n’est attesté; il ne s’agit pas d’une vulnérabilité corrigée, mais d’un contrôle de transparence et d’un manque d’intégration. **Non livré en SMTP.**

##### 4.16.2.13 Synthèse des preuves de sécurité

La note `SECURITE_CYBERSECURITE.md` rapporte 128/128 tests API, 20 cas AUTH, 14 CART, 25 ORD, plusieurs scénarios FACT, ainsi que cinq vérifications CORS lors de recettes antérieures. Ces résultats proviennent de comptes-rendus et n’ont pas été rejoués ici; des tests utilisent schémas temporaires, et certains tests UI utilisent des réponses simulées. Le lanceur PHP `projet/back/tests/run.php` n’est pas noté comme exécuté dans le dernier compte-rendu de sécurité. Les contrôles liés aux valeurs secrètes par défaut, headers dupliqués, TLS strict et path traversal doivent rester explicitement ouverts jusqu’à preuve fraîche.

#### 4.16.3 Problèmes historiques — synthèse STAR

Pour éviter un récit long et répéter les rapports détaillés, chaque cas est résumé selon **STAR** : **S**ituation (symptôme/contexte), **T**âche (objectif), **A**ction (diagnostic/correction), **R**ésultat (preuve et statut). Les documents sources restent la référence pour les commandes, captures et limites. Les correctifs déduits de l'historique Git sont signalés comme tels : un commit de correction ne prouve pas à lui seul le test ni le déploiement.

| Problème | S — Situation | T — Tâche | A — Action | R — Résultat |
|---|---|---|---|---|
| VM Debian écran noir | La VM répondait en SSH, mais l'écran restait noir; LightDM/Xorg ne lançait pas de bureau visible. | Rétablir l'affichage sans confondre Additions invité et pilote graphique. | Journaux Xorg ont révélé le pilote `vboxvideo` absent avec contrôleur `vboxvga`; arrêt propre, passage à `vmsvga`, 3D désactivée. | L'utilisateur a confirmé le retour de l'affichage. Détail : `RAPPORT_INCIDENT_VIRTUALBOX_AFFICHAGE.md`. |
| VM non joignables via le réseau des hôtes | Le tailnet des hôtes ne raccordait pas automatiquement leurs invités; host-only est local à un seul hôte. | Relier les deux VM et vérifier le trajet depuis le bon terminal. | Tailscale installé/inscrit dans chaque VM auprès de Headscale; commandes distinguées hôte/invité; test client → serveur. | Ping Tailscale et HTTP/API 200 rapportés. Des erreurs de clé consommée, commande sur l'hôte, ping vers sa propre IP et mauvaise IP (`100.127.64.111`) ont été corrigées/interprétées. Le nom `/etc/hosts` reste local, non DNS public. Détail : `RAPPORT_CONNEXION_VM_HEADSCALE.md`. |
| HTTPS et confiance TLS variables | L'IP, le nom/SNI, le SAN et les magasins de confiance donnaient des résultats différents; Brave a affiché `NET::ERR_CERT_AUTHORITY_INVALID`. | Valider identité du serveur et chaîne, sans prendre `-k` pour une validation. | Vérification du nom SAN, certificat feuille (CA:FALSE/serverAuth) et empreinte; essais séparés avec curl et navigateur, magasins explicités. | Curl strict a d’abord réussi depuis `vbox` puis échoué depuis `sae-server` (code 60). Après comparaison des empreintes et ajout du certificat au magasin de confiance local du serveur, curl strict réussit depuis les deux VM. L’avertissement de doublon CA demeure non bloquant; investigation de la source restante recommandée. Détail : `RAPPORT_VALIDATION_TLS_TAILSCALE.md` et `PREUVES_TERMINAL.md`. |
| Envoi Thunderbird / certificat SMTP | IMAP/143 fonctionnait, tandis que SMTP/587 refusait l'exception; une progression restait affichée après réception du message. | Éviter les envois en double, établir une exception vérifiée et ranger la copie envoyée dans le compte. | Empreintes comparées; nom correspondant au SAN utilisé; exceptions distinctes par port; dossier Sent redirigé de Local Folders vers le compte IMAP. | L'utilisateur a rapporté la correction du dossier Sent; la réception du message prouvait déjà l'envoi. La vérification finale complète (composeur fermé, une seule copie, pas de nouvel avertissement) reste recommandée. Détail : `RAPPORT_INCIDENTS_THUNDERBIRD_SMTP.md`. |
| En-tête Documentation décalé | Le titre était centré à 90,2 px du bord alors que le fil d'Ariane commençait à 24 px; le cache gardait l'ancien CSS. | Aligner titre et fil d'Ariane et obtenir la feuille mise à jour. | Suppression du centrage/max-width, alignement à gauche, ajout d'un paramètre de version CSS. | Après déploiement, l'utilisateur a confirmé visuellement l'alignement; aucune mesure numérique après correction n'est consignée. Détail : `RAPPORT_AJUSTEMENT_ALIGNEMENT_DOCUMENTATION.md`. |
| Contrats application, parcours et affichage | L'historique Git signale notamment ajout panier refusé (clé d'offre incohérente), type de facture absent, URL d'assets/routes MVC incorrectes, données du dashboard manquantes et défauts responsive/alignement. | Rendre les contrats front/API, les routes et les états d'interface cohérents. | Correctifs ciblés des clés et données, génération d'URL, routage canonique, fixtures et CSS; tests correspondants référencés dans l'historique/matrices. | Le blocage REG-01 est rapporté levé; les autres corrections ont des tests/matrices associés, mais leurs dates d'exécution et déploiement varient. Les commits indiquent des défauts corrigés, pas toujours un incident utilisateur confirmé. Détail : `HISTORIQUE_PROBLEMES_GIT.md`. |
| Facturation et suite de tests | L'historique Git relève période de domaine non annuelle, risque de collision de numéros de facture, motif d'avoir inaccessible, pagination/arrêt de tests défectueux. | Respecter les règles métier et rendre les tests déterministes et accessibles. | Corrections ciblées de période, unicité, champ, pagination et arrêt gracieux. | FACT-02 est indiqué réussi après correction de numérotation; pour les autres, consulter les preuves et versions de `MATRICE_EXECUTION.csv`. Les commits ne sont pas une preuve autonome de non-régression. Détail : `HISTORIQUE_PROBLEMES_GIT.md`. |
| Notifications client et migration | La fonctionnalité est présente, mais une base préexistante ne possède pas nécessairement sa table; les notifications ne sont pas des courriels. | Permettre le stockage sécurisé et la lecture par le client propriétaire. | Migration dédiée, contrôle de session/CSRF/propriété et journal d'audit; procédure de migration documentée. | Tests de syntaxe et scénarios navigateur simulés sont rapportés; application à une base réelle non exécutée dans le rapport de fonctionnalité. Aucun email n'est envoyé. Détail : `RAPPORT_GESTION_NOTIFICATIONS.md`. |

Ces STAR reprennent les rapports d'incident, le rapport de connectivité, les notes de notifications et l'historique des correctifs Git; les problèmes de TLS, les vérifications finales Thunderbird et l'application de migration à une base réelle restent explicitement ouverts ou non démontrés. Pour les écarts qui ne sont pas incidents (par exemple différences de plan IP entre captures), voir les sections d'architecture et les rapports sources plutôt que de les présenter comme pannes.

#### 4.16.4 Risques et limites restantes

1. L'état exécuté sur le serveur et l'état analysé dans Git peuvent différer; relever le commit déployé avant une recette finale.
2. Plusieurs composants décrits par l'architecture cible ne sont pas intégrés au paiement/commande réelle.
3. La validation TLS stricte est réussie depuis les deux VM après mise à jour du magasin de confiance; vérifier le type de certificat/CA avant généralisation hors laboratoire.
4. Les horloges et les dates de certaines captures VM doivent être rapprochées avant de dater les tests.
5. Les résultats admin mockés et résultats isolés de mail/sauvegarde ne prouvent pas leurs effets sur une production réelle.
6. Des requêtes SQL directement dans certains contrôleurs et une séparation perfectible constituent une dette de conception, non une non-conformité totale au MVC.
7. La matrice de tests doit conserver date, commit, environnement, type (manuel, automatisé, mocké, intégration) et code retour pour éviter les généralisations.

### 4.17 Partie technique — données, opérations et stratégie de tests

Cette partie décrit le schéma métier DataMining, les relations, les étapes d’implémentation, les commandes de génération/contrôle et les opérations de gestion du catalogue des **offres d’hébergement et des services clients**.

#### 4.17.1 Composition des tables

Le schéma courant `projet/back/config/database.sql` crée la base MariaDB/MySQL `datamining` et ses tables métier. Les migrations complètent les tables d’administration et les notifications pour les bases déjà déployées.

| Table | Rôle fonctionnel | Clés/champs structurants | Remarque de conception |
|---|---|---|---|
| `clients` | Comptes client et état d’activation | `id`, `email` unique, hash `mot_de_passe`, `est_actif` | L’adresse e-mail est unique; le mot de passe doit rester haché |
| `offres` | Catalogue des services proposés | `id`, `type`, `prix_ht`, `periode`, quotas, `actif` | Identifiant texte; prix décimal, catégories et périodes contraintes par ENUM |
| `commandes` | Entête de commande et totaux | `id`, `client_id`, `reference` unique, HT/TTC, `statut` | Référence client en FK; paiement dans la démo ne signifie pas transaction bancaire |
| `commande_lignes` | Offres et quantités commandées | `commande_id`, `offre_id`, `qte`, `prix_ht`, options | FK sur commande; `offre_id` n’a pas de FK au schéma courant |
| `services` | Ressources applicatives associées à un client | `client_id`, `offre_id`, `ressource`, `statut`, renouvellement | L’enregistrement ne crée pas automatiquement la ressource système externe |
| `domaines` | Noms associés à un compte | nom + extension uniques, état et renouvellement | Le registre public et le DNS externe ne sont pas intégrés |
| `factures` | Montants, numéros, états et PDF | `client_id`, `commande_id`, `numero` unique, HT/TTC, échéance | FK client; `commande_id` n’est pas déclaré FK dans ce schéma |
| `facture_lignes` | Détail facturé, service par service | `facture_id`, `offre_id`, `description`, `qte`, prix unitaire et total HT, `periode`, `duree_mois` | FK facture en cascade; `offre_id` reste une référence logique; 12 mois pour un domaine, 1 mois pour un abonnement |
| `avoirs` | Avoir rattaché à une facture | `facture_id`, numéro, montants, motif | FK facture avec suppression en cascade |
| `client_notifications` | Messages internes visibles par le client | `client_id`, titre, texte, `read_at` | Cette table ne représente pas une livraison SMTP |
| `admin_audit_log` | Trace d’actions opérateur | acteur, action, entité, id et détails JSON | Journal d’audit; pas de FK sur les objets afin de conserver des traces indépendantes |
| `admin_campaign_controls` | État de blocage de campagne | `campaign_id` unique, raison, état | Contrôle logique; ne pilote pas une passerelle d’envoi externe |
| `pages_recherche` | Index de recherche des pages de l’interface | libellé unique, mots-clés, URL, actif | Données de navigation; pas le catalogue commercial |

Cette structure décrit le DDL présent, non nécessairement la version d’une base de VM plus ancienne. Pour une recette, relever le nom de la base, le commit, le schéma importé et les migrations appliquées. Ne jamais recopier dans un rapport les mots de passe ou les données personnelles des fixtures.

#### 4.17.2 Schéma relationnel et intégrité

Le schéma exprime notamment les cardinalités suivantes :

- `clients 1 — N commandes`, `clients 1 — N services`, `clients 1 — N domaines`, `clients 1 — N factures` et `clients 1 — N client_notifications`;
- `commandes 1 — N commande_lignes`;
- `factures 1 — N facture_lignes`, chaque ligne portant sa propre période (`mensuel`/`annuel`) et sa durée en mois;
- `factures 1 — N avoirs` dans le modèle logique, même si les règles métier de production peuvent limiter le nombre d’avoirs;
- `offres` est référencé par son identifiant fonctionnel dans les lignes de commande et services, sans contrainte FK actuellement définie dans le DDL observé;
- `admin_audit_log`, `admin_campaign_controls` et `pages_recherche` sont des données auxiliaires dont les liens vers l’application ne sont pas matérialisés comme des FK métier.

![Modèle de données DataMining](tests-manuels/uml/png/06-modele-donnees.png)

*Figure — Modèle relationnel du projet; vérifier le DDL et les migrations courant avant d’interpréter une relation dessinée comme une contrainte SQL réellement appliquée.*

Les FK présentes protègent certaines suppressions, mais les références non contraintes (`commande_lignes.offre_id`, `services.offre_id`, `factures.commande_id`) demandent une validation applicative et des tests de cohérence. Avant d’ajouter une FK, il faut inventorier les valeurs orphelines, choisir une politique de suppression/archivage et tester la migration sur une copie de base. Les montants monétaires utilisent `DECIMAL`; les calculs et arrondis doivent être vérifiés à chaque frontière de devis, commande et facture. `ENUM` et les colonnes propres à MariaDB/MySQL empêchent de présenter PostgreSQL comme backend interchangeable.

#### 4.17.3 Travail technique par étape

Le déroulement peut être lu comme une chaîne de livraison contrôlée :

1. **Exigences et critères.** Lier chaque exigence F01–F10 du chapitre 2 à une route, une vue, une table, un scénario et une preuve attendue.
2. **Modèle et migration.** Faire évoluer le DDL ou une migration versionnée; tester sur une base jetable vide et sur une copie legacy représentative; préserver données préexistantes.
3. **Backend.** Ajouter route contrôlée, validation d’entrée, autorisation côté serveur, requêtes préparées et transaction si plusieurs écritures doivent être atomiques.
4. **Interface.** Ajouter le parcours dans les templates et scripts natifs, avec états chargement/succès/erreur, messages compréhensibles et comportement clavier/responsive.
5. **Sécurité et audit.** Contrôler rôle, propriétaire, CSRF et limites; enregistrer les actions administratives sans consigner secret, cookie ou contenu sensible inutile.
6. **Tests ciblés.** Ajouter d’abord des tests de logique, puis DB/API, contrat front/API, parcours navigateur et enfin recette VM pour les effets d’infrastructure.
7. **Revue et livraison.** Exécuter les commandes sur le commit candidat, publier les journaux expurgés, corriger les anomalies P0/P1 et établir le commit/version déployé.

Cette chaîne est une méthode de réalisation recommandée adaptée au dépôt. Elle n’affirme pas que chaque étape a été suivie dans un pipeline CI/CD automatisé.

#### 4.17.4 Exemples d’exécution des programmes de génération et de contrôle

Le dépôt contient des programmes de tests et de génération de données de démonstration. Les commandes ci-dessous sont des **exemples de recette**; elles ne sont pas exécutées par l’insertion dans ce rapport. Toute commande qui écrit en base doit être lancée sur une base isolée et sauvegardable.

```bash
# Contrôle syntaxique d’un fichier PHP
php -l projet/back/public/index.php

# Afficher le résumé du jeu de données synthétique (aucune écriture par défaut)
php projet/back/tests/generate_admin_demo_data.php

# Produire du SQL lisible pour inspection (ne pas l'appliquer à une base partagée)
php projet/back/tests/generate_admin_demo_data.php --sql

# Lancer les tests d’API; configurer DB_* vers une base de test dédiée
php projet/back/tests/run-api.php

# Lancer les tests unitaires et d’intégration PHP; base de test seulement
php projet/back/tests/run.php

# Suite agrégée du dépôt (lint + tests PHP + API); lire les options avant exécution
./test_all.sh

# Tests Python de provisioning (résultat de 47 tests rapporté dans une preuve antérieure)
python3 -m unittest discover -s tests/provisioning -p 'test_*.py' -v
```

Le générateur de fixtures `generate_admin_demo_data.php` est en mode sans écriture par défaut; l’option `--sql` produit une sortie SQL. Son option d’application (`--apply`) peut modifier la base `datamining` et exige des variables d’environnement explicites. **Ne jamais l’exécuter sur une base de production ou une base partagée**; la valeur de nom `datamining` ne rend pas, à elle seule, une base sûre. La commande `./test_all.sh --init-db` importe le schéma dans la base configurée, puis applique `config/migrations/` (rejouables), et peut écraser/initialiser un état de test : elle est réservée à une base jetable après vérification du host et du nom ; `./test_all.sh --migrate` se limite aux migrations. Ne pas placer de mot de passe dans l’historique shell ou les arguments d’un processus.

Une exécution professionnelle conserve au minimum la commande, version PHP/Python, version du commit, nom logique de l’environnement, schéma/fixture, date UTC, code de retour, résumé des tests et emplacement des journaux expurgés. Un exemple de commande n’est pas une preuve qu’elle a été exécutée; les résultats antérieurs sont cités comme rapportés avec leur contexte.

#### 4.17.5 Ajout d’une offre au catalogue

La fonction métier équivalente à « ajouter une fiche » consiste à créer une offre d’hébergement. L’API administrative expose `POST /api/admin/offers`; la route exige la protection d’administration, valide le type, le nom, la période, le prix et les quotas, puis insère l’offre active et inscrit une trace d’audit. Les identifiants dupliqués renvoient un conflit plutôt que de créer deux offres identiques. Références : [`AdminManagementController.php`](back/app/Controllers/AdminManagementController.php), routes dans [`index.php`](back/public/index.php), [`MATRICE_EXECUTION.csv`](tests-manuels/MATRICE_EXECUTION.csv).

**Critères de test à couvrir :** administrateur autorisé; requête sans privilège refusée; CSRF si applicable au mécanisme de session; type et période autorisés; prix/quotas invalides refusés; identifiant déjà existant retourne 409; offre valide renvoie 201; audit `offer_created` présent; offre visible dans catalogue si active. Les écrans admin mockés ne suffisent pas à prouver l’écriture réelle.

#### 4.17.6 Modification d’une offre

La modification s’effectue par `POST /api/admin/offers/{id}` dans l’état observé. Le serveur revalide les champs fournis et utilise une requête préparée pour mettre à jour les attributs autorisés; l’identifiant cible vient de la route et l’action est journalisée sous `offer_updated`.

**Critères de test à couvrir :** modification d’une offre existante; rejet d’un identifiant inconnu; rejet d’un prix négatif, d’une période invalide ou d’un type non permis; vérification que champs non autorisés ne peuvent pas être affectés (mass assignment); contrôle des effets sur les lignes historiques de commande/facture; lecture ultérieure confirme la modification. Une commande de modification doit être testée sur fixtures et base isolée.

#### 4.17.7 Désactivation et suppression des données

Le dépôt fournit `POST /api/admin/offers/{id}/status` pour activer/désactiver une offre. **Il n’expose pas de route de suppression d’offre** dans les routes observées. La désactivation est donc le mécanisme retenu pour retirer une offre du choix commercial sans effacer les références historiques. Le terme « suppression de carte » d’un canevas générique ne décrit pas cette opération.

Pour un service client, l’administration expose des états `actif`/`suspendu`; ce changement doit être autorisé, auditée et cohérent avec les règles métier. La suppression d’un client existe, mais le schéma utilise des suppressions en cascade pour plusieurs données liées : cette opération est destructive et ne doit être testée que sur un client synthétique dans une base isolée, après vérification du comportement des factures, services et traces. Aucun scénario de suppression ne doit être exécuté sur des données réelles.

**Critères de test à couvrir :** offre désactivée absente du catalogue public mais conservée dans la base; offre réactivée à nouveau visible; action auditée; utilisateur non admin refusé; service suspendu ne doit pas être présenté comme actif; suppression d’un client de test suit la politique annoncée et ne touche aucune sentinelle hors périmètre.

#### 4.17.8 Stratégie de test adaptée aux pratiques d’ingénierie

Les entreprises matures ne s’appuient pas sur une unique « grosse suite » : elles organisent des tests de portée et de coût différents, rendent les exécutions isolées/reproductibles, automatisent les contrats critiques et complètent les contrôles sécurité par une vérification sur sources et configuration. Le livre public *Software Engineering at Google* décrit les dimensions taille/portée, recommande des tests déterministes et hermétiques et distingue petits tests, tests moyens d’intégration et grands tests système; il présente des répartitions indicatives, non un ratio universel [21]. OWASP ASVS fournit une liste versionnée de contrôles de sécurité vérifiables; elle peut servir de catalogue d’exigences, sans autoriser à revendiquer une certification [22]. Les pratiques SRE de tests de fiabilité/rollout concernent surtout la mise en production progressive et ne sont pas revendiquées comme déployées ici [23].

**Pyramide et couches de confiance.** Pour cette application, l’ordre recommandé est : (1) tests unitaires rapides et sans réseau, (2) tests de composants/services et d’accès DB sur base jetable, (3) tests de contrat HTTP/API, (4) peu de parcours de navigateur de bout en bout sur les chemins critiques, puis (5) smoke tests d’infrastructure sur les VM. La répartition exacte est à déterminer par le coût, le risque et la suite existante; on ne copie pas un pourcentage Google comme critère de réussite. Un test UI mock vérifie le rendu et l’état de l’interface; il ne remplace ni l’API réelle ni la base.

| Niveau | Question de test | Exemples DataMining | Preuve minimale |
|---|---|---|---|
| Statique / qualité | Le code est-il syntaxiquement valide et cohérent? | `php -l`, checks JS/Python, `git diff --check` | Commande, version/outils, code retour |
| Unitaire | La règle isolée répond-elle aux entrées limites? | échappement, validation offre, calcul de montants, sanitisation | résultat/assertions, fixtures déterministes |
| Intégration DB | Modèles et migrations fonctionnent-ils sur le vrai moteur? | create/update offre, FK, transaction de commande, migration legacy | base temporaire nommée, état avant/après, nettoyage |
| Contrat API | Routes, statuts, JSON, auth et erreurs respectent-ils le contrat? | API-01…API-20 dans `ApiContractTest.php` | méthode, chemin, réponse attendue/observée, code |
| UI navigateur | Le client peut-il réaliser l’action visible et comprendre les retours? | parcours AUTH, CART, ORD, FACT et pages | navigateur/version, viewport, compte, données; préciser mocks |
| Sécurité | Un contrôle peut-il être contourné ou un autre compte atteint? | SQLi, XSS, CSRF, IDOR, rôles, mass assignment, rate limit, path traversal | test positif/négatif, preuve expurgée, mapping au contrôle |
| Système / exploitation | La configuration VM et services assemblés répond-elle? | Apache, HTTP, Tailscale, TLS strict, RDP, mail, sauvegarde | VM/commit/date, commande, sortie et limites; aucun secret |
| Acceptation / release | Le produit assemblé répond-il aux exigences prioritaires? | smoke + 1 parcours catalogue→commande→facture; scénarios d’administration | critères d’entrée/sortie et décision d’acceptation |

**Python direct et Playwright — distinction des modes.** Le dépôt contient des tests Python qui s’exécutent directement comme scripts (`tests/browser/test_*.py`), des runners qui orchestrent des cas identifiés (`run_auth_suite.py`, `run_cart_suite.py`, `run_ord_suite.py`, `run_fact_suite.py`, `run_admin_suite.py`, `run_dom_suite.py`, `run_cli_suite.py`, `run_reg_suite.py`, `run_nf_suite.py`) et des tests navigateur utilisant Playwright. « Direct en Python » signifie lancer le fichier ou le runner avec l’interpréteur Python; cela ne signifie pas forcément interaction humaine, ni test unitaire. Selon le scénario, le script automatise des actions dans un navigateur Playwright, appelle l’API, prépare des schémas DB isolés ou teste les commandes/infrastructure. Les tests `*_isolated_ui` visent l’interface avec réponses simulées et valident le comportement visuel/interactionnel seulement; les tests `*_isolated_db` utilisent des bases jetables et couvrent le chemin réel DB/API davantage. Préciser le mode pour chaque preuve.

Exemples (à lancer depuis la racine du dépôt, après lecture des options du runner et configuration d’un environnement de recette) :

```bash
# Installation des dépendances navigateur Python (dépôt)
python3 -m venv .venv-playwright
source .venv-playwright/bin/activate
python -m pip install -e '.[browser-test]'
python -m playwright install chromium

# Un test Python précis, direct; vérifie d'abord ses prérequis/configuration
python tests/browser/test_auth01.py

# Suites explicites avec scénarios et options de fixture propres à chaque runner
python tests/browser/run_auth_suite.py --help
python tests/browser/run_cart_suite.py --help
python tests/browser/run_nf_suite.py --tests NF-01 NF-04

# Les cas non fonctionnels Playwright par défaut ciblent l'adresse définie par SAE_BASE_URL
SAE_BASE_URL=http://127.0.0.1:8080/ python tests/browser/run_nf_suite.py --tests NF-01 NF-02
```

Ces commandes documentent comment démarrer; elles ne prouvent pas une exécution actuelle. Les suites de commande/panier peuvent créer des données et utilisent des bases isolées; ne les lancer qu’avec les paramètres de recette requis. `NF-09` est un cas de charge browser limité, protégé par opt-in/allowlist et distinct d’un test de capacité. Le détail et les options faisant autorité sont dans `tests/browser/NF_SUITE_README.md` et les `--help` des runners. Le dépôt contient des scripts Python de test et de navigateur; Playwright est donc nommé comme dépendance de ces scénarios concernés, non comme outil de tous les tests de Python.

**Inventaire exhaustif des URLs applicatives testées/documentées.** Pour lever l’ambiguïté, les tableaux ci-dessous recensent toutes les routes HTTP déclarées dans `projet/back/public/index.php` (47 motifs, y compris les routes d’administration) ainsi que toutes les URL publiques de pages mappées dans `Request.php` (12 chemins). `{id}` et `{page}` sont des paramètres de chemin, pas des URL littérales; les requêtes nécessitent un hôte de recette et les droits indiqués. Ce recensement concerne les routes applicatives du dépôt, pas chaque fichier statique CSS/JS/image, les adresses e-mail, ni les liens externes.

**Pages publiques et interface (HTTP GET)**

| URL publique exacte | Vue rendue | Ce que vérifie la recette navigateur |
|---|---|---|
| `/` | `home` | chargement accueil, navigation principale, responsive et liens catalogue |
| `/offres` | `offres` | catalogue visible et cohérence avec `GET /api/offers` |
| `/serveurs` | `serveurs` | contenu serveur, liens et états de la page |
| `/domaines` | `domaines` | champ de recherche, validation et retours de disponibilité |
| `/docs` | `docs` | rendu documentaire, navigation et absence d’erreur JS |
| `/contact` | `contact` | contenu, formulaire/validation et lien de contact (sans prétendre qu’un mail est envoyé) |
| `/espace-client` | `login` | formulaires d’authentification, messages et navigation inscription |
| `/espace-client/tableau-de-bord` | `dashboard` | accès selon session et rendu des données du compte connecté seulement |
| `/espace-client/commande` | `checkout` | affichage panier/devis et retour d’erreur réseau simulé ou réel selon le scénario |
| `/inscription` | `register` | saisie/validation et gestion des erreurs d’inscription |
| `/admin` | `admin` | accès protégé, rôles, parcours offre/client/service et erreurs |
| `/admin/factures` | `admin-factures` | accès admin, filtres/états, facture, avoir et rappels |

L’endpoint de rendu générique `GET /pages/{page}` fournit les vues listées (le préfixe `/api` est également retiré par le normaliseur de requêtes); la recette doit vérifier qu’un nom inconnu n’expose ni fichier arbitraire ni détail interne. Les ressources statiques sous `/assets/...` sont chargées par les pages mais ne sont pas des routes API MVC et sont contrôlées par les vérifications de chargement/rendu navigateur plutôt que par une ligne d’API ci-dessous.

**API — session, catalogue, service et panier**

| Méthode et URL exacte (`/api` inclus) | Rôle | Contrôle de test associé |
|---|---|---|
| `GET /api/csrf` | obtenir le jeton CSRF | réponse JSON, cookie/session; pas de mutation |
| `POST /api/auth/register` | créer un compte | validation, doublon, hash, CSRF, limitation d’essais |
| `POST /api/auth/login` | ouvrir une session | valide/invalide, limitation, cookie, absence de fuite |
| `GET /api/auth/me` | identité de la session courante | anonyme/authentifié; ne pas exposer un autre compte |
| `POST /api/auth/logout` | fermer la session | CSRF, cookie/session invalidé |
| `GET /api/offers` | catalogue actif | contrat JSON, prix/période, offres inactives exclues |
| `GET /api/offers/{id}` | détail d’une offre | id présent/inconnu/inactif et contrat de réponse |
| `GET /api/services` | services du compte | authentification et cloisonnement par client |
| `GET /api/services/domains` | tarifs/services de domaine | contrat et données cohérentes; pas de promesse de réservation externe |
| `GET /api/services/domains/check` | contrôle local du nom de domaine | nom valide/vide/invalide/déjà enregistré; ne teste pas un registrar public |
| `GET /api/cart` | consulter le panier | session, structure JSON et isolation |
| `POST /api/cart` | ajouter une offre au panier | auth/CSRF, validation quantité et offre active |
| `DELETE /api/cart/{id}` | retirer une ligne | CSRF, id existant/inconnu, seul panier du propriétaire modifié |
| `DELETE /api/cart` | vider le panier | CSRF et session du propriétaire |
| `GET /api/search` | recherche globale | UTF-8, entrée hostile, résultats plafonnés, services du seul client connecté |

**API — commande, espace client et facturation**

| Méthode et URL exacte (`/api` inclus) | Rôle | Contrôle de test associé |
|---|---|---|
| `POST /api/orders/quote` | devis sans finaliser la commande | panier vide, HT/TVA/TTC, quantité, CSRF; aucun ordre créé |
| `POST /api/orders` | créer commande, services et facture | transaction, panier, auth/CSRF, paiement simulé et garde-fou de provisionnement |
| `GET /api/orders` | lister les commandes du client | session et cloisonnement client |
| `GET /api/orders/{id}` | consulter une commande | existence, autorisation objet/IDOR, réponse 404/403 conforme |
| `GET /api/dashboard` | synthèse espace client | session, compte et ressources du seul propriétaire |
| `GET /api/notifications` | lister notifications internes | session et isolation client; ne prouve aucun envoi d’e-mail |
| `POST /api/notifications/{id}/read` | marquer une notification lue | CSRF, propriété de l’objet, date de lecture |
| `GET /api/invoices` | lister les factures du client | session et isolation client |
| `GET /api/invoices/{id}` | détail facture | propriétaire, id inconnu, montants et statut |
| `GET /api/invoices/{id}/pdf` | télécharger facture PDF | propriétaire, type/contenu PDF, aucune fuite de fichier |
| `POST /api/invoices/{id}/send` | demander l’envoi facture | authentification/CSRF, réponse et limites d’intégration mail constatées |

**API — administration** (toutes ces routes doivent être testées avec un rôle administrateur et un compte non-administrateur; mutations avec CSRF quand applicable)

| Méthode et URL exacte (`/api` inclus) | Rôle | Contrôle de test associé |
|---|---|---|
| `GET /api/admin/overview` | indicateurs administratifs | agrégats, périodes, absence de fuite hors périmètre |
| `GET /api/admin/clients` | liste clients | accès rôle, pagination/volume si applicable, champs exposés |
| `POST /api/admin/clients/{id}/status` | activer/désactiver client | transitions permises, audit, refus non-admin |
| `DELETE /api/admin/clients/{id}` | supprimer client | uniquement fixture jetable, cascades, audit/politique, sentinelle intacte |
| `GET /api/admin/services` | liste des services | jointures et accès admin |
| `POST /api/admin/services/{id}/status` | état de service | transition valide, audit, id absent et non-admin |
| `GET /api/admin/offers` | liste admin du catalogue | inclut éventuellement inactives, accès rôle |
| `POST /api/admin/offers` | ajouter offre | validation, identifiant unique, audit, statuts HTTP |
| `POST /api/admin/offers/{id}` | modifier offre | champs modifiables uniquement, limites et audit |
| `POST /api/admin/offers/{id}/status` | activer/désactiver offre | visibilité catalogue, id inconnu, audit |
| `GET /api/admin/payments` | synthèse/paiements simulés | contrôle d’accès et distinction entre simulation et encaissement |
| `POST /api/admin/notifications` | action de notification admin | auth/CSRF, destinataire/validation; ne pas affirmer transport mail réel |
| `POST /api/admin/campaigns/block` | bloquer une campagne | raisons/états, audit; ne présume pas un service de mailing |
| `GET /api/admin/databases` | informations de bases affichées à l’admin | rôle, absence de secrets/identifiants sensibles |
| `GET /api/admin/audit` | consulter journal audit | rôle, pagination/filtrage, aucune donnée secrète |
| `GET /api/admin/invoices` | liste factures admin | rôle, filtres et montants |
| `GET /api/admin/invoices/{id}/pdf` | PDF facture côté admin | rôle, existence et réponse PDF |
| `POST /api/admin/invoices/{id}/reminders` | enregistrer/déclencher rappel | rôle, compteur, pas d’envoi externe présumé |
| `POST /api/admin/invoices/{id}/status` | changer état facture | transition permise, audit, id inconnu |
| `POST /api/admin/invoices/{id}/credits` | émettre un avoir | limites, motif, montant, cumul et audit |

Pour chaque route, le cas de contrat compare méthode, URL, code HTTP, type/structure JSON ou PDF et résultat d’autorisation. Les scénarios de sécurité ajoutent au minimum appels anonymes, rôle incorrect, objet d’un autre client, id inexistant, charge malformée et répétition/limitation pour les routes concernées. Une route marquée dans le tableau n’est pas réputée testée simplement parce qu’elle est documentée : la matrice d’exécution doit indiquer l’identifiant du cas et son statut effectif.

**Conception des cas.** Chaque test reçoit un identifiant stable, une exigence liée, priorité/risque, préconditions, jeu de données, étapes, résultat attendu, résultat observé, statut, version testée, responsable et pièce de preuve. Pour les valeurs, couvrir classes valides, limites, vides, invalides, autorisation et concurrence si pertinent. Une suite doit isoler ses fixtures et nettoyer ce qu’elle crée; elle ne doit pas dépendre de l’ordre d’exécution ni d’un compte partagé. Un test aléatoire doit fixer/consigner sa seed. Les attentes et les tolérances sont écrites avant le lancement.

**Sécurité et vérification.** Les scénarios sont associés à une version explicite de la matrice OWASP ASVS et aux contrôles adaptés : validation/encodage, authentification, session, autorisation objet, protection fichier, gestion des erreurs, secrets et TLS. Certains contrôles s’automatisent, mais les permissions métier, l’exposition réseau, le contenu des journaux et la configuration des VM exigent aussi une revue manuelle. Le projet n’a pas été évalué contre l’ensemble d’ASVS v5 et ne revendique aucun niveau ASVS.

**Gates de qualité recommandés.** Avant fusion d’une modification : syntaxe/lint; tests unitaires; tests ciblés de la règle modifiée; tests de contrat pertinents; revue des migrations; vérification de secrets. Avant une version de démonstration : suite API + tests DB isolés + quelques parcours E2E critiques + smoke tests de déploiement; aucun P0 ouvert; les échecs et tests non exécutés restent visibles. Avant une mise en production réelle (hors état actuel) : revue indépendante adaptée au risque, restauration testée, durcissement TLS, secrets gérés hors code, contrôles d’accès réseau, surveillance et rollback préparé. Ces gates sont une proposition, pas la description d’un pipeline CI existant.

**Flakiness, échecs et triage.** Un test instable ne doit pas être relancé en boucle jusqu’au vert. Enregistrer l’échec original, isoler cause produit/environnement/test, désactiver temporairement uniquement avec ticket, propriétaire et échéance, puis corriger ou supprimer le scénario. Ne pas marquer un test « Réussi » parce qu’il a passé après un retry sans conserver la première erreur. Les échecs de sécurité P0/P1 bloquent l’acceptation; les autres écarts ont sévérité, responsable, mitigation et échéance.

**Portée actuelle des tests.** Le dépôt possède tests PHP (`SecurityTest`, `IntegrationTest`, `ProvisioningGatewayTest`, `ServerRenderedPagesTest`, `ApiContractTest`), suites navigateur Python par domaines fonctionnels, scripts CLI/provisioning, matrices et un plan de recette manuelle. Les rapports consignent différents nombres et résultats selon date/contexte : 47 tests provisioning dans une preuve terminal antérieure; un résultat utilisateur de 128 assertions API et sous-suites AUTH/CART/ORD/FACT; 20 scénarios dans le lanceur API actuel selon README. Ces chiffres ne sont pas interchangeables et ne sont pas revalidés par la seule écriture de ce chapitre. Le plan manuel précise également que ses cas de campagne démarrent « Non exécuté » tant qu’une preuve n’est pas ajoutée.

**Tests SQL de conformité.** Une suite dédiée a été ajoutée dans [`back/tests/sql/test_conformite.sql`](back/tests/sql/test_conformite.sql), avec un lanceur [`run.sh`](back/tests/sql/run.sh). Elle contient 36 contrôles en lecture seule, adaptés aux tables réellement présentes dans DataMining. Les groupes vérifient : base et structure attendues (SQL-01 à 04); catalogue, types/périodes, prix, quotas et indicateurs binaires (SQL-05 à 09); comptes clients (SQL-10 à 11); commandes et lignes, références et rapprochement du HT avec les lignes (SQL-12 à 18); services/domaines et orphelins (SQL-19 à 21); factures, dates, montants, avoirs et cumul des avoirs (SQL-22 à 28); contraintes FK et index uniques (SQL-29 à 30); rapprochement du détail `facture_lignes` avec le montant HT facturé (SQL-31); puis les contrôles du catalogue SGBD : présence des deux déclinaisons (SQL-32), absence de l’offre générique `base` (SQL-33), lignes de facture rattachées à une offre existante (SQL-34), service SGBD porteur d’un moteur connu (SQL-35) et cohérence moteur/offre (SQL-36).

Chaque requête retourne un identifiant, un nom de contrôle, `PASS` ou `FAIL` et un détail exploitable; le lanceur déduit le nombre attendu de contrôles du fichier SQL (31 aujourd’hui), renvoie un code non nul en cas de requête SQL en erreur, de résultat `FAIL` ou si ce nombre change, et ignore explicitement SQL-01 (nom de la base de recette) quand il vise un schéma jetable autorisé par `ALLOW_NON_DATAMINING_TEST_DB=1`. Ces mêmes contrôles sont rejoués par le cas ORD-07 sur son schéma jetable, avec SQL-01 signalé comme non applicable. Le lancement est : `DB_HOST=127.0.0.1 DB_USER=utilisateur DB_PASS='…' projet/back/tests/sql/run.sh`. Le script vise par défaut la base `datamining` et refuse une autre valeur de `DB_NAME`, sauf autorisation explicite pour un schéma jetable. Il ne doit être exécuté que sur la base de recette/dev que l’on a vérifiée. Il ne modifie aucune donnée, mais la connexion doit disposer de droits de lecture sur les tables et métadonnées. La commande ne doit jamais exposer le secret dans un historique ou un rapport.

Ces tests de cohérence sont une couche de diagnostic, pas une preuve de couverture exhaustive ni de conformité à toutes les exigences. Les contrôles de rapprochement financier tolèrent un écart de 0,02 € pour signaler sans imposer une politique d’arrondi absente du schéma. Une anomalie sur données historiques doit être investiguée, non masquée en supprimant la ligne. Les contrôles FK reflètent les huit relations déclarées dans le schéma; les références `offre_id` et `factures.commande_id` qui ne sont pas toutes protégées par FK sont vérifiées par des anti-jointures SQL. Certains seuils (présence d’au moins une offre active, validité métier des états et cohérence de dates) sont des règles de recette proposées à confronter au jeu de données légitime.

Avant d’intégrer ce contrôle dans une CI, il faut l’exécuter sur une base temporaire MariaDB/MySQL initialisée avec le DDL et migrations du commit candidat, documenter versions moteur et script, publier le résumé et traiter les résultats. **La suite n’a pas été exécutée dans l’environnement de rédaction, faute de client MySQL/MariaDB disponible**; aucun résultat PASS n’est donc revendiqué ici.

**Critères de sortie de campagne.** Pour une livraison scolaire contrôlée : tous les cas P0/P1 du périmètre doivent être exécutés ou explicitement bloqués/non livrés; zéro anomalie critique/haute ouverte sans décision documentée; migrations appliquées à une base jetable; tests de propriétaire/CSRF réussis; captures ou journaux expurgés; commit, environnement et date UTC identifiés. Cette décision de recette ne vaut pas certification de sécurité ni garantie de service en production.

**Références du projet :** [`Plan de tests manuels`](tests-manuels/PLAN_TESTS_MANUELS.md), [`Matrice d’exécution`](tests-manuels/MATRICE_EXECUTION.csv), [`Suite API`](back/tests/ApiContractTest.php), [`runner agrégé`](../test_all.sh), [`guide des tests`](README.md).

#### 4.17.9 Structure du PDF d’une facture et explication du code de génération

Cette section suit le chemin réel entre la finalisation d’une commande et le fichier PDF. Le fichier principal est [`FacturePdf.php`](back/app/Services/FacturePdf.php); il est appelé par `OrderController`, puis le chemin du fichier est conservé dans `factures.pdf_path` et peut être servi par `InvoiceController`. La présence d’un PDF prouve la génération d’un document, pas un encaissement bancaire ni la conformité fiscale complète.

##### 4.17.9.1 Données qui alimentent le document

Dans `OrderController::create`, le backend, après authentification et vérification CSRF, ouvre une transaction. Il crée la commande et ses lignes, applique le statut de démo, crée les services applicatifs, puis appelle `Facture::createFromCommande`. Le modèle [`Facture.php`](back/app/Models/Facture.php) construit numéro `F-AAAA-NNNN`, date d’émission, échéance à 30 jours et montant TTC à partir du montant HT et de la constante `TVA_RATE` (20 %). La facture est ensuite marquée `payee` dans le flux de démonstration; ce statut n’est pas un reçu bancaire.

Le contrôleur transforme ensuite les lignes de la commande en détail facturé et le transmet à `Facture::createFromCommande`, qui écrit la facture et ses lignes `facture_lignes` dans la même transaction. Chaque ligne reprend l’offre, la quantité, le prix unitaire HT figé à la commande, un libellé explicite (« … — abonnement mensuel » ou « … — réservation annuelle »), la `periode` et la `duree_mois` (1 pour un abonnement, 12 pour un domaine). `Facture::lignesPourPdf()` relit ce détail, le reconstruit depuis `commande_lignes` si une facture ancienne n’a pas de lignes, et ne retombe sur une ligne de synthèse que si la commande d’origine est absente. Le PDF présente donc une ligne par service facturé, y compris la réservation annuelle du domaine au milieu d’abonnements mensuels. Les routes de régénération du PDF (`InvoiceController` et `AdminInvoiceController`) utilisent le même détail, ce qui évite de réintroduire un document de synthèse.

##### 4.17.9.2 Étapes de `FacturePdf::generer`

1. **Préparer le dossier de sortie.** Le générateur vérifie `INVOICE_DIR` et le crée si nécessaire. Le code demande actuellement un mode `0777`; sur une installation réelle, il faut préférer un propriétaire/groupe dédiés et des permissions minimales, puis vérifier les permissions effectives du système.
2. **Permettre un test d’échec contrôlé.** Si `FACTURE_PDF_FORCE_FAILURE=1`, une exception est levée. Ce commutateur sert à tester la dégradation de la commande sans installer un bug ou modifier le code; il ne doit pas rester activé dans l’environnement normal.
3. **Choisir le moteur PDF.** `chargerTcpdf()` cherche l’autoloader Composer dans `back/vendor/autoload.php`, puis le fichier TCPDF `back/vendor/tcpdf/tcpdf/tcpdf.php`. Si aucun moteur TCPDF disponible ne peut être chargé, le service tente une version minimale embarquée au lieu de laisser la facture entièrement dépourvue de fichier.
4. **Initialiser la page.** La branche TCPDF configure un document A4 portrait en millimètres, la société comme auteur/créateur, le titre avec le numéro de facture, des marges de 15 mm et une coupure de page automatique avec marge basse de 20 mm, puis ajoute la première page.
5. **Dessiner les blocs métier et visuels.** Le code écrit l’identité DataMining, le titre « FACTURE N° », le statut, le client (nom/e-mail), les dates d’émission et d’échéance. Il construit ensuite les en-têtes du tableau de lignes, parcourt `$lignes` et affiche description, quantité, prix unitaire HT et total HT.
6. **Afficher les totaux.** Le sous-total vient de `montant_ht`; la TVA affichée est calculée par différence `montant_ttc - montant_ht` et étiquetée « TVA 20 % »; le TTC vient de `montant_ttc`. Le service n’effectue pas ici un nouveau calcul fiscal détaillé ligne par ligne : il présente les valeurs déjà stockées. Si elles sont incohérentes, le PDF peut les reproduire; il faut tester cette cohérence en amont.
7. **Ajouter le pied de page informatif et enregistrer.** Une mention sur l’échéance et le rappel est ajoutée, puis `Output($path, 'F')` écrit le fichier sous `INVOICE_DIR/{numero}.pdf`; par défaut `INVOICE_DIR` pointe vers `projet/back/storage/invoices`, mais une variable d’environnement peut le remplacer. La méthode retourne ce chemin. Le contrôleur le stocke dans `factures.pdf_path`.

Le style TCPDF emploie la police Helvetica, bleu profond pour marque/totaux, gris pour les métadonnées et un tableau bordé. Les hauteurs/largeurs de cellules (100 + 20 + 30 + 30 mm) font 180 mm, cohérents avec la zone utile d’une page A4 après marges de 15 mm de chaque côté.

##### 4.17.9.3 Fallback sans TCPDF

`genererPdfMinimal()` construit un PDF 1.4 d’une page à partir de cinq objets PDF : catalogue, arbre de pages, page, flux de commandes graphiques et police Helvetica Type 1. Les informations sont converties vers Windows-1252 si `iconv` est disponible; les parenthèses et antislashs sont échappés pour ne pas casser les chaînes PDF. Le flux place chaque ligne de texte à une coordonnée verticale différente, puis construit la table xref et le trailer nécessaires à la lecture du fichier.

Ce fallback garantit une sortie PDF très simple, mais ne reproduit pas toute la mise en page TCPDF : pas de vrais tableaux graphiques, colonnes alignées, couleur/branding équivalents ni mise en page multi-pages sophistiquée. Il faut tester les deux branches dans les environnements qui les utilisent et ne pas confondre « fichier PDF valide » avec « rendu éditorial identique ».

##### 4.17.9.4 Livraison, autorisation et erreur

La route client `GET /api/invoices/{id}/pdf` dans [`InvoiceController.php`](back/app/Controllers/InvoiceController.php) exige une session, retrouve la facture et vérifie que `factures.client_id` correspond à l’utilisateur connecté. Si le fichier manque, elle le régénère, met à jour `pdf_path`, puis vérifie les chemins résolus : le fichier doit se trouver à l’intérieur de `INVOICE_DIR`. Elle renvoie `Content-Type: application/pdf`, `Content-Disposition: inline` et lit le fichier. Le contrôle de propriété et celui contre la traversée de chemin sont donc des éléments importants des tests de sécurité.

La génération du PDF est encapsulée dans un `try/catch` dans la transaction de commande. Si elle échoue, la commande et la facture peuvent quand même être conservées; la réponse signale `pdf_error` et le détail technique va au journal serveur. Cette dégradation évite de perdre une commande pour un problème de rendu, mais demande une reprise/régénération explicite et un contrôle de l’état de `pdf_path`.

`POST /api/invoices/{id}/send` vérifie aussi que la facture appartient au client et qu’une adresse e-mail est valide; si le PDF est manquant il le génère, puis enregistre un événement de demande de livraison via `FactureNotification`. Dans le code observé, le résultat est `delivery: notification_recorded`; **cela n’envoie pas effectivement un message SMTP**. Il ne faut donc pas décrire cette route comme une preuve d’envoi ou de réception d’e-mail.

##### 4.17.9.5 Lecture guidée des morceaux de code

| Fichier / bloc | Ce que fait le code | Pourquoi c’est utile / contrôle associé |
|---|---|---|
| `OrderController::create` — création commande | Ouvre la transaction, crée commande/lignes, services et facture; appelle le générateur | Garantit que les données métier suivent un flux contrôlé; l’échec du PDF est traité séparément |
| `Facture::createFromCommande` | Reçoit client, commande, montant HT et type; attribue numéro/date/échéance/TTC | Centralise les métadonnées et montants persistés; tester l’unicité du numéro sous concurrence |
| `FacturePdf::generer` — dossier et garde d’échec | Crée `INVOICE_DIR`, lit le flag de test et choisit TCPDF/fallback | Contrôler permissions, erreurs d’écriture et résultat du fallback |
| `FacturePdf::chargerTcpdf` | Charge Composer ou le fichier TCPDF direct; lève une exception sinon | Dépendance facultative avec chemin de secours; ne pas masquer les erreurs de rendu |
| `FacturePdf::generer` — métadonnées et blocs | Définit A4, auteur, marges, marque, destinataire, dates et lignes | Donne au PDF une structure lisible et des métadonnées consultables |
| `FacturePdf::generer` — totaux et `Output` | Formate les montants et écrit le fichier dans le répertoire facture | Vérifier l’égalité des montants, le fichier réel, le type MIME et le chemin stocké |
| `FacturePdf::genererPdfMinimal` | Écrit directement un PDF minimal avec objets/xref | Secours d’installation sans TCPDF; comparer visuellement et parser les textes |
| `InvoiceController::pdf` | Contrôle la propriété client, régénère au besoin, limite le chemin, transmet le contenu | Prévient l’IDOR et le path traversal; vérifier réponse anonyme, autre client et identifiant absent |
| `InvoiceController::send` | Enregistre une demande de livraison avec destinataire et chemin | Tester la validation et l’audit; cela ne constitue pas un envoi SMTP |

##### 4.17.9.6 Vérifications recommandées sur le PDF

Sur une facture synthétique appartenant à un client de test, contrôler : signature d’en-tête `%PDF-`; ouverture par un lecteur ou parseur indépendant; numéro, nom/e-mail, dates, statut, lignes, quantité, PU HT, total ligne, sous-total, TVA et TTC; caractères accentués; page supplémentaire si beaucoup de lignes; cohérence entre DB, devis, facture et PDF; permissions du fichier; absence de secrets; chemin dans `INVOICE_DIR`; route autorisée pour le propriétaire et refusée pour un autre client; régénération après suppression du fichier de fixture; comportement de `FACTURE_PDF_FORCE_FAILURE=1`; et différence de rendu TCPDF/fallback. Nettoyer les fichiers uniquement dans un espace de test isolé.

Les éléments de source à commenter lors d’une soutenance sont [`FacturePdf.php`](back/app/Services/FacturePdf.php), [`OrderController.php`](back/app/Controllers/OrderController.php), [`Facture.php`](back/app/Models/Facture.php), [`InvoiceController.php`](back/app/Controllers/InvoiceController.php), ainsi que la constante `TVA_RATE` dans `back/config/config.php` et la colonne `pdf_path` du schéma SQL.

### 4.18 Protection des données personnelles et RGPD

Cette section décrit les données personnelles que le code peut traiter, les mesures observées, les limites et les pratiques à prévoir avant tout usage réel. Le RGPD ne se réduit pas à une bannière ou à un fichier de politique de confidentialité : il encadre les finalités, la base légale, l’information, les droits, la conservation, la sécurité, les sous-traitants et la responsabilité. Les liens ci-dessous renvoient aux textes et organismes publics. Cette analyse de projet **n’est ni un avis juridique ni une certification de conformité**. Le responsable de traitement réel, les contrats, les personnes concernées et l’environnement de production ne sont pas identifiés par le seul dépôt.

#### 4.18.1 Quelles données sont concernées ?

Une donnée personnelle est toute information relative à une personne physique identifiée ou identifiable. Dans ce projet, une adresse e-mail, un nom client, un identifiant, une adresse IP ou une facture liée à un compte doivent donc être traités comme potentiellement personnels. Les données fictives d’exemple ne rendent pas automatiquement sûr un déploiement qui recevrait ensuite de vraies données.

| Catégorie | Éléments repérés dans le projet | Où les trouver / risques |
|---|---|---|
| Compte | `clients.id`, nom, e-mail, hash du mot de passe, téléphone/adresse facultatifs, état, date de création | Base MariaDB, session et écran client; risque d’usurpation et d’exposition de coordonnées |
| Authentification/session | E-mail et mot de passe transmis au login, cookie PHP, identifiant de session, jeton CSRF; limitation de tentatives fondée sur l’e-mail | Requêtes, stockage de session et fichiers de rate-limit; les fichiers de limitation et logs doivent également être contrôlés |
| Panier/commande | Offres, quantité, options, prix, référence, totaux HT/TTC, état, client, date | Session puis tables `commandes`/`commande_lignes`; aucune donnée de carte bancaire n’est traitée par le paiement simulé |
| Services/domaines | Service, état, ressource JSON, échéance; nom et extension de domaine associés au client | Tables `services` et `domaines`; un domaine enregistré peut révéler une identité ou une activité |
| Facturation | Numéro, client, montants, statut, dates, compteur de rappels, chemin du PDF | `factures`, PDF et journaux de livraison; pièces pouvant relever d’obligations comptables distinctes du compte courant |
| Traces administratives | Acteur, action, entité, identifiant et détails JSON | `admin_audit_log`; ne pas y écrire mots de passe, tokens, session IDs ou contenu superflu |
| Notifications | Titre, message, dates de lecture, client destinataire | `client_notifications`; notification stockée dans l’app, pas nécessairement un e-mail |
| Navigation/préférence | Requêtes de recherche et thème conservé par `localStorage` | La recherche applicative n’enregistre pas un historique repéré; les journaux Apache peuvent néanmoins garder IP, URL/query string et user-agent selon la configuration réelle |
| Sauvegardes | Copie de `/var/www/sae` et dump de la base `datamining` selon le code de sauvegarde | Snapshots locaux pouvant contenir comptes, factures, PDF, configuration et autres données sous le répertoire source |

Les finalités et bases légales doivent être déterminées par le responsable de traitement **traitement par traitement** : gestion du compte/commande peut relever de mesures précontractuelles ou de l’exécution du contrat; conservation comptable peut répondre à une obligation légale; sécurité peut demander une analyse d’intérêt légitime. Ces exemples sont à confirmer en fonction de l’entité, du service et des lois applicables; le code ne choisit pas les bases légales.

#### 4.18.2 Principes et obligations à appliquer

Le [Règlement (UE) 2016/679 — RGPD, texte français officiel EUR-Lex](https://eur-lex.europa.eu/eli/reg/2016/679/oj?locale=fr) fixe notamment les obligations suivantes :

| Principe / obligation | Repère RGPD | Mise en pratique attendue pour DataMining |
|---|---|---|
| Licéité, loyauté, transparence, finalité, minimisation, exactitude, limitation de conservation, intégrité/confidentialité et responsabilité | Art. 5 | Une finalité précise par champ, données minimales, procédure de correction/purge et preuves conservées |
| Base légale de chaque traitement | Art. 6 | Documenter l’exécution du contrat, l’obligation légale, le consentement ou l’intérêt légitime, selon le cas réel; ne pas appliquer une base unique à toutes les données |
| Information des personnes | Art. 12–14 | Notice claire au moment de la collecte: responsable, finalités, base, destinataires, durée, droits et contact |
| Droits des personnes | Art. 15–22 | Parcours vérifié d’accès, rectification, effacement, limitation, opposition et portabilité lorsque le droit s’applique; exceptions légales documentées |
| Protection dès la conception et par défaut | Art. 25 | Champs facultatifs réellement facultatifs, accès minimal, aucune donnée d’un autre client, paramètres sûrs par défaut |
| Sous-traitants | Art. 28 | Contrat/instructions, confidentialité, sécurité, assistance pour les demandes/violations et sort des données en fin de prestation |
| Registre des traitements | Art. 30 | Tenir le registre lorsqu’il est requis; ne pas présumer l’exemption d’une petite organisation sans examen |
| Sécurité | Art. 32 | Mesures adaptées au risque : contrôle d’accès, chiffrement lorsque pertinent, disponibilité, restauration et évaluations régulières |
| Violation de données | Art. 33–34 | Documenter tous les incidents; notification de l’autorité si le seuil de risque est atteint et, si risque élevé, information des personnes; le délai de 72 h de l’art. 33 est encadré et commence à la prise de connaissance par le responsable |
| Analyse d’impact | Art. 35 | Évaluer si le traitement envisagé est susceptible d’engendrer un risque élevé et consigner la décision d’AIPD |
| Transferts internationaux | Art. 44 et suivants | Identifier hébergeurs et destinataires réels, leurs pays et garanties; aucune localisation n’est déduite d’un nom de fournisseur |

L’organisme peut consulter les ressources pratiques de la [CNIL](https://www.cnil.fr/fr), les pages [droits des personnes](https://www.cnil.fr/fr/passer-laction/les-droits-des-personnes-sur-leurs-donnees), [durées de conservation](https://www.cnil.fr/sites/cnil/files/atoms/files/guide_durees_de_conservation.pdf), [sécurité des données personnelles — guide 2024](https://www.cnil.fr/sites/cnil/files/2024-03/cnil_guide_securite_personnelle_2024.pdf), [sauvegardes](https://www.cnil.fr/fr/securite-sauvegarder), [violations de données](https://www.cnil.fr/fr/notifier-une-violation-de-donnees-personnelles) et les lignes directrices du [Comité européen de la protection des données (CEPD/EDPB)](https://www.edpb.europa.eu/our-work-tools/our-documents_en). Pour la durée légale des pièces comptables en France, consulter le [Code de commerce sur Légifrance](https://www.legifrance.gouv.fr/codes/texte_lc/LEGITEXT000005634379/), notamment l’article L.123-22, puis valider le périmètre avec l’organisme compétent. Les durées légales d’archivage ne justifient pas une conservation indéfinie de l’ensemble du compte actif.

#### 4.18.3 Mesures déjà visibles et limites du code

Des protections techniques existent dans le dépôt : les mots de passe sont vérifiés avec `password_verify()` et les inscriptions utilisent `password_hash()`; les mutations contrôlées utilisent un jeton CSRF; plusieurs accès SQL utilisent des requêtes préparées; la session est régénérée après connexion; certaines routes vérifient le propriétaire de la commande/facture; le cookie de session est `HttpOnly`, `SameSite=Lax` et `Secure` si PHP détecte HTTPS. Ces mécanismes réduisent certains risques, mais ne suffisent pas à établir la conformité RGPD.

Les limites opérationnelles qui ressortent du dépôt et doivent être traitées avant une collecte réelle sont :

- aucun responsable juridique, DPO, registre, notice complète ou contrat de sous-traitance n’est établi dans l’application;
- aucun délai complet de conservation par catégorie n’est configuré; il n’y a pas de mécanisme client d’export, rectification de profil, effacement ou limitation;
- la suppression administrative d’un client existe et certaines clés étrangères suppriment factures/services/domaines/commandes en cascade; il faut traiter séparément les obligations d’archivage comptable avant d’utiliser cette action;
- pendant le login, `AuthController` passe le tableau client complet à `Auth::login`; le code de session retire le hash lors de la vérification ultérieure, mais il faut vérifier et corriger le stockage initial afin que `mot_de_passe` ne soit jamais gardé dans la session;
- les valeurs de démo et les identifiants codés dans certains fichiers sont réservés au laboratoire et ne doivent pas servir à une instance qui collecte de vraies données;
- la validité du cookie derrière un reverse proxy doit être confirmée par observation des réponses réelles; ne pas faire confiance à un en-tête proxy arbitraire;
- les journaux Apache/PHP, stockage de PDFs, fichiers rate-limit et accès administrateur doivent avoir une durée, des permissions et une purge définies;
- une préférence `localStorage` ou un log technique peuvent relever des règles applicables aux traceurs/terminaux ou contenir des données personnelles; inventorier les pratiques réellement déployées.

#### 4.18.4 Sauvegardes : comportement observé et protection à ajouter

Le module [`sae_provision/setup_server/backups.py`](../sae_provision/setup_server/backups.py) définit une sauvegarde quotidienne via cron à **03 h 00**, une racine `/var/backups/sae`, une source `/var/www/sae`, la base `datamining` et une rétention nominale de **180 jours**. `run_backup()` crée un répertoire daté, synchronise les fichiers avec `rsync -a --delete` et peut utiliser `--link-dest` vers le snapshot précédent; le dump MariaDB est généré avec `mariadb-dump --single-transaction --routines --triggers --databases datamining`, compressé par `gzip` sous `datamining.sql.gz`. Un lien `latest` est remplacé de façon atomique après la copie. Les répertoires anciens sont supprimés selon leur date de modification et le seuil `RETENTION_DAYS`.

La configuration crée le répertoire avec le mode demandé `0700`, le script wrapper en `0750`, une tâche cron root et une rotation hebdomadaire de huit journaux `/var/log/sae-backup.log`.

Depuis le 26/12/2026, une **seconde sauvegarde, par client**, est décrite par `sae_provision/setup_server/client_backups.py` : tâche cron `03:30` (après celle de `03:00`), racine `/var/backups/sae/clients`, source `/var/www/sae/tenants/<compte>`, rétention lue dans la politique (`backup_retention_days`, 180 j). Chaque instantané `<compte>/<AAAA-MM-JJ>/` est une copie `rsync -a --delete --chown=<compte>b:<compte>b` posée en lecture seule (répertoires `0555`, fichiers `0440`) et repointée par un lien `latest` ; seul le compte de sauvegarde du client, chrooté en SFTP, la lit — le compte d'hébergement n'y accède pas. La rétention ne purge que les instantanés du client concerné et une relance le même jour reconstruit l’instantané du jour au lieu d’échouer sur un arbre `0555`. Comme pour la sauvegarde globale, **ce sont des paramètres et des tests, pas la preuve que le cron s’exécute sur la VM ni qu’une restauration a été réussie**. **Ce sont des paramètres du code de provisionnement, pas une preuve que le cron s’exécute actuellement sur la VM ni que chaque archive est restaurable.** La sauvegarde examinée est locale au serveur; le code ne montre pas de chiffrement des archives, de copie hors site ou de copie déconnectée. `--delete` peut répercuter une suppression dans le nouveau snapshot; le rôle du chemin de destination et les droits doivent être strictement contrôlés.

Les données présentes dans un backup restent des données personnelles. Pour rendre le dispositif plus robuste : limiter l’accès aux comptes d’exploitation nécessaires; chiffrer les copies et le transport si elles sortent du serveur; conserver au moins une copie isolée et géographiquement distincte selon l’analyse de risque; surveiller les échecs; vérifier périodiquement les checksums et effectuer des restaurations de test dans un environnement isolé. Les recommandations CNIL de sauvegarde et de reprise soutiennent la vérification de l’intégrité/restauration, la protection des copies et leur isolement; elles ne signifient pas que ces mesures sont déjà réalisées dans ce projet.

**Lien entre sauvegarde et droit à l’effacement :** une suppression du compte dans la base active ne retire pas immédiatement la donnée des snapshots existants. Il faut définir une procédure documentée : effacement/anonymisation des systèmes actifs; registre de la demande; expiration normale des copies selon la politique annoncée; blocage d’un usage opérationnel des backups; et, si une copie est restaurée, réapplication des demandes d’effacement/restriction toujours en vigueur avant remise en service. Ne pas promettre une purge instantanée de toutes les sauvegardes sans mécanisme qui la garantit.

#### 4.18.5 Cycle de vie recommandé pour une donnée personnelle

1. **Avant la collecte :** identifier le responsable, la finalité, la base légale, les champs vraiment nécessaires, les destinataires et le délai; décider si le registre/AIPD est requis.
2. **À la collecte :** fournir la notice pertinente; distinguer les champs obligatoires et facultatifs; éviter les données sensibles et les secrets dans les formulaires ou les URL.
3. **Pendant l’usage :** séparer les rôles, vérifier le propriétaire sur chaque requête, réduire les données de session, protéger les transferts, journaliser les actions nécessaires sans données superflues et corriger les données inexactes.
4. **À la fin de la finalité :** supprimer ou anonymiser les données non nécessaires; déplacer dans un archivage restreint les pièces qui doivent être conservées en vertu d’une obligation; définir les exceptions au droit à l’effacement avec le responsable.
5. **Dans les backups :** appliquer une rétention fixée, protéger les archives au niveau des données actives, contrôler les accès, documenter les demandes différées et réconcilier les effacements après restauration.
6. **Lors d’une demande de droits :** authentifier la demande de manière proportionnée, rechercher les données dans les systèmes actifs et supports concernés, répondre dans les délais du règlement (en règle générale un mois, sous réserve des modalités et prolongations de l’art. 12), respecter les droits des tiers et garder une trace minimale de traitement de la demande.
7. **Lors d’un incident :** contenir sans détruire les preuves, informer le responsable, évaluer confidentialité/intégrité/disponibilité et personnes touchées, documenter décision/mesures et appliquer les obligations d’articles 33–34 si leurs seuils sont réunis.

#### 4.18.6 Conclusion de conformité

L’application met en œuvre plusieurs contrôles de sécurité pertinents, et le dépôt contient un module de backup avec une politique de rétention programmée. Néanmoins, la notice, le responsable de traitement, les bases légales, l’exercice outillé des droits, les durées par catégorie, la protection hors site/chiffrée des sauvegardes et les tests de restauration ne sont pas tous établis par les preuves examinées. **Le rapport ne déclare donc pas le projet conforme au RGPD.** Avant toute utilisation de données réelles, les décisions de gouvernance et les contrôles de l’environnement effectivement déployé doivent être validés par l’organisation responsable et, selon le cas, son DPO/conseil juridique.

Le document d’inventaire local [`RGPD_DONNEES_PERSONNELLES.md`](RGPD_DONNEES_PERSONNELLES.md) complète cette synthèse avec un registre préliminaire, une liste de lacunes et un plan d’action. Il a lui-même le statut d’analyse technique à faire valider, pas de politique juridique publiée.

### 4.19 Préparation à la production — écarts et critères go/no-go

La section 4.18 couvre la protection des données; elle ne constitue pas à elle seule un feu vert de mise en production. Cette liste rassemble les écarts **visibles ou non démontrés par le dépôt et les preuves consultées**. « Non vérifié » ne signifie pas qu’une fonction est forcément absente du serveur; cela signifie qu’aucune preuve suffisante ne permet de la déclarer prête. La décision finale dépend aussi de l’organisation, du responsable de traitement, du contrat de service, de la juridiction, du niveau de risque et du périmètre réellement offert. Cette liste est une revue de préparation du projet, non une certification ou garantie qu’elle couvre tous les risques d’un contexte futur.

| Domaine | État constaté dans le projet | Travail exigé avant exposition réelle |
|---|---|---|
| **Périmètre et responsabilité** | Application de démonstration DataMining; l’organisme exploitant, l’offre, le support, le niveau de service et la personne responsable des données ne sont pas établis par le code. | Définir opérateur, finalités, utilisateurs, pays, service et responsabilités; valider les contrats, le registre et la notice RGPD (section 4.18). |
| **TLS / domaine** | Dernière preuve : curl strict sans `-k` réussit depuis `vbox` et `sae-server`, avec SAN correspondant et HTTP 200, après ajout du certificat public au magasin du serveur. Un avertissement de certificat dupliqué reste présent lors de la reconstruction du magasin. | Pour un usage au-delà du labo, utiliser une CA dédiée et une feuille serveur adaptée; vérifier depuis des clients propres, assurer renouvellement, redirection HTTPS, HSTS après validation, et monitoring. |
| **Secrets et configuration** | Des secrets/identifiants de démo sont déclarés dans certains fichiers de laboratoire; le rapport les signale. | Retirer les valeurs de démo du service exposé, faire une rotation, fournir config/secrets hors Git via mécanisme adapté, réduire les droits fichiers et vérifier l’absence de secret dans historique, logs, images et sauvegardes. |
| **Comptes et autorisations** | Session, CSRF et contrôles d’accès existent dans le code; toutes les routes mutatrices et toutes les configurations de déploiement ne sont pas certifiées par des preuves récentes consolidées. | Revue rôle par rôle et objet par objet; tester IDOR, CSRF, mass assignment et escalade; compte administrateur nominatif à moindre privilège; protéger console DB et SSH; définir procédure de révocation et de récupération de compte. Ajouter MFA admin si le risque et l’architecture le permettent. |
| **Gestion de session** | Cookie configuré HttpOnly/SameSite et Secure selon détection PHP; configuration de proxy TLS et durée serveur doivent être contrôlées. Le tableau client complet peut être stocké dans la session lors du login avant filtrage ultérieur. | Ne stocker qu’un identifiant/attributs minimaux, jamais le hash de mot de passe; vérifier régénération, invalidation côté serveur, expiration, `Secure` derrière reverse proxy de confiance et comportement navigateur réel. |
| **Base de données** | MariaDB/MySQL est le moteur de l’application; plusieurs relations logiques (`offre_id`, `commande_id`) ne sont pas des FK déclarées. Les 30 tests SQL ajoutés n’ont pas encore été exécutés dans cette rédaction. | DB et compte applicatif distincts, privilèges minimaux, migrations versionnées/revue, cohérence et absence d’orphelins contrôlées, test de restauration, chiffrement disque selon risque, accès admin non public; exécuter la suite SQL sur un clone/DB jetable et corriger les écarts. |
| **Paiement et facturation** | Le statut payé est simulé; il n’existe pas de paiement bancaire réel démontré. Le PDF utilise une ligne de synthèse dans le chemin commande plutôt que le détail des lignes. | Si paiement réel prévu : intégrer un prestataire avec webhooks vérifiés, idempotence, rapprochement, gestion remboursements/échecs et aucun stockage de données carte; évaluer PCI DSS si applicable. Faire valider mentions, taxes, numérotation, avoirs et pièces par responsable/comptable. Sinon, exclure explicitement le paiement réel de l’offre. |
| **Provisionnement des services** | Les services DB sont créés, mais toutes les ressources externes (hébergement, DNS public, domaines, boîtes mail) ne sont pas démontrées; un paiement simulé bloque l’usage système sauf opt-in explicite. | Décider ce qui est commercialisé; mettre en place fournisseur réel, secrets isolés, validation, idempotence, droits minimaux, quotas, surveillance, rollback/nettoyage et tests de bout en bout. Ne jamais activer l’opt-in de provisioning du labo comme substitut au paiement réel. |
| **E-mail et notifications** | Notifications en base et événements de demande existent; l’envoi SMTP/relances automatiques ne peut pas être déduit d’un événement enregistré. | Si nécessaire : transport authentifié et TLS valide, SPF/DKIM/DMARC selon domaine, délivrabilité, désabonnement lorsqu’applicable, contenu minimisé, suivi d’erreurs et tests sur destinataires contrôlés; sinon annoncer uniquement notification interne. |
| **Sauvegardes / reprise** | Code de snapshot quotidien local et rétention nominale 180 jours; chiffrement, copie distante/isolée et restauration en service ne sont pas prouvés. | Sauvegarde chiffrée et séparée selon analyse de risque, accès distinct, surveillance d’échec, politique de rétention approuvée, restauration testée des fichiers et DB, objectifs RPO/RTO validés, procédure de réapplication des effacements RGPD après restauration. |
| **Logs et données personnelles** | Journaux et rate-limit peuvent conserver des éléments techniques; politique exhaustive de rotation/purge n’est pas attestée pour tous les logs. | Inventorier contenus, IP, query strings, logs applicatifs, e-mails et fichiers; supprimer secrets/PII inutiles, définir accès/rétention, protéger les exports, documenter sous-traitants et répondre aux droits. |
| **Dépendances et chaîne d’approvisionnement** | Dépendances PHP/JS/Python et paquets OS sont définis dans différents manifests/scripts; aucun rapport de vulnérabilités complet et actuel n’est cité ici. | Verrouiller versions, vérifier licences, scanner dépendances et images, appliquer correctifs OS/PHP/Apache/DB, supprimer outils inutiles, signer/protéger les artefacts et documenter la procédure d’urgence CVE. |
| **Tests / revue sécurité** | Suites backend, API, Python/Playwright, VM et SQL sont présentes mais proviennent de portées/dates différentes; les tests SQL ne sont pas exécutés ici et aucun pentest indépendant complet n’est attesté. | Sur le commit release : lint, tests unitaires/intégration/API, tests navigateur critiques, migrations sur DB clonée, scans sécurité et revue humaine; traiter P0/P1, conserver résultats et distinguer mocks, réels et bloqués; test de charge autorisé uniquement sur environnement dédié. |
| **Infrastructure / réseau** | Les VM décrites utilisent Oracle VirtualBox pour le labo; VirtualBox et le réseau de TP ne sont pas une preuve de haute disponibilité ou d’architecture de production. | Choisir une plateforme d’exploitation adaptée, isoler environnements dev/recette/prod, firewall sortant/entrant, ports minimum, accès admin via réseau privé/VPN, supervision DNS/TLS/ports et procédure de mise à jour/retour arrière. Ne pas exposer phpMyAdmin, SSH ou RDP publiquement. |
| **Disponibilité et exploitation** | Aucune preuve d’un SLA, alerting de production, astreinte, capacité testée ou procédure d’incident complète n’est établie. | Définir SLO/RPO/RTO, monitoring et alertes sans données sensibles, inventaire, runbooks, astreinte/support, exercices de panne/restauration, capacité et politique de changement. Déployer progressivement avec possibilité de rollback si l’architecture le permet. |
| **Conformité, droits et contrats** | Le dépôt contient un inventaire RGPD préliminaire; le responsable, bases légales, sous-traitants, notice finale, durées par catégorie et parcours complet des droits restent à confirmer. | Faire valider notice, registre/AIPD selon besoin, contrats art. 28, transferts, procédures de droits/violations, conservation/archive comptable, suppression/anonymisation et protection des sauvegardes par l’organisme responsable/DPO/conseil compétent. |

**Conditions minimales de go/no-go pour une mise en ligne réelle :** (1) TLS strictement valide; (2) secrets de production hors code et comptes de démonstration supprimés; (3) décision documentée sur les fonctions réellement vendues et sur le paiement; (4) contrôle d’accès/rôles et protections réseau vérifiés; (5) migration et tests sur environnement de préproduction représentatif; (6) sauvegarde restaurée avec succès et objectifs de reprise décidés; (7) supervision, incident, rollback et support définis; (8) gouvernance et obligations de protection des données validées; (9) aucun défaut bloquant/critique sans acceptation formelle du risque. Les tests et la configuration doivent correspondre au commit effectivement déployé.

**Conclusion de l’état actuel :** les documents et fonctionnalités rendent possible une démonstration/recette en laboratoire, mais plusieurs bloqueurs de production sont encore ouverts ou non vérifiés, notamment TLS strict, paiement, provisioning réel, restauration/offsite, secrets, revue complète et gouvernance RGPD. Le projet ne doit donc pas être qualifié de prêt pour une mise en production publique à partir des seules preuves présentes dans ce rapport.

## 5. Conclusion

### 5.1 Synthèse du projet

DataMining est un prototype pédagogique de plateforme Web pour une société fictive de services d’hébergement, accompagné d’un environnement laboratoire. L’application réunit un catalogue, des comptes et sessions, un panier et un devis, des commandes, des services enregistrés, des factures PDF et des interfaces d’administration. Le backend PHP/MVC expose une API JSON et s’appuie sur MariaDB/MySQL; les interfaces utilisent des vues PHP, HTML, CSS et JavaScript.

Le projet comprend également deux VM Debian installées et utilisées sous **Oracle VirtualBox**, préparées par preseed, ainsi que des essais d’Apache, de MariaDB, des réseaux NAT/host-only et de connectivité privée Tailscale/Headscale. Les tests sont répartis entre PHP, API, Python/Playwright, SQL, scripts système et recettes manuelles. Des résultats historiques sont consignés, avec leur environnement et leurs limites.

Le résultat est un prototype démontrable, non une plateforme commerciale prête à accueillir des clients. Le paiement est simulé; l’enregistrement d’un service ne crée pas nécessairement une ressource externe; la validation TLS stricte réussit depuis `vbox` et `sae-server` après ajout du certificat au magasin local; et les tests SQL ajoutés n’ont pas encore été exécutés contre une base de recette. Le chapitre 4.19 dresse les bloqueurs de production; le bilan n’assimile donc pas « fonction présente » à « service opérationnel ».

Les points les plus solides sont le parcours applicatif de bout en bout au niveau de démonstration, la séparation des composants, le modèle relationnel documenté, la variété des tests, l’installation VirtualBox par preseed et la traçabilité des limites. La qualité finale dépendra du rejeu des scénarios sur une version stabilisée et de la clôture des points de sécurité et d’exploitation.

### 5.2 Apports pédagogiques

La SAÉ a permis de mobiliser les apprentissages suivants dans une même réalisation :

- **Analyse/conception :** passer d’un besoin à des rôles, scénarios, règles métier, tables, routes et critères de validation; relier exigences, implémentation et preuve.
- **Programmation Web :** organiser une application PHP sans framework applicatif autour d’un routeur, contrôleurs, modèles, services et vues; créer des parcours HTML/JavaScript et une API JSON.
- **Données :** modéliser des relations, contraintes et migrations, manipuler une base relationnelle, raisonner sur l’intégrité et repérer les références qui ne sont pas protégées par une clé étrangère.
- **Qualité :** choisir une couche de test adaptée, préparer des fixtures, séparer mocks et appels réels, observer les réponses HTTP et garder les échecs visibles.
- **Systèmes/réseaux :** comprendre Debian preseed, créer et configurer des VM VirtualBox, distinguer NAT/host-only/Tailscale, puis diagnostiquer Apache, DNS et TLS.
- **Sécurité/vie privée :** appliquer l’authentification, CSRF et les contrôles de propriété, puis reconnaître que ces mécanismes ne remplacent ni une gouvernance RGPD ni une revue de sécurité.
- **Communication :** documenter les décisions, les procédures, les limites, les tests, l’installation et les perspectives de façon réutilisable par une autre personne.

Pour l’oral, ces apports seront mieux démontrés par des exemples précis — expliquer un endpoint, une relation SQL, une recette preseed, un test négatif et l’analyse de curl 60 — que par l’énumération d’outils.

### 5.3 Perspectives

Pour la suite du projet, je prévois les étapes suivantes :

1. **Stabiliser ma démonstration :** je fixerai le commit candidat, inventorierai les paquets des deux VM VirtualBox, exécuterai les contrôles SQL sur une base jetable et rejouerai les parcours critiques PHP/API/Python/Playwright.
2. **Délimiter les fonctions à compléter :** je déciderai si mon projet doit prendre en charge un paiement réel, la délivrabilité e-mail, le DNS public ou le provisionnement réel. Je développerai et testerai uniquement les intégrations retenues; je garderai les autres clairement hors périmètre.
3. **Préparer l’exploitation :** je protégerai et isolerai les sauvegardes, testerai une restauration, vérifierai la rétention et la réapplication des effacements, puis préparerai le monitoring, le durcissement et mes procédures d’incident et de retour arrière.
4. **Finaliser la conformité et la qualité :** je ferai valider les bases légales, les informations, les droits, les sous-traitants et la conservation par l’organisme responsable; je compléterai ma revue de sécurité ainsi que mes tests d’accessibilité et de compatibilité.
5. **Évaluer les solutions de bureau distant :** je créerai une session identique sur les mêmes VM/hôtes et le même réseau privé (résolution, profondeur de couleur, codec, chiffrement, mouvements à l’écran et durée). Je relèverai le temps d’ouverture, la latence entrée-affichage, les FPS/qualité perceptuelle, le débit/pertes, le CPU/RAM client et serveur, la reconnexion après coupure, le partage presse-papiers/fichiers, l’authentification/autorisation, l’audit et la fermeture. Je comparerai LAN, Tailnet direct et relais si disponibles. Je garderai le port RDP hors exposition publique.
6. **Évaluer les navigateurs sur un poste de test identique :** je relèverai les versions précises et utiliserai les mêmes pages, le même nombre d’onglets et le même profil/extensions. Je mesurerai le temps du parcours client, LCP/INP/CLS, CPU/RAM et les erreurs console/réseau, avec au moins cinq répétitions en cache froid puis chaud. J’utiliserai Speedometer/JetStream uniquement si versions et scripts sont identiques, et distinguerai les mesures de performance des contrôles de compatibilité fonctionnelle et de TLS.
7. **Préparer mes campagnes de comparaison :** j’inventorierai les versions, OS, CPU/RAM, configuration, extensions, volumes et état de l’horloge. Je garderai la même image/snapshot et le même commit, définirai des workloads non destructifs (API GET/POST, requêtes DB, réseau, bureau distant, navigateur et sauvegarde) et leurs seuils attendus. Je ferai un run de chauffe et plusieurs répétitions, puis consignerai médiane/dispersion, commandes, date, code retour et résultats. Je choisirai des indicateurs adaptés à chaque couche (API p95/erreurs, DNS qps/latence, réseau iperf/RTT, bureau distant latence d’affichage, navigateur Core Web Vitals/CPU/mémoire, sauvegarde durée/volume/restauration). J’appliquerai une politique TLS, authentification et ACL identique aux candidats et consignerai aussi les échecs, timeouts et essais non exécutés.
8. **Mesurer le réseau de mon laboratoire :** je comparerai route directe, relais DERP et WireGuard/NetBird sur les mêmes machines et trajets, à sécurité équivalente. Je relèverai l’établissement et les temps de `tailscale ping`, puis `iperf3` TCP/UDP (débit, pertes, RTT, CPU); je répéterai les essais et noterai relais/région, MTU et pare-feu.

Je ne prévois pas d’ouverture en production dans le cadre de ce projet; mon objectif immédiat est de maintenir une démonstration de laboratoire sûre et reproductible, sur un environnement et un commit identifiés.

## 6. Auto-évaluation

Cette auto-évaluation porte sur les éléments observables du dépôt et les preuves disponibles, non sur un barème universitaire ou un pourcentage de contribution. Elle distingue réalisation, qualité démontrée et reste à faire.

### 6.1 Regard général sur le travail

Le projet est ambitieux par l’étendue des couches abordées : application, données, tests, VM et services d’exploitation. Le travail a permis de construire une base cohérente et de documenter des parcours concrets. En revanche, l’étendue a rendu nécessaire un cadrage strict : plusieurs fonctionnalités décrites dans l’environnement (paiement réel, services externes, mails automatiques) ne sont pas entièrement opérationnelles ou prouvées. Avec le recul, mieux isoler un périmètre MVP et une recette reproductible plus tôt aurait réduit le risque d’écart entre la cible documentaire et le niveau effectivement validé.

Le rapport est porté par **Johan Polsinelli, Groupe 3**. La SAÉ autorise un travail individuel ou en groupe; j’ai réalisé ce projet seul.

### 6.2 Détail du travail par composant

| Composant | Travail réalisé / résultat | Auto-évaluation et réserve |
|---|---|---|
| Analyse et architecture | Cadrage, acteurs, parcours, architecture et traçabilité des exigences | Structuration utile pour expliquer le système |
| Interface Web | Pages publiques, catalogue, connexion/inscription, dashboard, commande et administration | Parcours et composants présents; contrôle complet accessibilité/compatibilité et mutations UI vers DB réelle à finaliser |
| Backend PHP/API | Authentification, contrôleurs, modèles, services, routes et réponses JSON | Architecture identifiable et règles centrales implémentées; revue de production et centralisation de certaines règles restent nécessaires |
| Base de données | Schéma MariaDB/MySQL, clés, index, migrations, données de démo et contrôles SQL | Modèle suffisamment documenté; références sans FK et cohérence historique à surveiller; suite SQL nouvellement ajoutée non exécutée ici |
| Facturation | Création facture, génération PDF TCPDF/fallback, routes de consultation et événements de demande de livraison | Génération du document décrite; détail par offre est actuellement une ligne de synthèse dans le flux commande; événement de livraison ne signifie pas email SMTP envoyé |
| Tests | PHP, contrat/sécurité API, suites Python/Playwright, scripts provisioning, SQL et plans manuels | Couverture variée; exécutions d’âges/environnements différents, mocks et cas non exécutés doivent rester clairement séparés |
| Infrastructure | Deux VM Debian par preseed, **Oracle VirtualBox**, Apache, MariaDB, réseau privé et preuves de diagnostic | Procédure et résultats de labo expliqués; aucune utilisation de QEMU revendiquée; TLS strict, résilience et exploitation de production restent à améliorer |
| Données personnelles | Inventaire RGPD, analyse de rétention, droits et sauvegardes | Bonne identification des lacunes; ni responsable réel, ni base légale finale, ni conformité juridique ne sont déterminés par le code seul |
| Documentation et livrables | Rapport, annexes, matrices, instructions et licences MIT/CC BY (périmètres et titulaires à vérifier) | Reprise facilitée; les attributions tierces et accords de co-auteurs doivent être confirmés avant redistribution |

### 6.3 Évaluation de la qualité

| Critère | Appréciation | Éléments observés / justification |
|---|---|---|
| Cohérence fonctionnelle | **Bonne pour une démonstration, partielle pour un service complet** | Un parcours catalogue → panier → commande → facture existe; paiement et provisioning externe ne sont pas réels ou pas entièrement prouvés |
| Organisation et lisibilité | **Satisfaisante, perfectible** | Séparation MVC et documents détaillés; quelques responsabilités et règles peuvent encore être centralisées et l’historique du dépôt contient plusieurs états |
| Modèle de données | **Compréhensible, intégrité à renforcer** | Tables et relations expliquées; certaines relations d’offres/commandes restent sans FK et les tests SQL ne sont pas encore rejoués |
| Sécurité applicative | **Contrôles présents, validation globale inachevée** | Auth, sessions, CSRF, requêtes préparées et contrôles de propriétaire existent; il reste revue et tests ciblés, ainsi que TLS strict et gestion des secrets |
| Tests et reproductibilité | **Variés, reproductibilité finale insuffisamment établie** | Plusieurs couches et plans; résultats non homogènes par version, base et environnement; aucun taux global de couverture ne peut être avancé |
| Documentation | **Point fort** | Inventaire de routes, installation preseed, tables, tests, factures, RGPD, annexes et limites rendent la reprise plus claire |
| Exploitation | **Laboratoire seulement** | Deux VMs VirtualBox et certains services testés; sauvegarde hors site, restauration complète, monitoring, SLA et haute disponibilité non démontrés |
| Conformité/vie privée | **À valider** | L’analyse identifie les traitements et les écarts; aucune conformité RGPD ne peut être déclarée à partir de cette documentation seule |

Cette appréciation est qualitative et attachée aux preuves citées. Elle n’équivaut ni à une note de jury, ni à un audit indépendant, ni à un résultat de suite sur le commit final.

### 6.4 Points d’amélioration identifiés

Les priorités personnelles et techniques ressortant du travail sont :

1. **Réduire le scope plus tôt :** séparer dès le cadrage MVP, démonstration et ambitions de production; reporter les intégrations externes tant que le flux principal et la preuve ne sont pas stabilisés.
2. **Rendre les résultats reproductibles :** associer tout test à un commit, un environnement, un schéma isolé, une commande, un code retour et une preuve; rejouer une campagne unique avant livraison.
3. **Renforcer la sécurité avant les fonctionnalités secondaires :** résoudre TLS strict, retirer les secrets de démo, minimiser les données de session, réviser les permissions, les rôles et les configurations réseau.
4. **Améliorer le modèle métier :** assurer l’intégrité des références d’offres, clarifier la politique de suppression/archivage client, sécuriser la séquence de numérotation des factures, aligner arrondis et période de renouvellement.
5. **Produire des documents comptables plus fidèles :** transmettre les vraies lignes de commande au PDF, tester la branche TCPDF et le fallback, contrôler les mentions et faire valider la facture par la personne compétente.
6. **Finir le cycle qualité DB :** lancer la suite SQL sur une base temporaire MySQL/MariaDB, traiter chaque anomalie plutôt que la masquer, puis connecter les tests aux migrations du commit de livraison.
7. **Durcir les sauvegardes :** protéger les archives, étudier une copie isolée/hors site, vérifier les erreurs de cron et démontrer une restauration; décider comment appliquer une demande d’effacement après restore.
8. **Clarifier les responsabilités d’équipe :** confirmer les personnes réellement présentes et les contributions partagées; ne pas produire de chiffres de temps ou de pourcentage non justifiés.
9. **Faire une revue complète du livrable :** vérifier les liens, dates, licences des composants et images, confidentialité des captures, cohérence du sommaire et correspondance du PDF avec le Markdown.

La principale leçon d’amélioration est de considérer la preuve de fonctionnement et la sécurité comme des livrables au même titre que le code. Un composant ne devrait être déclaré « terminé » qu’après une recette reproductible et une documentation de ses limites.

## Références et documents internes

1. `cahier-des-charges/Cahier_des_charges_SAE_S3.01_DataMining.md` — cahier des charges du projet.
2. `cahier-des-charges/docs/ARCHITECTURE.md`, `STACK.md`, `BASE_DE_DONNEES.md` — architecture cible, pile et données.
3. `projet/AUDIT_COMPLET_CONFORMITE_CAHIER_DES_CHARGES.md` et `projet/AUDIT_ARCHITECTURE_PHP.md` — audits du code et de la conformité.
4. `projet/tests-manuels/MATRICE_EXECUTION.csv`, `MATRICE_TRACABILITE_CAHIER_DES_CHARGES.csv`, `MATRICE_COUVERTURE_RAPPORT.md` — résultats et traçabilité, avec réserves de source.
5. `projet/tests-manuels/PREUVES_TERMINAL.md` — captures et procédures réseau/HTTP/TLS/Apache.
6. `cahier-des-charges/docs/RAPPORT_CONNEXION_VM_HEADSCALE.md` — historique de connectivité VM et Headscale.
7. `cahier-des-charges/docs/RAPPORT_VALIDATION_TLS_TAILSCALE.md` — essais TLS historiques et écarts avec le dernier test.
8. `projet/tests-manuels/HISTORIQUE_PROBLEMES_GIT.md` — rapprochement des correctifs et problèmes historiques.
9. `projet/tests-manuels/RAPPORT_INCIDENTS_THUNDERBIRD_SMTP.md`, `NOTE_CERTIFICAT_TLS_THUNDERBIRD.md` — incidents de messagerie.
10. `projet/tests-manuels/PLAN_RECETTE_PROVISIONNEMENT_REEL.md`, tests d'acceptation sous `tests/provisioning/` — périmètre provisioning et garde-fous.
11. `cahier-des-charges/docs/benchmarks/BENCHMARKS.md` — repères comparatifs documentaires PHP, Apache/Nginx, bases, DNS, mail, sauvegarde, VirtualBox et outils.
12. `cahier-des-charges/docs/benchmarks/BENCHMARK_BACKEND_PHP.md`, `BENCHMARK_MVC.md`, `CHOIX_BACKEND_PHP.md` — comparatifs décisionnels PHP/MVC et leurs limites.
13. `cahier-des-charges/docs/benchmarks/BENCHMARK_OUTILS_DEVELOPPEMENT.md` — Brave, éditeurs et Tailscale; protocole sans mesures comparatives exécutées.
14. `cahier-des-charges/docs/benchmarks/HARDWARE_BENCHMARK_SERVEUR_API.md`, `OPTIMISATION_INFRASTRUCTURE.md` — profil hôte, protocoles réseau/serveur et hypothèses d'exploitation.
15. `projet/GUACAMOLE_BUREAU_DISTANT.md` — recette distincte de bureau distant et périmètre d'accès aux VM.
16. Yatà Création, « Comment faire une direction artistique en 7 étapes », https://yatacreation.com/1661-comment-faire-direction-artistique-guide-complet — guide professionnel consulté pour structurer le lien entre brief, objectifs, cible, références et déclinaison; source de méthode, pas norme académique.
17. Dov Design, « Direction Artistique Projet », https://www.dovdesign.com/direction-artistique-projet/ — ressource professionnelle consultée pour les étapes de recherche, formalisation, UI kit et retours; non utilisée comme preuve d'implémentation ni comme source normative.
18. Lueur Externe, « Direction artistique : piloter la création visuelle d'une campagne », https://blog.lueurexterne.com/fr/blog/direction-artistique-piloter-la-creation-visuelle-d-une-campagne/ — ressource de synthèse consultée pour le brief, les choix visuels et le contrôle d'accessibilité; recommandations à vérifier au regard des normes applicables.
19. `projet/SECURITE_CYBERSECURITE.md` et `projet/AUDIT_COMPLET_CONFORMITE_CAHIER_DES_CHARGES.md` — contrôles, résultats rapportés, faiblesses relevées et limites de la revue de cybersécurité.
20. IEDES, Université Paris 1 Panthéon-Sorbonne, « Conseils et consignes pour la rédaction du rapport de stage », https://iedes.pantheonsorbonne.fr/sites/default/files/2021-05/consignes_rapport_de_stage.pdf — consignes consultées pour structurer le bilan autour des attendus, réalisations, écarts, apprentissages et perspectives; adaptées ici à un rapport de projet SAÉ (et non à un stage).

## Annexe A — structure du projet

Cette arborescence résume les dossiers utiles à la compréhension du dépôt au moment de la rédaction. Elle est volontairement sélective : les caches, dépendances installées, artefacts temporaires, fichiers secrets et sorties de build ne sont pas détaillés.

```text
S303/
├── cahier-des-charges/
│   ├── Cahier_des_charges_SAE_S3.01_DataMining.md  # source présente dans le dépôt
│   ├── docs/                                        # architecture, données, tests, benchmarks
│   ├── scripts/                                     # preseeds et outillage d’installation VM
│   └── client/                                      # documents/outils poste client
├── projet/
│   ├── RAPPORT_SAE_S303.md / .pdf                  # rapport et génération PDF
│   ├── back/
│   │   ├── app/Controllers, Core, Models, Services, Views
│   │   ├── config/database.sql, migrations/
│   │   ├── public/index.php                         # front controller et routes
│   │   └── tests/                                   # tests PHP et SQL
│   ├── front/                                       # ressources et pages frontend
│   └── tests-manuels/                               # recettes, matrices, preuves, diagrammes
├── sae_cli/                                         # interface CLI de l’outillage
├── sae_vm/                                          # orchestration VirtualBox/QEMU disponible
├── sae_provision/                                   # modules de préparation et vérification système
├── tests/
│   ├── browser/                                     # suites Python/Playwright
│   ├── provisioning/                                # tests provisioning
│   ├── cli/                                         # tests CLI
│   └── vm/                                          # tests/outils VM
├── test_all.sh                                      # lint/tests PHP et API agrégés
├── pyproject.toml                                   # outils Python et option Playwright
├── package.json                                     # formatage frontend
└── composer.json                                    # outils de style PHP
```

## Annexe B — technologies utilisées

| Couche | Technologie | Usage réel dans le projet | Limite / précision |
|---|---|---|---|
| Système des VM | Debian 12 (Bookworm) | OS invité des VM serveur et cliente | Versions exactes des paquets à relever avec `dpkg-query` sur chaque machine |
| Hyperviseur utilisé | **Oracle VirtualBox** | Création et exécution des deux VM présentées | Le backend QEMU existe dans le dépôt mais n’a pas été utilisé pour les VM décrites |
| Installation OS | Debian preseed, ISO netinst, `xorriso` | Réponses automatisées, création d’ISO préseedée par rôle | Procédure versionnée; le mode dry-run ne réinstalle pas l’OS |
| Serveur Web | Apache 2.4 | Pages, API et VirtualHosts du laboratoire | Résultats attachés à la VM et à sa configuration |
| Backend | PHP 8+ sans framework applicatif, MVC maison | Contrôleurs, modèles, services, vues, routes REST/JSON | PHP CLI et extensions nécessaires selon tests et configuration |
| Accès SQL | PDO avec pilote MySQL | Accès applicatif préparé à MariaDB/MySQL | Le code observé ne démontre pas une compatibilité PostgreSQL |
| Base de données | MariaDB/MySQL, InnoDB | Comptes, catalogue, commandes, services, factures et données auxiliaires | Schéma source `projet/back/config/database.sql`; migrations à appliquer suivant l’état de la base |
| Frontend | HTML, CSS, JavaScript natifs | Pages et interactions de l’application | Pas de framework frontend central requis pour le parcours étudié |
| Outils navigateur | Python et Playwright | Scénarios browser, tests fonctionnels et non fonctionnels | Test UI mocké ≠ test API/DB; version navigateur à consigner |
| Tests backend | PHP maison, `unittest` Python | Logique, API, provisioning et infrastructure | Toutes les suites ne sont pas rejouées sur le même commit |
| Outils projet | Git, Composer, npm/Prettier, Ruff optionnel | Versionnement, style PHP/JS et contrôles Python | Outils de développement, pas dépendances de production automatique |
| Réseau privé | Tailscale avec Headscale dans les essais | Connectivité de laboratoire | Ne constitue pas un DNS public ni une exposition générale Internet |
| Services complémentaires | Bind9, Postfix, Dovecot, Guacamole dans les recettes associées | Essais DNS/mail/accès distant selon le périmètre | Leur présence dans scripts/documents ne vaut pas preuve de disponibilité permanente |

Les versions minimales ou plages déclarées dans les manifestes (par exemple Python `>=3.10`, Playwright `>=1.50,<2`) sont des contraintes d’outillage. Elles ne remplacent pas un inventaire des versions réellement installées sur les VM le jour de la recette.

## Annexe C — commandes utiles

Les commandes ci-dessous sont des procédures de référence. Vérifier le dossier courant, les options et le nom de la base avant toute commande susceptible d’écrire. Ne pas utiliser de secret de production dans le terminal ou les exemples du rapport.

### VM et preseed — VirtualBox utilisé

```bash
# Vérifier les prérequis VirtualBox sans installation ni modification
python3 -m sae_vm.cli doctor --backend virtualbox

# Afficher le plan uniquement : n’installe pas et ne démarre aucune VM
python3 -m sae_vm.cli install --backend virtualbox --role server --role client --dry-run

# Installation réelle des deux rôles; lancer depuis l’hôte après vérification des prérequis
python3 -m sae_vm.cli install --backend virtualbox --role server --role client

# Configuration post-installation depuis l’hôte
./cahier-des-charges/scripts/config-vm.sh client
./cahier-des-charges/scripts/config-vm.sh server
```

L’installation réelle télécharge/prépare l’ISO, crée ou démarre les VM, et peut partitionner le disque virtuel neuf. Elle ne doit être lancée qu’en comprenant les effets et en sauvegardant les VM existantes. La commande `config-vm.sh server` vérifie le marqueur du serveur plutôt que de réinstaller son système.

### Application, PHP et API

```bash
# Vérifier la syntaxe PHP d'un fichier
php -l projet/back/public/index.php

# Lancer les tests unitaires/intégration PHP
php projet/back/tests/run.php

# Lancer la suite contrats/sécurité API (prérequis dans README)
php projet/back/tests/run-api.php

# Lancer les étapes agrégées; option --init-db réservée à une DB jetable
./test_all.sh
```

### Contrôle SQL et données de démonstration

```bash
# 36 contrôles de cohérence SQL en lecture seule; DB de recette vérifiée
DB_HOST=127.0.0.1 DB_USER=utilisateur DB_PASS='secret-de-test' \
  projet/back/tests/sql/run.sh

# Afficher un résumé synthétique de fixtures, sans écriture par défaut
php projet/back/tests/generate_admin_demo_data.php

# Générer du SQL pour inspection; ne pas l'appliquer sur une base partagée
php projet/back/tests/generate_admin_demo_data.php --sql
```

Ne pas lancer `--apply`, `--init-db` ou un runner mutateur sur une base de production/partagée. Le jeu de démonstration est synthétique.

### Python, Playwright et provisioning

```bash
# Tests provisioning Python
python3 -m unittest discover -s tests/provisioning -p 'test_*.py' -v

# Environnement Playwright (Python)
python3 -m venv .venv-playwright
source .venv-playwright/bin/activate
python -m pip install -e '.[browser-test]'
python -m playwright install chromium

# Exemple d’un test ciblé puis d’une suite browser non fonctionnelle
python tests/browser/test_auth01.py
SAE_BASE_URL=http://127.0.0.1:8080/ \
  python tests/browser/run_nf_suite.py --tests NF-01 NF-02

# Voir les options et préconditions des runners avant d’exécuter
python tests/browser/run_cart_suite.py --help
python tests/browser/run_auth_suite.py --help
```

Les runners de panier/commande peuvent créer des données; respecter leurs options d’isolation de base et prérequis admin. `NF-09` génère une charge contrôlée et exige son opt-in explicite; ne pas l’envoyer sur un serveur sans autorisation.

### Documentation et génération

```bash
# Générer le PDF du rapport (ReportLab requis dans Python)
python3 projet/generer_rapport_pdf.py

# Comptage cloc depuis la racine (cloc installé)
cloc .
# Distribution npm de cloc utilisée si cloc système est absent
npx --yes cloc@2.12.0-cloc .
```

## Annexe D — liens et références de reprise

Liens internes (chemins relatifs à la racine du dépôt) :

- [Rapport principal — Markdown](RAPPORT_SAE_S303.md) et [version PDF](RAPPORT_SAE_S303.pdf).
- Licences de réutilisation : [`LICENSE` — MIT pour le code original autorisé](../LICENSE) et [`LICENSE-DOCUMENTATION` — CC BY 4.0 pour le rapport/documentation originaux autorisés](../LICENSE-DOCUMENTATION).
- [Schéma SQL principal](back/config/database.sql), [contrôles SQL](back/tests/sql/test_conformite.sql) et [lanceur SQL](back/tests/sql/run.sh).
- [Routes et front controller](back/public/index.php), [tests PHP](back/tests/) et [tests navigateur](../tests/browser/).
- [Guide du preseed serveur](../cahier-des-charges/docs/PRESEED_SERVER.md), [preseed serveur](../cahier-des-charges/scripts/preseed-server.cfg), [preseed client](../cahier-des-charges/scripts/preseed.cfg), [automatisation VM](../sae_vm/).
- [Plan de tests manuels](tests-manuels/PLAN_TESTS_MANUELS.md), [matrice d’exécution](tests-manuels/MATRICE_EXECUTION.csv), [matrice de traçabilité](tests-manuels/MATRICE_TRACABILITE_CAHIER_DES_CHARGES.csv).
- Compléments documentaires : annexe F (preuves terminal), annexe G (index des documents), annexe H (volume par langage).

De nombreux liens et références sont déjà consignés dans les documents spécialisés du dépôt; ils ne sont pas tous recopiés dans cette annexe. Cela concerne notamment les sources de benchmarks, qui restent citées dans leurs rapports et fiches comparatives, ainsi que les références techniques associées aux sujets concernés. Pour éviter les doublons, cette annexe fournit surtout des liens de reprise vers les documents internes. La bibliographie et les sources Web consultées pour le rapport sont listées dans la section « Références et documents internes » qui précède les annexes; les recommandations externes y sont séparées des résultats réellement observés dans DataMining.

## Annexe E — dictionnaire complet de la base de données

Cette annexe explique les **13 tables** du schéma principal `projet/back/config/database.sql`, leurs champs et leurs liens. Le schéma utilise le moteur InnoDB et l’encodage `utf8mb4`; les migrations complémentaires sont indiquées en fin. Les valeurs d’ENUM, les contraintes et les cascades présentées sont celles du DDL observé, pas une garantie que toutes les bases de VM ont déjà appliqué le même état.

### E.1 `clients` — comptes clients

**Rôle :** identité de connexion et informations de contact. `id` est la clé primaire entière auto-incrémentée; `nom` (120), `email` (160, `UNIQUE`) et `mot_de_passe` (255) sont requis. Le mot de passe stocke un hash généré côté PHP, jamais le mot clair. `telephone` (30) et `adresse` sont facultatifs; `est_actif` est un booléen `TINYINT(1)` par défaut à 1; `created_at` est renseigné automatiquement. Relations FK : référencée par commandes, services, domaines, factures et notifications client; la suppression du client cascade dans ces tables selon le DDL. Cette cascade peut effacer des données métier et exige une politique d’archivage en production.

### E.2 `offres` — catalogue

**Rôle :** définir les produits hébergement proposés. `id` texte de 30 caractères est la PK; `type` est l’un de `espace`, `serveur`, `base`, `domaine`, `mail`; `nom` (60), `prix_ht` décimal(10,2) et `periode` (`mensuel`/`annuel`) décrivent l’offre. `description` est facultative. Quotas : `espace_mo`, `courriels`, `bases` (entiers, défaut 0); spécifications serveur facultatives : `cpus`, `ram_go`, `stockage_go`. `featured` et `actif` sont booléens défaut 0/1. Le schéma n’a pas de FK depuis les lignes de commande ni les services vers `offres`; les tests vérifient donc les orphelins par jointure.

### E.3 `commandes` — en-tête de commande

**Rôle :** conserver le client, la référence, les totaux et le cycle de commande. `id` PK auto-incrémentée; `client_id` FK vers `clients.id` avec `ON DELETE CASCADE`; `total_ht` et `total_ttc` DECIMAL(10,2); `statut` ENUM `en_attente`, `payee`, `provisionnee`, `annulee`; `reference` (40) unique; `created_at` auto. Le code démo peut placer la commande dans un état payé sans passerelle bancaire : le statut de base ne prouve donc pas un encaissement.

### E.4 `commande_lignes` — détails et prix figés

**Rôle :** une ligne par offre/quantité commandée. `id` PK; `commande_id` FK vers `commandes.id`, suppression en cascade; `offre_id` identifie logiquement `offres.id` mais n’a pas de FK SQL; `qte` entière défaut 1; `prix_ht` DECIMAL(10,2) correspond au prix stocké au moment de la commande; `options` contient du texte JSON facultatif. Le total de ligne est calculé applicativement à partir de quantité et prix unitaire. Garder un prix historique évite de réinterpréter une ancienne commande avec le nouveau prix catalogue.

### E.5 `services` — services du client

**Rôle :** représenter une ressource issue d’une commande ou créée administrativement. `id` PK; `client_id` FK vers client avec cascade; `offre_id` référence logiquement une offre sans FK; `nom` (120); `ressource` JSON nullable décrit quotas/options ou éléments de provisioning; `statut` ENUM `actif`, `suspendu`, `en_attente`; `renouvellement` date nullable; `created_at` auto. Une ligne en base ne prouve pas que la ressource système distante existe réellement.

### E.6 `domaines` — noms de domaine liés aux clients

**Rôle :** stocker un nom choisi et son état applicatif. `id` PK; `client_id` FK avec cascade; `nom` (160) et `extension` (10) sont uniques ensemble par `uq_domaine`; `statut` ENUM `disponible`, `enregistre`, `expire`; `renouvellement` et `created_at`. Cette unicité ne vérifie pas la disponibilité auprès d’un registre public et ne constitue pas un enregistrement DNS/registrar.

### E.7 `factures` — pièces de facturation

**Rôle :** numéro, titulaire, montants, état et dates. `id` PK; `commande_id` entier nullable sans FK déclarée; `client_id` FK vers clients avec cascade; `numero` (40) unique; `montant_ht`, `montant_ttc` DECIMAL(10,2); `type` ENUM `mensuelle`, `ponctuelle`, `annuelle`; `statut` ENUM `payee`, `impayee`, `en_attente`; `date_emission`, `echeance`; `rappel_count` entier défaut 0; `pdf_path` facultatif; `created_at` automatique. Une facture au statut payé dans la démo n’est pas une preuve d’opération bancaire.

### E.8 `facture_lignes` — détail facturé par service et par période

**Rôle :** détailler le contenu d’une facture. `id` PK; `facture_id` FK vers `factures.id` avec `ON DELETE CASCADE`; `offre_id` (30) identifie logiquement `offres.id` sans FK; `description` (240) est le libellé imprimé, périodicité comprise; `qte` entière défaut 1; `prix_unitaire_ht` et `total_ht` DECIMAL(10,2); `periode` ENUM `mensuel`/`annuel`; `duree_mois` entier défaut 1 (12 pour une réservation annuelle); `options` texte JSON facultatif; `created_at` automatique. Cette table distingue explicitement la réservation annuelle d’un nom de domaine du mois d’hébergement facturé avec elle. Les factures créées avant le 26/12/2026 n’ont pas de lignes : le PDF les régénère à partir de `commande_lignes`, ou d’une ligne de synthèse si la commande a disparu.

### E.9 `avoirs` — notes de crédit

**Rôle :** enregistrer un avoir associé à une facture. `id` PK; `facture_id` FK vers `factures.id` avec cascade; `numero` (40) unique; `montant_ht`, `montant_ttc` DECIMAL(10,2); `motif` obligatoire (500); `created_at` auto. L’existence de cette table ne garantit pas à elle seule le contrôle transactionnel du cumul de plusieurs avoirs; ce contrôle est un test métier requis.

### E.10 `client_notifications` — notifications internes

**Rôle :** messages affichés dans l’espace client. `id` BIGINT PK; `client_id` FK avec cascade; `title` (160), `message` (2 000), `created_at`, `read_at` nullable. Index non uniques accélèrent la recherche par client/date et client/état lu. Ce mécanisme stocke des notifications dans l’application; il n’envoie pas par lui-même un courriel.

### E.11 `admin_audit_log` — journal d’audit administratif

**Rôle :** tracer des actions de gestion. `id` BIGINT PK; `actor` (120), `action` (80), `entity` (80) requis; `entity_id` (120) facultatif; `details` JSON nullable; `created_at` automatique. Index sur date et entité/id. Aucun FK n’est posé vers les tables suivies afin de ne pas faire dépendre la conservation du journal de la durée de vie de l’objet cible. Éviter d’y stocker mots de passe, cookies ou secrets.

### E.12 `admin_campaign_controls` — contrôles de campagne

**Rôle :** enregistrer l’identifiant d’une campagne bloquée et le motif. `id` BIGINT PK; `campaign_id` (120) unique; `reason` (1 000); `status` ENUM limité à `blocked`, défaut `blocked`; `created_at`, `updated_at` avec mise à jour automatique. Cette table représente un contrôle d’état; elle ne fournit ni transport de mailing ni gestion d’une campagne d’e-mailing opérationnelle.

### E.13 `pages_recherche` — index de recherche du site

**Rôle :** alimenter la recherche globale de pages. `id` PK; `label` (120) unique; `keywords` texte nullable; `href` (255); `actif` booléen défaut 1. Ce sont des éléments de navigation indexés, non des offres commerciales ni un moteur de recherche externe.

### E.14 Relations, migrations et limites du DDL

Les relations principales sont `clients → commandes/services/domaines/factures/client_notifications`, `commandes → commande_lignes`, `factures → facture_lignes` et `factures → avoirs`. Elles sont protégées par les FK déclarées, avec les cascades décrites ci-dessus. Les relations `commande_lignes.offre_id → offres.id`, `services.offre_id → offres.id` et `factures.commande_id → commandes.id` sont seulement conventionnelles dans le schéma examiné; les données orphelines doivent être détectées par requêtes de contrôle. Les tables `admin_audit_log`, `admin_campaign_controls` et `pages_recherche` sont auxiliaires, sans lien FK métier.

Le schéma initial ne contient pas nécessairement les tables ajoutées après coup. Migrations relatives notamment à l’administration/audit, aux notifications client et aux avoirs sont sous `projet/back/migrations/` et `projet/back/config/migrations/`. Avant recette, vérifier l’ordre et le statut de chaque migration au lieu de supposer que `database.sql` seul représente l’état de toute base existante.

## Annexe F — preuves terminal détaillées

Les figures suivantes sont les sorties de commandes fournies pour `sae-server`. Les fichiers d'origine sont déposés individuellement dans `projet/tests-manuels/preuves-terminal/2026-12-24_server/`.

![Interfaces réseau du serveur](tests-manuels/preuves-terminal/2026-12-24_server/ip-a-01.png)

*Figure A1 — Interfaces réseau complètes.*

![Routes du serveur](tests-manuels/preuves-terminal/2026-12-24_server/routes-01.png)

*Figure A2 — Routes.*

![Connectivité client](tests-manuels/preuves-terminal/2026-12-24_server/ping-peer-01.png)

*Figure A3 — Ping vers le pair Tailscale.*

![Tests automatisés, première partie](tests-manuels/preuves-terminal/2026-12-24_server/tests-01.png)

*Figure A4 — Sortie de tests, première page.*

![Tests automatisés, seconde partie](tests-manuels/preuves-terminal/2026-12-24_server/tests-02.png)

*Figure A5 — Conclusion de la suite : 47 tests réussis.*

![Validation Apache](tests-manuels/preuves-terminal/2026-12-24_server/apache-configtest-01.png)

*Figure A6 — `apache2ctl configtest`.*

![VirtualHosts actifs](tests-manuels/preuves-terminal/2026-12-24_server/apache-vhosts-01.png)

*Figure A7 — `apachectl -S`.*

![HTTP accueil](tests-manuels/preuves-terminal/2026-12-24_server/http-home-01.png)

*Figure A8 — Requête HTTP accueil.*

![HTTP API](tests-manuels/preuves-terminal/2026-12-24_server/http-api-01.png)

*Figure A9 — Requête HTTP API.*

![HTTPS strict](tests-manuels/preuves-terminal/2026-12-24_server/https-strict-01.png)

*Figure A10 — Échec strict curl 60.*

![HTTPS diagnostic](tests-manuels/preuves-terminal/2026-12-24_server/https-diagnostic-01.png)

*Figure A11 — HTTPS diagnostic avec contournement de confiance.*

![Inspection certificat](tests-manuels/preuves-terminal/2026-12-24_server/tls-certificate-01.png)

*Figure A12 — Certificat présenté et SAN.*


### F.1 Transcriptions de l'étude de cas PROV-50

Sorties conservées telles quelles pour la section 4.15.5 (les ellipses signalent une coupure, jamais une réécriture).

Diagnostic de montage et de fichiers de quota, en lecture seule :

```text
/dev/sda1 ext4 rw,relatime,quota,usrquota,grpquota,errors=remount-ro
quotaon -p -u / : « is on » (code de sortie 1)
/aquota.user : 7168 octets, root:root 0600, format v2
/quota.user  : absent
repquota -u / : aucune entrée pour saec9096s7022b
```

Épreuve de contrainte (`sudo python3 projet/tests-manuels/sonde-quotactl.py --compte saec9096s7022b --eprouver`) :

```text
limite posée à 51200 Kio : rc=0 errno=aucune erreur
écriture de 60 Mio comme saec9096s7022b (uid 996) dans /tmp/sae-quota-996.…
dd : code=1 taille_écrite=52428800 octets
dd : sda1: write failed, user block limit reached.
VERDICT : le quota CONTRAINT réellement le compte (arrêt à 52428800 octets, limite 51200 Kio)
```

Mesure de l'unité par écriture réelle (`--unites`, version d'alors) — la valeur posée est ignorée, ce qui est précisément le résultat exploité ensuite :

```text
hypothèse « blocs de 1 Kio » : Q_SETQUOTA valeur brute 2048 (2 Mio) : rc=0 errno=aucune erreur
  relu : souple=51200 stricte=51200 occupé=0 octets
écriture de 4 Mio comme saec9096s7022b (uid 996)…
  dd : 4194304 octets écrits
VERDICT : unité des limites = aucune contrainte
```

Mort de l'hypothèse « `quotactl` écrit » (le compte relu reste à sa valeur antérieure, la limite en place étant de 50 Mio, une écriture de 4 Mio ne pouvait pas être arrêtée) :

```text
(False, "quotactl : relu ['50', '50'] au lieu de 51200 Kio (uid 996, /dev/sda1)")
```

Chaîne finale, après correction (`setquota` écrit, `quotactl` relit) :

```text
limite actuelle          : ['51200', '51200']
après remise à zéro      : None
après setquota 51200 Kio : ['51200', '51200']
confirmation             : (True, "quotactl : 51200 / 51200 relus par le noyau pour l'uid 996
                                  (limite demandée 51200 blocs de 1 Kio)")
```


### F.2 Transcriptions de l'étude de cas PROV-62 (suspension)

Sorties conservées telles quelles pour la section 4.15.6 (les ellipses signalent une coupure, jamais une réécriture).

Premier run réel après implémentation du vhost de refus — la preuve refuse la suspension :

```text
REFUSED/FAILED SAFELY: helper rejected/failed a live canary (exit 1); stderr: The vhost of
canari17-1626-host.dataminer.sae.fr answered 404 instead of 403: the suspension could not be proven.;
stdout withheld (credentials)
```

Après correction, le helper installé n'étant pas encore à jour, la suite sûre refuse de provisionner quoi que ce soit :

```text
1 contrôle(s) en échec :
  - helper installé obsolète : sudo python3 -m sae_provision.setup_server.cli --install-customer-provisioner-only

Aucune ressource n'a été créée. Corrige les points ci-dessus puis relance ce script.
```

Canari repassé après réinstallation du helper (identifiants `9096/7022`, label `canari18-1635`, commit `67f95ed`) — quinze `PASS`, dont les deux lignes de la suspension :

```text
PASS: live hosting canary (account, quota applied, vhost, DNS, HTTP→HTTPS and HTTPS verified)
PASS: live tenant SFTP login (chrooted /public listed with the initial password)
PASS: live hosting suspension (HTTPS refused in 403 with a reason, SFTP access closed)
PASS: live hosting reactivation (site and SFTP access restored)
PASS: live client backup space (reserved outside the web root, dedicated read-only account, quota applied, six-month retention)
PASS: live client backup read (SFTP as the backup account lists the dated snapshot)
PASS: live mailbox quota refuses the overflow (1 MiB accepted, 60 MiB cut short)
LIVE CANARIES COMPLETED. Resources remain on the disposable VM; revert its snapshot to clean up.
```

Les deux tests PHP fautifs, avant correction (sortie de `./test_all.sh` sur `sae-server`) :

```text
[provisioning] helper failed (exit 1): System provisioning is disabled in the root-owned config.
PHP Warning:  Undefined variable $status in /home/sae/S303/projet/back/tests/ServiceStateTest.php on line 48
▶ ProvisioningGatewayTest
[❌ FAILURES] 7/8 tests passés
  - ProvisioningGatewayTest — FAIL: suspension rejection reason; received: Le provisionnement local a échoué;
    les ressources restent en attente. (cherché: bloquée tant que le paiement est simulé)
```

La même suite après correction (les deux défauts étaient dans les tests, pas dans le code applicatif) :

```text
▶ ProvisioningGatewayTest
[✅ SUCCESS] 8/8 tests passés
▶ ServiceStateTest
[✅ SUCCESS] 6/6 tests passés
Passés : 394 | Échoués : 0 | Total : 394
Étapes exécutées : 5
Étapes en échec : 0
```

### F.3 Transcriptions de l'étude de cas sauvegarde / restauration

Sorties conservées telles quelles pour la section 4.15.7.

Tests d'acceptation de la sauvegarde et du script de restauration, exécutés dans l'environnement de rédaction le 26/12/2026 (`python3 -m unittest … -v`) — ils établissent le contrat du script, pas son exécution :

```text
test_real_snapshot_restore_script_is_isolated_and_cleans_up (...) ... ok
test_backup_is_scheduled_daily_and_retains_180_days (...) ... ok
test_dump_failure_does_not_publish_a_new_latest_snapshot (...) ... ok
test_production_database_default_is_explicit (...) ... ok
test_rsync_uses_archive_mode_and_confines_delete_to_snapshot (...) ... ok
test_snapshot_copies_source_dumps_database_updates_latest_and_prunes_old_data (...) ...
[sae-server] Sauvegarde créée : /tmp/sae-backup-acceptance-klggh8j_/backups/2026-12-23
ok

Ran 6 tests in 0.006s

OK
```

Rétention éprouvée sur instantanés synthétiques : `os.utime` pose un `mtime` de `RETENTION_DAYS + 1` et `RETENTION_DAYS - 1` jours, `run_backup()` est rejoué sur un répertoire temporaire, et le script affirme `PASS : rétention testée en espace temporaire (snapshot 181 jours purgé, 179 jours conservé).` Aucun chemin sous `/var/backups/sae` n'est touché par cette simulation.

Ce que le canari de l'hôte a réellement établi sur la sauvegarde (26/12/2026, identifiants `9096/7022`, label `canari18-1635`, commit `67f95ed`) — la copie, pas la restitution :

```text
PASS: live client backup space (reserved outside the web root, dedicated read-only account, quota applied, six-month retention)
PASS: live per-client backup (rsync saec9096s7022 → /var/backups/sae/clients/saec9096s7022/2026-12-26, read-only 0555/0440)
PASS: live client backup read (SFTP as the backup account lists the dated snapshot)
```

État déclaré de la restauration, dans le suivi de campagne du 11/12/2026 :

```text
| BACKUP-03 — restauration | Non exécuté | Aucun dump ni fichier n'a été restauré dans une cible jetable. |
```

Commande à lancer sur la VM de recette, et sortie **attendue** — non mesurée à la date de cette édition, donc à ne pas compter comme preuve :

```text
sudo bash tests/provisioning/restore_backup_snapshot.sh /var/backups/sae/latest mariadb:10.11.19

Snapshot : /var/backups/sae/2026-12-26 (… octets)
Image locale : mariadb:10.11.19
PASS : rétention testée en espace temporaire (snapshot 181 jours purgé, 179 jours conservé).
PASS : dump importé; N tables trouvées dans datamining.
PASS : sentinelle préservée : restore-isolated-ok
PASS : copie des fichiers identique au snapshot.
Nettoyage automatique du conteneur isolé et du répertoire temporaire.
```

### F.4 Transcriptions de l'étude de cas restauration (26/12/2026)

Sorties conservées telles quelles pour la section 4.15.8 (machine `sae-server`, run du 26/12/2026).

Vérifications préalables, en lecture seule :

```text
drwxr-xr-x 5 root root 4096 24 déc.  03:00 2026-12-24
drwxr-xr-x 5 root root 4096 25 déc.  03:00 2026-12-25
drwxr-xr-x 5 root root 4096 26 déc.  03:00 2026-12-26
drwxr-xr-x 2 root root 4096 26 déc.  16:31 clients
lrwxrwxrwx 1 root root   27 26 déc.  03:00 latest -> /var/backups/sae/2026-12-26
/var/backups/sae/2026-12-26
back  datamining.sql.gz  front	storage
mariadb:10.11.19
Sys. de fichiers Taille Utilisé Dispo Uti% Monté sur
/dev/sda1           19G    8,4G  9,3G  48% /
```

Instantané réécrit pour dater la mesure (écriture additive assumée) :

```text
[sae-server] Sauvegarde créée : /var/backups/sae/2026-12-26
/var/backups/sae/2026-12-26
```

La mesure, sortie intégrale (`sudo bash tests/provisioning/restore_backup_snapshot.sh /var/backups/sae/latest mariadb:10.11.19`) :

```text
Snapshot : /var/backups/sae/2026-12-26 (28066698 octets)
Image locale : mariadb:10.11.19
MariaDB finale de test démarre… 10/180 s
… (une ligne toutes les 10 s jusqu'à 160/180 s)
[sae-server] Sauvegarde créée : /tmp/sae-backup-restore.6JJxx5/retention-policy/backups/2026-12-26
PASS : rétention testée en espace temporaire (snapshot 181 jours purgé, 179 jours conservé).
PASS : dump importé; 13 tables trouvées dans datamining.
PASS : sentinelle préservée : restore-isolated-ok
PASS : copie des fichiers identique au snapshot.
Nettoyage automatique du conteneur isolé et du répertoire temporaire.
```

Contrôle de l'isolat après la mesure — trois zéros, et un résidu :

```text
docker ps -aq --filter name=sae-backup-restore-test | wc -l   →  1
docker network ls -q --filter name=sae-backup-restore-net | wc -l  →  0
ls -d /tmp/sae-backup-restore.* 2>/dev/null | wc -l           →  0
systemctl is-active mariadb                                   →  active
```

Identification du résidu :

```text
sae-backup-restore-test-108393 | Created | créé=2026-12-24 11:33:19 +0100 CET | image=mariadb:10.11.19
```

Le conteneur porte un nom sans suffixe aléatoire : il vient d'une version antérieure du script, à l'arrêt du run du 24/12. Retrait du résidu, et relecture du même filtre :

```text
$ docker rm -f sae-backup-restore-test-108393
sae-backup-restore-test-108393
$ docker ps -aq --filter name=sae-backup-restore-test | wc -l
0
$ git -C ~/S303 log --oneline -1
a6cadd5 (HEAD -> arena/89dc439d-s303, origin/arena/89dc439d-s303) fix(suspension): refus 403 réellement servi …
```

Le compteur revient à `0` : le résidu était un incident d'exploitation du 24/12, sans lien avec le run mesuré, mais il n'a été vu que grâce au contrôle externe.

Journal du shim et trace de `cron` (le fichier ne porte pas d'horodatage, d'où le second relevé) :

```text
$ sudo wc -l /var/log/sae-backup.log && sudo tail -6 /var/log/sae-backup.log
6 /var/log/sae-backup.log

[sae-server] Sauvegarde créée : /var/backups/sae/2026-12-24

[sae-server] Sauvegarde créée : /var/backups/sae/2026-12-25

[sae-server] Sauvegarde créée : /var/backups/sae/2026-12-26

$ sudo journalctl -u cron --since "2026-12-24" --no-pager | grep sae-backup | tail -6
déc. 24 03:00:01 sae-server CRON[102588]: (root) CMD (/usr/local/sbin/sae-backup.sh >> /var/log/sae-backup.log 2>&1)
déc. 25 03:00:01 sae-server CRON[136250]: (root) CMD (/usr/local/sbin/sae-backup.sh >> /var/log/sae-backup.log 2>&1)
déc. 26 03:00:01 sae-server CRON[2785]: (root) CMD (/usr/local/sbin/sae-backup.sh >> /var/log/sae-backup.log 2>&1)
```

`grep sae-backup /var/log/syslog` confirme les passages des 25 et 26, et montre au passage trois essais de restauration le 24/12 (`sae-backup-restore-test-116830-15252`, `-120884-1799`, `-125326-18191`) — qui, eux, portent bien le suffixe aléatoire du script actuel.

### F.5 Transcriptions de l'étude de cas restitution des fichiers (26/12/2026)

Sorties conservées telles quelles pour la section 4.15.10 (machine `sae-server`, client `saec9096s7022`, instantané `2026-12-26`).

Vérifications préalables, empreinte du service avant, puis restitution :

```text
$ sudo ls -d /var/backups/sae/clients/*/
ls: impossible d'accéder à '/var/backups/sae/clients/*/': Aucun fichier ou dossier de ce type
$ sudo readlink -f /var/backups/sae/clients/saec9096s7022/latest
/var/backups/sae/clients/saec9096s7022/2026-12-26
$ sudo bash -c 'find /var/www/sae/tenants/saec9096s7022 -type f -exec sha256sum {} + | LC_ALL=C sort | sha256sum'
fb8c9e9d481ccb8f8b8cca5c71be5306fab585754774105ce20e792d5f6803a1  -

$ sudo bash tests/provisioning/restore_client_files.sh saec9096s7022 latest /var/tmp/restitution-saec9096s7022
Instantané : /var/backups/sae/clients/saec9096s7022/2026-12-26
Client : saec9096s7022
Cible : /var/tmp/restitution-saec9096s7022
Contenu lu : 1 fichier(s), 0 lien(s), 8223 octets
PASS : empreintes, modes et liens identiques (1 fichier(s), 0 lien(s), 8223 octets)
PASS : instantané non modifié (lecture seule, hors de l'arborescence de service)
PASS : cible hors de /var/www/sae et hors de /var/backups/sae/clients
Restitution terminée dans /var/tmp/restitution-saec9096s7022. Remettre les fichiers en place reste une décision d'exploitant.
```

Le premier `ls` échoue parce que le glob est développé par le shell de l'utilisateur `sae`, qui ne peut pas parcourir `/var/backups/sae` (`0700` root) : `sudo` reçoit le motif littéral. Le client existait pourtant, comme le montre le `readlink -f` de la ligne suivante.

Les trois refus, exécutés à la suite :

```text
$ sudo bash tests/provisioning/restore_client_files.sh saec9096s7022 latest /var/www/sae/tenants/saec9096s7022/public
ERREUR: cible refusée : /var/www/sae/tenants/saec9096s7022/public est sous l'arborescence de service (/var/www/sae).
$ sudo bash tests/provisioning/restore_client_files.sh saec9096s7022 latest /var/tmp/restitution-saec9096s7022
ERREUR: cible déjà existante : /var/tmp/restitution-saec9096s7022 (donner un répertoire absent, rien n'est écrasé).
$ sudo bash tests/provisioning/restore_client_files.sh saec9096s7022 2000-01-01 /var/tmp/rest_vide
ERREUR: le chemin de l'instantané n'est pas un répertoire.
```

Contrôle externe après coup — l'empreinte du service est inchangée :

```text
$ sudo bash -c 'find /var/www/sae/tenants/saec9096s7022 -type f -exec sha256sum {} + | LC_ALL=C sort | sha256sum'
fb8c9e9d481ccb8f8b8cca5c71be5306fab585754774105ce20e792d5f6803a1  -
```

## Annexe G — index des documents du projet

Cette annexe rassemble les documents sources et les livrables documentaires du dépôt (Markdown, PDF et CSV), afin de faciliter leur consultation depuis le rapport et le dépôt Git. Les chemins sont relatifs à `projet/`; les liens fonctionnent dans la copie du dépôt. Les éléments générés ou exclus du suivi documentaire ne sont pas inclus.

### Cahier des charges — source et spécifications

- [Cahier des charges SAE S3.01 DataMining](../cahier-des-charges/Cahier_des_charges_SAE_S3.01_DataMining.md) — `../cahier-des-charges/Cahier_des_charges_SAE_S3.01_DataMining.md`
- [Cahier des charges SAE S3.01 DataMining](../cahier-des-charges/Cahier_des_charges_SAE_S3.01_DataMining.pdf) — `../cahier-des-charges/Cahier_des_charges_SAE_S3.01_DataMining.pdf`

### Cahier des charges — poste client

- [README](../cahier-des-charges/client/README.md) — `../cahier-des-charges/client/README.md`

### Cahier des charges — documentation et rapports techniques

- [ARCHITECTURE](../cahier-des-charges/docs/ARCHITECTURE.md) — `../cahier-des-charges/docs/ARCHITECTURE.md`
- [BASE DE DONNEES](../cahier-des-charges/docs/BASE_DE_DONNEES.md) — `../cahier-des-charges/docs/BASE_DE_DONNEES.md`
- [DA](../cahier-des-charges/docs/DA.md) — `../cahier-des-charges/docs/DA.md`
- [DIAGRAMMES UML](../cahier-des-charges/docs/DIAGRAMMES_UML.md) — `../cahier-des-charges/docs/DIAGRAMMES_UML.md`
- [FICHE FONCTIONNALITE GESTION CERTIFICATS TLS](../cahier-des-charges/docs/FICHE_FONCTIONNALITE_GESTION_CERTIFICATS_TLS.md) — `../cahier-des-charges/docs/FICHE_FONCTIONNALITE_GESTION_CERTIFICATS_TLS.md`
- [FICHE FONCTIONNALITE ROUTEUR CLIENT](../cahier-des-charges/docs/FICHE_FONCTIONNALITE_ROUTEUR_CLIENT.md) — `../cahier-des-charges/docs/FICHE_FONCTIONNALITE_ROUTEUR_CLIENT.md`
- [PRESEED SERVER](../cahier-des-charges/docs/PRESEED_SERVER.md) — `../cahier-des-charges/docs/PRESEED_SERVER.md`
- [RAPPORT AJUSTEMENT ALIGNEMENT DOCUMENTATION](../cahier-des-charges/docs/RAPPORT_AJUSTEMENT_ALIGNEMENT_DOCUMENTATION.md) — `../cahier-des-charges/docs/RAPPORT_AJUSTEMENT_ALIGNEMENT_DOCUMENTATION.md`
- [RAPPORT CONNEXION VM HEADSCALE](../cahier-des-charges/docs/RAPPORT_CONNEXION_VM_HEADSCALE.md) — `../cahier-des-charges/docs/RAPPORT_CONNEXION_VM_HEADSCALE.md`
- [RAPPORT INCIDENT VIRTUALBOX AFFICHAGE](../cahier-des-charges/docs/RAPPORT_INCIDENT_VIRTUALBOX_AFFICHAGE.md) — `../cahier-des-charges/docs/RAPPORT_INCIDENT_VIRTUALBOX_AFFICHAGE.md`
- [RAPPORT VALIDATION TLS TAILSCALE](../cahier-des-charges/docs/RAPPORT_VALIDATION_TLS_TAILSCALE.md) — `../cahier-des-charges/docs/RAPPORT_VALIDATION_TLS_TAILSCALE.md`
- [STACK](../cahier-des-charges/docs/STACK.md) — `../cahier-des-charges/docs/STACK.md`

### Cahier des charges — benchmarks

- [BENCHMARKS](../cahier-des-charges/docs/benchmarks/BENCHMARKS.md) — `../cahier-des-charges/docs/benchmarks/BENCHMARKS.md`
- [BENCHMARK BACKEND PHP](../cahier-des-charges/docs/benchmarks/BENCHMARK_BACKEND_PHP.md) — `../cahier-des-charges/docs/benchmarks/BENCHMARK_BACKEND_PHP.md`
- [BENCHMARK MVC](../cahier-des-charges/docs/benchmarks/BENCHMARK_MVC.md) — `../cahier-des-charges/docs/benchmarks/BENCHMARK_MVC.md`
- [BENCHMARK OUTILS DEVELOPPEMENT](../cahier-des-charges/docs/benchmarks/BENCHMARK_OUTILS_DEVELOPPEMENT.md) — `../cahier-des-charges/docs/benchmarks/BENCHMARK_OUTILS_DEVELOPPEMENT.md`
- [CHOIX BACKEND PHP](../cahier-des-charges/docs/benchmarks/CHOIX_BACKEND_PHP.md) — `../cahier-des-charges/docs/benchmarks/CHOIX_BACKEND_PHP.md`
- [HARDWARE BENCHMARK SERVEUR API](../cahier-des-charges/docs/benchmarks/HARDWARE_BENCHMARK_SERVEUR_API.md) — `../cahier-des-charges/docs/benchmarks/HARDWARE_BENCHMARK_SERVEUR_API.md`
- [OPTIMISATION INFRASTRUCTURE](../cahier-des-charges/docs/benchmarks/OPTIMISATION_INFRASTRUCTURE.md) — `../cahier-des-charges/docs/benchmarks/OPTIMISATION_INFRASTRUCTURE.md`

### Projet — guides, audits et rapports

- [AUDIT ARCHITECTURE FRONT](AUDIT_ARCHITECTURE_FRONT.md) — `AUDIT_ARCHITECTURE_FRONT.md`
- [AUDIT ARCHITECTURE PHP](AUDIT_ARCHITECTURE_PHP.md) — `AUDIT_ARCHITECTURE_PHP.md`
- [AUDIT COMPLET CONFORMITE CAHIER DES CHARGES](AUDIT_COMPLET_CONFORMITE_CAHIER_DES_CHARGES.md) — `AUDIT_COMPLET_CONFORMITE_CAHIER_DES_CHARGES.md`
- [CAS UTILISATION GARANTIS](CAS_UTILISATION_GARANTIS.md) — `CAS_UTILISATION_GARANTIS.md`
- [DOC](DOC.md) — `DOC.md`
- [GUACAMOLE BUREAU DISTANT](GUACAMOLE_BUREAU_DISTANT.md) — `GUACAMOLE_BUREAU_DISTANT.md`
- [GUIDE COMPLET DES PAGES](GUIDE_COMPLET_DES_PAGES.md) — `GUIDE_COMPLET_DES_PAGES.md`
- [NOTE NOM DE DOMAINE](NOTE_NOM_DE_DOMAINE.md) — `NOTE_NOM_DE_DOMAINE.md`
- [PARCOURS UTILISATEURS](PARCOURS_UTILISATEURS.md) — `PARCOURS_UTILISATEURS.md`
- [RAPPORT GESTION NOTIFICATIONS](RAPPORT_GESTION_NOTIFICATIONS.md) — `RAPPORT_GESTION_NOTIFICATIONS.md`
- [README](README.md) — `README.md`
- [RGPD DONNEES PERSONNELLES](RGPD_DONNEES_PERSONNELLES.md) — `RGPD_DONNEES_PERSONNELLES.md`
- [SCENARIOS UTILISATEURS](SCENARIOS_UTILISATEURS.md) — `SCENARIOS_UTILISATEURS.md`
- [SECURITE CYBERSECURITE](SECURITE_CYBERSECURITE.md) — `SECURITE_CYBERSECURITE.md`
- [TAILSCALE](TAILSCALE.md) — `TAILSCALE.md`

### Projet — tests, matrices et preuves documentaires

- [HISTORIQUE PROBLEMES GIT](tests-manuels/HISTORIQUE_PROBLEMES_GIT.md) — `tests-manuels/HISTORIQUE_PROBLEMES_GIT.md`
- [MATRICE COUVERTURE RAPPORT](tests-manuels/MATRICE_COUVERTURE_RAPPORT.md) — `tests-manuels/MATRICE_COUVERTURE_RAPPORT.md`
- [MATRICE EXECUTION](tests-manuels/MATRICE_EXECUTION.csv) — `tests-manuels/MATRICE_EXECUTION.csv`
- [MATRICE TRACABILITE CAHIER DES CHARGES](tests-manuels/MATRICE_TRACABILITE_CAHIER_DES_CHARGES.csv) — `tests-manuels/MATRICE_TRACABILITE_CAHIER_DES_CHARGES.csv`
- [NOTE CERTIFICAT TLS THUNDERBIRD](tests-manuels/NOTE_CERTIFICAT_TLS_THUNDERBIRD.md) — `tests-manuels/NOTE_CERTIFICAT_TLS_THUNDERBIRD.md`
- [PLAN RECETTE PROVISIONNEMENT REEL](tests-manuels/PLAN_RECETTE_PROVISIONNEMENT_REEL.md) — `tests-manuels/PLAN_RECETTE_PROVISIONNEMENT_REEL.md`
- [PLAN TESTS MANUELS](tests-manuels/PLAN_TESTS_MANUELS.md) — `tests-manuels/PLAN_TESTS_MANUELS.md`
- [PREUVES TERMINAL](tests-manuels/PREUVES_TERMINAL.md) — `tests-manuels/PREUVES_TERMINAL.md`
- [RAPPEL ARCHITECTURE](tests-manuels/RAPPEL_ARCHITECTURE.md) — `tests-manuels/RAPPEL_ARCHITECTURE.md`
- [RAPPORT INCIDENTS THUNDERBIRD SMTP](tests-manuels/RAPPORT_INCIDENTS_THUNDERBIRD_SMTP.md) — `tests-manuels/RAPPORT_INCIDENTS_THUNDERBIRD_SMTP.md`
- [README provisioning live](tests-manuels/README-provisioning-live.md) — `tests-manuels/README-provisioning-live.md`
- [RECETTE MVC TEMPLATES SERVEUR](tests-manuels/RECETTE_MVC_TEMPLATES_SERVEUR.md) — `tests-manuels/RECETTE_MVC_TEMPLATES_SERVEUR.md`
- [SUIVI CAMPAGNE 2026 12 11](tests-manuels/SUIVI_CAMPAGNE_2026-12-11.md) — `tests-manuels/SUIVI_CAMPAGNE_2026-12-11.md`
- [SUIVI PROVISIONNEMENT REEL](tests-manuels/SUIVI_PROVISIONNEMENT_REEL.csv) — `tests-manuels/SUIVI_PROVISIONNEMENT_REEL.csv`
- [TODO RAPPORT SAE](tests-manuels/TODO_RAPPORT_SAE.md) — `tests-manuels/TODO_RAPPORT_SAE.md`

Les captures PNG de preuves et diagrammes sont référencés à leur emplacement dans les sections concernées; cette liste couvre les documents textuels, PDF et tableaux CSV, pas chaque image ou fichier de code du dépôt.


## Annexe H — volume du code source par langage

Le comptage a été réalisé sur l’ensemble du dépôt depuis sa racine, avec l’outil **cloc 2.12** distribué par le paquet npm officiel du projet cloc (commande équivalente à `cloc .` : `npx --yes cloc@2.12.0-cloc .`). Le relevé correspond à l’état du checkout au **20 décembre 2026**. Il compte les lignes de code, les lignes de commentaires et les lignes blanches séparément; la colonne « code » exclut les deux autres catégories. Les formats de documentation et de configuration apparaissent eux aussi comme langages détectés par cloc et ne sont donc pas tous du code exécutable.

| Langage détecté | Fichiers | Lignes blanches | Commentaires | Lignes de code |
|---|---:|---:|---:|---:|
| Python | 264 | 1 786 | 1 342 | 14 065 |
| Markdown | 59 | 3 891 | 0 | 9 934 |
| HTML | 2 | 140 | 38 | 7 719 |
| PHP | 58 | 535 | 426 | 6 610 |
| CSS | 3 | 231 | 58 | 3 968 |
| JavaScript | 36 | 163 | 47 | 2 634 |
| Bourne Shell | 22 | 187 | 74 | 1 270 |
| SQL | 6 | 50 | 47 | 343 |
| CSV | 3 | 0 | 0 | 303 |
| Lua | 6 | 15 | 11 | 135 |
| TeX | 1 | 20 | 2 | 135 |
| JSON | 4 | 0 | 0 | 89 |
| TOML | 1 | 6 | 0 | 28 |
| Dockerfile | 1 | 4 | 2 | 17 |
| **Total** | **466** | **7 028** | **2 047** | **47 250** |

Ce décompte mesure un volume textuel, pas une mesure de qualité, d’effort individuel, de couverture de tests ou de fonctionnalités livrées. Il inclut les fichiers présents dans le checkout au moment du relevé, y compris les documents du rapport et les fichiers non suivis qui étaient visibles dans l’arborescence; les résultats peuvent varier selon l’état du dépôt, les exclusions par défaut de cloc et sa version. Pour une comparaison ultérieure, conserver la commande, la version, le commit et les options d’exclusion.

## Droits d’auteur et réutilisation

Le dépôt inclut désormais deux notices : [`LICENSE`](../LICENSE) applique la licence **MIT** au code source original dont les titulaires ont autorisé cette licence; [`LICENSE-DOCUMENTATION`](../LICENSE-DOCUMENTATION) place le texte original du rapport et de la documentation sous **Creative Commons Attribution 4.0 International (CC BY 4.0)**, avec attribution et indication des modifications. Le code source couvert peut être copié, modifié et redistribué selon les conditions MIT; le texte/PDF original couvert peut être partagé et adapté selon CC BY 4.0.

Ces licences ne s’étendent pas automatiquement aux dépendances, citations, images, captures d’écran, polices, logos, marques, données personnelles ni éléments crédités à des tiers : vérifier leurs licences/droits séparés avant toute redistribution. Elles ne peuvent couvrir que les contributions dont les titulaires ont autorisé la publication sous ces conditions; les co-auteurs doivent confirmer leur accord pour leurs propres contributions. Ce résumé n’est pas un avis juridique; les textes de licence complets ou officiels prévalent.


## Fin du rapport

**Fin du rapport de SAÉ S3.03 — Société DataMining.**
Document de synthèse académique; les matrices et preuves sources du dépôt restent les références détaillées pour la reproduction des tests.
étaillées pour la reproduction des tests.
