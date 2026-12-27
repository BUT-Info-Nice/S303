# SAE S3.01 — DataMining

Infrastructure et application d'un hébergeur fictif, réalisées dans le cadre de la SAE S3.01
du BUT Informatique (IUT de Nice, 2026-2027).

Le dépôt contient trois ensembles qui se répondent :

- une **application web** (site vitrine, espace client, console d'administration) en PHP 8.2,
  architecture MVC écrite à la main, sans framework, avec une API JSON ;
- un **outil de provisionnement** en Python qui crée réellement les ressources vendues sur un
  serveur Debian : comptes d'hébergement, hôtes virtuels Apache, DNS local, certificats TLS,
  quotas, boîtes mail, bases MySQL et PostgreSQL, espaces de sauvegarde ;
- un **pilotage de machines virtuelles** VirtualBox (création, diagnostic, réparation,
  démarrage), utilisé comme laboratoire d'essai du provisionnement.

## Sommaire

- [Architecture](#architecture)
- [Prérequis](#prérequis)
- [Démarrage rapide](#démarrage-rapide)
- [Tests](#tests)
- [Outils en ligne de commande](#outils-en-ligne-de-commande)
- [Déploiement](#déploiement)
- [Machines virtuelles](#machines-virtuelles)
- [Documentation](#documentation)
- [Conventions](#conventions)
- [Licence](#licence)

## Architecture

```
Poste hôte (Debian, VirtualBox)
├── sae-server      VM serveur : Apache, PHP 8.2, MariaDB, Dovecot, Postfix,
│                                helper root de provisionnement, sauvegardes
└── sae-client      VM cliente : navigateur, client SSH/SFTP, Thunderbird

Dépôt
├── projet/front          Feuilles de style et JavaScript (design system, pages)
├── projet/back           PHP : MVC maison, API JSON, vues serveur, tests
├── sae_provision         Provisionnement réel du serveur (Python, root)
├── sae_vm                Cycle de vie des VM VirtualBox (Python)
├── sae_cli               Console de configuration et de documentation (Python)
├── cahier-des-charges    Cahier des charges, documentation technique, scripts serveur
└── tests                 Suites de tests (unitaires, labo, navigateur)
```

Le serveur d'application et la machine de laboratoire sont deux VM distinctes : le
provisionnement s'exécute sur l'hôte des VM, jamais depuis l'invité, et l'application web ne
manipule les ressources système qu'au travers d'un helper root appelé en `sudo -n`, alimenté en
JSON sur son entrée standard.

## Prérequis

| Besoin | Version | Usage |
| --- | --- | --- |
| Python | ≥ 3.10 | provisionnement, pilotage des VM, suites de tests |
| PHP | 8.2 | application et API |
| MySQL ou MariaDB | 8.0 / 10.5 | base de l'application |
| Apache | 2.4 | serveur web et hôtes virtuels des clients |
| VirtualBox | 7.1 | machines virtuelles de laboratoire |
| Playwright | ≥ 1.50 | suites navigateur (facultatif) |
| WeasyPrint, Markdown | ≥ 70 / ≥ 3.7 | génération des PDF (facultatif) |

Les dépendances Python de développement sont déclarées dans `pyproject.toml` :

```bash
python3 -m venv .venv && . .venv/bin/activate
pip install -e ".[dev]"
pip install -e ".[browser-test]"     # suites Playwright
pip install -e ".[pdf-weasyprint]"   # génération des PDF
```

## Démarrage rapide

```bash
git clone https://github.com/BUT-Info-Nice/S303.git
cd S303

python3 -m unittest discover -s tests/vm -t .           # pilotage des VM
python3 -m unittest discover -s tests/provisioning -t . # provisionnement
```

Pour un essai local, le serveur intégré de PHP suffit ; les paramètres de connexion
proviennent de `projet/back/config/config.php` ou de l'environnement :

```bash
cd projet
DB_DRIVER=mysql DB_HOST=127.0.0.1 DB_NAME=datamining DB_USER=… DB_PASS=… \
  php -S 127.0.0.1:8000 -t back/public
```

Sur le serveur, `run_api.sh` active les services et vérifie que le catalogue répond :

```bash
sudo ./run_api.sh                       # http://127.0.0.1/api/offers
sudo ./run_api.sh https://example.test/api/offers
```

La base se crée depuis le schéma versionné, puis les migrations s'appliquent :

```bash
mysql -u <utilisateur> -p <base> < projet/back/config/database.sql
./test_all.sh --migrate                 # base déjà initialisée : migrations seules
```

## Tests

Les suites sont indépendantes et se lancent sans serveur, sauf mention contraire.

| Suite | Commande | Portée |
| --- | --- | --- |
| VM | `python3 -m unittest discover -s tests/vm -t .` | commandes VirtualBox, réparation VT-x, installation |
| Provisionnement | `python3 -m unittest discover -s tests/provisioning -t .` | comptes, hôtes, DNS, TLS, quotas, mail, bases, sauvegardes |
| Laboratoire | `python3 -m unittest discover -s tests/lab -t .` | canaris, politique, nettoyage, écoutes réseau |
| Console | `PYTHONPATH=. python3 -m unittest tests.cli.test_cli` | `sae-cli`, guide de schéma |
| PHP | `php projet/back/tests/run.php` | contrôleurs, sécurité, schéma, pages rendues |
| API | `php projet/back/tests/run-api.php` | contrat HTTP de l'API |
| Navigateur | `python tests/browser/run_auth_suite.py --admin-via-sudo` | parcours réels (Playwright, PHP et MySQL requis) |

`./test_all.sh` enchaîne l'ensemble et rend un code non nul au premier échec constaté, sans
s'arrêter aux étapes suivantes.

Relevé du 27/12/2026, à titre indicatif : 83 tests VM, 287 tests de provisionnement, 86 tests
de laboratoire, 19 tests de console, 11 classes de tests PHP, 10 suites navigateur.

### Recette et audit

- `projet/tests-manuels/audit-sauvegardes.sh` — audit en lecture seule de la chaîne de
  sauvegardes (mode de provisionnement, helper, tâche quotidienne, espaces, rétention, API),
  qui imprime pour chaque contrôle l'attendu et le constaté ;
- `projet/tests-manuels/PROTOCOLE_SAUVEGARDES_CD31.md` — protocole manuel des sauvegardes ;
- `projet/tests-manuels/PLAN_TESTS_MANUELS.md` — plan de recette complet, cas par cas.

## Outils en ligne de commande

Installés par `pip install -e .`, ou utilisables sans installation via `python3 -m`.

| Commande | Rôle |
| --- | --- |
| `sae-vm install` | crée les VM serveur et cliente |
| `sae-vm status` | état des VM et de l'accès SSH (`--ssh-check`, lecture seule) |
| `sae-vm start <nom>` | démarre une VM, en réparant le mode racine VT-x si nécessaire |
| `sae-vm repair` | répare l'hôte (modules, réseau host-only) ; `--cycle-kvm`, `--blacklist-kvm` |
| `sae-vm doctor` | diagnostic de l'hôte et de ses prérequis |
| `sae-setup-server` | installe et configure le serveur (Apache, PHP, base, mail) |
| `sae-install-server` | installation complète : dépôt, pile serveur, déploiement |
| `sae-configure-ssh` / `sae-configure-vm` | accès SSH et configuration des VM |
| `sae-verify-server` | contrôle l'état du serveur installé |
| `sae-cli` | console de documentation et de configuration interactive |

Ces commandes s'exécutent **depuis la racine du dépôt** (`python3 -m sae_vm …`), pour éviter de
mélanger le code du dépôt et une éventuelle version installée par `pip`.

## Déploiement

```bash
./deploy.sh --dry-run     # affiche les copies sans rien écrire
./deploy.sh               # publie projet/front et projet/back
./deploy.sh --pull        # met d'abord à jour la branche courante (git pull --ff-only)
./deploy.sh --seed-sql    # applique le schéma et les données de démonstration
```

Les destinations par défaut sont `/var/www/sae/front` et `/var/www/sae/back` ; les variables
`SAE_DEPLOY_ROOT`, `SAE_FRONT_DEST` et `SAE_BACK_DEST` les remplacent. Le script ne touche ni à
la configuration Apache, ni aux secrets, ni à la base, sauf demande explicite.

Variables d'environnement principales :

| Variable | Effet |
| --- | --- |
| `SAE_PROVISIONING_MODE=system` | active le provisionnement réel ; sans elle, l'application reste en simulation |
| `SAE_SFTP_HOST` | hôte annoncé au client pour l'accès SFTP de ses sauvegardes |
| `SAE_DB_*` | connexion à la base de l'application |
| `DATAMINING_TEST_API_URL` | API ciblée par les tests d'intégration |

## Machines virtuelles

```bash
./run_server.sh          # démarre sae-server en mode sans fenêtre et attend SSH
./run_client_gui.sh      # démarre sae-client avec son interface graphique
sudo python3 -m sae_vm status --ssh-check
```

Les VM vivent sur l'hôte, pas dans une invitée. En cas de refus de démarrage
`VERR_VMX_IN_VMX_ROOT_MODE`, la procédure complète — deux causes distinctes, réparation en une
commande, prévention — est décrite dans
[`cahier-des-charges/docs/FICHE_VIRTUALBOX_VTX.md`](cahier-des-charges/docs/FICHE_VIRTUALBOX_VTX.md).

## Documentation

| Document | Contenu |
| --- | --- |
| [`cahier-des-charges/Cahier_des_charges_SAE_S3.01_DataMining.md`](cahier-des-charges/Cahier_des_charges_SAE_S3.01_DataMining.md) | cahier des charges, exigences et annexes |
| [`cahier-des-charges/docs/ARCHITECTURE.md`](cahier-des-charges/docs/ARCHITECTURE.md) | architecture applicative et réseau |
| [`cahier-des-charges/docs/STACK.md`](cahier-des-charges/docs/STACK.md) | pile technique retenue et justifications |
| [`cahier-des-charges/docs/BASE_DE_DONNEES.md`](cahier-des-charges/docs/BASE_DE_DONNEES.md) | modèle de données et migrations |
| [`cahier-des-charges/docs/PRESEED_SERVER.md`](cahier-des-charges/docs/PRESEED_SERVER.md) | installation du serveur et dépannage |
| [`projet/DOC.md`](projet/DOC.md) | documentation de l'application et de ses parcours |
| [`projet/tests-manuels/PLAN_TESTS_MANUELS.md`](projet/tests-manuels/PLAN_TESTS_MANUELS.md) | plan de recette |
| [`STYLEGUIDE.md`](STYLEGUIDE.md) | conventions de code et de documentation |

## Conventions

- **Une preuve, pas une affirmation.** Les comptes rendus distinguent ce qui est démontré par
  une sortie de commande, ce qui est supposé et ce qui reste non prouvé.
- **Aucun secret dans le dépôt.** Mots de passe, jetons et clés sont générés à l'exécution,
  remis une seule fois au client et jamais journalisés.
- **Le serveur ne se configure jamais depuis l'invité.** Provisionnement et réparation
  s'exécutent sur l'hôte, avec le helper root pour seule interface privilégiée.
- **Formats.** PHP : `.php-cs-fixer.php` ; Python : `ruff` (ligne 100, cible 3.10) ; front :
  Prettier (`.prettierrc.json`).

```bash
ruff check . && ruff format --check .
php vendor/bin/php-cs-fixer fix --dry-run
npx prettier --check "projet/front/**/*.{css,js}"
```

## Licence

Le code est distribué sous licence MIT ([`LICENSE`](LICENSE)) ; la documentation sous
Creative Commons Attribution 4.0 ([`LICENSE-DOCUMENTATION`](LICENSE-DOCUMENTATION)).
