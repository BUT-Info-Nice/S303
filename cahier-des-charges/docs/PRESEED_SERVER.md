# Preseed du serveur DataMining

Cette documentation décrit l'installation automatisée de la VM `sae-server` sous
Debian 12 (Bookworm). Le preseed installe le système et la pile technique ; le
code source du projet est ensuite déployé par SFTP ou rsync.

## Fichiers utilisés

| Fichier | Rôle |
| --- | --- |
| [`../scripts/preseed-server.cfg`](../scripts/preseed-server.cfg) | Réponses debconf pour l'installation Debian 12 de `sae-server`. |
| [`../scripts/setup-server.sh`](../scripts/setup-server.sh) | Configuration post-installation des services, de la base, du réseau et de la sécurité. |
| [`../scripts/install-vm.sh`](../scripts/install-vm.sh) | Téléchargement de l'ISO Debian, recompilation d'une ISO préseedée et création d'une VM VirtualBox ou QEMU. |
| [`../scripts/build-qemu.sh`](../scripts/build-qemu.sh) | Compile et installe QEMU 11.1.4 depuis les sources locales, sans `sudo` ni nettoyage des répertoires source/build. |
| [`../scripts/install-qemu-client.sh`](../scripts/install-qemu-client.sh) | Compile QEMU seulement si nécessaire, puis crée/démarre uniquement `sae-client`. |
| [`../scripts/config-vm.sh`](../scripts/config-vm.sh) | Vérifie le marqueur de configuration du serveur ; configure le poste client. |
| [`../../projet/back/config/database.sql`](../../projet/back/config/database.sql) | Schéma MariaDB et données de démonstration, copié dans l'ISO. |

`preseed.cfg` reste le preseed du poste client. `install-vm.sh` choisit donc
automatiquement le bon fichier pour chaque rôle. La variable `PRESEED` permet
encore de forcer un fichier unique pour les deux rôles.

## Prérequis sur la machine hôte

- VirtualBox 7 ou supérieur (`VBoxManage`) pour le backend par défaut, ou un
  binaire QEMU local pour `--qemu` ;
- `xorriso` pour extraire et recompiler l'ISO Debian ;
- `wget` si l'ISO Debian n'est pas déjà présente ;
- un accès réseau aux miroirs Debian pendant l'installation ;
- environ **2 Gio d'espace libre** sur le système de fichiers contenant
  `cahier-des-charges/scripts/build` pendant la compilation de l'ISO préseedée.
  L'arborescence extraite et l'ISO générée coexistent temporairement ; l'ISO
  Debian source (environ 677 Mo) occupe en plus son propre espace.

Sur Debian/Ubuntu pour le backend VirtualBox :

```bash
sudo apt install virtualbox xorriso wget
```

## Sans droits administrateur

Si `sudo` n'est pas disponible, `xorriso` et `isolinux` peuvent être téléchargés
puis extraits dans le répertoire personnel. Aucun paquet système n'est installé :

```bash
TOOLS="$HOME/.local/share/sae-vm-tools"
mkdir -p "$TOOLS/debs" "$TOOLS/root"
(
  set -e
  cd "$TOOLS/debs"
  apt download xorriso isolinux
  # Les noms des bibliothèques changent avec la version de Debian
  # (libisofs6/libburn4 sur Bookworm, variantes t64 sur Trixie).
  for pkg in \
    libisoburn1t64 libisofs6t64 libburn4t64 libjte2 libreadline8t64 \
    libisoburn1 libisofs6 libburn4 libreadline8; do
    if apt-cache show "$pkg" 2>/dev/null | grep -q '^Package:'; then
      apt download "$pkg"
    fi
  done
  for deb in ./*.deb; do
    dpkg-deb -x "$deb" "$TOOLS/root"
  done
)

export LD_LIBRARY_PATH="$TOOLS/root/usr/lib/x86_64-linux-gnu:$TOOLS/root/usr/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
"$TOOLS/root/usr/bin/xorriso" -version
ldd "$TOOLS/root/usr/bin/xorriso" | grep 'not found' || true
```

`install-vm.sh` détecte automatiquement les outils dans
`~/.local/share/sae-vm-tools/root`. Il est ensuite lancé normalement, sans
`sudo` :

```bash
./cahier-des-charges/scripts/install-vm.sh server
```

Variables facultatives pour utiliser d'autres emplacements :

```bash
XORRISO_BIN=/chemin/vers/xorriso \
ISOHDPFX_BIN=/chemin/vers/isohdpfx.bin \
./cahier-des-charges/scripts/install-vm.sh server
```

Si `apt download` ne trouve pas les paquets, c'est que les listes APT locales ne
sont pas à jour ; il faut alors récupérer les fichiers `.deb` correspondant à la
distribution depuis un poste disposant des droits administrateur, puis les
extraire avec `dpkg-deb -x`.

## Installation

Depuis la racine du dépôt :

```bash
# Serveur uniquement
./cahier-des-charges/scripts/install-vm.sh server

# Poste client uniquement, puis son environnement graphique
./cahier-des-charges/scripts/install-vm.sh client
./cahier-des-charges/scripts/config-vm.sh client
```

Sans argument, le script installe les deux VM. Il ne modifie pas une VM déjà
présente. L'ISO préseedée est mise en cache dans
`cahier-des-charges/scripts/build/debian-12-preseed-server.iso` ; elle est
recompilée si le preseed, le script serveur, le schéma SQL, le script
d'installation ou l'ISO Debian source ont changé. L'ISO source par défaut est
Debian 12.15.0 ; une ISO locale absente, incomplète ou invalide est téléchargée
à nouveau.

Le client n'a pas besoin de `config-vm.sh server` : le serveur est configuré par
le late command du preseed. La commande `config-vm.sh server` vérifie seulement
que le marqueur `/var/lib/sae-server-configured` existe.

## Backend QEMU (en complément de VirtualBox)

`install-vm.sh` garde VirtualBox comme backend par défaut. L'option `--qemu`
utilise l'installation locale de QEMU et les mêmes preseeds Debian ; QEMU n'a
pas besoin de droits administrateur. Pour le build local de QEMU 11.1.4, les
chemins par défaut sont `~/.local/qemu/bin` et
`~/.local/share/mamba/envs/qemu-build` (l'environnement micromamba est utilisé
pour charger les bibliothèques de QEMU si disponible).

