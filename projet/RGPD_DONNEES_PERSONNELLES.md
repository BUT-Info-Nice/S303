# RGPD et respect des données personnelles — état du projet

> **Projet :** SAÉ S3.01 — Société de Data Mining<br>
> **Date de l’analyse :** 11 décembre 2026<br>
> **Périmètre :** code et documents présents dans le dépôt ; aucun serveur ou compte de production n’a été inspecté.<br>
> **Statut :** inventaire technique et plan de conformité à compléter — **ce document n’est ni un avis juridique, ni une déclaration de conformité RGPD**.

## Synthèse

Le backend sait traiter des données liées à un compte client, à une session, à des commandes, à des services, à des noms de domaine et à des factures. Le front comprend une connexion, un espace client, une recherche et une vérification de nom de domaine. Le schéma SQL de démonstration contient un compte et des données synthétiques. Le code ne fournit cependant pas de parcours d’inscription, de modification de profil, d’export ou de suppression de compte.

Des protections utiles sont déjà visibles : le mot de passe n’est pas renvoyé dans les réponses de connexion/tableau de bord, la vérification de connexion passe par `password_verify()`, les mutations vérifient un jeton CSRF, les valeurs SQL sont principalement paramétrées, plusieurs lectures sont limitées au client connecté, et le cookie de session est configuré `HttpOnly`/`SameSite=Lax` avec `Secure` lorsque PHP détecte HTTPS. Ces mécanismes sont **des éléments techniques**, pas une preuve de conformité juridique ni de réussite des tests.

Les principales lacunes à traiter avant toute utilisation de données réelles sont : identifier le responsable de traitement et les sous-traitants ; écrire une notice de confidentialité et un registre de traitement ; définir les durées de conservation ; prévoir les demandes d’accès, rectification, effacement, limitation et portabilité ; contrôler les accès administratifs ; minimiser les informations en session ; retirer les valeurs de démonstration/secrets de repli ; vérifier les cookies derrière HTTPS ; encadrer les sauvegardes, journaux et éventuels transferts.

> **Conclusion prudente :** le dépôt montre quelques mesures de protection et une base de démonstration, mais ne contient pas le dispositif de gouvernance et de droits nécessaire pour conclure « conforme RGPD ». Aucune donnée de production, sauvegarde réelle ou journal d’un serveur en exploitation n’a été vérifié.

---

## 1. Rôles et limites de l’analyse

Le RGPD s’applique lorsqu’un traitement de données à caractère personnel est réalisé dans son champ. Une adresse e-mail, un nom, une adresse IP, un identifiant de session, une facture rattachée à une personne ou un nom de domaine lié à un compte peuvent être des données personnelles. Un hash de mot de passe n’est pas le mot de passe en clair, mais il reste une donnée liée au compte et doit être protégé.

Le **responsable du traitement** est l’organisme qui décide des finalités et des moyens essentiels ; le développeur, l’étudiant ou l’hébergeur n’est pas automatiquement ce responsable du seul fait qu’il écrit ou héberge le logiciel. Si un prestataire traite les données sur instruction d’un organisme, il peut être sous-traitant. Les rôles réels dépendent des contrats, de l’usage et de l’organisation.

Le dépôt ne permet pas d’établir :

- l’identité juridique de l’organisme responsable, ses coordonnées ou son DPO ;
- si l’instance utilisée est une VM de TP locale, un serveur de l’IUT ou un hébergement externe au moment où de vraies personnes l’utilisent ;
- les contrats, mesures de sécurité et lieux de traitement des fournisseurs ;
- les données présentes sur une base, un disque, un serveur mail ou des sauvegardes actuellement en fonctionnement.

Ces décisions doivent être prises par l’organisme responsable, avec son DPO/conseil juridique si nécessaire. Les bases légales ci-dessous sont des **pistes à valider**, pas des choix juridiques arrêtés par le code.

---

## 2. Inventaire des données déduit du dépôt

### 2.1 Données applicatives

