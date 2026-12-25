# Rapport d’incident — envoi SMTP depuis Thunderbird vers la boîte locale

## Résumé

Deux problèmes distincts ont été rencontrés lors de la recette de `tbtest@dataminer.sae.fr` depuis Thunderbird 153.9.0 ESR sur `sae-vbox`, vers les services mail de `sae-server` sur Tailscale.

| Incident | Symptôme observé | Résolution appliquée | Résultat rapporté |
|---|---|---|---|
| Certificat SMTP auto-signé non approuvé | IMAP fonctionnait après exception sur 143, mais SMTP/587 échouait avec « The certificate is not trusted because it is self-signed ». | Vérifier le même certificat sur Postfix et Dovecot; utiliser le nom présent dans le SAN; ajouter une exception propre à chaque port dans le profil Thunderbird. | L’envoi Thunderbird a ensuite progressé; le message a été livré et affiché dans l’INBOX. |
| Progression Thunderbird bloquée / copie envoyée mal configurée | Le message était déjà visible dans l’INBOX, mais la fenêtre « Sending message… » restait active. | Dans Account Settings → Copies & Folders, conserver « Place a copy in » activé et choisir le dossier Sent sur le compte `tbtest@dataminer.sae.fr`, au lieu de Local Folders. | L’utilisateur rapporte que cela fonctionne après le changement. |

Ces conclusions rapportent les manipulations et résultats communiqués par l’utilisateur; elles ne constituent pas une reproduction indépendante sur l’environnement de l’agent.

## Contexte et configuration de recette

- Client : `sae-vbox` / Tailscale `sae-client-vm`.
- Serveur : `sae-server-vm`, Tailscale `100.64.0.4`.
- Adresse testée : `tbtest@dataminer.sae.fr`.
- Nom d’hôte SMTP/IMAP final dans Thunderbird : `sae-server.webclient.fr`.
- IMAP : port 143, STARTTLS, authentification mot de passe normal, utilisateur `tbtest`.
- SMTP submission : port 587, STARTTLS, authentification mot de passe normal, utilisateur `tbtest`.
- Le serveur utilise un certificat auto-signé. Son SAN est `DNS:sae-server.webclient.fr`; le certificat n’est pas valide pour l’IP littérale `100.64.0.4`.
- Une entrée locale `/etc/hosts` sur le client a associé `100.64.0.4` à `sae-server.webclient.fr`.
- Le même SHA-256 a été observé sur le certificat Dovecot et sur le certificat Postfix, et comparé à celui présenté depuis le client :

  ```text
  B0:28:49:8D:90:5B:B8:2A:3C:E8:E9:6B:BC:D1:99:79:16:89:EA:EC:B9:7C:EF:A4:2E:0F:BF:50:EF:08:7C:C8
  ```

Aucun mot de passe n’est consigné dans ce rapport.

## Incident 1 — exception de certificat SMTP distincte

### Symptôme

Thunderbird pouvait ouvrir l’INBOX en IMAP/STARTTLS, mais un envoi SMTP sur 587 échouait en indiquant que le certificat auto-signé n’était pas approuvé. L’exception acceptée pour IMAP/143 n’a pas automatiquement rendu SMTP/587 fiable.

### Analyse

Les empreintes du certificat serveur configuré dans Dovecot, du certificat configuré dans Postfix et du certificat observé depuis le client étaient identiques. Le certificat était dans sa période de validité et son SAN couvrait `sae-server.webclient.fr`, pas `100.64.0.4`. L’avertissement était donc cohérent avec l’utilisation initiale de l’IP et avec la nature auto-signée du certificat.

Thunderbird conserve des exceptions de certificat liées à l’hôte et au port. L’exception IMAP sur 143 ne suffisait pas pour SMTP sur 587. Une tentative d’ajout dans NSS (`certutil`, confiance pair `P,,`) seule n’a pas supprimé l’alerte SMTP dans cette version/configuration. Après reconnexion avec le nom DNS couvert par le SAN et acceptation explicite des exceptions, le fichier `cert_override.txt` contenait les deux entrées `sae-server.webclient.fr:143` et `sae-server.webclient.fr:587`, avec l’empreinte vérifiée.

