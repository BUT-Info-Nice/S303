# CLI Python SAE S3.01

CLI interactif modulaire, sans dépendance Python externe. Les actions système s’appuient sur les outils présents sur l’hôte (`ssh`, `scp`, `VBoxManage`, `sudo`) et continuent à appeler les scripts Bash spécialisés du dépôt pour l’installation des VM et la configuration des logiciels.

## Lancer

À la racine du dépôt :

```bash
./sae-cli
# ou, pour compatibilité avec les anciens documents :
./config_ui.sh
# ou :
python3 -m sae_cli
```

Le menu regroupe les opérations par poste client, serveur et hôte/infrastructure. Dans le sous-menu Serveur :

- « Questions SQL » ouvre un catalogue navigable par catégories et imprime la requête correspondant à la question choisie. Les exemples sont des `SELECT` en lecture seule; ils ne se connectent pas à la base et ne s’exécutent jamais. Les paramètres tels que `:client_id` sont des placeholders à remplacer/paramétrer dans votre client SQL.
- « Schéma SQL — expliquer la construction de toutes les tables » détaille l’ordre de création, l’objectif, toutes les colonnes, les clés, index, relations, règles de suppression et le DDL réel des 11 tables repérées dans `projet/back/config/database.sql`. L’option `A` affiche le guide complet; les numéros affichent une table à la fois. La documentation est contrôlée par tests pour rester alignée sur les tables et colonnes du fichier SQL.
- « Architecture MVC — explication complète du code » décrit le rendu des vues PHP serveur depuis `projet/back/app/Views/pages/`, le routage par `PageController`/`View::render()`, les ressources JavaScript statiques et les appels API JSON. Il signale aussi les limites métier, les accès SQL directs dans certains contrôleurs et le paiement simulé. L’option `A` affiche le guide complet.

Le point d’entrée historique `./config_ui.sh` lance ce même menu Python.

Les modules Python sont séparés par responsabilité :

- `config.py` : chemins, ports, variables d’environnement et cible VM ;
- `runtime.py` : exécution contrôlée des commandes, SSH/SCP, confirmations et sudo distant ;
- `client.py` : rapport et configuration du poste client ;
- `server/` : actions serveur réparties entre rapports/configuration (`reports.py`), Apache (`apache.py`), tests (`testing.py`), socle commun (`common.py`) et validateurs (`helpers.py`) ;
- `host.py` : VirtualBox, création de VM et attente SSH ;
- `docs.py` : architecture et inventaire documentaire ;
- `app.py` : navigation, assemblage des actions et gestion des erreurs.

Aucune opération de test destructive ni aucun envoi d’e-mail n’est lancé automatiquement. Les actions d’installation et la suite de tests serveur demandent une confirmation. Dans le sous-menu Serveur, « Test API PHP complet » enchaîne les vérifications serveur, les URL API puis `tests/run.php` et `tests/run-api.php`. Avant d’exécuter ces deux dernières suites, il exige une confirmation explicite et le nom d’une base isolée existante se terminant par `_test` ou `_tests` (par défaut `datamining_test`, personnalisable par `SAE_PHP_TEST_DB_NAME`). Ces tests créent des données; elles peuvent subsister dans cette base dédiée. Ils ne doivent jamais cibler la base `datamining` de production.

## Configuration

Les variables historiques restent prises en charge :

- `SAE_VM_USER` (défaut `sae`) ;
- `SAE_SERVER_PORT` (défaut `2222`, QEMU `3222`) ;
- `SAE_CLIENT_PORT` (défaut `2232`, QEMU `3232`) ;
- `SAE_API_URL`, `SAE_API_TEST_DOMAIN`, `SAE_SERVER_IP` ;
- `SAE_VM_BACKEND=virtualbox|qemu`.

## Tests unitaires

```bash
python3 -m unittest discover -s tests/cli -v
```

Le CLI n’installe pas son environnement Python dans le système; il utilise uniquement la bibliothèque standard. `pyproject.toml` déclare aussi un point d’entrée installable `sae-cli`. Comme les scripts d’installation restent des ressources du dépôt, exécute-le depuis le checkout ou passe `--root /chemin/vers/S303`.
