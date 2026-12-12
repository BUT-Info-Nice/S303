# Serveur API — matériel, accès Tailscale et benchmark des choix logiciels

> **Projet :** SAÉ S3.01 — Société de Data Mining<br>
> **Date de rédaction :** 11 décembre 2026<br>
> **Source de l’inventaire :** sortie `fastfetch` fournie par le propriétaire de la machine ; date d’exécution non précisée.<br>
> **Statut :** profil matériel relevé et comparaison décisionnelle ; **aucun benchmark de charge n’a été exécuté sur ce serveur**.

## Synthèse

Le serveur prévu pour l’API est un **HP EliteDesk 805 G6 Desktop Mini**, déjà sous **Debian GNU/Linux 13 (Trixie)**. La sortie fournie indique 8 processeurs logiques, environ 15 Gio de mémoire et trois points de montage affichés (`/`, `/home`, `/srv`). Cette machine paraît adaptée à un déploiement pédagogique ou à une API de faible à moyenne charge, mais le relevé `fastfetch` n’est pas un test de performance et ne permet pas de garantir un nombre d’utilisateurs, un débit ou une disponibilité.

La pile initiale recommandée reste proche du dépôt : **Apache + PHP + MariaDB**, avec sauvegardes et administration système. Pour administrer la machine, la connexion **SSH passera par le Tailnet Tailscale**. L’interface LAN donnée par `fastfetch` n’est pas l’adresse d’accès distant à utiliser. Le port SSH ne doit pas être publié directement sur Internet.

Les chiffres de comparatifs logiciels ci-dessous sont des résultats externes déjà compilés dans [`BENCHMARKS.md`](BENCHMARKS.md). Ils proviennent d’autres machines et charges : ils ne prédisent pas les performances de l’EliteDesk. Les mesures propres à ce serveur restent à faire.

---

## 1. Inventaire matériel communiqué

| Élément | Valeur relevée | Lecture / réserve |
| --- | --- | --- |
| Constructeur / modèle | HP EliteDesk 805 G6 Desktop Mini PC (SBKPFV3) | Mini-PC utilisé comme hôte physique envisagé pour l’API. |
| Système | Debian GNU/Linux 13 (Trixie), x86_64 | L’hôte réel diffère des VM Debian 12 décrites dans les documents de laboratoire. |
| Noyau | Linux `6.12.96+deb13-amd64` | Version rapportée par `fastfetch`; vérifier `uname -a` avant un déploiement. |
| Processeur | AMD Ryzen 3 PRO 4350GE ; `fastfetch` affiche **8** processeurs logiques et `4.11 GHz` au moment du relevé | La fréquence varie avec la charge, la température et la politique d’énergie ; ce n’est pas une fréquence garantie. Vérifier la topologie avec `lscpu`. |
| Mémoire vive | `4.79 / 14.94 GiB` utilisés (32 %) au relevé | Environ 10.15 GiB n’étaient pas comptabilisés comme utilisés dans cet affichage ; la mémoire réellement disponible doit être vérifiée via `MemAvailable` avec `free -h` avant de dimensionner. |
| Swap | `268 KiB / 3.73 GiB` utilisés | Pas de pression swap visible au moment du relevé ; cela ne garantit pas le comportement en charge. |
| `/` | `24.24 / 72.78 GiB` utilisés | Environ 48.54 GiB libres selon le relevé. |
| `/home` | `18.21 / 361.58 GiB` utilisés | Grand espace disponible, mais le relevé ne dit pas si ce volume convient aux données serveur ou s’il s’agit d’un disque distinct. |
| `/srv` | `2.02 / 18.16 GiB` utilisés | Environ 16.14 GiB libres au relevé ; capacité à surveiller si les données ou les sauvegardes locales y sont placées. |
| Réseau | Interface `eno1`; une adresse privée LAN était affichée | L’adresse LAN n’est pas recopiée ici. Elle ne doit pas servir d’adresse SSH hors du réseau local ; utiliser MagicDNS ou l’IP Tailscale. |
| GPU | AMD Radeon Vega intégrée | Pas de rôle attendu pour une API PHP/SQL ; elle n’entre pas dans le dimensionnement applicatif. |
| Uptime / paquets | `35 jours, 1 h, 56 min`; `1518` paquets | Instantané seulement : ni preuve de disponibilité contractuelle, ni mesure de performance. |

