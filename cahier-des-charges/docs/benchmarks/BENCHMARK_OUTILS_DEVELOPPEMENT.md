# Benchmark décisionnel — Brave, Neovim, VS Code + Codeium et Tailscale

> **Projet :** SAÉ S3.01 — Société de Data Mining<br>
> **Date :** 11 décembre 2026<br>
> **Périmètre :** outils du poste de développement et accès d’administration au serveur API.<br>
> **Statut :** comparaison raisonnée et protocole ; **aucun essai comparatif n’a été exécuté** sur le poste ou l’EliteDesk.

## Synthèse

Ces outils n’ont pas tous le même rôle et ne sont pas tous des composants du serveur :

- **Brave Browser** (`brave-browser`) sert à utiliser et tester le front dans un moteur Chromium ; il s’exécute sur le poste client, pas sur l’API headless.
- **Neovim (`nvim`)** est l’éditeur CLI pour les interventions en terminal/SSH. Il devient un environnement de développement intégré au moyen d’une configuration LSP, de complétions et de plugins ; cette configuration doit être versionnée pour rendre la comparaison reproductible.
- **Visual Studio Code + Codeium** désigne ici l’éditeur graphique et l’extension d’assistance appelée « Codeium » dans la demande. Ce ne sont pas un unique produit nommé « VS Codeium » ; relever les noms et versions exacts avant l’essai.
- **Tailscale** fournit le réseau privé utilisé pour administrer l’EliteDesk en SSH. Le chemin SSH recommandé reste `OpenSSH` transporté dans le Tailnet ; « Tailscale SSH » est un mode distinct et optionnel.

Le choix proposé est complémentaire : Brave pour le navigateur Chromium de travail, Firefox en vérification multi-moteur, Neovim pour le terminal, VS Code + Codeium pour les tâches graphiques où l’assistance IA apporte un bénéfice mesurable, et Tailscale pour l’accès privé. Les mesures et scores sont à remplir après les essais ; aucune performance ne doit être inventée à partir de la configuration matérielle seule.

---

## 1. Comparatif décisionnel

| Outil / rôle | Alternatives | Avantages retenus | Coûts / risques | Benchmark à effectuer | Résultat actuel |
| --- | --- | --- | --- | --- | --- |
| **Brave Browser** — navigateur candidat de développement | Firefox, Chromium/Chrome | Moteur Chromium, outils de développement et protections intégrées de confidentialité ; garder Firefox comme contrôle d’un moteur différent. | Les protections et extensions peuvent modifier le comportement ou les mesures d’une page ; Chromium seul ne couvre pas les différences du moteur Gecko de Firefox. Vérifier les réglages et extensions utilisés. | Même poste, mêmes versions stables, même profil de test, même page et mêmes extensions ; suite navigateur type Speedometer/JetStream, mesure mémoire/CPU sur les pages SAÉ, puis recette fonctionnelle. Répéter au moins trois fois. | Aucun chiffre local ; versions et extensions non inventoriées. |
| **Neovim (`nvim`)** — éditeur CLI | Vim, Emacs, VS Code en terminal/GUI | Adapté au terminal et à SSH, faible dépendance à une interface graphique et utilisable pour des diagnostics distants ; développement local et déploiement versionné restent préférables à l’édition directe en production. | Ne fournit pas à lui seul une expérience IDE complète : LSP, complétion, formatage, débogage et plugins doivent être installés/configurés. Le temps de maintenance de cette configuration compte dans la comparaison. | Mesurer démarrage à froid/chaud, ouverture du dépôt, indexation LSP, recherche, navigation vers définition, complétion, CPU/RAM et temps de configuration sur le même commit et la même machine. | Aucun chiffre local ; version et configuration Neovim non fournies. |
| **VS Code + Codeium** — éditeur graphique et assistant | VS Code sans assistant, VSCodium + extension compatible, Neovim + LSP, autre assistant IA autorisé | Interface intégrée, navigation, extensions, terminal/débogage et suggestions IA dans l’éditeur. Le gain doit être évalué sur des tâches identiques, pas supposé. | Consommation mémoire généralement à mesurer avec l’indexation et extensions ; connexion réseau et dépendance au fournisseur pour les fonctions d’assistance. Vérifier le produit, l’offre, les paramètres de confidentialité, la conservation et l’usage du code transmis avant activation. Ne pas envoyer secrets, données de clients ou clés. | Même dépôt et tâches codées à l’avance : temps de réalisation, corrections nécessaires, erreurs introduites, latence de complétion, CPU/RAM et qualité évaluée à l’aveugle. Comparer extension désactivée/activée ; consigner versions et paramètres. | Aucun essai ; modèle d’extension, versions, politique et droits à confirmer. |
| **Tailscale + OpenSSH** — administration SSH vers le HP EliteDesk | WireGuard auto-géré, autre VPN maillé, SSH public avec redirection de port | Accès privé derrière NAT, MagicDNS et ACL ; permet `ssh`/`scp`/`rsync` sans exposer le port 22 à Internet. Correspond au mode d’accès demandé pour le serveur. | Dépend de l’authentification des appareils, des ACL et du plan de contrôle Tailscale ; le chemin peut être direct ou relayé (DERP), avec latence/débit différents. La connexion Tailnet ne remplace pas les comptes Linux, clés SSH, mises à jour ou sauvegardes. | Depuis un poste autorisé : résolution MagicDNS, `tailscale ping`, succès/temps d’établissement SSH, chemin direct ou relayé, puis `iperf3` limité au Tailnet si un débit réseau est nécessaire. | Non mesuré ; le `fastfetch` fourni ne confirme ni l’état du daemon, ni les ACL, ni la connectivité. |

