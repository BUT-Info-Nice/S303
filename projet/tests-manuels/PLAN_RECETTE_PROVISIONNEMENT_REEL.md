# Plan de recette — provisionnement réel après commande

**Référentiel :** CDC §4.3, §4.7, §5 et §7.7/§7.12; `AUDIT_COMPLET_CONFORMITE_CAHIER_DES_CHARGES.md`
**Périmètre :** prouver qu’une commande payée déclenche effectivement la création des ressources sur les VM du laboratoire, et pas seulement l’écriture d’enregistrements en base.
**Statut initial :** prêt à préparer; aucun cas de cette fiche n’est présumé réussi ou exécuté.
**Suite de suivi :** [`SUIVI_PROVISIONNEMENT_REEL.csv`](./SUIVI_PROVISIONNEMENT_REEL.csv)

> **Contrainte d’environnement :** la VM de recette actuelle appartient à l’utilisateur et ne doit pas être utilisée pour exécuter cette suite. Les tests automatisés unitaires/contrat doivent s’exécuter localement dans des répertoires temporaires; les tests de services doivent utiliser des conteneurs jetables isolés. Si une validation système complète exige une VM, utiliser une petite VM jetable **Debian minimal, sans interface graphique ni environnement de bureau**, avec SSH uniquement et les seuls services nécessaires (cible indicative : 2 vCPU, 2 Go RAM, disque 12 Go; ajuster si l’image et les services l’exigent). Ne pas installer d’outils GUI/UX. Cette VM doit être créée spécifiquement pour la campagne et supprimée après sauvegarde des preuves. Ne jamais cibler la VM personnelle, un serveur partagé ou la production. Ne jamais supprimer/modifier `tbtest`, un compte partagé, une base partagée ou des données d’un autre test. Les mots de passe et secrets ne doivent figurer ni dans la fiche, ni dans les captures/journaux. Toute commande système destructive doit cibler une ressource créée par le cas courant, après vérification de son identifiant. En cas de doute, arrêter et marquer le cas **Bloqué**.

## 1. Ce que cette recette doit démontrer

Pour une commande marquée payée dans le scénario de paiement simulé du projet, établir la chaîne de preuve :

1. commande et lignes de commande persistées et reliées au bon client;
2. création physique (ou écart explicite) d’un compte système et de son espace web, avec permissions/quotas;
3. création d’une base et d’un compte SGBD isolés si l’offre le demande;
4. configuration DNS **interne au laboratoire** et VirtualHost Apache correspondant au domaine commandé;
5. boîte mail créée et utilisable pour l’adresse commandée, sans envoyer vers Internet;
6. espace de sauvegarde réservé et tâche quotidienne configurée;
7. identifiants livrés au bon client par un canal sûr, états métier cohérents, absence de doublons;
8. échec partiel traité proprement : aucune commande déclarée entièrement provisionnée si une ressource manque, et procédure de reprise/compensation traçable.

Le paiement bancaire réel, le DNS public/registrar et la délivrabilité Internet ne sont pas visés. « Paiement » signifie ici la confirmation de paiement simulée prévue par le CDC. Le nom `dataminer.sae.fr` est le domaine retenu pour le projet; les noms jetables des essais doivent rester sous un sous-domaine réservé au labo, par exemple `case-<id>.dataminer.sae.fr`, après validation du DNS interne. Ne pas utiliser `webclient.fr` ou `datamining.fr` comme domaine final du projet.

## 2. États normalisés

- **Non exécuté** : pas encore lancé.
- **Réussi** : toutes les assertions du cas sont vérifiées par preuves indépendantes adaptées (application + système lorsque requis).
- **Échoué** : comportement réellement observé contredit le résultat attendu.
- **Bloqué** : prérequis manquant ou risque empêchant l’exécution; inscrire le prérequis et le responsable.
- **Non livré** : la capacité attendue n’existe pas; conserver comme écart au CDC, ne pas simuler un succès.
- **À retester** : correction appliquée, nouvelle exécution nécessaire.

