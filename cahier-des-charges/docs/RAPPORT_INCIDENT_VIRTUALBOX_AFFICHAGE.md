# Rapport d’incident — écran noir de la VM Debian sous VirtualBox

**Type :** incident poste de travail virtuel / affichage graphique  
**Sévérité :** élevée pour l’usage interactif, faible pour les services accessibles par SSH  
**Statut :** résolu selon la confirmation de l’utilisateur  
**Périmètre principal :** VM `sae-client`, Debian, VirtualBox, Guest Additions, Xorg et LightDM  
**Périmètres connexes observés :** presse-papiers / glisser-déposer et réseau privé des VM

---

## 1. Résumé exécutif

Après l’installation des Additions invité VirtualBox, la fenêtre de `sae-client` est restée noire alors que la machine continuait à démarrer et restait accessible par SSH. LightDM et Xorg apparaissaient dans les journaux, mais aucun écran de connexion n’était visible.

Les éléments de diagnostic déterminants ont été :

- le système invité signalait les Additions invité VirtualBox **7.1.18** chargées ;
- Xorg ne trouvait pas son module vidéo `vboxvideo` et tentait un repli sur `modesetting` ;
- la VM utilisait le contrôleur graphique VirtualBox historique **`vboxvga`**, avec l’accélération 3D désactivée ;
- les tentatives de redémarrage de LightDM ont expiré et laissé un processus Xorg résiduel ;
- la configuration a finalement été corrigée en utilisant **`vmsvga`** et en gardant l’accélération 3D désactivée.

Après ce changement, l’utilisateur a confirmé que la VM fonctionnait complètement. La mesure efficace a donc été la correction du contrôleur graphique VirtualBox, pas la multiplication des redémarrages de LightDM.

> **Cause racine retenue :** incompatibilité du chemin d’affichage invité avec la configuration vidéo `vboxvga` dans l’état où se trouvaient Xorg et les Additions invité. Le journal prouve l’absence du module Xorg `vboxvideo` et le repli vers `modesetting`; la résolution après passage à `vmsvga` confirme que le contrôleur était le facteur déterminant. Les éléments disponibles ne permettent pas d’attribuer l’incident à un défaut unique du paquet Guest Additions.

---

## 2. Impact

- Écran VirtualBox noir, donc impossibilité d’utiliser le bureau Debian de manière interactive.
- Connexion SSH toujours disponible : la VM et le système de base étaient actifs ; l’incident concernait principalement la chaîne graphique.
- Les opérations de dépannage ont créé de la confusion entre les commandes de l’hôte et celles du système invité.
- En parallèle, le client ne disposait pas d’une résolution DNS interne pour `webclient.fr`, et l’adresse `datamining.fr` résolvait vers une adresse publique. Ces sujets réseau/DNS sont distincts de la panne vidéo.

Aucune perte de données n’a été signalée. Aucun arrêt forcé n’a été nécessaire pour la correction finale.

---

## 3. Contexte et configuration observée

| Élément | Valeur observée |
|---|---|
| VM affichée dans VirtualBox | `sae-client` |
| Nom d’hôte Linux de l’invité | `vbox` |
| Système invité | Debian, noyau `6.1.0-59-amd64` |
| Version Guest Additions rapportée par l’invité | `7.1.18` |
| Gestionnaire graphique | LightDM |
| Serveur graphique | Xorg |
| Contrôleur vidéo avant correction | `vboxvga` |
| Accélération 3D avant correction | `off` |
| Interface NAT observée dans l’invité | `enp0s3`, `10.0.2.15/24` |
| Résolution DNS observée pour `datamining.fr` | `85.236.155.233` (adresse publique) |
| Résolution DNS observée pour `webclient.fr` | aucune réponse via le résolveur configuré à ce moment-là |

Le port SSH hôte `2222` aboutissait à l’invité identifié comme `vbox`. Dans VirtualBox, la liste contenait `sae-client` et une VM affichée comme `<inaccessible>`, mais aucune entrée nommée `sae-server`. Il fallait donc confirmer l’identité des VM et ne pas présumer que le nom de l’invité Linux correspondait au nom enregistré dans VirtualBox.

---

## 4. Chronologie de l’incident

### 4.1. Symptômes initiaux

- La fenêtre de la VM affichait un écran noir.
- La VM répondait aux connexions SSH par clé publique.
- Un essai de glisser-déposer échouait avec `VBOX_E_DND_ERROR` et indiquait que les Additions invité étaient absentes ou non actives.

### 4.2. Tentative d’installation depuis APT

