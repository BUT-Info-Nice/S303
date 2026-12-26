# Fiche — VirtualBox refuse de démarrer une VM (`VERR_VMX_IN_VMX_ROOT_MODE`)

Cette fiche condense ce qui a été mesuré et corrigé le 26/12/2026 sur l'hôte
Linux du projet. Elle vise le cas où `sae-client` ou `sae-server` reste
« Avortée », ou affiche au démarrage :

```
VT-x is being used by another hypervisor (VERR_VMX_IN_VMX_ROOT_MODE)
VirtualBox can't operate in VMX root mode.
```

Le message est **trompeur** : il accuse KVM même quand KVM n'est pas chargé.
Deux pannes différentes le produisent, et elles ne se réparent pas pareil.

## 1. Le geste qui règle les deux cas (30 secondes)

Sur l'**hôte** — la machine qui affiche les fenêtres VirtualBox, pas `sae-server` :

```bash
sudo python3 -m sae_vm start "sae-client" --type gui
```

La commande tente le démarrage ; si VirtualBox répond exactement
`VERR_VMX_IN_VMX_ROOT_MODE`, elle décharge KVM, force un `VMXOFF` sur chaque
cœur, recharge les modules VirtualBox, vérifie qu'ils sont bien partis puis
revenus, recrée `vboxnet0`, et retente **une** fois. Un second refus est affiché
tel quel, sans boucle.

Sans le dépôt sous la main, l'équivalent manuel :

```bash
VBoxManage list runningvms                    # doit être vide
pkill -f 'VBoxSVC|VBoxHeadless' ; sleep 1

sudo modprobe kvm_intel                       # VMXON sur chaque cœur
sudo modprobe -r kvm_intel kvm                # VMXOFF sur chaque cœur

sudo modprobe -a vboxdrv vboxnetflt vboxnetadp    # -a obligatoire
VBoxManage hostonlyif create                      # « already exists » = continuer
VBoxManage hostonlyif ipconfig vboxnet0 --ip 192.168.56.1 --netmask 255.255.255.0
sudo ip link set vboxnet0 up

VBoxManage startvm "sae-client" --type gui ; echo "rc=$?"
```

## 2. Les deux causes, et comment les distinguer

| Cause | Signature | Réparation |
| --- | --- | --- |
| Un module `kvm` est chargé | `lsmod \| grep -E '^kvm'` non vide | décharger `kvm_intel`/`kvm_amd` puis `kvm`, et empêcher le retour (§ 3) |
| Mode racine VMX résiduel après un avortement ou un échec | `lsmod` vide, et l'échec persiste | cycle kvm (`modprobe kvm_intel` puis `-r`), puis modules VirtualBox neufs |

Une seule commande pour savoir où l'on est, **juste avant** de démarrer :

```bash
lsmod | grep -E '^kvm' && echo "→ cause KVM" || echo "→ cause mode racine"
```

Un compteur d'usage à `0` (`kvm_intel 417792 0`) ne disculpe pas KVM : le module
chargé suffit à empêcher `VMXON`.

## 3. Rendre le problème rare, puis invisible

Une fois, pour éteindre la première cause :

```bash
printf 'blacklist kvm_intel\nblacklist kvm_amd\nblacklist kvm\n' |
  sudo tee /etc/modprobe.d/blacklist-kvm.conf
sudo update-initramfs -u                      # effectif au redémarrage

sudo systemctl mask --now libvirtd.socket libvirtd-ro.socket \
  libvirtd-admin.socket libvirtd.service      # effectif immédiatement
```

`libvirtd` ouvre `/dev/kvm` à chaque démarrage, et le noyau recharge `kvm_intel`
à cette occasion — c'est ce qui faisait revenir la panne sans intervention.
La liste noire ne bloque que le chargement **automatique** : `modprobe kvm_intel`
manuel reste possible, donc la réparation du § 1 fonctionne toujours.

Puis, pour ne plus taper la séquence :

```bash
mkdir -p ~/.local/bin
cat > ~/.local/bin/sae-client <<'EOF'
#!/usr/bin/env bash
exec sudo env PYTHONPATH="$HOME/S303" python3 -m sae_vm start sae-client --type gui
EOF
chmod +x ~/.local/bin/sae-client
```

## 4. Les pièges qui ont coûté le plus de temps

| Piège | Conséquence | À retenir |
| --- | --- | --- |
| `modprobe a b c` sans `-a` | seul `a` est chargé, les autres deviennent des *paramètres* ; ensuite `Failed to create the VirtualBox object!` | `sudo modprobe -a vboxdrv vboxnetflt vboxnetadp` |
| Décharger `vboxnetadp` | les réseaux host-only disparaissent, et ne sont pas recréés : « interfaces réseau physiques introuvables : vboxnet0 » | `hostonlyif create` + `ipconfig` + `ip link set up` |
| `VBoxSVC` ou `VBoxHeadless` vivant | `modprobe -r vboxdrv` échoue sans bruit, le « rechargement » ne recharge rien | `pkill -f 'VBoxSVC|VBoxHeadless'` **avant**, puis vérifier `lsmod \| grep '^vbox'` |
| Recharger `vboxdrv` seul | ne suffit pas : il ne fait `VMXOFF` que s'il croit être en mode racine | passer par le cycle kvm |
| Relancer `startvm` en rafale | chaque échec peut ré-armer l'état qu'on vient de nettoyer | un essai, puis une mesure (`lsmod`) |
| Commandes lancées dans `sae-server` | `VBoxManage introuvable` : la VM est invitée, pas hôte | tout se fait sur l'hôte |
| `sae-vm` installé par `pip` | version ancienne : `invalid choice: 'repair'` | `python3 -m sae_vm …` depuis le dépôt |
| Archive ou branche ancienne | la sous-commande n'existe pas encore | `git fetch` puis réextraire (`git archive FETCH_HEAD`) |
| Lancer `repair` dans `sae-server` | `VBoxManage` absent : l'invitée ne peut pas héberger les VM | tout se fait sur l'hôte |
| `hostonlyif create` | peut rendre `vboxnet2` si `vboxnet0` existe déjà | vérifier avec `VBoxManage list hostonlyifs`, supprimer l'inutile |
| Verrou de VM | `startvm` refuse si la VM tourne déjà | `VBoxManage list runningvms` d'abord |
| `sudo VBoxManage …` | `Could not find a registered machine named 'sae-client'` : root lit **son** registre, pas celui de l'utilisateur graphique | lancer `VBoxManage` sans `sudo` ; `sae-vm start` fait les appels sous `SUDO_USER` |

