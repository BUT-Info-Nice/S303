# Rapport de projet — Société DataMining

**SAÉ S3.03 · Développement d'une application Web et de son infrastructure de laboratoire**
**BUT Informatique · travail individuel**
**Auteur :** à compléter avant remise · **Groupe :** à compléter · **Encadrant :** à compléter
**Édition :** décembre 2026

## Résumé exécutif

Ce rapport présente la conception, le développement et la validation du projet DataMining : une application de démonstration pour une société fictive d'hébergement, accompagnée d'un environnement de laboratoire constitué de VM Debian. Le périmètre étudié couvre le site public, l'API PHP, le parcours client et administrateur, la persistance MariaDB, ainsi que les essais d'intégration Apache, réseau Tailscale/Headscale, TLS, messagerie et sauvegarde consignés dans le dépôt.

L'application suit une architecture MVC écrite en PHP sans framework applicatif. Les pages publiques sont rendues par des templates PHP; JavaScript natif apporte les interactions et appelle une API JSON. Le parcours panier–devis–commande–facture est livré au niveau applicatif, avec paiement simulé. Le provisionnement système complet décrit comme cible (création effective d'espaces web, domaines DNS publics, boîtes mail et ressources hébergées) n'est pas à confondre avec l'enregistrement d'un service en base : les opérations sont limitées, simulées ou hors du périmètre de l'environnement.

Les preuves disponibles sont de nature différente : résultats de suites unitaires et de tests navigateur rapportés dans une matrice, captures de parcours, résultats fournis par l'utilisateur, et une exécution terminal récente sur `sae-server`. Dans cette dernière, 47 tests de provisioning passent, le ping Tailscale vers `100.64.0.3` réussit, les deux GET HTTP retournent 200, Apache valide sa configuration et écoute sur 80/443. HTTPS répond en diagnostic (`curl -k`, HTTP 200), mais le contrôle strict échoue avec `curl` code 60 et le message `unable to get local issuer certificate`. La connectivité applicative HTTP est donc observée dans cette exécution; la confiance TLS stricte n'est pas acquise dans ce contexte. Les validations TLS historiques rapportées comme réussies sont séparées et ne remplacent pas ce dernier résultat.

Le rapport distingue intention pédagogique, code livré, résultat observé et limite. Les horodatages des VM et captures montrent des dates de décembre 2026 qui ne concordent pas toutes avec la date de cette édition; l'horloge des machines doit être vérifiée avant d'établir une chronologie fine.

**Mots-clés :** MVC, PHP, API REST, MariaDB, Apache, VirtualBox, Tailscale, TLS, tests, preuve d'intégration.

## Repères de lecture et terminologie

- **Cible** : comportement attendu par le sujet ou décrit dans l'architecture prévue.
- **Livré** : fonction présente dans le code du dépôt analysé; cela ne prouve pas à lui seul son déploiement ou son exécution.
- **Rapporté** : résultat consigné dans la matrice, un compte-rendu ou un transcript fourni; il n'a pas nécessairement été rejoué pour ce rapport.
- **Observé dans la dernière exécution serveur** : résultat visible dans les captures terminal fournies pour ce rapport.
- **Simulation** : réponse mockée, paiement fictif, données de démonstration ou appel isolé qui n'entraîne pas une action réelle auprès d'un prestataire externe.
- **VM serveur actuelle du transcript** : `sae-server`, adresse Tailscale `100.64.0.4`, `enp0s8=192.168.56.10/24`.
- **VM cliente rapportée** : `sae-client`, adresse Tailscale `100.64.0.3` dans les essais associés. Son interface physique actuelle n'est pas décrite par la dernière capture serveur.

## 1. Introduction

### 1.1 Contexte

