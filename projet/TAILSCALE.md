# Tailscale pour le projet DataMining

**Projet :** SAE S3.01 — Société de Data Mining  
**Document :** guide d’installation, d’intégration, d’exploitation et de dépannage  
**Date :** 2026-12-07  
**Statut :** guide opérationnel

---

## 1. Objectif

Ce document explique comment utiliser **Tailscale** pour connecter de manière privée et chiffrée :

- le poste client ;
- la VM `sae-client` ;
- la VM `sae-server` ;
- éventuellement la machine hôte et les machines des membres du groupe.

Il adapte Tailscale à l’architecture existante du projet :

- Apache + PHP ;
- MariaDB/MySQL ;
- BIND9 ;
- Postfix/Dovecot ;
- phpMyAdmin ;
- SSH/SFTP ;
- rsync et sauvegardes ;
- front-end statique et API `/api`.

> **Important :** Tailscale ne copie pas les PC et ne duplique pas les machines. Il crée un réseau privé virtuel, appelé **Tailnet**, dans lequel les machines autorisées peuvent communiquer comme si elles étaient sur le même réseau local.

La VM `sae-server` peut être installée avec le
[preseed Debian du projet](../cahier-des-charges/docs/PRESEED_SERVER.md), qui
préconfigure déjà Apache, MariaDB, BIND9, Postfix/Dovecot et le pare-feu pour le
host-only et la plage Tailscale.

---

## 2. Rappel de l’architecture actuelle

Sans Tailscale, le projet utilise VirtualBox :

| Élément | Adresse / accès actuel |
|---|---|
| Machine hôte | `127.0.0.1` |
| VM serveur `sae-server` | `192.168.56.10` |
| VM client `sae-client` | `192.168.56.20` |
| SSH serveur | `127.0.0.1:2222` vers `sae-server:22` |
| SSH client | `127.0.0.1:2232` vers `sae-client:22` |
| Réseau host-only | `192.168.56.0/24` |
| Internet des VM | NAT VirtualBox |

Cette configuration fonctionne lorsque les VM sont sur la même machine hôte. Elle devient insuffisante lorsque :

- les deux PC sont sur des réseaux différents ;
- l’IUT bloque le trafic entre machines ;
- le host-only n’est pas disponible ;
- les VM sont sur deux hôtes physiques distincts ;
- les adresses `192.168.56.x` entrent en conflit avec un autre réseau.

Tailscale ajoute alors une interface réseau privée `tailscale0` et une adresse IP en `100.64.0.0/10`.

---

## 3. Principe de fonctionnement

Tailscale crée des tunnels chiffrés **WireGuard** entre les appareils autorisés.

Il peut utiliser :

1. une connexion directe entre les deux machines ;
2. un relais DERP si le réseau bloque UDP ;
3. plus rarement un relais pair dans le Tailnet.

Dans tous les cas, le trafic applicatif reste chiffré entre les nœuds Tailscale.

### 3.1 Ce que Tailscale apporte

- une adresse IP privée stable par machine ;
- un nom DNS privé avec **MagicDNS** ;
- du chiffrement sans configurer WireGuard manuellement ;
- des règles d’accès centralisées ;
- du SSH privé ;
- du HTTPS privé avec **Tailscale Serve** ;
- une connexion possible derrière plusieurs niveaux de NAT.

### 3.2 Ce que Tailscale ne remplace pas

- l’authentification de l’application ;
- la protection CSRF ;
- la gestion des mots de passe ;
- les sauvegardes ;
- BIND9 pour la zone `webclient.fr` ;
- la configuration TLS de Postfix/Dovecot ;
- la sécurité de la base MariaDB ;
- les règles de pare-feu de l’IUT.

---

## 4. Choix de déploiement recommandé

### 4.1 Deux PC physiques

Installer Tailscale :

- sur le PC client ;
- sur le PC serveur ;
- éventuellement sur la machine hôte des VM.

Chaque machine doit être authentifiée dans le **même Tailnet**.

### 4.2 Deux VM sur une même machine hôte

Installer Tailscale **à l’intérieur de chaque VM** :

- `sae-client` ;
- `sae-server`.

Installer Tailscale uniquement sur l’hôte ne place pas automatiquement les VM dans le Tailnet.

### 4.3 Architecture cible recommandée

```text
 PC client / sae-client                    sae-server
  Tailscale 100.x.y.z                       Tailscale 100.x.y.w
          \                                     /
           \                                   /
            \________ TailNet privé __________/
                           |
                           | WireGuard direct ou DERP
                           |
                +----------+------------------+
                |                             |
          Apache :80 / Serve :443       MariaDB :3306
          API /api / phpMyAdmin          BIND9 :53
          SSH / SFTP :22                 Postfix / Dovecot
          rsync / sauvegardes             sauvegardes 6 mois
```

