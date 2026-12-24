# Résultats terminal — synthèse générée

Ce dossier contient 12 images PNG réparties par catégorie et `00-resultats-complets.txt` avec les 211 cas consignés dans `../MATRICE_EXECUTION.csv`.

**Important :** ces images sont des rendus programmatiques du contenu déjà documenté dans la matrice. Elles ne sont pas des captures d’un terminal original et le générateur ne relance aucun test. Chaque page porte cette mention et affiche le prompt demandé uniquement comme présentation graphique. Dans le rapport, les citer comme **synthèse des résultats consignés**, pas comme preuve d’une nouvelle exécution.

- Programme : `../../generer_preuves_terminal.py`
- Matrice source : `../../MATRICE_EXECUTION.csv`
- Régénération depuis la racine du dépôt :

  ```bash
  python -m pip install Pillow
  python projet/tests-manuels/generer_preuves_terminal.py
  ```

Chaque sous-dossier de catégorie reste sous la limite de 20 fichiers directs. Les PNG peuvent être remplacés après modification de la matrice en relançant le script.
