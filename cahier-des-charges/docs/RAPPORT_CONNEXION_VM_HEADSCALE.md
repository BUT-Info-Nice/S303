# Rapport technique — Connexion des VM SAE via Headscale

**Sujet :** établir et vérifier la communication entre `sae-client` et `sae-server` hébergées sur deux hôtes physiques distincts  
**Statut :** liaison réseau et HTTP/API vérifiées  
**Domaine interne de démonstration :** `datamining.sae.fr`  
**Périmètre :** VirtualBox, Debian, Headscale/Tailscale, Apache et résolution locale du nom de domaine

---

## 1. Synthèse exécutive

> **Ajout de périmètre — captures réseau du 24 décembre 2026 :** deux captures `ip a` fournies ultérieurement montrent serveur `enp0s3=10.0.2.15/24`, `enp0s8=192.168.100.1/24` et client `enp0s3=10.0.2.15/24`, `enp0s8=192.168.100.2/24`. Elles sont référencées dans [les preuves terminal](../../projet/tests-manuels/PREUVES_TERMINAL.md). Elles ne montrent pas l'interface Tailscale et leur `enp0s8` diffère du `192.168.56.10/24` rapporté pour le serveur dans le contexte historique ci-dessous. Elles sont donc consignées comme une observation distincte, sans conclure que les deux descriptions représentent le même instantané de configuration. La capture Apache associée montre les VHosts d'exemple et non `sae.conf`.


Les hôtes physiques communiquaient déjà sur le réseau Headscale : le ThinkPad était `100.64.0.2` et le HP EliteDesk `100.64.0.1`. Cette connectivité ne rendait pas automatiquement les VM joignables entre elles : chaque VM est un nœud réseau distinct.

La solution retenue a été d’installer/activer Tailscale **dans chaque VM** et de les inscrire au même serveur Headscale, à l’adresse de contrôle `https://headscale.dress-shot.app`.

| Nœud | Rôle | Adresse Tailscale | Résultat |
|---|---|---:|---|
| `hpelite` | Hôte physique HP, Headscale/Coolify | `100.64.0.1` | Actif |
| `pc-distant-2` | Hôte physique ThinkPad | `100.64.0.2` | Actif |
| VM `sae-client` (`hostname` invité `vbox`) | Client | `100.64.0.3` | Inscrite ; l’étiquette Headscale affichée est restée `sae-server-vm` lors du dernier contrôle |
| VM `sae-server` | Serveur SAE / Apache | `100.64.0.4` | Inscrite sous `sae-server-vm` |

Depuis la VM cliente, `tailscale ping 100.64.0.4` a reçu des réponses, et `curl` vers le serveur a retourné **HTTP 200** pour la page d’accueil ainsi que pour `/api/offers`.

Le nom `datamining.sae.fr` a ensuite été configuré comme **nom local de test** : `/etc/hosts` du client le fait pointer vers `100.64.0.4`, et Apache possède l’alias HTTP correspondant. Les requêtes HTTP vers ce nom ont également retourné **HTTP 200**.

---

## 2. Topologie constatée

### Hôtes physiques

- **ThinkPad Debian 13** : Tailscale `100.64.0.2` ; héberge la VM VirtualBox `sae-client`.
- **HP EliteDesk Debian 13** : réseau local `192.168.1.26/24`, Tailscale `100.64.0.1` et conteneur Headscale `headscale/headscale:v0.29.3` ; héberge la VM VirtualBox `sae-server`.
- URL de contrôle Headscale configurée sur les hôtes : `https://headscale.dress-shot.app`.

### VM serveur

`sae-server` a été observée avec :

- `enp0s3` : `10.0.2.15/24` (NAT VirtualBox) ;
- `enp0s8` : `192.168.56.10/24` (Host-only local au HP) ;
- interface Tailscale : `100.64.0.4` après inscription.

### VM cliente

