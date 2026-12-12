# Optimisation des ressources : front statique et API sur un seul hôte

> **Projet :** SAÉ S3.01 — Société de Data Mining<br>
> **Date d’analyse :** 11 décembre 2026<br>
> **Nature :** proposition d’architecture, estimation financière transparente et protocole de mesure.<br>
> **État :** proposition **non déployée** ; aucun `Dockerfile`, `Containerfile`, Compose ou Quadlet n’est actuellement livré dans le dépôt.

## Résumé exécutif

Le front du projet est un ensemble de fichiers **HTML, CSS et JavaScript statiques**. Il utilise `fetch()` vers des URL relatives sous `/api`; il n’y a ni rendu serveur du front, ni serveur Node.js nécessaire à son fonctionnement. Un serveur HTTP statique (Apache ou Nginx) peut donc servir le front et faire suivre `/api` vers l’API PHP, **sur la même machine**.

Pour la petite charge de la SAÉ, le modèle cible recommandé est **une seule VM/instance Linux** comprenant :

1. un point d’entrée HTTP(S) qui sert le front statique et route `/api` vers le backend ;
2. un conteneur PHP pour l’API, exécuté sans privilèges inutiles ;
3. MariaDB, sur le même hôte, idéalement dans un réseau de conteneurs privé avec un volume persistant — ou conservée comme service système lors d’une première migration à moindre risque.

Docker ou Podman **ne réduit pas automatiquement** le CPU ou la RAM consommés par l’application : la justification est de partager l’hôte et d’éviter de créer une VM dédiée au simple service statique. Les limites CPU/RAM, l’image et le nombre de processus doivent ensuite être vérifiés sous charge. Les conteneurs partagent le noyau de l’hôte : ce n’est pas le même niveau d’isolation qu’une VM, et une seule VM reste un point de panne unique.

**Précision importante sur l’existant :** le dépôt déploie déjà le front dans `/var/www/sae/front` sur le serveur Apache ; l’API y est exposée sous `/api`. Il n’existe donc pas aujourd’hui de VM de production distincte dédiée au front. L’économie chiffrée plus bas est l’économie **contre-factuelle** d’une VM statique que l’on pourrait être tenté d’ajouter, et non une économie déjà réalisée par rapport au déploiement présent. La VM `sae-client` est le poste navigateur/de démonstration prévu pour les essais ; ce n’est pas un serveur de front à supprimer du dispositif pédagogique.

---

## 1. Périmètre et état constaté dans le dépôt

| Élément | Fait observé | Conséquence pour le déploiement |
| --- | --- | --- |
| Front | `projet/front/` contient des pages HTML, des feuilles CSS et du JavaScript ; les appels de données passent par `assets/js/api.js`. | Les fichiers peuvent être servis directement. Pas de runtime de rendu ni de build Node obligatoire à l’exécution. |
| Adresse de l’API | Les pages définissent `apiBase: '/api'` et le client utilise `credentials: 'same-origin'`. | Servir front et API sur la même origine est le chemin le plus simple : même domaine, même port HTTPS et cookies de session de même origine. |
| Point d’entrée API | `projet/back/public/index.php`; `Request` retire le préfixe `/api` de l’URI avant le routage. | Le reverse proxy doit transmettre le chemin `/api/...` à l’API sans le retirer. |
| Déploiement actuel | `setup-server.sh` définit `/var/www/sae/front` comme `DocumentRoot` et crée `Alias /api /var/www/sae/back/public`. `deploy_front.sh` copie déjà `projet/front/` dans ce document root. | Front et API se trouvent sur le même serveur web/VM ; un front dédié sur une autre VM n’est pas nécessaire. |
| Base de données | Le backend utilise MariaDB/MySQL via PDO et un DSN `mysql:` ; `DB_HOST` peut être configuré par l’environnement. | En conteneurs, configurer `DB_HOST=db` si MariaDB est un service du réseau privé. |
| Écriture sur disque | Les factures PDF vont dans `back/storage/invoices`; PHP gère aussi des sessions serveur. | Factures et base ne doivent pas rester dans la couche éphémère d’un conteneur. Définir séparément si les fichiers de session doivent survivre à un remplacement : volume de sessions dédié ou magasin partagé ; sinon, documenter que les utilisateurs devront se reconnecter après redéploiement. Tester permissions, rotation et nettoyage. |
| Services d’hébergement | La VM serveur installe aussi DNS, mail, SSH/SFTP, sauvegardes et d’autres outils selon le cahier des charges. | Le chiffrage web ci-dessous ne signifie pas que ces fonctions ont été supprimées ou chiffrées. Elles restent à dimensionner si elles sont conservées sur le même hôte. |
| Conteneurisation | Aucun manifeste ou fichier d’image de conteneur n’a été trouvé dans le dépôt. | Les exemples ci-dessous décrivent une cible ; ils n’ont pas été construits, testés ou appliqués à la VM. |

