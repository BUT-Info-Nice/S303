# Bureau distant des VM SAE avec Apache Guacamole et Authentik

## Objectif

Fournir un accès navigateur au bureau graphique des VM SAE, protégé par Authentik, sans publier RDP (TCP/3389) sur Internet. Guacamole est hébergé sur `hpEliteServer`; le navigateur accède à l’application via :

**https://vm.datamining.dress-shot.app/**

Cette URL ouvre Guacamole derrière le reverse proxy Traefik de Coolify. Elle ne donne pas un accès VirtualBox à l’hyperviseur : le bureau affiché est une session graphique Linux établie par RDP dans la VM sélectionnée.

## Architecture observée

```text
Navigateur
  └─ HTTPS vm.datamining.dress-shot.app
      └─ Traefik (coolify-proxy)
          ├─ Forward Auth vers l’Embedded Outpost Authentik
          └─ Guacamole (réseau Docker privé coolify)
              ├─ guacd : proxy RDP interne
              └─ PostgreSQL : comptes/permissions/connexions Guacamole
                  ├─ RDP → VM SAE serveur : 192.168.56.10:3389
                  └─ RDP → VM SAE cliente du laptop : 100.64.0.3:3389 (Tailscale)
```

- Le serveur personnel `hpEliteServer` et le laptop sont deux hôtes distincts.
- La VM cliente du laptop porte le nom `vbox`, possède l’adresse Tailscale `100.64.0.3` et est annoncée comme `sae-client-vm` dans le Tailnet.
- Le serveur personnel a l’adresse Tailscale `100.64.0.1`. Le ping Tailscale vers `100.64.0.3` a réussi, avec relais DERP puis chemin direct.
- La VM cliente est joignable depuis le conteneur Guacd sur TCP/3389; le test `nc -vz -w 3 100.64.0.3 3389` a réussi.
- Les hôtes physiques ont été comparés avec Fastfetch : serveur personnel `hpEliteServer`, HP EliteDesk 805 G6 Desktop Mini, Debian 13, LAN `192.168.1.26`; laptop `debian`, ThinkPad T560, Debian 13, LAN `192.168.1.30`. Cela confirme que les hyperviseurs sont deux machines physiques distinctes.
- La VM serveur SAE est accessible depuis l’hôte VirtualBox sur son réseau host-only `192.168.56.10`; le port RDP 3389 a également répondu depuis l’hôte.
- Sur la VM cliente, XFCE, `xrdp`, `xorgxrdp` et `dbus-x11` sont présents. Le lancement de session xrdp a nécessité un `.xsession` D-Bus propre (voir configuration ci-dessous).

Les adresses et l’état courant ci-dessus sont des observations de recette; ils peuvent changer si Tailscale ou la configuration réseau des VM est modifiée.

## Authentification

Deux niveaux sont configurés :

1. **Mur d’accès Authentik/Traefik** pour l’URL publique. L’application Proxy Authentik `SAE VM` utilise l’Embedded Outpost. La ressource est affectée à cet Outpost.
2. **OpenID Connect dans Guacamole** pour le SSO. L’application Authentik `Guacamole SSO` est liée au fournisseur OAuth2/OpenID `Provider for Guacamole SSO`. L’issuer observé utilise le slug `guacamole-sso`; l’URI de retour autorisée strictement est `https://vm.datamining.dress-shot.app/`.

Le module OpenID de Guacamole utilise le flux implicite. `EXTENSION_PRIORITY: openid` fait prioriser OpenID pour l’authentification sans écran local. Pour conserver temporairement le formulaire local d’administration pendant les opérations, `EXTENSION_PRIORITY: "*, openid"` garde les fournisseurs habituels et OpenID.

Les secrets OAuth, mots de passe de base de données et mots de passe des comptes VM sont conservés dans Coolify ou sur les VM; ils ne sont pas inscrits dans ce document.

## Déploiement Coolify / Traefik

La ressource Coolify `sae-guacamole` utilise un Compose comportant trois services :

- `guacamole/guacamole:1.6.0` : interface web, PostgreSQL et extension OpenID;
- `guacamole/guacd:1.6.0` : proxy de protocoles RDP;
- `postgres:16-alpine` : stockage persistant de Guacamole.

