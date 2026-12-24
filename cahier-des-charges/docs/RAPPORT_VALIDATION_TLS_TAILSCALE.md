# Rapport technique — Validation HTTPS de `sae-server` depuis `sae-client`

**Périmètre :** connectivité Tailscale/Headscale, VirtualHost Apache HTTPS et confiance du certificat depuis Brave et `curl`  
**Nœud client :** VM `sae-client` (hostname Linux affiché `vbox`), Tailscale `100.64.0.3`  
**Nœud serveur :** VM `sae-server-vm`, Tailscale `100.64.0.4`  
**Nom de test :** `datamining.sae.fr` (nom historique de laboratoire)  
**Statut :** connectivité, validation TLS stricte avec `curl`, validation NSS de la CA et de la feuille serveur, et contrôle visuel Brave après `Ctrl+0` confirmés pour le nom historique.  
**Note de sécurité :** cette validation porte sur un certificat auto-signé de laboratoire, pas sur un certificat public ni sur le domaine principal `dataminer.sae.fr`.

---

> **Périmètre des preuves :** les résultats décrits ci-dessous sont l'historique des essais TLS sur le réseau Tailscale (`100.64.0.3`/`.4`) et le nom `datamining.sae.fr`. Les captures fournies le 24 décembre 2026 montrent un autre état/contexte : interfaces `192.168.100.1`/`.2` et VirtualHosts d'exemple `www.example.com`, `www.exemple1.fr`, `www.exemple2.eu`. Elles sont conservées séparément dans [les preuves terminal](../../projet/tests-manuels/PREUVES_TERMINAL.md); elles ne valident ni le certificat historique ni le VirtualHost SAE documenté ici.

## 1. Synthèse

### Re-test récent sur le serveur (`100.64.0.4`)

Un nouvel appel du générateur depuis `sae-server` a rapporté les résultats suivants : ping vers `100.64.0.3` réussi; GET HTTP accueil et `/api/offers` réussis au niveau curl; HTTPS avec `-k` réussi; HTTPS strict échoué avec code curl `60`; inspection du certificat, `apache2ctl configtest` et `apachectl -S` retournés avec code `0`. Les tests unitaires ont également retourné `0`. Le transcript communiqué ne contient ni le texte exact de l'erreur curl 60, ni le code HTTP affiché, ni les champs du certificat; le détail est à examiner dans les fichiers générés localement sur la VM (`PREUVES_TERMINAL_server.md` et PNG). Cette exécution confirme que le service TLS répond lorsqu'on ignore la validation, mais **ne confirme pas** la confiance TLS stricte. Elle est postérieure et distincte des validations historiques réussies rapportées ci-dessous.


Les premiers essais visaient `https://100.127.64.111/`, mais cette adresse n’apparaissait pas dans le `tailscale status` du client et la connexion TCP au port 443 expirait. La VM serveur réellement présente dans le tailnet était `sae-server-vm`, à l’adresse `100.64.0.4`.

Depuis le client, `tailscale ping 100.64.0.4` a reçu des réponses par le relais `DERP(maison)`. Une requête HTTPS directe vers l’adresse IP a ensuite abouti en TLS 1.3 et Apache a répondu HTTP 200, mais le certificat présenté était `CN=sae-server.webclient.fr` et était auto-signé. Cette requête IP ne sélectionnait pas le VirtualHost attendu pour le nom historique.

Une vérification utilisant SNI et le Host du nom `datamining.sae.fr`, en le résolvant temporairement vers `100.64.0.4`, a confirmé :

- SAN `DNS:datamining.sae.fr` correspondant au nom demandé ;
- certificat accepté par le magasin système utilisé par `curl` (`SSL certificate verify ok`) ;
- réponse HTTP `200 OK`.