```bash
# Une commande : réutilise QEMU s'il est déjà installé, puis installe uniquement sae-client
./cahier-des-charges/scripts/install-qemu-client.sh

# Forcer la recompilation de QEMU 11.1.4 avant d'installer le client
./cahier-des-charges/scripts/install-qemu-client.sh --rebuild-qemu

# Ou exécuter seulement l'étape de compilation QEMU
./cahier-des-charges/scripts/build-qemu.sh

# Pour créer aussi le serveur, le lancer explicitement à part
./cahier-des-charges/scripts/install-vm.sh --qemu server

# Compléter/configurer uniquement le client via SSH QEMU
SAE_VM_BACKEND=qemu ./cahier-des-charges/scripts/config-vm.sh client

# Facultatif, si le serveur QEMU existe aussi : clés SSH client→serveur
SAE_VM_BACKEND=qemu ./cahier-des-charges/scripts/configure-passwordless.sh server client
```

`install-qemu-client.sh` ne compile pas une seconde fois si les deux binaires QEMU
sont déjà installés ; `--rebuild-qemu` force cette étape. `build-qemu.sh` utilise
par défaut les sources `/tmp/qemu-11.1.4-src`, le build existant
`/tmp/qemu-11.1.4-build-ready`, l'environnement micromamba `qemu-build` et le
préfixe `~/.local/qemu`. Il installe les dépendances Conda nécessaires, puis
configure avec GTK/SLIRP et les options `--disable-keyring`/`--disable-libkeyutils`
validées pour ce build. Il ne lance ni `make clean` ni suppression du build ; les
chemins et le nombre de jobs peuvent être ajustés avec `QEMU_SOURCE_DIR`,
`QEMU_BUILD_DIR`, `QEMU_PREFIX`, `QEMU_ENV_NAME` et `JOBS`.

QEMU crée ses disques QCOW2 séparément, sous
`cahier-des-charges/scripts/vms/qemu/`, et ses ISO préseedées portent le suffixe
`-qemu`. Les fichiers et VM VirtualBox ne sont ni supprimés ni modifiés. Si un
disque QCOW2 existe déjà, le script le valide puis le réutilise sans le recréer.
Pour choisir un autre emplacement, définir `QEMU_VM_DIR` ; pour utiliser une
autre installation, définir `QEMU_PREFIX`, `QEMU_BIN`, `QEMU_IMG_BIN` et, si
nécessaire, `QEMU_ENV_PREFIX`/`MICROMAMBA_BIN`.

Le backend utilise par défaut l'émulation logicielle TCG (`QEMU_ACCEL=tcg`),
car `/dev/kvm` n'est pas disponible sur l'hôte concerné ; l'installation,
notamment celle du client graphique, peut donc être lente. Le serveur est lancé
sans fenêtre, le client avec GTK. Sur un hôte sans session graphique, définir
`QEMU_CLIENT_DISPLAY=none` (la console graphique du client ne sera alors pas
visible).

Le réseau NAT QEMU fournit l'accès Internet et les redirections SSH. Un réseau
LAN privé partagé entre les deux VM est créé par multicast QEMU ; l'hôte doit
laisser passer le multicast local (groupe `239.192.56.10`, port UDP `12345`,
configurables avec `QEMU_LAN_MCAST` et `QEMU_LAN_PORT`). Le serveur garde
`192.168.56.10/24` et le client reçoit `192.168.56.11/24` sur cette interface.
L'ISO serveur QEMU ajoute également des règles UFW limitées au sous-réseau NAT
QEMU pour que les redirections HTTP/HTTPS de l'hôte puissent atteindre Apache.
Depuis l'hôte, les ports par défaut sont séparés de ceux de VirtualBox pour
permettre aux deux backends de coexister :

| Accès QEMU | Valeur par défaut |
| --- | --- |
| SSH serveur | `ssh -p 3222 sae@127.0.0.1` |
| SSH client | `ssh -p 3232 sae@127.0.0.1` |
| HTTP serveur | `http://127.0.0.1:8080/` |
| HTTPS serveur | `https://127.0.0.1:8443/` |
| LAN privé entre les VM | serveur `192.168.56.10`, client `192.168.56.11` |

Les ports peuvent être changés par `SAE_SERVER_PORT`, `SAE_CLIENT_PORT`,
`SAE_QEMU_HTTP_PORT` et `SAE_QEMU_HTTPS_PORT`. Pour une installation QEMU
existante, relancer `install-vm.sh --qemu <rôle>` redémarre le disque existant ;
l'ISO n'est montée que lors de la création initiale du disque.

Le preseed client installe l'environnement XFCE, Firefox ESR, Thunderbird,
FileZilla, SSH/SFTP, rsync, Git, Kitty, Neovim, Node.js/npm/pnpm, PHP CLI, les clients
MariaDB/PostgreSQL et les outils de test DNS/mail. Brave, VSCodium, l'extension
Codeium (Windsurf Plugin) et Tailscale sont ajoutés pendant le `late_command`,
et le starter NVChad est cloné pour `sae`. La première utilisation de Codeium
demande une connexion au compte Windsurf dans l'éditeur. phpMyAdmin reste
hébergé sur le serveur : il est utilisé depuis le navigateur du client,
conformément au schéma de l'énoncé.