La VM cliente, nom d’hôte Linux `vbox`, a été observée initialement avec `enp0s3` et `10.0.2.15/24`. Elle a ensuite rejoint Headscale sous `100.64.0.3`.

Les interfaces Host-only `vboxnet0` n’assurent une liaison qu’entre VM sur **un même hôte VirtualBox**. Elles ne relient pas les deux hôtes physiques. Pour cette topologie répartie sur deux PC, le réseau overlay Headscale des deux invités est la liaison retenue.

### Distinction entre le serveur SAE et Coolify

- `100.64.0.1` est l’hôte HP, où tourne Headscale/Coolify.
- `100.64.0.4` est la VM `sae-server`, où Apache sert le site et l’API SAE.
- Coolify répondait sur `http://100.64.0.1:8000` avec une redirection vers `/login`.
- Une requête à l’IP sans domaine sur le proxy Coolify a précédemment retourné 404 : c’est distinct du VirtualHost Apache SAE qui répond sur `100.64.0.4`.

---

## 3. Décisions et éléments importants

### Pourquoi les hôtes seuls ne suffisaient pas

Les commandes `tailscale status` exécutées sur le ThinkPad et le HP montraient les hôtes `.2` et `.1`. Elles ne prouvaient pas que les invités étaient inscrits. Les VM ont chacune reçu leur propre adresse : `.3` et `.4`.

### Headscale

- Conteneur relevé : `headscale-x1kqfxduqlxor4bkzjehogh0`.
- Version relevée : `v0.29.3`.
- Utilisateur Headscale : `jojokes`, ID numérique `1`.
- Création des clés : `headscale preauthkeys create --user 1 --expiration 1h`.
- Les clés d’inscription sont à usage unique par défaut et expiraient après une heure dans la procédure utilisée. Elles ne sont jamais à inscrire dans un rapport, un dépôt Git ou une conversation.

### Résolution du nom

`datamining.sae.fr` est utilisé ici comme **nom privé local de laboratoire**, pas comme preuve de propriété du domaine public `sae.fr`. L’entrée ajoutée au `/etc/hosts` de la VM cliente est locale à cette VM et n’a modifié aucun DNS public.

Le nom de domaine recommandé antérieurement dans les notes projet était `datamining.fr`, mais sa résolution observée (`85.236.155.233`) était publique et ne pointait pas vers le serveur. Le projet n’a pas établi qu’il possède ce domaine. Ne jamais modifier son DNS public sans autorisation.

---

## 4. Procédure reproductible

> Les commandes `VBoxManage` et `docker` s’exécutent sur l’hôte approprié. Les commandes `tailscale`, `hostname`, `ip` et `curl` de validation sont exécutées dans l’invité indiqué. Ne pas confondre le terminal du HP, celui du ThinkPad et les sessions SSH vers les invités.

### 4.1. Vérifier le serveur Headscale sur le HP

```bash
docker ps --format 'table {{.Names}}\t{{.Image}}' | grep -i headscale
docker exec -it headscale-x1kqfxduqlxor4bkzjehogh0 headscale users list
```

Résultat observé : conteneur Headscale `v0.29.3` et utilisateur `jojokes` d’ID `1`.

Créer une clé temporaire séparée par VM :

```bash
docker exec -it headscale-x1kqfxduqlxor4bkzjehogh0 \
  headscale preauthkeys create --user 1 --expiration 1h
```

Ne pas réutiliser une clé déjà consommée. En cas de message `authkey already used`, créer une nouvelle clé et la réserver à un seul invité. Ne jamais transmettre la valeur de la clé.

### 4.2. Installer Tailscale dans `sae-server`

Connexion depuis l’hôte HP, via le port NAT VirtualBox :

```bash
ssh -p 2222 sae@127.0.0.1
```

Sur `sae@sae-server`, le paquet APT `tailscale` n’était pas disponible dans les sources alors configurées. Après constat de cet échec, l’installation a été faite via l’installateur officiel Tailscale, puis le service a été activé :

