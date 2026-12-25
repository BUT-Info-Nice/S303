# Rapport de bug — Échec de confiance TLS sur `sae-server`

**Identifiant :** BUG-TLS-001  
**Statut :** corrigé et re-testé sur les deux VM  
**Priorité :** moyenne — HTTPS répondait, mais la validation stricte variait selon le magasin de certificats client  
**Date des derniers essais communiqués :** 25 décembre 2026  
**Environnement :** Debian, Apache 2.4.72, OpenSSL/curl, réseau Tailscale  
**Nom et adresse testés :** `datamining.sae.fr` → `100.64.0.4`  
**VM client :** `vbox` / `sae-client`, `100.64.0.3`  
**VM serveur :** `sae-server`, `100.64.0.4`

## Résumé

Le service HTTPS Apache répondait, mais curl strict sur `sae-server` échouait avec le code 60 et `unable to get local issuer certificate`. Curl strict depuis `vbox` validait le certificat. Les deux VM recevaient cependant le même certificat (empreinte SHA-256 identique). Après vérification de cette empreinte, le certificat public a été ajouté au magasin de confiance système de `sae-server`. Le contrôle strict a ensuite réussi depuis cette VM, avec `SSL certificate verify ok` et HTTP 200. Il subsiste un avertissement de certificat dupliqué durant `update-ca-certificates --fresh`; celui-ci ne bloque pas la validation TLS, et le fichier source en doublon n’a pas été identifié.

## Description du défaut

### Comportement attendu

Lorsqu’un client demande `https://datamining.sae.fr/`, il doit pouvoir établir la connexion TLS en vérifiant la date de validité, le nom/SAN et la chaîne d’approbation. Le test ne doit pas désactiver les contrôles TLS avec `curl -k`.

### Comportement initial observé

- `vbox` : `curl` sans `-k` réussit, SAN correspondant et HTTP 200.
- `sae-server` : `curl` sans `-k` termine avec le code 60, `unable to get local issuer certificate`.
- Depuis les deux VM, le certificat présenté avait l’empreinte SHA-256 `3A:6E:ED:CF:04:2F:54:64:D6:AC:5D:78:3E:9E:FE:9E:D4:1E:54:54:C6:53:B7:10:35:A1:0F:B3:AC:D5:FD:F7`.
- `curl -k` renvoyait HTTP 200, mais ce test ignore la vérification de certificat et ne démontrait pas la confiance.

### Impact

La connectivité applicative et le serveur HTTPS étaient disponibles, mais les clients dont le magasin ne reconnaissait pas l’émetteur ne pouvaient pas établir une connexion HTTPS strictement validée. Les contrôles qui utilisent `-k` pouvaient masquer ce défaut.

## Diagnostic

Les vérifications ont séparé le transport, le service HTTP, le nom TLS et la confiance locale :

- `ping` entre les VM réussissait.
- `GET /` et `GET /api/offers` en HTTP répondaient `200`.
- Apache passait `apache2ctl configtest` (`Syntax OK`) et écoutait sur les ports 80/443.
- En HTTPS, le SAN `DNS:datamining.sae.fr` correspondait au nom testé.
- Le certificat avait `subject=CN=datamining.sae.fr` et `issuer=CN=datamining.sae.fr`, ce qui est cohérent avec un certificat auto-signé de laboratoire.
- L’horloge de `vbox` a ensuite indiqué NTP actif et `System clock synchronized: yes`; le serveur indiquait également NTP actif.
- L’identité de la feuille n’était pas différente entre les deux appels : les empreintes calculées sur `vbox` et `sae-server` correspondaient exactement.

Le code 60 pointait donc vers une autorité non reconnue dans le magasin consulté par curl sur `sae-server`, plutôt que vers un défaut de routage, de réponse HTTP ou de correspondance SAN.

## Correction appliquée

Après comparaison de l’empreinte par les deux VM, le certificat public présenté par Apache a été installé sur `sae-server` :

