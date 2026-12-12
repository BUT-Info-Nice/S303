# Direction Artistique — SAE « Société de Data Mining »

> **Document :** DA (Direction Artistique)
> **Projet :** SAE « Société de Data Mining » — offre de space web, SGBD, serveurs dédiés, noms de domaine, envoi de mails par lots
> **Client :** IUT de Nice — S3.01 (2026-2027)
> **Style de rédaction :** bureaux de graphisme web de premier plan (Pentagram, Studio Dumbar, Locomotive, Achtung, Linear/Stripe pour le numérique)
> **Pile :** HTML5 + CSS3 + JS (jQuery), MVC maison, Apache, MariaDB — voir `docs/STACK.md` et `docs/ARCHITECTURE.md`
> **Statut :** définition de la direction artistique et de son système de design. Tout choix est justifié.

---

## 1. Constat & objectifs de la DA

### 1.1 Le produit
La « Société de Data Mining » est un **hébergeur web B2B/B2C**. Elle vend :

| Offre | Exemple tarifaire (HT) |
|---|---|
| Space web | HW-S 10 Mo / 3 mails — 5 € HT/mois → XXL 1000 Mo / 200 mails — 100 € HT/mois |
| Bases de données | MySQL / PostgreSQL — 10 € HT/mois |
| Serveurs dédiés | SD-S 2c / 8 Go — 200 € → SD-X 8c / 64 Go — 400 € HT/mois |
| Noms de domaine | .fr / .com / .eu — 10 € HT/an |
| Envoi de mails par lots | par bloc de 1000 |

### 1.2 Pourquoi on ne peut pas « faire un joli site », mais doit construire une **marque**
Un hébergeur vend de **l'infrastructure invisible**. Le client n'achète pas un objet, il achète **confiance, clarté et maîtrise**. Les grands bureaux de graphisme web ne « décorent » pas : ils **traduisent une stratégie en un système visuel cohérent** (identité → système → usage). C'est exactement ce qu'il faut ici : chaque écran, chaque factures PDF, chaque espace client doit **porter la même marque** et servir la **confiance**.

### 1.3 Objectifs de la direction artistique