Le modèle VirtualBox documenté réserve actuellement **2 vCPU, 2 Go de RAM et 20 Go de disque** à `sae-server`, et **2 vCPU, 3 Go et 30 Go** à `sae-client`. C’est une configuration de laboratoire, pas un résultat de mesure de charge ni une spécification cloud validée.

### Distinguer les deux machines virtuelles pédagogiques

Le cahier des charges prévoit deux VM, une côté client et une côté serveur. La VM client sert à lancer un navigateur et des outils de recette ; le front web, lui, est hébergé côté serveur. Cette proposition ne retire pas le poste client des tests demandés : elle dit seulement qu’il n’y a pas de raison d’ajouter **une troisième machine** pour servir des fichiers statiques.

---

## 2. Architecture cible recommandée

```text
Navigateur (VM cliente de recette ou poste utilisateur)
              │ HTTPS, même origine
              ▼
┌─────────────────────────────────────────────┐
│ Une VM / instance Linux                     │
│                                             │
│  Nginx ou Apache : TLS + fichiers statiques │
│       ├── /, /offres.html, /assets/...       │
│       └── /api/* ───────────────┐            │
│                                  ▼            │
│  Conteneur API PHP (réseau privé)            │
│       └── PDO ───────────────┐               │
│                              ▼               │
│  MariaDB (réseau privé, volume persistant)   │
│                                             │
│  Données : DB, PDF, sessions (si retenues)  │
└─────────────────────────────────────────────┘
```

Le serveur statique peut rester installé sur l’hôte, ou être un conteneur `edge` sur la même VM. Dans les deux cas, il n’y a qu’un point d’entrée public. Seuls les ports HTTP/HTTPS (et l’administration SSH restreinte) sont exposés ; le port de base de données et le port interne de l’API ne sont pas publiés sur Internet. Si Nginx/Apache reste installé sur l’hôte tandis que l’API est conteneurisée, publier le port API uniquement sur une interface locale (par ex. `127.0.0.1:8080`) et faire suivre vers cette adresse, jamais sur toutes les interfaces par défaut. L’exemple ci-dessous est réservé au cas où le proxy rejoint le réseau privé des conteneurs.

### Exemple de routage Nginx à adapter

Le fragment ci-dessous illustre le principe, ce n’est pas une configuration validée dans ce dépôt. Il suppose que Nginx et le service nommé `api` partagent un réseau de conteneurs, et que `api` est un serveur HTTP (par exemple Apache avec PHP) qui expose le document root `back/public` sur le port 80. Si l’image exécute PHP-FPM seulement, ce `proxy_pass` HTTP ne convient pas : il faut configurer FastCGI ou ajouter un serveur HTTP interne. En production, configurer aussi le virtual host HTTPS, les certificats et les journaux.

```nginx
server {
    listen 80;
    server_name _;
    root /usr/share/nginx/html;
    index index.html;

    location = /api {
        proxy_pass http://api:80;
        proxy_set_header Host $host;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }

    location ^~ /api/ {
        # Pas de suffixe URI après le port : transmettre /api/... sans le supprimer.
        proxy_pass http://api:80;
        proxy_set_header Host $host;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }

    location / {
        try_files $uri $uri/ =404;
    }
}
```

Le détail du `proxy_pass` est important : le routeur du projet reçoit `/api/offers`, puis `Request` enlève `/api` et cherche `/offers`. Si le proxy enlève lui-même le préfixe, la transformation d’URI ne correspond plus au contrat existant. Nginx documente la différence entre un `proxy_pass` avec URI et sans URI [14]. Avec Apache, le même objectif peut être atteint en remplaçant l’alias actuel par une règle de proxy adaptée ; le chemin doit être testé sur `/api/offers`, `/api/csrf` et les routes avec identifiant.

### Répartition des services

| Service | Exposition | Persistance | Recommandation |
| --- | --- | --- | --- |
| `edge` — Nginx/Apache | Ports 80/443 publics, SSH restreint côté hôte | Front en lecture seule ; certificats et journaux gérés explicitement | TLS en entrée ; servir `projet/front` ; transmettre `/api` à l’API. |
| `api` — PHP sans framework | Uniquement réseau privé entre `edge`, API et DB | Code dans l’image, en lecture seule ; volume d’écriture limité aux factures, aux sessions si elles doivent survivre à un remplacement et aux fichiers temporaires nécessaires | Image construite depuis le dépôt ; extensions PDO MySQL requises ; utilisateur non-root lorsque l’image/configuration le permettent ; vérification de santé. |
| `db` — MariaDB | Réseau privé API↔DB ; aucun `ports: 3306:3306` public | Volume dédié, sauvegardes hors du cycle de vie du conteneur | Compte applicatif à privilèges minimaux ; `DB_HOST=db`; schéma importé/migré explicitement. |
| `sae-client` — recette | Réseau de laboratoire ou VPN | Non concerné | Peut rester une VM cliente distincte selon les objectifs pédagogiques. |

