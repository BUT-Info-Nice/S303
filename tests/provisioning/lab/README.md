# Laboratoire isolé de recette du provisioning (Python)

Ce projet prépare une VM Debian minimale headless et séparée des VM personnelles/de recette. Il réutilise le générateur Python `sae_vm` et place les disques/fichiers sous `tests/provisioning/.lab-state/`. Backend par défaut : **VirtualBox**. QEMU reste disponible en option. Pas d’interface graphique invitée.

## Sécurité et limites

- `plan` et `doctor` ne créent aucune VM.
- `create` exige les deux confirmations `--confirm --allow-nat`.
- Le réseau NAT permet l’accès sortant; si la règle impose l’absence d’accès Internet, ne pas lancer `create`. Configurer alors une isolation réseau dédiée avant de poursuivre.
- La VM VirtualBox porte le nom isolé `sae-prov-lab-sae-server`, utilise un répertoire de base séparé et le port SSH local 35222. Le nom de VM normal `sae-server` n’est pas touché.
- Profil de laboratoire optimisé : Debian 12 netinst, headless, SSH + sudo + curl + Python seulement, sans pile SAE, Apache, SGBD, mail, environnement graphique ni mise à niveau complète à l’installation; 2 vCPU, 2 Gio RAM, disque 12 Gio. Les services nécessaires devront être installés par les tests de provisioning eux-mêmes.
- Le profil allégé utilise un nom et un répertoire distincts (`sae-prov-lab-min-sae-server`, `.lab-state/minimal`) afin de ne pas toucher à l’ancienne VM complète `sae-prov-lab-sae-server` si elle existe déjà.
- `destroy` doit être lancé avec le même backend et n’efface la VM portant le nom exact du labo ainsi que le dossier avec marqueur.
- `Provisionner.php` possède maintenant un chemin de provisioning local derrière `SAE_PROVISIONING_MODE=system` et `SAE_ALLOW_SIMULATED_PAYMENT_PROVISIONING=1`; le setup installe un wrapper sudoers limité et une configuration root-owned désactivée par défaut. Aucun résultat de test simulé ne vaut preuve de provisioning réel; la recette E2E n’est autorisée qu’après configuration explicite et vérification de la VM jetable.

## Commandes depuis la racine du dépôt

```bash
# Vérifier VirtualBox, xorriso et Python (aucune modification)
python3 -m tests.provisioning.lab.cli --backend virtualbox doctor

# Afficher le plan uniquement
python3 -m tests.provisioning.lab.cli --backend virtualbox plan

# Créer et démarrer la VM jetable (téléchargement ISO et modifications VirtualBox)
python3 -m tests.provisioning.lab.cli --backend virtualbox create --confirm --allow-nat

# Installer uniquement le wrapper restreint (modifie sudoers; pas de provisioning)
# À exécuter seulement sur la VM jetable isolée, après examen de cette option
sudo env PYTHONPATH="$PWD" python3 -m sae_provision.setup_server.cli --install-customer-provisioner-only

# Preuve réelle du provisioning des bases clientes sur une machine de labo (root)
# Crée base + compte MySQL ET PostgreSQL via le helper, vérifie les droits et
# l'idempotence, puis nettoie. --activer-config active temporairement le
# provisioning dans /etc/sae/customer-provisioning.json (restauré ensuite).
sudo tests/provisioning/lab/verifier_sgbd.sh --activer-config
sudo tests/provisioning/lab/verifier_sgbd.sh --engine pgsql --garder

# Lancer les tests unitaires sans démarrer de VM
python3 -m unittest tests.provisioning.lab.test_lab -v

# Après collecte des preuves, supprimer la VM et les données du labo seulement
python3 -m tests.provisioning.lab.cli --backend virtualbox destroy --confirm
```

Pour QEMU, remplacer `--backend virtualbox` par `--backend qemu`. Ne lancez `create` qu’après lecture du plan et acceptation de l’accès NAT. Ne saisissez aucun mot de passe personnel; les accès sont ceux de la VM jetable.
