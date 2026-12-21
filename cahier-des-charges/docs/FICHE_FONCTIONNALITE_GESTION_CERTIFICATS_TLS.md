# Fiche de fonctionnalité — Gestion complète des certificats TLS

**Projet :** SAE S3.01 — DataMining  
**Version :** 1.0 — cadrage fonctionnel et technique  
**Date :** 2026-12-20  
**Statut :** proposition à valider — migration vers le nom principal déclarée requise ; cycle de vie complet à réaliser  
**Responsable proposé :** équipe infrastructure / serveur  
**Nom principal déclaré :** `dataminer.sae.fr`  
**Nom déployé/testé historiquement :** ancien alias `datamining.sae.fr` sur `sae-server`, approuvé sur `sae-client`

> Cette fiche rassemble le problème, le périmètre, les exigences, les critères d’acceptation, les risques, les décisions et les étapes de livraison. Elle distingue ce qui a été observé dans le laboratoire de ce qui est proposé pour une fonctionnalité complète. Les pratiques d’éditeurs citées sont des pratiques publiques documentées ; elles ne prétendent pas décrire l’ensemble de leurs processus internes.

---

## 1. Résumé exécutif

La fonctionnalité vise à gérer le cycle de vie des certificats TLS utilisés par les services SAE : émission, validation, déploiement, distribution de la confiance aux clients, surveillance, renouvellement, rotation, révocation et preuves de bon fonctionnement.

Le nom principal déclaré pour le site est désormais `dataminer.sae.fr`. Le certificat actuellement installé et testé couvre cependant l’ancien alias `datamining.sae.fr` uniquement. Il a été ajouté manuellement au magasin de confiance de `sae-client`; le script `cahier-des-charges/scripts/install-vm.sh` injecte encore ce certificat historique et valide encore son SAN `DNS:datamining.sae.fr`.

La validation précédente prouve donc HTTPS strict pour l’ancien alias seulement ; elle ne prouve pas que `dataminer.sae.fr` résout, est configuré dans Apache, ou possède un certificat accepté. La migration du nom principal doit précéder la validation d’une nouvelle chaîne de confiance pour `dataminer.sae.fr`.

Cela ne constitue pas encore une gestion complète : il n’existe pas d’autorité racine séparée hors serveur, d’inventaire central, d’alerte d’expiration, de renouvellement automatisé, de procédure de révocation ni de mise à jour automatique des VM déjà créées.

**Décision de conception recommandée :** considérer le certificat `datamining.sae.fr` comme certificat temporaire d’un ancien alias. Pour la cible `dataminer.sae.fr`, séparer une CA interne durable, à clé privée hors du serveur web, des certificats feuilles propres aux services. Distribuer la CA publique par le préseed et les outils de configuration, puis renouveler les certificats feuilles sans devoir réinstaller la racine sur tous les clients.

---

## 2. Problème, utilisateurs et valeur

### Problème

Un certificat auto-signé non approuvé produit des erreurs TLS, même quand le site répond en HTTPS. L’approbation manuelle sur une VM ne se propage pas aux autres machines. Un certificat expiré, un SAN incorrect, une clé mal protégée ou un rechargement Apache raté peut interrompre l’accès au site et à l’API.

### Utilisateurs

- **Administrateur infrastructure / serveur** : émet, déploie, surveille et renouvelle les certificats.
- **Administrateur poste client** : distribue la CA de confiance aux VM clientes.
- **Utilisateur du site / testeur SAE** : accède au site et à l’API sans contourner TLS.
- **Responsable qualité** : vérifie les critères et conserve la preuve de recette.

### User story principale

> En tant qu’administrateur infrastructure, je veux gérer les certificats du service et leur chaîne de confiance de manière répétable, afin que chaque VM cliente puisse accéder au site et à l’API en HTTPS sans `curl -k`, et que les renouvellements n’interrompent pas le service.

### Valeur attendue

- Réduire les échecs d’accès dus aux certificats expirés ou non approuvés.
- Rendre les installations de nouvelles VM reproductibles.
- Réduire les manipulations manuelles de clés et de certificats.
- Détecter l’expiration ou l’échec de renouvellement avant l’interruption.
- Conserver une piste d’audit et des consignes de reprise claires.

---

## 3. Recherche de pratiques publiques d’entreprise

Les modèles de fiche de fonctionnalité convergent vers une source de vérité courte et maintenue, reliée au suivi d’implémentation :

