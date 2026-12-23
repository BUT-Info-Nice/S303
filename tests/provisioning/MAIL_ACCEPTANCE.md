# Recette mail locale et depuis la VM cliente

Cette recette sépare l’acceptation SMTP/IMAP locale du contrôle réseau depuis une autre machine. Elle utilise Python standard, **ne touche aucune base SQL** et, dans le mode local, crée un compte Unix temporaire aléatoire qui est supprimé dans un `finally`.

> **Uniquement sur les deux VM de recette.** Ne pas lancer le mode `--local` sur un serveur partagé ou de production. Le mot de passe du compte jetable n’est pas affiché ni écrit dans un fichier; le compte n’a pas de shell de connexion (`nologin`). Le script supprime son home via `userdel --remove`. Si le processus est tué brutalement (SIGKILL / extinction), supprimer le nom affiché en début de test avec `sudo userdel --remove sae-mail-test-<suffixe>`.

## 1. Test local sur `sae-server`

Récupérer la version courante, puis lancer :

```bash
cd ~/S303
sudo python3 tests/provisioning/test_mail_acceptance.py --local
```

Le test crée un compte unique, authentifie SMTP submission sur `127.0.0.1:587` avec STARTTLS, envoie un message à sa propre adresse `@webclient.fr`, l’ouvre via IMAP STARTTLS sur `127.0.0.1:143`, interroge le quota avec `doveadm`, vérifie le rejet d’un message supérieur à 5 MiB, puis supprime le compte et son home. Toute erreur rend le code de sortie non nul; le message de nettoyage signale le nom du compte si `userdel` échoue.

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
python3 tests/provisioning/test_mail_acceptance.py --remote-host sae-server.webclient.fr
```

Ce mode vérifie que les ports 25 (SMTP), 587 (submission + STARTTLS) et 143 (IMAP + STARTTLS) sont accessibles depuis l’autre VM et échange une bannière/capacité de protocole. Il **n’envoie aucun message** et ne s’authentifie pas. Un échec distingue ainsi un souci de route/firewall/service d’un problème de boîte.

## Limites

- Le contrôle `--remote-host` ne prouve pas la réception depuis Internet public : il prouve seulement la connectivité depuis la machine où il est lancé (ici la VM cliente). Les règles NAT, DNS/MX publics et filtrages opérateur nécessitent des vérifications séparées.
- Le contrôle local d’envoi/réception utilise le compte système jetable et SMTP/IMAP sur loopback; il ne valide pas une boîte provisionnée par l’application. L’application ne dispose pas encore de fonctionnalité de provisioning de compte mail client.
- Le message géant est envoyé uniquement à la boîte temporaire locale; le test ne peut pas transmettre de mail à une adresse externe.
- Le test de quota confirme que Dovecot expose un quota runtime pour la boîte jetable; il ne tente pas d’écrire 1 Go de données. Pour vérifier le dépassement de quota sans consommer 1 Go, utiliser une configuration de quota réduite propre à une VM isolée, puis répéter les assertions.
- La suite ne modifie ni le firewall ni le DNS. Elle les mesure de l’extérieur et échoue si les ports attendus ne répondent pas.