### Ce que l’inventaire ne permet pas de conclure

`fastfetch` ne fournit pas la version installée d’Apache, PHP, MariaDB ou Tailscale, le type de stockage, les températures, les limites de puissance, l’état SMART, la charge moyenne, les connexions simultanées ni les performances de l’API. Les valeurs ci-dessus sont donc un **inventaire rapporté**, pas une inspection directe du serveur par cet audit.

Avant de déplacer des données, vérifier les montages et les disques avec `lsblk -f`, `findmnt`, `df -hT` et `smartctl` si disponible. Ne pas déduire que `/home` et `/srv` correspondent à des disques indépendants, ni considérer `/srv` comme une sauvegarde simplement parce qu’il s’agit d’un autre chemin.

---

## 2. Rôle visé et compatibilité avec le dépôt

Le backend livré est une API PHP avec routes déclarées dans [`projet/back/public/index.php`](../../../projet/back/public/index.php), modèles PDO et schéma MariaDB/MySQL dans [`projet/back/config/database.sql`](../../../projet/back/config/database.sql). Le script serveur actuel installe notamment Apache, `libapache2-mod-php`, PHP, MariaDB, phpMyAdmin, BIND, Postfix, Dovecot et `rsync` ([`setup-server.sh`](../../scripts/setup-server.sh)). Cette liste décrit le profil pédagogique du dépôt ; elle ne prouve pas que tous ces services sont présents ou nécessaires sur l’EliteDesk.

**Important avant installation :** les scripts/preseeds du dépôt ciblent des VM Debian 12 et configurent notamment le nom `sae-server`, des interfaces réseau VirtualBox/host-only, des adresses d’exemple, un pare-feu et des services additionnels. Ne pas exécuter le preseed ni le script d’installation tels quels sur l’hôte Debian 13 : les adapter et les relire, en particulier les sections réseau, SSH, pare-feu, base, sauvegardes et services exposés.

### Architecture de départ

```text
Poste d’administration
        │
        │ Tailscale / Tailnet privé
        ▼
HP EliteDesk — Debian 13
  ├── OpenSSH : administration par Tailnet uniquement
  ├── Apache : point d’entrée HTTP(S) à décider selon l’exposition voulue
  ├── PHP : API DataMining
  ├── MariaDB : accès local à l’API, port SQL non public
  └── sauvegarde : copie vers une cible distincte de l’EliteDesk
```

Il faut décider séparément si **l’API elle-même** est accessible uniquement depuis le Tailnet ou depuis Internet en HTTPS. Le choix Tailscale pour SSH ne signifie pas automatiquement que l’API doit être privée ou publique. Dans les deux cas, conserver MariaDB inaccessible depuis Internet et limiter l’administration au Tailnet.

---

## 3. Accès SSH prévu par Tailscale

### Mode recommandé : OpenSSH transporté dans le Tailnet

Le poste d’administration et l’EliteDesk doivent être authentifiés dans le même Tailnet, avec MagicDNS ou l’adresse Tailscale du serveur. La connexion est alors une session SSH standard, mais le réseau entre les deux appareils est transporté par Tailscale :

```bash
tailscale status
tailscale ip -4
tailscale ping <nom-MagicDNS-du-serveur>
ssh jojokes@<nom-MagicDNS-ou-IP-Tailscale>
```

Le nom/IP est à remplacer par la valeur réellement retournée par Tailscale. Si MagicDNS publie bien le nom d’hôte fourni, l’exemple attendu serait `ssh jojokes@hpEliteServer` ; sinon, utiliser le nom MagicDNS exact ou l’adresse Tailscale affichée. L’adresse locale affichée par `fastfetch` n’est pas utilisée pour cette connexion distante. Le champ `Terminal: tailscaled` dans l’instantané ne suffit pas à prouver que le daemon est connecté au Tailnet ou que les ACL autorisent SSH ; confirmer l’état sur les deux appareils.

