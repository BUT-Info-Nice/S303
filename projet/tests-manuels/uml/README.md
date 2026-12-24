# Diagrammes UML/architecture du rapport

Figures PNG générées par `../generer_diagrammes_uml.py` avec Python et Pillow. La source de génération est conservée dans le dépôt; les figures sont prêtes à insérer dans le rapport. Elles décrivent la **version analysée** et restent à rattacher à la version réellement déployée lors de chaque test.

| Figure | Vue | Utilité dans le rapport |
|---|---|---|
| `01-contexte-systeme.png` | C4 contexte | Acteurs, application, base, environnement et limites externes |
| `02-deploiement.png` | Déploiement | Client/serveur, VM, réseau de labo et frontière Internet |
| `03-composants-mvc.png` | Composants | Vue serveur, contrôleurs, services, modèles et persistance |
| `04-cas-utilisation.png` | Cas d’utilisation | Parcours public, client et administration |
| `05-sequence-commande.png` | Séquence | Devis, checkout, commande, provisioning applicatif et facture |
| `06-modele-donnees.png` | ERD principal | Entités du cœur et relations du DDL principal |
| `09-extensions-schema.png` | ERD migrations | Notifications, audit admin, campagnes, avoirs et extensions factures |
| `10-classes-domaine.png` | Classes UML métier | Modèles Client, Offre, Commande, Service, Facture, Domaine et Avoir |
| `11-packages.png` | Packages | Front assets, Core, Controllers, Views, Models/Services et persistence |
| `07-etats-metier.png` | Machines à états | Commande, facture et service; statuts à confirmer sur contrôleurs |
| `08-activite-commande.png` | Activité | Branche nominale et erreur dans la commande |

## Génération

```bash
python -m pip install Pillow
python projet/tests-manuels/generer_diagrammes_uml.py
```

Le script utilise des polices DejaVu du système si elles sont présentes; Pillow substitue sa police par défaut dans le cas contraire. Dimensions haute définition (environ 1800–2100 px de large) pour l’insertion dans un document.

## Note de validation

Les sources antérieures `cahier-des-charges/docs/DIAGRAMMES_UML.md` et `ARCHITECTURE.md` sont riches, mais certaines sections ont été écrites avant les routes MVC serveur, l’inscription, la console d’administration et les migrations fin 2026. Pour éviter de reprendre des hypothèses anciennes, vérifier ces documents face au code du commit retenu. Ces PNG sont un support d’architecture reconstruite depuis les dossiers de code et SQL; ils ne certifient pas à eux seuls le déploiement ni la portée externe du provisioning.
