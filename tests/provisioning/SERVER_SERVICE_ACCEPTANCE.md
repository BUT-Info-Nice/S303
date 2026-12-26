# Recette des services serveur : mail, quotas et sauvegardes

## Objectif et limites

Le cahier des charges demande : message ≤ 5 Mo, boîte ≤ 1 Go, sauvegarde quotidienne et rétention de six mois. Cette recette sépare :

1. les tests automatisés de configuration/orchestration, exécutés localement avec Python et ressources temporaires;
2. le contrôle en lecture seule de la configuration réellement installée sur une VM de recette;
3. les scénarios fonctionnels de boîte mail et de restauration qui nécessitent une vraie VM jetable et des comptes explicitement temporaires.

**Ne jamais lancer les tests mutateurs sur une base, une boîte mail, un compte ou un répertoire de production.** La suite Python fournie n’envoie aucun email réel et n’ouvre/écrit que dans `TemporaryDirectory`; le dump DB y est une fixture gzip, pas une commande MariaDB. Elle n’est donc pas à elle seule une preuve de livraison SMTP/IMAP ni de restauration MariaDB.

## Références techniques consultées

- Postfix `message_size_limit` définit le plafond de taille d’un message en file, en incluant les informations d’enveloppe; la valeur du projet est 5 × 1024 × 1024 octets. Documentation officielle : [Postfix Resource Controls](https://www.postfix.org/resource.html).
- Dovecot documente `quota_rule` avec une règle `*:storage=...` et suffixes de taille; le projet configure `*:storage=1G`. Documentation : [Dovecot quota plugin](https://doc.dovecot.org/2.3/settings/plugin/quota-plugin/).
- `rsync -a` et les options de sauvegarde/synchronisation sont détaillés dans la page de manuel du projet rsync. Attention, `--delete` réplique les suppressions de la source : l’usage doit rester limité à la destination du snapshot. Documentation : [rsync(1)](https://rsync.samba.org/ftp/rsync/rsync.html).

## Exécution automatisée sûre

Depuis la racine du dépôt :

```bash
python3 -m unittest discover -s tests/provisioning -p 'test_server_service_acceptance.py' -v
```

La suite vérifie les valeurs déclarées Postfix/Dovecot, les commandes de bootstrap des quotas filesystem, l’horaire cron quotidien, les 180 jours de rétention et le flux d’orchestration d’un snapshot. Les copies, snapshots et dump factice restent sous un répertoire temporaire supprimé à la fin. La base `datamining` est seulement vérifiée comme valeur par défaut du code; le test transmet explicitement `sae_acceptance_only` à la fonction.

## Vérification de la VM de recette — lecture seule

Sur une VM de test autorisée, contrôler les valeurs réellement chargées, et pas seulement les fichiers du dépôt :

```bash
sudo postfix check
sudo postconf -h message_size_limit
sudo doveconf -n
sudo systemctl is-active postfix dovecot
sudo systemctl list-timers --all | grep -i backup || true
sudo cat /etc/cron.d/sae-backup
sudo ls -ld /var/backups/sae
sudo readlink -f /var/backups/sae/latest
sudo find /var/backups/sae -mindepth 1 -maxdepth 1 -type d -printf '%f %TY-%Tm-%Td %TH:%TM\n' | sort
sudo repquota -a
```

Interprétation attendue : `message_size_limit` = `5242880`; Dovecot doit afficher `quota_rule = *:storage=1G`; Postfix/Dovecot actifs; cron planifié chaque jour; snapshots datés présents et le plus récent accessible via `latest`; `repquota` doit montrer des limites utilisateur effectives si des comptes système par client sont utilisés.

La présence de `usrquota,grpquota` dans `/etc/fstab` ou d’une unité systemd n’est **pas** une preuve qu’une limite est attribuée à chaque client. Vérifier les limites effectives et faire un essai d’écriture qui dépasse le quota uniquement sur un compte temporaire d’une VM jetable.

## Scénarios système complets encore à réaliser sur VM jetable

La configuration serveur installe/configure Postfix et Dovecot, mais le dépôt examiné ne fournit pas encore de cycle de vie démontré « commande client → création d’une boîte individuelle → authentification IMAP/SMTP → quota utilisateur → suppression/nettoyage ». Le test ne doit pas fabriquer une réussite avec des commandes externes ad hoc. Avant d’étiqueter ces cas réussis, une implémentation de provisioning d’une boîte et son mécanisme d’identification doivent être convenus.

| Cas | Données temporaires | Vérification positive | Vérification négative / nettoyage |
|---|---|---|---|
| MAIL-01 création de boîte | Alias unique `acceptance-<random>@webclient.fr`; hash de secret temporaire | Provisionnement produit la boîte/maildir, config est valide, login IMAP authentifié et message de test livré/reçu localement. | Mauvais secret refusé; boîte supprimée après recette; aucune donnée réelle. |
| MAIL-02 taille SMTP | Même boîte jetable; message de taille contrôlée | Petit message local accepté et visible par IMAP. | Message dépassant 5 MiB refusé avec statut SMTP documenté (tenir compte que Postfix compte aussi l’enveloppe et les lignes). |
| MAIL-03 quota mailbox | Boîte jetable configurée avec plafond 1G | `doveadm quota get -u <boîte>` rapporte limite conforme. | Écriture d’un message dépassant la limite refusée; usage retourne sous le plafond après suppression. Ne pas allouer 1 Go de payload sur un hôte partagé. Prévoir quota de test inférieur via configuration dédiée de test, et vérifier la même règle de code/chemin utilisée en production. |
| BACKUP-01 job | Racine/source de recette dédiée | Exécution du job produit copie des fichiers, dump compressé, code retour 0, journal daté et pointeur `latest`. | Fichier source supprimé puis snapshot suivant : vérifier qu’il disparaît du nouveau snapshot sans altérer l’ancien. |
| BACKUP-02 rétention | Snapshots de test dont dates/mtime sont contrôlés | snapshots de moins de 180 jours conservés; snapshot âgé de plus de 180 jours supprimé selon politique convenue. | Ne jamais créer ces snapshots dans `/var/backups/sae` réel : tester sur un chemin temporaire injecté. |
| BACKUP-03 restauration | Snapshot temporaire + dump DB temporaire | Restaurer fichiers et dump dans répertoire/schema neuf jetable, comparer checksum et requêtes de contrôle. | Vérifier qu’une restauration incomplète échoue clairement et ne remplace pas l’application active. |
| BACKUP-04 supervision | Job exécuté via le scheduler de recette | Échec rsync/dump visible dans code retour et log/alerte; succès daté contrôlable. | Simuler indisponibilité source/DB et vérifier qu’un faux `latest` n’est pas publié. |

### Restaurer un snapshot dans un conteneur jetable (BACKUP-03)

Après déploiement du dépôt sur la VM de recette, lancer depuis sa racine :

```bash
sudo bash tests/provisioning/restore_backup_snapshot.sh /var/backups/sae/latest mariadb:10.11.19
```

Le script vérifie le gzip, exige une image déjà présente (il ne la télécharge pas), monte le snapshot en lecture seule et démarre MariaDB sur un réseau Docker interne (`--internal`) sans port publié ni accès extérieur. Ce réseau fournit une interface au serveur sans connexion externe. Le script attend que le processus PID 1 soit le serveur MariaDB final (l’image lance d’abord un serveur SQL temporaire pour initialiser ses comptes). Le dump qui cible le schéma `datamining` est importé uniquement dans ce conteneur jetable. Les fichiers sont copiés vers un dossier temporaire privé et comparés. En complément, le test appelle `run_backup()` sur des snapshots synthétiques sous le répertoire temporaire : un snapshot simulé à 181 jours doit être purgé et un à 179 jours conservé. Cette simulation n’altère aucun contenu de `/var/backups/sae` et ne prouve pas qu’un snapshot de production a réellement vieilli.

### Protocole de mesure de BACKUP-03 (à exécuter sur une VM jetable)

Rien dans ce qui suit n'est un résultat : c'est la suite d'opérations qui produit la preuve manquante, dans l'ordre, avec ce qu'il faut relever. Elle se lance sur la VM de recette, jamais sur un hôte qui sert des données réelles, et l'instantané doit appartenir à cette VM.

**1. Vérifications préalables, en lecture seule.**

```bash
sudo ls -l /var/backups/sae/ | tail -5
sudo readlink -f /var/backups/sae/latest
sudo du -sh /var/backups/sae/latest
docker image ls --format '{{.Repository}}:{{.Tag}}' | grep '^mariadb:' || echo "image mariadb absente"
docker info --format '{{.ServerVersion}} {{.Driver}}'
df -h /var/lib/docker /tmp
```

L'instantané doit contenir `datamining.sql.gz` (`sudo ls /var/backups/sae/latest`). L'image MariaDB doit déjà être **locale** : le script refuse de la télécharger. S'il n'y en a aucune et que le téléchargement est acceptable sur cette VM, il se fait à la main, une fois, et cela se note dans la preuve ; sinon le script s'arrête avec `image Docker absente`.

**2. Si aucun instantané n'existe**, en créer un — c'est une écriture additive sous `/var/backups/sae`, elle doit être dite :

```bash
sudo /usr/local/sbin/sae-backup.sh && sudo readlink -f /var/backups/sae/latest
```

**3. La mesure.** Toute la sortie est conservée : c'est elle qui fait preuve, pas le code retour.

```bash
sudo bash tests/provisioning/restore_backup_snapshot.sh /var/backups/sae/latest mariadb:10.11.19 2>&1 \
  | tee ~/restauration-$(date +%Y%m%d-%H%M).log
```

Le script attend jusqu'à 180 s le démarrage de la MariaDB finale du conteneur, importe le dump dans ce seul conteneur, vérifie le nombre de tables et une sentinelle indépendante, compare la copie des fichiers au snapshot, rejoue la rétention sur des instantanés temporaires, puis supprime conteneur, réseau et répertoire temporaire.

**4. Vérifications après la mesure** — l'isolation n'est prouvée que si rien ne reste :

```bash
docker ps -aq --filter name=sae-backup-restore-test | wc -l
docker network ls -q --filter name=sae-backup-restore-net | wc -l
ls -d /tmp/sae-backup-restore.* 2>/dev/null | wc -l
```

Les trois comptent `0`. Le service MariaDB actif ne doit pas avoir changé (`systemctl is-active mariadb`, mêmes bases qu'avant).

**5. Ce que la preuve doit contenir pour être recevable** : la date, la VM, le chemin résolu de l'instantané et sa taille, le nom exact de l'image utilisée, les quatre lignes `PASS`, et les trois compteurs à zéro de l'étape 4. Un échec se conserve aussi : il vaut mieux une preuve négative datée qu'une case cochée.

Le contrat de ce script est vérifié par un test de source (`test_real_snapshot_restore_script_is_isolated_and_cleans_up`), qui ne prouve pas son exécution. Celle-ci a eu lieu depuis : `BACKUP-03` est « Réussi » avec un relevé daté du 26/12/2026 (13 tables, sentinelle, copie identique, rétention 181/179 jours), décrit au §4.15.8 du rapport avec les sorties en annexe F.4. L’état complet des preuves est au §4.15.9. Conteneur et fichiers temporaires sont supprimés automatiquement à la sortie. Ne pas retirer ces protections ni importer le dump dans le service MariaDB actif.

### Restituer les fichiers d'un client (protocole de mesure)

La restauration du §précédent valide le dump. **La restitution des fichiers d'un client est un autre geste** : prendre un instantané de son espace, en extraire une copie fidèle, et laisser l'exploitant décider de la remettre en place. `tests/provisioning/restore_client_files.sh` fait les deux premières étapes et refuse la troisième.

Ce que le script garantit, et qu'il faut vérifier plutôt que croire :

- il **lit** l'instantané (`/var/backups/sae/clients/<compte>/<date>`), ne le modifie jamais, et refuse un instantané qui sortirait de l'espace du client, même par lien symbolique ;
- il **refuse** une cible sous `/var/www/sae`, dans l'espace de sauvegarde, à la racine du système, ou un répertoire déjà existant : rien n'est écrasé ;
- il **compare** ensuite chaque entrée par type, mode et empreinte SHA-256 (liens symboliques comparés à leur cible), et échoue si une seule diffère.

**1. Préparer.** Il faut un client qui possède un instantané ; le canari réel en crée un (`PASS: live per-client backup …`).

```bash
sudo ls -d /var/backups/sae/clients/*/
sudo readlink -f /var/backups/sae/clients/<compte>/latest
```

**2. Empreinte du service avant** — c'est le contrôle externe, celui qui dira si la restitution a touché le site en production :

```bash
sudo bash -c 'find /var/www/sae/tenants/<compte> -type f -exec sha256sum {} + | LC_ALL=C sort | sha256sum'
```

**3. Restitution**, sortie intégralement conservée :

```bash
sudo bash tests/provisioning/restore_client_files.sh <compte> latest /var/tmp/restitution-<compte> 2>&1 \
  | tee ~/restitution-<compte>-$(date +%Y%m%d-%H%M).log
```

Lignes attendues : `PASS : empreintes, modes et liens identiques (N fichier(s), N lien(s), N octets)`, `PASS : instantané non modifié (…)`, `PASS : cible hors de /var/www/sae et hors de /var/backups/sae/clients`.

**4. Les refus, qui comptent autant que le succès** — chacun doit échouer avec son message :

```bash
sudo bash tests/provisioning/restore_client_files.sh <compte> latest /var/www/sae/tenants/<compte>/public
sudo bash tests/provisioning/restore_client_files.sh <compte> latest /var/tmp/restitution-<compte>
sudo bash tests/provisioning/restore_client_files.sh <compte> 2000-01-01 /var/tmp/restitution-vide
```

Attendus : `cible refusée : … est sous l'arborescence de service`, `cible déjà existante`, `le chemin de l'instantané n'est pas un répertoire`.

**5. Contrôles après** : la même empreinte qu'à l'étape 2, à l'identique, et un instantané inchangé (`sudo ls -ld /var/backups/sae/clients/<compte>/latest`). La cible est en lecture seule (`0440` / `0555`) : c'est la conséquence directe de la préservation des modes, pas un défaut.

**Ce que ce protocole ne fait pas** : il ne remet rien sur le site. La remise en place (choisir les fichiers, les replacer, redémarrer si besoin) reste une décision d'exploitant, documentée, et non un bouton client.

## Limites identifiées à traiter

- Le test unitaire ne prouve pas qu’un email est refusé au-delà de 5 MiB, ni que Dovecot applique le quota à une boîte. L’exécution du cron installé, elle, a été relevée sur `sae-server` le 26/12/2026 (`journalctl -u cron` : `03:00:01` les 24, 25 et 26 décembre). La restauration, elle, a été mesurée le 26/12/2026 sur un instantané réel (§4.15.8 du rapport) : ce qui reste non prouvé de ce côté est la **restitution des fichiers** d’un client et le retour en service, pas l’import du dump.
- `run_backup()` sauvegarde `/var/www/sae/` et `datamining` par défaut; confirmer que c’est bien l’ensemble de données demandé (répertoires utilisateurs, maildirs, données hébergées et configuration). La sauvegarde d’un arbre web et de la base ne sauvegarde pas automatiquement tous les contenus clients.
- Le dépôt crée un snapshot daily, fait un dump MariaDB et supprime les répertoires dont le `mtime` a dépassé 180 jours. Une politique basée sur le mtime du répertoire mérite un test sur un système réel; vérifier aussi fuseau horaire, changement de date et snapshots incomplets.
- Le backup utilise `rsync --delete`, qui peut supprimer des fichiers de destination absents de la source. L’argument de destination doit rester strictement le snapshot isolé du jour.
- Le provisioning quotas actuel active les quotas filesystem sur `/` lorsque le système de fichiers est ext4; il ne démontre pas l’allocation d’une limite disque par client. Sur autre FS, le code note l’étape comme non applicable.
- Le paramètre `mail_size_limit` de Postfix règle la taille de message en file, pas à lui seul toutes les limites d’upload d’une UI, d’API ou d’un service tiers.

## Statut d’acceptation

Les tests automatisés de contrat et de politique sont vérifiables localement. Les tests réels mailbox et dépassement SMTP/quota restent **à exécuter dans une VM jetable**. La restauration a été exécutée sur `sae-server` le 26/12/2026 (`13 tables`, sentinelle, copie identique, rétention 181/179 jours) ; le relevé, son isolement et le résidu de conteneur trouvé au passage sont décrits au §4.15.8 du rapport et en annexe F.4. Une UI Playwright avec routes API simulées peut valider les interactions, mais ne remplace pas ces tests système.