| Domaine | Données et emplacement observés | Finalité technique actuelle | Base légale envisageable si le service est réel | État / précaution |
| --- | --- | --- | --- | --- |
| **Compte client** | `clients`: identifiant, nom, e-mail, hash de mot de passe, téléphone facultatif, adresse facultative, indicateur actif, date de création. | Connexion, rattachement des commandes, affichage de l’espace client. | Contrat ou mesures précontractuelles à la demande de la personne, art. 6(1)(b), pour les champs nécessaires ; minimiser les autres champs. | Pas de route d’inscription ou de mise à jour du profil repérée. Le téléphone et l’adresse sont prévus en base et affichés dans le dashboard, mais leur nécessité métier et leur période de conservation ne sont pas documentées. |
| **Identifiants de connexion** | E-mail et mot de passe reçu par `POST /api/auth/login`; seul le champ `mot_de_passe` stocké en base est un hash de démonstration. | Authentifier le compte. | Art. 6(1)(b) pour la connexion au service ; sécurité pouvant relever d’un intérêt légitime documenté. | `Client::verifyPassword()` utilise `password_verify()`. Aucun flux de création/modification de mot de passe qui appliquerait `password_hash()` n’a été repéré. Le compte de démonstration, ses identifiants et son hash sont présents dans le dépôt : ne jamais les réutiliser pour un vrai client. |
| **Session et panier** | Cookie de session PHP ; `$_SESSION['client']`, jeton CSRF et panier (`offre_id`, quantité, prix et options). Le client complet renvoyé par `SELECT *` est actuellement placé en session. | Maintenir l’authentification, empêcher les mutations CSRF, mémoriser un panier. | Nécessité du service demandé / contrat, sous réserve des règles applicables aux traceurs et de l’information fournie. | Le hash `mot_de_passe` peut se retrouver dans la session serveur parce que `Auth::login($client)` stocke tout le tableau. Ne conserver en session qu’un identifiant et les attributs strictement nécessaires. Le cookie a une durée navigateur de session ; la durée serveur dépend de la configuration PHP et n’est pas fixée par l’application. |
| **Limitation des tentatives de connexion** | Fichiers JSON sous `back/storage/rate-limits/` avec compteur et horodatage ; le nom de fichier est un SHA-256 de la clé normalisée `login:<e-mail>`. | Limiter à cinq tentatives par fenêtre de dix minutes et réinitialiser après connexion réussie. | Intérêt légitime de sécurité, à documenter et équilibrer avec les droits. | L’e-mail n’est pas écrit en clair dans le nom de fichier, mais son hash reste une donnée pseudonymisée, pas une anonymisation garantie. La fenêtre de dix minutes réinitialise le compteur ; aucun nettoyage périodique des fichiers expirés n’a été repéré. |
| **Commandes et lignes** | `commandes`: client, référence, totaux HT/TTC, statut et date. `commande_lignes`: offre, quantité, prix et options en texte/JSON. | Constituer et consulter les achats. | Art. 6(1)(b) pour exécuter la commande ; art. 6(1)(c) pour les justificatifs comptables soumis à une obligation légale, à distinguer du reste du compte. | Le paiement est **simulé** dans `OrderController`; aucune carte ou donnée de paiement n’est collectée par ce parcours. Les options envoyées par le navigateur doivent rester limitées aux données nécessaires à l’offre. |
| **Services et domaines** | `services`: offre, nom, état, échéance, ressources JSON. `domaines`: nom, extension, client, état et échéance. | Montrer les services et, dans le modèle cible, rattacher une commande aux ressources d’hébergement. | Art. 6(1)(b) pour fournir le service ; éventuelle obligation réglementaire à analyser selon le service réellement proposé. | Un domaine peut identifier une personne ou révéler une activité lorsqu’il est rattaché à un compte. `Provisionner.php` écrit actuellement des enregistrements de service en base ; l’exécution de commandes système est commentée et simulée. |
| **Factures et PDF** | `factures`: client, référence/numéro, commande facultative, montants, dates, état, compteur de rappels et chemin PDF. Le PDF généré contient notamment le nom et l’e-mail du client, le numéro et les montants. Fichiers sous `INVOICE_DIR`. | Produire et consulter une facture. | Art. 6(1)(b) pour la facturation du contrat et art. 6(1)(c) pour les pièces devant être conservées au titre des obligations comptables/fiscales. | Le détail `facture_lignes` (libellé de service, quantité, prix, période) ne contient pas de donnée personnelle supplémentaire. Le PDF ne contient pas actuellement l’adresse client dans le générateur inspecté. En France, les pièces comptables justificatives sont en principe conservées dix ans (Code de commerce, art. L.123-22) ; faire valider le périmètre, le point de départ et les autres règles applicables par l’organisme/comptable. |
| **Recherche du site** | La requête de recherche `q` est envoyée à `GET /api/search`; les résultats viennent de `pages_recherche`. | Trouver des pages du site. | Pas nécessairement de traitement individualisé dans la logique métier ; les journaux d’accès peuvent toutefois enregistrer la requête. | Aucun historique de recherche côté application n’a été repéré. Le format `combined` du journal Apache peut inclure la ligne de requête (donc query string), l’adresse IP, le référent et le user-agent : vérifier le format réellement installé et éviter les données personnelles dans les paramètres URL. |
| **Préférence d’affichage** | `localStorage['dm-theme']` conserve le thème clair/sombre dans le navigateur. | Mémoriser un choix d’interface sur le terminal. | À qualifier selon la finalité et les règles françaises/ePrivacy relatives à l’écriture/lecture sur le terminal. | Le code inspecté n’envoie pas cette valeur au backend et aucun outil d’analytique/traceur tiers n’a été trouvé dans les ressources front référencées. Cela ne remplace pas un contrôle réseau du déploiement réel. |
| **Support** | `contact.html` propose un lien `mailto:` vers une adresse de support ; aucun formulaire de contact envoyé à l’API n’a été repéré. | Laisser l’utilisateur contacter le support par son logiciel de messagerie. | Contrat ou intérêt légitime selon le contenu et le contexte. | Si cette adresse est opérationnelle, le message et ses pièces jointes passent par le service e-mail utilisé par l’expéditeur et le destinataire ; ce traitement n’est pas géré par le backend de la SAÉ et doit être couvert par la notice/les contrats correspondants. |
| **Journaux techniques** | Apache écrit un journal d’accès `combined` et un journal d’erreur ; l’API envoie les exceptions au journal PHP (`error_log`). Le script de sauvegarde écrit aussi `/var/log/sae-backup.log`. | Exploitation, diagnostic et sécurité. | Intérêt légitime de sécurité/maintenance, avec minimisation et durée définie. | IP, URL, statut, user-agent/référent et messages d’erreur peuvent être liés à une personne. Le script prévoit une rotation hebdomadaire sur huit rotations pour `sae-backup.log`; la politique effective des journaux Apache/PHP doit être vérifiée sur la VM. Ne pas journaliser mots de passe, cookies, jetons CSRF ou corps de requêtes. |
| **Sauvegardes** | `/var/backups/sae/YYYY-MM-DD`: copie de `/var/www/sae/` par `rsync --link-dest` et dump compressé de `datamining`, lien `latest`. Purge cron après plus de 180 jours ; répertoire parent en mode `0700`, `umask 077`. | Reprise après incident. | Même base que les données sauvegardées, avec nécessité de sécurité et durée proportionnée ; le stockage des sauvegardes n’est pas une finalité autonome. | Les sauvegardes contiennent potentiellement base, factures et autres fichiers du site. L’effacement dans la base active ne supprime pas immédiatement les copies historiques ; une restauration peut faire réapparaître une donnée effacée. |