`config-vm.sh client` complète cette base et peut être relancé sans réinstaller
les applications présentes. Comme Debian 12 fournit Neovim 0.7, une version
stable récente (0.11 minimum pour NVChad) est également installée dans
`~/.local` de `sae`. La configuration
[NVChad starter](https://nvchad.com/docs/quickstart/install) est clonée dans
`~/.config/nvim` ; une configuration existante est sauvegardée, jamais écrasée.
La couche [`../client/nvim`](../client/nvim) ajoute les LSP, formateurs et
parseurs Tree-sitter pour PHP, JavaScript/jQuery, HTML/CSS, JSON/YAML, SQL, Bash
et Lua. Les plugins et outils Mason se téléchargent au premier lancement de
`nvim`. Le script peut être relancé sans réinstaller les applications présentes.

Pour configurer SSH et Tailscale sur les deux VM, puis l'accès SSH du client vers
le serveur :

```bash
SAE_WITH_TAILSCALE=1 ./cahier-des-charges/scripts/configure-passwordless.sh server client
```

Depuis la VM cliente, les alias suivants utilisent une clé Ed25519 dédiée et une
entrée `known_hosts` vérifiée :

```bash
ssh sae-server-vbox   # 192.168.56.10
ssh sae-server-ts     # adresse Tailscale du serveur, si disponible
```

## Réseau et accès

| Élément | Valeur par défaut |
| --- | --- |
| Nom d'hôte | `sae-server` |
| Domaine interne | `webclient.fr` |
| Interface NAT | DHCP, utilisée pour les mises à jour et SSH via redirection |
| Interface host-only | `192.168.56.10/24` |
| Interface host-only de l'hôte | `192.168.56.1/24` |
| SSH depuis l'hôte | `ssh -p 2222 sae@127.0.0.1` |
| SFTP depuis l'hôte | port `2222`, utilisateur `sae` |
| DNS interne | `webclient.fr`, `ns.webclient.fr`, `mail.webclient.fr` → `192.168.56.10` |

Les paramètres d'installation sont injectés dans les entrées BIOS **et** UEFI,
avant le séparateur `---`, afin qu'ils soient bien interprétés par
l'installeur Debian.

## Comptes de démonstration

> Ces identifiants sont réservés à la SAÉ. Ne les utilisez pas sur une machine
> exposée sur Internet et ne les remplacez pas par des secrets versionnés.

| Service | Identifiant | Mot de passe |
| --- | --- | --- |
| Système | `sae` | `sae2026` |
| MariaDB local | `sae` | `sae2026` |
| MariaDB depuis le host-only ou Tailscale | `sae_client` | `sae2026` |
| Application de démonstration | `client@webclient.fr` | `sae2026` |

La connexion SSH directe à `root` est désactivée ; `sae` appartient au groupe
`sudo`.

## Services configurés

- **Apache 2 / PHP** : frontend dans `/var/www/sae/front`, API dans
  `/var/www/sae/back/public` exposée sous `/api`, stockage des factures dans
  `/var/www/sae/storage/invoices` ;
- **HTTPS** : certificat auto-signé Debian, à remplacer par un certificat de
  confiance pour un déploiement réel ;
- **phpMyAdmin** : disponible sous `/phpmyadmin` ;
- **MariaDB** : base `datamining`, encodage `utf8mb4`, utilisateurs local et
  host-only, initialisation au premier démarrage ;
- **BIND9** : zone maîtresse `webclient.fr`, récursion limitée aux réseaux
  locaux ;
- **Postfix / Dovecot** : SMTP local, soumission authentifiée sur le port 587,
  IMAP SSL sur 993 et POP3 SSL sur 995, quota de boîte de 1 Go ;
- **Quotas disque** : options `usrquota,grpquota` et activation au démarrage si
  la racine est en ext4 ;
- **Sauvegardes** : snapshot rsync quotidien à 03:00, dump MariaDB compressé,
  rétention de 180 jours dans `/var/backups/sae` ;
- **Sécurité** : UFW, fail2ban, mises à jour automatiques, chrony, rsyslog et
  rotation des logs de sauvegarde.

Le pare-feu autorise les services depuis le host-only et la plage Tailscale
`100.64.0.0/10`, mais pas depuis le réseau externe. Les politiques Tailscale
restent nécessaires pour limiter les accès à l'intérieur du Tailnet ; voir
[`../../projet/TAILSCALE.md`](../../projet/TAILSCALE.md).

## URLs de vérification

Depuis l'hôte ou le poste client :

```text
http://192.168.56.10/
https://192.168.56.10/          # certificat auto-signé
http://192.168.56.10/api/offers
http://192.168.56.10/phpmyadmin/
```

Après déploiement du code, le nom `webclient.fr` peut également être utilisé si
le client utilise `192.168.56.10` comme serveur DNS ou si une entrée locale est
configurée.

## Déploiement du code source

Le preseed ne copie pas le code applicatif dans l'ISO. Après l'installation et
le premier redémarrage, déployer les deux dossiers depuis l'hôte :

```bash
rsync -av --chown=root:root -e 'ssh -p 2222' --rsync-path='sudo rsync' --exclude=tests/ \
  projet/front/ sae@127.0.0.1:/var/www/sae/front/

rsync -av --chown=root:root -e 'ssh -p 2222' --rsync-path='sudo rsync' --exclude=tests/ \
  projet/back/ sae@127.0.0.1:/var/www/sae/back/
```

Le lien `/var/www/sae/back/storage` vers `/var/www/sae/storage` conserve le
chemin attendu par la configuration PHP du projet. La base est importée
automatiquement au premier boot si elle est vide. Pour la réimporter
manuellement :

```bash
ssh -p 2222 sae@127.0.0.1
sudo mysql -uroot < /usr/local/share/sae/database.sql
```

TCPDF n'est pas installé par le preseed ; suivre la procédure Composer du
[README projet](../../projet/README.md) si la génération PDF est nécessaire.

## Installation complète guidée

Le script [`../scripts/install_server.sh`](../scripts/install_server.sh) installe
Git, récupère le projet, installe la pile serveur, déploie l'application,
initialise MariaDB, ajoute TCPDF puis démarre les services.

Depuis l'hôte, sans avoir Git installé dans la VM :

```bash
scp -P 2222 cahier-des-charges/scripts/install_server.sh sae@127.0.0.1:/tmp/
ssh -t -p 2222 sae@127.0.0.1 'sudo bash /tmp/install_server.sh'
```

Après configuration de la clé SSH, les mêmes commandes sans mot de passe sont :

```bash
scp cahier-des-charges/scripts/install_server.sh sae-server-vbox:/tmp/
ssh -t sae-server-vbox 'sudo bash /tmp/install_server.sh'
```

Le script est réexécutable : il met à jour le dépôt, vérifie les paquets et les
sections déjà configurées, puis ne corrige que ce qui manque. Les marqueurs de
sections sont conservés dans `/var/lib/sae-server-setup/`. Pour réécrire les
configurations serveur et redémarrer les services concernés, malgré les vérifications :

```bash
sudo bash /tmp/setup-server.sh --restart
```

Cette option écrase les modifications manuelles des fichiers gérés par le script.
Elle ne réinstalle pas la VM ni ne supprime la base `datamining`; sauvegardez tout
de même vos configurations locales avant de l’utiliser. L’ancien équivalent reste
pris en charge : `sudo SAE_SETUP_FORCE=1 bash /tmp/setup-server.sh`.

La branche et le dossier sont configurables :

```bash
sudo SAE_REPO_BRANCH=main SAE_PROJECT_DIR=/home/sae/S303 \
  bash /tmp/install_server.sh
```

## Espace insuffisant pendant la construction de l'ISO

L'erreur xorriso `Image size ... exceeds free space on media` signifie que le
système de fichiers de `cahier-des-charges/scripts/build` n'a pas assez d'espace
libre. Le tree Debian extrait et l'ISO préseedée de sortie coexistent pendant
la compilation ; prévoir environ 2 Gio libres, en plus de l'ISO source.

Vérifier l'espace disponible sur le bon système de fichiers :

```bash
df -h cahier-des-charges/scripts/build
```

Libérer de l'espace sur ce volume puis relancer la même commande
`install-vm.sh`. En cas d'échec de la construction, le script supprime l'ISO
partielle et le tree extrait ; l'ISO Debian source n'a pas besoin d'être
retéléchargée.

## VM serveur absente de l'hôte

`VBoxManage: Could not find a registered machine named 'sae-server'` signifie que
la VM serveur n'a pas encore été créée (ou qu'elle est enregistrée sous un autre
compte VirtualBox). Démarrer `sae-client` ne crée pas `sae-server`. Le script
racine `run_server.sh` ne fait que démarrer une VM déjà enregistrée et lancer
l'API ; il ne réalise pas l'installation Debian.