## 3. Préconditions et préparation

Avant les tests :

- [ ] identifier le niveau d’isolation requis par chaque cas : tests locaux en temporaire, conteneur jetable, ou VM clonée jetable;
- [ ] vérifier que l’adresse/hostname de la VM personnelle de recette n’est configurée dans aucun runner ni fichier de test;
- [ ] pour les tests en conteneur, interdire le réseau sortant et ne monter aucun chemin hôte sensible; ne publier aucun port vers le réseau;
- [ ] pour les tests nécessitant systemd, Apache/DNS/SGBD/mail complets, créer une VM clonée/jetable distincte de la VM personnelle et vérifier son identifiant avant exécution;
- [ ] confirmer qu’aucune donnée de production ou ressource partagée n’est accessible depuis le runner;
- [ ] sauvegarder uniquement l’environnement jetable et prouver que sa restauration est possible avant tout essai destructif;
- [ ] créer un client et une session jetables; générer un marqueur unique de campagne;
- [ ] réserver des identifiants de domaine et de ressources sous l’espace de noms de test; vérifier qu’ils n’existent pas déjà;
- [ ] inventorier l’état initial des comptes système, chemins, bases, vhosts, zones DNS, boîtes et jobs planifiés correspondant aux identifiants de test;
- [ ] disposer d’une méthode de nettoyage qui supprime uniquement les ressources explicitement créées par la campagne;
- [ ] avoir des journaux accessibles et horodatés (application, audit, Apache, DNS, SGBD, mail, système);
- [ ] confirmer que les appels de commande utilisent une liste d’arguments sûre, sans concaténation shell d’entrées client;
- [ ] préparer des captures/logs expurgés des secrets.

Si le DNS interne ou un service n’est pas configuré, marquer les cas dépendants **Bloqué** ou **Non livré**; ne pas substituer une résolution publique ni une simulation comme preuve de création réelle.

## 4. Tests fonctionnels et système

### Vague A — commande et orchestration

**PROV-01 — Pré-état et unicité du marqueur (P0)**
Créer un identifiant de campagne unique. Vérifier avant l’achat que le client, la commande, le domaine, login Unix, base, boîte et répertoire correspondants n’existent pas.
**Attendu :** état initial documenté; aucun conflit; toutes les ressources isolées et traçables.

**PROV-02 — Achat payé déclenche le provisioning (P0)**
Depuis l’interface client, commander une offre d’hébergement de recette avec paiement simulé, en demandant les composants prévus. Noter référence, client, montant, lignes et horodatage.
**Attendu :** confirmation claire du paiement simulé; appel d’orchestration traçable; commande et service liés au bon client; aucun faux succès si un provisionneur réel n’a pas tourné.

**PROV-03 — Ressources optionnelles selon offre (P1)**
Commander séparément une offre sans SGBD/mail si le catalogue permet les options, puis une offre qui les inclut.
**Attendu :** seules les ressources demandées sont créées; options absentes ne créent pas de ressources superflues.

**PROV-04 — Idempotence / double soumission (P0)**
Répéter la confirmation de la même commande (double clic/rejeu contrôlé d’une requête autorisée) sans créer une seconde commande.
**Attendu :** une seule ressource par type et commande; réponse stable/idempotente; événements d’audit explicites.

**PROV-05 — Isolation client (P0)**
Avec un second client jetable, tenter d’accéder aux services, paramètres/identifiants, facture ou fichiers du premier via UI/API en changeant les identifiants.
**Attendu :** refus côté serveur; aucune donnée/secret ou opération inter-client.

### Vague B — compte système et espace d’hébergement

**PROV-10 — Compte système réel (P0)**
Après commande, vérifier via outils système en lecture seule le compte Unix dédié et son UID/home; rapprocher l’ID au registre d’allocation de l’application.
**Attendu :** compte isolé non privilégié, home exact; aucun shell privilégié; pas de collision avec utilisateurs existants. Si absent, **Non livré/Échoué**, pas « Réussi » sur la seule ligne SQL.