### 2.2 Données de test et fonctions prévues

Le seul jeu SQL versionné observé contient un compte et des entrées de démonstration explicitement synthétiques. Il ne prouve pas qu’une base installée n’a jamais reçu de données réelles : aucune base live ni sauvegarde n’a été inspectée. Les tests API créent des fixtures et les suppriment dans leur procédure ; ils doivent être lancés uniquement sur une base jetable de test.

La pile serveur installe Apache/PHP, MariaDB, BIND, Postfix/Dovecot, quotas et sauvegardes. Cela ne signifie pas que le code application provisionne réellement des boîtes mail, hébergements ou bases pour chaque commande : le `Provisionner` courant simule les commandes système. Aucun fournisseur de paiement, registre de noms de domaine réel ou outil d’analytique n’est intégré au parcours actuellement inspecté.

---

## 3. Flux de données résumé

```mermaid
flowchart LR
    P[Visiteur ou client] -->|HTTPS / pages| F[Front statique HTML CSS JS]
    F -->|/api, cookie de session et jeton CSRF| API[API PHP]
    API -->|PDO, compte et opérations| DB[(MariaDB)]
    API -->|sessions, panier, compteurs de limitation| FS[(Stockage privé du backend)]
    API -->|génération et lecture PDF| PDF[(INVOICE_DIR)]
    API -->|erreurs techniques| LOG[Journal PHP]
    WEB[Apache] -->|IP, requête, statut, en-têtes de contexte| LOGWEB[Journal d'accès/erreur]
    DB -->|dump quotidien| BK[(Snapshots de sauvegarde)]
    PDF -->|rsync quotidien| BK
    USER[Préférence thème] -->|localStorage du navigateur| DEVICE[(Terminal utilisateur)]
```