---

## 5. Prérequis

### 5.1 Machines

- Debian 12 pour les VM du projet ;
- un compte Tailscale avec le même Tailnet pour les deux machines ;
- un accès `sudo` sur chaque VM ;
- une connexion Internet sortante depuis chaque VM ;
- le module noyau `tun` disponible.

### 5.2 Réseau

Dans la majorité des cas, Tailscale fonctionne sans ouvrir de port entrant. Les flux sortants utiles sont :

| Flux | Rôle |
|---|---|
| TCP `443` vers Internet | coordination, DERP, HTTPS |
| UDP `3478` vers Internet | STUN et traversée NAT |
| UDP depuis `41641` vers Internet | tunnels WireGuard directs |
| TCP `80` vers Internet | secours de coordination et détection de portail captif |

Le port UDP `41641` est le port par défaut. Il peut être modifié.

Si l’IUT bloque UDP, Tailscale peut souvent fonctionner en relais DERP via TCP `443`, avec des performances moins bonnes.

### 5.3 Outils utiles

```bash
sudo apt update
sudo apt install -y curl ca-certificates openssh-client rsync \
  dnsutils net-tools iproute2
```

---

## 6. Installation sur Debian 12

### 6.1 Installation du client

Sur chaque VM :

```bash
curl -fsSL https://tailscale.com/install.sh | sh
```

Si vous préférez éviter `curl | sh`, utilisez les paquets officiels Debian/Ubuntu disponibles sur la page d’installation Tailscale.

Vérifier le service :

```bash
sudo systemctl enable --now tailscaled
sudo systemctl status tailscaled --no-pager
```

### 6.2 Connexion au Tailnet

Sur la VM serveur :

```bash
sudo tailscale up --hostname=sae-server
```

Sur la VM cliente :

```bash
sudo tailscale up --hostname=sae-client
```

La commande affiche une URL. Ouvrez-la dans un navigateur, connectez-vous et autorisez la machine.

Vérification :

```bash
tailscale status
tailscale ip -4
tailscale ip -6
```

Exemple fictif :

```text
sae-server  100.101.102.103  linux
sae-client  100.101.102.104  linux
```

> Les adresses `100.x` de ce document sont des exemples. Utilisez toujours celles retournées par `tailscale ip`.

### 6.3 Vérification du module TUN

En cas d’erreur :

```bash
sudo modprobe tun
echo tun | sudo tee /etc/modules-load.d/tailscale.conf
sudo systemctl restart tailscaled
```

### 6.4 PC hôte Windows ou macOS

Si les PC physiques sont sous Windows ou macOS, installez le client officiel depuis le site Tailscale, connectez-vous au même Tailnet, puis vérifiez :

```bash
tailscale status
tailscale ip -4
```

Sous Windows, PowerShell peut être utilisé. Sous macOS, le client graphique est recommandé.

Cette installation sur le PC hôte ne remplace pas l’installation dans les VM Debian si vous souhaitez que `sae-client` et `sae-server` soient elles-mêmes des nœuds du Tailnet.

---

## 7. MagicDNS et noms des machines

Activer **MagicDNS** dans la console d’administration Tailscale, section **DNS**.

Avec MagicDNS, les machines deviennent accessibles par leur nom :

```bash
ping sae-server
ssh sae@sae-server
curl http://sae-server
```

Le nom complet est généralement :

```text
sae-server.<tailnet>.ts.net
```

Utilisez toujours le nom complet pour :

- les certificats HTTPS ;
- Tailscale Serve ;
- les configurations qui doivent survivre à un changement d’IP ;
- les appareils partagés.

Commandes utiles :

```bash
tailscale status
tailscale dns status
getent hosts sae-server
```

Si MagicDNS ne résout pas :

```bash
sudo tailscale set --accept-dns=true
```

Puis vérifiez que MagicDNS est activé dans la console Tailscale.

---

## 8. SSH et SFTP

### 8.1 SSH OpenSSH classique via Tailscale

Méthode recommandée au début, car elle conserve exactement le comportement actuel du projet.

Depuis la VM cliente :

```bash
ssh sae@sae-server
```

Avec l’IP Tailscale :

```bash
ssh sae@100.101.102.103
```

Avec le port personnalisé éventuel :

```bash
ssh -p 22 sae@sae-server
```

SFTP :

```bash
sftp sae@sae-server
```

Test de transfert :