## 5. Pourquoi recharger `vboxdrv` ne suffit pas

Le mode racine VMX se libère par l'instruction `VMXOFF`, exécutée sur chaque
cœur. Le module `vboxdrv` ne la fait que s'il croit être en mode racine ; après un
avortement, son état interne dit le contraire, donc son rechargement ne change
rien. Charger `kvm` exécute `VMXON` sur chaque cœur, le décharger exécute
`VMXOFF` : c'est cette paire qui rend VT-x à VirtualBox.

Comparaison faite sur l'hôte, sans autre changement :

| Essai | Résultat |
| --- | --- |
| `repair` seul (rechargement `vboxdrv`, kvm absent) | `VERR_VMX_IN_VMX_ROOT_MODE` |
| `repair` puis cycle kvm | `VM "sae-client" has been successfully started`, `rc=0` |

## 6. Quand ça résiste : diagnostic

```bash
lsmod | grep -E '^(kvm|vbox)'          # qui est chargé, et avec quels compteurs
sudo dmesg | grep -i -E 'vbox|vmx' | tail -20

CFG=$(VBoxManage showvminfo "sae-client" --machinereadable |
        sed -n 's/^CfgFile="\(.*\)"$/\1/p')
grep -n 'HM:' "$(dirname "$CFG")/Logs/VBox.log" | head -30
```

Lecture des lignes utiles de `VBox.log` :

| Ligne | Sens |
| --- | --- |
| `HM: Host MSR_IA32_FEATURE_CONTROL = 0x5` | verrouillé, `VMXON` hors SMX autorisé : le BIOS **n'est pas** en cause |
| `… = 0x1` | verrouillé sans autorisation hors SMX : réglage BIOS/UEFI à corriger |
| `HM: Failed to initialize VT-x: VERR_VMX_IN_VMX_ROOT_MODE` | l'init VT-x est refusée : voir § 2 |

Deux vérifications qui séparent la machine de la configuration :

```bash
# 1. VT-x est-il libre à cet instant ? (charger kvm exécute VMXON)
sudo modprobe kvm_intel && echo "VT-x libre" || echo "VT-x tenu"
sudo modprobe -r kvm_intel kvm

# 2. une VM nue échoue-t-elle aussi ? (512 Mio, 1 vCPU, BIOS, sans réseau)
VBoxManage createvm --name "sonde-vtx" --ostype Other_64 --register
VBoxManage modifyvm "sonde-vtx" --memory 512 --cpus 1 --nic1 none \
  --firmware bios --audio-driver none --usb off
VBoxManage startvm "sonde-vtx" --type headless ; echo "rc=$?"
VBoxManage unregistervm "sonde-vtx" --delete
```

Si la VM nue démarre, la configuration des VM SAE est en cause ; si elle échoue
aussi, c'est la machine.

## 7. Derniers recours

1. `sudo /sbin/vboxconfig` — reconstruit les modules contre le noyau courant ;
   lire son message, il nomme les en-têtes manquants.
2. Redémarrer avec la liste noire en place : base propre, `lsmod | grep '^kvm'`
   doit être vide sans rien faire.
3. Changer la version de VirtualBox (paquet Oracle plutôt que distribution, ou
   l'inverse) — les noyaux 6.12 et suivants évoluent vite.
4. Utiliser le backend QEMU du dépôt, qui n'a pas ce défaut : il utilise KVM
   comme moteur, et KVM fonctionne sur cette machine.

```bash
QEMU_ACCEL=kvm python3 -m sae_vm install --backend qemu
```

Client `192.168.56.11`, serveur `192.168.56.10`, SSH `3232` et `3222`.

## 8. Liste de contrôle

- [ ] Je suis sur l'**hôte** (`VBoxManage --version` répond).
- [ ] `VBoxManage list runningvms` est vide avant toute réparation.
- [ ] `lsmod | grep -E '^kvm'` m'a dit laquelle des deux causes j'ai.
- [ ] J'ai lancé `sudo python3 -m sae_vm start "sae-client" --type gui`.
- [ ] `lsmod | grep -E '^vbox'` montre les trois modules après réparation.
- [ ] `VBoxManage list hostonlyifs` montre `vboxnet0` en `192.168.56.1`.
- [ ] Liste noire écrite et `libvirtd` masqué, pour ne pas recommencer.