Depuis le même compte utilisateur qui exécute VirtualBox, créer et installer le
serveur avec :

```bash
SAE_VM_SSH_WAIT=1 ./cahier-des-charges/scripts/install-vm.sh server
```

L'installation automatique peut prendre plusieurs dizaines de minutes. Une
fois le serveur installé, la connexion SSH directe est :

```bash
ssh -p 2222 sae@127.0.0.1
```

Le mot de passe de démonstration est `sae2026`. Pour générer l'alias SSH
`sae-server-vbox` requis par défaut par `run_server.sh`, installer ensuite la
clé et la configuration SSH de l'hôte :

```bash
./cahier-des-charges/scripts/configure-passwordless.sh server
./run_server.sh
```

Le projet ne configure pas d'alias `sae-server-ts-userspace`. Les alias créés
par `configure-passwordless.sh` sont `sae-server-vbox` et `sae-server-ts` ; ce
dernier nécessite Tailscale et MagicDNS. Une erreur Ncat du type
`Proxy connection failed: Connection refused` indique que le proxy référencé
par la configuration SSH de cet alias refuse la connexion. C'est distinct de la
VM VirtualBox absente. Pour voir la route SSH utilisée :

```bash
ssh -G sae-server-ts-userspace | grep -iE '^(hostname|port|proxycommand|proxyjump) '
```

## Démarrage bloqué par VT-x

> Fiche dédiée, plus directe : [`FICHE_VIRTUALBOX_VTX.md`](FICHE_VIRTUALBOX_VTX.md)
> (les deux causes, la réparation en une commande, les pièges, la liste de contrôle).

L'erreur `VT-x is being used by another hypervisor` signifie qu'un autre
hyperviseur utilise déjà la virtualisation matérielle : KVM/QEMU, VMware,
Hyper-V, WSL2 ou une autre VM. Le script conserve la VM et la reprend au
lancement suivant ; il n'est pas nécessaire de la supprimer.

Diagnostic sur l'hôte Linux :

```bash
lsmod | grep -E 'kvm_intel|kvm_amd'
pgrep -af 'qemu-system|vmware-vmx|prl_vm'
```

La présence des modules KVM ne suffit pas à prouver un conflit : il faut arrêter
la machine virtuelle ou le service concurrent qui utilise VT-x. Sans droits
administrateur sur l'hôte, faire intervenir l'administrateur de la machine.
Après libération de VT-x :

```bash
./cahier-des-charges/scripts/install-vm.sh server
```

### Désactiver KVM

KVM n'est pas un « mode » de VirtualBox : c'est un module du noyau qui expose
VT-x aux processus autorisés à ouvrir `/dev/kvm`. « Désactiver KVM » revient donc
à trouver qui l'utilise puis, si nécessaire, à décharger le module. La
désactivation complète n'est justifiée que si les VM SAE doivent tourner sous
VirtualBox ; dans les autres cas, voir l'alternative en fin de section.

1. Identifier ce qui utilise la virtualisation matérielle :

```bash
lsmod | grep -E '^kvm'
sudo fuser -v /dev/kvm 2>/dev/null
pgrep -af 'qemu-system|libvirtd|virt-manager|virtqemud|box'
virsh list --all 2>/dev/null
```

2. Arrêter le consommateur, sans toucher au module :

```bash
sudo systemctl stop libvirtd.socket libvirtd 2>/dev/null
sudo systemctl stop virtqemud.socket virtqemud 2>/dev/null
```

Fermer aussi GNOME Boxes, `virt-manager`, un émulateur Android ou Docker Desktop
s'ils sont ouverts : ils rouvrent `/dev/kvm` au démarrage suivant.