| Référence publique | Pratique constatée | Application proposée au SAE |
|---|---|---|
| Atlassian — modèle PRD | Une fiche rassemble statut, équipe, objectifs, métriques, hypothèses, besoins, user stories, documents de conception, questions ouvertes et éléments hors périmètre. Le contenu est partagé avec l’équipe et évolue avec les retours. [1][2] | Garder cette fiche dans le dépôt, indiquer statut et décision, relier chaque exigence à un test et noter explicitement les décisions encore ouvertes. |
| GitLab — processus produit | Le développement s’appuie sur une démarche transverse produit, ingénierie, UX et qualité. Les exigences fonctionnelles et les exigences « foundational » (sécurité, performance, fiabilité, compatibilité, maintenabilité) sont définies tôt ; une vérification de la valeur réelle de la fonctionnalité précède la livraison. [3][4] | Inclure tests techniques et validation utilisateur, exigences de sécurité, limites, exploitation et critères de mise en production dans la même fiche. |
| AWS Certificate Manager | Le renouvellement géré dépend de conditions vérifiables (certificat en usage, validation de domaine encore présente) et des événements/notices avertissent lorsque le renouvellement ne peut aboutir. Certains certificats importés ou déjà expirés ne bénéficient pas du même renouvellement géré. [5][6] | Ne pas supposer que le mot « automatisé » signifie « garanti » : contrôler prérequis, dates, état de renouvellement et échecs, avec alertes avant l’expiration. |
| Google Cloud Certificate Manager | Le modèle sépare certificats, autorisations de domaine, cartes/liaisons de certificats, magasins de confiance et configurations d’émission. Les certificats gérés et ceux exploités manuellement ont des responsabilités différentes ; la validation DNS conditionne émission et renouvellement. [7][8] | Séparer dans la conception la CA, le certificat feuille, les noms SAN, le magasin de confiance client, les cibles de déploiement et la procédure de validation. |

**Synthèse :** la fiche ne doit pas être une liste de tâches ou un manuel uniquement. Elle doit relier le besoin utilisateur, les exigences vérifiables, les décisions, les risques et le plan de livraison. Pour la gestion des certificats, l’inventaire, la validation de confiance et les alertes de cycle de vie sont des fonctions centrales, pas des détails d’installation.

---

## 4. État actuel attesté et lacunes

### État constaté dans le laboratoire

- Ancien nom interne de laboratoire : `datamining.sae.fr`, résolu localement vers la VM serveur ; aucune publication DNS publique n’est requise ni attestée.
- VirtualHost HTTP `*:80` et HTTPS `*:443` d’Apache configurés et testés pour l’ancien nom `datamining.sae.fr`.
- Certificat `/etc/ssl/certs/datamining.sae.fr.crt` et clé `/etc/ssl/private/datamining.sae.fr.key` sur le serveur.
- Le certificat observé est auto-signé, sujet/émetteur `CN=datamining.sae.fr`, SAN `DNS:datamining.sae.fr`, contrainte `CA:TRUE`. Sa période de validité est bornée ; elle devra être surveillée.
- Le certificat public a été importé dans le magasin de confiance de `sae-client`. Depuis cette VM, `curl https://datamining.sae.fr/` a répondu HTTP 200 sans erreur TLS.
- Le fichier public de certificat est versionné à `cahier-des-charges/scripts/datamining.sae.fr.crt`. La clé privée n’est pas versionnée.
- `install-vm.sh` peut intégrer ce certificat historique dans l’ISO préseedée client et exécuter `update-ca-certificates` pendant l’installation, si le certificat est présent et valide.
- **À faire pour le nom principal `dataminer.sae.fr` :** ajouter sa résolution et ses alias Apache, émettre une feuille avec SAN `DNS:dataminer.sae.fr`, distribuer sa CA, adapter le validateur et l’ISO, puis refaire les tests stricts depuis `sae-client`. Aucune de ces validations nouvelles n’est attestée ici.

### Lacunes et risques actuels

