# Fiche — charge et ventilation de l'hôte (ThinkPad T460)

Relevés faits le 26/12/2026 sur le portable qui héberge les VM du projet :
**ThinkPad T460**, `20FJS03M00`, noyau `6.12.122+deb13-amd64`, `intel_pstate`,
governor `powersave`.

Contexte de la plainte : ventilateurs bruyants en continu. Le diagnostic a montré
que la machine **n'a jamais chaud** — 43 à 50 °C pour un point critique à 100 °C.
Le bruit ne vient pas d'une surchauffe mais du **plancher de la courbe** : le
contrôleur embarqué ne descend pas plus bas tout seul.

## 1. Ce que l'hôte fait réellement

| Consommateur | CPU observé | Ce que c'est |
| --- | --- | --- |
| `VirtualBoxVM` | 27 % puis 70 % en moyenne | la **fenêtre** de `sae-client` ; chaque rafraîchissement passe par Xorg, sans GPU |
| `Xorg` | 17 à 27 % | le rendu de cette même fenêtre |
| `flashspot` | 18 % constants | capture/spotlight en fond, 585 Mio résidents |
| Brave, ~20 processus | ~20 % cumulés | onglets |

`docker stats --no-stream` ne rend rien : aucun conteneur actif à ce moment.
`load average` à 6 sur 4 cœurs se lit donc surtout comme un empilement de ces
processus, pas comme une file d'attente.

## 2. Relevé des paliers du ventilateur

`fan_control=1` activé, puis un palier par mesure, 10 s d'attente à chaque fois :

| `level` | `fan1` | `Package id 0` |
| --- | --- | --- |
| `auto` | 2859 tr/min | 45 °C |
| `0`, après 10 s | 2318 tr/min | 44 °C |
| `0`, après 60 s | **0 tr/min** | 44 °C |
| `1` | 2878 tr/min | 43 °C |
| `2` | 3177 tr/min | 49 °C |
| `3` | 3368 tr/min | 46 °C |
| `7` | 4431 tr/min | 46 °C |

Deux enseignements :

- **`level 0` arrête le ventilateur**, mais lentement : 2318 tr/min au bout de
  10 s, **0 tr/min au bout de 60 s**. La première mesure ne voyait qu'une phase
  de décélération. Il y a donc bien un vrai silence possible, à condition de
  laisser au ventilateur le temps de s'arrêter — et de ne pas le rappeler pour
  rien.
- **le régime suit bien le palier** : 2318 → 2878 → 3177 → 3368 → 4431. La
  commande fonctionne ; il n'y a rien de bloqué.

Test d'endurance, ventilateur à l'arrêt pendant **5 minutes** : `Package id 0`
stabilisé à **47 °C**, `Core 0` et `Core 1` à 47 °C. Le silence est donc tenable
au repos, avec plus de 50 °C de marge sous le point critique. C'est ce qui
autorise le palier 0 en permanence dans la courbe (§ 4).

Conséquence à assumer : sur un T460, « optimiser les ventilateurs » consiste à
rester au plancher, pas à faire taire la machine. Le gain d'autonomie et de bruit
viendra surtout de la charge (§ 5).

## 3. Prendre le contrôle

```bash
echo 'options thinkpad_acpi fan_control=1' | sudo tee /etc/modprobe.d/thinkpad-fan.conf
sudo modprobe -r thinkpad_acpi && sudo modprobe thinkpad_acpi
cat /proc/acpi/ibm/fan
```

La sortie doit contenir `commands: level <level> (<level> is 0-7, auto, disengaged, full-speed)`.
Sans cette ligne, le fichier est en lecture seule : c'est le symptôme d'un
`fan_control=1` absent.

Puis :

```bash
echo 'level 1'        | sudo tee /proc/acpi/ibm/fan    # palier choisi
echo 'level auto'     | sudo tee /proc/acpi/ibm/fan    # rendu au contrôleur
echo 'watchdog 60'    | sudo tee /proc/acpi/ibm/fan    # filet de sécurité
```

**Le chien de garde est la protection à connaître** : si le niveau n'est pas
rafraîchi dans le délai, le contrôleur reprend la main en `auto`. Un script qui
meurt ne laisse donc pas le ventilateur en position basse sous charge. En
contrepartie, un palier posé « à la main » ne tient que le temps du délai.

