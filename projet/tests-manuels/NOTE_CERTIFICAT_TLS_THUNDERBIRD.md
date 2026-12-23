# Note de recette — certificat TLS de la boîte locale dans Thunderbird

## Objet et périmètre

Cette procédure concerne uniquement la recette entre `sae-vbox` et `sae-server-vm` via Tailscale, pour le compte temporaire/local `tbtest@dataminer.sae.fr`. Elle ne concerne ni le certificat HTTPS Apache ni une connexion publique. Le nom/adresse testé dans les captures est `100.64.0.4`, avec IMAP STARTTLS sur 143 et SMTP STARTTLS sur 587.

Le navigateur/courrielleur affiche un avertissement car le certificat présenté n’est pas reconnu par une autorité de confiance et/ou son identité ne correspond pas à l’adresse IP utilisée. L’avertissement seul ne permet pas de distinguer un certificat de labo attendu d’une interception. Ne confirmer l’exception qu’après avoir vérifié que le certificat présenté est celui installé sur `sae-server`.

## Vérifier le certificat avant l’exception

Sur `sae-server`, afficher le certificat configuré dans Dovecot et son empreinte SHA-256 :

```bash
CERT=$(sudo doveconf -h ssl_cert | sed 's/^<//')
printf 'Certificat Dovecot : %s\n' "$CERT"
sudo openssl x509 -in "$CERT" -noout -subject -issuer -dates -fingerprint -sha256
```

Depuis `sae-vbox`, relever l’empreinte présentée sur IMAP STARTTLS :

```bash
openssl s_client -connect 100.64.0.4:143 -starttls imap -showcerts </dev/null 2>/dev/null \
  | openssl x509 -noout -subject -issuer -dates -fingerprint -sha256
```

Comparer les empreintes `sha256 Fingerprint` caractère par caractère. Si elles diffèrent, si le certificat est expiré, ou si `openssl` n’arrive pas à lire le certificat configuré, annuler la boîte de dialogue et diagnostiquer avant de poursuivre. Pour SMTP STARTTLS, comparaison séparée :

```bash
# Sur sae-server :
CERT=$(sudo postconf -h smtpd_tls_cert_file)
sudo openssl x509 -in "$CERT" -noout -subject -issuer -dates -fingerprint -sha256

# Sur sae-vbox :
openssl s_client -connect 100.64.0.4:587 -starttls smtp -showcerts </dev/null 2>/dev/null \
  | openssl x509 -noout -subject -issuer -dates -fingerprint -sha256
```

Les empreintes IMAP et SMTP peuvent être différentes si Postfix et Dovecot n’utilisent pas le même certificat; comparer chaque service à son propre certificat configuré.

## Confirmer l’exception dans Thunderbird (recette seulement)

Après comparaison d’empreinte concluante et en vérifiant que l’emplacement affiché est bien `100.64.0.4:143` :

1. Dans la boîte « Add Security Exception », cliquer éventuellement **View…** pour examiner le sujet, l’émetteur et la période de validité.
2. Pour ne pas conserver l’exception au-delà de la séance, décocher **Permanently store this exception**.
3. Cliquer **Confirm Security Exception**.
4. Si Thunderbird le demande ensuite pour SMTP, n’accepter que l’entrée `100.64.0.4:587`, après avoir vérifié l’empreinte SMTP séparément.
5. Confirmer que le compte se connecte et que le test SMTP vers sa propre adresse est retrouvé dans l’INBOX par IMAP.

Ne pas confirmer une exception pour un autre hôte, un autre port ou une empreinte qui ne correspond pas. Ne jamais conseiller de désactiver globalement la vérification TLS.

## Solution recommandée pour un usage récurrent en laboratoire

Au lieu d’enregistrer des exceptions par service dans Thunderbird, utiliser un certificat émis par une petite autorité de certification interne, installer le certificat CA dans le magasin de confiance de `sae-vbox`, et configurer des noms DNS internes (par exemple le nom de service choisi) présents dans les SAN du certificat. Configurer Postfix et Dovecot avec des certificats couvrant le nom utilisé par le client, puis retester en validation stricte. Le nom de site `dataminer.sae.fr` n’est pas automatiquement le nom du serveur mail; les deux usages et leurs certificats doivent être définis explicitement.

## État de la preuve

Les sorties rapportées par l’utilisateur montrent une empreinte identique côté client et côté certificat configuré Dovecot : `B0:28:49:8D:90:5B:B8:2A:3C:E8:E9:6B:BC:D1:99:79:16:89:EA:EC:B9:7C:EF:A4:2E:0F:BF:50:EF:08:7C:C8`. Le sujet/émetteur est auto-signé (`CN=sae-server.webclient.fr`); le nom ne correspond pas à l’adresse IP `100.64.0.4`, ce qui explique l’avertissement. Les sorties affichent une validité du 20 décembre 2026 18:22 UTC au 17 décembre 2036 18:22 UTC. Les horloges rapportées sont le 23 décembre 2026 vers 11:01 UTC sur les deux VM; le certificat est donc dans sa période de validité. L’exception Thunderbird n’est pas encore confirmée dans les résultats communiqués. Un test Python SMTP/IMAP antérieur a utilisé un contexte TLS sans validation (`_create_unverified_context`); il prouve le chiffrement et l’échange SMTP/IMAP dans la recette, mais pas l’authenticité du certificat. Le certificat IMAP est donc identifié par empreinte, mais l’approbation dans Thunderbird et le certificat SMTP restent à valider.
