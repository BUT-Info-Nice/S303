# Protocole — sauvegardes clients (`CD-3.1-CLIENT`, `BACKUP-01/02/03`)

Relevé à rejouer par l'utilisateur sur `sae-server`, après `./deploy.sh`. Chaque
test indique la commande, le résultat attendu **exact**, et la trace à conserver.
L'ordre compte : les tests 1 et 2 décrivent l'état par défaut, les suivants
exigent le mode système.

## État constaté le 26/12/2026

La section « Mes sauvegardes » est bien déployée (onglet Services), mais affiche :

```
Le mode simulation ne crée aucune sauvegarde : aucun espace n'est à montrer.
```

C'est le comportement attendu **en mode simulation** : le compte de démonstration
`client@webclient.fr` ne possède aucun service réel, donc aucun espace de
sauvegarde. Ce n'est pas un défaut d'affichage : c'est la réponse de l'API
(`mode: "simulation"`). Le test 5 est celui qui produit la preuve d'interface
demandée pour `CD-3.1-CLIENT`.

---

## T1 — Écran en mode simulation

**Étapes.** `https://datamining.sae.fr/espace-client/tableau-de-bord` → onglet
**Services**. Vider le cache (`Ctrl+Shift+R`).

**Attendu.**
- Titre **「 Mes sauvegardes 」**.
- Le paragraphe d'explication : « Chaque service dispose d'un espace réservé,
  copié une fois par jour et conservé six mois… il n'y a pas de bouton de
  restauration ici. »
- Une seule ligne : « Le mode simulation ne crée aucune sauvegarde : aucun espace
  n'est à montrer. »
- **Aucun** identifiant SFTP, **aucune** date, **aucun** bouton « Restaurer ».

**Trace.** Capture de la section entière.

## T2 — API en mode simulation

```bash
# récupérer un cookie de session client depuis le navigateur, puis :
curl -s -b "PHPSESSID=<valeur>" https://datamining.sae.fr/api/backups | python3 -m json.tool
```

**Attendu (extrait).**

```json
{
  "mode": "simulation",
  "protocol": "sftp",
  "port": 22,
  "read_only": true,
  "spaces": [],
  "message": "Le mode simulation ne crée aucune sauvegarde : aucun espace n'est à montrer."
}
```

**Trace.** Le JSON complet, non retouché.

## T3 — Passer en mode système (prérequis des tests suivants)

```bash
grep -rn "SAE_PROVISIONING_MODE" /etc/apache2 /etc/php 2>/dev/null
```

Ajouter la variable dans le vhost de l'application (`SetEnv SAE_PROVISIONING_MODE system`)
ou dans le pool PHP-FPM (`env[SAE_PROVISIONING_MODE] = system`), puis :

```bash
sudo apache2ctl configtest && sudo systemctl reload apache2
sudo systemctl reload php*-fpm 2>/dev/null || true
```

**Attendu.** `curl … /api/backups` renvoie désormais `"mode": "system"`. Le
`spaces` peut rester vide si le compte n'a pas de service réel : voir T4.

## T4 — Espace de sauvegarde et instantané réel

```bash
# 1. un compte client qui possède un service réel (créé par un provisioning système)
sudo ls -d /var/www/sae/tenants/saec*  2>/dev/null
sudo ls -d /var/backups/sae/clients/*/ 2>/dev/null

# 2. la tâche quotidienne, lancée à la main
sudo /usr/local/sbin/sae-client-backup.sh ; echo "rc=$?"
sudo tail -20 /var/log/sae-client-backup.log

# 3. le résultat sur disque
sudo ls -l /var/backups/sae/clients/<compte>/
sudo find /var/backups/sae/clients/<compte>/latest -type f | head
```

**Attendu.**
- Un dossier daté `AAAA-MM-JJ` créé sous `/var/backups/sae/clients/<compte>/`.
- Un lien `latest` qui pointe sur ce dossier.
- Le journal nomme le compte sauvegardé ; aucun « Espace de sauvegarde absent ».

**Note sur la planification.** La copie serveur (`sae-backup.sh`, `BACKUP-01`) est
à **03:00** ; la copie par client est décalée à **03:30** (`/etc/cron.d/sae-client-backup`,
ligne `30 3 * * *`) pour ne pas saturer le disque deux fois à la même minute. Un
contrôle qui attend « 03:00 » pour les clients conclura à tort à un échec.

```bash
cat /etc/cron.d/sae-client-backup
```

## T5 — Écran en mode système (preuve `CD-3.1-CLIENT`)

**Étapes.** Même page, même onglet, `Ctrl+Shift+R`.