Le déploiement actuel contient un fallback vers des valeurs de démonstration pour `DB_PASS` et `APP_KEY`, et `config.php` renvoie `Access-Control-Allow-Origin: *`. Avant une exposition réelle, supprimer les secrets de repli, charger les secrets depuis un mécanisme protégé et supprimer l’en-tête CORS générique si le front est servi sur la même origine. CORS ne remplace pas un contrôle CSRF ; pour une intégration cross-origin ultérieure, définir une liste exacte d’origines de confiance et vérifier les requêtes mutatives.

**Attention au TLS derrière le proxy :** `Auth::start()` décide actuellement d’ajouter l’attribut `Secure` au cookie en testant `$_SERVER['HTTPS']` ou le port `443`. Si TLS se termine sur `edge` et que le proxy parle HTTP à l’API, PHP peut donc croire que la requête n’est pas HTTPS malgré `X-Forwarded-Proto: https`. Il faut adapter la confiance proxy de façon explicite (uniquement le proxy contrôlé), sans faire confiance à un en-tête envoyé directement par un client, puis vérifier les attributs du cookie dans le navigateur et dans les tests.

> **Limite sur le provisioning :** `Provisionner.php` simule actuellement les commandes système ; l’appel à `shell_exec` est commenté. Le conteneur API n’a donc pas besoin du socket Docker/Podman, d’un mode `privileged` ou d’un accès root à l’hôte. Si le provisioning réel est développé, le traiter comme un service/worker séparé avec commandes explicitement autorisées, et non en donnant l’accès au daemon de conteneurs à l’API web.

---

## 3. Docker ou Podman : choix d’exploitation

Les deux solutions peuvent faire tourner plusieurs services sur **le même** hôte sans ajouter de VM. Docker Compose offre un fichier de services et des contrôles de santé ; Podman est daemonless, peut s’exécuter rootless et se gère proprement comme service système avec Quadlet. Ce projet n’a pas besoin de Kubernetes ou d’un orchestrateur multi-hôtes pour trois services sur une seule VM.

| Aspect | Docker Engine + Compose | Podman + Quadlet |
| --- | --- | --- |
| Démarrage | `docker compose up -d` après validation de la configuration. | Fichiers `.container`, `.network`, `.volume` gérés par systemd/Quadlet. |
| Sécurité d’exécution | Préférer rootless si compatible ; sinon limiter strictement les utilisateurs ayant accès au socket rootful. | Le mode rootless convient bien à une petite VM et évite le daemon Docker central ; vérifier le mapping UID/GID et les permissions des volumes. |
| Limites CPU/RAM | Configurer cgroups/limites de ressources et **vérifier qu’elles sont réellement actives**. En rootless, Docker indique que les limites cgroup nécessitent une configuration compatible, notamment cgroup v2/systemd. | Utiliser cgroup v2 et les options Quadlet/systemd correspondantes ; vérifier le comportement sur la distribution cible. |
| Ports privilégiés | Le mode rootless peut imposer des précautions pour publier les ports <1024. | Même prudence pour le bind de ports privilégiés en rootless. Le serveur HTTP public peut rester sur l’hôte et relayer vers un port non privilégié local. |
| Démarrage après reboot | Service Docker et politique de redémarrage ; contrôler l’état après reboot. | Quadlet génère des unités systemd et permet de les démarrer au boot. |

**Choix pratique :** si l’équipe connaît déjà Docker, Docker Compose est le chemin de prise en main le plus court ; si la VM est Debian et l’équipe maîtrise systemd, Podman rootless avec Quadlet est un choix cohérent pour ne pas faire tourner un daemon applicatif root. Le choix ne change ni le code PHP ni l’interdiction des frameworks.

### Règles d’image et données minimales

- Utiliser une image PHP officielle/fiable, une version maintenue, et verrouiller la version d’image (en production, idéalement le digest). Ne pas construire sur `latest`.
- Construire une image petite et reproductible ; exclure `.git`, tests non nécessaires, fichiers secrets, dumps SQL et artefacts de développement du contexte d’image.
- Reconstituer puis redéployer l’image pour appliquer les correctifs : un conteneur déjà démarré ne reçoit pas magiquement les correctifs PHP ou OS.
- Ne pas utiliser `--privileged`, ne pas monter `/var/run/docker.sock`/le socket Podman dans l’API, ne pas donner `hostNetwork`/PID hôte et ne pas publier la base.
- Exécuter l’API avec le moins de privilèges possible ; système de fichiers racine en lecture seule si l’application le permet, volumes/tmpfs uniquement pour les chemins qui doivent écrire, capabilities supprimées sauf besoin démontré.
- Les identifiants en Compose ne doivent pas être des valeurs réelles versionnées. Les secrets Compose basés sur fichiers sont des montages de fichiers protégés sur l’hôte, pas un coffre chiffré automatique. Protéger leur source, la sortir de Git et documenter la rotation.
- MariaDB et les PDF doivent survivre au remplacement du conteneur. Un volume persistant **n’est pas à lui seul une sauvegarde** ; tester la restauration.
- Définir `healthcheck` pour MariaDB et l’API et faire attendre les dépendances sur l’état `healthy` lorsque pris en charge. Un simple ordre `depends_on` ne signifie pas forcément que la base accepte déjà les connexions.