## 4. Courbe permanente avec `thinkfan`

```bash
sudo apt install -y thinkfan
```

```yaml
# /etc/thinkfan.yaml
sensors:
  - hwmon: /sys/class/hwmon/hwmon3          # coretemp ; vérifier le numéro : /sys/class/hwmon/*/name
    indices: [1, 2, 3]                       # Package, Core 0, Core 1

fans:
  - tpacpi: /proc/acpi/ibm/fan

levels:
  - [0, 0, 50]        # 0 tr/min — arrêt, mesuré au bout de 60 s
  - [1, 48, 58]       # 2878 tr/min
  - [2, 56, 66]       # 3177 tr/min
  - [3, 64, 72]       # 3368 tr/min
  - [5, 70, 80]       # non mesuré, intercalé
  - [7, 78, 32767]    # 4431 tr/min
```

```bash
sudo systemctl enable --now thinkfan
sensors | grep fan1
journalctl -u thinkfan -n 20 --no-pager
```

Vérifier que la courbe réagit vraiment, plutôt que de la croire :

```bash
stress-ng --cpu 2 --timeout 60s &
watch -n 2 'sensors | grep -E "Package id 0|fan1"'
```

Si le régime ne bouge pas alors que la température monte, arrêter le test et
rendre la main : `echo 'level auto' | sudo tee /proc/acpi/ibm/fan`.

## 5. La moitié du problème est la charge, pas le ventilateur

```bash
VBoxManage controlvm "sae-client" savestate
sudo python3 -m sae_vm start "sae-client" --type headless
sudo python3 -m sae_vm start "sae-server" --type headless
pkill flashspot
```

Les VM restent joignables en SSH (`2222` serveur, `2232` client) ; seule la
fenêtre disparaît, et avec elle le couple `VirtualBoxVM` + `Xorg`. Pour revoir
une console : arrêter la VM et la relancer en `--type gui`.

Côté processeur, il n'y a rien à gagner de plus : `scaling_governor` est déjà à
`powersave` et `scaling_driver` à `intel_pstate`.

## 6. Pièges rencontrés

| Piège | Symptôme | À retenir |
| --- | --- | --- |
| `fan_control=1` absent | `/proc/acpi/ibm/fan` en lecture seule, aucune ligne `commands:` | fichier `modprobe.d` puis recharger le module |
| `platform_profile` cherché | `Aucun fichier ou dossier de ce nom` | le T460 ne l'expose pas (ACPI antérieur) : passer par `thinkpad_acpi` |
| `level 0` mesuré sur 10 s | 2318 tr/min, et l'on conclut « pas d'arrêt possible » | le ventilateur décélère : à 60 s il est à 0 tr/min. Attendre avant de mesurer |
| `ps -eo pcpu` | valeurs du type `200 ps`, `70 VirtualBoxVM` | c'est une **moyenne depuis le démarrage**, pas l'instantané ; préférer `htop` ou `pidstat 1` |
| `sensors` sur `pwm1` | `128%` | artefact d'affichage du pilote ; lire `cat /sys/class/hwmon/hwmon6/pwm1` pour la valeur brute |
| `sensors` filtré | on ne voit pas la puce qui fournit `fan1` | toujours lire la sortie complète, elle nomme le pilote (`thinkpad-isa-0000`) |
| Chien de garde oublié | le palier « retombe » tout seul après 60 s | c'est voulu : `watchdog` rend la main au contrôleur |

## 7. Liste de contrôle

- [ ] `sensors` complet : températures sous 60 °C au repos → le bruit n'est pas thermique.
- [ ] `cat /sys/class/hwmon/*/name` : une puce `thinkpad` expose `fan1_input` et `pwm1`.
- [ ] `cat /proc/acpi/ibm/fan` contient la ligne `commands: level` (sinon `fan_control=1`).
- [ ] Les paliers ont été mesurés, pas supposés : régime et température par palier.
- [ ] Chaque palier a été laissé au moins 60 s avant lecture : la décélération trompe.
- [ ] `thinkfan` démarre et son journal montre des niveaux qui suivent la température.
- [ ] Les VM tournent en `headless` quand la fenêtre n'est pas nécessaire.
- [ ] Après un redémarrage : `sensors | grep fan1` et `journalctl -u thinkfan -n 5`.