```bash
curl -fsSL https://tailscale.com/install.sh | sh
sudo systemctl enable --now tailscaled
```

Inscrire la VM avec une clé Headscale fraîche, sans afficher la clé à l’écran :

```bash
read -rsp 'Clé Headscale serveur : ' TS_AUTHKEY; echo
sudo tailscale up \
  --login-server=https://headscale.dress-shot.app \
  --authkey="$TS_AUTHKEY" \
  --hostname=sae-server-vm \
  --accept-dns=false
unset TS_AUTHKEY
```

Contrôler l’inscription :

```bash
tailscale status
tailscale ip -4
```

Adresse obtenue : `100.64.0.4`.

### 4.3. Inscrire la VM cliente

La VM `sae-client` est accessible depuis l’hôte ThinkPad par son transfert SSH client :

```bash
ssh -p 2232 sae@127.0.0.1
```

Installer/activer le client Tailscale dans l’invité s’il est absent, puis appliquer la même URL Headscale avec une **autre** clé et un autre nom :

```bash
read -rsp 'Clé Headscale cliente : ' TS_AUTHKEY; echo
sudo tailscale up \
  --login-server=https://headscale.dress-shot.app \
  --authkey="$TS_AUTHKEY" \
  --hostname=sae-client-vm \
  --accept-dns=false
unset TS_AUTHKEY
```

Adresse observée : `100.64.0.3`.

> L’installation exacte du paquet Tailscale dans la VM cliente n’a pas été consignée dans la sortie partagée. La présence du client, son inscription et son adresse `100.64.0.3` ont en revanche été vérifiées.

### 4.4. Vérifier la liaison VM-à-VM

Depuis `sae-client` :

```bash
tailscale status
tailscale ping 100.64.0.4
curl -i --connect-timeout 5 http://100.64.0.4/api/offers
curl -I --connect-timeout 5 http://100.64.0.4/
```

Résultats observés : réponses de `sae-server-vm`, HTTP `200 OK` pour la page HTML et l’API, catalogue JSON de neuf offres.

Le trajet `DERP(maison)` est un relais Tailscale fonctionnel. Il peut ajouter de la latence ; il n’empêche pas les échanges HTTP. Le message `Some peers are advertising routes but --accept-routes is false` est un avertissement sur les routes annoncées, pas un échec de la communication directe entre ces deux nœuds.

### 4.5. Configurer le nom interne `datamining.sae.fr`

#### Dans la VM cliente

Ajouter une surcharge locale vers l’IP Tailscale de la VM serveur :

```bash
grep -q 'datamining.sae.fr' /etc/hosts \
  || echo '100.64.0.4 datamining.sae.fr' | sudo tee -a /etc/hosts
getent hosts datamining.sae.fr
```

Résultat attendu et observé : `100.64.0.4 datamining.sae.fr`.

Cette modification n’existe que dans le fichier `/etc/hosts` de cette VM. C’est pour cela que `curl http://datamining.sae.fr` exécuté depuis `sae-server` ne résolvait pas le nom tant qu’aucune entrée n’avait été ajoutée dans son propre `/etc/hosts`.

#### Dans Apache de `sae-server`

Fichier utilisé : `/etc/apache2/sites-available/sae.conf`. Les deux VirtualHosts ont initialement `ServerName webclient.fr` et des alias internes.

L’alias a été ajouté au VirtualHost HTTP `*:80`, sans modifier l’alias HTTPS :

```text
ServerAlias sae-server sae-server.webclient.fr 192.168.56.10 datamining.sae.fr
```

Puis la configuration a été validée et rechargée :

```bash
sudo apachectl configtest
sudo systemctl reload apache2
```

Résultat observé : `Syntax OK`.

#### Vérification depuis `sae-client`

```bash
curl -I http://datamining.sae.fr/
curl -i http://datamining.sae.fr/api/offers
```

