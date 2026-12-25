# Preuves terminal — réseau, HTTP/TLS et Apache

Ce dossier regroupe les captures réellement fournies et les captures qui peuvent être produites par exécution sur chacune des VM. Une capture est une observation du contexte qui y est montré; elle n'est pas automatiquement une preuve que les rapports historiques décrivent le même déploiement.

## Configuration réseau observée dans les captures fournies

Les deux captures `ip a` ont été fournies pour le jeu de VM du 24 décembre 2026. Elles montrent :

| VM visible dans la capture | Interface | Adresse observée | État affiché |
|---|---|---|---|
| Serveur | `enp0s3` | `10.0.2.15/24` | UP |
| Serveur | `enp0s8` | `192.168.100.1/24` | UP |
| Client | `enp0s3` | `10.0.2.15/24` | UP |
| Client | `enp0s8` | `192.168.100.2/24` | UP |

Les captures montrent la même adresse NAT `10.0.2.15` sur les deux invités. Nous consignons ce qui est visible sans en déduire la cause ni prétendre que cette interface assure l'adressage entre invités. Les adresses host-only `192.168.100.1` et `.2` sont celles affichées dans ces captures. Elles ne sont pas les adresses Tailscale `.4` et `.3` des essais historiques décrits dans les rapports Headscale/TLS ci-dessous.

### Captures originales fournies