Ce schéma décrit les flux déduits du dépôt et de `setup-server.sh`; il ne certifie pas qu’un serveur est actuellement configuré ou ouvert à Internet. Les journaux, configurations, fournisseurs et transferts d’une instance réelle doivent être relevés séparément.

---

## 4. Mesures de respect des données déjà présentes

| Mesure repérée | État établi par le code | Limite à garder visible |
| --- | --- | --- |
| **Mot de passe non stocké en clair dans le champ prévu** | `Client::verifyPassword()` compare avec `password_verify()` ; le SQL de démonstration fournit un hash bcrypt. | Aucun flux d’inscription/changement de mot de passe qui appelle `password_hash()` n’a été repéré ; l’existence d’un champ `VARCHAR(255)` ne garantit pas un hash. Le hash complet du client peut en outre entrer dans la session. |
| **Hash retiré des réponses API connues** | `AuthController` et `DashboardController` enlèvent `mot_de_passe` avant de renvoyer le profil. | Cela ne retire pas ce champ du tableau de session ni ne démontre qu’aucun autre endpoint ne l’expose ; garder des tests de contrat. |
| **Sessions et jetons** | Session PHP avec `HttpOnly`, `SameSite=Lax`, mode strict ; identifiant régénéré après connexion ; CSRF aléatoire stocké en session, comparé avec `hash_equals()`. | `Secure` dépend de la façon dont PHP voit HTTPS. Le déploiement Apache de labo utilise un certificat auto-signé. Pas de durée serveur/rotation des sessions définie par l’application ; le cookie n’est pas explicitement expiré dans `Auth::logout()`. |
| **Protection des mutations** | `Controller::requireCsrf()` est appelé sur connexion/déconnexion, panier et commande. | La présence dans le code n’est pas une validation de tous les parcours ; la campagne indique que plusieurs tests CSRF manuels n’ont pas été exécutés. |
| **Accès aux données par client** | Les listes services/domaines/factures/commandes sont filtrées par identifiant du client ; les accès commande et facture/PDF vérifient le propriétaire. | Les tests IDOR HTTP dédiés restent à exécuter selon la campagne de sécurité ; pas de rôle administrateur dans le schéma livré. |
| **Requêtes SQL** | Les modèles lient principalement les valeurs par PDO `prepare()`/`execute()` ; `ATTR_EMULATE_PREPARES=false`. | Les identifiants SQL dynamiques des méthodes génériques doivent rester sous contrôle du code ; un contrôle de sécurité n’équivaut pas à une analyse juridique des finalités. |
| **PDF privés** | Contrôle de connexion/propriétaire, stockage hors du document root public prévu et vérification `realpath()` sous `INVOICE_DIR`. | Tester concrètement les permissions, les chemins, les sauvegardes et l’exposition du PDF dans le déploiement ; le parcours manuel de path traversal n’est pas établi comme réussi. |
| **Minimisation des traces de limitation** | Le nom de l’e-mail n’est pas directement inscrit dans le chemin du compteur de tentatives ; seule une empreinte SHA-256 de la clé est utilisée. | Une empreinte reste pseudonymisable ; fichiers et durée d’existence ne sont pas purgés par un traitement observé. |
| **Notice dans l’interface** | La page contact demande de ne pas envoyer mots de passe, cookies de session ou jetons CSRF ; la documentation explique sessions et CSRF. | Ce n’est pas une notice RGPD : elle ne nomme pas le responsable, les finalités, bases légales, durées, destinataires, transferts, droits ni contact vie privée. |