Dans Brave, une première capture de `https://datamining.sae.fr/` montrait `NET::ERR_CERT_AUTHORITY_INVALID`. Le certificat public de SHA-256 `67:EE:92:A0:57:1A:C2:0C:E1:D4:98:BE:82:C9:6C:10:20:1E:06:EE:A2:5A:35:66:57:40:40:07:5A:4B:F5:8B` a ensuite été importé dans la base NSS de l’utilisateur avec l’étiquette `SAE datamining.sae.fr` et le drapeau `C,,`. Une capture ultérieure montre la page d’accueil rendue dans Brave sous `datamining.sae.fr`, sans interstitiel d’erreur visible. Le certificat serveur initial, lui-même `CA:TRUE`, échouait au contrôle NSS d’usage serveur (`Certificate type not approved for application`). Une feuille dédiée `CA:FALSE`, avec `keyUsage` de serveur, `extendedKeyUsage=serverAuth` et SAN `DNS:datamining.sae.fr`, a ensuite été créée et configurée dans Apache. L’utilisateur a confirmé `openssl verify ... -purpose sslserver -verify_hostname datamining.sae.fr` avec `/tmp/datamining.sae.fr-server.crt: OK`; `certutil -O` a construit la chaîne vers la CA, et `certutil -V` a répondu `certificate is valid` pour la CA en usage CA et pour la feuille en usage serveur. Le contrôle NSS strict est désormais réussi.

---

## 2. Topologie observée

| Nœud | Rôle | Adresse Tailscale | Nom affiché dans `tailscale status` |
|---|---|---:|---|
| `sae-client` | VM cliente | `100.64.0.3` | `sae-client-vm` |
| Hôte HP | Hôte physique | `100.64.0.1` | `hpelite` |
| Hôte distant | Hôte physique | `100.64.0.2` | `pc-distant-2` |
| `sae-server` | VM Apache/SAE | `100.64.0.4` | `sae-server-vm` |

L’état Tailscale affichait également : `Some peers are advertising routes but --accept-routes is false`. Cette alerte n’a pas empêché le ping vers le pair ni les connexions HTTPS vers `100.64.0.4`.

---

## 3. Certificat et configuration Apache vérifiés

### Commandes utiles à la génération et à l'inspection (procédure)

Les commandes de cette sous-section sont une procédure reproductible, et non des résultats de la capture VirtualHosts d'exemple. Le certificat historique observé ailleurs dans ce rapport a ses propres SAN et chaîne; ne pas remplacer ses résultats par un certificat de démonstration.