```bash
echo "test tailscale" > /tmp/tailscale-test.txt
sftp sae@sae-server <<'EOF'
put /tmp/tailscale-test.txt /tmp/
ls -l /tmp/tailscale-test.txt
bye
EOF
```

### 8.2 Tailscale SSH

Tailscale SSH permet de déléguer l’authentification SSH à Tailscale.

Sur le serveur :

```bash
sudo tailscale set --ssh
```

Puis, si la politique du Tailnet l’autorise :

```bash
ssh sae@sae-server
```

Points d’attention :

- Tailscale SSH prend le contrôle du port 22 pour le trafic provenant du Tailnet ;
- les connexions SSH existantes peuvent être interrompues ;
- conservez un accès local ou `sudo` avant de l’activer ;
- Tailscale SSH est disponible sur Linux ;
- la règle SSH doit être déclarée dans la politique du Tailnet.

Pour désactiver :

```bash
sudo tailscale set --ssh=false
```

### 8.3 SSH et SFTP avec Tailscale SSH

SFTP repose sur OpenSSH. Si Tailscale SSH est activé, vérifiez que le sous-système SFTP fonctionne. Sinon, utilisez :

- OpenSSH classique sur l’IP Tailscale ;
- ou un second port OpenSSH dédié, par exemple `2222`, réservé à SFTP.

---

## 9. HTTP et API

### 9.1 Accès HTTP simple

Si Apache écoute sur le port `80` :

```bash
curl -I http://sae-server
```

Depuis un navigateur :

```text
http://sae-server/
```

Cet accès est privé, mais il n’utilise pas TLS au niveau applicatif.

### 9.2 Accès HTTPS recommandé avec Tailscale Serve

Tailscale Serve fournit un certificat HTTPS automatique pour le nom MagicDNS du serveur.

Activer HTTPS dans la console Tailscale, puis :

```bash
sudo tailscale serve --bg --https=443 http://127.0.0.1:80
sudo tailscale serve status
```

Accès :

```text
https://sae-server.<tailnet>.ts.net/
```

Test :

```bash
curl -I https://sae-server.<tailnet>.ts.net/
```

Pour arrêter Serve :

```bash
sudo tailscale serve --https=443 off
```

Pour réinitialiser :

```bash
sudo tailscale serve reset
```

> La syntaxe de `tailscale serve` a évolué avec Tailscale 1.52. Consultez `tailscale serve --help` sur la machine pour confirmer la syntaxe disponible.

### 9.3 Serve ou Funnel ?

| Fonction | Usage |
|---|---|
| **Tailscale Serve** | accès privé depuis le Tailnet |
| **Tailscale Funnel** | exposition publique sur Internet |

Pour ce projet, utilisez **Serve**, pas Funnel, sauf besoin explicite de rendre le site public.

### 9.4 Front-end et API sur la même origine

La configuration la plus simple et la plus sûre consiste à servir :

```text
https://sae-server.<tailnet>.ts.net/        → front-end
https://sae-server.<tailnet>.ts.net/api     → API PHP
```

Dans ce cas, le front utilise :

```js
window.DATAMINING_CONFIG = { apiBase: '/api' };
```

Cela évite les problèmes CORS et de cookies.

### 9.5 Si le front et l’API sont sur des origines différentes

Il faut alors configurer précisément :

- `Access-Control-Allow-Origin` avec l’origine du front ;
- `Access-Control-Allow-Credentials: true` ;
- `X-CSRF-Token` dans les en-têtes autorisés ;
- les méthodes `GET`, `POST`, `DELETE`, `OPTIONS` ;
- des cookies `SameSite=None; Secure` si les origines sont différentes.

Le front actuellement déployé et l’API partagent une origine ; le code n’émet donc pas d’en-têtes CORS. Un front distinct nécessiterait une configuration séparée avec liste d’origines de confiance, cookies et protection CSRF adaptés, ainsi qu’une politique Private Network Access si l’API est sur un réseau local.

**Recommandation : même origine derrière Apache/Tailscale Serve.**

---

## 10. Intégration avec Apache et le déploiement

### 10.1 Principe

Tailscale ne modifie pas le code PHP. Il fournit le transport réseau privé.

Le déploiement recommandé reste :

```text
/var/www/sae/front       → fichiers HTML/CSS/JS
/var/www/sae/back/public → point d’entrée API
```

Apache peut servir le front à la racine et router `/api` vers le back-end.

### 10.2 Vérifications Apache

```bash
sudo apache2ctl configtest
sudo systemctl status apache2 --no-pager
sudo ss -ltnp | grep ':80'
curl -I http://127.0.0.1/
curl -I http://127.0.0.1/api/csrf
```