---

## 4. Hypothèses de ressources et protocole de validation

Les conteneurs améliorent la reproductibilité et permettent d’appliquer des limites, mais ils ne réduisent pas de façon certaine le temps CPU d’une requête donnée. Le front statique a peu de charge de calcul ; l’API, MariaDB, le nombre de requêtes simultanées et les services d’hébergement détermineront l’usage principal.

### Dimensionnement à vérifier

Le serveur VirtualBox documenté a 2 vCPU, 2 Go de RAM et 20 Go de disque. C’est un **point de départ d’essai**, pas une capacité garantie. Garder une marge pour Debian, journaux, mises à jour, sauvegardes et les services BIND/Postfix/Dovecot si ceux-ci restent sur cette VM. La somme des limites des conteneurs doit tenir dans la mémoire utilisable de l’hôte ; ne pas allouer les 2 Go complets à l’API et à MariaDB.

Avant de figer les limites, mesurer au minimum :

- mémoire résidente et pic de mémoire de chaque service (`docker stats`/`podman stats`, `systemd-cgtop`) ;
- CPU, I/O disque, espace des images/logs, connexions MariaDB et erreurs HTTP ;
- latence p50/p95/p99, débit et taux d’erreur sur les mêmes routes ;
- taille quotidienne de la base, des PDF et des données qui changent dans les sauvegardes.

### Protocole de test proposé — pas encore exécuté

1. Exporter la version du code, les versions PHP/MariaDB/serveur web et les limites CPU/RAM ; utiliser le même jeu de données de démonstration.
2. Comparer sur la même VM et la même configuration un run de référence (front statique + API + DB selon le déploiement actuel) à un run conteneurisé ; ne pas comparer simultanément des hôtes, hyperviseurs ou bases différents.
3. Couvrir au moins `GET /api/offers`, un parcours d’authentification/session et une commande avec provisioning simulé, en gardant le même comportement métier.
4. Utiliser un outil de charge tel que k6, choisir les niveaux de charge à partir du trafic attendu et répéter les runs ; publier les scripts, seuils et configurations.
5. Enregistrer latences p50/p95/p99, req/s, erreurs, CPU/RAM, I/O et requêtes SQL ; préciser les essais à froid/chaud. Les seuils d’acceptation doivent venir des besoins de service, pas être présentés comme des résultats.
6. Vérifier également le redémarrage après reboot, la restauration MariaDB/PDF, le comportement quand MariaDB est indisponible et l’accès réseau externe (seuls les ports attendus).

À la date de rédaction, **aucune mesure Docker/Podman, de charge ou de gain RAM/CPU n’a été exécutée** pour ce dépôt. Le chiffrage qui suit est un modèle tarifaire, pas un benchmark de performance.

---

## 5. Benchmark financier reproductible (exemple Scaleway Paris)

### Ce que ce chiffrage répond — et ne répond pas

Il compare le coût marginal d’un serveur statique supplémentaire à une architecture sur une VM déjà utilisée pour l’API et MariaDB. Il ne prétend pas chiffrer une facture réelle de l’IUT, ni le coût total d’une VM locale VirtualBox. Le calcul utilise la liste tarifaire publique de Scaleway pour la zone Paris, prix hors taxes, en supposant 24/7 et **730 heures par mois**. Les instances incluent le trafic sortant et IPv6 selon la page tarifaire, mais pas le stockage ni l’IPv4 publique attachée. La page précise que les tarifs peuvent évoluer ; un ajustement ciblé de certains tarifs est annoncé pour le **1er janvier 2027**.

### Scénarios

- **Scénario A — un hôte :** une instance DEV1-S (2 vCPU, 2 Go RAM), un volume système Block Storage 5K de 20 Go, une IPv4 publique, plus une copie indicative de 20 Go dans Object Storage Standard One Zone. La copie Object Storage est une hypothèse séparée et n’existe pas dans la configuration actuelle.
- **Scénario B — hôte supplémentaire pour le front :** le scénario A, plus une petite instance STARDUST1-S (1 vCPU, 1 Go RAM) pour servir les fichiers statiques, un volume système minimal de 10 Go et une deuxième IPv4. La documentation Scaleway demande au moins 10 Go pour le volume système.

Les profils STARDUST1-S et DEV1-S sont des **hypothèses de budget** ; leur capacité n’a pas été validée par un test du projet. Un serveur statique sans base peut être très petit, mais son dimensionnement final dépend du nombre d’accès, de TLS, du cache et des objectifs de disponibilité. Dans ce modèle, ne pas ajouter l’hôte statique évite de réserver une VM de 1 vCPU, 1 Go de RAM et 10 Go de volume, plus une adresse IP. Ce sont des ressources provisionnées par hypothèse, pas une mesure de CPU/RAM consommés par le front ni une économie de ressources observée.

### Tarifs et calculs

