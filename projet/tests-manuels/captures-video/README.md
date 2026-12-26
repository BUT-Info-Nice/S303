# Vidéos du parcours ORD-26

Ce dossier reçoit les enregistrements produits par
`tests/browser/test_first_order_billing.py --video [DOSSIER]` (option `--video` sans
argument = ce dossier). Les fichiers `.webm` ne sont pas versionnés (voir `.gitignore`) :
ils peuvent contenir des données d'écran de recette.

## Production

```bash
.venv-playwright/bin/python tests/browser/test_first_order_billing.py \
    --admin-via-sudo --video --slow-mo 300
```

Une vidéo est produite par client du parcours (petite puis grande taille
d'hébergement), en 1280×800. L'enregistrement fonctionne sans serveur graphique :
contrairement à `--headed`, il ne demande ni `DISPLAY` ni `xvfb-run`.

## Exécution du 26/12/2026 (sae-server)

| Client | Commande / facture | Montants | Vidéo |
|---|---|---|---|
| petite (`hw-s` + `base` + 1 domaine) | DM-35A2181F / F-2026-0001 | 25,00 € HT / 30,00 € TTC | `page@422a9b55976e2f9baab1a1079d144f59.webm` |
| grande (`hw-xxl` + `base` + 2 domaines) | DM-7D6AD553 / F-2026-0002 | 130,00 € HT / 156,00 € TTC | `page@e13c117a0a0b842a1a728492a77d2a29.webm` |

Schéma `dm_first_*` et compte SQL jetables supprimés en fin d'exécution ; contrôle
statique `--self-check` entièrement vert (82 contrôles).

Une seconde exécution du même jour, sans `--video` (petite DM-F2352526 / F-2026-0001,
grande DM-614B5E36 / F-2026-0002), a rejoué le parcours avec les mêmes montants et les
mêmes contrôles verts : les vidéos de ce dossier correspondent au run (a) ci-dessus.

## Exécution du 26/12/2026 — suite PHP (sans vidéo)

Run rapporté par l'utilisateur, consigné comme **échec** : `php projet/back/tests/run.php`
s'est arrêté sur 244/247, avec trois assertions `IntegrationTest` en échec
(`sgbd-msql` et `sgbd-pgsql` absents du catalogue en base, offre générique `base`
encore présente), et `python3 -m unittest discover -s tests/provisioning` rapportait
54 tests OK sur un état antérieur du dépôt (57 aujourd'hui). Aucune vidéo n'a été
produite par ce run.

Cause : base de recette initialisée avant les migrations ; le seed du dépôt était à
jour, la base non. Correctif : `./test_all.sh --init-db` applique désormais les
migrations après l'import, et `./test_all.sh --migrate` les rejoue sur une base
existante. Rejouer ensuite la suite SGBD :

```bash
./test_all.sh --migrate
python3 tests/browser/run_sgbd_suite.py --admin-via-sudo
```

### Rejeu du 26/12/2026 — suite SGBD (toujours sans vidéo)

Après le correctif de migration, `python3 tests/browser/run_sgbd_suite.py --admin-via-sudo`
a été rejoué sur `sae-server` : « Réussis : SGBD-01, SGBD-02, SGBD-03, SGBD-04, SGBD-05 /
Échecs : aucun / Non exécutés : aucun ». Chaque cas a travaillé sur un schéma jetable
(`dm_sgbd_test_<hash>` / `dm_sgbd_<hash>`) supprimé en fin de cas, « base et compte SQL
temporaires supprimés ; base partagée intacte ». Ces cas sont headless par conception :
aucune vidéo n'est produite et le dossier reste sans nouveau `.webm`.

### Suite complète du 26/12/2026 — après `--migrate` (sans vidéo)

`./test_all.sh` sur `sae-server` : 64 fichiers PHP vérifiés, suite PHP **345/345**
(IntegrationTest 35/35, les trois échecs « catalogue en base » ont disparu), suite API
**128/128**, pages statiques admin à jour — « étapes exécutées : 5, étapes en échec : 0 ».
Le `--migrate` préalable a appliqué 4 migrations sur la base existante et affiché
`[OK] 4 migration(s) appliquée(s) sur datamining.` Aucun parcours navigateur, donc
aucune vidéo : les `.webm` du dossier restent ceux du run ORD-26 avec `--video`.

### Suite complète après le correctif d'hébergement — 26/12/2026 (sans vidéo)

`./test_all.sh` sur `sae-server` : 65 fichiers PHP vérifiés, suite PHP **374/374**
(HostingCredentialsTest 29/29, IntegrationTest 35/35), API **128/128**, **74 tests** de
provisionnement local (dont 14 pour le compte d'hébergement), pages admin à jour —
« étapes exécutées : 5, étapes en échec : 0 ». Aucun parcours navigateur : pas de
nouvelle vidéo, les `.webm` restent ceux du run ORD-26.

## Canari de provisioning du 26/12/2026 — preuves système (sans vidéo)

Aucune vidéo n'est produite par ce run : il ne pilote pas de navigateur mais
`projet/tests-manuels/test-provisioning-live.py` (root, sudo, `curl`, `dig`,
`mariadb`, `repquota`) sur l'hôte de labo `sae-server`, en profil
`SAE_LAB_MODE=shared`. La preuve est donc textuelle et collée dans la matrice
d'exécution (cas HOST-01) et le suivi du provisioning réel (PROV-10, PROV-13,
PROV-20, PROV-21, PROV-30, PROV-31).

Étapes franchies, un run après l'autre, sur des identifiants neufs à chaque
passage (`9082/7008` → `9088/7014`) et avec un nettoyage explicite entre deux
runs (`nettoyer-canari.sh <compte> --apply`) :

| Étape du canari | État |
|---|---|
| `live local-domain canary (DNS record created)` | PASS |
| `live hosting canary (account, quota, vhost, DNS and HTTP verified)` | PASS (HTTP 200 + marqueur unique) |
| `live hosting credentials (random password set, no login shell, SFTP block validated)` | PASS |
| `live tenant SFTP login (chrooted /public listed with the initial password)` | PASS |
| `live database canary targets sae_prov_test (credential withheld)` | PASS |
| `live mailbox canary (Maildir, password hash and quota verified)` | PASS |

**Run complet du 26/12/2026 (identifiants `9088/7014`, label `canari8-…`, commits
`717fc43`→`23ca9bf`)** : les six étapes passent dans une seule exécution, qui se
termine par `LIVE CANARIES COMPLETED`. C'est cette sortie qui clôt le cas HOST-01
de `MATRICE_EXECUTION.csv` (218 cas, tous « Réussi ») et PROV-10/12/13/20/21/30/31
du suivi du provisioning réel.

**Run final du même jour (identifiants `9091/7017`, label `canari11-…`, commit
`975f7f6`)** : huit `PASS` et `LIVE CANARIES COMPLETED`, en ajoutant l'usage réel
de la boîte — `PASS: live mailbox IMAP over TLS as … (port 993)`,
`PASS: live mailbox SMTP submission auth (port 587 as …)` et
`PASS: live mailbox quota refuses the overflow (1 MiB accepted, 60 MiB cut
short)` — ce qui ferme PROV-40 et PROV-42. Les lignes noyau
`sda1: write failed, user block limit reached.` qui encadrent ce dernier `PASS`
sont le refus attendu, pas un incident.

**Run HTTPS du 26/12/2026 (identifiants `9093/7019`, label `canari13-…`, commit
`b0ebd0c`)** : onze `PASS` et `LIVE CANARIES COMPLETED`, avec deux preuves
nouvelles — `PASS: live hosting HTTP redirects to HTTPS (301 → https://…/)` et
`PASS: live hosting HTTPS (site certificate covers the name, private key root
0600)`. Le site hébergé n'est donc plus servi en clair : chaque site a son
certificat (SAN = son nom), clé privée root `0600`, et la requête HTTPS est
validée avec `--cacert` du certificat du site.

Chaque refus a été traité comme un défaut d'outillage, jamais en assouplissant
une garde : `--resolve` sur le test SFTP, chemin explicite `/public/` dans l'URL
(`sftp://hôte/` désigne la racine du chroot, pas le répertoire `-d /public`),
entrées `.`/`..` écartées du listing, garde « secret de boîte mail » alignée sur
le comportement réel du helper (aucun secret en clair persisté), nettoyage des
comptes `…m<index>` et des comptes SGBD, refus de réutiliser le mot de passe
stocké d'un autre tenant, label du canari conservé hors du vhost pour que le
nettoyage retrouve toujours les enregistrements DNS.