Si Tailscale Serve renvoie `502` :

- Apache n’écoute pas sur `127.0.0.1:80` ;
- le VirtualHost est mal configuré ;
- le routage `/api` est incorrect ;
- les permissions du DocumentRoot sont insuffisantes.

### 10.3 Adresse du serveur dans les scripts

Les scripts actuels utilisent `192.168.56.10`. Tailscale peut être ajouté sans supprimer le host-only.

Exemple de variables recommandées :

```bash
SERVER_HOST="${SERVER_HOST:-192.168.56.10}"
CLIENT_HOST="${CLIENT_HOST:-192.168.56.20}"
SERVER_TS_HOST="${SERVER_TS_HOST:-sae-server}"
CLIENT_TS_HOST="${CLIENT_TS_HOST:-sae-client}"
```

Cela permet de basculer entre host-only et Tailscale sans réécrire tout le projet.

---

## 11. MariaDB / MySQL

Par défaut, MariaDB écoute souvent uniquement sur `127.0.0.1`. Pour un accès depuis `sae-client`, il faut une configuration contrôlée.

### 11.1 Créer un utilisateur dédié

Sur le serveur :

```sql
CREATE USER 'sae_client'@'100.101.102.104'
IDENTIFIED BY 'mot_de_passe_fort';

GRANT ALL PRIVILEGES ON datamining.*
TO 'sae_client'@'100.101.102.104';

FLUSH PRIVILEGES;
```

Remplacez l’adresse par l’IP Tailscale réelle de `sae-client`.

N’utilisez jamais `root` pour l’application.

### 11.2 Autoriser le pare-feu uniquement depuis Tailscale

```bash
sudo ufw allow in on tailscale0 to any port 3306 proto tcp
```

### 11.3 Configurer l’écoute MariaDB

Dans `/etc/mysql/mariadb.conf.d/50-server.cnf` :

```ini
[mysqld]
bind-address = 0.0.0.0
```

Puis :

```bash
sudo systemctl restart mariadb
```

Cette configuration doit toujours être accompagnée :

- d’un utilisateur limité ;
- d’un pare-feu limité à `tailscale0` ;
- d’aucune exposition publique du port `3306`.

### 11.4 Test depuis le client

```bash
mysql -h sae-server -u sae_client -p datamining
```

Ou :

```bash
mysql -h 100.101.102.103 -u sae_client -p datamining
```

---

## 12. phpMyAdmin

phpMyAdmin doit rester accessible uniquement depuis le Tailnet.

### 12.1 Accès recommandé

Si phpMyAdmin est servi par Apache :

```text
https://sae-server.<tailnet>.ts.net/phpmyadmin/
```

Tailscale Serve fournit le HTTPS. Apache continue de servir phpMyAdmin en HTTP sur `127.0.0.1`.

### 12.2 Règles de sécurité

- ne pas exposer phpMyAdmin avec Funnel ;
- ne pas utiliser le compte root ;
- utiliser un compte MariaDB dédié ;
- limiter l’accès Tailscale au groupe d’administration ;
- conserver les journaux d’accès Apache.

---

## 13. DNS et BIND9

### 13.1 Deux systèmes DNS distincts

| DNS | Rôle |
|---|---|
| **MagicDNS** | résout `sae-server`, `sae-client`, etc. dans le Tailnet |
| **BIND9** | résout la zone métier `webclient.fr` |

Tailscale ne remplace pas BIND9.

### 13.2 Faire pointer la zone vers le serveur

Dans la zone BIND :

```dns
@   IN A 100.101.102.103
ns  IN A 100.101.102.103
```

Remplacez l’adresse par l’IP Tailscale du serveur.

### 13.3 Faire utiliser BIND9 au client

Deux options :

#### Option A — Split DNS Tailscale

Dans la console Tailscale, ajouter le serveur Tailscale comme serveur DNS pour le domaine `webclient.fr`.

#### Option B — Fichier hosts pour un test

Sur `sae-client` :

```bash
echo "100.101.102.103 webclient.fr" | sudo tee -a /etc/hosts
```

### 13.4 Autoriser DNS depuis Tailscale

```bash
sudo ufw allow in on tailscale0 to any port 53 proto udp
sudo ufw allow in on tailscale0 to any port 53 proto tcp
```

Test :

```bash
dig @100.101.102.103 webclient.fr
dig @sae-server webclient.fr
```

---

## 14. Postfix et Dovecot

Tailscale permet de tester la messagerie entre les deux machines sans ouvrir les ports mail sur Internet.

### 14.1 Ports internes recommandés