**PROV-11 — Permissions et isolation du home (P0)**
Vérifier propriétaire, permissions et impossibilité pour un autre client d’écrire/lire les fichiers privés. Tester avec comptes de recette distincts.
**Attendu :** accès minimal; pas de traversée vers homes voisins ni vers secrets/configuration serveur.

**PROV-12 — Quota espace web (P1)**
Comparer quota de l’offre, quota appliqué au système de fichiers et usage initial. Sur un quota de test faible, tenter de dépasser le quota uniquement dans le home jetable.
**Attendu :** quota effectif, dépassement refusé, autres clients inchangés, alerte/état intelligible. Nettoyer le fichier de remplissage.

**PROV-13 — Accès SFTP/SSH limité (P1)**
Tester les identifiants de recette avec un client SFTP; vérifier le répertoire de départ et l’absence de shell/élévation non autorisés selon le modèle prévu.
**Attendu :** accès uniquement à l’espace du client, dépôt/récupération contrôlés, aucun accès aux autres espaces.

### Vague C — base SGBD

**PROV-20 — Base et utilisateur SGBD réels (P0 si inclus)**
Vérifier dans le SGBD de recette la présence d’une base et d’un utilisateur dédiés; ouvrir une connexion avec les identifiants remis au client et créer/lire/supprimer une table de test.
**Attendu :** ressource physique créée, privilèges limités à la base affectée; pas de privilèges globaux ni collision. Une métadonnée `services` seule ne suffit pas.

**PROV-21 — Secret SGBD (P0)**
Vérifier que le secret n’est pas affiché aux autres clients, absent des réponses publiques/logs, stocké de façon appropriée et transmissible une seule fois par canal protégé. Ne pas inscrire sa valeur dans le suivi.
**Attendu :** secret non divulgué; rotation/réinitialisation documentée.

**PROV-22 — Absence d’option SGBD (P1)**
Commander une offre sans SGBD.
**Attendu :** aucune base/utilisateur n’est créé et aucun identifiant de base n’est communiqué.

### Vague D — DNS interne et Apache

**PROV-30 — Enregistrement DNS interne (P0)**
Vérifier la zone DNS du laboratoire et interroger le résolveur interne depuis le client. Comparer le résultat à l’adresse de la VM cible.
**Attendu :** enregistrement créé pour le domaine commandé, réponse attendue depuis le DNS interne; aucune dépendance à DNS public ou registrar.

**PROV-31 — Apache VirtualHost actif (P0)**
Contrôler la configuration activée par les outils Apache, sa syntaxe, le ServerName/Alias et le DocumentRoot du home jetable. Faire un appel HTTP/HTTPS avec Host/SNI correspondant depuis la VM de recette.
**Attendu :** configuration valide, site de ce client servi, aucun autre vhost modifié; aucune page par défaut/du voisin.

**PROV-32 — Contenu d’épreuve / routage (P1)**
Déposer dans le seul espace jetable un fichier marqueur non sensible, puis le demander au domaine interne.
**Attendu :** marqueur exact servi par le bon vhost; même URL ne révèle pas le marqueur d’un autre client.

**PROV-33 — Domaine invalide ou conflit (P0)**
En environnement isolé, soumettre un nom mal formé ou déjà alloué.
**Attendu :** rejet avant mutation; aucun fichier Apache/DNS partiel ni commande créée.

### Vague E — messagerie provisionnée

**PROV-40 — Création de boîte dédiée (P0 si incluse)**
Utiliser le formulaire de gestion de boîte associé au service client; vérifier compte dans le backend mail du labo, puis authentifier avec l’identifiant de recette via IMAP/TLS et SMTP submission/TLS.
**Attendu :** boîte réellement utilisable, adressée sous le domaine de test retenu; aucune création de compte système partagé non isolée.