**Attendu, pour le service concerné.**
| Élément | Attendu |
| --- | --- |
| Titre du service | nom du service du compte |
| Statut | « Statut du service : actif — accès en lecture seule » |
| Compte SFTP | `<compte>b` (soit `saec<client>s<service>b`) |
| Hôte et port | l'hôte affiché par la page, **port 22** |
| Dernière sauvegarde | « Sauvegarde la plus récente : JJ/MM/AAAA — conservation 180 jours » |
| Liste | une ligne par instantané : « JJ/MM/AAAA — N fichier(s), X Ko » |
| Bouton de restauration | **absent** |

**Trace.** Capture de la section complète. C'est cette capture qui clôt la
demande d'interface.

## T6 — API en mode système

```bash
curl -s -b "PHPSESSID=<valeur>" https://datamining.sae.fr/api/backups | python3 -m json.tool
```

**Attendu (forme).**

```json
{
  "mode": "system",
  "protocol": "sftp",
  "host": "…",
  "port": 22,
  "read_only": true,
  "spaces": [
    {
      "service_id": 7,
      "service_name": "…",
      "status": "actif",
      "available": true,
      "error": null,
      "account": "saec9098s7024b",
      "present": true,
      "read_only": true,
      "retention_days": 180,
      "latest": "2026-10-31",
      "snapshots": [
        {"date": "2026-10-31", "files": 1, "bytes": 31, "complete": true}
      ]
    }
  ],
  "message": "Vos sauvegardes sont lisibles par SFTP avec le compte de sauvegarde de chaque service."
}
```

**À vérifier explicitement :** aucun nom de fichier, aucun chemin, aucun secret
dans la réponse ; `read_only` vaut `true` ; `retention_days` vaut `180`.

## T7 — Accès SFTP en lecture seule

```bash
sftp <compte>b@<hôte>
# dans sftp :
ls
get <un-fichier>
put /etc/hostname test-ecriture    # doit échouer
```

**Attendu.** `ls` et `get` réussissent ; `put` échoue (`Permission denied` ou
`Access denied`). Le compte est en lecture seule, et son shell n'est pas
interactif :

```bash
getent passwd <compte>b          # shell /usr/sbin/nologin ou internal-sftp
sudo sshd -T | grep -i -A3 "match user <compte>b"
```

## T8 — Cloisonnement entre clients

- Se connecter avec **un autre** compte client : `/api/backups` ne doit rendre que
  ses propres espaces, jamais celui de T6.
- Tenter une écriture sur l'API :

```bash
curl -s -o /dev/null -w '%{http_code}\n' -X POST https://datamining.sae.fr/api/backups
curl -s -o /dev/null -w '%{http_code}\n' -X DELETE https://datamining.sae.fr/api/backups
```

**Attendu.** Aucune de ces routes n'existe : `404` ou `405`. Il n'y a **pas**
d'endpoint de restauration.

## T9 — Rétention de 180 jours

Sur une machine de labo uniquement, jamais sur une sauvegarde réelle :

```bash
# un instantané antidaté dans l'espace d'un compte de test
sudo mkdir -p /var/backups/sae/clients/<compte>/2020-01-01
sudo touch /var/backups/sae/clients/<compte>/2020-01-01/vieux.txt

sudo /usr/local/sbin/sae-client-backup.sh ; echo "rc=$?"
sudo ls /var/backups/sae/clients/<compte>/
```

**Attendu.** Le dossier `2020-01-01` a disparu ; l'instantané du jour et `latest`
sont intacts. La politique ne supprime jamais une sauvegarde récente.

## T10 — Restauration par SFTP (`BACKUP-03`)

```bash
sftp <compte>b@<hôte>
get -r 2026-10-31 /tmp/restauration-test
# puis, côté source, comparer
```

**Attendu.** Les fichiers récupérés sont identiques à ceux du service
(`sha256sum` concordants), et **le service actif n'a pas été touché** : aucune
écriture n'a eu lieu côté serveur. La restauration est une opération de
l'opérateur, pas un bouton client.

---

## Audit en une passe

Avant de rejouer un test, constater l'état de la chaîne :

```bash
cd ~/S303 && sudo bash projet/tests-manuels/audit-sauvegardes.sh
```

Le script est **en lecture seule** et **non interactif** : il ne crée, ne
modifie et ne supprime rien, ne lit aucun mot de passe, ferme son entrée
standard avant le premier contrôle et borne par `timeout` tout appel susceptible
d'attendre. C'est une correction du 26/12 : la première version exécutait le
helper privilégié pour vérifier le droit sudo, or ce helper lit du JSON sur
`stdin` — l'audit se figeait là, sans message. Il ne s'arrête pas au premier écart ; il parcourt
huit sections (système et pile web, mode de provisionnement, helper privilégié,
copie quotidienne, espaces réservés, politique et rétention, application
déployée, API), imprime pour chaque contrôle l'attendu et le constaté, puis rend
la liste des écarts avec leur remède. Code retour `1` s'il reste au moins un
écart, `0` sinon, `2` s'il n'est pas lancé en root.

