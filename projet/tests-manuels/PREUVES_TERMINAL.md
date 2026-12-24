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

Par défaut, les tests utilisent le réseau des captures : serveur `192.168.100.1`, client `192.168.100.2`, HTTP `webclient.fr` et TLS `datamining.sae.fr`. Pour le contexte Tailscale historique, définir explicitement les adresses et noms correspondants avant l'exécution, par exemple `SAE_SERVER_IP=100.64.0.4 SAE_CLIENT_IP=100.64.0.3`; le nom et la validité du certificat doivent également correspondre à l'état réel du serveur.

Le générateur capture tests unitaires provisioning, `ip a`, `ip route`, ping vers l'autre VM, GET HTTP de `/` et `/api/offers`, GET HTTPS strict, GET HTTPS diagnostique avec `-k`, lecture du certificat présenté avec SNI (sujet, émetteur, dates, SAN), et sur le serveur `apache2ctl configtest` et `apachectl -S`. Les codes retour restent visibles; un échec n'est pas remplacé par une sortie de succès. Les captures ne sont une preuve que si le script a été exécuté sur la VM et les paramètres sont ceux de cette exécution.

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
