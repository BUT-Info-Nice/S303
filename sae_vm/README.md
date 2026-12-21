# SAE VM — CLI Python pour installer les VM

Le provisionnement VirtualBox/QEMU, la préparation des ISO Debian préseedées et la gestion des disques sont implémentés en Python, dans des modules testables. `cahier-des-charges/scripts/install-vm.sh` est uniquement un shim de compatibilité vers ce CLI. Aucune dépendance Python externe n’est requise.

## Prérequis

- Python 3.10 ou plus récent.
- Les prérequis correspondant au backend choisi : VirtualBox (`VBoxManage`, `xorriso`, `wget`) ou QEMU (`qemu-system-x86_64`, `qemu-img`). Le script existant prend également en charge certains chemins d’outils personnalisés via ses variables d’environnement.

## Utilisation depuis la racine du dépôt

Vérifier les prérequis sans installer ni modifier quoi que ce soit :

```bash
python3 -m sae_vm doctor --backend virtualbox
python3 -m sae_vm doctor --backend qemu
```

Afficher la commande sans exécuter l’installation :

```bash
python3 -m sae_vm install --backend virtualbox --role client --dry-run
```

Installer ou démarrer les rôles :

```bash
python3 -m sae_vm install --backend virtualbox
python3 -m sae_vm install --backend virtualbox --role client
python3 -m sae_vm install --backend virtualbox --role server
python3 -m sae_vm install --backend qemu --role client --wait-ssh
```

Sans `--role`, serveur et client sont traités. `--role` peut être répété pour choisir les deux rôles explicitement.

### Certificat TLS interne — transition de domaine

Le nom principal doit être `dataminer.sae.fr`; `datamining.sae.fr` est un ancien nom de test. Le certificat actuel `cahier-des-charges/scripts/datamining.sae.fr.crt` ne couvre que l’ancien nom et ne doit pas être injecté pour le domaine principal. L’installateur valide certificat, expiration, SAN et contrainte CA avant intégration. Un certificat conforme pour le nouveau domaine doit être déployé dans le fichier `.crt` du projet avant la distribution.

Utilisez `--ca-cert` ou définissez `SAE_TLS_CA_CERT` avec le chemin du certificat public `.crt` émis pour `dataminer.sae.fr`. Ne fournissez jamais de clé privée `.key`. L’installateur doit refuser un certificat sans SAN couvrant le domaine principal ou sans `CA:TRUE`. Les VM déjà installées ne sont pas modifiées par cette option.

## Installation optionnelle de la commande

Le CLI peut être utilisé directement avec `python3 -m sae_vm`. Pour installer les points d’entrée `sae-vm` et `sae-cli` dans un environnement virtuel isolé :

```bash
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -e .
sae-vm --help
```

## Architecture

- `config.py` : chemins ISO, outils, ports et variables d’environnement.
- `preseed.py` : modification des paramètres de démarrage et commandes late-command.
- `iso_builder.py` / `iso_build.py` : validation, téléchargement, personnalisation et génération atomique d’ISO.
- `virtualbox.py` : réseau host-only, création, reprise, démarrage et attente SSH.
- `qemu.py` : validation ports, images QCOW2, processus PID, réseau multicast, redirections et attente SSH.
- `runner.py` : exécution contrôlée des outils hôte, y compris micromamba pour QEMU.
- `cli.py` / `installer.py` : interface, validation et orchestration.

Les scripts Shell de compatibilité ne contiennent pas le moteur de création : ils transmettent les options au CLI Python.
