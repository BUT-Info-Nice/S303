# SAE provisioning tools

Outils Python regroupés par responsabilités pour automatiser les opérations sur les VM SAE.

## Accès SSH sans mot de passe

```bash
python3 -m sae_provision.ssh.cli server client
# Compatibilité : ./cahier-des-charges/scripts/configure-passwordless.sh
```

Cible `server` ou `client` facultative (par défaut les deux). Le workflow crée une clé Ed25519 sur l’hôte si nécessaire, l’installe sur les VM, vérifie l’accès, et peut configurer Tailscale avec `SAE_WITH_TAILSCALE=1`. Le client reçoit une clé dédiée vers le serveur et une clé d’hôte récupérée depuis une connexion SSH authentifiée; aucune clé d’hôte n’est apprise via un `ssh-keyscan` non vérifié.

Configuration compatible avec les variables historiques : `SAE_VM_BACKEND`, `SAE_VM_USER`, `SAE_SERVER_PORT`, `SAE_CLIENT_PORT`, `SAE_SSH_KEY`, `SAE_WITH_TAILSCALE`, `TAILSCALE_TAGS`.

## Configuration post-installation des VM

```bash
python3 -m sae_provision.vm_config.cli server
python3 -m sae_provision.vm_config.cli client
python3 -m sae_provision.vm_config.cli all
# Compatibilité : ./cahier-des-charges/scripts/config-vm.sh client
```

Le module `vm_config/` regroupe les paramètres VirtualBox/QEMU, le transport SSH/SCP, les scripts d’installation idempotents exécutés dans l’invité et les workflows serveur/client. La saisie du mot de passe sudo reste interactive; les secrets ne sont pas ajoutés à la ligne de commande.

## Vérification non destructive du serveur

```bash
python3 -m sae_provision.verify.cli [URL_API]
# Compatibilité : ./verif_server.sh [URL_API]
```

Les contrôles sont répartis dans `verify/system.py`, `application.py`, `data_services.py` et `services.py`; le rapport agrège les contrôles bloquants et les avertissements. Les commandes de vérification ne modifient pas la configuration du serveur.

## Installation et déploiement

```bash
sudo python3 -m sae_provision.install_server.cli
# Compatibilité : sudo ./cahier-des-charges/scripts/install_server.sh
```

L’orchestrateur Python gère APT, la mise à jour/clonage Git, TCPDF, rsync, services et contrôles d’API. La configuration de la pile serveur est également implémentée dans `setup_server/`; le paquet Python est intégré à l’ISO préseedée par `sae_vm`. Le script `setup-server.sh` est un shim compatible.

## Organisation

- `ssh/config.py` : paramètres validés;
- `ssh/transport.py` : appels SSH/SCP;
- `ssh/keys.py` : clé hôte, déploiement et Tailscale;
- `ssh/client_access.py` : accès sécurisé client → serveur;
- `ssh/host_config.py` : mises à jour idempotentes des alias dans `~/.ssh/config`;
- `ssh/cli.py` : orchestration et codes de sortie.

Les shims `.sh` existants sont conservés pour compatibilité, mais ce workflow est implémenté en Python.

## Hébergement : identifiants et accès SFTP

Une requête `hosting` crée le compte système, le répertoire publié, le quota, le vhost
Apache, l'enregistrement DNS local et un accès SFTP confiné :

- mot de passe aléatoire (`secrets.token_urlsafe(32)`), posé par `chpasswd` sur son
  entrée standard ; il n'apparaît dans aucun argument, aucun fichier et aucun journal ;
- shell `/usr/sbin/nologin` ; le résultat renvoie `account`, `sftp_host`, `sftp_path`
  (`/public`), `document_root`, `quota_mb` et, uniquement à la création, `password` ;
- bloc `Match User <compte>` isolé dans une région managée en fin de `sshd_config`
  (`ChrootDirectory` = `<web_root>/<compte>`, `ForceCommand internal-sftp -d /public`,
  `PermitTTY no`, `AllowTcpForwarding no`, `PermitTunnel no`), validé par `sshd -t`
  avant rechargement de `ssh` ;
- le répertoire de chroot doit appartenir à `root` et ne pas être inscriptible par le
  groupe ou le monde, sinon le provisioning refuse (`SFTP chroot directory must be
  root-owned and not group/world writable`).

Tests : `python3 -m unittest tests.provisioning.test_hosting_credentials` (création,
secret, idempotence, coexistence de deux clients, dry-run, refus fail-closed).
Canari réel sur machine jetable : `projet/tests-manuels/test-provisioning-live.py`.