Les conteneurs rejoignent le réseau Docker prédéfini `coolify`. Aucun port Guacamole, PostgreSQL, Guacd ou RDP n’est publié sur l’hôte. Le schéma PostgreSQL est généré par l’image officielle via `initdb.sh --postgresql` et monté dans le service PostgreSQL à l’initialisation.

Traefik surveille `/data/coolify/proxy/dynamic/`. Le routeur `vm.datamining.dress-shot.app` envoie les requêtes vers le service Docker `sae-guacamole:8080` et applique le middleware Forward Auth Authentik. Le chemin `/outpost.goauthentik.io/` est dirigé vers le serveur Authentik pour le callback de l’Outpost.

Ne pas publier le port 3389 dans Coolify, Docker, VirtualBox ou le routeur Internet. L’accès RDP de la VM cliente passe par Tailscale; celui du serveur par son réseau privé.

## Configuration RDP des VM

Pour toute VM à exposer dans Guacamole :

1. Installer un environnement graphique (XFCE dans cette recette), `xrdp`, `xorgxrdp` et `dbus-x11`.
2. Définir un mot de passe pour le compte Linux utilisé pour la session RDP; utiliser ce compte dans la connexion Guacamole. Ne jamais enregistrer ou transmettre ce secret dans un rapport.
3. Ajouter le compte de service `xrdp` au groupe `ssl-cert`, puis redémarrer le service afin qu’il puisse lire sa clé TLS :

   ```bash
   sudo adduser xrdp ssl-cert
   sudo systemctl restart xrdp
   ```

4. Vérifier que le service écoute sur TCP/3389 :

   ```bash
   systemctl is-active xrdp
   sudo ss -lntp | grep ':3389'
   ```

5. Pour XFCE sur la VM cliente, le fichier de session qui a permis le démarrage du bureau est :

   ```sh
   # ~/.xsession
   #!/bin/sh
   unset DBUS_SESSION_BUS_ADDRESS
   unset XDG_RUNTIME_DIR
   exec dbus-run-session -- startxfce4
   ```

   Permissions utilisées : `chmod 700 ~/.xsession`. Après cette modification, il n’est pas nécessaire de redémarrer la VM; déconnecter/reconnecter la session RDP suffit.

Dans Guacamole, créer une connexion de type **RDP** avec les paramètres suivants :

| VM | Hôte | Port | Identifiant habituel |
|---|---:|---:|---|
| SAE serveur | `192.168.56.10` | `3389` | `sae` |
| SAE cliente (laptop) | `100.64.0.3` | `3389` | `sae` |

Pour chacune : domaine et passerelle RDP restent vides; le mode de sécurité peut négocier TLS; cocher l’ignorance du certificat du serveur uniquement parce que xrdp utilise le certificat local auto-signé. Configurer les permissions Guacamole pour que l’identité OpenID ait le droit d’utiliser la connexion souhaitée.

Le laptop et sa VM cliente doivent rester allumés, connectés à Tailscale et sans veille pour que la connexion cliente soit disponible.

## Vérifier que les deux bureaux sont sur des hôtes différents

Exécuter les commandes dans **chaque terminal de VM**, pas sur l’hôte `hpEliteServer`.

### Dans la VM serveur SAE (`sae@sae-server`)

```bash
hostnamectl --static
fastfetch
ip -br addr
```

### Dans la VM cliente du laptop (`sae@vbox`)

```bash
hostnamectl --static
fastfetch
ip -br addr
sudo tailscale ip -4
```

Comparer les noms d’hôte et les adresses : la VM cliente est attendue comme `vbox` avec Tailscale `100.64.0.3`; la VM serveur SAE est séparée et a notamment `192.168.56.10` sur le réseau host-only. `fastfetch` peut afficher le système, le noyau, le matériel virtuel et l’environnement de bureau; les noms d’hôte et les interfaces réseau constituent les éléments de comparaison explicites.

**Sorties rapportées :**

- VM cliente : `sae@vbox`, Debian GNU/Linux 12.15 (bookworm), `VirtualBox (1.2)`, noyau `6.1.0-59-amd64`, XFCE 4.18 sur X11, affichage RDP `956x866`, IP NAT `10.0.2.15`, Tailscale `100.64.0.3`.
- VM serveur : `sae@sae-server`, Debian GNU/Linux 12.15 (bookworm), `VirtualBox (1.2)`, noyau `6.1.0-59-amd64`, IP NAT `10.0.2.15`, host-only `192.168.56.10`, Tailscale `100.64.0.4`.