Mesures à appliquer :

- autoriser le port TCP 22 uniquement depuis l’interface/réseau Tailscale et les appareils autorisés ; ne pas créer de redirection de port SSH sur le routeur ;
- désactiver l’accès SSH direct de `root` ; utiliser un compte nominatif avec `sudo` ;
- privilégier l’authentification par clé, tester l’accès avant de désactiver les mots de passe, et conserver une méthode de récupération locale ;
- limiter les appareils autorisés avec les ACL Tailscale ; surveiller les connexions et révoquer un appareil perdu ;
- garder les secrets, clés privées et clés d’authentification Tailscale hors du dépôt.

### À distinguer de Tailscale SSH

`ssh utilisateur@hote` ci-dessus utilise le serveur **OpenSSH** du système à travers le réseau Tailscale. La fonction distincte **Tailscale SSH** (`tailscale ssh ...`) peut remplacer l’authentification OpenSSH traditionnelle pour les connexions du Tailnet, mais nécessite d’activer cette fonction sur le serveur et de définir correctement la politique SSH/ACL dans le Tailnet. Ne pas supposer qu’elle est activée à partir de `fastfetch`. Le guide du projet [`projet/TAILSCALE.md`](../../../projet/TAILSCALE.md) détaille ces deux modes.

---

## 4. Benchmark décisionnel des logiciels

Les choix ci-dessous visent le **serveur API physique**. Les comparatifs externes sont cités pour éclairer une décision, pas pour annoncer les performances de cet hôte. La colonne « mesure sur EliteDesk » reste volontairement « à faire » tant qu’un test reproductible n’a pas été lancé.