1. Le certificat utilisé pour le serveur sert également de racine de confiance (`CA:TRUE`). Son fichier clé est présent sur le serveur web. Si cette clé est compromise, elle peut émettre des certificats reconnus par les clients qui lui font confiance.
2. Le renouvellement, la rotation et la révocation ne sont pas automatisés ni documentés par une procédure vérifiée.
3. Les clients existants ne reçoivent pas de mise à jour de confiance automatiquement ; seul le provisionnement d’une nouvelle VM est intégré au script.
4. Il n’existe pas encore d’inventaire généré des sujets, SAN, émetteurs, numéros de série, échéances, empreintes, hôtes déployés et états de renouvellement.
5. Aucun mécanisme d’alerte d’expiration ou d’échec de reload Apache n’est attesté.
6. La restauration en cas de certificat invalide ou de rechargement refusé doit être formalisée.
7. Le nom reste interne au laboratoire. Un certificat public ACME/Let’s Encrypt ne peut être présumé possible sans contrôle du domaine et validation DNS publique ; l’enregistrement d’un domaine public est hors périmètre SAE.

---

## 5. Périmètre produit

### Inclus

- Gestion du certificat et de la CA interne pour les services privés du laboratoire.
- Validation du certificat : format, chaîne, dates, SAN, usages de clé et empreinte.
- Déploiement d’un certificat feuille et de sa clé sur `sae-server` avec permissions restreintes.
- Configuration Apache TLS, vérification `apachectl configtest`, reload contrôlé et rollback.
- Distribution de la CA publique aux nouvelles VM clientes à travers les médias préseedés et une procédure pour les VM existantes.
- Inventaire, état de santé, seuils d’expiration, alertes et journal des opérations.
- Rotation et révocation avec procédure de validation depuis la VM cliente.

### Hors périmètre

- Enregistrement ou achat réel d’un nom auprès d’un registre.
- Modification du DNS public ou affirmation d’un contrôle public sur `sae.fr`.
- Émission d’un certificat public avant preuve de propriété/contrôle et autorisation explicite.
- Stockage d’une clé privée dans Git, dans une image cliente, dans la base de données ou dans les logs.
- Gestion complète d’une PKI d’entreprise multi-tenant, HSM ou conformité réglementaire sans besoins validés.

---

## 6. Exigences fonctionnelles proposées

| ID | Exigence | Priorité |
|---|---|---|
| CERT-F01 | L’administrateur peut afficher l’inventaire : environnement, nom, émetteur, SAN, série, empreinte, dates, chemin de déploiement, statut et dernière vérification. | P0 |
| CERT-F02 | Le système refuse un certificat expiré, illisible, sans SAN correspondant au nom demandé ou avec des usages incompatibles avec TLS serveur. | P0 |
| CERT-F03 | La clé privée n’est jamais copiée vers les clients, incluse dans une ISO, déposée dans Git ou affichée dans les logs. | P0 |
| CERT-F04 | Le provisionnement d’une VM cliente installe la CA publique de manière idempotente et vérifie le succès de `update-ca-certificates`. | P0 |
| CERT-F05 | Une commande de diagnostic valide le TLS depuis le point de vue client (nom DNS, chaîne, validité, HTTP attendu), sans option de contournement `-k`. | P0 |
| CERT-F06 | Le déploiement Apache prépare les fichiers avec propriétaire et permissions restrictifs, valide la configuration avant reload et conserve une copie de retour arrière. | P0 |
| CERT-F07 | Le système détecte l’échéance et signale au minimum 30, 14 et 7 jours avant expiration ; les seuils sont configurables. | P1 |
| CERT-F08 | Le renouvellement crée un nouveau certificat feuille, le valide, le déploie, recharge Apache, vérifie le service puis conserve l’ancien pour rollback pendant une fenêtre définie. | P1 |
| CERT-F09 | La rotation d’une CA indique les clients à mettre à jour, supporte une période de confiance croisée, confirme la propagation et retire l’ancienne racine seulement après vérification. | P1 |
| CERT-F10 | Une procédure de révocation/compromission permet de retirer la CA des clients, remplacer les certificats, redémarrer les services concernés et journaliser les étapes. | P1 |
| CERT-F11 | Toute opération d’émission, import, déploiement, renouvellement, reload, échec et révocation est enregistrée avec horodatage, acteur, cible, empreinte et résultat, sans secret. | P1 |
| CERT-F12 | Le système expose un état explicite : `valide`, `expire bientôt`, `expiré`, `SAN incorrect`, `chaîne non approuvée`, `non déployé`, `reload échoué` ou `révoqué`. | P1 |

### Exigences non fonctionnelles (fondational requirements)