1. **Crédibilité technique** : le site doit ressembler à un hébergeur professionnel, pas à un site vitrine amateur.
2. **Clarté commerciale** : un tarif, une offre, un stock — **déchiffrables en quelques secondes** (l'acheteur B2B compare).
3. **Performance & accessibilité** : la marque doit être élégante **sans jamais ralentir** l'expérience (les hébergeurs sont jugés sur la vitesse).
4. **Cohérence transverse** : site vitrine, espace client, phpMyAdmin intégré, factures PDF — **une seule marque**.
5. **Évolutivité** : une base de design qui permet d'ajouter offres, pages, écrans sans casser l'identité.

> **Justification de cette structure :** elle suit la démarche des grands studios — **stratégie → identité → système → mise en œuvre** — et non une liste de « couleurs et polices ». Chaque décision artistique doit répondre à un objectif commercial, pas à un goût.

---

## 2. Positionnement de marque

### 2.1 Les trois mots-clés

| Mot-clé | Ce qu'il impose visuellement |
|---|---|
| **Sérieux** | palette maîtrisée, contraste strict, aucune fantaisie décorative |
| **Data** | grille, données, typographie technique, motif « matrice » discret |
| **Maîtrise** | ordre, hiérarchie, composants répétables, espace généreux |

### 2.2 Ton de voix (identité verbale)
- **Direct, factuel, sans marketing creux** : « 1000 Mo, 200 mails, 100 € HT/mois » plutôt que « des solutions puissantes à votre service ».
- **Technique mais humain** : on explique les limites (quota mail ≤ 5 Mo, boîte ≤ 1 Go) en les affichant, on ne les cache pas.
- **Honnête sur le prix** : HT/mois, TVA 20 % affichée, pas de surprise.

> **Justification :** un hébergeur qui cache ses quotas ou ses prix perd la confiance. Les bureaux les plus respectés savent que **la clarté est un choix esthétique** : un texte sobre et précis paraît plus « design » qu'un texte marketing flou.

### 2.3 Benchmark d'inspiration (et pourquoi)
- **Linear / Stripe** — maîtrise du « tech utile », densité maîtrisée, hiérarchie cristalline. Notre marché (hébergement) est proche.
- **Pentagram** — rigueur de l'identité de marque, discipline de système.
- **Studio Dumbar / Achtung** — force graphique, mémoire visuelle, dépassement du « template ».
- **GitHub / Debian** — références en matière de **fonctionnalité sobre** (le public technique apprécie l'honnêteté visuelle).

> **Justification :** ces studios sont retenus pour leur **rigueur de système** (ce qu'un hébergeur doit incarner) et leur **lisibilité** (ce que demandent des tarifs à comparer). On s'en inspire **pour le processus**, pas pour copier un style.

---

## 3. Direction artistique — identité visuelle

### 3.1 Palette

| Rôle | Couleur | Code | Usage |
|---|---|---|---|
| **Primaire (fond)** | Blanc froid | `#F7F8FA` | fonds, zones de contenu — « neutralité technique » |
| **Texte principal** | Noir nuancé | `#1F2430` | corps de texte (neutre, moins brutal que le noir pur) |
| **Secondaire** | Bleu profond | `#1E3A8A` (bleu 800) | titres, accents de marque, boutons principaux |
| **Accent / action** | Bleu électrique | `#2563EB` (blue 600) | liens, états actifs, CTA, données importantes |
| **Soutien** | Bleu ciel | `#DBEAFE` (blue 100) | fonds de zones, surlignage, tableaux de comparaison |
| **Données (graphiques)** | Indigo `#4F46E5` · Cyan `#0891B2` · Vert `#16A34A` | `#4F46E5`, `#0891B2`, `#16A34A` | échelles de données, états OK / alerte |
| **Succès** | Vert | `#16A34A` | indicateurs OK, confirmations |
| **Alerte / erreur** | Rouge | `#DC2626` | alertes quota, erreurs, rappels de paiement |
| **Bordure / divideur** | Gris clair | `#E5E7EB` | grilles, séparations, cartes |

> **Justification :**
> - **Le bleu profond + bleu électrique** est le socle : c'est la couleur historique de l'**infrastructure réseau** (trust + tech), elle communique à la fois **sécurité** (bleu profond) et **vitalité technique** (bleu électrique). C'est la combinaison la plus « hébergeur / cloud » sans être une copie de AWS ou Azure.
> - **Fond blanc froid + texte noir nuancé** : la **neutralité** est une valeur héritée de Debian/GitHub — un hébergeur technique doit paraître **fonctionnel, pas tape-à-l'œil**.
> - **Seuil de contraste :** bleu `#1E3A8A` sur blanc = contraste ~**10:1** (AAA) ; `#2563EB` sur blanc ~**4.6:1** (AA pour texte normal). Toutes les couleurs texte respectent **WCAG AA** minimum, la plupart **AAA**.

### 3.2 Typographie

| Rôle | Police | Raison |
|---|---|---|
| **Police de l'interface** | **Inter** (système fallback : `system-ui, -apple-system, 'Segoe UI', Roboto`) | maximisation de la lisibilité sur écrans techniques, excellent rendu en petites tailles, police « tech neutre » de référence |
| **Police des chiffres / tarifs / données** | **Inter** avec activation de `font-variant-numeric: tabular-nums` | chiffres **alignés en colonnes** — indispensable pour comparer des tarifs et des quotas sans « saut » visuel |
| **Police des factures PDF** | **Inter** (via TCPDF) | cohérence: le PDF factures s'appuie sur la même marque que le site |
| **Accent (logotype / avertissement)** | **Inter** en graisse légère, lettres serrées (`letter-spacing: -0.02em`) | un logotype compact et technique, pas cursive/décorative |

> **Justification :**
> - **Une seule famille** (Inter) : les grands bureaux récents privilégient **l'économie de police** pour garantir **cohérence et performance**. Une seconde police décorative ajouterait du poids et diviserait l'identité.
> - **Tabular nums :** c'est le détail qui fait la différence sur un **tableau tarifaire** : les chiffres ne tremblent pas à la ligne suivante, ce qui aide la comparaison — un vrai gain de **lisibilité B2B**.
> - **Pas de police cursive / serif :** un hébergeur technique ne doit pas verser dans le « lifestyle ». La sobriété Inter est un **signal de sérieux**.

### 3.3 Logotype & iconographie

- **Logotype :** monogramme **« DM »** (Data Mining) en bleu profond dans un **carré aux angles légèrement arrondis** (radius 8px), avec le mot-mark « DATAMINING » en caps, lettres serrées. **Version monochrome** obligatoire pour la factures PDF et le petit format.
- **Iconographie :** **octicons** (style GitHub) ou **Lucide** — lignes, 1.5 px, cohérentes. Même principe que les SVG déjà utilisés dans le CDC.
- **Motif (pattern) :** une **grille de points / matrice** très discrète (≤ 4% de contraste) pour les bannières et fonds de section — rappelle le **data mining** sans distraire.

> **Justification :**
> - Le **monogramme carré** est le plus **résistant** (marche en favicon, en favicon de PDF, en low-res). Les studios privilégient toujours la **scalabilité**.
> - Les **icones en ligne 1.5 px** s'alignent avec la typographie technique : c'est le standard des interfaces pro (GitHub, Linear). **Pas d'icônes en bloc coloré** qui alourdiraient l'éditeur de tarifs.
> - Le **motif matrice** est la seule « décoration » autorisée : elle **renvoie au métier** (data mining) sans dévier de la sobriété.

### 3.4 Ton visuel & imagerie

- **Pas d'images de banque « techno cliché »** (visages souriants derrière des écrans, globes terrestres 3D). Les grands bureaux ont délaissé cette imagerie.
- **Imagerie réelle, technique :** captures de l'interface, diagrammes réseau, lignes de code stylisées, vues de serveurs. Une ou deux photos **sobres** maximum sur la page d'accueil.
- **Privilégier les diagrammes** (architecture, flux) plutôt que des photos — notre métier est de l'infrastructure.

> **Justification :** l'imagerie « cliché » rabaisse la crédibilité technique. Les **diagrammes et captures** prouvent le produit, renforcent la **confiance** et sont **plus légers** (performance).

---

## 4. Système de design (Design System)

### 4.1 Grille & espacement
- **Grille :** 12 colonnes, **gutter 24 px**, marges max **1200 px** (centré). **breakpoints :** `640 / 768 / 1024 / 1280`.
- **Échelle d'espacement :** 4 / 8 / 12 / 16 / 24 / 32 / 48 / 64 / 96 (multiples de 4, base 4 px).

> **Justification :** une grille 12 colonnes est le standard des systèmes web pro : elle permet des **combinaisons flexibles** (tableaux, cartes, 2-colonnes) et une **cohérence** à l'écran comme sur papier. L'échelle multiple de 4 px est le standard (Tailwind, Material) pour un **rythme visuel régulier**.

### 4.2 Typographie — échelle

| Élément | Taille / graisse / ligne |
|---|---|
| H1 | 2.25 rem / 600 / 1.2 |
| H2 | 1.875 rem / 600 / 1.25 |
| H3 | 1.5 rem / 600 / 1.3 |
| Corps | 1 rem / 400 / 1.6 |
| Petit / légende | 0.875 rem / 400 / 1.5 |
| Micro (badge) | 0.75 rem / 500 / 1.4 |

> **Justification :** échelle **modulée** (modular scale ≈ 1.25) selon les standards de la composition web. Ratio **1.6** pour le corps optimise la lisibilité long texte. **H1 unique par page** (SEO + clarté).

### 4.3 Couleurs fonctionnelles — états

| État | Couleur | Utilisation |
|---|---|---|
| Neutre | Bleu `#2563EB` | boutons, liens actifs |
| Succès | Vert `#16A34A` | « paiement OK », « sauvegarde OK » |
| Alerte | Rouge `#DC2626` | « quota atteint », « facture impayée », « rappel 3 » |
| Info | Bleu ciel `#DBEAFE` | bandeau de notification, info quota |
| Désactivé | Gris `#9CA3AF` | options non disponibles (plan épuisé) |

> **Justification :** les **états** sont sémantiques, pas décoratifs. Un hébergeur doit **parler clairement** des limites (quotas, rappels, suspensions) → le rouge/vert/info sont des **sémantiques universelles** que l'utilisateur comprend instantanément, ce qui réduit les erreurs et les réclamations.

### 4.4 Composants de base

1. **Bouton** — `primary` (bleu électrique), `secondary` (bordure), `ghost`, `danger`. Hauteur 40 px, radius 8 px, poids 500.
2. **Carte** — fond blanc, bordure `#E5E7EB`, radius 12 px, padding 24 px. Pour les offres, les services.
3. **Tableau tarifaire** — **colonnes alignées**, colonne « prix » en **tabular-nums**, bandes alternées légères, survol avec fond `#F3F4F6`.
4. **Badge** — état (OK / Alerte / Nouveau).
5. **Alertes** — style `> [!ALERT]` (déjà dans le CDC) : bandeau ambre/rouge/bleu avec icône.
6. **Tableau de bord client** — aspeture **densité moyenne**, informations de compte en tête (usage, quota, prochain renouvellement).
7. **Factures PDF** — **même marque** : logotype, palette, Inter, grille de factures alignées.

> **Justification :** limiter **l'inventaire de composants** (bouton, carte, tableau, badge, alerte) est la discipline des grands systèmes. Plus les composants sont **répétables**, plus la marque est **cohérente** et le développement **rapide** (MVC maison). Le **tableau tarifaire est un composant à part entière** : c'est le cœur commercial du site, il mérite une spécification.

### 4.5 Espacement & densité
- **Page vitrine :** aération généreuse (sections 96 px) — le « présentation » respire.
- **Espace client / phpMyAdmin :** densité moyenne (sections 48 px) — l'**outil** est là pour agir vite.

> **Justification :** deux **modes de densité** selon le contexte d'usage. Une interface « présentation » trop dense paraît technique et peu engageante ; un back-office trop aéré gaspillerait de l'espace utile. **Adapter la densité à la tâche** est une règle de base de l'UX.

---

## 5. UX — parcours & structure

### 5.1 Architecture de l'information (pages)

| Page | Rôle | Points clés visuels/UX |
|---|---|---|
| **Accueil** | accueille, positionne la marque, lie vers les offres | H1 clair, 3 offres phares, diagramme architecture, CTA « S'inscrire » |
| **Offres / Tarification** | **le cœur commercial** | tableau comparatif des 5 formules, boutons « Choisir » |
| **Serveurs dédiés** | offre pro | grille de SDS→SDX, spécifications alignées |
| **Domaines / Mail** | offres annexes | tableaux clairs, searches de nom de domaine |
| **Espace client** | gestion (créer/payer/soumettre) | compte, factures, quotas, panier |
| **Documentation** | auto-assistance | style docs sobre, sidebar, alertes |
| **Contact / Support** | assistance | formulaire, contacts, temps de réponse |

> Cette table décrit l’architecture de conception et ses parcours cibles; elle n’est pas un inventaire des fonctions réellement reliées dans le front livré. Pour le rôle, le contenu, les interactions et les limites de chacune des huit pages actuelles, voir [`GUIDE_COMPLET_DES_PAGES.md`](../../projet/GUIDE_COMPLET_DES_PAGES.md).

### 5.2 Parcours utilisateur prioritaire
- **Nouveau client :** Accueil → Offres → Choix formule → inscription → paiement → confirmation.
- **Client existant :** Connexion → tableau de bord (quotas + factures) → gestion services → renouvellement.

> **Justification :** une **architecture centrée sur la tâche**, pas sur les pages « brochure ». Chaque page sert un **objectif commercial ou d'usage** clair, avec un **CTA unique** (la règle des grands UX : un écran = une action principale).

### 5.3 Accessibilité (WCAG 2.1 AA minimum, cible AAA)
- Contraste des textes (déjà garanti par la palette).
- **Focus visible** (outline bleu 2 px) sur tous les composants.
- **Langage clair** des alertes, labels des formulaires.
- **Navigations au clavier**, `aria` sur les tableaux de comparaison.
- **Couleur non-exclusive** : une alerte rouge est toujours accompagnée d'une **icône + texte**, jamais de la couleur seule.

> **Justification :** l'accessibilité est un **exigence d'un bureau sérieux** et un **argument crédibilité** pour un hébergeur. Le respect WCAG est aussi un **défaut essentiel** dans le cahier des charges. La non-exclusivité couleur est une règle fondamentale.

### 5.4 Performance (la marque doit être rapide)
- **CSS et JS minimisé**, chargés en priorité.
- **Une seule police** (Inter) — on évite la charge de plusieurs webfonts.
- **SVG** pour tous les icones (pas d'images en pixels).
- **Images lazy-load** et formats modernes (WebP) si des photos sont utilisées.
- **Pas de framework JS lourd** : jQuery seul (déjà dans la pile).

> **Justification :** un **hébergeur doit « parler vite »**. La performance est une **promesse de marque** : un site lent contredit le message « hébergement performant ». Les grands bureaux intègrent la performance **à la conception**, pas après.

---

## 6. Adaptation spécifiques à notre projet

| Besoin du projet | Adaptation artistique | Justification |
|---|---|---|
| **Tableau tarifaire complexe** (5 formules, quotas multiples) | composant **Tableau** dédié, colonnes alignées, tabular-nums, bandes alternées, survol | la comparaison est la tâche principale ; l'alignement des chiffres est essentiel pour ne pas se tromper |
| **Factures PDF** (mensuelles, ponctuelles, annuelles, TVA 20 %) | **retrouver la marque** : logotype, palette, Inter, grille alignée, rappel visuel si impayé | un PDF est un **document de marque** : il doit être reconnaissable et clair pour le client |
| **Alertes de quota / rappels** (mail ≤ 5 Mo, boîte ≤ 1 Go, rappel 3 → suspension) | **Alerte** bandeau rouge/ambre avec icône + texte explicite | la communication des limites doit être **immédiatement compréhensible**, pas subtile |
| **phpMyAdmin intégré** | **themage sobre** (surcharge légère des couleurs phpMyAdmin vers la palette) ou intégration dans l'espace client | garder la **marque cohérente** même sur l'outil technique, sans casser l'utilisabilité native de phpMyAdmin |
| **Création automatique de services** (commande payée) | **écran de confirmation** avec état (en cours / OK / erreur) + récapitulatif | la confiance naît du **retour clair** sur l'action automatique |
| **Mobile** | responsive, grille 1 colonne en mobile, CTA accessible | l'acheteur peut être sur mobile ; une marque pro doit être **utilisable partout** |

> **Justification globale :** la DA ne part pas d'un style décoré ; elle **répond à chaque fonctionnalité du produit** par un choix de design. C'est la méthode des grands bureaux : **le design sert la fonction**.

---

## 7. Récapitulatif des décisions & justifications

| Décision | Justification courte |
|---|---|
| Palette bleu profond + électrique sur fond blanc | infrastructure = confiance + tech ; contraste WCAG AA/AAA |
| Police unique : Inter + tabular-nums | lisibilité technique, chiffres alignés pour les tarifs, cohérence |
| Logotype monogramme carré + octicons lignes | résistance (favicon/PDF), style interface pro |
| Grille 12 colonnes, échelle 4 px | standard des systèmes web, cohérence + flexibilité |
| Composants limités (bouton, carte, tableau, badge, alerte) | discipline de système, développement rapide, marque cohérente |
| Densité adaptée (vitrine aérée / client dense) | adapter l'espace à la tâche |
| Accent sur clarté des tarifs | objectif commercial central (comparaison) |
| Pas d'images clichés, privilège des diagrammes | crédibilité technique + performance |
| Accessibilité WCAG AA minimum | exigence pro, crédibilité, conformité |
| Performance intégrée à la conception | un hébergeur doit être rapide, c'est une promesse de marque |
| Marque unique jusqu'au PDF factures | cohérence transverse = mémorisation + confiance |

---

## 8. Livrables & gouvernance

### 8.1 Livrables de la direction artistique
1. **Fiche de style** (palette, typographie, logo, composants) — source dans `docs/DA.md`.
2. **Maquette fonctionnelle** des pages clés (Accueil, Tarification, Espace client).
3. **Composants réutilisables** (CSS) dans le MVC.
4. **Modèle factures PDF** au style de marque.

### 8.2 Gouvernance
- **Une seule source de vérité** : les couleurs/typographies sont définies en CSS variables (`:root`), pas codées en dur.
- **Toute nouvelle page** doit utiliser les composants existants — pas de « style maison ».
- **Review de cohérence** avant intégration : une page ne sort pas si elle ne respecte pas la DA.

> **Justification :** la gouvernance est ce qui transforme une « jolie page » en une **marque durable**. Les grands bureaux ne livrent pas des « fichiers », ils livrent un **système** qui garde une identité cohérente quand l'équipe grandit ou que le produit évolue.

---

## 9. Conclusion

Cette DA propose une **marque sobre, technique et crédible**, entièrement construite pour un **hébergeur web** : un **bleu profond de confiance**, une **typographie technique** qui rend les tarifs comparables, des **composants répétables**, une **clarté absolue sur les quotas et les factures**, et une **performance intégrée**. Chaque choix est justifié par un **objectif commercial ou d'usage**, selon la démarche des grands bureaux de graphisme web : **le design ne décoré pas, il sert**.
