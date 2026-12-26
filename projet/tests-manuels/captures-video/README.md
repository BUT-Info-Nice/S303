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
