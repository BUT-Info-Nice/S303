# Cahier des charges — SAé S3.01 « Société de Data Mining »

> [!NOTE]
> Document de référence rédigé par la **maîtrise d'œuvre** (groupe étudiant) à partir de
> l'expression de besoin fournie par la **maîtrise d'ouvrage** (sujet SAé S3.01, IUT de Nice).
> Ce cahier des charges décrit le **quoi** (besoins, exigences, périmètre). Les choix
> d'implémentation techniques (le **comment**) relèvent de la phase de réalisation.

---

## Fiche signalétique

| Élément | Détail |
| --- | --- |
| **Intitulé du projet** | SAé S3.01 — Site internet d'une société de Data Mining |
| **Établissement** | IUT de Nice — BUT Informatique, Semestre 3 |
| **Année universitaire** | 2026-2027 |
| **Type de document** | Cahier des charges (périmètre détaillé) |
| **Commanditaire** (maîtrise d'ouvrage) | Équipe pédagogique du module R3.01 |
| **Réalisateur** (maîtrise d'œuvre) | Groupe étudiant — *à compléter* |
| **Date de rédaction** | 2026-12-03 |
| **Date limite de rendu** | 25 janvier 2027 (de préférence avant mi-janvier) |
| **Statut** | Version 1.0 — en attente de validation |

---

## Sommaire

1. [Description de l'état actuel (contexte)](#1-description-de-létat-actuel-contexte)
2. [Objectif du projet](#2-objectif-du-projet)
3. [Périmètre du projet](#3-périmètre-du-projet)
4. [Spécifications fonctionnelles](#4-spécifications-fonctionnelles)
5. [Spécifications techniques](#5-spécifications-techniques)
6. [Les ressources](#6-les-ressources)
7. [Les délais](#7-les-délais)
8. [Besoins financiers et budget](#8-besoins-financiers-et-budget)
9. [Critères d'acceptation et qualité](#9-critères-dacceptation-et-qualité)
10. [Annexes](#10-annexes)

---

## 1. Description de l'état actuel (contexte)

La **maîtrise d'ouvrage** souhaite créer le site internet d'une société de *Data Mining*.
Il ne s'agit pas d'une véritable entreprise existante, mais d'un cas d'étude académique :
le projet consiste à **réaliser la plateforme web** qui permettrait à une telle société
d'offrir et de gérer ses services auprès de ses clients.

Cette société propose une offre d'hébergement et de services numériques, à savoir :

- l'**hébergement** de sites web et de données numériques ;
- la fourniture de **bases de données** ;
- la création de **boîtes mail** ;
- la location de **serveurs indépendants (dédiés)** ;
- le **dépôt de noms de domaines** liés aux sites hébergés ;
- des services annexes comme l'**envoi de campagnes de mailing** ;
- un système de **sauvegarde des données** (rétention 6 mois, mise à jour quotidienne
  par `rsync` entre le compte client et le compte de backup).

Aujourd'hui, **aucun système d'information** ne prend en charge ces besoins : tout doit être
conçu et développé de zéro, dans le respect d'une architecture **MVC** et sans framework.

Le futur système devra couvrir trois grands domaines :

1. une **interface client** (vitrine, commande, paiement, suivi) ;
2. un **espace administrateur** de supervision et de contrôle ;
3. le **provisioning automatique** des services sur le serveur de la société à partir
   d'une commande payée.

---

## 2. Objectif du projet

L'objectif est de livrer une application web complète, fonctionnelle de bout en bout,
permettant à la société de commercialiser et d'opérer ses services d'hébergement.

### Objectifs généraux

- Mettre en œuvre un site web conforme à un **modèle MVC**, sans framework.
- Permettre au client de **consulter les offres**, créer un panier, s'enregistrer,
  générer un devis, passer commande et **régler** celle-ci.
- **Automatiser** la mise en service des services commandés sur le serveur dès le paiement.
- Fournir un **espace administrateur** de supervision, de contrôle et de facturation.
- Émettre et envoyer des **factures au format PDF**, suivre les paiements et relancer
  les clients en retard.
- Afficher le **chiffre d'affaires** (mensuel / annuel) et suivre les impayés.
- Garantir la **sauvegarde** des données (quotidienne, rétention 6 mois).

### Indicateurs de performance (SMART)

| Indicateur | Cible |
| --- | --- |
| Conformité architecture | 100 % MVC, 0 framework |
| Parcours « commande → paiement → provisioning » | Fonctionnel de bout en bout |
| Factures | Conformes au modèle fourni (HT / TVA 20 % / TTC) |
| Respect des quotas | Mail ≤ 5 Mo / envoi, boîte ≤ 1 Go |
| Délai de livraison | Site en ligne avant le **25/01/2027** |
| Livrables | URL + accès admin + accès user + accès BDD |

---

## 3. Périmètre du projet

### 3.1 Dans le périmètre

- Site web **côté client** : catalogue des offres, prix, panier, inscription, devis,
  commande, paiement, accès au backup.
- **Provisioning automatique** sur le serveur de la société à partir d'une commande payée
  (compte client, espace d'hébergement, compte SGBD, configuration Apache & DNS,
  génération des boîtes mail, espace de sauvegarde).
- **Facturation** : génération PDF, factures mensuelles / ponctuelles / annuelles,
  vérification des paiements, relances par e-mail, suspension au 3ᵉ relance.
- **Comptabilité** : CA mensuel / annuel, factures impayées par tranche, clients « rouges ».
- **Espace administrateur** : supervision des BDD, blocage/déblocage de comptes,
  contrôle du mailing de masse, gestion des services et prix, avoirs, notifications.
- **Sauvegarde** : espace réservé, mise à jour quotidienne, rétention 6 mois.

### 3.2 Hors périmètre

- Mise en place d'une **passerelle de paiement réelle** (le règlement est simulé).
- **Enregistrement effectif** d'un nom de domaine auprès d'un registre officiel
  (seule la configuration DNS interne au serveur est réalisée).
- Infrastructure de **mailing externe** réelle (un système de batch de simulation suffit).
- Les services d'**analyse / data mining** proprement dits : le nom de la société est
  ici purement contextuel ; le projet porte sur la plateforme d'hébergement.
- Matériel physique et hébergement chez un vrai fournisseur.

### 3.3 Hypothèses

- Deux **machines virtuelles** sont disponibles : une côté client, une côté serveur.
- Le serveur de la société expose les services **Apache, DNS, SGBD (MySQL/PostgreSQL),
  PHP et mail**.
- L'accès aux données se fait via **SSH / SFTP** et **phpMyAdmin**.
- L'environnement cible est `linserv-info-01` (espace `~user/R301/PROJET…`).

### 3.4 Contraintes

> [!WARNING]
> **Aucun framework n'est autorisé.** L'architecture doit être réalisée « à la main »
> selon le modèle MVC. La maîtrise de JavaScript / jQuery est un plus facultatif,
> non obligatoire.

- Langage serveur imposé côté application : **PHP**.
- Respect strict des **quotas** (espace client, 5 Mo par mail, 1 Go par boîte).
- Visibilité du site client via **`https://`**.
- Format d'URL de livraison : `http://linserv-info-01/~user/R301/PROJET…`.
- Respect de la **date limite de rendu** (25 janvier 2027).

---

## 4. Spécifications fonctionnelles

Les besoins sont découpés en modules livrables. Chaque module est sous la responsabilité
d'un pilote au sein de l'équipe projet.

### 4.1 Catalogue des offres et tarifs

Le site présente les offres et leurs prix (montants **HT**).

| Référence | Service | Déclinaison | Prix HT |
| --- | --- | --- | --- |
| `HW-S` | Espace web | 10 Mo · 3 boîtes mail · 1 domaine | 5 € / mois |
| `HW-L` | Espace web | 50 Mo · 10 boîtes mail · 1 domaine | 10 € / mois |
| `HW-X` | Espace web | 100 Mo · 30 boîtes mail · 1 domaine | 20 € / mois |
| `HW-XL` | Espace web | 500 Mo · 100 boîtes mail · 1 domaine | 50 € / mois |
| `HW-XXL` | Espace web | 1000 Mo · 200 boîtes mail · 1 domaine | 100 € / mois |
| `SGBD-MSQL` | Base de données | MySQL | 10 € / mois |
| `SGBD-PGSQL` | Base de données | PostgreSQL | 10 € / mois |
| `SD-S` | Serveur dédié | 2 cœurs / 8 Go RAM | 200 € / mois |
| `SD-L` | Serveur dédié | 4 cœurs / 32 Go RAM | 300 € / mois |
| `SD-X` | Serveur dédié | 8 cœurs / 64 Go RAM | 400 € / mois |
| `DD` | Nom de domaine | `.fr` / `.com` / `.eu` (supplémentaire) | 10 € / an |

- Le **mailing** est facturé à la demande, par paquet de **1000 mails** (système de batch).
- Les factures affichent les montants **hors taxe** ; la **TVA (20 %)** est visible au
  niveau du montant global.

### 4.2 Espace client

- Présenter les offres et leurs prix.
- Permettre la création d'un **panier** et l'**inscription** du client.
- Générer un **devis** et permettre le **passage de commande**.
- Permettre le **règlement** d'une commande ou d'une facture.
- **Première commande** : le client règle un mois d'hébergement (selon espace, SGBD et
  taille), un mois de boîtes mail, et la réservation annuelle du/des noms de domaine.
- Services supplémentaires ultérieurs (mailing, espace, boîtes) : même démarche
  (devis + commande).
- Gestion des **mots de passe** des boîtes mail ; blocage de mail sur demande client.
- Accès à l'**espace de sauvegarde** des données.

### 4.3 Provisioning automatique

Dès qu'une commande est **payée**, les services suivants sont créés sur le serveur :

- un **compte** et un **espace d'hébergement** (login / mot de passe fourni au client) ;
- un **service de base de données** sur le SGBD (si demandé) ;
- ajout du/des **noms de domaine** au DNS et configuration **Apache** associée ;
- création des **boîtes mail** (ex. `prenom.nom@webclient.fr`) via formulaire dédié ;
- réservation de l'**espace de sauvegarde** (mis à jour chaque jour à heure donnée).

### 4.4 Facturation

- Émission et envoi des **factures au format PDF** aux clients.
- Périodicité : **mensuelle** ou ponctuelle (services supplémentaires), **annuelle**
  (renouvellement des noms de domaine).
- **Vérification du paiement** ; relance par e-mail en cas d'impayé (au-delà d'un mois
  après l'émission) ; **suspension des services à la 3ᵉ relance**.
- Format strictement conforme à l'exemple fourni (voir [Annexe A](#a-modèle-de-facture-issu-du-sujet)).

### 4.5 Comptabilité et tableau de bord

- Gérer le **chiffre d'affaires** généré, affichable mois par mois ou année par année.
- Afficher les **factures impayées** par tranche de temps.
- Lister les **clients dans le rouge** éventuellement bloqués.

### 4.6 Espace administrateur

Géré via un ou plusieurs comptes **Admin** :

- Supervision des bases de données de la société et de ses clients.
- Contrôle des données/actions clients : blocage/déblocage d'un compte, blocage d'une
  tentative de mailing de masse (signalée à l'administrateur), blocage d'une/plusieurs
  boîtes mail ou du site, suppression d'un espace client.
- Gestion du site de la société (prix des services, ajout/modif/suppression de services).
- Accès aux factures, paiements, factures payées / en attente ; émission d'**avoirs**
  en cas de dysfonctionnement ; envoi de **notifications** au client.

### 4.7 Services et limites

| Limite | Valeur |
| --- | --- |
| Taille max d'un mail (envoi/réception) | 5 Mo |
| Espace max par boîte mail | 1 Go |
| Quota d'espace client | Selon l'offre souscrite |
| Rétention sauvegarde | 6 mois |
| Fréquence sauvegarde | Quotidienne (`rsync`) |

---

## 5. Spécifications techniques

> [!TIP]
> La maîtrise de **JavaScript / jQuery** est un plus appréciable (interactions côté client),
> mais elle reste **facultative** : l'évaluation n'y est pas conditionnée.

- **Architecture** : modèle **MVC** (Modèle – Vue – Contrôleur), **aucun framework**.
- **Langages** : PHP (serveur), HTML/CSS (vues), JavaScript/jQuery (optionnel).
- **Serveur de la société** : Apache + PHP + DNS (Bind) + SGBD (MySQL ou PostgreSQL)
  + service mail + accès SSH/SFTP.
- **Infrastructure** : 2 machines virtuelles — *côté client* (poste de travail) et
  *côté serveur* (société).
- **Provisioning** : scripts déclenchés par une commande payée, créant/modifiant les
  comptes, espaces, SGBD, Apache, DNS, boîtes mail et sauvegardes.
- **Accès données** : phpMyAdmin (login/mot de passe) pour la gestion des BDD.
- **Sécurité** : authentification par login/mot de passe, quotas, visibilité `https://`.
- **Sauvegarde** : `rsync` quotidien compte client → compte backup, rétention 6 mois.

```text
Client (VM)                              Serveur de la société (VM)
─────────────                            ──────────────────────────
Navigateur (https://)   ──SSH/SFTP──▶   Apache + PHP (MVC)
phpMyAdmin              ───────────▶    SGBD (MySQL / PostgreSQL)
Client mail (Thunderbird / webmail)     Service mail (boîtes @webclient.fr)
Accès espace de sauvegarde  ─rsync──▶   DNS (Bind) + espace backup (6 mois)
```

---

## 6. Les ressources

### 6.1 Équipe projet (structure type)

| Rôle | Responsabilité | Nom (*à compléter*) |
| --- | --- | --- |
| Chef de projet | Pilotage, planning, recette | — |
| Développeur back-end | Modèle + contrôleur MVC, provisioning | — |
| Développeur front-end | Vues, catalogue, espace client | — |
| Développeur BDD | Schéma, requêtes, phpMyAdmin | — |
| Administrateur système | Apache/DNS/SGBD/mail, scripts | — |
| Contrôle qualité | Tests, conformité factures | — |

### 6.2 Compétences requises

- Programmation **PHP** structurée en **MVC**.
- **SQL** et administration de SGBD (MySQL / PostgreSQL).
- Administration serveur : **Apache, DNS (Bind), service mail, SSH/SFTP, rsync**.
- Génération de **PDF** et manipulation de fichiers.

### 6.3 Outils et environnement

- Deux **machines virtuelles** (client + serveur).
- Serveur cible `linserv-info-01`, espace `~/R301/PROJET…`.
- Éditeur de code, **phpMyAdmin**, client mail (ex. **Thunderbird**) pour les tests,
  navigateur web.

---

## 7. Les délais

> [!WARNING]
> **Date limite de rendu : 25 janvier 2027** (livraison conseillée avant mi-janvier).
> Passé ce délai, le projet n'est plus recevable.

### 7.1 Jalons

| Jalon | Phase | Période cible |
| --- | --- | --- |
| **M0** | Cadrage et cahier des charges | Décembre 2026 |
| **M1** | Conception MVC + modèle de données | Début janvier 2027 |
| **M2** | Développement catalogue + espace client | Janvier 2027 |
| **M3** | Provisioning automatique + services serveur | Janvier 2027 |
| **M4** | Facturation, comptabilité, espace admin | Janvier 2027 |
| **M5** | Tests, recette, mise en ligne | Avant mi-janvier 2027 |

### 7.2 Livrables à fournir

- [ ] **URL** du site : `http://linserv-info-01/~user/R301/PROJET…`
- [ ] Codes d'accès à la **partie administrateur**
- [ ] Codes d'accès à un **utilisateur** du site
- [ ] Codes d'accès à la **base de données** via phpMyAdmin
      (`http://linserv-info-01/phpmyadmin/`)

---

## 8. Besoins financiers et budget

Dans le cadre académique de la SAé, il n'y a pas de budget monétaire externe : le
« coût » du projet se mesure en **charge de travail** et en **ressources pédagogiques**.
On distingue toutefois deux volets.

### 8.1 Estimation de la charge (effort)

| Rôle | Charge estimée (jours) |
| --- | --- |
| Chef de projet | 4 |
| Développement back-end | 12 |
| Développement front-end | 8 |
| Développement BDD | 5 |
| Administration système | 6 |
| Contrôle qualité | 4 |
| **Total** | **≈ 39 jours** |

### 8.2 Simulation de chiffre d'affaires (tarifs du sujet)

Exemple pour un client souscrivant `HW-X` + `SGBD-MSQL` + 1 domaine `DD` :

| Ligne | Montant HT |
| --- | --- |
| Hébergement `HW-X` (100 Mo) | 20,00 € / mois |
| SGBD MySQL | 10,00 € / mois |
| Nom de domaine `DD` | 10,00 € / an |
| **Total mensuel HT** | **30,00 €** |
| **TVA 20 %** | 6,00 € |
| **Total mensuel TTC** | **36,00 €** |

> La **TVA appliquée est de 20 %**. Les factures respectent le modèle de l'annexe A
> (colonnes Référence / Désignation / Quantité / Prix HT / Total HT, puis Total HT,
> TVA et Total TTC).

---

## 9. Critères d'acceptation et qualité

- [ ] Architecture **MVC** respectée, **aucun framework** utilisé.
- [ ] Parcours complet fonctionnel : **commande → paiement → provisioning** automatique.
- [ ] **Factures PDF** conformes à l'exemple (coordonnées, colonnes, HT / TVA 20 % / TTC).
- [ ] **Relances** automatiques et **suspension** au 3ᵉ relance.
- [ ] **Espace admin** opérationnel (supervision, blocages, avoirs, notifications).
- [ ] **Sauvegardes** quotidiennes, rétention 6 mois, accès client.
- [ ] **Quotas** respectés (mail ≤ 5 Mo, boîte ≤ 1 Go, espace client).
- [ ] Site visible en **`https://`** depuis la machine client.
- [ ] Livraison **avant le 25/01/2027** avec l'ensemble des accès requis.

---

## 10. Annexes

### A. Modèle de facture (issu du sujet)

L'exemple fourni impose les règles suivantes :

- **Logo** et coordonnées de l'entreprise en haut ; coordonnées légales en bas.
- Coordonnées du **client**, **date** de la facture.
- **Numéro de référence** de la facture et **référence du client**.
- Colonnes : **Référence**, **Désignation**, **Quantité**, **Prix HT**, **Total HT**.
- Affichage du **Total HT**, de la **TVA (20 %)** et du **Total TTC**.

> [!NOTE]
> Un exemple concret (`IDV-F-2024-046`) accompagne le sujet : il présente des lignes
> d'hébergement (LOCATION 1U / CLUSTER, Serveur s-Classic, INFOGERANCE) avec quantités,
> prix HT, Total HT, TVA 20 % et Total TTC — à reproduire à l'identique à l'écran et en PDF.

### B. Glossaire

| Terme | Définition |
| --- | --- |
| **SAé** | Situation d'Apprentissage et d'Évaluation |
| **MVC** | Modèle – Vue – Contrôleur (architecture logicielle) |
| **SGBD** | Système de Gestion de Base de Données |
| **DD** | Dépôt de nom de Domaine |
| **CA** | Chiffre d'Affaires |
| **Avoir** | Document annulant/rectifiant une facture |
| **rsync** | Outil de synchronisation/sauvegarde de fichiers |
| **VM** | Machine Virtuelle |
| **Provisioning** | Mise en service automatique d'un service |

---

*Cahier des charges — SAé S3.01 « Société de Data Mining » — IUT de Nice, 2026-2027.*