### Résolution appliquée

1. Comparer le certificat présenté à celui configuré côté serveur, par empreinte SHA-256; ne jamais se fier seulement à un clic d’exception.
2. Utiliser le nom SAN `sae-server.webclient.fr` dans les paramètres IMAP et SMTP, et le résoudre localement vers `100.64.0.4` sur le client.
3. Confirmer les exceptions de recette pour les deux couples hôte/port : `sae-server.webclient.fr:143` et `sae-server.webclient.fr:587`.
4. Conserver STARTTLS; ne pas rétrograder à une connexion en clair.

### Références web

- Bugzilla Mozilla **1668599**, problème d’exception de certificat auto-signé pour SMTP STARTTLS : <https://bugzilla.mozilla.org/show_bug.cgi?id=1668599>
- Fil Mozilla Support avec un contournement par entrée de certificat associée au port dans `cert_override.txt` : <https://support.mozilla.org/en-US/questions/1308004>

Ces pages documentent des problèmes/contournements similaires; elles ne remplacent pas la vérification locale de l’empreinte.

## Incident 2 — progression d’envoi bloquée et dossier Sent

### Symptôme

Thunderbird restait sur « Sending message… » alors que le message `Test SMTP Thunderbird` était visible dans l’INBOX de la boîte destinataire. Cela indique que la livraison serveur avait déjà réussi; il ne fallait pas cliquer plusieurs fois sur Send, au risque d’envoyer des doublons.

### Cause/configuration observée

Dans Account Settings → Copies & Folders, « Place a copy in » était coché mais la destination **Sent Folder on** était `Local Folders`. Le dossier Sent n’apparaissait pas dans l’arborescence du compte. L’utilisateur a changé la destination afin d’utiliser le dossier Sent du compte `tbtest@dataminer.sae.fr`; il a ensuite rapporté que cela fonctionnait.

Le symptôme d’une progression qui ne se ferme pas après une livraison réussie est également rapporté dans Thunderbird, mais on ne peut pas conclure que le bug logiciel était la cause ici : la mauvaise destination de copie Sent a été identifiée puis corrigée.

### Références web

- Bugzilla Mozilla **2050589**, « Sending Message stuck on Filter complete, but send is successful »; le bug est marqué corrigé sur ESR 153 : <https://bugzilla.mozilla.org/show_bug.cgi?id=2050589>
- Fil Mozilla Support sur l’envoi et la copie vers Sent lorsque la configuration IMAP du dossier Sent est incorrecte : <https://support.mozilla.org/en-US/questions/1020606>
- Signalement Linux Mint d’un symptôme similaire dans un paquet Thunderbird 153 ESR : <https://github.com/linuxmint/linuxmint/issues/910>

Les deux premiers éléments documentent des cas proches; le signalement Linux Mint est un rapport d’utilisateur et non une confirmation que le même défaut s’est produit ici.

## Vérification finale recommandée

Pour clore la recette Thunderbird, faire un nouvel essai avec un objet unique et un message court adressé à soi-même. Confirmer :

1. une seule copie reçue dans l’INBOX;
2. une copie visible dans Sent sur le compte IMAP (et non uniquement dans Local Folders);
3. le composeur se ferme et la fenêtre de progression disparaît;
4. aucune nouvelle exception de certificat n’apparaît.

Si le message apparaît dans l’INBOX mais que la progression reste bloquée, ne pas renvoyer ce même message. Noter la version Thunderbird, vérifier Sent, puis tester après mise à jour de la distribution Thunderbird.

## Limites

- Le test est une messagerie locale de recette via Tailscale, pas une livraison vers Internet public.
- La confiance TLS installée dans Thunderbird concerne le profil local de `sae-vbox`; elle ne constitue pas une chaîne publique valide.
- Ce test manuel Thunderbird ne prouve pas l’envoi des notifications de l’application. Les contrôleurs applicatifs consignent encore les notifications sans transport SMTP configuré.