Le détail des tests écrits, observations manuelles et non-exécutions est maintenu dans [`SECURITE_CYBERSECURITE.md`](./SECURITE_CYBERSECURITE.md). La campagne consigne une réponse `GET /api/csrf` avec un cookie `Secure`, `HttpOnly`, `SameSite=Lax`, mais cette observation n’a pas été rejouée ici et ne valide pas les mutations CSRF. Les suites PHP ne sont pas déclarées passées par le présent inventaire.

---

## 5. Écarts importants avant de traiter des données réelles

1. **Responsable et notice inconnus.** Aucune politique de confidentialité complète, identité de responsable, contact DPO/vie privée ou procédure de droits n’a été repérée.
2. **Compte de démonstration public.** Le jeu de données et la documentation donnent accès à un compte de démo. Il est synthétique, mais doit être supprimé/désactivé, remplacé et séparé de toute base réelle avant exposition.
3. **Valeurs de configuration de repli.** `DB_PASS` et `APP_KEY` ont des valeurs de démonstration si l’environnement ne les définit pas. Ne jamais démarrer un environnement réel avec ces valeurs ; gérer secrets et rotation hors du dépôt.
4. **Session trop riche.** Le tableau complet provenant de `SELECT *`, incluant le hash du mot de passe et des coordonnées, est conservé dans `$_SESSION['client']`. Ne garder que `client_id` et les quelques attributs nécessaires, relire le profil autorisé au besoin.
5. **Comptes désactivés.** `AuthController::login()` ne vérifie pas `clients.est_actif`; le contrôle correspondant est signalé comme écart dans la revue sécurité.
6. **Politique CORS same-origin.** Le front appelle l’API en même origine; le code a été modifié pour ne plus envoyer `Access-Control-Allow-Origin: *`. Vérifier ce comportement après déploiement; toute intégration cross-origin devra être configurée avec des origines de confiance et les attributs de cookies adaptés.
7. **TLS et cookies.** Le code ne se fie qu’à `$_SERVER['HTTPS']` ou au port `443`. Derrière un reverse proxy TLS, régler la confiance proxy sans accepter un `X-Forwarded-Proto` envoyé par un client et vérifier les cookies réellement émis.
8. **Durées manquantes.** Pas de durée de conservation par type, suppression automatique du compte, purge du limiteur, politique documentée des sessions, ou calendrier explicite pour accès/erreurs.
9. **Sauvegardes et droit à l’effacement.** Les snapshots conservent des données jusqu’à environ 180 jours. Documenter cette copie dans la notice et établir comment une restauration réapplique les effacements ou restrictions encore en vigueur.
10. **Suppression SQL dangereuse pour les factures.** La FK `factures.client_id` a `ON DELETE CASCADE`; supprimer un client supprime ses factures en base. Ne pas ajouter une suppression de compte « en cascade » avant d’avoir distingué données de compte et pièces légalement à archiver.
11. **Données de compte non justifiées.** Téléphone et adresse existent dans le schéma et dans le dashboard ; définir leur nécessité. Si aucune fonction n’en a besoin, ne pas les collecter/conserver.
12. **Droits non outillés.** Pas d’export portable, d’édition de profil, de suppression/anonymisation contrôlée, de gel/limitation, ni de journal de demandes dans l’application.
13. **Fournisseurs et transferts non inventoriés.** Identifier hébergeur, e-mail, sauvegarde hors site, CDN, registres et autres destinataires réellement utilisés ; ne pas inférer leur pays ou leur rôle à partir de la maquette.
14. **Pas d’évaluation documentée de risque.** Aucune AIPD/DPIA ni décision documentée qu’elle n’est pas nécessaire n’a été trouvée. Effectuer un filtrage au regard de l’article 35 et de la liste CNIL en fonction du déploiement réel.

---

## 6. Droits des personnes : état et parcours à prévoir