3. Décharger les modules (`modprobe -r` échoue si un processus tient encore
l'interface) :

```bash
sudo modprobe -r kvm_intel kvm     # processeurs Intel
sudo modprobe -r kvm_amd kvm       # processeurs AMD
lsmod | grep -E '^kvm'             # doit ne rien afficher
```

Un message `Module kvm_intel is in use` signifie qu'une VM ou un service tourne
encore : reprendre à l'étape 1.

Deux sorties ne prouvent pas que VT-x est libre, et il ne faut pas s'y arrêter :
un compteur d'usage à `0` (`kvm_intel 417792 0`) et un `fuser` silencieux. Un
module simplement chargé suffit à produire `VERR_VMX_IN_VMX_ROOT_MODE` ; c'est le
déchargement, puis le démarrage réussi, qui tranchent. De même, `virsh list
--all` vide autorise à arrêter `libvirtd` sans rien perdre.

4. Rendre la libération permanente, si VirtualBox doit rester l'hyperviseur de
référence :

```bash
printf 'blacklist kvm_intel\nblacklist kvm_amd\nblacklist kvm\n' |
  sudo tee /etc/modprobe.d/blacklist-kvm.conf
sudo update-initramfs -u
sudo reboot
```

Cette liste noire prive **tous** les hyperviseurs de l'accélération matérielle,
y compris QEMU accéléré et Docker Desktop. Pour revenir en arrière : supprimer le
fichier, puis `sudo update-initramfs -u && sudo reboot`, ou recharger à chaud
avec `sudo modprobe kvm_intel` (ou `kvm_amd`).

Vérification avant de démarrer une VM :

```bash
python3 -m sae_vm status --ssh-check
VBoxManage startvm "sae-client" --type headless
```

`sae_vm status` ne signale plus de module `kvm` chargé, et le démarrage ne
renvoie plus `VERR_VMX_IN_VMX_ROOT_MODE`.

### L'erreur persiste après déchargement

Cas mesuré le 26/12/2026 sur un hôte Linux : `sudo modprobe -r kvm_intel kvm`
réussit, `lsmod | grep -E '^kvm'` ne rend plus rien, et `VBoxManage startvm`
répond encore `VT-x is being used by another hypervisor`. Le module n'était donc
pas la cause, ou pas la seule ; il faut chercher le détenteur réel avant de
toucher à autre chose.

Quatre vérifications, dans cet ordre :

```bash
lsmod | grep -E '^kvm'                 # confirmer que les modules sont bien partis
ls -d /sys/module/kvm* 2>/dev/null     # présent alors que lsmod est vide : KVM est compilé dans le noyau
systemd-detect-virt -v                 # none = hôte physique ; kvm, oracle, vmware, microsoft = machine invitée
cat /sys/hypervisor/type 2>/dev/null   # xen : VT-x appartient à Xen
grep -m1 -oE 'vmx|svm' /proc/cpuinfo   # le processeur expose-t-il VT-x au noyau ?
sudo dmesg | grep -iE 'vmx|kvm|hypervisor' | tail -20
```

Lecture des résultats :

| Constat | Cause | Suite |
| --- | --- | --- |
| `systemd-detect-virt` répond autre chose que `none` | cette machine Linux est elle-même une invitée ; VT-x appartient à l'hyperviseur du dessus | activer l'imbrication (nested VT-x) sur l'hôte physique, ou y installer les VM SAE |
| `/sys/module/kvm_intel` existe, `lsmod` vide | KVM est compilé en dur dans le noyau | utiliser un noyau dont KVM est un module, ou passer au backend QEMU |
| `systemd-detect-virt` = `none`, pas de KVM, `vmx` absent de `cpuinfo` | VT-x n'est pas exposé (désactivé au firmware) | activer Intel VT-x / AMD-V dans le BIOS-UEFI |
| rien de tout cela, et `dmesg` nomme un autre hyperviseur | conflit hors KVM | libérer VT-x côté hyperviseur concerné |
| hôte physique, `vmx` présent, aucun module `kvm` | mode racine VMX résiduel, laissé par VirtualBox lui-même après l'avortement d'une VM | sauvegarder les VM en cours, recharger `vboxdrv` (sans redémarrer) ; à défaut, redémarrer |

Quand VT-x est tenu par l'hyperviseur du dessus, aucun réglage dans cette
machine ne le libérera : c'est la machine physique qui doit accorder
l'imbrication. À défaut, les VM SAE restent utilisables avec le backend QEMU en
émulation logicielle, sans VT-x du tout.

Le dernier cas est mesuré sur l'hôte du 26/12/2026 : `systemd-detect-virt`
répond `none`, `/proc/cpuinfo` expose `vmx`, `/sys/module/kvm*` n'existe pas et
`lsmod` ne montre aucun module `kvm` — et `VBoxManage startvm` répond encore
`VERR_VMX_IN_VMX_ROOT_MODE`. Seul un hyperviseur met un processeur en mode
racine ; KVM étant hors de cause, il reste VirtualBox, dont la VM `sae-client`
s'est arrêtée en « Avortée ». Le journal de la VM nomme l'état observé :

```bash
VBoxManage list runningvms
tail -40 ~/.config/VirtualBox/VBoxSVC.log

# Le journal qui tranche est celui de la VM, à côté de son .vbox : les VM créées
# par ce dépôt vivent sous cahier-des-charges/scripts/vms/<nom>/, pas sous
# ~/VirtualBox VMs. CfgFile donne le chemin réel, quel que soit l'emplacement.
CFG=$(VBoxManage showvminfo "sae-client" --machinereadable |
        sed -n 's/^CfgFile="\(.*\)"$/\1/p')
grep -nE 'HM:|VMX|VT-x|NEM' "$(dirname "$CFG")/Logs/VBox.log" | tail -20
```

`VBoxSVC.log` est le journal du service : il montre les changements d'état
(`Starting`, `PoweredOff`, `Aborted`) et les erreurs COM, mais pas le verdict sur
VT-x. Ce verdict est dans `VBox.log`, sur les lignes `HM:` et `VMXON`.

### Décoder le refus dans `VBox.log`

Relevé du 26/12/2026, VirtualBox 7.1.18 :

```
HM: HMR3Init: VT-x w/ nested paging and unrestricted guest execution hw support
HM: Host MSR_IA32_FEATURE_CONTROL = 0x5
HM: Failed to initialize VT-x: VERR_VMX_IN_VMX_ROOT_MODE
VMSetError: VMMR3/HM.cpp(1187) int hmR3InitFinalizeR0(PVM); rc=VERR_VMX_IN_VMX_ROOT_MODE
```

La deuxième ligne décide de la suite. `IA32_FEATURE_CONTROL` (MSR `0x3a`) se lit
ainsi : bit 0 = verrou, bit 1 = VMXON autorisé en SMX, bit 2 = VMXON autorisé
**hors** SMX. `0x5` vaut verrou + hors-SMX autorisé : VT-x **est** activé côté
firmware, et « activez VT-x dans le BIOS » est une fausse piste. `0x1` (verrou
sans autorisation hors SMX) désigne au contraire un réglage BIOS/UEFI.

La première ligne montre que VirtualBox voit VT-x et ses extensions. L'échec est
donc dans le `VMXON` lui-même, qui ne peut refuser que si le processeur est déjà
en mode racine. Reste à savoir si VT-x est réellement occupé à cet instant — le
chargement de `kvm_intel` répond, sans toucher à VirtualBox :

```bash
sudo modprobe kvm_intel && echo "VMXON accepté : VT-x libre" || echo "VMXON refusé"
sudo dmesg | tail -3
sudo modprobe -r kvm_intel kvm
```

Si `kvm_intel` se charge, VT-x est libre et le détenteur est VirtualBox lui-même
(état racine laissé par une VM avortée) : recharger `vboxdrv`. S'il échoue,
`dmesg` nomme le processeur concerné, et la panne est en dessous de VirtualBox.

### VT-x libre, et VirtualBox refuse quand même

Mesuré le 26/12/2026 : `sudo modprobe kvm_intel` réussit (`SONDE : VT-x accepte
un VMXON`), donc le noyau a pu exécuter un `VMXON` sur chaque cœur — aucun
processeur n'est en mode racine, et VT-x fonctionne. `VBoxManage startvm`
répond pourtant `VERR_VMX_IN_VMX_ROOT_MODE`. Le message n'est donc pas un
verdict : c'est une étiquette posée par VirtualBox sur un échec d'initialisation
VT-x dont la cause peut être ailleurs.

Le test qui sépare « cette machine » de « cette VM » tient en trois commandes :
une VM nue, sans réseau, sans EFI, un seul vCPU.

```bash
VBoxManage createvm --name "sonde-vtx" --ostype Other_64 --register
VBoxManage modifyvm "sonde-vtx" --memory 512 --cpus 1 --nic1 none \
  --firmware bios --audio-driver none --usb off
VBoxManage startvm "sonde-vtx" --type headless ; echo "rc=$?"
VBoxManage unregistervm "sonde-vtx" --delete      # après le test
```

| Résultat | Conclusion | Suite |
| --- | --- | --- |
| `rc=0` (VM sans disque, elle reste sur « no bootable medium ») | VT-x fonctionne pour une VM vierge | comparer la configuration de `sae-client` : `showvminfo --machinereadable` |
| même erreur | la panne est au niveau de la machine | vérifier d'abord que KVM n'est pas revenu (ci-dessous), puis `uname -r`, `mokutil --sb-state`, `/sys/kernel/security/lockdown` |

Le cas « même erreur » a une explication fréquente : le noyau **recharge
`kvm_intel` à la demande**, dès qu'un processus ouvre `/dev/kvm`. `libvirtd`
le fait à chaque démarrage pour sonder les capacités de l'hôte — y compris
lorsqu'il est relancé par activation socket — et certains outils graphiques
aussi. Un `lsmod` vide ne vaut donc que pour l'instant où il est lu ; si le
démarrage de la VM suit quelques minutes plus tard, KVM a pu revenir entre les
deux. La vérification doit être **adjacente** au démarrage :

```bash
lsmod | grep '^kvm' && echo "kvm présent" || echo "kvm absent"
VBoxManage startvm "sonde-vtx" --type headless ; echo "rc=$?"
```

Pour sortir de cette course :

```bash
sudo systemctl mask --now libvirtd.socket libvirtd-ro.socket \
  libvirtd-admin.socket libvirtd.service
sudo pkill -x libvirtd
lsmod | grep '^kvm'                 # sinon : sudo modprobe -r kvm_intel kvm
```

Et pour nommer celui qui recharge, plutôt que le supposer :

```bash
journalctl -b -k | grep -i kvm | tail -20
pgrep -af 'libvirtd|qemu|virt-manager'
systemctl list-units --state=running | grep -i virt
```

### Ce que c'était vraiment : le mode racine survit au rechargement de `vboxdrv`

Mesures successives sur cet hôte, toutes reproductibles :

| Mesure | Résultat |
| --- | --- |
| `lsmod | grep '^kvm'` juste avant un `startvm` | vide |
| `sudo modprobe kvm_intel` | réussit (le noyau exécute donc `VMXON` sur chaque cœur) |
| `IA32_FEATURE_CONTROL`, lu dans `VBox.log` | `0x5` : verrouillé, VMXON hors SMX autorisé |
| VM nue (`Other_64`, 512 Mio, 1 vCPU, BIOS, sans réseau) | même `VERR_VMX_IN_VMX_ROOT_MODE` |

Conclusion de ces mesures : ni KVM, ni le BIOS, ni la configuration des VM —
auxquels s'ajoute un fait décisif, le noyau obtient VT-x sans difficulté. Le
message de VirtualBox est donc faux sur ce point précis quand KVM n'est pas
chargé.

La cause réelle a été trouvée le 26/12/2026 par comparaison directe sur le même
hôte, sans autre changement :

| Essai | État | Résultat |
| --- | --- | --- |
| `sudo python3 -m sae_vm repair` (rechargement de `vboxdrv` seul) | kvm absent, modules vérifiés déchargés | `VERR_VMX_IN_VMX_ROOT_MODE` |
| idem, puis `sudo modprobe kvm_intel` suivi de `sudo modprobe -r kvm_intel kvm` | kvm chargé puis retiré | `VM "sae-client" has been successfully started`, `rc=0` |

Le mode racine VMX persiste donc **au travers** du rechargement de `vboxdrv` :
celui-ci ne fait de `VMXOFF` que s'il croit être en mode racine, et son état
interne dit le contraire. Charger `kvm` exécute `VMXON` sur chaque cœur,
le décharger exécute `VMXOFF` — c'est cette paire qui rend VT-x à VirtualBox.
Le geste est encodé dans `sae_vm repair --cycle-kvm`.

La première chose à essayer n'est pas une version, c'est le module de support.
`vboxdrv` garde un état « VT-x activé » propre à son chargement : une VM qui
s'arrête en « Avortée » sans repasser par la désactivation laisse cet état à
`activé`, et toute VM suivante reçoit alors `VERR_VMX_IN_VMX_ROOT_MODE` — le nom
exact que renvoie ce module quand il croit VT-x déjà pris. Cela explique tout :
le noyau obtient VT-x (son propre chemin est indépendant), et VirtualBox refuse
(son état interne dit « déjà activé »). Recharger `vboxdrv` remet ce compteur à
zéro ; il faut pour cela arrêter le processus qui garde `/dev/vboxdrv` ouvert,
sinon `modprobe -r` échoue et rien ne change.

**Confirmé le 26/12/2026** : après le rechargement de `vboxdrv` et la reprise des
trois modules, `VBoxManage startvm "sae-client"` a démarré la VM existante
(fenêtre « sae-client [En fonction] »), sans recréation, disque et ISO d'origine.
Aucun autre réglage n'a été modifié entre l'échec et le succès.

```bash
pkill -f 'VBoxSVC|VBoxHeadless|VirtualBox' ; sleep 1
sudo fuser -v /dev/vboxdrv 2>/dev/null            # doit être vide
VBoxManage list runningvms                        # doit être vide
sudo modprobe -r vboxnetadp vboxnetflt vboxpci vboxdrv   # -r : accepte plusieurs noms
lsmod | grep -E '^vbox' || echo "modules vbox déchargés"
sudo modprobe -a vboxdrv vboxnetflt vboxnetadp   # -a : trois modules
```

Le déchargement supprime `vboxnet0` : le recréer (voir plus haut) avant de
démarrer une VM.

### Un seul geste, puisque la séquence est piégeuse

La séquence ci-dessus a quatre pièges : `-a` obligatoire au chargement, ordre de
déchargement, réseau host-only à recréer, et aucune VM ne doit tourner. Elle est
encodée une fois pour toutes dans `sae_vm/repair.py` :

```bash
cd ~/S303
python3 -m sae_vm repair --dry-run     # montre les étapes, ne touche à rien
sudo python3 -m sae_vm repair          # recharge vboxdrv et recrée vboxnet0
VBoxManage startvm "sae-client" --type gui
```

La même commande traite l'autre cause quand elle est présente — un module `kvm`
chargé (`lsmod | grep -E '^kvm'` non vide) :

```bash
sudo python3 -m sae_vm repair --unload-kvm      # décharge kvm_intel/kvm, puis vboxdrv
sudo python3 -m sae_vm repair --blacklist-kvm   # écrit la liste noire (au redémarrage)
```

`--unload-kvm` échoue en nommant `kvm` s'il reste utilisé : la sortie indique alors
`fuser -v /dev/kvm` et le masquage de `libvirtd`, qui le recharge à chaque démarrage.

Une troisième voie a débloqué cet hôte : charger puis décharger `kvm`, ce qui
exécute `VMXON` puis `VMXOFF` sur **chaque cœur**. Recharger `vboxdrv` ne fait pas
de `VMXOFF` s'il croit ne pas être en mode racine ; le cycle kvm, lui, passe par
les deux instructions. Si le `VMXON` est refusé alors qu'aucun module n'est
chargé, le mode racine est tenu en dessous de Linux et seul un redémarrage le rend.

```bash
sudo python3 -m sae_vm repair --cycle-kvm
```

Ce geste peut être rendu automatique : `sae-vm start` tente le démarrage, et ne
répare que si VirtualBox répond exactement `VERR_VMX_IN_VMX_ROOT_MODE`.

```bash
sudo python3 -m sae_vm start "sae-client" --type gui
```

Un seul nouvel essai est fait. Un second refus est rendu tel quel, avec le message
de VirtualBox : une boucle de réparation masquerait une panne d'une autre nature.

La commande refuse de s'exécuter si une VM tourne (le déchargement l'arrêterait),
arrête `VBoxSVC` et `VBoxHeadless` qui gardent `/dev/vboxdrv`, **vérifie que les
modules sont réellement partis** avant de les recharger, contrôle qu'ils sont
revenus, et recrée `vboxnet0` en `192.168.56.1/24` puis le monte.