| Composant | Choix de départ | Alternatives évaluées | Benchmark / preuve disponible | Pourquoi ce choix pour l’EliteDesk | Mesure locale |
| --- | --- | --- | --- | --- | --- |
| OS | Debian 13 déjà installé | Debian 12, Ubuntu Server LTS, Rocky/AlmaLinux | Aucun benchmark de débit universel ne départage ces distributions pour cette API ; ce sont la compatibilité, les mises à jour et l’exploitation qui comptent. | Évite une réinstallation immédiate et correspond à l’OS communiqué. Adapter les scripts du dépôt, qui visent Debian 12, avant usage. | Versions, services, mises à jour et redémarrage à vérifier. |
| Serveur HTTP | Apache 2.4, cohérent avec le dépôt | Nginx, Caddy | Le benchmark externe répertorié dans `BENCHMARKS.md` compare Nginx et Apache sur AWS c7i.2xlarge, contenu statique 10 KB et 1 000 connexions : il rapporte Nginx 118 400 contre Apache 29 750 req/s en statique, et Nginx 9 640 contre Apache 8 910 req/s avec PHP-FPM. Ces valeurs ne sont pas transposables à ce mini-PC. | Les fichiers `.htaccess`, `Alias /api` et scripts d’installation du projet sont prévus pour Apache. Nginx peut être plus efficace pour certains contenus statiques ; Caddy simplifie certains scénarios TLS ; aucune raison mesurée ne justifie une migration immédiate. | À comparer avec mêmes routes, TLS, cache, PHP et base. |
| PHP / mode d’exécution | PHP du dépôt ; conserver d’abord `libapache2-mod-php` tel que prévu par le setup actuel | PHP-FPM sous Apache, PHP-FPM derrière Nginx ; réécrire en Node/Python serait un autre projet | Les chiffres PHP de `BENCHMARKS.md` comparent des versions et charges (Symfony, WordPress, calcul synthétique), pas l’API DataMining ni le CPU de l’EliteDesk. Aucun résultat mod_php/FPM n’a été mesuré ici. | Le code livré est PHP. Garder le chemin déjà configuré réduit le risque de migration ; PHP-FPM mérite un essai séparé si l’isolation de pool ou la concurrence le justifie. | `php -v`, extensions, OPcache, RAM par worker, p95 et erreurs. |
| Base de données | MariaDB via PDO MySQL | MySQL, PostgreSQL, SQLite | Le tableau externe `sysbench` de `BENCHMARKS.md` compare MariaDB, PostgreSQL et MySQL sur une autre machine. Les résultats changent selon le workload ; ils ne démontrent pas qu’un moteur sera plus rapide sur l’EliteDesk. Vérifier les versions exactes de la source avant de réutiliser les chiffres. | Le code et le DDL actuels ciblent MySQL/MariaDB (`mysql:` PDO, `AUTO_INCREMENT`, `ENUM`, moteur InnoDB). PostgreSQL exige un portage et des tests ; SQLite n’est pas le choix adapté à ce service multi-client. | Latence des requêtes réelles, p95 API, RAM, I/O et sauvegarde/restauration sur une base de test. |
| Accès administrateur | OpenSSH à travers Tailscale | Tailscale SSH, WireGuard auto-géré, SSH public avec redirection de port | Aucun débit publié dans les benchmarks du dépôt ne mesure ce trajet depuis le réseau réel. La performance dépend du chemin Tailscale direct ou relayé (DERP), du réseau client et de la latence. | SSH standard est compatible avec les clés Linux, `scp` et `rsync`; Tailscale évite d’exposer SSH sur Internet et facilite l’accès derrière NAT. Tailscale SSH reste une option si l’ACL est configurée. | `tailscale ping`, mode direct/DERP et `iperf3` limité au Tailnet. |
| Sauvegarde | `rsync` pour le mécanisme déjà présent | Borg, Restic, rclone, sauvegarde fournisseur | `BENCHMARKS.md` rapporte des essais externes où rsync réutilise les blocs non modifiés, tandis que rclone/Borg ciblent d’autres usages (copie objet ou sauvegarde versionnée). Conditions et tailles ne sont pas identiques au serveur de l’utilisateur. | Compatible avec le script actuel et les snapshots `--link-dest`. Une copie seulement sur le disque interne n’est pas une sauvegarde suffisante ; viser un NAS ou stockage distinct, chiffré et restaurable. | Durée, volume transféré, taille des dumps, restauration testée et place libre. |
| Conteneurs | Installation native pour le premier déploiement | Docker Compose, Podman/Quadlet | Aucun benchmark natif vs conteneurs n’a été exécuté sur ce serveur. Un conteneur n’entraîne pas automatiquement une baisse de CPU/RAM. | La configuration existante installe les services directement sur Debian. Garder ce chemin initialement réduit les changements ; conteneuriser ensuite seulement avec volumes, secrets et procédure de restauration testés. | Temps de démarrage, RAM, CPU, restauration et mise à jour A/B. |
| Administration DB | `mariadb` CLI via SSH ; phpMyAdmin seulement si nécessaire | Adminer, autre interface, CLI seule | Outil d’administration : pas de benchmark de débit pertinent dans `BENCHMARKS.md`. | La CLI évite d’exposer une console web. Le script de laboratoire installe phpMyAdmin, mais sur l’hôte API il doit être absent ou limité au Tailnet, protégé et mis à jour. | Vérifier les ports et accès depuis un poste non autorisé. |
| PDF | TCPDF si la génération de factures est nécessaire | FPDF, génération asynchrone, PDF externe | Le dépôt n’a pas de benchmark comparatif TCPDF/FPDF. Le code actuel appelle TCPDF et la génération est facultative si la dépendance n’est pas installée. | Conserver TCPDF évite de réécrire le service facture. FPDF n’est pas garanti interchangeable sans adaptation. | Mesurer temps et mémoire par PDF et tester plusieurs factures en environnement de test. |
| DNS | Ne pas installer pour une API seule | BIND9, NSD, Knot DNS | Les benchmarks DNS externes répertoriés dans `BENCHMARKS.md` concernent la résolution DNS et ne mesurent pas l’API HTTP. | BIND9 est dans le serveur pédagogique, mais n’est requis que si l’EliteDesk doit réellement héberger une zone DNS. Ne pas ouvrir le port 53 pour le seul fonctionnement de l’API. | Hors périmètre tant qu’un besoin DNS n’est pas confirmé. |
| Courriel | Ne pas installer pour une API seule | Postfix/Dovecot, Exim/Cyrus, relais SMTP tiers | Les tests SMTP/MTA cités dans `BENCHMARKS.md` ne mesurent pas une API qui n’envoie pas de courriel. | Le code applicatif inspecté ne provisionne pas réellement les boîtes ; paiement et provisioning sont simulés. Ajouter mail uniquement si le besoin est confirmé et sécurisé. | Hors périmètre tant qu’aucun flux mail réel n’est défini. |
| Virtualisation | Pas de VM à l’intérieur au premier déploiement bare metal | VirtualBox, KVM/QEMU, Proxmox | Les chiffres VirtualBox/KVM de `BENCHMARKS.md` concernent l’hyperviseur et des charges externes ; ils ne sont pas un benchmark de l’API. | L’EliteDesk est lui-même le serveur physique visé. Une couche de virtualisation ajoute de l’exploitation et n’est utile que pour isolation, snapshots ou plusieurs environnements. | Comparer seulement si une exigence de VM apparaît. |
| Front | Fichiers HTML/CSS/JS statiques servis par Apache | Nginx, Caddy, serveur de développement Node | Pas de runtime frontend Node requis par le code pour servir le site ; jQuery côté navigateur n’est pas un service serveur. | Le front fait des appels relatifs `/api`; un même hôte et une même origine simplifient sessions et CORS. | Temps de réponse statique et cache HTTP. |