| Service | Port |
|---|---|
| SMTP avec authentification | `587` |
| IMAP sur TLS | `993` |
| POP3 sur TLS | `995` |

Le port `25` peut rester réservé au fonctionnement local du serveur.

### 14.2 Réseau autorisé

Dans Postfix, limiter les réseaux autorisés, par exemple :

```text
mynetworks = 127.0.0.0/8, 100.101.102.104/32
```

Dans Dovecot et le pare-feu, autoriser uniquement les clients du Tailnet.

### 14.3 TLS

Le certificat Tailscale Serve correspond au nom du nœud, par exemple :

```text
sae-server.<tailnet>.ts.net
```

Il ne correspond pas automatiquement à `webclient.fr`.

Pour la messagerie, utilisez :

- une autorité de certification interne ;
- ou un certificat valide pour le domaine mail ;
- ou un certificat auto-signé accepté uniquement pour les tests académiques.

Ne désactivez jamais la vérification TLS en production.

---

## 15. Sauvegardes rsync

Tailscale fournit un canal privé pour rsync sur SSH.

### 15.1 Sauvegarde du client vers le serveur

```bash
rsync -avz -e 'ssh -p 22' \
  /chemin/client/ \
  sae@sae-server:/var/backups/sae/client/
```

### 15.2 Sauvegarde du serveur vers le client

```bash
rsync -avz -e 'ssh -p 22' \
  sae@sae-server:/var/www/sae/ \
  /chemin/sauvegarde/serveur/
```

### 15.3 Test à blanc

Avant toute automatisation :

```bash
rsync -avzn -e 'ssh -p 22' \
  /chemin/client/ \
  sae@sae-server:/var/backups/sae/client/
```

### 15.4 Rétention

Le projet exige une rétention de 6 mois. Mettez en place une purge datée après validation de l’arborescence :

```bash
find /var/backups/sae -type d -mtime +180 -print
```

Ne supprimez rien avant d’avoir vérifié la sortie de cette commande.

---

## 16. Pare-feu et règles d’accès Tailscale

### 16.1 Principe

Une machine peut être connectée au Tailnet sans être autorisée à communiquer avec toutes les autres.

Les règles Tailscale sont :

- deny-by-default ;
- directionnelles ;
- indépendantes du pare-feu Linux ;
- appliquées en plus des règles UFW.

### 16.2 Exemple de ressource nécessaire

Pour le projet, le client doit pouvoir accéder au serveur sur :

| Port | Service |
|---|---|
| `22` | SSH / SFTP |
| `80` | Apache HTTP local |
| `443` | Tailscale Serve / HTTPS |
| `3306` | MariaDB |
| `53` | DNS BIND9 |
| `587` | SMTP authentifié |
| `993` | IMAPS |
| `995` | POP3S |

### 16.3 Exemple de politique durcie avec tags

Cet exemple est à adapter dans la console Tailscale. Remplacez les adresses e-mail et les tags.

```json
{
  "groups": {
    "group:sae-admins": ["owner@example.com"]
  },
  "tagOwners": {
    "tag:sae-client": ["group:sae-admins"],
    "tag:sae-server": ["group:sae-admins"]
  },
  "grants": [
    {
      "src": ["group:sae-admins"],
      "dst": ["tag:sae-server"],
      "ip": [
        "tcp:22",
        "tcp:80",
        "tcp:443",
        "tcp:3306",
        "tcp:53",
        "udp:53",
        "tcp:587",
        "tcp:993",
        "tcp:995"
      ]
    },
    {
      "src": ["tag:sae-client"],
      "dst": ["tag:sae-server"],
      "ip": [
        "tcp:80",
        "tcp:443",
        "tcp:3306",
        "tcp:53",
        "udp:53",
        "tcp:587",
        "tcp:993",
        "tcp:995"
      ]
    }
  ],
  "ssh": [
    {
      "action": "check",
      "src": ["group:sae-admins"],
      "dst": ["tag:sae-server"],
      "users": ["sae"]
    }
  ]
}
```

Notes :

- les nœuds taggés sont normalement provisionnés avec une clé d’authentification ;
- pour un test rapide, utilisez d’abord des nœuds personnels sans tags ;
- ne conservez pas le régime « allow all » pour un projet réel ;
- Tailscale recommande les `grants` pour les nouvelles politiques, tout en continuant à prendre en charge les ACL historiques.

---

## 17. Authentification automatique avec auth key

Pour automatiser l’ajout d’une VM, une **auth key** peut être utilisée.

Sur la machine qui prépare la clé :