Les paquets `virtualbox-guest-utils` et `virtualbox-guest-x11` n’étaient pas trouvés par APT. Les dépôts Debian initiaux de la VM ne comportaient pas `contrib`. L’ajout de `contrib` et un nouvel `apt update` n’ont pas rendu ces noms de paquets disponibles dans l’environnement observé.

Un `sudo reboot` placé sur une ligne séparée après une commande d’installation en échec a néanmoins été exécuté. **À retenir :** grouper les étapes dépendantes avec `&&`, ou vérifier explicitement le code de retour avant de redémarrer.

### 4.3. Installation depuis l’image ISO

L’image Guest Additions a été insérée via VirtualBox. Elle apparaissait dans l’invité comme le lecteur `sr0`, étiquette `VBox_GAs_7.1.18`. Les dépendances de compilation, dont les en-têtes du noyau, ont ensuite été installées et l’installateur de l’image a été exécuté.

Le journal VirtualBox a ensuite confirmé :

- Guest Additions `7.1.18` détectées par l’hôte ;
- module noyau `vboxguest` chargé ;
- service invité `VBoxService 7.1.18` démarré.

La présence de `VBoxService` ne garantissait toutefois pas que le pilote vidéo Xorg soit installé ni que le bureau soit fonctionnel.

### 4.4. Analyse LightDM et Xorg

LightDM était parfois indiqué comme `active (running)`, mais son processus principal sortait avec `status=1/FAILURE`. Xorg restait parfois présent comme processus orphelin. Un redémarrage de LightDM a abouti à un timeout, suivi de l’état `failed`.

L’installation de `accountsservice`, du greeter GTK et la déclaration explicite de `greeter-session=lightdm-gtk-greeter` ont permis de vérifier la configuration du greeter, mais n’ont pas supprimé l’écran noir.

L’analyse de `/var/log/Xorg.0.log` a révélé les lignes importantes :

```text
(--) PCI: ... 80ee:beef ...
(==) Matched vboxvideo as autoconfigured driver 0
(WW) Warning, couldn't open module vboxvideo
(EE) Failed to load module "vboxvideo" (module does not exist, 0)
(II) LoadModule: "modesetting"
(II) modeset(0): using drv /dev/dri/card0
```

La sortie ne montrait pas encore une initialisation complète du bureau. La configuration VirtualBox consultée ensuite a confirmé :

```text
graphicscontroller="vboxvga"
accelerate3d="off"
```

### 4.5. Correction

La VM a été arrêtée proprement, son contrôleur vidéo a été remplacé par `vmsvga`, l’accélération 3D est restée désactivée, puis la VM a été relancée. L’utilisateur a confirmé que le fonctionnement était revenu.

---

## 5. Cause racine et facteurs contributifs

### Cause racine

Le contrôleur vidéo `vboxvga` ne convenait pas au chemin graphique Xorg actif dans cette VM. Le module Xorg `vboxvideo` était absent ; Xorg tentait un repli vers `modesetting`, sans que LightDM puisse fournir un bureau visible. Le passage à `vmsvga` a corrigé le problème.

### Facteurs contributifs

1. **Écart entre Guest Additions et pilote graphique Xorg.** Le service `VBoxService` et le module noyau `vboxguest` pouvaient fonctionner alors que le module Xorg `vboxvideo` manquait.
2. **Diagnostic initial fondé sur l’état LightDM seulement.** `active (running)` ne prouve pas qu’un greeter s’affiche. Il faut vérifier le processus du greeter, les journaux LightDM/Xorg et la sortie visuelle.
3. **Redémarrage de LightDM pendant qu’Xorg était bloqué.** Cela a conduit à un timeout et à un processus résiduel ; répéter la commande n’était pas une stratégie de réparation.
4. **Confusion hôte / invité.** `VBoxManage` doit être lancé sur l’hôte. Les commandes `systemctl`, `journalctl`, `apt` et les chemins `/var/log/Xorg.0.log` concernaient l’invité `sae@vbox`.
5. **Nom de VM et nom d’hôte différents.** `sae-client` était le nom enregistré dans VirtualBox, `vbox` le nom Linux. `sae-server` n’était pas enregistré sous ce nom et une VM apparaissait comme inaccessible.
6. **Problèmes distincts traités dans le même dépannage.** Le presse-papiers, le glisser-déposer, le réseau privé des VM, le DNS interne et l’écran noir sont des couches différentes ; les résoudre simultanément a compliqué l’isolement de la panne.

---

## 6. Procédure de remédiation validée

> À exécuter depuis le terminal de l’hôte. Adapter `sae-client` au nom exact retourné par `VBoxManage list vms`.

### 6.1. Vérifier l’état et arrêter proprement la VM