| Droit | Ce que la version actuelle permet | Travail nécessaire |
| --- | --- | --- |
| **Information** | Quelques textes d’aide et d’avertissement de ne pas transmettre de secrets. | Publier une notice distincte, accessible avant collecte et dans l’espace client, contenant tous les éléments applicables de l’article 13/14. |
| **Accès** | Un client connecté consulte certaines informations, commandes, services et factures. | Fournir une copie structurée de toutes les données personnelles, y compris session/logs pertinents si requis, sans exposer les données d’autres personnes. |
| **Rectification** | Aucun endpoint d’édition de profil repéré. | Définir les champs modifiables, l’authentification forte appropriée et le journal des corrections. |
| **Effacement** | Aucun endpoint de suppression ; la FK client cascade sur de nombreuses tables. | Demande vérifiée, effacement opérationnel/anonymisation, exceptions d’archivage légal, purge planifiée des sauvegardes à échéance et traitement des réplicas. |
| **Limitation / opposition** | Aucun mécanisme applicatif repéré. | Procédure humaine et indicateur de restriction qui bloque les usages concernés ; évaluer l’opposition aux traitements fondés sur l’intérêt légitime. |
| **Portabilité** | Aucune exportation de compte en format structuré prévue. | Déterminer les données concernées par l’article 20 et générer un export courant, réutilisable et sécurisé lorsque le droit s’applique. |
| **Retrait du consentement** | Aucun consentement marketing/traceur n’est enregistré dans le code observé. | Ne pas demander de consentement pour un traitement nécessaire au contrat ; si une finalité optionnelle fondée sur consentement est ajoutée, enregistrer le choix, l’horodatage et permettre un retrait aussi simple que l’acceptation. |
| **Réclamation** | Pas de contact vie privée/DSAR distinct repéré. | Nommer un contact et rappeler le droit d’introduire une réclamation auprès de l’autorité de contrôle compétente. |

Pour une demande reçue, le responsable doit établir une procédure de réception, vérification d’identité proportionnée, recherche dans DB/PDF/logs/sauvegardes, réponse et preuve de traitement. Le délai général du RGPD est d’un mois à compter de la réception ; une prolongation dans les cas prévus doit être notifiée dans le premier mois. Ne pas utiliser une vérification d’identité disproportionnée ni demander une copie de pièce systématiquement.

---

## 7. Durées de conservation : état et proposition de travail

Le dépôt ne fixe pas une politique de conservation complète. Le tableau ci-dessous sépare les délais réellement configurés des points à décider ; il ne crée pas de durée légale nouvelle.

| Donnée | État dans le code/configuration | Règle à formaliser |
| --- | --- | --- |
| Compte client | Aucune purge/expiration de compte repérée. | Pendant la relation contractuelle et le temps nécessaire aux demandes et obligations ; ensuite supprimer/anonymiser ce qui n’a plus de base, sauf archivage légal distinct. Fixer les déclencheurs et durées avec le responsable. |
| Commandes / lignes / services / domaines | Pas de purge ; les lignes/services/domaines restent rattachés en base. | Séparer données opérationnelles (durée de service et litiges) des éléments devant être archivés. |
| Factures et pièces comptables | Pas de purge ; suppression client SQL les cascade. | Vérifier le délai applicable. En France, le Code de commerce prévoit en principe dix ans pour documents comptables et pièces justificatives (art. L.123-22) ; isoler un archivage d’accès restreint au lieu de conserver indéfiniment le compte actif. |
| Cookie de session | `lifetime=0` : cookie navigateur de session. | Définir durée d’inactivité et durée maximale serveur ; régler `session.gc_maxlifetime`, le nettoyage, la fermeture et la politique de reconnexion. |
| Fichiers du limiteur | Fenêtre fonctionnelle de 600 secondes ; aucun job de purge des fichiers repéré. | Purger effectivement les fichiers expirés et fixer une durée documentée, sans garder un identifiant haché au-delà du besoin de sécurité. |
| PDF / stockage opérationnel | Fichiers conservés tant qu’ils ne sont pas supprimés ; pas de durée app dédiée. | Aligner la copie PDF avec l’échéance de facture/archivage et les droits, supprimer les duplications inutiles. |
| Snapshots et dumps | Cron quotidien ; purge `find -mtime +180` (approximation de plus de 180 jours). | Confirmer la rétention dans la notice, limiter les opérateurs, chiffrer si requis, tester la restauration et le ré-effacement après restauration. |
| Logs Apache/PHP | Format et rotation dépendent du serveur/paquet ; pas de durée complète fixée par le dépôt. | Définir durée courte et justifiée, accès limité, masquage des paramètres sensibles et procédure de purge/vérification. `sae-backup.log` tourne hebdomadairement avec huit rotations dans le script actuel. |
| Préférence de thème | Valeur locale conservée jusqu’à effacement/changement côté navigateur. | Informer l’utilisateur, vérifier sa qualification au regard des règles sur les terminaux, ne pas la synchroniser au compte sans besoin explicite. |