Cette vérification n'est pas décorative : mesuré le 26/12/2026, `modprobe -r` a
échoué sans bruit sur un module retenu, et la réparation annonçait « modules
déchargés » alors que l'état périmé survivait — le VMXON échouait ensuite comme
avant, sans indice sur la cause réelle. Elle ne touche **pas** aux modules `kvm` : savoir
si KVM était chargé reste ainsi lisible après coup.

### Empêcher le retour : deux verrous, pas un

Les deux causes produisent le même message, donc les deux se préviennent :

```bash
# 1. KVM ne se charge plus à la demande (ouverture de /dev/kvm)
printf 'blacklist kvm_intel\nblacklist kvm_amd\nblacklist kvm\n' |
  sudo tee /etc/modprobe.d/blacklist-kvm.conf
sudo update-initramfs -u

# 2. rien ne peut ouvrir /dev/kvm : libvirt est neutralisé, y compris par socket
sudo systemctl mask --now libvirtd.socket libvirtd-ro.socket \
  libvirtd-admin.socket libvirtd.service
```

Un redémarrage est nécessaire pour la première, pas pour la seconde. Si une VM
doit un jour tourner sous KVM/QEMU, supprimer le fichier et
`sudo update-initramfs -u` rend la main.

Le second verrou ne protège pas de l'avortement d'une VM VirtualBox : c'est le
prix de ce backend, et `sudo python3 -m sae_vm repair` le paie en trois secondes.

