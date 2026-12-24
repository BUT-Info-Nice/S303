# To-do complète — rapport de SAÉ DataMining

> **Document de pilotage, à mettre à jour pendant la rédaction.** Les cases `[x]` signifient uniquement que le document ou la preuve correspondante a été reçu(e)/préparé(e), pas qu’elle a été validée par l’enseignant ni qu’une fonctionnalité a passé sa recette.

## 0. Vérifications prioritaires avant rédaction

- [x] Aucun barème individuel distinct ne sera fourni. Construire le rapport à partir du sujet transmis, des exigences écrites, des critères d’acceptation et des preuves de tests; ne pas inventer de critères prétendument donnés par l’enseignant.
- [x] L’utilisateur confirme que la dernière consigne reçue est **SAÉ S3.03**. Utiliser S3.03 dans le rapport et les légendes. Le PDF de sujet présent dans le dépôt porte l’ancien numéro S3.01 : signaler cette différence de version dans les références internes du projet si utile, sans bloquer le rapport sur une nouvelle confirmation.
- [x] Périmètre confirmé : traiter le projet complet, application et infrastructure (VM/Guacamole, messagerie, sauvegarde comprises); distinguer dans le rapport les composants livrés, simulés et les limites de labo.
- [x] Travail individuel : il n’y a pas de répartition d’équipe. Décrire le travail et les contributions au singulier; ajouter seulement le nom, groupe et encadrement réellement requis.
- [x] Référence d’analyse du dépôt fixée par l’historique Git : branche `arena/4e26e35f-s303`, HEAD `15263d8` (24/12/2026). Pour chaque recette, conserver sa date et son environnement tels qu’inscrits dans `MATRICE_EXECUTION.csv`; le commit réellement déployé sur serveur n’est pas toujours consigné et ne doit pas être assimilé automatiquement au HEAD. Captures de commande datées du 24/12/2026.
- [x] L’utilisateur confirme que les coordonnées personnelles visibles dans les captures lui appartiennent et accepte leur présence. Éviter toutefois d’exposer des secrets d’accès, cookies ou données appartenant à des tiers.

## 1. État des preuves déjà reçues

### Captures du site et parcours