### 4.1 Résultats chiffrés externes déjà consignés

Le tableau résume quelques chiffres du benchmark technologique existant. Les références et détails de méthode sont dans [`BENCHMARKS.md`](BENCHMARKS.md). Ce sont des **résultats rapportés pour d’autres matériels et charges**, pas des mesures faites sur l’EliteDesk.

| Domaine | Résultat externe consigné | Limite d’interprétation pour ce serveur |
| --- | --- | --- |
| PHP | Phoronix/Symfony : PHP 8.3 à 1 798 req/s contre PHP 7.4 à 1 210 req/s ; le test Mandelbrot rapporte 764 ms contre 3 840 ms. | Compare des versions et benchmarks différents, pas PHP contre un autre langage ni l’API DataMining. |
| HTTP | Sur AWS c7i.2xlarge, 10 KB statique et 1 000 connexions : Nginx 118 400 vs Apache 29 750 req/s ; en PHP-FPM : Nginx 9 640 vs Apache 8 910 req/s. | Matériel haut de gamme, configuration et charge non reproduites ici ; le trafic API est principalement PHP/SQL, pas un fichier statique seul. |
| SGBD | Sysbench externe, Rocky Linux 10 / 4 cœurs (ordre MariaDB 10.11 / PostgreSQL 17.9 / MySQL 8.4) : OLTP R/W 2 758 / 2 886 / 436 TPS ; lecture seule 6 949 / 5 628 / 5 400 TPS ; insert 8 093 / 7 255 / 2 206 TPS ; point-select 62 944 / 72 664 / 49 889 QPS. | Le document de référence indique PostgreSQL 17.9 pour ce tableau, alors que son intitulé de décision parle de PostgreSQL 16. Vérifier versions, source et protocole avant de reprendre les chiffres ; aucun n’est une mesure du schéma DataMining. |
| Sauvegarde | Le document externe rapporte 0,36 s pour une copie froide de 166 MB avec rsync contre 0,69 s avec rclone, et un intérêt des copies delta pour rsync. | Taille, stockage, réseau et méthodes non reproduits sur le disque de l’EliteDesk ; mesurer aussi le restore et pas uniquement la copie. |
| DNS / messagerie / hyperviseur | `BENCHMARKS.md` consigne des comparatifs BIND/NSD/Knot, Postfix/Sendmail et VirtualBox/KVM. | Ces services ne sont pas nécessaires à une API seule ; leurs débits ne doivent pas guider le dimensionnement HTTP/SQL de ce serveur. |
| SSH/Tailscale, PHP-FPM, conteneurs, phpMyAdmin, TCPDF | Aucun benchmark local de ces choix n’est consigné. | Mesurer seulement les variantes réellement envisagées, sur un environnement de test et une charge représentative. |