Ces relevés démontrent deux VM distinctes (noms et adresses Tailscale différents). La ligne `Host: VirtualBox` dans fastfetch désigne le type d’hyperviseur et ne prouve pas à elle seule l’identité du matériel physique hôte. Les sorties physiques ont été relevées : `hpEliteServer` est un HP EliteDesk 805 G6 Desktop Mini sous Debian 13, LAN `192.168.1.26`; le laptop est un ThinkPad T560 sous Debian 13, LAN `192.168.1.30`. Elles confirment que les deux hyperviseurs sont des machines physiques différentes. Pour reproduire cette preuve, lancer `hostnamectl --static`, `fastfetch` et `ip -br addr` hors des VM, directement sur chaque hôte.

Si `fastfetch` n’est pas installé, ne pas ajouter un dépôt tiers uniquement pour la preuve. Dans la VM cliente testée, `apt install fastfetch` a échoué car le paquet n’est pas disponible dans les dépôts APT configurés. Utiliser ce relevé sans dépendance :

```bash
hostnamectl
cat /etc/os-release
uname -r
ip -br addr
```

Les sorties ne doivent pas inclure de mots de passe, clés, secrets OAuth ou de sortie complète de `tailscale status`.

## Diagnostic

### La page affiche l’ancien site Apache

Vérifier dans `/data/coolify/proxy/dynamic/sae-vm.yml` que le service principal cible `http://sae-guacamole:8080/`, pas `http://192.168.56.10:80`. Le test depuis le conteneur Traefik qui a répondu 200 :

```bash
sudo docker exec coolify-proxy wget -S -O /dev/null http://sae-guacamole:8080/
```

### Authentik répond 404 ou ne redirige pas

Vérifier que `Provider for SAE VM` est affecté à l’Embedded Outpost et que le routeur dynamique inclut le middleware Forward Auth et la route `/outpost.goauthentik.io/`. Ne pas partager l’en-tête `Location` complet ou les cookies : ils peuvent contenir un état de session temporaire.

### Guacamole reste sur son formulaire local

Vérifier dans les journaux de démarrage que l’extension OpenID est chargée, que les variables OIDC du Compose sont définies dans Coolify et que l’issuer/JWKS utilisent le slug Authentik exact `guacamole-sso`. Le client Authentik doit être configuré pour le flux implicite pris en charge par Guacamole. Ne pas poster le client secret.

### Guacd ne peut pas joindre la VM cliente

Dans le terminal Coolify ciblant le conteneur Guacd :

```bash
nc -vz -w 3 100.64.0.3 3389
```

Dans l’hôte personnel, le test Tailscale observé :

```bash
sudo tailscale ping 100.64.0.3
```

Si le test TCP échoue, vérifier que le laptop, Tailscale et la VM cliente sont actifs; ne pas ouvrir le port 3389 à Internet.

### xrdp est joignable mais Guacamole ferme la session

Dans la VM concernée, consulter immédiatement après une seule tentative :

```bash
sudo tail -n 60 /var/log/xrdp.log /var/log/xrdp-sesman.log
```

- `Cannot read private key file /etc/xrdp/key.pem: Permission denied` : vérifier `id xrdp` et l’appartenance à `ssl-cert`, puis redémarrer `xrdp`. Ne pas rendre la clé lisible à tous avec `chmod`.
- `Window manager ... exited quickly` : inspecter `~/.xsession` et `~/.xsession-errors`; pour XFCE, utiliser le script D-Bus indiqué plus haut.
- `login successful` suivi d’une fermeture : l’authentification a réussi; examiner le démarrage de XFCE/session, pas le mot de passe RDP.

## État et portée de recette

- L’URL publique HTTPS redirige vers Authentik avant l’accès à Guacamole.
- L’extension OpenID et PostgreSQL ont été observées chargées dans les journaux de Guacamole.
- Le client Guacd a pu joindre la VM cliente à `100.64.0.3:3389` via Tailscale.
- La session graphique XFCE de la VM cliente a nécessité la configuration `.xsession` D-Bus décrite ci-dessus; l’utilisateur a ensuite confirmé que l’accès fonctionne.
- Les identifiants/mots de passe n’ont pas été consignés.
- Le démarrage graphique de la VM SAE serveur et l’accès par son entrée RDP doivent être vérifiés séparément si l’on veut revendiquer que les deux bureaux ont été testés de bout en bout.