Résultats observés : HTTP `200 OK` pour la page et l’API.

---

## 5. Échecs rencontrés et leur interprétation

### `tailscale` absent dans la VM serveur

APT retournait `Impossible de trouver le paquet tailscale`, puis systemd indiquait que `tailscaled.service` n’existait pas. Le paquet n’était pas configuré dans les dépôts de cette VM. L’installation officielle Tailscale a résolu ce blocage.

### `authkey already used`

Une clé à usage unique avait déjà été consommée. Une nouvelle clé Headscale a été créée et utilisée pour le serveur. Toujours créer une clé distincte par nouvel appareil.

### `tailscale up` depuis `root@hpEliteServer`

Cette commande visait l’hôte physique HP, déjà membre du tailnet en `100.64.0.1`, et non la VM `sae-server`. Tailscale a refusé le changement de paramètres incomplets. Les commandes d’inscription des VM doivent être lancées dans les VM, pas sur l’hôte.

### `100.64.0.4 is local Tailscale IP`

Ce message signifie que la commande `tailscale ping` a été exécutée depuis le serveur lui-même. Pour tester le trajet VM-à-VM, la commande doit partir de `sae-client` vers `100.64.0.4`.

### Nom introuvable depuis le serveur

L’entrée `/etc/hosts` avait été ajoutée uniquement sur la VM cliente. `/etc/hosts` n’est pas partagé entre les machines. Pour que le serveur lui-même résolve le nom, ajouter séparément l’entrée locale :

```bash
echo '100.64.0.4 datamining.sae.fr' | sudo tee -a /etc/hosts
```

Ce n’est pas nécessaire pour que le navigateur du client joigne le serveur.

### HTTP versus HTTPS

HTTP et l’API ont été vérifiés avec succès. Le `ServerAlias datamining.sae.fr` a été confirmé dans le VirtualHost `*:80`, mais pas dans le VirtualHost `*:443`. HTTPS sur le nom interne n’est donc **pas documenté comme validé**.

Le certificat snakeoil/self-signé du labo n’est pas un certificat valide pour `datamining.sae.fr`. Le succès d’un `curl -k` ne valide que le transport TLS, pas le nom ni la confiance du certificat. Ne pas saisir d’identifiants sur une page dont le certificat n’a pas été vérifié.

---

## 6. Vérifications finales attestées

| Vérification | Source | Résultat |
|---|---|---|
| Hôtes présents dans Headscale | ThinkPad et HP | `.2` et `.1` actifs |
| VM serveur présente dans Headscale | `sae-server` | `100.64.0.4`, `sae-server-vm` |
| VM cliente présente dans Headscale | `sae-client` | `100.64.0.3` |
| Tailscale ping VM cliente → serveur | `sae-client` vers `.4` | Pongs reçus via DERP |
| API directe par IP Tailscale | `http://100.64.0.4/api/offers` | HTTP 200, neuf offres |
| Site par IP Tailscale | `http://100.64.0.4/` | HTTP 200, `text/html` |
| Résolution locale du domaine | `/etc/hosts` sur client | `datamining.sae.fr` → `100.64.0.4` |
| Site par domaine local | `http://datamining.sae.fr/` depuis client | HTTP 200 |
| API par domaine local | `http://datamining.sae.fr/api/offers` depuis client | HTTP 200 |
| VirtualHost Apache HTTP | serveur `sae-server` | `apachectl configtest` : `Syntax OK` |
| HTTPS par domaine | aucun résultat fourni | Non validé |

---

## 7. Sécurité et limites