Un registre des traitements devrait préciser pour chaque finalité : responsables, catégories de personnes et données, destinataires/sous-traitants, pays/transferts, délais, mesures de sécurité et liens vers les procédures de droits/incident. L’article 30 prévoit des exceptions limitées à l’obligation de registre ; l’organisme doit vérifier si elles lui sont applicables plutôt que supposer qu’un petit projet en est dispensé.

---

## 8. Notice de confidentialité à préparer

Avant toute collecte réelle, publier une notice en français, simple, accessible depuis les pages concernées et non préremplie avec des faits inventés. Elle devra au minimum confirmer, selon les articles 13/14 applicables :

- identité et coordonnées du responsable du traitement ; coordonnées du DPO s’il existe ;
- finalités et base légale de chaque traitement ; intérêts légitimes lorsqu’ils sont invoqués ;
- caractère obligatoire ou facultatif des champs et conséquences de leur absence ;
- destinataires/catégories de destinataires, sous-traitants et transferts hors EEE ;
- durées ou critères de conservation, y compris journaux, sessions, factures et sauvegardes ;
- droits disponibles, contact pour les exercer, et droit de saisir la CNIL ;
- existence d’une décision automatisée/profilage, ou confirmation après vérification qu’il n’y en a pas ;
- cookies/stockage local, finalités, durées et choix lorsqu’un consentement est requis.

Aucune notice complète ne peut être rédigée avec identité, hébergeur et politiques fictifs. Les lignes support `support@datamining.fr`, l’hébergeur, la région des données, le DPO et les destinataires doivent être confirmés par l’organisme responsable.

---

## 9. Plan d’action priorisé

### Avant tout pilote avec de vraies personnes — P0

1. Nommer le responsable de traitement, le contact vie privée/DPO si applicable, et décrire les finalités réelles.
2. Retirer le compte de démonstration public, remplacer les identifiants par des secrets gérés hors dépôt et vérifier qu’aucune base de test n’est exposée.
3. Réduire `$_SESSION['client']` à un identifiant minimal ; ne pas placer le hash de mot de passe en session ; fixer les durées session et expirer le cookie à la déconnexion.
4. Décider si `telephone` et `adresse` sont indispensables ; sinon supprimer les champs/formulaires/données associées.
5. Contrôler `est_actif`, revoir les rôles d’administration et tester les autorisations objet par objet.
6. Remplacer CORS wildcard par la politique d’origine effectivement requise, mettre en place un certificat TLS de confiance et valider les attributs du cookie côté client.
7. Inventorier logs, factures, dumps, snapshots, services mail, administrateurs et fournisseurs ; documenter leur accès et leur durée.

### Gouvernance et droits — P1

8. Créer un registre (art. 30 si applicable), une notice art. 13/14, un accord art. 28 avec chaque sous-traitant pertinent et une liste de transferts/pays.
9. Rédiger une procédure de demandes de droits, avec suivi du délai, recherche dans tous les supports, réponses, archivage légal et effacement compatible avec les sauvegardes.
10. Décider/consigner le filtrage AIPD (art. 35), la politique de conservation par catégorie, la base légale et le test de mise en balance d’intérêt légitime le cas échéant.
11. Tester accès, correction, export, suppression/anonymisation, interdiction d’accès aux autres clients, restauration de sauvegarde et réapplication des suppressions.

### Exploitation continue — P2

12. Revoir périodiquement les comptes administratifs/phpMyAdmin, les privilèges MariaDB, journaux et sous-traitants ; retirer les accès devenus inutiles.
13. Purger réellement les fichiers du limiteur et configurer une rotation documentée des logs ; contrôler le stockage de factures et de sessions.
14. Rejouer les suites de sécurité sur une base jetable après correction et archiver les résultats réels ; aucun test non exécuté ne doit être présenté comme réussi.
15. Faire un exercice d’incident et de restauration, en tenant compte des obligations de notification du responsable (art. 33/34).

---

## 10. Réponse à une violation de données