```bash
read -rsp "Auth key Tailscale: " TS_AUTHKEY
echo
sudo tailscale up \
  --auth-key="$TS_AUTHKEY" \
  --hostname=sae-server \
  --advertise-tags=tag:sae-server \
  --ssh
unset TS_AUTHKEY
```

Règles :

- ne jamais écrire la clé dans le dépôt ;
- ne jamais la mettre dans un fichier versionné ;
- utiliser une clé réutilisable seulement pour les VM de test ;
- utiliser une clé éphémère pour les charges temporaires ;
- révoquer la clé après utilisation si possible ;
- ne pas désactiver l’expiration des clés sans justification.

### 17.1 Scripts sans mot de passe

Deux scripts automatisent SSH par clé et l’authentification Tailscale :

- [`../cahier-des-charges/scripts/configure-passwordless.sh`](../cahier-des-charges/scripts/configure-passwordless.sh)
  s’exécute sur l’hôte, crée une clé Ed25519 et l’installe dans les VM ;
- [`../cahier-des-charges/scripts/setup-tailscale.sh`](../cahier-des-charges/scripts/setup-tailscale.sh)
  s’exécute dans une VM, installe Tailscale et utilise une auth key.

Depuis l’hôte, pour configurer le serveur uniquement :

```bash
./cahier-des-charges/scripts/configure-passwordless.sh server
```

Le mot de passe n’est demandé qu’une seule fois pour installer la clé. Ensuite :

```bash
ssh sae-server-vbox
scp fichier sae-server-vbox:/tmp/
rsync -av -e 'ssh sae-server-vbox' dossier/ sae-server-vbox:/tmp/
```

Si la clé est également chargée dans l'agent SSH de la session, la forme directe
fonctionne aussi :

```bash
scp -P 2222 fichier sae@127.0.0.1:/tmp/
```

Pour installer Tailscale en plus, créer une auth key réutilisable dans la
console Tailscale, autorisée pour les tags `tag:sae-server` et
`tag:sae-client`, puis lancer :

```bash
SAE_WITH_TAILSCALE=1 ./cahier-des-charges/scripts/configure-passwordless.sh server
```

Le script demande la clé dans la VM sans l’afficher ni l’enregistrer. Une auth
key évite l’invitation navigateur ; le tag seul ne supprime pas cette étape.

Après activation de MagicDNS et des ACL, les alias Tailscale sont :

```bash
ssh sae-server-ts
ssh sae-client-ts
```

Tailscale SSH est activé par défaut. Pour conserver OpenSSH classique avec la
clé, utiliser dans la VM :

```bash
sudo TAILSCALE_SSH=0 bash /tmp/setup-tailscale.sh server
```

Les mots de passe des comptes restent actifs comme secours : ce mode ajoute des
authentifications sans mot de passe, il ne désactive pas la connexion par mot de
passe.

---

## 18. Pare-feu Linux

### 18.1 Autoriser Tailscale

```bash
sudo ufw allow in on tailscale0
```

Cette règle peut ensuite être affinée par port.

### 18.2 Exemple de règles précises

```bash
sudo ufw allow in on tailscale0 to any port 22 proto tcp
sudo ufw allow in on tailscale0 to any port 80 proto tcp
sudo ufw allow in on tailscale0 to any port 443 proto tcp
sudo ufw allow in on tailscale0 to any port 3306 proto tcp
sudo ufw allow in on tailscale0 to any port 53 proto udp
sudo ufw allow in on tailscale0 to any port 53 proto tcp
sudo ufw allow in on tailscale0 to any port 587 proto tcp
sudo ufw allow in on tailscale0 to any port 993 proto tcp
```

Vérification :

```bash
sudo ufw status verbose
```

### 18.3 Ne pas exposer inutilement

- ne pas ouvrir MariaDB sur l’interface publique ;
- ne pas ouvrir phpMyAdmin sur Internet ;
- ne pas ouvrir BIND9 à tout Internet ;
- ne pas exposer le port SSH public si Tailscale suffit ;
- ne pas utiliser Funnel pour l’administration.

---

## 19. Tests de validation

### 19.1 Tests réseau de base

Sur les deux VM :

```bash
tailscale status
tailscale ip -4
tailscale ping sae-server
tailscale ping sae-client
```

Le résultat doit indiquer une connexion active. `direct` est préférable ; `relay` reste fonctionnel.

### 19.2 SSH

```bash
ssh sae@sae-server "hostname && whoami"
```

### 19.3 SFTP

```bash
sftp sae@sae-server
```

### 19.4 HTTP

```bash
curl -I http://sae-server/
curl -I http://sae-server/api/csrf
```

### 19.5 HTTPS avec Serve

```bash
curl -I https://sae-server.<tailnet>.ts.net/
```