### Décision de travail

| Besoin | Choix proposé | Pourquoi |
| --- | --- | --- |
| Naviguer et tester le site au quotidien | Brave comme candidat de navigateur de travail | Protections intégrées et moteur Chromium ; garder Firefox pour une vérification de compatibilité distincte, puis confirmer le choix après essai. |
| Éditer depuis le terminal ou en SSH | Neovim | Faible dépendance à une interface graphique et utilisable dans les sessions terminal du serveur ; conserver une configuration maîtrisée. |
| Éditer avec une interface graphique et aide IA | VS Code + Codeium, sous réserve de vérifier ses conditions | Confort IDE et assistance ; ne garder l’extension que si le gain réel et le traitement des données sont acceptables. VS Code sans assistant reste le témoin de comparaison. |
| Administrer le serveur | OpenSSH via Tailscale | Tailscale transporte la session sur le Tailnet ; accès SSH privé, sans ouverture publique de TCP/22. Tailscale SSH peut être évalué séparément. |

Ces choix sont des **décisions initiales à valider**, pas un classement mesuré. Neovim et VS Code peuvent être complémentaires plutôt que concurrents ; Brave et Firefox testent des moteurs différents ; Tailscale répond à un besoin réseau, pas à un besoin d’édition de code.

---

## 2. Protocole d’essai reproductible

### 2.1 Poste, versions et contrôles

Avant chaque essai, consigner la date, le système, le CPU/RAM, l’alimentation, les versions exactes, les extensions et les réglages. Fermer les autres applications lourdes, garder les mêmes fichiers de projet et utiliser un dépôt de test sans secret. Faire un essai d’échauffement puis au moins trois répétitions ; rapporter médiane et dispersion plutôt qu’un meilleur score isolé.

Brave, Neovim et VS Code sont évalués sur le **poste de développement**. L’API n’a pas besoin d’un navigateur ni d’un éditeur graphique installé sur le HP EliteDesk. Le test Tailscale, lui, se fait entre le poste autorisé et le serveur.

### 2.2 Brave / Firefox / Chromium

1. Vérifier le fonctionnement des pages front concernées dans chaque navigateur, notamment connexion, navigation, tableau de bord et appels `/api`.
2. Comparer une suite navigateur comme BrowserBench (Speedometer/JetStream) avec les mêmes versions, conditions, profil propre et extensions contrôlées ; enregistrer la version de la suite.
3. Mesurer mémoire et CPU après ouverture du même jeu d’onglets et pendant le même parcours utilisateur. Relever les protections Brave activées : elles peuvent modifier le chargement de ressources.
4. Une performance élevée dans une suite synthétique ne prouve pas une meilleure expérience du site DataMining ; conserver les résultats applicatifs et synthétiques séparés.

