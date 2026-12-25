# Recette mail locale et depuis la VM cliente

Cette recette sépare l’acceptation SMTP/IMAP locale du contrôle réseau depuis une autre machine. Elle utilise Python standard, **ne touche aucune base SQL** et, dans le mode local, crée un compte Unix temporaire aléatoire qui est supprimé dans un `finally`.

> **Uniquement sur les deux VM de recette.** Ne pas lancer le mode `--local` sur un serveur partagé ou de production. Le mot de passe du compte jetable n’est pas affiché ni écrit dans un fichier; le compte n’a pas de shell de connexion (`nologin`). Le script supprime son home via `userdel --remove`. Si le processus est tué brutalement (SIGKILL / extinction), supprimer le nom affiché en début de test avec `sudo userdel --remove sae-mail-test-<suffixe>`.

## 1. Test local sur `sae-server`

Récupérer la version courante, puis lancer :

```bash
cd ~/S303
sudo python3 tests/provisioning/test_mail_acceptance.py --local --domain dataminer.sae.fr
```

Le test crée un compte unique, authentifie SMTP submission sur `127.0.0.1:587` avec STARTTLS, envoie un message à sa propre adresse sur le domaine passé avec `--domain` (par exemple `dataminer.sae.fr`), le lit via IMAP STARTTLS sur `127.0.0.1:143`, interroge le quota avec `doveadm`, vérifie le rejet d’un message supérieur à 5 MiB, puis supprime uniquement le compte temporaire et son home. Il ne supprime pas le compte manuel `tbtest`. Toute erreur rend le code de sortie non nul; le message de nettoyage signale le nom du compte si `userdel` échoue.

La configuration doit router les messages locaux vers `Maildir/`, comme Dovecot lit `maildir:~/Maildir`. Le setup Postfix du projet configure maintenant `home_mailbox = Maildir/`; après récupération du changement, réappliquer la configuration ciblée Postfix/Dovecot puis redémarrer les services avant la recette.

Le certificat Dovecot du labo est auto-signé : le script vérifie que TLS se négocie mais ne valide pas l’identité/chaîne du certificat. La recette TLS de production doit être distincte.

## Mode Docker isolé — boîte et services temporaires

Le test local peut aussi tourner dans un conteneur jetable construit depuis le dépôt. Il utilise les constantes de configuration Postfix/Dovecot du projet, mais ne touche pas aux démons, comptes, volumes ou ports de l’hôte. Le conteneur est lancé avec `--network none`, sans port publié : le test vérifie une copie isolée de la pile, pas les services actifs de l’hôte ni le pare-feu.

Depuis la racine de `S303` sur une machine où Docker est installé :

```bash
docker build -f tests/provisioning/mail-docker/Dockerfile -t sae-mail-acceptance .
docker run --rm --name sae-mail-acceptance --network none sae-mail-acceptance
```

Le conteneur installe Postfix/Dovecot, configure le même quota et les mêmes paramètres du projet, restreint les deux services au loopback, exécute le scénario `--local`, puis est supprimé avec son utilisateur de test. Aucun port n’est publié et aucun montage vers le système de fichiers hôte n’est utilisé.

Pour supprimer aussi l’image après le test :

```bash
docker image rm sae-mail-acceptance
```

## 2. Test depuis `sae-client`

Copier/récupérer le même dépôt et lancer depuis la VM cliente, avec le nom ou l’adresse réellement joignable du serveur :

```bash
cd ~/S303
python3 tests/provisioning/test_mail_acceptance.py --remote-host 100.64.0.4
```

Ce mode vérifie que les ports 25 (SMTP), 587 (submission + STARTTLS) et 143 (IMAP + STARTTLS) sont accessibles depuis l’autre VM et échange une bannière/capacité de protocole. Il **n’envoie aucun message** et ne s’authentifie pas. Un échec distingue ainsi un souci de route/firewall/service d’un problème de boîte. Par défaut, le mode labo négocie TLS sans valider le certificat et l’affiche comme avertissement. Pour exiger la validation de la chaîne et du nom, utiliser `--verify-tls` avec un nom d’hôte qui résout vers le serveur et un certificat approuvé par la VM cliente; l’option échouera si le certificat de labo est auto-signé ou si le nom ne correspond pas.

### Envoi de recette vers une vraie boîte (opt-in)

`tests/provisioning/test_real_email_delivery.py` envoie un unique message par SMTP avec STARTTLS vers le destinataire explicitement fourni. Il ne fonctionne qu’avec l’option `--send`; sans cette option il refuse d’envoyer. À exécuter uniquement après validation humaine du destinataire et autorisation d’utiliser le relais. Les identifiants SMTP sont lus depuis l’environnement, jamais passés dans la ligne de commande ni consignés dans le dépôt.

```bash
export SMTP_HOST='smtp.example.net' SMTP_PORT='587'
export SMTP_FROM='recette@example.net' SMTP_TEST_RECIPIENT='boite-de-recette@example.net'
export SMTP_USERNAME='compte-de-recette' SMTP_PASSWORD='...'  # facultatif si relais sans authentification
python3 tests/provisioning/test_real_email_delivery.py --send
```