### Conclusion des choix

Pour la première mise en service, la pile la moins risquée est **Debian 13 (hôte existant) + Apache + PHP + MariaDB**, avec **OpenSSH accessible uniquement par Tailscale** et une sauvegarde vers une cible indépendante. Conserver au départ les logiciels déjà attendus par le code évite de confondre une migration d’hébergement avec une réécriture applicative. Installer BIND, Postfix/Dovecot, phpMyAdmin, Docker/Podman ou VirtualBox seulement si le périmètre réel les exige.

Cette décision privilégie compatibilité avec le dépôt et simplicité d’exploitation, pas une victoire de performance démontrée. Si une charge supérieure ou un enjeu de disponibilité apparaît, comparer ensuite Apache/mod_php contre Apache/PHP-FPM, et mesurer les besoins MariaDB avec les requêtes réelles.

---

## 5. Protocole de benchmark à exécuter sur le serveur

### 5.1 Relever la configuration exacte

À exécuter sur l’EliteDesk, puis archiver la sortie avec la date (ne pas publier de secrets, IP publiques, clés ou tokens) :

```bash
date -Is
hostnamectl
uname -a
lscpu
free -h
df -hT / /home /srv
lsblk -f
findmnt
php -v
apache2 -v
mariadb --version
tailscale status
tailscale ip -4
```

Si un logiciel n’est pas installé, noter « absent » au lieu de déduire une version. Vérifier les extensions PHP et le mode Apache avec `php -m`, `apache2ctl -M` et l’état des services avec `systemctl --no-pager --type=service`.

### 5.2 Test API (lecture seule)

- lancer les tests depuis un autre poste, pas depuis l’EliteDesk lui-même ; utiliser l’URL réellement prévue, et un environnement de préproduction ou un jeu de données de test ;
- commencer par des endpoints GET peu coûteux (`/api/offers`, `/api/search?q=...`) ; ne pas faire de commandes, connexions répétées ou création de factures contre une base de production ;
- fixer et noter les versions, TLS, cache, OPcache, données, nombre de workers et paramètres de base ; effectuer un échauffement puis des paliers de 1, 5, 10 et 20 clients virtuels pendant une durée décidée à l’avance ;
- relever requêtes/s, latence p50/p95/p99, taux d’erreur HTTP, CPU, `MemAvailable`, swap, I/O disque et journaux ; arrêter si erreurs, température ou pression mémoire deviennent anormales ;
- comparer les variantes dans des conditions identiques. Changer un seul élément à la fois (par exemple mod_php/FPM), restaurer la configuration initiale et répéter plusieurs essais.

### 5.3 Réseau Tailscale / SSH

Depuis le poste d’administration :

```bash
tailscale ping <nom-MagicDNS-du-serveur>
ssh -vv jojokes@<nom-MagicDNS-ou-IP-Tailscale>
```

Noter la latence, la réussite de résolution MagicDNS et si le chemin est direct ou relayé. Pour comparer le débit, `iperf3` peut être lancé temporairement entre deux appareils autorisés du Tailnet, en limitant le pare-feu au Tailnet et en arrêtant le serveur de test ensuite. Ne pas ouvrir `5201/tcp` sur l’interface publique. Le test `iperf3` mesure le chemin réseau, pas la capacité de l’API.

### 5.4 Test MariaDB et sauvegarde

Utiliser une base et des données jetables. Un benchmark `sysbench` n’est qu’un test synthétique du moteur ; la mesure la plus représentative reste le contrat API et les requêtes réellement exécutées par l’application. Pour la sauvegarde, mesurer le temps et le volume d’un premier transfert, puis d’un transfert incrémental, vérifier les journaux et surtout restaurer DB/PDF sur un environnement isolé.