### 19.6 API

```bash
curl -s http://sae-server/api/offers | head
```

### 19.7 MariaDB

```bash
mysql -h sae-server -u sae_client -p datamining
```

### 19.8 DNS

```bash
dig @sae-server webclient.fr
```

### 19.9 rsync

```bash
rsync -avzn -e ssh /tmp/test-rsync sae@sae-server:/tmp/
```

### 19.10 Tests automatiques du projet

Les tests API créent des fixtures directement en base. Ils doivent être exécutés :

- sur `sae-server` ; ou
- depuis une machine qui dispose d’un accès MariaDB autorisé.

Exemple depuis le serveur :

```bash
cd /chemin/du/projet
./test_all.sh
```

Exemple contre l’API du serveur, avec accès DB configuré :

```bash
DATAMINING_TEST_API_URL="https://sae-server.<tailnet>.ts.net/api" \
DB_HOST="sae-server" \
DB_USER="sae_client" \
DB_PASS="mot_de_passe_fort" \
./test_all.sh --no-lint
```

---

## 20. Dépannage

### 20.1 Tailscale est connecté mais le ping échoue

Vérifier :

- l’approbation des machines ;
- l’expiration des clés ;
- les règles Tailscale ;
- le pare-feu UFW ;
- les adresses IP utilisées ;
- MagicDNS.

```bash
tailscale status
tailscale ping sae-server
sudo ufw status verbose
```

### 20.2 La connexion passe par DERP

C’est souvent normal sur un réseau restrictif.

```bash
tailscale status
tailscale ping sae-server
```

Pour tenter une connexion directe, autoriser :

- UDP sortant `3478` ;
- UDP depuis `41641` ;
- si possible, UDP entrant `41641`.

Ne bloquez pas TCP `443`, nécessaire au relais.

### 20.3 MagicDNS ne résout pas

```bash
sudo tailscale set --accept-dns=true
tailscale dns status
getent hosts sae-server
```

Utilisez le FQDN complet si le nom court ne fonctionne pas :

```text
sae-server.<tailnet>.ts.net
```

### 20.4 SSH échoue

Vérifier :

- que l’utilisateur `sae` existe ;
- que OpenSSH est démarré ;
- que le port `22` est autorisé ;
- que Tailscale SSH est activé si vous utilisez cette méthode ;
- que la règle SSH du Tailnet autorise l’utilisateur.

Test OpenSSH classique :

```bash
ssh -vv sae@100.101.102.103
```

### 20.5 Tailscale Serve renvoie 502

Vérifier Apache :

```bash
curl -I http://127.0.0.1/
sudo ss -ltnp | grep ':80'
sudo tailscale serve status
```

La cible de Serve doit correspondre au port réellement écouté par Apache.

### 20.6 Certificat HTTPS invalide

- activer HTTPS dans la console Tailscale ;
- utiliser le FQDN MagicDNS ;
- ne pas utiliser directement l’IP Tailscale pour le certificat ;
- vérifier la date et l’heure de la machine.

### 20.7 MariaDB refuse la connexion

Vérifier :

- `bind-address` ;
- l’hôte autorisé dans l’utilisateur MariaDB ;
- UFW ;
- l’IP Tailscale réelle du client ;
- le mot de passe.

```bash
sudo ss -ltnp | grep 3306
mysql -h sae-server -u sae_client -p
```

### 20.8 BIND9 ne répond pas

```bash
sudo named-checkconf
sudo systemctl status bind9 --no-pager
sudo ss -ltnup | grep ':53'
dig @100.101.102.103 webclient.fr
```

Vérifier également le Split DNS Tailscale ou `/etc/hosts`.

### 20.9 L’API fonctionne en local mais pas depuis le front

Causes fréquentes :

- mauvaise valeur de `apiBase` ;
- CORS ;
- cookies non envoyés ;
- token CSRF absent ;
- origine différente entre front et API ;
- Apache ne route pas `/api`.

La solution recommandée est de servir le front et l’API sur la même origine.

### 20.10 Tailscale est bloqué par la politique de l’IUT

Si l’installation ou la connexion Tailscale est bloquée :

- ne contournez pas les règles de sécurité de l’établissement ;
- vérifiez la liste des logiciels autorisés ;
- demandez une validation au service informatique ;
- si Tailscale est autorisé mais UDP bloqué, testez le relais DERP sur TCP `443` ;
- si les deux VM sont sur le même hôte, le host-only VirtualBox reste une solution locale ;
- pour deux PC distants, utilisez uniquement un bastion, un VPN ou un accès distant approuvé par l’IUT.