`SMTP_ACCEPTED` signifie uniquement que le serveur SMTP a accepté le message pour le destinataire. Vérifier manuellement son arrivée dans la boîte cible (y compris courrier indésirable) et relever l’identifiant `id=` affiché. Ce test autonome ne rend pas les notifications applicatives opérationnelles : les contrôleurs du projet consignent actuellement `journal_only` / `notification_recorded` et n’appellent pas ce transport.

## Résultats d’exécution rapportés

L’utilisateur a fourni une exécution réussie du Dockerfile : image construite (378.2 s) et conteneur lancé avec `--network none`. Les sorties affichent `OK` pour l’authentification/envoi SMTP local, la réception IMAP, l’interrogation du quota (`User quota STORAGE 1 1048576 0`), le rejet d’un message supérieur à 5 MiB et la suppression du compte Unix temporaire. Cette preuve valide le test dans le conteneur isolé, pas les daemons de l’hôte.

Une autre sortie utilisateur rapporte un snapshot réel sous `/var/backups/sae/2026-12-23`, `latest` pointant vers lui, les répertoires `back`, `front`, `storage` et un dump `datamining.sql.gz` de 2.8K. Cela valide une exécution manuelle, mais pas une restauration, l’exécution automatique par cron ni la rétention après six mois.

Le mode `--remote-host` depuis `sae-client`, l’acceptation d’une boîte temporaire par les services de l’hôte et la restauration restent à exécuter. Ne pas les marquer réussis à partir des résultats Docker.

## Limites

- Le contrôle `--remote-host` ne prouve pas la réception depuis Internet public : il prouve seulement la connectivité depuis la machine où il est lancé (ici la VM cliente). Les règles NAT, DNS/MX publics et filtrages opérateur nécessitent des vérifications séparées.
- Le contrôle local d’envoi/réception utilise le compte système jetable et SMTP/IMAP sur loopback; il ne valide pas une boîte provisionnée par l’application. L’application ne dispose pas encore de fonctionnalité de provisioning de compte mail client.
- Le message géant est envoyé uniquement à la boîte temporaire locale; le test ne peut pas transmettre de mail à une adresse externe.
- Le test de quota confirme que Dovecot expose un quota runtime pour la boîte jetable; il ne tente pas d’écrire 1 Go de données. Pour vérifier le dépassement de quota sans consommer 1 Go, utiliser une configuration de quota réduite propre à une VM isolée, puis répéter les assertions.
- La suite ne modifie ni le firewall ni le DNS. Elle les mesure de l’extérieur et échoue si les ports attendus ne répondent pas.

## Envoi SMTP réel depuis la VM cliente — résultat rapporté

L’utilisateur rapporte la création préalable du domaine local dans Postfix, la résolution Dovecot du compte système `tbtest` (home `/home/tbtest`, `maildir:~/Maildir`), et les ports 143/587 en écoute sur le serveur. Depuis `sae-vbox`, `nc` a confirmé ces deux ports ouverts sur l’adresse Tailscale `100.64.0.4` (Tailscale ping via DERP). Un script Python exécuté depuis la VM cliente s’est authentifié en SMTP STARTTLS, a envoyé un message à `tbtest@dataminer.sae.fr`, puis a ouvert l’INBOX via IMAP STARTTLS et retrouvé le message identifié `5b78faa5-db18-4644-978a-0269bae445f1`. Le script désactivait la validation du certificat (`_create_unverified_context`) pour le certificat de labo.

**Portée :** preuve rapportée de soumission SMTP authentifiée et remise/récupération IMAP sur les daemons de l’hôte via Tailscale, vers un compte système local. Ce n’est pas une livraison Internet/public, ni un test de transport utilisé par les notifications applicatives. Le compte `tbtest` n’a pas été supprimé; quota, dépassement de quota et limite 5 MiB sur les services hôte restent à vérifier. Le résultat n’a pas été reproduit indépendamment par l’agent.

### Résultat complémentaire sur les services hôte — rapport utilisateur

L’utilisateur a exécuté sur `sae-server` l’ancienne copie du script avec `sudo python3 tests/provisioning/test_mail_acceptance.py --local` (sans option `--domain`). Sortie rapportée : SMTP/STARTTLS et IMAP/STARTTLS réussis; quota Dovecot affiché (`STORAGE` limit `1048576`, `MESSAGE` illimité); rejet d’un message supérieur à 5 MiB; compte temporaire `sae-mail-test-fc137197e4` et home supprimés. Cette version a donc utilisé le domaine par défaut `webclient.fr`; elle n’a pas supprimé le compte distinct `tbtest`. Le script a explicitement averti que le certificat n’était pas validé. Résultat exécuté par l’utilisateur, non reproduit indépendamment.

### Contrôle réseau depuis la VM cliente — résultat rapporté

L’utilisateur a exécuté le mode `--remote-host 100.64.0.4` depuis `sae-vbox`. Résultat rapporté : 3/3 contrôles réussis — SMTP/25 joignable, SMTP submission/587 STARTTLS et IMAP/143 STARTTLS. Ce mode n’utilise aucun login et n’envoie aucun courriel. L’option de validation du certificat était désactivée; la validation stricte de la chaîne et du nom reste à faire séparément.