Pour une feuille de certificat auto-signée de démonstration (le format minimal ci-dessous peut manquer de SAN et n'est pas recommandé pour un serveur moderne) :

```bash
sudo openssl req -x509 -nodes -days 365 -newkey rsa:2048 \\
  -keyout /etc/ssl/private/exemple.key \\
  -out /etc/ssl/certs/exemple.crt \\
  -subj '/C=FR/ST=PACA/L=Nice/O=IUT/CN=www.exemple.com'
```

Pour une configuration réelle, utiliser une feuille `CA:FALSE` avec SAN exact (`DNS:datamining.sae.fr` dans les essais historiques), `keyUsage` adapté et `extendedKeyUsage=serverAuth`; la CA de labo doit être distribuée comme autorité de confiance séparément. Ne jamais publier la clé privée.

Commandes d'inspection et de validation :

```bash
sudo apache2ctl configtest
sudo apachectl -S
sudo apachectl -M | grep -E 'ssl|rewrite|headers'
openssl s_client -connect 100.64.0.4:443 -servername datamining.sae.fr </dev/null 2>/dev/null \\
  | openssl x509 -noout -subject -issuer -dates -ext subjectAltName
curl -v --resolve datamining.sae.fr:443:100.64.0.4 https://datamining.sae.fr/
curl -k -sS -o /dev/null -w '%{http_code}\\n' https://datamining.sae.fr/
```

Le dernier `curl -k` est seulement diagnostique et ne vérifie pas la confiance. Le test strict consigné plus haut n'utilise pas `-k`. Les commandes d'inspection ci-dessus sont des procédures; les résultats historiques ne sont attribués qu'aux commandes explicitement consignées dans les sections précédentes.

### Certificat historique

Sur `sae-server`, les commandes exécutées ont montré :

- chemin : `/etc/ssl/certs/datamining.sae.fr.crt` ;
- sujet et émetteur : `CN=datamining.sae.fr` (certificat auto-signé) ;
- validité observée : du 21 décembre 2026 au 25 mars 2029 ;
- SAN : `DNS:datamining.sae.fr` ;
- clé privée : `/etc/ssl/private/datamining.sae.fr.key`, lisible par root.

Les empreintes SHA-256 des clés publiques dérivées du certificat et de la clé privée étaient identiques (`024ada0e…6e36d81`) : la paire correspond.

### VirtualHosts actifs

La sortie de `grep` a montré que `/etc/apache2/sites-enabled/sae.conf` référence déjà :

```apache
SSLCertificateFile /etc/ssl/certs/datamining.sae.fr.crt
SSLCertificateKeyFile /etc/ssl/private/datamining.sae.fr.key
```

Ce VirtualHost déclare `webclient.fr` et des alias dont `datamining.sae.fr`. Un autre fichier actif, `sae-domain-datamining-fr.conf`, utilise le certificat Debian `ssl-cert-snakeoil.pem` et sa clé correspondante.

La différence entre les certificats observés est compatible avec une sélection de VirtualHost différente : un accès direct à l’IP sans nom SNI/Host peut présenter le certificat du VirtualHost par défaut; le test avec `datamining.sae.fr` sélectionne le VirtualHost attendu.

---

## 4. Résultats des tests

### 4.1 Ancienne adresse Tailscale

Commande :

```bash
curl -kIv --connect-timeout 10 https://100.127.64.111/
```

Résultat : timeout de connexion TCP au port 443 après 10 secondes. Cette adresse n’était pas présente dans le `tailscale status` partagé et ne doit pas être utilisée pour cette VM à la place de l’adresse observée `100.64.0.4`.

### 4.2 Connectivité Tailscale vers le serveur actuel

Commande :

```bash
tailscale ping 100.64.0.4
```

Résultat : plusieurs réponses `pong from sae-server-vm (100.64.0.4) via DERP(maison)` en environ 10 à 23 ms.

### 4.3 HTTPS par IP (diagnostic uniquement)

Commande :

```bash
curl -kIv --connect-timeout 10 https://100.64.0.4/
```

Résultat : connexion TLS 1.3 et réponse Apache `HTTP/1.1 200 OK`. Le certificat présenté était `CN=sae-server.webclient.fr`, auto-signé. L’option `-k` contourne la validation TLS et ne constitue pas une preuve de confiance. L’URL par IP ne correspond pas au SAN de `datamining.sae.fr`.

### 4.4 HTTPS avec le nom couvert par le certificat

Commande :

```bash
curl -Iv --connect-timeout 10 \
  --resolve datamining.sae.fr:443:100.64.0.4 \
  https://datamining.sae.fr/
```

`--resolve` force seulement cette requête à joindre l’IP `100.64.0.4`; il conserve le nom d’hôte pour SNI, la validation du SAN et l’en-tête HTTP Host.

Résultat observé :

```text
subject: CN=datamining.sae.fr
subjectAltName: host "datamining.sae.fr" matched cert's "datamining.sae.fr"
issuer: CN=datamining.sae.fr
SSL certificate verify ok.
HTTP/1.1 200 OK
Server: Apache/2.4.72 (Debian)
```

Le magasin système consulté par `curl` faisait donc confiance au certificat public auto-signé pour le nom historique utilisé dans cette requête.

### 4.5 Brave

Une capture de Brave à `https://datamining.sae.fr` montrait :

```text
Votre connexion n'est pas privée
NET::ERR_CERT_AUTHORITY_INVALID
```

Cette preuve établit que Brave ne faisait pas confiance à l’autorité au moment de la capture, même si le `curl` strict réussissait. Une importation du certificat dans la base NSS de l’utilisateur Brave a été proposée, suivie d’un redémarrage du navigateur. La réussite de cette opération n’est pas attestée par les éléments disponibles.

---

## 5. Procédure de validation reproductible

### Depuis `sae-client` : vérifier le pair et HTTPS strict

```bash
tailscale status
tailscale ping 100.64.0.4

curl -Iv --connect-timeout 10 \
  --resolve datamining.sae.fr:443:100.64.0.4 \
  https://datamining.sae.fr/
```

Ne pas utiliser `-k` pour le contrôle de confiance. `--resolve` permet de valider le certificat par son nom sans dépendre du DNS public.

### Accès navigateur avec résolution locale

Pour naviguer sans `--resolve`, la VM cliente doit résoudre le nom historique vers l’adresse Tailscale actuelle. Vérifier d’abord l’entrée existante :

```bash
getent hosts datamining.sae.fr
```

Si nécessaire, ajouter l’entrée locale :

```bash
grep -qE '(^|[[:space:]])datamining\.sae\.fr([[:space:]]|$)' /etc/hosts \
  || echo '100.64.0.4 datamining.sae.fr' | sudo tee -a /etc/hosts
```

Puis ouvrir :

```text
https://datamining.sae.fr/
```

L’entrée `/etc/hosts` est locale à la VM; elle n’altère pas le DNS public. Elle devra être mise à jour si l’adresse Tailscale de la VM serveur change.

### Si Brave affiche encore `NET::ERR_CERT_AUTHORITY_INVALID`

Si le `curl` strict réussit mais Brave conserve l’avertissement, importer le certificat public de la CA dans le magasin NSS de l’utilisateur, puis fermer complètement et relancer Brave :

```bash
sudo apt update
sudo apt install -y libnss3-tools

mkdir -p "$HOME/.pki/nssdb"
if ! certutil -L -d "sql:$HOME/.pki/nssdb" >/dev/null 2>&1; then
  certutil -N --empty-password -d "sql:$HOME/.pki/nssdb"
fi

certutil -A \
  -d "sql:$HOME/.pki/nssdb" \
  -n "SAE datamining.sae.fr" \
  -t "C,," \
  -i /usr/local/share/ca-certificates/datamining.sae.fr.crt
```

Vérifier l’import :

```bash
certutil -L -d "sql:$HOME/.pki/nssdb"
```

Ne jamais copier la clé privée `/etc/ssl/private/datamining.sae.fr.key` dans le client, le navigateur, une ISO ou le dépôt.

---

## 6. Conclusion et statut de suivi

- **Connectivité Tailscale vers `100.64.0.4` : réussie.**
- **HTTPS Apache par IP : réussi en transport et HTTP 200, mais non validant pour la confiance ou le nom; le test employait `-k`.**
- **HTTPS strict avec `datamining.sae.fr` via `curl` : réussi**, certificat approuvé et SAN correspondant, réponse HTTP 200.
- **Brave : page affichée** dans la capture sous le nom historique après import de confiance; aucun interstitiel d’erreur n’est visible. La capture ne consigne pas explicitement si l’avertissement précédent avait été contourné; le certificat serveur feuille est depuis validé par NSS.
- **Vérification NSS stricte : réussie** après remplacement du certificat CA présenté par Apache par une feuille serveur signée par cette CA. `certutil -O` affiche la chaîne CA → feuille et `certutil -V` répond `certificate is valid` pour la CA (`-u L`) et la feuille (`-u V`).
- **Contrôle visuel navigateur demandé dans la fiche de campagne : réussi** : l’utilisateur confirme avoir appliqué `Ctrl+0`; la capture montre `https://datamining.sae.fr/` chargé dans Brave sans page d’avertissement TLS et la mise en page de l’accueil visible sans débordement horizontal. La partie basse de la page continue sous la fenêtre et se consulte par défilement normal.
- **Accès à `100.127.64.111` : échec/ancienne adresse** dans le contexte du test; l’adresse courante observée du serveur était `100.64.0.4`.
- **Nom de production principal `dataminer.sae.fr` : hors validation de ce rapport.** Le certificat testé ne couvre que le nom historique `datamining.sae.fr`.

Le certificat actuel est auto-signé et `CA:TRUE`, comme documenté dans la fiche de fonctionnalité. Cette configuration de laboratoire ne doit pas être présentée comme une chaîne publique ou une PKI durable. Toute évolution vers `dataminer.sae.fr` doit émettre/configurer un certificat qui couvre ce nom, déployer sa confiance aux clients, et répéter les validations strictes sans `-k`.