### 5.5 Résultats locaux

À remplir seulement après exécution. Pour chaque ligne, conserver la date, les versions, les commandes, la charge, les conditions réseau et les fichiers de sortie.

| Variante | Charge / route | RPS | p95 / p99 | Erreurs | CPU max | RAM max | Chemin réseau | Résultat / notes |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | --- |
| Apache + mode PHP initial | À mesurer | — | — | — | — | — | À préciser | Non exécuté |
| Apache + PHP-FPM (si évalué) | Même charge | — | — | — | — | — | À préciser | Non exécuté |
| MariaDB — requêtes/API réelles | Base jetable | — | — | — | — | — | Local | Non exécuté |
| SSH via Tailscale | Session administrative | — | RTT à mesurer | — | — | — | Direct ou DERP | Non exécuté |
| Sauvegarde rsync | Jeu de test + restauration | — | Durée à mesurer | — | — | — | Tailnet ou réseau privé | Non exécuté |

**Aucun résultat de cette table ne doit être rempli à partir de `fastfetch`, d’un benchmark externe, ou d’une estimation.** Les exigences de performance (p95 maximal, charge cible et disponibilité) sont à fixer par le propriétaire avant d’interpréter les mesures.

---

## 6. Dimensionnement et exploitation

- **CPU / RAM :** le profil communiqué est favorable à une API et une base modestes ; vérifier la charge réelle, les températures et le comportement en pointe. Ne pas dimensionner sur le seul état de repos.
- **Disque :** `/srv` n’offre qu’environ 16 GiB libres au moment du relevé. Éviter d’y stocker plusieurs mois de sauvegardes sans calcul de capacité ; les sauvegardes doivent être hors de l’EliteDesk (NAS, autre machine ou stockage distant) et leur restauration testée.
- **Données :** prévoir une politique claire pour le volume MariaDB, les PDF, les journaux, les fichiers de session et les dumps ; mesurer la croissance réelle avant de déplacer le datadir.
- **Réseau :** différencier les flux publics de l’API (s’ils sont nécessaires) des flux d’administration. SSH et SQL ne doivent pas devenir accessibles au public.
- **Sécurité / mise à jour :** Debian 13 sur un hôte physique, comptes à privilèges minimaux, patching régulier, pare-feu, journaux, clés SSH et contrôle des ACL Tailscale.
- **Disponibilité :** un seul Mini PC est un point de panne unique. Uptime 35 jours dans un relevé ne remplace pas une stratégie de reprise, de pièces, d’alimentation ou de sauvegarde.

## 7. Références internes

- [`BENCHMARKS.md`](BENCHMARKS.md) — sources externes déjà compilées : PHP, Apache/Nginx, SGBD, DNS, messagerie, sauvegarde et VirtualBox ; périmètres et versions hétérogènes.
- [`OPTIMISATION_INFRASTRUCTURE.md`](OPTIMISATION_INFRASTRUCTURE.md) — proposition de déploiement, protocole de charge et limites des chiffres financiers.
- [`STACK.md`](../STACK.md) et [`PRESEED_SERVER.md`](../PRESEED_SERVER.md) — pile et VM de laboratoire, à distinguer de l’hôte physique Debian 13.
- [`../scripts/setup-server.sh`](../../scripts/setup-server.sh) — services et réglages installés par le profil serveur pédagogique.
- [`../../projet/back/public/index.php`](../../../projet/back/public/index.php) et [`../../projet/back/config/database.sql`](../../../projet/back/config/database.sql) — routes et schéma réellement livrés.
- [`../../projet/TAILSCALE.md`](../../../projet/TAILSCALE.md) — procédure Tailscale, MagicDNS, OpenSSH et Tailscale SSH.
- Inventaire matériel : sortie `fastfetch` fournie par le propriétaire ; ce document ne prétend pas avoir exécuté les commandes sur l’EliteDesk.
