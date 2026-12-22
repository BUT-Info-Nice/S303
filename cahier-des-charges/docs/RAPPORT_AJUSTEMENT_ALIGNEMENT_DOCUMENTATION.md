# Rapport technique — Alignement de l’en-tête de la documentation

**Date :** 22 décembre 2026 (date affichée dans les captures du navigateur)  
**Page concernée :** `https://datamining.sae.fr/docs.html`  
**Environnement de validation :** VM cliente `sae-client`, navigateur Brave  
**Branche :** `arena/4e26e35f-s303`  
**Statut :** correction déployée et affichage confirmé par l’utilisateur

---

## 1. Synthèse

Le titre « Documentation DataMining » et son introduction apparaissaient décalés vers la droite par rapport au fil d’Ariane. La règle CSS précédente limitait `.docs-heading` à 850 px et la centrait avec `margin: 0 auto`, créant une marge gauche notable.

La règle a été modifiée pour que le bloc utilise la largeur disponible, sans marge automatique, et que son texte soit aligné à gauche. Le navigateur continuait néanmoins à appliquer l’ancienne règle après le premier déploiement. La mesure fournie par l’utilisateur dans la console était :

```text
filArianeX: 24
margeTitre: 90.2px
titreX: 114
```

Cette valeur montrait que l’ancienne feuille de style était toujours utilisée. Un paramètre de version a ensuite été ajouté à la feuille CSS référencée par la page Docs afin de contourner le cache navigateur. L’utilisateur a confirmé que l’affichage était alors correct.

---

## 2. Symptôme initial

Sur la page Documentation, le fil d’Ariane commençait à gauche du conteneur tandis que l’en-tête de la page (« Centre d’aide », titre et texte d’introduction) était centré dans un bloc plus étroit. Le résultat était visuellement désaligné par rapport au fil d’Ariane et au reste de la page.

Les éléments concernés sont :

- `.breadcrumb` dans `projet/front/docs.html` ;
- `.docs-heading` dans `projet/front/docs.html` ;
- les règles `.docs-page` et `.docs-heading` dans `projet/front/assets/css/pages.css`.

---

## 3. Cause et correction

### Cause CSS

La règle historique utilisait une largeur maximale et un centrage horizontal automatique :

```css
.docs-heading {
  max-width: 850px;
  margin: 0 auto 28px;
}
```

### Règle retenue

Le bloc est désormais étendu à la largeur disponible et aligné à gauche :

```css
.docs-heading {
  width: 100%;
  max-width: none;
  margin: 0 0 28px;
  text-align: left;
}
```

### Cache de la feuille de style

La première vérification dans Brave retournait encore une marge gauche calculée de `90.2px`, signe que la règle centrée précédente était toujours appliquée. Pour forcer le navigateur à demander la version mise à jour, la page Documentation référence la feuille avec un identifiant de version :

```html
<link rel="stylesheet" href="assets/css/pages.css?v=50428dc" />
```

---

## 4. Déploiement

Les changements ont été poussés sur la branche `arena/4e26e35f-s303`.

- `50428dc` — `Left-align documentation page heading`
- `9ab87a9` — `Bust cached documentation stylesheet`

Sur `sae-server`, la branche a été mise à jour, les fichiers front-end synchronisés dans `/var/www/sae/front/`, `apache2ctl configtest` a retourné `Syntax OK`, puis Apache a été rechargé.

Commandes de déploiement utilisées :

```bash
cd ~/S303
git pull --ff-only origin arena/4e26e35f-s303
sudo rsync -a --chown=root:root projet/front/ /var/www/sae/front/
sudo apache2ctl configtest && sudo systemctl reload apache2
```

---

## 5. Validation

### Mesure avant le contournement du cache

Dans la console de Brave, l’utilisateur a relevé :

```text
filArianeX: 24
titreX: 114
margeTitre: 90.2px
```

Le décalage de 90 px expliquait la différence visible entre le fil d’Ariane et le titre.

### Résultat après correction

Après déploiement de la version de feuille de style avec paramètre de cache, l’utilisateur a confirmé que l’alignement était correct. La capture fournie montre la page Documentation, son en-tête, la navigation latérale et le contenu.

La confirmation finale est visuelle; aucune nouvelle valeur numérique `filArianeX` / `titreX` n’a été communiquée après la correction.

---

## 6. Conclusion

Le décalage provenait du centrage automatique de `.docs-heading`. La règle CSS a été corrigée, puis le cache de l’ancienne feuille a été contourné par un paramètre de version sur la page Docs. Après mise à jour et synchronisation sur le serveur, l’utilisateur a confirmé le résultat visuel.