```bash
HOST=datamining.sae.fr
SERVER_IP=100.64.0.4

openssl s_client -connect "$SERVER_IP:443" -servername "$HOST" </dev/null 2>/dev/null |
  openssl x509 -outform PEM > /tmp/datamining.sae.fr.crt

sudo install -m 0644 /tmp/datamining.sae.fr.crt \
  /usr/local/share/ca-certificates/datamining.sae.fr.crt
sudo update-ca-certificates
```

La reconstruction fraîche du magasin a également été exécutée :

```bash
sudo update-ca-certificates --fresh
```

Elle a affiché `149 added, 0 removed`, avec les avertissements suivants :

```text
rehash: warning: skipping ca-certificates.crt,it does not contain exactly one certificate or CRL
rehash: warning: skipping duplicate certificate in datamining.sae.fr.pem
```

La première ligne est liée au bundle de CA multi-certificats. Pour la seconde, une recherche dans `/usr/local/share/ca-certificates` et `/usr/share/ca-certificates` n’a trouvé que `/usr/local/share/ca-certificates/datamining.sae.fr.crt`. Le doublon sous-jacent n’est donc pas encore localisé. Il ne faut pas supprimer le certificat actif à l’aveugle : sa présence dans le magasin est nécessaire à la réussite constatée.

## Procédure de reproduction et résultat final

À lancer depuis chaque VM, en conservant le nom TLS tout en forçant l’IP du serveur :

```bash
HOST=datamining.sae.fr
SERVER_IP=100.64.0.4

curl -v --resolve "$HOST:443:$SERVER_IP" \
  -o /dev/null "https://$HOST/"
```

Résultat final communiqué depuis `vbox` et `sae-server` :

```text
SSL certificate verify ok.
< HTTP/1.1 200 OK
```

Le test final n’utilise pas `-k`. Les échanges montrent une connexion TLS 1.3; le nom du certificat correspond au SAN demandé.

Contrôles complémentaires déjà rapportés :

```bash
curl --resolve "$HOST:80:$SERVER_IP" \
  -sS -o /dev/null -w 'GET / HTTP %{http_code}\\n' "http://$HOST/"

curl --resolve "$HOST:80:$SERVER_IP" \
  -sS -o /dev/null -w 'GET /api/offers HTTP %{http_code}\\n' \
  "http://$HOST/api/offers"

sudo apache2ctl configtest
sudo ss -lntp | grep -E ':(80|443)\\b'
```

Résultats communiqués : HTTP 200 sur les deux GET, `Syntax OK` et Apache à l’écoute sur 80/443.

## Critères de clôture

- [x] Empreinte du certificat comparée entre client et serveur.
- [x] SAN `datamining.sae.fr` correspondant au nom utilisé.
- [x] Curl strict réussi depuis `vbox`.
- [x] Curl strict réussi depuis `sae-server` après mise à jour du magasin.
- [x] Réponse HTTP 200 observée en HTTPS sans `-k`.
- [x] Horloge de `vbox` synchronisée au contrôle final communiqué.
- [ ] Identifier et supprimer proprement la source du certificat dupliqué, si nécessaire, sans retirer l’ancre approuvée.
- [ ] Pour une diffusion multi-client durable, remplacer l’approbation feuille par une CA de laboratoire dédiée et une feuille `CA:FALSE` avec SAN et `serverAuth`.

## Risques et notes de sécurité

L’approbation directe d’un certificat auto-signé sur un seul poste de laboratoire peut servir au test, à condition que l’empreinte ait été vérifiée par un canal sûr. Elle ne constitue pas une PKI adaptée à la production ni un certificat publiquement reconnu. Pour d’autres clients, la solution recommandée est une CA de laboratoire séparée qui signe une feuille serveur; distribuer le certificat public de la CA et garder sa clé privée protégée. Ne pas utiliser `curl -k` comme correction et ne jamais copier une clé privée dans les clients ou le dépôt.

## Références

- Rapport principal : `projet/RAPPORT_SAE_S303.md`, section 4.14.6, analyse STAR.
- Rapport d’essais TLS historique : `cahier-des-charges/docs/RAPPORT_VALIDATION_TLS_TAILSCALE.md` (à lire en distinguant les contextes et certificats de ses essais antérieurs).