Pour une violation avérée ou suspectée (perte, divulgation, accès non autorisé, altération ou indisponibilité de données personnelles) :

1. isoler le système concerné sans détruire les preuves ; préserver journaux, heures, identifiants techniques et copies ;
2. avertir immédiatement le responsable du traitement si l’équipe agit comme sous-traitant ; tenir un registre interne de l’incident ;
3. déterminer les données et personnes touchées, le volume, les destinataires, la cause, les risques et les mesures de réduction ;
4. le responsable notifie la CNIL dans le délai prévu par l’article 33 (en principe 72 heures après en avoir pris connaissance), sauf si la violation est peu susceptible d’engendrer un risque ;
5. informer les personnes sans retard injustifié lorsque le seuil de risque élevé de l’article 34 est atteint, sous réserve des exceptions prévues ;
6. traiter la cause, révoquer secrets/sessions concernés, vérifier les restaurations et documenter les décisions.

Le délai et le seuil de notification s’appliquent au responsable selon le contexte ; une procédure technique ne remplace pas sa décision ni son conseil juridique.

---

## 11. Sources et références

### Dépôt — preuves locales

- [`back/config/database.sql`](./back/config/database.sql) — champs et relations réellement déclarés, compte/catalogue de démonstration.
- [`back/app/Core/Auth.php`](./back/app/Core/Auth.php) — session, cookie, régénération/destruction.
- [`back/app/Core/Security.php`](./back/app/Core/Security.php) — CSRF et compteur de tentatives haché.
- [`back/app/Controllers/AuthController.php`](./back/app/Controllers/AuthController.php) — connexion et limitation des tentatives.
- [`back/app/Controllers/CartController.php`](./back/app/Controllers/CartController.php) — panier en session.
- [`back/app/Controllers/OrderController.php`](./back/app/Controllers/OrderController.php) — achat simulé, facture et provisionnement.
- [`back/app/Controllers/InvoiceController.php`](./back/app/Controllers/InvoiceController.php) et [`back/app/Services/FacturePdf.php`](./back/app/Services/FacturePdf.php) — contrôle d’accès et contenu des PDF.
- [`../cahier-des-charges/scripts/setup-server.sh`](../cahier-des-charges/scripts/setup-server.sh) — Apache, permissions du stockage, sauvegardes, rétention et rotation du journal de sauvegarde.
- [`SECURITE_CYBERSECURITE.md`](./SECURITE_CYBERSECURITE.md) — preuves, tests écrits/non exécutés et écarts de sécurité.
- [`../cahier-des-charges/docs/BASE_DE_DONNEES.md`](../cahier-des-charges/docs/BASE_DE_DONNEES.md) — schéma et contraintes SQL observés.

### Textes et guides publics

1. Union européenne, [Règlement (UE) 2016/679 — texte officiel (EUR-Lex)](https://eur-lex.europa.eu/eli/reg/2016/679/oj), notamment art. 4–6 (définitions, principes, bases), 12–22 (droits), 25 (conception), 28 (sous-traitant), 30 (registre), 32–34 (sécurité/violations), 35 (AIPD), 44 et suivants (transferts).
2. CNIL, [site officiel et ressources RGPD](https://www.cnil.fr/fr) — guides et recommandations à consulter selon les traitements réels.
3. CNIL, [Cookies et autres traceurs](https://www.cnil.fr/fr/cookies-et-autres-traceurs) — cadre français des traceurs et du stockage/accès sur les terminaux.
4. CNIL, [Notifier une violation de données personnelles](https://www.cnil.fr/fr/notifier-une-violation-de-donnees-personnelles) — ressources de notification et obligations associées.
5. Comité européen de la protection des données, [documents et lignes directrices](https://www.edpb.europa.eu/our-work-tools/our-documents_en) — interprétation commune du RGPD.
6. France, [Code de commerce — Légifrance](https://www.legifrance.gouv.fr/codes/texte_lc/LEGITEXT000005634379/) — voir notamment l’article L.123-22 pour la conservation des documents comptables et pièces justificatives.

> Les textes officiels prévalent sur ce résumé. Vérifier les versions et guides applicables au jour du déploiement avec l’organisme responsable/DPO ; aucune conformité n’est certifiée par la présence de cette liste.