```bash
VBoxManage list vms
VBoxManage list runningvms
```

Demander un arrêt ACPI :

```bash
VBoxManage controlvm sae-client acpipowerbutton
```

Attendre que `sae-client` disparaisse de `VBoxManage list runningvms`. Si l’arrêt ACPI ne fonctionne pas, utiliser un arrêt propre depuis l’invité (console ou SSH) :

```bash
sudo poweroff
```

Ne pas utiliser `VBoxManage controlvm ... poweroff` sauf dernier recours : cette commande coupe la VM brutalement.

### 6.2. Basculer vers le contrôleur Linux adapté

VM arrêtée :

```bash
VBoxManage modifyvm sae-client --graphicscontroller vmsvga --accelerate-3d off
```

Vérifier la configuration :

```bash
VBoxManage showvminfo sae-client --machinereadable \
  | grep -E 'graphicscontroller=|accelerate3d='
```

Résultat attendu :

```text
graphicscontroller="vmsvga"
accelerate3d="off"
```

Démarrer l’interface graphique :

```bash
VBoxManage startvm sae-client --type gui
```

### 6.3. Contrôler le résultat

- Le bureau ou l’écran de connexion Debian doit s’afficher.
- En cas de nouvel écran noir, préserver l’accès SSH et recueillir les journaux avant toute autre modification.
- Pour tester le presse-papiers, activer dans le menu de la fenêtre VirtualBox **Périphériques → Presse-papiers partagé → Bidirectionnel** et essayer le copier-coller dans les deux sens.
- Le glisser-déposer est un réglage distinct (**Périphériques → Glisser-déposer → Bidirectionnel**) et doit être testé séparément.

---

## 7. Installation et contrôle des Additions invité

Cette étape concerne la synchronisation presse-papiers/glisser-déposer et certaines intégrations vidéo. Elle ne remplace pas le choix correct du contrôleur graphique.

1. Dans la fenêtre VirtualBox de la VM : **Périphériques → Insérer l’image CD des Additions invité…**. Cette action insère un CD virtuel et n’ouvre pas nécessairement de fenêtre.
2. Dans l’invité, contrôler sa présence :
   ```bash
   lsblk -f
   ```
   Le lecteur peut apparaître comme `sr0` avec un label `VBox_GAs_*`.
3. Installer les dépendances de compilation si nécessaire :
   ```bash
   sudo apt install -y build-essential dkms linux-headers-$(uname -r)
   ```
4. Monter le CD et lancer l’installateur :
   ```bash
   sudo mkdir -p /mnt/vboxadditions
   sudo mount /dev/sr0 /mnt/vboxadditions
   sudo sh /mnt/vboxadditions/VBoxLinuxAdditions.run
   ```
5. Redémarrer l’invité après une installation réussie :
   ```bash
   sudo reboot
   ```
6. Si le système indique que les modules ne peuvent pas être rechargés à chaud, le redémarrage complet est requis. Ne pas considérer le message `VBoxService started` comme une validation du bureau graphique.

---

## 8. Commandes de diagnostic : quel terminal utiliser ?

### Sur l’hôte VirtualBox

```bash
VBoxManage list vms
VBoxManage list runningvms
VBoxManage showvminfo sae-client --machinereadable \
  | grep -E 'graphicscontroller=|accelerate3d=|nic2=|hostonlyadapter2=|cableconnected2='
VBoxManage showvminfo sae-client --log 0 | tail -n 100
```

`VBoxManage` est une commande de l’hôte ; elle n’est normalement pas disponible dans Debian invité.

### Dans l’invité Debian, en local ou via SSH

```bash
hostname
ip -br -4 addr
sudo systemctl status lightdm --no-pager -l
sudo journalctl -b -u lightdm -n 80 -l --no-pager
sudo tail -n 100 /var/log/Xorg.0.log
ps -ef | grep -E '[l]ightdm|[g]reeter|[X]org'
```

Les mots de passe `sudo` sont indépendants de l’authentification SSH par clé.

---

## 9. Réseau privé et DNS — sujet séparé de l’écran noir

Au cours du dépannage, l’invité avait une interface NAT `enp0s3` avec `10.0.2.15/24`. Il ne résolvait pas `webclient.fr`, tandis que `datamining.fr` pointait vers `85.236.155.233`, une adresse publique. Une requête directe vers `192.168.56.10` ne pouvait donc pas être considérée comme un test DNS valide.

Le réseau Host-only `vboxnet0` de l’hôte était configuré en `192.168.56.1/24`. Un adaptateur privé de VM se configure hors tension, par exemple :