- **Sécurité :** CA racine séparée des certificats feuilles ; clé racine hors VM serveur web, accès limité, sauvegarde chiffrée et traçabilité. Clés feuilles lisibles uniquement par root/Apache selon le modèle retenu.
- **Fiabilité :** jamais remplacer un certificat actif avant d’avoir validé le nouvel artefact et une stratégie de retour arrière.
- **Disponibilité :** renouvellement et reload sans interruption perceptible ; tests après reload.
- **Compatibilité :** Debian 12, OpenSSL, Apache, clients Debian et navigateurs installés dans les VM SAE.
- **Répétabilité :** opérations idempotentes, valeurs par défaut explicites, environnements test et production distincts.
- **Observabilité :** métriques d’échéance, dernière émission/renouvellement, résultats de vérification, logs sans clé ni secret.
- **Maintenabilité :** procédures, commandes, configuration et tests versionnés ; changements de certificat séparés des changements de code applicatif.
- **Performance :** contrôles légers périodiques, sans scans ou réémissions inutiles.

---

## 7. Architecture cible

### Chaîne de confiance recommandée

```text
CA racine interne (clé hors du serveur web, sauvegarde contrôlée)
        │ signe
        ├── certificat feuille dataminer.sae.fr + clé privée sur sae-server
        └── certificat public de CA distribué aux clients SAE
```

1. La CA racine signe une CSR contenant explicitement les SAN autorisés.
2. Le certificat feuille et sa clé privée sont déployés seulement sur la cible serveur.
3. Les clients reçoivent uniquement le certificat public de CA.
4. Une vérification TLS client contrôle nom, dates, chaîne et réponse HTTPS.
5. Le renouvellement de la feuille ne change pas la racine de confiance ; la rotation de CA est une opération distincte et planifiée.

### Modèle d’inventaire minimal

La fiche/inventaire doit contenir :

- `certificate_id`, environnement et cible/service ;
- `subject`, SAN, issuer, serial et SHA-256 fingerprint ;
- `not_before`, `not_after`, statut de validation ;
- type (`root-ca`, `intermediate-ca`, `server-leaf`, autre) et algorithme/taille de clé ;
- chemin du certificat, chemin protégé de la clé (pas le contenu) ;
- méthode de validation et profils de déploiement ;
- clients/VM ayant reçu la CA et date de propagation ;
- historique d’émission, déploiement, reload, renouvellement, retrait et incident.

Les secrets privés ne figurent jamais dans cet inventaire ; on y conserve seulement les références de stockage et les métadonnées non secrètes.

### Interface/CLI à terme

Étendre progressivement `sae-vm` avec des commandes métier dédiées :

```text
sae-vm cert inspect <fichier>
sae-vm cert check --host dataminer.sae.fr
sae-vm cert inventory
sae-vm cert deploy --target server --dry-run
sae-vm cert renew --target dataminer.sae.fr --dry-run
sae-vm cert trust-client --target client
```

Les commandes mutantes (`deploy`, `renew`, `rotate`, `revoke`) doivent exiger confirmation ou mode d’exécution explicite ; `--dry-run` doit montrer les actions prévues. Le premier lot livrable peut fournir `inspect`, `check` et la distribution de la CA au provisionnement, sans exposer l’émission de certificats dans une interface web.

---

## 8. Parcours fonctionnels

### Parcours A — Nouvelle VM cliente

1. La construction de l’ISO vérifie le certificat public source (CA attendue, nom requis, validité).
2. L’ISO embarque uniquement le certificat public.
3. Le preseed installe le certificat dans `/usr/local/share/ca-certificates/`, exécute `update-ca-certificates` et échoue clairement en cas d’erreur.
4. Après démarrage, un test TLS strict valide `https://dataminer.sae.fr/` sans `-k`.
5. La sortie d’installation indique l’empreinte approuvée.

### Parcours B — Renouveler le certificat du serveur

1. Vérifier les dates, SAN, chaîne et cible du nouveau certificat.
2. Vérifier la correspondance clé/certificat sans afficher la clé.
3. Sauvegarder les fichiers Apache actifs et le certificat précédent.
4. Installer la nouvelle feuille et sa clé avec permissions sécurisées.
5. Exécuter `apachectl configtest`; si échec, ne pas recharger et restaurer.
6. Recharger Apache, vérifier le certificat servi et faire un test HTTPS strict depuis `sae-client`.
7. En cas d’échec, restaurer le précédent certificat et signaler l’incident.
8. Consigner résultat, empreinte et nouvelle échéance.

### Parcours C — Rotation de la CA