Sans `-a`, `modprobe` ne charge **qu'un** module : les arguments suivants sont
transmis comme *paramètres* du premier. `sudo modprobe vboxdrv vboxnetflt
vboxnetadp` ne charge donc que `vboxdrv`, sans erreur visible — et `VBoxManage`
répond ensuite `Failed to create the VirtualBox object!`, faute de
`vboxnetflt`/`vboxnetadp`. En déchargement, plusieurs noms sont acceptés sans
`-a` ; en chargement, il faut `-a` ou une commande par module. Si le rechargement ne suffit pas, alors seulement : lignes `HM:`
du journal de la VM nue, état de lockdown (`mokutil --sb-state`,
`/sys/kernel/security/lockdown`), origine du paquet VirtualBox (Oracle ou
distribution) et changement de version. Aucun réglage KVM, réseau ou BIOS n'y
changera quoi que ce soit.

Contournement immédiat, puisque KVM fonctionne : QEMU avec accélération
matérielle. Le backend du dépôt accepte `QEMU_ACCEL=kvm` et n'utilise alors pas
l'émulation logicielle.

```bash
cd ~/S303
./cahier-des-charges/scripts/build-qemu.sh            # si QEMU n'est pas déjà construit
sudo modprobe kvm_intel                               # KVM est le moteur, ici
QEMU_ACCEL=kvm python3 -m sae_vm install --backend qemu
```