```bash
VBoxManage modifyvm sae-client --nic2 hostonly \
  --hostonlyadapter2 vboxnet0 --nictype2 82540EM --cableconnected2 on
```

Cette seule commande ne suffit pas : l’invité doit aussi détecter l’interface et recevoir/configurer son adresse IP ; le serveur doit être présent, démarré et relié au même réseau. Le plan prévu dans le projet est serveur `192.168.56.10/24`, client `192.168.56.11/24`. La présence d’une VM `<inaccessible>` ou l’absence de `sae-server` dans `VBoxManage list vms` doit être résolue séparément avant de conclure que la communication client-serveur fonctionne.

Ne pas utiliser un nom de domaine public qui ne vous appartient pas pour un routage interne. Un test `curl --resolve` contourne le DNS et ne valide pas la résolution DNS normale du client.

---

## 10. Prévention — checklist avant installation ou dépannage

### Avant toute installation Guest Additions

- [ ] Relever le nom et l’état exacts des VM : `VBoxManage list vms` et `VBoxManage list runningvms`.
- [ ] Vérifier la version VirtualBox de l’hôte et utiliser l’image Guest Additions correspondante.
- [ ] Vérifier que le lecteur ISO est réellement attaché (`lsblk -f`, présence de `sr0`).
- [ ] Vérifier les en-têtes du noyau actuellement démarré avant de lancer l’installateur.
- [ ] Conserver un accès SSH de secours et ne pas confondre session SSH et bureau graphique.

### Avant de modifier la vidéo

- [ ] Capturer `graphicscontroller` et `accelerate3d` avant modification.
- [ ] Arrêter proprement la VM avant `VBoxManage modifyvm`.
- [ ] Pour un invité Linux moderne, utiliser `vmsvga` et garder la 3D désactivée pendant le diagnostic initial.
- [ ] Ne modifier qu’un paramètre à la fois et vérifier le résultat après démarrage.

### Pour analyser un écran noir

- [ ] Vérifier le processus LightDM **et** celui du greeter, pas seulement `active (running)`.
- [ ] Lire `/var/log/lightdm/lightdm.log`, `/var/log/lightdm/x-0.log` et `/var/log/Xorg.0.log`.
- [ ] Repérer les erreurs `(EE)` et les modules vidéo manquants ; distinguer les avertissements non bloquants.
- [ ] Ne pas répéter les redémarrages de LightDM lorsqu’un processus Xorg reste bloqué ; capturer les journaux et redémarrer proprement la VM si nécessaire.
- [ ] Ne jamais forcer l’arrêt pendant une installation ou un redémarrage en cours, sauf dernier recours.

### Pour le réseau

- [ ] Confirmer l’identité de la VM : nom VirtualBox, hostname invité et port SSH ne sont pas nécessairement équivalents.
- [ ] Vérifier les deux interfaces et les adresses IP de chaque invité.
- [ ] Tester d’abord l’IP privée, ensuite le DNS, puis le nom du VirtualHost/Coolify.
- [ ] Séparer explicitement les problèmes DNS, réseau, reverse proxy et interface graphique.

---

## 11. Leçons retenues

1. **Un service actif n’est pas synonyme d’une interface utilisable.** La validation doit inclure le greeter, Xorg et l’affichage observable.
2. **Les Additions invité ont plusieurs composants.** Le service invité, les modules noyau, le pilote vidéo Xorg, le presse-papiers et le glisser-déposer doivent être vérifiés séparément.
3. **L’interface graphique et le réseau SSH sont des plans différents.** SSH peut rester fonctionnel même si LightDM/Xorg ne produit aucune image.
4. **Toujours préciser où une commande doit être exécutée.** `VBoxManage` sur l’hôte ; `apt`, `systemctl` et `journalctl` dans l’invité.
5. **Ne pas changer plusieurs couches en même temps.** Isoler l’affichage, les Additions invité, le presse-papiers, le réseau Host-only et le DNS afin de réduire le temps de résolution.
6. **Automatiser les contrôles préalables.** Les scripts d’installation devraient vérifier la présence du réseau Host-only, l’état et les noms des VM, ainsi que le contrôleur vidéo cible avant de déclarer le poste prêt.

---

## 12. Résultat final

Le changement de contrôleur graphique de `vboxvga` vers `vmsvga`, avec accélération 3D désactivée, a été suivi du retour au fonctionnement normal de la VM selon l’utilisateur. Les Additions invité 7.1.18 étaient chargées. La cause a été documentée afin que les prochains déploiements vérifient d’abord le contrôleur vidéo et les journaux Xorg, avant de réinstaller les composants du bureau ou de multiplier les redémarrages.