1. Générer une nouvelle CA dans un environnement contrôlé, distinct du serveur.
2. Déployer d’abord la confiance nouvelle CA sur toutes les VM cibles.
3. Vérifier la propagation et l’accès TLS pendant la période de chevauchement.
4. Émettre et déployer les nouvelles feuilles.
5. Retirer l’ancienne CA seulement quand les clients sont validés et les services migrés.
6. Archiver ou détruire l’ancienne clé selon la politique de rétention et journaliser la clôture.

---

## 9. Sécurité et menace

### Menaces à traiter

- Vol, copie ou publication de clé privée.
- CA trop permissive capable de signer des noms non autorisés.
- Certificat expiré ou SAN incorrect ; utilisateur incité à utiliser `curl -k`.
- Injection d’un certificat malveillant dans une ISO ou dans le magasin de confiance.
- Renouvellement partiel : serveur mis à jour, clients ou proxy non mis à jour.
- Perte de l’ancienne clé/configuration et impossibilité de rollback.
- Logs contenant une clé, un jeton ou une configuration secrète.

### Contrôles obligatoires

- Vérifier l’empreinte de la CA par un canal déjà authentifié lors du bootstrap initial.
- Ne jamais faire confiance à un certificat téléchargé sans vérification hors bande de l’empreinte.
- Garder la clé racine hors de `sae-server`, hors ISO et hors dépôt Git ; utiliser une clé CA hors ligne ou un stockage de secrets contrôlé.
- Limiter les SAN émis à une liste autorisée (`dataminer.sae.fr` pour le périmètre actuel).
- Restreindre et auditer l’accès à l’émission et au déploiement.
- Préparer la rotation avant l’échéance ; surveiller la validité depuis un client représentatif.
- Traiter un certificat `CA:TRUE` comme une racine de confiance hautement sensible.

**Point de vigilance immédiat :** le certificat courant `datamining.sae.fr.crt` est à la fois auto-signé, `CA:TRUE` et utilisé par Apache. C’est acceptable comme raccourci de laboratoire uniquement avec une clé protégée et un périmètre restreint, mais ce n’est pas l’architecture durable recommandée. La prochaine évolution devrait séparer une racine de CA de la feuille TLS.

---

## 10. Mesures de succès

| Mesure | Cible proposée |
|---|---:|
| Accès strict au site depuis une VM cliente provisionnée | 100 % des VM de test, HTTP 200 sans `-k` |
| Clients nouvellement créés avec CA installée automatiquement | 100 % si une CA validée est fournie à l’installateur |
| Certificats de service expirés non détectés avant incident | 0 |
| Renouvellements réussis sans interruption | 100 % des renouvellements testés |
| Clé privée incluse dans Git, ISO ou VM cliente | 0 occurrence |
| Alertes d’expiration envoyées avant seuil critique | 100 % des certificats inventoriés |
| Temps de reprise suite à reload invalide | Procédure testée et rollback inférieur à 10 minutes en laboratoire |

Ces cibles sont à confirmer après définition du calendrier de renouvellement et des moyens d’alerte réellement disponibles.

---

## 11. Stratégie de test et critères d’acceptation

### Tests de validation

- Certificat lisible, non expiré, SAN exact, CA/type attendu, empreinte calculée.
- Mauvais fichier, certificat expiré, SAN absent ou mauvais : rejet avant modification du serveur.
- Permissions de clé vérifiées ; aucune clé dans les logs, ISO client ou Git.
- Provisionnement répété : une seule entrée de confiance logique, résultat idempotent.
- Installation dans une nouvelle VM ; `update-ca-certificates` réussit ; HTTPS strict retourne HTTP 200.
- Certificat serveur remplacé avec SAN incorrect : déploiement bloqué ou test client en échec clairement visible.
- `apachectl configtest` en échec : aucun reload ; configuration active conservée.
- Renouvellement avec certificat valide : Apache sert la nouvelle empreinte et l’ancienne procédure de rollback demeure disponible.
- Échec de reload : restauration prouvée et service remis en état.
- Alerte d’expiration testée sur une échéance simulée ; seuils documentés.
- Révocation/retrait CA testés sur une VM de test avant généralisation.

### Critères d’acceptation de la première version complète

- [ ] Une CA interne distincte signe une feuille `dataminer.sae.fr`.
- [ ] La clé racine n’est pas présente sur `sae-server`, dans Git ou dans les médias clients.
- [ ] Une nouvelle VM cliente provisionnée avec l’ISO générée approuve la CA et réussit HTTPS strict.
- [ ] L’administrateur peut vérifier l’inventaire et l’échéance en une commande.
- [ ] Le déploiement valide Apache avant reload et sait revenir à la version précédente.
- [ ] Un renouvellement simulé et un échec simulé sont documentés et testés.
- [ ] Les avertissements sont générés avant expiration et l’échec de renouvellement est visible.
- [ ] La documentation utilisateur, la documentation d’exploitation et la matrice de tests sont mises à jour.

