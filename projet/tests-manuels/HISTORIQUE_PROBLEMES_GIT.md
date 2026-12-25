# Problèmes révélés par les corrections Git

**Méthode :** les commits dont le sujet dit explicitement `Fix`, `Correct`, `Resolve`, `Prevent` ou `Avoid` sont lus comme indices qu’un défaut ou un risque a été observé puis corrigé. Ils deviennent des **problèmes rencontrés** dans le récit de projet, pas des incidents forcément vus par un utilisateur final. Pour chaque cas, `C` est le commit de correction et `C−1` son parent Git direct (la base immédiatement antérieure de cette modification). Les deux peuvent être le même jour; la chronologie repose sur les métadonnées Git, sans inventer d’heure ni de durée d’incident. Les commits de correction n’attestent pas à eux seuls que le test de validation a réussi; les résultats de tests sont cités séparément dans `MATRICE_EXECUTION.csv`.

| Date | C−1 — état antérieur (parent) | Problème déduit du commit de correction C | C — correction / résultat attendu |
|---|---|---|---|
| 2026-12-21 | `2ac66ce` — menu de configuration client/serveur | Le parcours d’installation du logiciel client et la gestion des privilèges `sudo` étaient défectueux ou insuffisants. | `4f0f0ba` — corrige l’installation client et la gestion sudo. |
| 2026-12-21 | `04f7df6` — action de configuration du nom Apache | La validation des noms de domaine Apache était incorrecte ou incomplète. | `b577547` — corrige la validation des noms côté Apache. |
| 2026-12-22 | `1770213` — rapports de panne et cohérence serveur | La période de facturation du produit domaine ne correspondait pas à la règle annuelle documentée. | `f956adf` — remet l’offre domaine sur une période annuelle. |
| 2026-12-22 | `67e9600` — création de schémas de test via sudo | La numérotation des factures pouvait entrer en conflit entre clients, malgré l’unicité globale attendue. | `6eb3f9c` — corrige la numérotation globale exercée par FACT-02. |
| 2026-12-22 | `ba4d98c` — ajouts pagination et scénarios dashboard | La pagination CLI-11 et l’interruption propre de la suite avaient des défauts. | `2cb303c` — corrige pagination et arrêt gracieux. |
| 2026-12-22 | `f790116` — cas de workflow facture | Le champ de motif d’avoir n’était pas accessible correctement. | `f33f7f1` — corrige le champ accessible du motif. |
| 2026-12-22 | `293cdbf` — mode rapide des tests browser | Le dashboard mobile était tronqué; les captures associées ne sélectionnaient pas les états utiles. | `5a24383` — corrige le clipping mobile et les captures ciblées. |
| 2026-12-22 | `659e780` — smoke test routeur SPA | La recherche globale avait une référence JavaScript invalide et certains tests navigateur s’interrompaient prématurément. | `1147904` — corrige la référence et la robustesse des tests. |
| 2026-12-22 | `1770213` — contrôles API/catalogue | L’assertion de période de la page d’accueil ne reflétait pas le champ servi par l’API. | `6ca8173` — aligne l’assertion homepage sur le champ de période réel. |
| 2026-12-23 | `7f273e5` — catalogue interactif SQL | Le front envoyait l’identifiant d’offre avec une clé différente de celle attendue par `CartController`, causant un refus `Offre introuvable` lors de l’ajout au panier. | `4a642bf` — aligne le nom de champ du client API et du contrôleur; le blocage REG-01 est ensuite rapporté levé. |
| 2026-12-23 | `11f691b` — gestion des réponses proxy annulées | Le parcours de checkout généré omettait le type de facture requis. | `f589915` — inclut le type de facture manquant. |
| 2026-12-23 | `9ce37eb` — contrat provisioning et journal | Les chemins générés des assets ne correspondaient pas aux URL des vues MVC/routées. | `c30d45f` — corrige les URL d’assets générées. |
| 2026-12-23 | `6621db8` — suite de provisioning réel gardée | Le routage canonique des pages et la navigation vers l’administration n’étaient pas correctement traités. | `eeb8a55` — répare le routage canonique et ajoute la navigation admin. |
| 2026-12-24 | `b44a4b8` — fixtures dashboard de démo | Le déploiement ne préparait pas les données attendues par les tables du dashboard; les tableaux/données démo étaient incomplets. | `8dbb5ab` — corrige les tables du dashboard et l’initialisation démo au déploiement. |
| 2026-12-24 | `9dba5f1` — cache des actions facture | Le thème pouvait clignoter pendant la navigation entre pages. | `71ff1ba` — prévient le flash de thème. |
| 2026-12-24 | `8dbb5ab` — dashboard et données démo | L’alignement visuel de la barre de quota et des actions de facture restait incorrect. | `d6f504c` — corrige espacements du quota et des actions. |
| 2026-12-24 | `c8a9330` — test de contrat de vues PHP | Les icônes du panier se chevauchaient dans l’en-tête partagé. | `0127b4d` — corrige le chevauchement. |

## Comment réutiliser dans le rapport

Présenter 4 à 6 cas représentatifs avec le format **symptôme → diagnostic → modification → preuve de non-régression → apprentissage**, par exemple :

- **Ajout au panier refusé** : mauvais nom de champ entre client API et contrôleur → alignement du contrat → réussite REG-01 rapportée après correction.
- **Numérotation des factures** : hypothèse de compteur par client incompatible avec unicité globale → correction du calcul → FACT-02 indiqué réussi.
- **Routes/assets après MVC serveur** : URL relatives et routes canonisées incohérentes → correction des chemins et routage → recettes routes/PAGE à dater par rapport aux commits.
- **Dashboard sur mobile / tables** : contenu tronqué ou actions mal espacées → correctifs CSS et tests de tailles viewport.
- **Installation et sauvegarde isolée** : gestion sudo/VM, tests de restauration et rétention → exécution dans environnement jetable documentée par commits du 24/12.

Ne pas inventer le nombre d’heures perdues, la gravité utilisateur, le moment exact de découverte ou un test absent du journal. La chronologie Git établit l’ordre des versions; elle ne prouve pas à elle seule que les changements étaient déployés sur le serveur le même jour.