Pour contrôler aussi la réponse réelle de l'API, fournir une session :

```bash
sudo SAE_AUDIT_COOKIE="PHPSESSID=…" bash projet/tests-manuels/audit-sauvegardes.sh
```

## Remise en état constatée sur `sae-server`, 26/12/2026

Quatre manques mesurés sur la VM de service, qui expliquent l'écran vide :

| Constat | Conséquence |
| --- | --- |
| Le compte hébergé existe : `/var/www/sae/tenants/saec9098s7024` | le provisioning a bien tourné un jour |
| `ls -d /var/backups/sae/clients/*/` ne rend rien | la réservation de l'espace (§4.3) n'a pas été faite pour ce compte |
| `/usr/local/sbin/sae-client-backup.sh` introuvable | la copie quotidienne par client n'a jamais été installée sur cette machine |
| `SAE_PROVISIONING_MODE` absent de `/etc/apache2` et `/etc/php` | l'application tourne en **mode simulation** : d'où le message de l'écran |

Le compte `saec9098s7024` a été créé avant que la réservation d'espace ne soit
ajoutée au provisioning : il n'a donc ni répertoire de sauvegarde, ni compte
`<compte>b`.

### A. Installer la copie quotidienne par client

```bash
ls /usr/local/lib/sae-python/sae_provision 2>/dev/null || {
  sudo mkdir -p /usr/local/lib/sae-python
  sudo cp -r ~/S303/sae_provision /usr/local/lib/sae-python/
}
```

Puis écrire les trois fichiers avec la fonction du dépôt, sans relancer
l'installateur complet :

```bash
cd ~/S303 && sudo python3 - <<'PY'
from pathlib import Path
from sae_provision.setup_server.client_backups import CRON, LOGROTATE, SHIM, BACKUP_ROOT
from sae_provision.setup_server.common import write_file
BACKUP_ROOT.mkdir(parents=True, exist_ok=True, mode=0o755)
write_file(Path("/usr/local/sbin/sae-client-backup.sh"), SHIM, 0o750)
write_file(Path("/etc/cron.d/sae-client-backup"), CRON, 0o644)
write_file(Path("/etc/logrotate.d/sae-client-backup"), LOGROTATE, 0o644)
print("shim, cron et logrotate écrits")
PY
sudo cat /etc/cron.d/sae-client-backup
```

On n'utilise pas `sae_provision.install_server` : cet installateur installe toute
la pile (git, paquets, TCPDF, Apache, base) et remet le dépôt en état — inutile
pour combler un manque ciblé sur une machine déjà en service.

### B. Passer l'application en mode système

```bash
grep -rln "datamining" /etc/apache2/sites-enabled/
```

Dans le `<VirtualHost *:443>` du site, ajouter la ligne :

```apache
SetEnv SAE_PROVISIONING_MODE system
```

```bash
sudo apache2ctl configtest && sudo systemctl reload apache2
# si PHP tourne en FPM : env[SAE_PROVISIONING_MODE] = system dans le pool, puis
sudo systemctl reload php*-fpm
```

Contrôle du droit d'appel du helper, sans quoi l'écran affichera « espace
momentanément indisponible » :

```bash
sudo -u www-data sudo -n /usr/local/sbin/sae-provision-customer 2>&1 | head -3
```

### C. Obtenir un compte réellement équipé

Le plus sûr est de créer un compte neuf par le canari : il réserve l'espace, crée
le compte `<compte>b` et remet les identifiants une seule fois.

```bash
cd ~/S303 && sudo -E python3 projet/tests-manuels/test-provisioning-live.py
getent passwd 'saec*' 'saec*b'
sudo ls -ld /var/backups/sae/clients/*
```

Puis rejouer T4 (copie manuelle), T5 (écran), T6 (API) et T7 (SFTP) sur ce
compte. Un ancien compte sans espace ne peut pas servir de preuve : l'API
répondrait `present: false`, ce qui est vrai mais ne démontre pas l'affichage.

---

## Ce qui compte comme preuve

| Demande | Test | Preuve |
| --- | --- | --- |
| Interface « Mes sauvegardes » (`CD-3.1-CLIENT`) | T5 | capture : compte `<compte>b`, hôte, port 22, date, 180 j, liste, pas de bouton |
| Contrat de l'API | T2 puis T6 | deux JSON, simulation puis système |
| Lecture seule réelle | T7 | `put` refusé |
| Cloisonnement | T8 | un client ne voit que ses espaces |
| Rétention 6 mois | T9 | dossier antidaté supprimé |
| Restauration possible | T10 | `sha256sum` identiques, service intact |

Aucun de ces tests ne remplace le canari : ils prouvent le comportement de
l'application sur `sae-server`, pas la création initiale des comptes (voir
`PLAN_TESTS_MANUELS.md`, `HOST-01`).