### 2.3 Neovim / VS Code + Codeium

1. Épingler le même commit, le même runtime PHP, les mêmes extensions de langage et les mêmes tâches (par exemple trouver une route, suivre son contrôleur/modèle, corriger un test, lancer une commande de test).
2. Pour Neovim, relever version, plugin manager, plugins, LSP, formatters et état du cache. Pour VS Code, relever version, extensions activées et paramètres de l’assistant ; faire une mesure sans Codeium puis avec.
3. Mesurer le temps d’ouverture et de navigation, CPU/RAM après indexation, latence de complétion, taux de suggestions acceptées et temps nécessaire pour corriger les suggestions erronées.
4. Pour comparer la qualité d’assistance, préparer quelques tâches identiques, noter les modifications nécessaires sans connaître l’outil qui a proposé la solution si possible, puis vérifier les tests et la revue humaine.
5. Ne pas soumettre de code contenant secrets, identifiants, données personnelles ou informations confidentielles à un assistant en ligne. Vérifier les conditions actuelles de l’offre et les réglages de confidentialité de l’extension avant toute utilisation sur un dépôt privé.

### 2.4 Tailscale et SSH

Depuis le poste d’administration, relever `tailscale status`, `tailscale ping <nom-MagicDNS>`, la résolution du nom, la réussite de `ssh utilisateur@<nom-ou-IP-Tailscale>`, le temps d’ouverture et le type de chemin direct/DERP. Si le débit importe, lancer temporairement `iperf3` entre deux appareils du Tailnet et limiter le pare-feu à ce réseau ; ne pas ouvrir son port d’essai sur l’interface publique.

Le débit `iperf3` mesure le réseau, pas la latence de l’API. Pour mesurer l’API, lancer un test HTTP distinct depuis un client autorisé, sur un environnement de préproduction ; voir [`HARDWARE_BENCHMARK_SERVEUR_API.md`](./HARDWARE_BENCHMARK_SERVEUR_API.md).

---

## 3. Tableau de résultats — à remplir après exécution

| Test | Version(s) | Conditions | Mesure(s) | Résultat |
| --- | --- | --- | --- | --- |
| Brave / Firefox / Chromium | À relever | Même poste, profil et suite | Score, p50/p95 si disponible, CPU/RAM, réussite des pages | Non exécuté |
| Neovim / VS Code sans Codeium | À relever | Même commit, LSP et tâches | Ouverture, navigation, CPU/RAM, temps de tâche | Non exécuté |
| VS Code avec Codeium | À relever | Même tâches, réseau et paramètres | Latence, suggestions acceptées, corrections, CPU/RAM | Non exécuté |
| OpenSSH sur Tailnet / Tailscale SSH (optionnel) | À relever | Même client et réseau | Temps SSH, RTT, chemin direct/DERP | Non exécuté |
| Tailscale `iperf3` (si nécessaire) | À relever | Ports autorisés uniquement dans le Tailnet | Débit montant/descendant et RTT | Non exécuté |

Ne pas remplir ces résultats à partir d’une fiche produit, d’une préférence personnelle ou d’un benchmark exécuté sur une autre machine. Les captures d’écran et journaux de sortie peuvent être ajoutés au dépôt après suppression des adresses publiques, identifiants, clés et tokens.

---

## 4. Liens avec les autres benchmarks

- [`BENCHMARKS.md`](./BENCHMARKS.md) — choix de la pile serveur et chiffres externes ; aucun chiffre ne représente un test de ces outils sur le poste utilisateur.
- [`HARDWARE_BENCHMARK_SERVEUR_API.md`](./HARDWARE_BENCHMARK_SERVEUR_API.md) — HP EliteDesk, SSH via Tailscale et tests d’API à exécuter côté serveur.
- [`../../../projet/TAILSCALE.md`](../../../projet/TAILSCALE.md) — guide opérationnel Tailnet, MagicDNS, OpenSSH et mode Tailscale SSH.
- [`../../../projet/README.md`](../../../projet/README.md) — structure et fonctionnement du projet.