---

## 12. Découpage proposé

### MVP — Bootstrap fiable (partiellement en place)

- Certificat public embarqué dans l’ISO cliente.
- Validation minimale (format, SAN, CA:TRUE, échéance).
- Vérification HTTPS strict après installation.
- Documentation et empreinte contrôlée.

### Itération 2 — Inventaire et surveillance

- Commande `sae-vm cert inspect` et `sae-vm cert check`.
- Inventaire des certificats et des cibles.
- Alerte avant expiration et état exploitable par la CLI.

### Itération 3 — Architecture CA/feuille et déploiement contrôlé

- CA racine hors du serveur, procédure d’émission CSR/feuille.
- Déploiement idempotent, sauvegarde, configtest, reload, test client et rollback.
- Gestion documentée des VM existantes.

### Itération 4 — Renouvellement, rotation et révocation

- Renouvellement automatisé avec fenêtres de sécurité et alertes d’échec.
- Rotation racine avec période de chevauchement.
- Procédure de révocation, incident et preuve d’audit.

---

## 13. Décisions et questions ouvertes

| Sujet | État | Décision / question |
|---|---|---|
| DNS | Décidé | Le nom reste interne/local ; aucun DNS public ne sera changé dans cette SAE. |
| Autorité actuelle | Décidé provisoirement | Certificat auto-signé `CA:TRUE` utilisé comme ancre de confiance pour le laboratoire ; remplacer par une CA séparée avant extension du périmètre. |
| Clé racine | À décider | Où stocker la clé de la future CA (poste hors ligne, coffre de secrets, autre) et qui peut l’utiliser ? |
| Durée/renouvellement | À décider | Période du certificat feuille, fenêtre de rotation, seuils d’alerte et fréquence de vérification. |
| Clients existants | À décider | Automatiser la mise à jour via SSH/configuration management, ou procédure manuelle contrôlée ? |
| Révocation | À décider | Pour ce petit réseau, révocation par retrait de la CA et rotation des feuilles, ou mise en place CRL/OCSP ? |
| Exploitation | À décider | Quel canal d’alerte est disponible (journal, mail interne, CLI) et qui en est responsable ? |
| Autorité publique | Hors périmètre actuel | Ne considérer une AC publique que si contrôle du domaine public, DNS et autorisation sont établis. |

---

## 14. Sources et méthode

Sources publiques consultées le 2026-12-20. Les observations ci-dessus résument les pratiques décrites dans ces documents et ne prétendent pas reproduire les processus internes non publics de ces organisations.

1. Atlassian, **Product requirements document (PRD) template** — status, rôles, objectifs, métriques, hypothèses, user stories, supporting docs et scope : <https://www.atlassian.com/software/confluence/templates/product-requirements>
2. Atlassian, **What is a Product Requirements Document?** — collaboration et évolution des exigences : <https://www.atlassian.com/agile/product-management/requirements>
3. GitLab Handbook, **Product Processes** — processus produit transversal et publication de fonctionnalités : <https://handbook.gitlab.com/handbook/product/product-processes/>
4. GitLab Handbook, **Product Development Flow** — validation de problème/solution, exigences non fonctionnelles, métriques et itération : <https://handbook.gitlab.com/handbook/product-development/how-we-work/product-development-flow/>
5. AWS Certificate Manager, **Managed certificate renewal** — conditions d’éligibilité au renouvellement géré : <https://docs.aws.amazon.com/acm/latest/userguide/managed-renewal.html>
6. AWS Certificate Manager, **Renewal for domains validated by DNS** — renouvellement conditionné aux éléments DNS et notifications d’échec : <https://docs.aws.amazon.com/acm/latest/userguide/dns-renewal-validation.html>
7. Google Cloud, **Core components of Certificate Manager** — gestion centrale, certificats gérés/autogérés, autorisations, trust configs : <https://docs.cloud.google.com/certificate-manager/docs/core-components>
8. Google Cloud, **Domain authorization types** — autorisations DNS et conséquences sur émission/renouvellement : <https://docs.cloud.google.com/certificate-manager/docs/domain-authorization>