Le projet met en scène une entreprise fictive qui commercialise des services d'hébergement et de domaine. La SAÉ demande de mettre en œuvre une application Web structurée en MVC, dans le cadre d'un travail individuel, et de relier le développement à une infrastructure de laboratoire. Le dépôt associe donc deux niveaux qu'il faut évaluer séparément : le produit logiciel (pages, contrôleurs, modèles, API, stockage) et l'environnement technique (VM, Apache, réseau privé, TLS et services d'acceptation).

Le document de spécification versionné dans le dépôt porte historiquement l'intitulé S3.01, tandis que la consigne retenue pour ce rapport est S3.03. Le présent rapport emploie S3.03 conformément à la demande de l'étudiant et conserve la différence de version comme une note de traçabilité; il ne prétend pas que le PDF de sujet disponible a été révisé en conséquence.

### 1.2 Problématique et objectifs

La question centrale est la suivante : comment réaliser, sans framework applicatif, un parcours Web cohérent de présentation et de commande de services, puis démontrer honnêtement ce qui fonctionne réellement dans le code et dans une infrastructure de laboratoire ? Les objectifs sont :

1. construire un site public et un espace client administrable;
2. représenter catalogue, panier, devis, commande, facture et service dans une base relationnelle;
3. respecter la contrainte PHP/MVC sans framework;
4. documenter une architecture de déploiement à deux VM et un accès réseau privé;
5. valider les parcours par des tests automatisés, des preuves navigateur et des commandes d'intégration;
6. identifier les limites et ne pas assimiler une simulation d'interface à un effet réel sur un service externe.

### 1.3 Périmètre et exclusions

Le périmètre comprend le frontend et le backend du dépôt, la console client et admin, la base, le modèle de provisionnement applicatif, les scripts d'infrastructure, les tests et les rapports de VM/TLS/messagerie/sauvegarde. La démonstration n'est pas une plateforme commerciale de production : le paiement est simulé; l'enregistrement d'un service applicatif n'établit pas automatiquement la création d'un compte système ou d'un hébergement public; l'enregistrement privé d'un nom dans `/etc/hosts` n'est pas une publication DNS; un certificat auto-signé ou de CA de laboratoire n'est pas une chaîne publique.

Les résultats de tests historiques sont cités comme résultats consignés, et non comme une exécution générale de toute la suite sur le dernier commit. Le commit réellement déployé n'est pas déduit du HEAD Git lorsqu'il n'est pas enregistré.

### 1.4 Démarche

Le rapport synthétise l'inspection du dépôt, les documents d'architecture et de conformité, les matrices d'exécution et de traçabilité, les captures d'interface, les rapports VM/TLS et le transcript de terminal le plus récent. Pour chaque conclusion, le niveau de preuve est indiqué. Les commandes sensibles sont décrites comme procédures et les captures sont référencées sans produire de sorties simulées.

## 2. Besoins et exigences

### 2.1 Acteurs et usages

| Acteur | Besoin principal | Fonctions associées |
|---|---|---|
| Visiteur | Découvrir les offres et informations de la société | Accueil, catalogue, serveurs, domaines, documentation, contact, recherche |
| Client | Créer une session, préparer une commande, retrouver ses services et documents | Authentification, panier, devis, commande, tableau de bord, factures, notifications, paramètres |
| Administrateur | Suivre les données et effectuer des opérations d'administration | Synthèse, clients, services, catalogue, paiements, avoirs, notifications, campagnes, base, audit, impayés |
| Opérateur de laboratoire | Déployer et contrôler les VM de démonstration | Provisionnement encadré, Apache, réseau, TLS, sauvegardes et services de laboratoire |

### 2.2 Exigences fonctionnelles synthétisées

Le parcours nominal vise la découverte d'une offre, l'ajout au panier, la production d'un devis, la validation de commande, la simulation de paiement, la création d'un service applicatif, puis la consultation de la facture et de l'état du service. Les fonctions de compte gèrent les sessions et rôles client/admin. L'administration expose des vues de suivi et des opérations de gestion. L'application fournit également une API JSON pour les données et interactions du frontend.

Les fonctions d'infrastructure prévues comprennent la VM serveur et la VM cliente, un serveur Apache/PHP, une base relationnelle, les résolutions DNS nécessaires au laboratoire, un accès distant sécurisé, ainsi que des mécanismes d'acceptation pour mail et sauvegarde. Ces composants ont des statuts différents selon les essais; ils ne sont pas tous activés par le parcours de commande de l'application.

### 2.3 Exigences non fonctionnelles

Les objectifs non fonctionnels documentés incluent la séparation MVC, la sécurité des entrées et des sessions, les réponses HTTP cohérentes, l'accessibilité clavier, l'adaptation à plusieurs largeurs d'écran, la protection contre les accès croisés, et la reproductibilité des procédures de tests. Les résultats de navigateur rapportés contrôlent plusieurs de ces dimensions, mais ne constituent pas un audit exhaustif WCAG ni une certification de sécurité.

La matrice `MATRICE_EXECUTION.csv` contient 211 cas marqués « Réussi ». Ce nombre désigne le statut consignés dans la matrice; certaines lignes se fondent sur des tests mockés, des suites isolées ou un compte-rendu utilisateur. Il ne faut pas le présenter comme 211 tests tous rejoués par l'auteur de ce PDF dans un même environnement.

## 3. Architecture et conception

### 3.1 Architecture logique

Le système s'organise autour d'un navigateur qui reçoit des pages rendues par PHP et appelle les routes JSON. Apache dirige les URI vers le point d'entrée PHP et sert les ressources statiques. Le routeur distribue les requêtes aux contrôleurs; les modèles et services encapsulent les accès métier et base; PDO communique avec MariaDB. Les dépendances et les frontières sont simples et écrites dans le projet, sans framework MVC externe.

![Architecture logique MVC du projet](tests-manuels/uml/png/03-composants-mvc.png)

*Figure 1 — Vue MVC as-built issue du diagramme versionné du projet; les tâches système non démontrées sont décrites séparément.*

### 3.2 Architecture de déploiement et réseau

Le modèle pédagogique distingue la VM client de la VM serveur. Le serveur de l'exécution récente utilise `enp0s3=10.0.2.15/24`, `enp0s8=192.168.56.10/24` et `tailscale0=100.64.0.4/32`. Sa route par défaut est via `10.0.2.2`; le réseau local host-only `192.168.56.0/24` est attaché à `enp0s8`. Le client répond au serveur par Tailscale sur `100.64.0.3` lors du ping fourni.

Des captures réseau antérieures séparées montraient `192.168.100.1` et `.2`, tandis que la dernière exécution serveur montre `192.168.56.10`. Ces observations ne sont pas fusionnées : elles correspondent à des configurations différentes ou à des captures distinctes. L'adresse NAT `10.0.2.15` apparaissait dans les deux captures antérieures; la dernière sortie serveur montre aussi cette adresse. Elle n'est pas utilisée comme identifiant de pair. Le transport Tailscale fournit le chemin inter-VM utilisé lors du test réussi.

![Architecture de déploiement](tests-manuels/uml/png/02-deploiement.png)

*Figure 2 — Diagramme de déploiement versionné; il représente la topologie de laboratoire, tandis que les adresses concrètes sont rapportées séparément.*

### 3.3 Composants et technologies

| Couche | Technologie observée dans le dépôt | Rôle et réserve |
|---|---|---|
| Frontend | HTML, CSS, JavaScript natif | Pages, composants et interactions; pas de framework JS applicatif requis par le code examiné |
| Backend | PHP, routeur et composants MVC maison | Pages rendues par templates PHP et routes API JSON |
| Web | Apache 2.4 | VirtualHosts HTTP/HTTPS, réécriture et exécution PHP selon profil de VM |
| Données | MariaDB/MySQL via PDO | Le code courant utilise un DSN `mysql:`; PostgreSQL n'est pas démontré comme moteur interchangeable |
| PDF | TCPDF | Génération de factures; des avertissements ont été relevés dans une recette |
| Réseau privé | Tailscale raccordé à Headscale dans les essais rapportés | Liaison entre les deux VM, distincte du NAT/host-only |
| Messagerie et sauvegarde | Postfix/Dovecot et rsync décrits par les tests/documents d'infrastructure | Niveau de déploiement/réalité à attribuer au test isolé correspondant; pas une preuve de livraison à un tiers |

### 3.4 Architecture physique observée

La sortie Apache récente indique deux VirtualHosts sur chaque port. `datamining.fr` est le VirtualHost par défaut sur `*:80` et `*:443`; `webclient.fr` est un VirtualHost nommé. `datamining.sae.fr` apparaît comme alias de `webclient.fr` sur les deux ports. Les fichiers sont `/etc/apache2/sites-enabled/sae-domain-datamining-fr.conf` et `/etc/apache2/sites-enabled/sae.conf`. Les commandes `apache2ctl configtest` et `apachectl -S` ont réussi dans cette exécution.

La capture antérieure qui montrait `www.example.com`, `www.exemple1.fr` et `www.exemple2.eu` appartient à un autre contexte; elle n'est pas retenue comme configuration actuelle de `sae-server`.

![VirtualHosts du serveur](tests-manuels/preuves-terminal/2026-12-24_server/apache-vhosts-01.png)

*Figure 3 — Sortie réelle de `apachectl -S` sur `sae-server`.*

### 3.5 Modèle de données

Le schéma SQL du dépôt et ses migrations matérialisent les comptes, offres, commandes, lignes, services, domaines, factures et extensions d'administration. Les extensions de notifications, avoirs, audit et campagnes apparaissent notamment dans les migrations. La base observée lors de certaines recettes peut être plus ancienne ou distincte du schéma actuel. Il convient de préciser le script SQL/migration et l'environnement utilisé pour chaque test.

![Modèle de données](tests-manuels/uml/png/06-modele-donnees.png)

*Figure 4 — Modèle de données projet; le schéma réel et les migrations priment sur la cible théorique.*

Le modèle comporte des identifiants, des relations déclarées et des états métier. Les notes de conception signalent des limites : certaines références applicatives ne sont pas des clés étrangères SQL; des opérations d'administration contiennent encore des accès SQL directs; le modèle générique doit garder des clés de colonnes contrôlées. Les montants monétaires sont à traiter avec précision décimale et les changements de valeurs d'ENUM exigent une évolution coordonnée du code et du schéma.

## 4. Réalisation de l'application

### 4.1 Site public et navigation

Le site expose les pages d'accueil, catalogue, serveurs, domaines, documentation, contact et espace client. Les routes propres sont gérées par le backend; les templates sont sélectionnés via une liste blanche et rendus côté serveur. JavaScript natif gère les interactions et appels asynchrones. La recherche globale renvoie des résultats conduisant aux pages concernées.

Les captures pleine page illustrent le rendu d'interface. Elles démontrent la présentation visible à l'instant de capture; elles ne suffisent pas seules à prouver l'état de l'API, la validité des données ou le succès d'un processus externe.

### 4.2 Authentification et espace client

Le backend comporte des contrôleurs d'authentification, des mécanismes de session et des contrôles de rôles. Le tableau de bord réunit les informations du client, ses services, factures et notifications. Les matrices font état de validations AUTH, CLI et FACT; leurs détails et environnement doivent être consultés pour réexécution. Aucune donnée de connexion ni mot de passe n'est repris dans ce rapport.

![Vue de l'espace client après commande](tests-manuels/captures-rapport/recu-2026-12-24/02-espace-client/apres-commande-tableau-de-bord.png)

*Figure 5 — Espace client après le scénario de commande; la capture est une preuve d'interface.*

### 4.3 Panier, devis, commande et facturation

Le parcours applicatif inclut un panier, des lignes de commande, un devis et une confirmation. Le paiement montré est simulé; le parcours ne se connecte pas à une passerelle bancaire réelle. La commande de démonstration rapportée porte la référence `DM-F08260DB`; le service « Espace web HW-S » apparaît actif et la facture `F-2026-0002` est rapportée payée pour 6,00 € TTC. Ces éléments sont le scénario de démonstration consigné, pas une transaction commerciale.

La génération de PDF est présente et un essai de facture par TCPDF est rapporté. Des avertissements PHP TCPDF relatifs à une conversion tableau-chaîne et à une clé d'index absente ont été consignés dans une recette; une génération valide ne supprime pas ces avertissements. La cohérence HT/TVA/TTC doit être vérifiée sur le document et les données du scénario retenu.

![Confirmation de commande](tests-manuels/captures-rapport/recu-2026-12-24/03-commande/commande-confirmee.png)

*Figure 5 — Confirmation de commande de démonstration; elle ne représente pas un paiement bancaire réel.*

### 4.4 Console d'administration

Les captures reçues couvrent synthèse, clients, services, catalogue, paiements, avoirs, notifications, campagnes, base, audit et impayés. Elles documentent l'interface des sections. La matrice de couverture indique que plusieurs essais admin utilisaient des réponses d'API simulées et n'ont pas modifié une base réelle. Par conséquent, les captures sont décrites comme preuve d'affichage et de flux de test; elles ne prouvent pas seules que chaque opération admin persiste dans l'environnement serveur.

![Console d'administration — vue synthèse](tests-manuels/captures-rapport/recu-2026-12-24/04-administration/administration-overview.png)

*Figure 5 — Vue de synthèse de l'administration.*

### 4.5 Provisionnement : livré, simulé et cible

Le code applicatif sait enregistrer un service et relier celui-ci à une commande. Des composants de provisionnement et une passerelle système existent, avec contrôles d'opt-in et garde-fous. Les tests du dépôt vérifient notamment qu'un mode dry-run n'appelle pas l'hôte et que des opérations dangereuses demandent une confirmation.

La cible pédagogique plus ambitieuse comprend création d'espace d'hébergement, base client, enregistrement DNS, VirtualHost, boîte mail et espace de sauvegarde. La documentation d'architecture précise que le flux de commande ne crée pas automatiquement toutes ces ressources externes; certains types sont refusés ou limités faute de fournisseur opérationnel. Le rapport ne qualifie donc pas le provisionnement système complet de livré.

| Niveau | État présenté dans ce rapport |
|---|---|
| Modélisation et enregistrement applicatif d'un service | Présent dans le backend; tests unitaires/dry-run rapportés |
| Paiement externe | Non livré comme paiement réel; simulé dans le parcours |
| Création par la commande d'un hébergement public, zone DNS publique et comptes externes | Non démontrée; cible/limite d'intégration |
| Outils et scripts d'administration locale | Présents, protégés par conditions et tests; déploiement à vérifier dans le contexte exact |

## 5. Infrastructure et exploitation de laboratoire

### 5.1 Virtualisation et adressage

La documentation décrit deux VM sous VirtualBox, une cliente et une serveur. Il faut distinguer les adresses NAT (`10.0.2.15` souvent attribuée par chaque VM), le réseau host-only et l'interface Tailscale. Dans la dernière sortie `ip a`, le serveur a `192.168.56.10/24` sur `enp0s8`; le réseau host-only vu dans la route est `192.168.56.0/24`. L'interface Tailscale porte `100.64.0.4/32`.

![Configuration IP de sae-server](tests-manuels/preuves-terminal/2026-12-24_server/ip-a-01.png)

*Figure 5 — `ip a` observé sur le serveur; les adresses sont celles de cette exécution.*

![Table de routage du serveur](tests-manuels/preuves-terminal/2026-12-24_server/routes-01.png)

*Figure 5 — `ip route` observé sur le serveur.*

### 5.2 Connectivité Tailscale

Le ping de `sae-server` vers `100.64.0.3` a répondu trois fois, sans perte de paquets, avec des latences rapportées d'environ 18,9 à 25,3 ms. Le ping prouve la réponse ICMP du pair dans ce test, mais pas toutes les politiques de routage ni l'accessibilité de tous les ports.

![Ping Tailscale vers le client](tests-manuels/preuves-terminal/2026-12-24_server/ping-peer-01.png)

*Figure 5 — Ping réel de `100.64.0.3` depuis `sae-server`.*

### 5.3 HTTP et VirtualHosts

Les deux requêtes HTTP à `webclient.fr` forcées vers `100.64.0.4` par `curl --resolve` renvoient `HTTP 200` : accueil et `/api/offers`. `--resolve` permet de conserver le nom HTTP tout en fixant l'adresse IP de connexion. Ce résultat établit une réponse HTTP 200 sur ce serveur pour ces chemins depuis l'environnement d'exécution; il ne démontre pas une résolution DNS publique.

![GET HTTP API](tests-manuels/preuves-terminal/2026-12-24_server/http-api-01.png)

*Figure 5 — GET `/api/offers`, résultat HTTP 200.*

![GET HTTP accueil](tests-manuels/preuves-terminal/2026-12-24_server/http-home-01.png)

*Figure 5 — GET `/`, résultat HTTP 200.*

### 5.4 Validation Apache

`sudo -n apache2ctl configtest` renvoie `Syntax OK`, code retour 0. `sudo -n apachectl -S` renvoie également le code retour 0 et décrit les VHosts, alias, fichiers et ports. Cette commande d'inspection n'applique pas de modification. Les contrôles `systemctl status` et `ss` fournis lors du diagnostic précédent indiquaient Apache actif et des sockets en écoute sur 80/443.

![Syntaxe Apache](tests-manuels/preuves-terminal/2026-12-24_server/apache-configtest-01.png)

*Figure 5 — Validation de la syntaxe Apache.*

### 5.5 HTTPS et certificat

Le GET HTTPS diagnostique avec `-k` retourne `HTTPS 200` et code retour 0. L'option `-k` contourne la vérification de la chaîne; ce succès confirme que le serveur répond au protocole HTTPS et sert une réponse, mais ne valide pas l'identité ni la confiance du certificat.

Le GET strict renvoie le code curl 60 : `SSL certificate problem: unable to get local issuer certificate`, avec `HTTPS 000`. Cela signifie que la vérification de chaîne ne peut pas construire un émetteur localement approuvé dans cet environnement. Ce code ne prouve pas à lui seul que le nom SAN est erroné. L'inspection OpenSSL rapporte `subject=CN=datamining.sae.fr`, `issuer=CN=datamining.sae.fr`, SAN `DNS:datamining.sae.fr`, validité affichée du 22 décembre 2026 au 26 mars 2029. L'identité sujet/émetteur est compatible avec un certificat auto-signé; la chaîne de confiance n'est pas résolue par curl strict dans ce poste.

Les dates de certificat et de service visibles dans les VM sont postérieures au 20 décembre, date de référence de cet environnement de rédaction. L'horloge système de la VM doit être vérifiée; une date future peut invalider un certificat comme « pas encore valide » sur une machine ayant une heure différente. Toutefois, le message exact fourni par curl est « unable to get local issuer certificate », non « not yet valid ». Vérifier l'heure UTC sur client et serveur, l'empreinte, le SAN et le magasin de CA avant toute correction. La feuille ne doit jamais être acceptée avec `-k` comme solution permanente.

![HTTPS strict — échec de validation de chaîne](tests-manuels/preuves-terminal/2026-12-24_server/https-strict-01.png)

*Figure 5 — HTTPS strict, code curl 60 et absence de code HTTP (`HTTPS 000`).*

![HTTPS diagnostique avec -k](tests-manuels/preuves-terminal/2026-12-24_server/https-diagnostic-01.png)

*Figure 5 — HTTPS répond HTTP 200 en mode diagnostic, sans validation de confiance.*

![Certificat servi par Apache](tests-manuels/preuves-terminal/2026-12-24_server/tls-certificate-01.png)

*Figure 5 — Sujet, émetteur, période et SAN lus sur le certificat présenté avec le SNI `datamining.sae.fr`.*

### 5.6 Messagerie et sauvegarde

Les scripts et les documents du dépôt comprennent des tests d'acceptation mail (SMTP, IMAP/POP, clients) et sauvegarde/restauration. Ces résultats sont rapportés dans leurs environnements d'essai respectifs; les tests isolés en conteneur ne démontrent pas automatiquement une livraison de courriel externe ni un service public permanent. La rétention de six mois est une politique/configuration à tester par accélération ou simulation contrôlée; un essai court ne prouve pas six mois d'exploitation réelle. Les incidents Thunderbird/TLS sont décrits dans les documents annexés.

## 6. Tests et résultats

### 6.1 Suite de provisioning

Dans les captures fournies, la commande `python3 -m unittest discover -s tests/provisioning -p 'test_*.py' -v` se termine par `Ran 47 tests` puis `OK`, code retour 0. Le transcript répartit la sortie sur deux images. Ce résultat concerne les tests unitaires/provisionnement du dépôt à l'état exécuté sur la VM; il n'est pas équivalent à la création réelle des ressources système externes.

![Première partie des tests provisioning](tests-manuels/preuves-terminal/2026-12-24_server/tests-01.png)

*Figure 5 — Première partie des tests unitaires; le bas de page indique qu'il s'agit de la suite de sortie.*

![Fin des tests provisioning](tests-manuels/preuves-terminal/2026-12-24_server/tests-02.png)

*Figure 5 — Fin de la suite : 47 tests, résultat `OK`, code retour 0.*

### 6.2 Synthèse de la dernière exécution serveur

| Contrôle capturé | Résultat observé | Ce que cela démontre / ne démontre pas |
|---|---|---|
| Tests provisioning | 47 tests, `OK`, code 0 | Succès des tests unitaires de cette suite; pas preuve de provisioning externe |
| Interfaces et routes | Commandes réussies, détails sur captures | État réseau de la VM serveur pendant l'exécution |
| Ping `100.64.0.3` | 3/3 réponses, 0 % perte, code 0 | Connectivité ICMP inter-VM à cet instant |
| HTTP `webclient.fr/` | HTTP 200, code 0 | Réponse HTTP sur IP forcée via `--resolve` |
| HTTP `/api/offers` | HTTP 200, code 0 | Réponse API HTTP sur le chemin testé |
| HTTPS strict | curl 60, `HTTPS 000` | Échec de chaîne TLS dans l'environnement du test |
| HTTPS `-k` | HTTP 200, code 0 | Endpoint HTTPS répond si vérification désactivée; pas une validation de confiance |
| Apache `configtest` / `-S` | Code 0, `Syntax OK` | Syntaxe et déclaration des VHosts vérifiées |
| Certificat via OpenSSL | Code 0; SAN attendu affiché | Certificat présenté inspecté; seule l'inspection ne rend pas la chaîne fiable |

### 6.3 Résultats de tests rapportés dans la matrice

La matrice d'exécution contient 211 entrées marquées `Réussi`, issues de plusieurs dates, outils et contextes. Elle recense notamment des cas de site et navigation, API, authentification, panier/commande, facture, console admin, responsive, mail et sauvegarde. Certaines exécutions ont été faites avec Playwright, d'autres avec tests PHP/Python, des jeux simulés, des environnements Docker ou des vérifications manuelles. Cette diversité est utile, mais le statut uniformisé « Réussi » masque la nature de la preuve si on ne lit pas les colonnes `Resultat_reel` et `Anomalie`.

Exemples de réserves consignées : la console admin comporte des scénarios simulés; des en-têtes de sécurité apparaissent en double dans une réponse; des avertissements TCPDF persistent; le HTTPS strict varie suivant le magasin de confiance du client; les rapports sont rattachés à des états de déploiement distincts. Les validations d'interface et celles de backend ne sont pas interchangeables.

### 6.4 Procédure de reproduction documentée

Depuis la racine du dépôt, sur `sae-server`, les commandes utilisées dans l'exécution récente étaient :

```bash
SAE_SERVER_IP=100.64.0.4 SAE_CLIENT_IP=100.64.0.3 \
  python3 projet/tests-manuels/generer_preuves_terminal.py --role server
```

Les tests de l'API et les requêtes réseau sont lancés depuis le script. Pour contrôler le TLS sans désactiver sa validation, le GET strict est la référence; `curl -k` est uniquement un diagnostic. Pour diagnostiquer la chaîne et le nom, examiner également la sortie d'OpenSSL avec `-servername datamining.sae.fr` et comparer le certificat à une CA de laboratoire obtenue par un canal sûr.

Le générateur produit un sous-dossier horodaté de rôle et un Markdown de preuves. Les captures de la présente édition ont été fournies comme douze PNG séparés; elles sont conservées dans `tests-manuels/preuves-terminal/2026-12-24_server/`. Les sorties ne doivent pas être modifiées pour cacher un échec; seules la lisibilité et la présentation ont été uniformisées.

## 7. Sécurité, risques et incidents

### 7.1 Principes appliqués

- Ne pas versionner de mot de passe, clé privée, jeton Headscale, secret SMTP ou cookie.
- Utiliser des requêtes paramétrées et valider les entrées; appliquer des contrôles de session et de rôle.
- Limiter les opérations privilégiées à un helper et à une liste explicite de commandes; conserver le dry-run inoffensif.
- Utiliser TLS avec validation stricte et un SAN correspondant au nom; ne pas confondre `curl -k` avec une preuve de confiance.
- Distinguer DNS privé (`/etc/hosts`, tailnet) d'une zone DNS publique.
- Employer des bases/données fictives et des environnements jetables pour essais destructifs.

### 7.2 Problèmes historiques et apprentissages

Les rapports consignent plusieurs classes d'incidents : mauvaise adresse Tailscale initialement ciblée (`100.127.64.111` au lieu de `100.64.0.4`); différence entre accès par IP et sélection du VirtualHost par SNI/Host; certificat de CA présenté comme certificat serveur et rejeté par NSS; confiance système différente entre `curl` et navigateur; clés d'inscription Headscale réutilisées/expirées; paquet Tailscale absent des sources APT initiales; réseau host-only incapable de relier des hôtes physiques différents. Les solutions appliquées ou étudiées incluent vérification préalable de `tailscale status`, choix du bon nom SNI, émission d'une feuille `CA:FALSE` avec SAN et `serverAuth`, installation explicite de la CA sur les clients, et inscription avec une clé séparée par machine.

Le test récent met en évidence un nouvel état : HTTP fonctionne et TLS répond, mais la CA n'est pas reconnue par le `curl` strict côté serveur. L'inspection `subject=issuer` et SAN correct suggère d'abord d'examiner la chaîne de confiance et le magasin local, et de vérifier l'heure puisque l'horodatage du certificat commence le 22 décembre. La correction ne doit être déclarée qu'après réussite stricte (`curl` sans `-k`) et validation explicite du but et du nom.

### 7.3 Risques et limites restantes

1. L'état exécuté sur le serveur et l'état analysé dans Git peuvent différer; relever le commit déployé avant une recette finale.
2. Plusieurs composants décrits par l'architecture cible ne sont pas intégrés au paiement/commande réelle.
3. La validation TLS stricte est actuellement échouée dans la preuve serveur récente.
4. Les horloges et les dates de certaines captures VM doivent être rapprochées avant de dater les tests.
5. Les résultats admin mockés et résultats isolés de mail/sauvegarde ne prouvent pas leurs effets sur une production réelle.
6. Des requêtes SQL directement dans certains contrôleurs et une séparation perfectible constituent une dette de conception, non une non-conformité totale au MVC.
7. La matrice de tests doit conserver date, commit, environnement, type (manuel, automatisé, mocké, intégration) et code retour pour éviter les généralisations.

## 8. Bilan et perspectives

### 8.1 Bilan

Le projet propose un produit applicatif cohérent pour un scénario d'hébergement fictif : pages publiques, API, comptes, espace client, parcours commande/facture, fonctions d'administration et structure MVC maison. Les tests et captures disponibles témoignent d'un effort de validation étendu, en particulier autour des routes, de l'API, des écrans et des outils d'acceptation. Les preuves ne sont toutefois pas toutes de même force et une partie porte sur des mocks, simulations ou environnements séparés.

Le volet réseau a été concrètement vérifié dans le dernier transcript : le serveur atteint le client Tailscale, Apache est syntaxiquement valide, et les chemins HTTP testés renvoient 200. Le volet TLS est plus nuancé : le service négocie HTTPS et fournit un certificat dont le SAN correspond, mais le client curl ne trouve pas l'émetteur local et refuse la validation stricte. Le résultat correct à communiquer est donc « HTTPS servi, validation stricte échouée », et non « TLS entièrement validé ».

### 8.2 Suites prioritaires

1. Synchroniser l'heure UTC des deux VM et de l'hôte, puis noter la commande `date -u` dans la prochaine preuve.
2. Installer/chaîner la CA de laboratoire sur le système qui exécute `curl`, sans copier la clé privée, puis valider le certificat avec `openssl verify -purpose sslserver -verify_hostname ...` et `curl` strict.
3. Exécuter la recette depuis `sae-client` avec capture des commandes et codes retour, en conservant les noms SNI et IP effectivement utilisés.
4. Noter le commit exact installé sur le serveur et comparer au commit de référence du dépôt.
5. Clarifier dans le rapport final les limites de provisioning, paiement et opérations admin.
6. Réduire les accès SQL directs dans contrôleurs/routes et supprimer les avertissements TCPDF et en-têtes dupliqués après tests de non-régression.
7. Contrôler la cohérence facture/devis/commande et sélectionner un jeu de captures client cohérent, expurgé des secrets et données tierces.
8. Mettre à jour les matrices avec l'origine du test, date/commit, environnement, résultat observé et statut de rejeu.

### 8.3 Conclusion

La réalisation démontre les compétences de conception et d'implémentation d'une application MVC, d'intégration d'API et de préparation d'un laboratoire virtualisé. Sa principale valeur académique est aussi dans la capacité à délimiter ce que les preuves établissent réellement : un écran n'est pas une transaction externe, un service en base n'est pas un hébergement déployé, et une réponse HTTP 200 sur HTTPS avec `-k` n'est pas une validation de certificat. En explicitant ces écarts, le bilan reste vérifiable et fournit un plan concret de consolidation.

## Références et documents internes

1. `cahier-des-charges/Cahier_des_charges_SAE_S3.01_DataMining.md` — sujet historique présent dans le dépôt; version en décalage avec la consigne S3.03 retenue.
2. `cahier-des-charges/docs/ARCHITECTURE.md`, `STACK.md`, `BASE_DE_DONNEES.md` — architecture cible, pile et données.
3. `projet/AUDIT_COMPLET_CONFORMITE_CAHIER_DES_CHARGES.md` et `projet/AUDIT_ARCHITECTURE_PHP.md` — audits du code et de la conformité.
4. `projet/tests-manuels/MATRICE_EXECUTION.csv`, `MATRICE_TRACABILITE_CAHIER_DES_CHARGES.csv`, `MATRICE_COUVERTURE_RAPPORT.md` — résultats et traçabilité, avec réserves de source.
5. `projet/tests-manuels/PREUVES_TERMINAL.md` — captures et procédures réseau/HTTP/TLS/Apache.
6. `cahier-des-charges/docs/RAPPORT_CONNEXION_VM_HEADSCALE.md` — historique de connectivité VM et Headscale.
7. `cahier-des-charges/docs/RAPPORT_VALIDATION_TLS_TAILSCALE.md` — essais TLS historiques et écarts avec le dernier test.
8. `projet/tests-manuels/HISTORIQUE_PROBLEMES_GIT.md` — rapprochement des correctifs et problèmes historiques.
9. `projet/tests-manuels/RAPPORT_INCIDENTS_THUNDERBIRD_SMTP.md`, `NOTE_CERTIFICAT_TLS_THUNDERBIRD.md` — incidents de messagerie.
10. `projet/tests-manuels/PLAN_RECETTE_PROVISIONNEMENT_REEL.md`, tests d'acceptation sous `tests/provisioning/` — périmètre provisioning et garde-fous.

## Annexe A — preuves terminal détaillées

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

## Fin du rapport

**Fin du rapport de SAÉ S3.03 — Société DataMining.**
Document de synthèse académique; les matrices et preuves sources du dépôt restent les références détaillées pour la reproduction des tests.