1. **Aucune clé Headscale ne doit figurer dans un rapport.** Une clé a été copiée dans le fil de dépannage. Elle doit être considérée divulguée : l’expirer/supprimer si elle est encore valide, vérifier les appareils inscrits, et ne jamais la réutiliser.
2. Les sorties `curl -i` ont inclus des valeurs `Set-Cookie: PHPSESSID`. Elles ont été omises de ce rapport. Ne pas publier d’identifiants de session.
3. `datamining.sae.fr` a été utilisé comme nom interne avec `/etc/hosts`. La propriété ou le contrôle public du domaine `sae.fr` n’a pas été établi. Ne pas créer d’enregistrement DNS public sous ce domaine sans autorisation.
4. Le site utilise HTTP. Headscale chiffre le transport de l’overlay, mais le navigateur n’a pas de certificat HTTPS vérifié pour le nom interne. Ne pas considérer cela comme une configuration HTTPS de production.
5. Le test API de neuf offres est une requête de lecture. Les actions de création de compte, panier et commande peuvent écrire en base : vérifier la base configurée avant ces essais.
6. La VM cliente apparaissait parfois dans `tailscale status` avec l’étiquette `sae-server-vm` malgré une tentative de renommage. Les adresses IP ont permis de distinguer les nœuds sans ambiguïté pendant les tests. Le nom de nœud client doit être nettoyé et vérifié dans Headscale si une identification par nom est souhaitée.

---

## 8. Exploitation courante

### Adresses à retenir

- Hôte HP : `100.64.0.1` (`hpelite`).
- Hôte ThinkPad : `100.64.0.2` (`pc-distant-2`).
- VM cliente : `100.64.0.3` (nom Headscale observé à vérifier).
- VM serveur : `100.64.0.4` (`sae-server-vm`).
- Site et API internes depuis le client : `http://datamining.sae.fr/` et `http://datamining.sae.fr/api/offers`.

### Contrôles rapides

Dans les deux VM :

```bash
tailscale status
tailscale ip -4
```

Depuis la VM cliente :

```bash
tailscale ping 100.64.0.4
curl -sS -o /dev/null -w 'HTTP %{http_code}\n' http://datamining.sae.fr/
curl -sS -o /dev/null -w 'API HTTP %{http_code}\n' http://datamining.sae.fr/api/offers
```

Sur la VM serveur :

```bash
sudo systemctl is-active apache2
sudo apachectl configtest
```

---

## 9. Recommandations pour pérenniser

- Mettre l’entrée `datamining.sae.fr → 100.64.0.4` dans un DNS interne contrôlé (ou Tailscale/Headscale DNS si configuré) plutôt que de maintenir `/etc/hosts` manuellement sur chaque client.
- Garder les adresses Tailscale variables dans les diagnostics ; elles peuvent changer lors d’une nouvelle inscription si des appareils sont recréés.
- Renommer le nœud client depuis Headscale ou le client Tailscale et vérifier `tailscale status` depuis chaque VM.
- Vérifier les preauth keys restantes et expirer immédiatement toute clé partagée, consommée ou devenue inutile.
- Pour HTTPS interne, utiliser un nom sous un domaine contrôlé et une autorité de certification de labo installée sur les clients, ou un certificat Tailscale adapté à une configuration qui le prend en charge. Ne pas ajouter le nom au VirtualHost TLS sans certificat correspondant.
- Conserver l’IP Host-only `192.168.56.10` pour l’administration locale sur l’hôte HP si nécessaire, mais utiliser l’IP Tailscale `100.64.0.4` entre les VM séparées par des hôtes physiques.

---

## 10. Conclusion

La connexion complète VM cliente → Headscale → VM serveur est opérationnelle. La preuve fonctionnelle est la combinaison de `tailscale ping` réussi, de la réponse HTTP 200 du site Apache et de la réponse HTTP 200 de l’API, d’abord par IP Tailscale puis via l’alias interne `datamining.sae.fr` résolu localement sur la VM cliente.

Le DNS public et le HTTPS vérifié ne font pas partie du résultat obtenu : le nom est local au labo, l’alias TLS n’a pas été validé et le certificat actuel n’est pas attesté comme valide pour ce nom.