Tailscale est une solution technique, mais elle doit rester compatible avec la politique informatique de l’établissement.

---

## 21. Sécurité et bonnes pratiques

- utilisez un Tailnet dédié au projet si possible ;
- activez MagicDNS ;
- limitez les accès avec des groupes et des tags ;
- n’utilisez pas Funnel pour les services d’administration ;
- ne commettez jamais d’auth key dans Git ;
- activez l’authentification forte sur le compte Tailscale ;
- conservez l’expiration des clés pour les postes clients ;
- ne désactivez l’expiration que pour un serveur maîtrisé ;
- révoquez immédiatement une machine perdue ;
- limitez MariaDB à `tailscale0` ;
- utilisez des utilisateurs SQL dédiés ;
- conservez les journaux Apache, MariaDB, BIND et Tailscale ;
- testez les règles Tailscale avec un compte non administrateur ;
- documentez les adresses et noms sans documenter les secrets.

Tailscale protège le transport et le contrôle d’accès réseau. Il ne supprime pas le besoin d’authentification, de CSRF, de hachage des mots de passe et de validation des entrées dans l’application.

---

## 22. Procédure de mise en service pas à pas

### Étape 1 — Préparer les VM

- démarrer `sae-server` et `sae-client` ;
- vérifier leur accès SSH local ;
- vérifier Apache, MariaDB et le réseau ;

### Étape 2 — Installer Tailscale

```bash
curl -fsSL https://tailscale.com/install.sh | sh
sudo systemctl enable --now tailscaled
```

### Étape 3 — Connecter les VM

```bash
sudo tailscale up --hostname=sae-server
sudo tailscale up --hostname=sae-client
```

### Étape 4 — Activer MagicDNS

Console Tailscale → DNS → activer MagicDNS et HTTPS.

### Étape 5 — Tester le réseau

```bash
tailscale status
tailscale ip -4
tailscale ping sae-server
```

### Étape 6 — Tester SSH et HTTP

```bash
ssh sae@sae-server
curl -I http://sae-server
```

### Étape 7 — Configurer HTTPS privé

```bash
sudo tailscale serve --bg --https=443 http://127.0.0.1:80
```

### Étape 8 — Configurer les accès applicatifs

- MariaDB ;
- phpMyAdmin ;
- BIND9 ;
- Postfix/Dovecot ;
- rsync.

### Étape 9 — Durcir

- groupes Tailscale ;
- tags ;
- grants ;
- UFW ;
- expiration des clés ;
- aucun Funnel.

### Étape 10 — Valider le projet

Exécuter :

```bash
./test_all.sh
```

Puis rejouer le parcours complet :

```text
Connexion → offre → panier → commande → provisionnement → facture → PDF
```

---

## 23. Résumé des commandes essentielles

```bash
# Installer
curl -fsSL https://tailscale.com/install.sh | sh

# Connecter
sudo tailscale up --hostname=sae-server
sudo tailscale up --hostname=sae-client

# Vérifier
tailscale status
tailscale ip -4
tailscale ping sae-server

# SSH / SFTP
ssh sae@sae-server
sftp sae@sae-server

# HTTP / HTTPS
curl -I http://sae-server
sudo tailscale serve --bg --https=443 http://127.0.0.1:80
curl -I https://sae-server.<tailnet>.ts.net/

# Base
mysql -h sae-server -u sae_client -p datamining

# DNS
dig @sae-server webclient.fr

# Tests du projet
./test_all.sh
```

---

## 24. Références officielles

- Installation Linux : <https://tailscale.com/kb/1031/install-linux>
- Pare-feu et ports : <https://tailscale.com/kb/1082/firewall-ports>
- MagicDNS : <https://tailscale.com/kb/1081/magicdns>
- Tailscale SSH : <https://tailscale.com/kb/1193/tailscale-ssh>
- Protection des serveurs SSH : <https://tailscale.com/kb/1009/protect-ssh-servers>
- Tailscale Serve : <https://tailscale.com/kb/1312/serve>
- Commande `tailscale serve` : <https://tailscale.com/kb/1242/tailscale-serve>
- Tailscale Funnel : <https://tailscale.com/kb/1311/tailscale-funnel>
- ACL : <https://tailscale.com/kb/1018/acls>
- Syntaxe des politiques : <https://tailscale.com/kb/1337/acl-syntax>
- Migration vers les grants : <https://tailscale.com/kb/1542/grants-migration>
- Serveurs taggés et auth keys : <https://tailscale.com/kb/1245/set-up-servers>
- Types de connexion : <https://tailscale.com/kb/1257/connection-types>

---

**Fin du guide Tailscale — DataMining.**