| Poste | Hypothèse | Tarif pris pour le calcul | Coût mensuel estimé HT |
| --- | --- | ---: | ---: |
| VM API + base | DEV1-S, 2 vCPU / 2 Go | 0,008976 €/h avant le 01/01/2027 ; 0,010008 €/h ensuite | 6,55 € ; puis 7,31 € |
| Volume API + base | 20 Go Block Storage 5K | 0,000130 €/Go/h × 20 × 730 | 1,90 € |
| IPv4 VM principale | 1 IPv4 publique facturable ; sensibilité 0,004–0,005 €/h | 730 h × tarif IP | 2,92–3,65 € |
| Copie externe indicative | 20 Go Object Storage Standard One Zone | 0,00803 €/Go/mois × 20 | 0,16 € |
| **Scénario A — total** | **Une seule VM** | Somme des tarifs non arrondis | **11,53–12,26 € ; puis 12,28–13,01 €** |
| VM statique facultative | STARDUST1-S, 1 vCPU / 1 Go | 0,0006 €/h avant le 01/01/2027 ; 0,000669 €/h ensuite | 0,44 € ; puis 0,49 € |
| Volume statique facultatif | 10 Go Block Storage 5K | 0,000130 €/Go/h × 10 × 730 | 0,95 € |
| IPv4 front facultative | Deuxième IPv4 publique facturable ; sensibilité 0,004–0,005 €/h | 730 h × tarif IP | 2,92–3,65 € |
| **Surcoût VM statique** | **Ajout au scénario A** | Somme des tarifs non arrondis | **4,31–5,04 €/mois ; puis 4,36–5,09 €/mois** |
| **Scénario B — total** | **Deux VM** | Scénario A + VM statique | **15,84–17,30 € ; puis 16,64–18,10 €** |

Avec les taux horaires non arrondis, ne pas recalculer l’économie annuelle à partir des cellules arrondies :

- au tarif en vigueur avant le changement annoncé : le surcoût de l’hôte statique est `4,307–5,037 €/mois × 12`, soit **environ 51,68–60,44 € HT/an** évités ;
- aux tarifs DEV1-S/STARDUST1-S annoncés pour le 1er janvier 2027 : `4,35737–5,08737 €/mois × 12`, soit **environ 52,29–61,05 € HT/an** évités.

L’intervalle provient de l’écart entre 0,004 €/h (tarif de flexible IP rapporté par une FAQ Scaleway consultée) et 0,005 €/h (ligne « Additional IP » de la grille réseau actuelle). Le chiffrage principal retient la borne haute 0,005 €/h ; il faut confirmer le type d’adresse et le tarif final dans le panier. Le surcoût représente environ **26–29 %** du scénario à deux VM selon la période tarifaire et le prix IP. Tous les montants sont hors taxes ; ils ne comprennent ni TVA, ni domaine, ni coûts de main-d’œuvre, ni services managés, ni Load Balancer, ni licences de support. Le calcul conserve les tarifs de stockage et d’IPv4 affichés à la date de référence ; les vérifier avant commande. Si l’on retire la copie Object Storage indicative des deux scénarios, chacun baisse d’environ 0,16 €/mois et le surcoût évité d’une VM statique reste le même.

### Durée des sauvegardes : poste non assimilable à une copie de 20 Go

Le volume Object Storage de 20 Go ci-dessus coûte environ 0,16 €/mois et ne représente qu’une copie unique de 20 Go. **Il ne constitue pas une estimation complète de 180 jours de versions.** Le script serveur du dépôt crée des sauvegardes journalières `rsync --link-dest`, conserve les répertoires pendant 180 jours et ajoute chaque jour un dump MariaDB compressé. L’espace réel dépend donc des fichiers ajoutés/modifiés, de la taille des dumps, de la compression et de la rétention.

Le script sauvegarde `/var/www/sae/` avec `rsync --link-dest`, puis écrit le dump compressé `datamining.sql.gz` dans le snapshot **après** le rsync. Les fichiers inchangés peuvent donc être des liens physiques entre snapshots, mais chaque dump quotidien est une nouvelle copie. Pour un exemple transparent, définissons `F₀` comme les fichiers initiaux (hors dumps), `d` comme les Go/jour de fichiers nouveaux ou modifiés après déduplication par lien, et `b` comme la taille compressée du dump MariaDB quotidien :

`stockage retenu sur 180 jours ≈ F₀ + 180 × (d + b) Go`

`coût objet mensuel indicatif ≈ stockage retenu × 0,00803 €/Go/mois`

| Hypothèse illustrative | Paramètres | Stockage retenu | Object Storage indicatif |
| --- | --- | ---: | ---: |
| Copie unique, sans historique (comparaison seulement) | `F₀=20 Go`, pas de snapshots | 20 Go | 0,16 €/mois |
| Modifications de 0,1 Go/jour et dump compressé de 0,1 Go/jour | `F₀=20`, `d=0,1`, `b=0,1` | 56 Go | 0,45 €/mois |
| Sensibilité : 1 Go/jour de fichiers modifiés et 1 Go/jour de dump | `F₀=20`, `d=1`, `b=1` | 380 Go | 3,05 €/mois |
| Borne haute simplifiée : 20 Go de données renouvelés et dump de 20 Go chaque jour | `F₀=20`, `d=20`, `b=20` | 7 220 Go | 57,98 €/mois |