**PROV-41 — Réception/envoi local sans Internet (P0)**
Envoyer un message avec marqueur unique entre boîtes de recette locales; lire en IMAP. Couper/éviter toute route vers Internet pour ce test.
**Attendu :** livraison locale unique et contenu retrouvé; pas de relais externe.

**PROV-42 — Quota boîte (P1)**
Vérifier quota attribué (CDC 1 Go) côté serveur et tester dépassement avec données jetables ou environnement simulé isolé.
**Attendu :** quota réellement appliqué et dépassement refusé sans altérer les autres boîtes. Ne pas remplir une boîte partagée.

**PROV-43 — Suppression/blocage ciblés (P1)**
Bloquer puis supprimer uniquement la boîte créée par ce cas.
**Attendu :** authentification/refus et état cohérents; aucun effet sur `tbtest` ni autre compte; audit conservé sans secret.

### Vague F — sauvegarde, états et reprise

**PROV-50 — Espace backup réservé (P0)**
Vérifier répertoire/volume isolé attribué au client, propriété/permissions, capacité enregistrée et chemin non devinable/exposé à un autre client.
**Attendu :** espace physique ou logique effectivement réservé, pas seulement un champ DB.

**PROV-51 — Tâche quotidienne configurée et exécutable (P0)**
Inspecter l’ordonnanceur réel (cron/systemd timer) et exécuter une sauvegarde immédiate contrôlée pour le client jetable.
**Attendu :** tâche liée au service, résultat/log vérifiable, dernière exécution visible; aucune donnée hors périmètre incluse.

**PROV-52 — Vérification restauration (P0)**
Restaurer un fichier marqueur dans une destination jetable différente; comparer contenu et permissions.
**Attendu :** restauration lisible et isolée, procédure documentée; ne jamais restaurer par-dessus les données d’un autre client.

**PROV-53 — État métier concordant (P0)**
Comparer commande, facture, service et état de provisioning à l’état système pour chaque ressource.
**Attendu :** état « provisionné/actif » uniquement si les composants requis existent; échec/partiel explicite sinon.

**PROV-54 — Échec à chaque étape / reprise (P0)**
Sur environnement jetable et avec injection de faute contrôlée, interrompre une étape après création d’une ressource (compte, DB, DNS/Apache, mail, backup). Rejouer après correction.
**Attendu :** aucun état mensonger; ressources partielles compensées ou conservées avec statut de reprise explicite; reprise idempotente, pas de doublon ni suppression d’une ressource préexistante.

### Vague G — nettoyage et preuve

**PROV-60 — Nettoyage strictement ciblé (P0)**
À la fin, inventorier les ressources créées par la campagne, puis les supprimer uniquement via procédure de nettoyage de recette.
**Attendu :** aucune ressource jetable restante; ressources préexistantes intactes; compte `tbtest` inchangé.

**PROV-61 — Preuves et reproductibilité (P1)**
Archiver sorties expurgées, captures, commit, horodatage UTC, VM et versions; lier chaque preuve à un ID de cas.
**Attendu :** un tiers peut vérifier le résultat sans secret ni accès non autorisé.

## 5. Critères de sortie / acceptation

Le provisionnement réel n’est accepté que si tous les cas P0 applicables sont réussis avec preuves système indépendantes de l’API/DB. Tout cas P0 **Non livré**, **Échoué** ou **Bloqué** empêche la déclaration de conformité complète. Les cas optionnels non sélectionnés doivent être justifiés par l’offre et le CDC. Aucun résultat de test mock, fixture, entrée de base seule ou documentation cible ne vaut preuve d’une ressource physique.

## 6. Modèle d’anomalie

Pour chaque échec : ID du cas, commit, VM, horodatage, préconditions, commande/étapes exactes expurgées, résultat attendu/réel, ressource isolée concernée, niveau de risque, preuve, nettoyage réalisé, ticket/correctif et retest. Ne jamais joindre mot de passe, clé privée, jeton ou dump avec données personnelles.