| Preuve | Reçue | À vérifier / compléter |
|---|---:|---|
| Accueil pleine page (`accueil.png`) | [x] | Vérifier lisibilité, contenu dynamique chargé et cohérence du numéro de SAÉ dans le pied de page. |
| Catalogue (`offres-3.png`) | [x] | Vérifier les tarifs affichés face au cahier des charges. |
| Serveurs (`serveurs-2.png`) | [x] | Vérifier que ressources et prix correspondent aux données/API réellement servies. |
| Domaines (`domaines-2.png`) | [x] | Il s’agit de la page domaine/courriel; compléter par un résultat réel de vérification de disponibilité si cette fonctionnalité doit être démontrée. |
| Documentation (`documentation.png`) | [x] | Peut illustrer l’aide utilisateur; ne remplace pas la documentation technique du rapport. |
| Contact (`contact-3.png`) | [x] | Noter les limites visibles (formulaire indisponible si encore le cas). |
| Connexion (`connexion.png`) | [x] | Capture du formulaire, pas une preuve de connexion réussie. |
| Inscription (`inscription.png`) | [x] | Capture du formulaire, pas une preuve de création de compte réussie. |
| Tableau de bord client (`espace-client-tableau-de-bord.png`) | [x] | Vérifier que les données sont de démonstration et documenter le compte utilisé sans mettre le mot de passe. |
| Vue synthèse (`espace-client-overview.png`) | [x] | Vérifier les données et ne pas présenter les chiffres de démo comme des données de production. |
| Services (`espace-client-services.png`) | [x] | Vérifier les statuts et mentionner s’ils proviennent de fixtures/données de démo. |
| Factures (`espace-client-invoices.png`) | [x] | Masquer les informations personnelles si elles ne sont pas fictives. |
| Notifications (`espace-client-notifications.png`) | [x] | Capture avec état vide; si pertinent, ajouter une notification de test fictive pour montrer l’état rempli. |
| Paramètres client (`espace-client-settings.png`) | [x] | Vérifier qu’aucune coordonnée personnelle n’est affichée. |
| Panier vide (`commande-panier-vide.png`) | [x] | État vide utile en annexe ou pour le test de refus. |
| Panier rempli (`commande-panier-rempli.png`) | [x] | Capture montre une offre, quantité et total HT. Ajouter une légende expliquant la valeur démonstrative. |
| Devis (`commande-devis.png`) | [x] | Capture utile; vérifier HT/TVA/TTC face au calcul attendu. |
| Résultat de commande final | [x] | Captures et PDF sauvegardés dans `projet/tests-manuels/captures-rapport/recu-2026-12-24/03-commande/` et `02-espace-client/`. Résultat visible : commande `DM-F08260DB` provisionnée, service **Espace web HW-S** actif, facture `F-2026-0002` payée à **6,00 € TTC**. |
| Détail/choix d’une offre dans le parcours | [ ] | Point visuel facultatif à compléter si tu veux illustrer le clic catalogue → panier; la sélection/CTA est déjà couverte par les tests catalogue, et les captures de panier/devis/commande existent. |
| PDF facture (`exemple-facture.pdf`, `facture-apres-commande.pdf`) | [x] | Le PDF après commande est reçu. Vérifier son rendu final, la référence `F-2026-0002`, les lignes, les montants HT/TVA 20 %/TTC et le rapprochement avec la facture visible dans l’espace client. |
| Console admin — synthèse, clients, services, catalogue, paiements, avoirs, notifications, campagnes, BDD, audit, impayés | [x] | 11 captures par section reçues et sauvegardées dans `projet/tests-manuels/captures-rapport/recu-2026-12-24/04-administration/`. Elles sont distinctes et bien cadrées. L’utilisateur confirme que les coordonnées visibles lui appartiennent et accepte leur présence; vérifier seulement qu’aucune donnée de tiers ou secret d’accès ne figure dans les figures retenues. Distinguer fonctions actives, simulations locales et données de démonstration. |
| URLs / titres / date de capture (`manifest.json`) | [x] | Conserver en annexe ou en registre de preuves; ne pas prétendre que la barre d’adresse figure sur les captures pleine page. |
| Sorties terminal de configuration/exécution (`PREUVES_TERMINAL.md`) | [ ] | Le générateur exécute les tests Python provisioning unitaires/dry-run et des contrôles réseau en lecture seule (interfaces/routes, ping IP/Tailscale, DNS, GET HTTP accueil/API); il rend stdout/stderr + code retour. Les configurations sont des liens directs, jamais un `cat` rejoué. Cible par défaut du serveur : `100.64.0.4`, surcharge `SAE_SERVER_IP`; URL `SAE_BASE_URL`. Captures à produire sur la VM cliente; ne pas transformer la matrice CSV en exécution terminal. |

**Comptage des pièces reçues :** 30 fichiers sur les deux envois annoncés (captures PNG, PDF et manifeste). Faire l’inventaire final du dossier transféré sur le laptop; éviter de joindre deux fois les mêmes images.

### Preuves à compléter par capture, sortie ou document

- [ ] Capture d’un parcours d’erreur/refus utile (ex. panier vide, authentification refusée ou validation de saisie) et explication du résultat attendu/réel.
- [ ] Résumé des tests automatiques réellement exécutés : commande exacte, environnement, date, résultat, nombre de tests réussis/échoués/ignorés, code de retour. Ne pas confondre tests d’interface avec tests de l’API ou intégration.
- [x] Matrice de couverture initiale créée dans [`MATRICE_COUVERTURE_RAPPORT.md`](./MATRICE_COUVERTURE_RAPPORT.md), en rapprochant code, tests, preuves et limites. La matrice détaillée des résultats reste [`MATRICE_EXECUTION.csv`](./MATRICE_EXECUTION.csv); ses statuts rapportés ne signifient pas que toute la suite a été rejouée sur HEAD.
- [ ] Diagramme d’architecture réellement observée (navigateur/client, front, API PHP MVC, base, services/hôtes, réseau). Séparer le déployé du prévu.
- [ ] Diagramme de données (MCD/MLD/ERD) actualisé à partir du schéma effectivement livré.
- [ ] Arborescence MVC concise et à jour : contrôleurs, modèles, vues, routeur, configuration, migrations et tests.
- [ ] Deux extraits de code courts au maximum pour les fonctions centrales, avec chemin du fichier, rôle, décision, test lié. Préférer du texte sélectionnable au screenshot de code.
- [ ] Preuve sûre de déploiement/provisionnement uniquement si cette action a été testée sur un environnement jetable; expurger les identifiants, clés et journaux contenant des secrets.
- [ ] Preuve DNS, HTTP(S), SSH/SFTP, base, mail et sauvegarde/restauration si ces services font partie des critères et ont été vérifiés; pour chaque preuve, inscrire commande, résultat attendu, résultat réel et limite.
- [ ] État d’accessibilité et responsive si demandé : vues desktop/mobile utiles et tests associés.