Ces valeurs ne sont **pas** un devis ni une mesure des données réelles de la SAÉ. Le dump réel peut être beaucoup plus petit ou plus grand que ces hypothèses ; la taille varie avec le contenu, la compression et les changements. Mesurer chaque jour la taille des dumps et le volume de fichiers non réutilisés, puis décider si la cible est un miroir, une rétention versionnée ou une sauvegarde hors site. Object Storage One Zone n’est pas une copie multi-zone. Les 75 premiers Go d’egress mensuels Object Storage sont annoncés gratuits, puis 0,01 €/Go/mois selon la page tarifaire ; le trafic de l’instance est traité séparément dans la grille Scaleway.

### Coût local et coût cloud ne sont pas interchangeables

- **VirtualBox sur un poste déjà disponible :** aucune ligne de facture cloud n’est induite par la VM locale, mais cela ne rend pas le coût total nul. L’achat/amortissement du PC, l’électricité, l’occupation disque et le temps d’administration ne sont pas calculés faute de données.
- **Serveur d’enseignement de l’IUT :** aucun tarif interne n’est connu dans le dépôt ; ne pas lui attribuer un prix public cloud.
- **Cloud :** les chiffres ci-dessus sont un exemple de budget public précis pour Paris, pas le fournisseur imposé au projet.
- **Application actuelle :** elle sert déjà les fichiers du front sur le serveur Apache de la VM serveur. Dans l’état présent, l’ajout d’une seconde VM de front n’est pas une dépense observée ; l’économie réellement réalisée en la supprimant est donc **0 €** tant qu’aucune telle VM n’est créée.

---

## 6. Maintenance et main-d’œuvre : comment chiffrer honnêtement

Une VM de moins signifie potentiellement un OS de moins à mettre à jour, surveiller et sauvegarder : mises à jour de sécurité, espace disque/logs, certificats, SSH, pare-feu, métriques, alertes, déploiement et procédure de restauration. Cela réduit le nombre de cibles d’exploitation, mais **ne prouve pas une baisse nette du temps humain** : avec des conteneurs apparaissent la construction/promotion d’images, la veille des images de base, le runtime, les volumes, les secrets et la validation des redémarrages.

Aucun relevé de temps par tâche n’existe dans le dépôt. Le calcul défendable est donc un modèle à compléter, pas une promesse de réduction de main-d’œuvre :

```text
Heures nettes économisées/an =
    heures annuelles d’exploitation de la VM statique évitées
  - heures nouvelles de build, scan, mise à jour et validation des conteneurs
  - heures ponctuelles de migration / 12 (si amorties sur un an)

Économie financière annuelle = économies d’infrastructure
  + heures nettes économisées × coût horaire chargé validé par l’organisation
```

Sensibilité purement arithmétique (pas une mesure de l’équipe) : supprimer 10, 30 ou 60 minutes d’administration distincte par mois représente respectivement **2, 6 ou 12 heures par an**. Pour convertir en euros, l’équipe doit fournir son propre coût horaire chargé. Mesurer séparément, pendant au moins un cycle de mise à jour, le temps de patch, vérification TLS, contrôle des sauvegardes, déploiement/retour arrière et gestion d’incident ; comparer ce temps au cycle de mise à jour des images. Ne pas annoncer « moins de main-d’œuvre » avant ce relevé.

---

## 7. Sécurité et maintenance : garde-fous avant migration