Avec ce backend, le serveur garde `192.168.56.10`, le client reçoit
`192.168.56.11` (et non `.20`), et SSH écoute sur `3222` (serveur) et `3232`
(client).

Dans le premier cas, les champs à comparer entre les deux VM sont
`HWVirtExProperty`, `paravirtprovider`, `nested-hw-virt`, `cpus`, `firmware` et
`tpmType` :

```bash
VBoxManage showvminfo "sae-client" --machinereadable |
  grep -iE 'hwvirtex|paravirt|nested|cpu|firmware|tpm'
```

S'il n'y a plus rien à perdre, recharger le module de VirtualBox remet le
compteur à zéro sans redémarrer la machine. **Cela arrête les VM en cours** :
sauvegarder leur état d'abord (`VBoxManage controlvm sae-server savestate`).

```bash
sudo modprobe -r vboxnetadp vboxnetflt vboxdrv
sudo modprobe -a vboxdrv vboxnetflt vboxnetadp   # -a : trois modules
VBoxManage list hostonlyifs          # vboxnet0 doit être là, en 192.168.56.1
```

Décharger `vboxnetadp` **supprime les réseaux host-only**, et ils ne sont pas
recréés tout seuls : le démarrage échoue ensuite sur « les interfaces réseau
physiques suivantes n'ont pu être trouvées : vboxnet0 (adapter 2) ». Les valeurs
du dépôt sont `vboxnet0` en `192.168.56.1/24` (`sae_vm/config.py`) :

```bash
VBoxManage hostonlyif create
VBoxManage hostonlyif ipconfig vboxnet0 --ip 192.168.56.1 --netmask 255.255.255.0
VBoxManage list hostonlyifs
VBoxManage startvm "sae-client" --type gui
```

`sae-vm status` signale ce cas sans rien modifier : il compare les réseaux
référencés par chaque VM (`hostonlyadapterN`) à ceux que l'hôte possède, et
nomme le module absent.

Si `hostonlyif create` répond `/dev/vboxnetctl: No such file or directory`, ce
n'est pas un problème de droits : le module `vboxnetadp` n'est pas chargé. Le
décharger pour « repartir propre » supprime `vboxnet0`, et le rechargement ne
recrée pas le réseau :

```bash
sudo modprobe vboxnetadp
VBoxManage hostonlyif create
VBoxManage hostonlyif ipconfig vboxnet0 --ip 192.168.56.1 --netmask 255.255.255.0
sudo ip link set vboxnet0 up        # sinon Status: Down
```

Alternative sans rien désactiver : lancer les VM SAE avec le backend QEMU du
dépôt, qui n'entre pas en conflit avec un KVM déjà utilisé par VirtualBox (ou
l'inverse). En émulation logicielle (`QEMU_ACCEL=tcg`, valeur par défaut),
l'installation est nettement plus lente ; si KVM est libre pour QEMU,
`QEMU_ACCEL=kvm` l'accélère sans toucher à VirtualBox :

```bash
python3 -m sae_vm install --backend qemu
```

## Attendre la fin de l'installation

Le démarrage de la VM ne signifie pas que l'installation est terminée. Pendant
le preseed, `ssh -p 2222 sae@127.0.0.1` peut répondre
`kex_exchange_identification: read: Connection reset by peer` ou refuser la
connexion : le serveur SSH n'est pas encore disponible. C'est normal au début.

Pour attendre automatiquement SSH (jusqu'à 45 minutes par défaut) :

```bash
SAE_VM_SSH_WAIT=1 ./cahier-des-charges/scripts/install-vm.sh server
```

La VM reste allumée et l'outil attend sans la recréer. Pour modifier le délai :

```bash
SAE_VM_SSH_WAIT=1 SAE_VM_SSH_TIMEOUT=3600 \
  ./cahier-des-charges/scripts/install-vm.sh server
```

Si le délai expire, contrôler la console de la VM dans VirtualBox. Le journal
d'installation se trouve dans `/var/log/installer/syslog` sur la console.

## SSH et Tailscale

SSH est déjà installé et configuré par le preseed. Une fois la VM démarrée et
l'installation terminée :

```bash
ssh -p 2222 sae@127.0.0.1
```

Le mot de passe de démonstration est `sae2026`. Pour supprimer les demandes de
mot de passe SSH, utiliser depuis l'hôte
[`../scripts/configure-passwordless.sh`](../scripts/configure-passwordless.sh) :
la clé n'est installée qu'une fois, puis `ssh sae-server-vbox` fonctionne sans
mot de passe.

Tailscale n'est pas installé automatiquement car son authentification dépend du
Tailnet. Le script [`../scripts/setup-tailscale.sh`](../scripts/setup-tailscale.sh)
utilise une auth key et les tags `tag:sae-server` / `tag:sae-client` pour éviter
l'invitation navigateur. Depuis la VM :

```bash
curl -fsSL https://tailscale.com/install.sh | sh
sudo tailscale up --hostname=sae-server
tailscale status
tailscale ip -4
```

Suivre l'URL d'authentification affichée. Pour la VM cliente, utiliser
`--hostname=sae-client`. Le pare-feu du serveur autorise déjà les flux Tailscale
nécessaires ; les détails et les ACL sont dans
[`../../projet/TAILSCALE.md`](../../projet/TAILSCALE.md).

## Contrôles après installation

```bash
ssh -p 2222 sae@127.0.0.1

sudo systemctl status apache2 mariadb sae-init-db named postfix dovecot ufw fail2ban
sudo journalctl -u sae-init-db -b
sudo tail -n 100 /var/log/sae-server-setup.log
sudo ufw status verbose
```

En cas d'échec, le journal du setup se trouve dans
`/var/log/sae-server-setup.log`. Le marqueur de fin n'est créé qu'après une
configuration complète.

## Limites de validation

Les fichiers sont validés syntaxiquement dans le dépôt (`bash -n`, contrôle
debconf et simulation de construction de l'ISO). Une installation réelle sous
VirtualBox, le démarrage des services et les tests HTTP/SMTP/IMAP doivent être
réalisés sur la machine cible.