## 2. Structure proposée du rapport

### Pages liminaires

- [ ] Couverture : intitulé conforme à la dernière consigne (**SAÉ S3.03**), année, nom de l’étudiant, établissement, encadrant et date selon ce qui est réellement requis.
- [ ] Résumé exécutif (problème, solution, résultat vérifié, limites) et mots-clés, si attendus.
- [ ] Remerciements uniquement si pertinents et demandés.
- [ ] Sommaire automatique, liste des figures/tableaux, glossaire des acronymes.

### 1 — Introduction et contexte

- [ ] Présenter la commande pédagogique et le contexte de la société d’hébergement fictive.
- [ ] Reformuler le problème utilisateur et les objectifs, sans recopier le cahier des charges mot à mot.
- [ ] Définir le périmètre, exclusions explicites (paiement réel, registrar réel, mail externe, etc. selon le sujet) et hypothèses.
- [ ] Présenter la méthode de travail, les livrables et la façon dont le rapport est organisé.

### 2 — Besoins, exigences et critères d’acceptation

- [ ] Identifier les acteurs (client, administrateur, opérateur) et leurs objectifs.
- [ ] Synthétiser les parcours principaux : offre → panier → devis → commande/paiement simulé → service/facture; gestion client; gestion admin.
- [x] Première matrice de traçabilité créée : [`MATRICE_TRACABILITE_CAHIER_DES_CHARGES.csv`](./MATRICE_TRACABILITE_CAHIER_DES_CHARGES.csv), exigences → code → tests/preuves → état/écart. La convertir en synthèse lisible dans le rapport et y ajouter les numéros définitifs de figures.
- [ ] Distinguer impératifs fonctionnels, contraintes techniques et exigences non fonctionnelles (sécurité, disponibilité, quotas, qualité).
- [ ] Lister les écarts / exigences non livrées sans les masquer.

### 3 — Organisation et conduite du projet

- [ ] Décrire le planning prévu puis le déroulement réel, jalons, retards et réajustements.
- [x] Travail individuel : aucune répartition des tâches d’équipe à présenter. Expliquer l’organisation personnelle réellement utilisée.
- [ ] Expliquer l’organisation des versions, revues, branches, tickets et intégration réellement utilisées.
- [x] Difficultés extraites des commits correctifs : [`HISTORIQUE_PROBLEMES_GIT.md`](./HISTORIQUE_PROBLEMES_GIT.md) présente C, son parent C−1, la date Git et le défaut déduit. En sélectionner 4–6 pour le récit et relier chaque correction à son test non-régression réellement consigné.
- [x] Rédiger le bilan au singulier et attribuer le travail à l’étudiant seul.

### 4 — Conception et architecture

- [x] 11 sources PlantUML `.uml` conservées dans `projet/tests-manuels/uml/` et 11 exports PNG intégrés dans `projet/tests-manuels/uml/png/` puis dans [`DIAGRAMMES_UML.md`](../../cahier-des-charges/docs/DIAGRAMMES_UML.md). Les PNG proviennent du rendu local PlantUML fourni, après correction des figures 03, 06, 07 et 11.
- [ ] Justifier dans le texte le MVC maison sans framework, avec ses exceptions réelles (SQL/orchestration dans certaines routes/contrôleurs).
- [x] Frontières navigateur / templates PHP / API JSON / services / base représentées dans `uml/03-composants-mvc.uml`.
- [ ] Décrire dans le texte les principales routes et contrôleurs, le modèle de session et le flux CSRF sans révéler de valeurs de jeton.
- [x] Première vue du modèle de données et relations dans `uml/06-modele-donnees.uml` et `uml/09-extensions-schema.uml`; vérifier les contraintes contre migrations et versions retenues.
- [ ] Justifier les choix techniques majeurs par critères, alternatives et compromis (pas par simple liste de technologies).