| Domaine | Décision ou contrôle requis | Vérification à consigner |
| --- | --- | --- |
| Réseau | N’exposer que le proxy HTTP(S) ; ne pas publier les ports de l’API ou de MariaDB ; réseau DB privé. | Scan de ports externe et inspection des ports réellement publiés par Docker/Podman. |
| CORS / CSRF | Le front et l’API partagent une origine ; supprimer `Access-Control-Allow-Origin: *` en production. Conserver la validation CSRF sur les mutations ; CORS n’est pas une protection CSRF. | Vérifier qu’un POST/DELETE sans token valide est rejeté, et que le cookie/session a les attributs attendus. |
| TLS derrière proxy | Si TLS se termine à l’edge, ne faire confiance à `X-Forwarded-Proto` que depuis le proxy contrôlé ; `Auth::start()` teste actuellement `HTTPS`/port 443 côté PHP. | En HTTPS, vérifier effectivement `Secure`, `HttpOnly` et `SameSite` sur le cookie ; tester également qu’un en-tête forgé depuis Internet ne change pas la décision. |
| Secrets | Retirer les mots de passe/clés de repli de `config.php`; injecter les secrets hors du dépôt et hors de l’image. | Recherche des secrets dans l’image, les logs, `docker inspect`/config runtime et l’historique Git. |
| Privilèges | API non-root, pas de `privileged`, pas de socket Docker/Podman, capabilities minimales, seccomp/AppArmor/SELinux actifs si disponibles. | `id` dans le conteneur, inspection des montages/capabilities et revue des utilisateurs autorisés au runtime. |
| Ressources | Limiter mémoire/CPU/PID quand cgroups les appliquent, sans sous-dimensionner PHP ou MariaDB. | Déclencher un test de consommation et constater que les limites remontées par le runtime sont effectives. |
| Écritures | Code en lecture seule ; autoriser seulement les emplacements nécessaires aux sessions temporaires et PDF. | Tester login, logout, création/téléchargement de facture après remplacement du conteneur. |
| Données | Volume persistant, dump base et copie hors du cycle de vie du conteneur ; restaurer dans un environnement propre. | Procès-verbal de restauration, durée, intégrité des PDF et contrôles SQL. |
| Images | Base officielle et version maîtrisée ; scanner, reconstruire et redéployer les correctifs. Un conteneur lancé n’est pas mis à jour par la seule mise à jour du registre. | Inventaire des digests, date de build, rapport de scan, résultat de la recette. |
| PHP / dépendances | Choisir une branche PHP encore supportée et fixer les versions/extensions. | Vérifier la version du CLI **et** du SAPI web, ainsi que la matrice du projet et des dépendances. |
| Provisioning | Ne pas confier l’accès système/daemon à l’API HTTP. Le code actuel simule ce provisioning. | Si un worker réel est ajouté, l’auditer séparément et limiter ses commandes à une liste explicite. |
| Disponibilité | Une seule VM n’est pas de la haute disponibilité ; panne hôte = indisponibilité front/API/DB. | Définir le RTO/RPO attendu et tester la restauration avant de présenter cette architecture comme production résiliente. |

La note [`projet/SECURITE_CYBERSECURITE.md`](../../../projet/SECURITE_CYBERSECURITE.md) reste la référence pour distinguer le code de sécurité observé, les tests écrits, les résultats consignés et les scénarios non exécutés. Ce document d’infrastructure n’ajoute aucun résultat d’audit ou de test qui n’a pas été obtenu.

---

## 8. Plan de mise en œuvre à faible risque

1. **Garder une sauvegarde vérifiable** de MariaDB, factures, fichiers de configuration et déploiement actuel ; faire un test de restauration.
2. **Préparer l’image PHP** avec les extensions effectivement requises (au minimum `pdo_mysql`) et un document root limité à `projet/back/public`. Le chemin TCPDF doit être rendu reproductible : le code le cherche dans `vendor/`, tandis que le dépôt ne contient pas de `composer.json`/`composer.lock` versionné au moment de l’analyse.
3. **Externaliser la configuration** : supprimer les valeurs de démonstration, documenter `DB_HOST`, `DB_NAME`, `DB_USER`, `DB_PASS`, `APP_KEY`, `APP_DEBUG`; implémenter la lecture de fichiers secrets si retenue — la configuration PHP actuelle ne lit pas encore les secrets montés automatiquement.
4. **Déployer l’edge et l’API en préproduction** sur le même hôte ; vérifier que `/api/...` garde son préfixe jusqu’à `Request`, que le front fonctionne en HTTPS même origine, que le cookie de session garde `Secure` derrière le proxy (sans faire confiance aux en-têtes clients), et que les en-têtes CORS ne sont plus wildcard.
5. **Migrer la base** avec un compte à privilèges minimaux et un volume persistant ; ne jamais supprimer le volume lors d’un rollback (`down -v` effacerait la donnée persistante de Compose).
6. **Exécuter tests automatiques et recette manuelle** dans un environnement ayant PHP, MariaDB et les extensions requis ; conserver les rapports et signaler les scénarios non exécutés.
7. **Comparer métriques et temps d’exploitation** selon les protocoles ci-dessus ; décider de conserver le dimensionnement actuel ou de le réduire seulement après ces résultats.
8. **Cutover réversible** : publier une image versionnée, conserver l’ancien déploiement jusqu’à vérification des parcours et planifier le retour arrière.

---

## 9. Sources

### Dépôt et preuves locales

- [`projet/front/`](../../../projet/front) — pages HTML/CSS/JS et client `fetch` ; `apiBase` relatif `/api`.
- [`projet/back/public/index.php`](../../../projet/back/public/index.php) — point d’entrée API.
- [`projet/back/app/Core/Request.php`](../../../projet/back/app/Core/Request.php) — retrait du préfixe `/api`.
- [`projet/back/config/config.php`](../../../projet/back/config/config.php) — configuration, valeurs de repli et en-têtes CORS actuels.
- [`projet/back/app/Core/Database.php`](../../../projet/back/app/Core/Database.php) — DSN PDO MySQL/MariaDB.
- [`projet/back/app/Services/Provisionner.php`](../../../projet/back/app/Services/Provisionner.php) — provisioning actuel simulé.
- [`cahier-des-charges/scripts/setup-server.sh`](../../scripts/setup-server.sh) — `DocumentRoot`, `Alias /api`, MariaDB, pare-feu, sauvegarde `rsync --link-dest` et rétention 180 jours.
- [`cahier-des-charges/docs/ARCHITECTURE.md`](../ARCHITECTURE.md) — VM de laboratoire et composants.
- [`projet/SECURITE_CYBERSECURITE.md`](../../../projet/SECURITE_CYBERSECURITE.md) — preuves et limites de l’état de sécurité.

