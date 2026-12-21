# SAE VM — CLI Python pour installer les VM

Ce projet fournit une interface Python modulaire et testable au script existant `cahier-des-charges/scripts/install-vm.sh`. Il garde la logique VirtualBox/QEMU actuelle comme moteur de compatibilité, mais centralise les commandes, les options et les vérifications dans un CLI Python extensible. Aucune dépendance Python externe n’est requise.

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

Le nom principal déclaré pour le site est désormais `dataminer.sae.fr`. **La configuration, le certificat et le contrôle de SAN de l’installateur ne sont pas encore migrés** : le certificat actuel `cahier-des-charges/scripts/datamining.sae.fr.crt` couvre l’ancien alias `datamining.sae.fr` uniquement.

Pour provisionner une nouvelle VM cliente avec l’ancien certificat (compatibilité temporaire uniquement) :

```bash
python3 -m sae_vm install --backend virtualbox --role client \
  --ca-cert cahier-des-charges/scripts/datamining.sae.fr.crt
```

Ce fichier contient le certificat public `DNS:datamining.sae.fr` avec `CA:TRUE`. Il **ne valide pas** le nouveau nom `dataminer.sae.fr`. Ne le présente pas comme la chaîne de confiance du domaine principal. La clé privée `.key` ne doit jamais être fournie ni incluse dans l’image ou le dépôt.

Après émission et validation d’un certificat pour `dataminer.sae.fr`, l’installateur, son contrôle SAN, le nom de fichier, les tests et cette section devront être mis à jour ensemble. Les VM déjà installées ne sont pas modifiées par l’option `--ca-cert`.

## Installation optionnelle de la commande

Le CLI peut être utilisé directement avec `python3 -m sae_vm`. Pour installer les points d’entrée `sae-vm` et `sae-cli` dans un environnement virtuel isolé :

```bash
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -e .
sae-vm --help
```

## Architecture

- `cli.py` : arguments et commandes (`install`, `doctor`).
- `installer.py` : options validées, commande du backend, variables d’environnement, exécution/dry-run et diagnostic des dépendances.
- `__main__.py` : prise en charge de `python -m sae_vm`.
- `cahier-des-charges/scripts/install-vm.sh` : moteur existant conservé pour limiter les risques de régression pendant la migration.

Les nouveaux fournisseurs de VM ou étapes de provisionnement peuvent être ajoutés par modules sans transformer le CLI en script monolithique. La migration des détails internes Bash vers des modules Python dédiés peut se faire progressivement, avec les mêmes tests d’acceptation.