### 5 — Réalisation et parcours fonctionnels

- [ ] Site public : accueil, offres, serveurs, domaines, documentation, navigation.
- [ ] Inscription et connexion; préciser la sécurité d’authentification mise en place et les limites.
- [ ] Panier/devis : règles de calcul HT, TVA, TTC, validation et conservation du panier.
- [ ] Commandes et paiement : décrire le paiement **simulé** si tel est le cas; présenter la confirmation seulement si elle a été réellement exécutée.
- [ ] Provisionnement : expliquer la chaîne déclenchée, son mode réel/simulé et les protections; ne pas affirmer un déploiement automatique sans preuve.
- [ ] Espace client : services, commandes, factures, notifications et réglages livrés.
- [ ] Facturation PDF : génération, stockage, téléchargement et correspondance au modèle du sujet.
- [ ] Administration : synthèse, gestion des services/offres, factures/paiements, avoirs, notifications, signalements et audit; noter chaque limite/simulation.
- [ ] Illustrer les parcours avec figures numérotées, légendes, renvois au texte et données de démonstration expurgées.

### 6 — Infrastructure, déploiement et sécurité (selon périmètre validé)

- [ ] Décrire les deux VM, leurs rôles et leur relation réseau, si requis.
- [ ] Décrire installation/déploiement serveur et client; donner versions pertinentes et configuration non secrète.
- [ ] Documenter DNS, HTTP/HTTPS et les noms utilisés; noter que `dataminer.sae.fr` a nécessité une résolution locale sur la VM cliente si ce fait est utile à la reproductibilité.
- [ ] Documenter Tailscale comme accès réseau privé si utilisé; ne jamais publier clés, QR codes, tokens, fichiers d’authentification ni `tailscale status` complet.
- [ ] Traiter sessions, hachage de mots de passe, CSRF, validation, contrôle d’accès, erreurs, en-têtes et journaux selon les tests réellement faits.
- [ ] Décrire sauvegarde et restauration avec fréquence/rétention uniquement selon preuves. Expliquer limites et résultats observés.
- [ ] Guacamole : le mentionner uniquement comme outil d’accès distant à l’environnement de travail, pas comme fonctionnalité métier ni preuve de sécurité du produit. Ne pas montrer secrets/cookies.

### 7 — Validation, tests et résultats

- [ ] Décrire stratégie et environnement de test; préciser commit/version, date, navigateur, jeu de données, base isolée ou partagée.
- [ ] Résumer les tests unitaires, contrats API, intégration, navigateur et recette manuelle séparément.
- [ ] Montrer le résultat de la suite exécutée avec les nombres exacts et les échecs éventuels.
- [ ] Donner une matrice de couverture exigence → scénario → résultat → preuve.
- [ ] Détailler quelques cas représentatifs : nominal, erreur, sécurité/autorisation, PDF ou provisioning si prouvé.
- [ ] Distinguer résultat simulé (fixtures, mocked API, jeu de démonstration) d’un résultat exercé contre le vrai backend/service.
- [ ] Documenter bugs connus, tests bloqués, non exécutés, limites de l’environnement et risques résiduels.

### 8 — Bilan et recul critique

- [ ] Évaluer les objectifs initiaux avec faits et indicateurs, pas seulement « tout fonctionne ».
- [ ] Résumer ce qui est terminé, partiel, simulé, non livré et non testé.
- [ ] Expliquer les apprentissages techniques et organisationnels de chaque membre, individuellement si demandé.
- [ ] Proposer des améliorations futures classées par priorité et faisabilité.
- [ ] Mentionner limites connues : services externes simulés, environnement de labo, données de démo, certificat local, absence de registrar/paiement réels, selon la situation réelle.

### Conclusion

- [ ] Répondre explicitement à la problématique.
- [ ] Résumer les livrables et résultats prouvés.
- [ ] Donner une perspective réaliste, sans annoncer comme réalisé ce qui reste à faire.

### Références et annexes

- [ ] Référencer sujet, documentation officielle des technologies et ressources réellement consultées avec auteur/titre/date/URL et date d’accès selon la norme demandée.
- [ ] Annexes : cahier des charges détaillé ou matrice de traçabilité, diagrammes détaillés, commandes reproductibles non secrètes, résultats complets de tests, matrice manuelle, inventaire des figures et notices.
- [ ] Éviter de placer en annexe des identifiants, mots de passe, tokens, cookies, clés privées, données clients ou dumps complets.
- [ ] Garder la narration principale sélective; ne pas gonfler le nombre de pages par répétition des captures ou de code.