### Tarifs officiels utilisés

1. Scaleway, [Virtual Instances Pricing — Paris](https://www.scaleway.com/en/pricing/virtual-instances/) : DEV1-S, STARDUST1-S, prix horaires, egress/IPv6 inclus, stockage et IPv4 attachée facturés séparément ; tarifs affichés hors taxes.
2. Scaleway, [Storage Pricing — Paris](https://www.scaleway.com/en/pricing/storage/) : Block Storage 5K à 0,000130 €/Go/heure ; Object Storage Standard One Zone à 0,00803 €/Go/mois ; 75 Go/mois d’egress objet gratuits puis 0,01 €/Go/mois ; tarifs hors taxes.
3. Scaleway, [Network Pricing](https://www.scaleway.com/en/pricing/network/) : ligne « Additional IP address » à 0,005 €/heure ; Private Networks gratuits selon la grille consultée. Une [FAQ Instances](https://www.scaleway.com/en/docs/instances/faq/) précédemment consultée indiquait 0,004 €/h pour une flexible IP ; les montants publiés ne sont pas parfaitement alignés, et la FAQ actuelle renvoie à la grille. Le modèle présente donc la plage 0,004–0,005 €/h et retient 0,005 €/h pour son total haut.
4. Scaleway, [tarifs ciblés annoncés pour le 1er janvier 2027](https://www.scaleway.com/en/blog/navigating-the-hardware-supercycle-and-impact-on-scaleway-pricing/) : DEV1-S 0,008976 → 0,010008 €/h ; STARDUST1-S 0,0006 → 0,000669 €/h.
5. Scaleway, [Instances Quickstart](https://www.scaleway.com/en/docs/instances/quickstart/) : volume système d’au moins 10 Go.
6. Scaleway, [Block Storage FAQ](https://www.scaleway.com/en/docs/block-storage/faq/) et [understanding Instance pricing](https://www.scaleway.com/en/docs/instances/reference-content/understanding-instance-pricing/) : stockage facturé séparément selon la capacité allouée ; IP et volume peuvent continuer à être facturés lors de l’arrêt.

### Documentation technique et sécurité

7. Docker, [What is a container?](https://docs.docker.com/learn/content/what-is-a-container/) — processus isolés, kernel partagé, comparaison avec l’isolation VM.
8. Docker, [Engine security](https://docs.docker.com/engine/security/) et [Rootless mode](https://docs.docker.com/engine/security/rootless/) — surface d’attaque du daemon, mode rootless, prerequisites et cgroups.
9. Docker, [Compose secrets](https://docs.docker.com/compose/how-tos/use-secrets/) — secrets montés fichier par fichier, accès par service ; un secret fichier local n’est pas en soi un coffre chiffré.
10. Docker, [Compose startup order/healthchecks](https://docs.docker.com/compose/how-tos/startup-order/) et [resource limits](https://docs.docker.com/reference/compose-file/deploy/) — dépendances saines et limites CPU/RAM/PID.
11. Docker, [Build best practices](https://docs.docker.com/build/building/best-practices/) — images minimales/de confiance, rebuilds, exclusion `.dockerignore` et images éphémères.
12. Podman, [documentation de la commande](https://docs.podman.io/en/latest/markdown/podman.1.html) et [systemd/Quadlet](https://docs.podman.io/en/latest/markdown/podman-systemd.unit.5.html) — exécution rootless, gestion par systemd, cgroup v2.
13. OWASP, [Docker Security Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Docker_Security_Cheat_Sheet.html) — mise à jour hôte/runtime/images, éviter socket/`privileged`, exécution non-root, moindres privilèges et scanning.
14. Nginx, [ngx_http_proxy_module — `proxy_pass`](https://nginx.org/en/docs/http/ngx_http_proxy_module.html) — transformation ou préservation de l’URI du client.
15. Grafana k6, [API load testing](https://grafana.com/docs/k6/latest/testing-guides/api-load-testing/) et [thresholds](https://grafana.com/docs/k6/latest/using-k6/thresholds/) — profils de charge et critères de réussite explicites.
16. OWASP, [CSRF Prevention Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.html) et [HTTP Headers Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/HTTP_Headers_Cheat_Sheet.html) — contrôles CSRF et configuration des en-têtes.
quest_Forgery_Prevention_Cheat_Sheet.html) et [HTTP Headers Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/HTTP_Headers_Cheat_Sheet.html) — contrôles CSRF et configuration des en-têtes.