- [Voir `ip a` du serveur](./preuves-terminal/2026-12-24_reseau/01-ip-a-serveur.png)
- [Voir `ip a` du client](./preuves-terminal/2026-12-24_reseau/02-ip-a-client.png)
- [Voir l'inspection des VirtualHosts Apache](./preuves-terminal/2026-12-24_reseau/03-apache-vhosts.png)

La capture Apache fournie exécute `apachectl -S | grep "port 80\\|port 443"` et montre des VirtualHosts `www.example.com`, `www.exemple1.fr` et `www.exemple2.eu` dans des fichiers `sites-enabled`. Elle appartient à ce contexte de démonstration. Elle n'est pas la configuration `sae.conf` / `datamining.sae.fr` dont parlent les rapports historiques. Ne pas fusionner les deux configurations sans confirmation qu'elles ont été prises sur le même état de VM.

## Générer des preuves exécutées sur une VM

Le générateur s'exécute séparément sur chacune des deux VM; il lance les commandes et capture leurs sorties, il ne simule pas les réponses réseau :

```bash
python3 projet/tests-manuels/generer_preuves_terminal.py --role server
python3 projet/tests-manuels/generer_preuves_terminal.py --role client
```

Prérequis : Python 3, Pillow, `iproute2`, `iputils-ping`, `curl`, OpenSSL et (pour la capture serveur) `sudo -n apachectl`. La suite unitaire est lancée depuis le dépôt cloné. Le programme ne change pas la configuration système. Il ne génère jamais de clé privée ni de certificat de test dans `/etc`.

Par défaut, les tests ciblent le réseau Tailscale documenté : serveur `100.64.0.4`, client `100.64.0.3`, HTTP `webclient.fr` et TLS `datamining.sae.fr`. Les sorties récentes de `sae-server` confirment `100.64.0.4` comme adresse Tailscale du serveur; l'adresse actuelle du client doit être relevée sur cette VM avant de conclure à la joignabilité. Les trois captures originales `192.168.100.1/.2` sont un autre contexte. Pour un réseau différent, définir `SAE_SERVER_IP` et `SAE_CLIENT_IP`; le nom et le certificat TLS doivent correspondre à l'état réel du serveur.

Le générateur capture tests unitaires provisioning, `ip a`, `ip route`, ping vers l'autre VM, GET HTTP de `/` et `/api/offers`, GET HTTPS strict, GET HTTPS diagnostique avec `-k`, lecture du certificat présenté avec SNI (sujet, émetteur, dates, SAN), et sur le serveur `apache2ctl configtest` et `apachectl -S`. Les codes retour restent visibles; un échec n'est pas remplacé par une sortie de succès. Le rendu des transcriptions utilise désormais un fond blanc uni, sans barre supérieure, boutons de fenêtre, cadre gris ni autre chrome simulé. Les captures ne sont une preuve que si le script a été exécuté sur la VM et les paramètres sont ceux de cette exécution.

## Exécution réellement rapportée — `sae-server`

L'utilisateur a ensuite exécuté le générateur sur `sae-server` et a fourni le transcript ci-dessous. Il s'agit d'un résultat observé et rapporté, distinct des trois captures originales. Les sorties détaillées `ip a`, `ip route` et les messages d'erreur des outils n'étaient pas présents dans le transcript partagé; ils ne sont donc pas reconstitués ici.

| Contrôle | Résultat rapporté | Lecture prudente |
|---|---:|---|
| Tests unitaires provisioning | code retour 0 | La suite appelée par le script a réussi dans cet environnement. |
| `ip a`, `ip route` | code retour 0 | Les commandes ont fonctionné; leurs sorties détaillées ne sont pas incluses dans le transcript. |
| Ping vers `192.168.100.2` | code retour 1 | Le pair n'a pas répondu au test; cela ne permet pas à lui seul de déterminer la cause. |
| GET HTTP accueil et API | code retour 28 pour chacun | `curl` a expiré selon le code retourné; aucun HTTP 200 n'est établi. |
| GET HTTPS strict et diagnostic `-k` | code retour 28 pour chacun | Les connexions ont expiré; `-k` ne résout pas une absence de connexion TCP. |
| `sudo -n apache2ctl configtest`, `sudo -n apachectl -S` | code retour 1 chacun | L'inspection Apache n'a pas réussi; transcript détaillé absent, donc impossible de conclure si c'est sudo ou Apache. |
| Inspection certificat TLS | code retour 1 | Aucun certificat n'a été inspecté avec succès dans cette exécution. |

Les tests HTTP(S) visaient `192.168.100.1` (adresse de la VM serveur telle que fournie dans les captures), alors que l'exécution se faisait depuis `sae-server`. Le ping visait `192.168.100.2` (adresse client). Ces échecs ne prouvent pas que l'application ou TLS est défectueux : il faut d'abord confirmer les adresses/routes réellement actives avec les sorties complètes, la joignabilité entre VM, l'écoute des ports et les services. Le code 28 de curl indique une échéance de délai; ne pas interpréter le HTTP `000` implicite comme un statut HTTP renvoyé par le serveur.

### Pistes de diagnostic à exécuter sur la VM serveur

```bash
ip -br address
ip route
ping -c 3 -W 2 192.168.100.2
sudo -v
sudo apache2ctl configtest
sudo apachectl -S
sudo systemctl --no-pager --full status apache2
sudo ss -ltnp | grep -E ':(80|443)\\b'
```

Sur le client, relever également `ip -br address`, `ip route` et `ping -c 3 -W 2 192.168.100.1`. Si l'adressage réel diffère des paramètres de test, relancer avec `SAE_SERVER_IP` et `SAE_CLIENT_IP` adaptés. Sur le serveur, une fois la connectivité vérifiée, contrôler le VirtualHost réellement actif et l'état Apache avant de répéter les GET. Ne pas relancer en `sudo -n` si sudo demande un mot de passe; exécuter les commandes d'inspection avec les droits autorisés. Ces pistes ne sont pas des résultats d'exécution.

## Diagnostic exécuté sur `sae-server` — résultats complémentaires

Le transcript fourni après l'échec des premiers contrôles donne les sorties détaillées suivantes. Il établit la configuration **de cette exécution** : `enp0s8=192.168.56.10/24` (pas `192.168.100.1`), route locale `192.168.56.0/24`, et interface Tailscale `100.64.0.4/32`. L'interface `enp0s3` est `10.0.2.15/24`. Apache est actif et écoute sur `*:80` et `*:443`; `apache2ctl configtest` retourne `Syntax OK`. `apachectl -S` montre les VHosts `datamining.fr` (défaut) et `webclient.fr`, avec alias `datamining.sae.fr` sur les deux ports.

Le ping `192.168.100.2` a échoué (3 envoyés, 0 reçus). Les résultats précédents avaient ciblé `192.168.100.1`, adresse absente de cette configuration serveur. Les délais curl vers cette adresse ne constituent donc pas un test valide du serveur observé. Le décalage avec les premières captures `192.168.100.1/.2` est maintenant confirmé comme différence entre deux états/contextes de VM; les captures fournies ne décrivent pas l'adressage actuel affiché par `ip -br address`.

`sudo -v` a demandé le mot de passe puis les commandes Apache suivantes ont réussi. Cela explique les codes 1 du générateur avec `sudo -n`: `-n` interdit la demande interactive de mot de passe. Ce n'était pas un échec de syntaxe ou d'état Apache. Apache est `active (running)` et les sockets affichent les ports 80 et 443 en écoute. Le transcript ne montre toutefois pas encore de requête HTTP(S) réussie ni l'inspection du certificat avec la bonne adresse; la connectivité depuis le client reste à tester.

Pour retester depuis le serveur lui-même sans viser l'adresse obsolète des captures, les valeurs connues sont `SAE_SERVER_IP=100.64.0.4` (Tailscale) et le nom `datamining.sae.fr`. Depuis le client, viser l'adresse réellement joignable après vérification de `ip -br address` côté client. Ne pas supposer que le client est `192.168.100.2` sur le contexte actuel.

### Nouvelle exécution du générateur sur `sae-server` avec Tailscale

Le transcript fourni indique cette fois `SAE_SERVER_IP=100.64.0.4` et `SAE_CLIENT_IP=100.64.0.3`, lancé en root. Les codes retour rapportés : tests unitaires, `ip a`, `ip route`, ping du pair, GET HTTP accueil/API, GET HTTPS diagnostique `-k`, `apache2ctl configtest`, `apachectl -S` et lecture du certificat présenté : **0**. Le GET HTTPS strict retourne **60**. La génération du fichier `PREUVES_TERMINAL_server.md` est annoncée, mais ce fichier généré n'est pas inclus dans le transcript fourni; consulter les PNG et sorties détaillées générés sur la VM pour les statuts HTTP, le texte d'erreur TLS et le certificat inspecté.

Lecture : la communication avec `100.64.0.3` répond désormais au ping, les requêtes HTTP réussissent au niveau curl et l'endpoint HTTPS répond en mode diagnostic en ignorant la validation du certificat. Le code curl 60 en mode strict indique un problème de validation TLS (par exemple confiance, dates ou nom); le code seul ne permet pas d'en identifier la cause. Ce résultat **ne valide pas** la confiance TLS. Examiner le message capturé par curl et le SAN/issuer/validité capturés par OpenSSL avant de choisir une correction. Ne pas utiliser `-k` comme contournement permanent.

## Commandes de procédure — à distinguer des captures

Les commandes ci-dessous documentent les opérations pertinentes. Elles ne sont pas présentées comme des exécutions prouvées par les trois captures originales.

### Créer une feuille auto-signée de démonstration

À n'utiliser que dans un environnement de labo autorisé :

```bash
sudo openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
  -keyout /etc/ssl/private/exemple.key \
  -out /etc/ssl/certs/exemple.crt \
  -subj '/C=FR/ST=PACA/L=Nice/O=IUT/CN=www.exemple.com'
```

Cette forme minimale peut ne pas inclure de SAN et ne suffit donc pas à satisfaire les clients TLS modernes. Pour un certificat serveur vérifiable, préférer une CA de labo et une feuille avec `subjectAltName` correspondant exactement au nom, `basicConstraints=CA:FALSE`, `keyUsage=digitalSignature,keyEncipherment` et `extendedKeyUsage=serverAuth`. Ne jamais ajouter de clé privée ou de secret au dépôt.

### Tester HTTP et HTTPS

```bash
curl -sS -o /dev/null -w '%{http_code}\\n' http://www.exemple.com/
curl -k -sS -o /dev/null -w '%{http_code}\\n' https://www.exemple.com/
```

L'option `-k` désactive la vérification de confiance et du nom : résultat de diagnostic uniquement, pas validation TLS. La validation stricte ne doit pas employer `-k`. Pour joindre une IP tout en gardant Host et SNI :

```bash
curl -v --resolve www.exemple.com:443:192.168.100.1 https://www.exemple.com/
```

Les codes `200` donnés dans la demande sont des exemples de sortie attendue; ils ne sont pas attribués à ces commandes tant qu'une exécution capturée ne les a pas établis.

### Inspecter le certificat présenté par Apache

```bash
openssl s_client -connect 192.168.100.1:443 -servername www.exemple.com </dev/null 2>/dev/null \
  | openssl x509 -noout -subject -issuer -dates -ext subjectAltName
```

La présence de `-servername` demande le certificat du VirtualHost correspondant au SNI. Une inspection seule ne valide pas la chaîne. Pour vérification de chaîne et de nom avec une CA explicitement fournie :

```bash
openssl s_client -connect 192.168.100.1:443 -servername www.exemple.com \
  -CAfile /chemin/vers/ca-labo.crt -verify_return_error </dev/null
```

### Valider et inspecter Apache

```bash
sudo apache2ctl configtest
sudo apachectl -S
sudo apachectl -S 2>&1 | grep -E 'port 80|port 443'
sudo apachectl -M | grep -E 'ssl|rewrite|headers'
sudo systemctl status --no-pager apache2
sudo journalctl -u apache2 --since '30 minutes ago' --no-pager
```

`configtest` vérifie la syntaxe, `-S` affiche l'association nom/adresse/port et les fichiers VirtualHost, `-M` liste les modules chargés. Pour modifier une configuration : examiner le fichier source réellement actif, effectuer le changement autorisé, relancer `configtest`, puis seulement recharger Apache avec `sudo systemctl reload apache2`. Les commandes de modification/rechargement ne sont pas exécutées par le générateur.

### Configurations versionnées du projet

- [Génération VirtualHost Apache](../../sae_provision/setup_server/apache.py)
- [Génération configuration réseau](../../sae_provision/setup_server/network.py)
- [Génération DNS BIND](../../sae_provision/setup_server/bind.py)
- [Règles de réécriture côté application](../back/public/.htaccess)
- [Rapport historique connexion VM / Headscale](../../cahier-des-charges/docs/RAPPORT_CONNEXION_VM_HEADSCALE.md)
- [Rapport historique validation TLS](../../cahier-des-charges/docs/RAPPORT_VALIDATION_TLS_TAILSCALE.md)
- [Historique des problèmes déduits des commits correctifs](./HISTORIQUE_PROBLEMES_GIT.md)

Le script de contrôle système optionnel `bash projet/tests-manuels/test-vbox-safe.sh` dépend du helper de labo `/usr/local/sbin/sae-provision-customer`. Son absence interrompt le contrôle; ne pas présenter les tests unitaires comme validation système de VM.