## 3. Contrôle qualité final du rapport

- [ ] Chaque affirmation importante a une preuve, une référence ou est explicitement présentée comme objectif/proposition.
- [ ] Chaque capture a numéro, titre, date/version et commentaire sur ce qu’elle démontre; elle est lisible à l’échelle d’impression.
- [ ] Les figures sont appelées dans le texte; les copies répétées/états redondants sont retirés.
- [ ] Toutes les captures ont été relues pour repérer e-mails, adresses, noms, données comptables, cookies, jetons et URL privées; anonymiser si besoin.
- [ ] Totaux/prix, TVA, statuts et intitulés sont cohérents avec le sujet et la version testée.
- [ ] Les différences entre S3.01/S3.03 et toute autre incohérence de titre ont été réglées avec l’enseignant.
- [ ] Orthographe, typographie, pagination, liens, références, légendes, sommaire et export PDF vérifiés.
- [ ] Une personne extérieure au projet peut suivre le raisonnement et reproduire les tests clés à partir des annexes.
- [ ] Le PDF final est ouvert et relu après export; le nom du fichier respecte la consigne.

## 4. Sources de travail à exploiter

- Sujet de référence du dépôt : `uploads/ProjetSocieteDataMining-2026-2027.pdf`.
- Cahier des charges rédigé pour le projet : `cahier-des-charges/Cahier_des_charges_SAE_S3.01_DataMining.md`.
- Documentation du produit et API : `projet/README.md`, `projet/DOC.md`, `projet/GUIDE_COMPLET_DES_PAGES.md`.
- Architecture, données et conception : `cahier-des-charges/docs/ARCHITECTURE.md`, `BASE_DE_DONNEES.md`, `DIAGRAMMES_UML.md`, `STACK.md`.
- Sécurité et confidentialité : `projet/SECURITE_CYBERSECURITE.md`, `projet/RGPD_DONNEES_PERSONNELLES.md`.
- Scénarios et parcours : `projet/PARCOURS_UTILISATEURS.md`, `projet/SCENARIOS_UTILISATEURS.md`, `projet/CAS_UTILISATION_GARANTIS.md`.
- Tests, couverture et campagne : `projet/tests-manuels/PLAN_TESTS_MANUELS.md`, `MATRICE_EXECUTION.csv`, `MATRICE_TRACABILITE_CAHIER_DES_CHARGES.csv`, `MATRICE_COUVERTURE_RAPPORT.md`, `HISTORIQUE_PROBLEMES_GIT.md`, `SUIVI_CAMPAGNE_2026-12-11.md`, suites `tests/`.
- Diagrammes as-built : sources PlantUML `.uml` dans `projet/tests-manuels/uml/`; les images se génèrent avec PlantUML Java après installation de Java et du JAR PlantUML.
- Infrastructure, si dans le périmètre : `projet/TAILSCALE.md`, les rapports de validation/incidents et recettes dans `cahier-des-charges/docs/` et `projet/tests-manuels/`.
- Exemples personnels reçus : `rapport_sae203.pdf` et `RAPPORT.pdf` (modèles de structure uniquement; ne pas reprendre leur contenu comme fait du présent projet).
- Captures reçues : sous-dossier horodaté `projet/tests-manuels/captures-rapport/2026-12-24_195717/` sur la VM `vbox`; manifeste associé.

## 5. Prochaine action

1. Rédiger le rapport à partir du périmètre complet confirmé et de la référence d’analyse Git; ne pas bloquer sur un barème distinct ni redemander les décisions déjà prises.
2. Utiliser `MATRICE_COUVERTURE_RAPPORT.md` et `MATRICE_TRACABILITE_CAHIER_DES_CHARGES.csv` comme base; intégrer au rapport une version lisible de la traçabilité exigence → fonction → test → preuve/figure → statut/limite.
3. Décrire les tests avec leur environnement/date/source tels que rapportés; ne pas assimiler automatiquement les tests antérieurs au HEAD ni les tests UI à API simulée à des E2E réels.
4. Produire les diagrammes architecture/données, synthèse MVC, figures numérotées et légendes; terminer par la relecture et l’export PDF.
