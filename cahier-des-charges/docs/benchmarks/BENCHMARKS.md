# BENCHMARKS.md — SAé S3.01 « Société de Data Mining »

> Document de **benchmarking documentaire et de justification** de la pile technologique.
> Pour les principaux composants, il rassemble (1) des **chiffres publiés lorsqu’ils
> sont disponibles**, (2) la **documentation officielle** consultée et (3) les raisons
> du choix. Les éléments sans benchmark pertinent ou retenus par contrainte du sujet
> sont signalés comme tels. Complète [`STACK.md`](../STACK.md) et [`ARCHITECTURE.md`](../ARCHITECTURE.md).
>
> **Limite importante :** ce document rassemble des chiffres publiés et des arguments de décision pour une sélection de composants ; il ne compare pas systématiquement chaque logiciel à toutes ses alternatives dans un protocole commun. Aucun benchmark de performance contrôlé de l’application DataMining n’a été exécuté. Les résultats externes cités proviennent de versions, charges et matériels propres à leurs sources : ils ne prédisent pas le débit ou la latence de ce projet.
>
> **État des comparatifs :** [`BENCHMARK_BACKEND_PHP.md`](BENCHMARK_BACKEND_PHP.md) est une comparaison qualitative du backend PHP maison et de frameworks alternatifs (non autorisés par le sujet) ; [`BENCHMARK_MVC.md`](BENCHMARK_MVC.md) est une grille architecturale, pas une mesure de performance. [`OPTIMISATION_INFRASTRUCTURE.md`](OPTIMISATION_INFRASTRUCTURE.md) propose un protocole à exécuter en préproduction, sans résultats mesurés à ce jour. Pour l’hôte physique HP EliteDesk sous Debian 13, l’accès SSH via Tailscale et un protocole de benchmark à exécuter sur cette machine, voir [`HARDWARE_BENCHMARK_SERVEUR_API.md`](HARDWARE_BENCHMARK_SERVEUR_API.md).

---

## 1. Méthodologie & sources

| Famille | Source de référence | Ce qu'elle mesure |
| --- | --- | --- |
| Frameworks / serveurs web | **TechEmpower Framework Benchmarks** (Round 22) [1] | req/s plaintext, JSON, requêtes BDD |
| OS / virtualisation / CPU | **Phoronix Test Suite** [17][18] | noyau, compression, I/O, VMs |
| Bases de données | **sysbench** OLTP (lectures/écritures) [6][7] | TPS, QPS, latence |
| Serveurs DNS | **RFC 8219** (méthodologie de benchmark DNS) [8][9] | qps, montée en charge CPU |
| Serveurs mail (MTA) | **postal / MTA benchmarks** [11][12][13] | messages/s, charge DNS, mémoire |
| Sauvegarde | **rsync vs rclone / Borg** [14][15][16] | débit, delta, mémoire |

Chaque techno est également validée contre sa **documentation officielle**
(liens en fin de section et dans les Références).

---

## 2. Tableau synthèse des choix

| Technologie | Rôle | Source benchmark clé | Décision |
| --- | --- | --- | --- |
| **PHP 8.2+** | Logique métier MVC | Phoronix / php.net JIT [2][3] | Langage imposé par le sujet ; +40 % vs 7.4 |
| **Apache 2.4** | Serveur web | TechEmpower + Nginx↔Apache 2026 [1][4] | Standard de `linserv-info-01` ; quasi-égalité en dynamique |
| **MariaDB 10.11** (def.) / **PostgreSQL 16** | SGBD | sysbench OLTP [6] | MariaDB = MySQL-compatible (sujet) + plus rapide en lecture/insert |
| **BIND9** | DNS | RFC 8219 [8][9] | Standard, mieux documenté ; débit non critique à notre échelle |
| **Postfix + Dovecot** | Mail (SMTP + IMAP/POP3) | postal / MTA [11][12] | Postfix 3–4× plus rapide que Sendmail, maintenu |
| **rsync** | Sauvegarde | rsync↔rclone/Borg [14][15] | Delta + cité littéralement dans le sujet |
| **phpMyAdmin** | Admin BDD | (outil, non benchmarké) | Imposé par le sujet (`linserv-info-01/phpmyadmin`) |
| **Debian 12** | OS des VM | Phoronix (stabilité) | Stable, préseedable, déploiement parité IUT |
| **VirtualBox 7** | Virtualisation locale | Phoronix KVM↔VB [17][18] | Multiplateforme, gratuit, preseed, snapshots |
| **HTML/CSS/JS + jQuery** | Présentation | (contrainte) | Aucun framework autorisé ; jQuery optionnel |
| **TCPDF / FPDF** | Factures PDF | (librairie) | PHP natif, zéro dépendance externe |

---

## 3. PHP 8.2+ — langage applicatif

**Rôle** : toute la logique MVC (modèle, contrôleur, vue), c'est le langage serveur imposé
par le sujet (côté serveur de la société = PHP).

**Benchmarks**
| Source | Métrique | Valeur |
| --- | --- | --- |
| Phoronix (Codesoltech) [2] | Symfony req/s : PHP 8.3 vs 7.4 | 1 798 vs 1 210 (**+48,6 %**) |
| Phoronix (Codesoltech) [2] | Mandelbrot (ms, lower=better) : 8.3 vs 7.4 | 764 ms vs 3 840 ms (**~4,5×**) |
| MassiveGRID [3] | WordPress req/s : 8.3 vs 7.4 | 118 vs 85 (**+39 %**) |
| php.net (JIT RFC) | JIT tracing sur charges CPU | **~3×** en synthétique, **5–10 %** en I/O-bound |

**Documentation officielle** : <https://www.php.net/> — manuels OPcache/JIT
(<https://www.php.net/manual/en/opcache.installation.php>).

**Pourquoi nous avons choisi PHP 8.2+** : c'est le langage requis par le sujet (serveur
de la société = PHP) ; PHP 8.x est 20–40 % plus rapide que 7.4 sans aucun changement de
code [2][3], dispose d'OPcache (préchargement de classes) et d'un JIT utile pour les
traitements lourds (génération PDF, exports) ; 8.2 est encore sous support sécurité jusqu'en
décembre 2026, ce qui couvre le rendu du SAE.

---

## 4. Apache HTTP Server 2.4 — serveur web

**Rôle** : héberge l'application MVC, hôtes virtuels par domaine client, `mod_rewrite`
pour le routage propre.

**Benchmarks** (static 10 KB, 1 000 conc., AWS c7i.2xlarge) [4]
| Serveur | Static req/s | PHP-FPM dynamique req/s |
| --- | --- | --- |
| Nginx 1.30 | 118 400 | 9 640 |
| Apache 2.4.66 (event MPM) | 29 750 (**4× moins**) | 8 910 (**quasi-égalité**) |

TechEmpower Round 22 confirme qu'Apache tient son rang en plaintext [1].

**Documentation officielle** : <https://httpd.apache.org/docs/2.4/>.

**Pourquoi nous avons choisi Apache** : le sujet déploie sur `linserv-info-01` (environnement
Apache/PHP de l'IUT) — la parité est décisive. Pour du contenu **dynamique** via PHP-FPM,
l'écart avec Nginx s'effondre sous les 10 % [4] : le goulot n'est pas le serveur web mais
PHP/SQL. Apache reste le plus simple pour `AllowOverride`/`.htaccess` et l'hébergement
mutualisé type `~user/R301/PROJET…` exigé par le sujet. Nginx aurait été « plus rapide en
statique » mais inutile à notre charge (projet académique, faible concurrence).

---

## 5. MariaDB 10.11 (défaut) et PostgreSQL 16 (alternative) — SGBD

**Rôle** : persistance (clients, commandes, factures, services, domaines, sauvegardes).

**Benchmarks** — sysbench OLTP, mêmes conditions (Rocky Linux 10, 4 cœurs) [6]
| Workload | PostgreSQL 17.9 | **MariaDB 10.11** | MySQL 8.4 |
| --- | --- | --- | --- |
| OLTP R/W TPS | 2 886 | **2 758** | 436 |
| Read-Only TPS | 5 628 | **6 949** | 5 400 |
| INSERT TPS | 7 255 | **8 093** | 2 206 |
| Point SELECT QPS | 72 664 | 62 944 | 49 889 |

Lectures/écritures « pures » : MariaDB devance les deux concurrents [6][7].

**Documentation officielle** : <https://mariadb.org/> et <https://www.postgresql.org/>.

**Pourquoi nous avons choisi MariaDB par défaut** : le sujet cite explicitement **MySQL**
(`SGBD-MSQL`) ; MariaDB est un remplaçant « drop-in » 100 % compatible MySQL, gratuit et
plus rapide en lecture/insert [6]. L'abstraction de la couche modèle permet de basculer sur
**PostgreSQL** (`SGBD-PGSQL`, aussi cité) sans réécriture métier — PostgreSQL restant
supérieur en charge OLTP mixte concurrentielle [6].

---

## 6. BIND9 — serveur DNS

**Rôle** : résolution interne des noms de domaine clients (`webclient.fr`, `*.webclient.fr`).

**Benchmarks** — RFC 8219 [8][9]
| Implémentation | qps (1 cœur) | qps (32 cœurs) | Scalabilité |
| --- | --- | --- | --- |
| **BIND** | ~10 564 → 57 670 (tuning `large`) | plafonne, chute à 32 cœurs | moyenne |
| NSD | 188 872 | très haute | excellente |
| Knot DNS | — | **> 2 200 000** | excellente |

Les benchmarks montrent que **NSD/Knot dépassent BIND d'un ordre de grandeur** en débit pur [8][9].

**Documentation officielle** : <https://www.isc.org/bind/>, RFC 8219
<https://datatracker.ietf.org/doc/rfc8219/>.

**Pourquoi nous avons choisi BIND9** : à notre échelle (quelques domaines, trafic
quasi nul), le débit brut de BIND est largement suffisant — le critère décisif est la
**documentation**, l'omniprésence (c'est le DNS par défaut sur Debian) et la simplicité de
configuration zone/zone. NSD/Knot sont plus rapides mais moins familiers et surdimensionnés
pour un projet étudiant. BIND reste le standard pédagogique et le plus couvert par les
tutoriels [8][9][10].

---

## 7. Postfix + Dovecot — messagerie

**Rôle** : **Postfix** (SMTP) envoie factures/relances ; **Dovecot** (IMAP/POP3) sert les
boîtes `prenom.nom@webclient.fr` (Thunderbird/webmail).

**Benchmarks** [11][12]
| MTA | Local delivery (msg/s) | Relay (msg/s) | Mémoire/connexion |
| --- | --- | --- | --- |
| **Postfix 3.9** | **~2 200** | **~3 500** | ~0,5 Mo |
| Sendmail 8.18 | ~850 | ~1 100 | ~2 Mo |

Postfix fait aussi **2–3× moins de requêtes DNS** que Sendmail (plus respectueux du cache) [11].

**Documentation officielle** : <https://www.postfix.org/> et <https://doc.dovecot.org/>.

**Pourquoi nous avons choisi Postfix + Dovecot** : Postfix est le MTA **recommandé par
défaut** (sécurité, performance, maintenu par son auteur, défaut sur Ubuntu) [13] ; il est
3–4× plus rapide que Sendmail [12] et plus sobre en DNS. Dovecot est le standard IMAP/POP3
(serveur de boîtes le plus utilisé chez les hébergeurs), sécurisé et simple à coupler à
Postfix pour nos quotas (5 Mo/mail, 1 Go/boîte).

---

## 8. rsync — sauvegarde

**Rôle** : synchronisation quotidienne du compte client vers le compte backup (rétention 6 mois),
**exigence littérale du sujet** (« rsync entre le compte client et le compte backup »).

**Benchmarks**
| Outil | Copie froide 166 Mo | Fichier 10 Mo modifié (réseau) | Particularité |
| --- | --- | --- | --- |
| **rsync 3.4** | **0,36 s** | delta = **quelques Ko** sur le fil | algorithme delta, présent partout |
| rclone 1.75 | 0,69 s | re-copie le fichier entier | 4× plus rapide seulement sur LAN 10 Gb/s [15] |
| Borg 1.4 | (backup versionné) | ~2× mémoire que rsync [16] | meilleur pour versions multiples |

**Documentation officielle** : <https://rsync.samba.org/>.

**Pourquoi nous avons choisi rsync** : il est **nommément requis par le sujet**, présent sur
toute distribution, et son algorithme delta fait d'une édition de 10 Mo quelques Ko transités
[14] — idéal pour des sauvegardes incrémentales quotidiennes sur SSH. rclone est plus rapide
sur LAN 10 Gb/s mais recopie les fichiers en entier [15] ; Borg excelle pour les sauvegardes
*versionnées* [16] mais dépasse le besoin (miroir + rétention gérée par l'app). rsync = aligné
au cahier des charges.

---

## 9. phpMyAdmin — administration BDD

**Rôle** : gestion/lecture des bases depuis le navigateur (accès exigé du sujet :
`http://linserv-info-01/phpmyadmin/`).

**Benchmarks** : outil d'administration, **non soumis à un benchmark de débit** (charge
négligeable, usage humain).

**Documentation officielle** : <https://www.phpmyadmin.net/docs/>.

**Pourquoi nous avons choisi phpMyAdmin** : c'est l'outil **imposé par le sujet** pour
fournir les codes d'accès BDD, et le standard PHP le plus répandu. Aucune alternative
(Adminer, CLI) n'est demandée ; phpMyAdmin garantit la parité avec l'environnement de rendu
IUT.

---

## 10. Debian 12 (Bookworm) — système d'exploitation des VM

**Rôle** : base des deux VM (serveur + client).

**Benchmarks** : Debian n'est pas « benchmarké » comme un composant ; sa stabilité et sa
légèreté sont validées par l'usage serveur général et les tests Phoronix de régression
(debian stable = noyau éprouvé) [17][18].

**Documentation officielle** : <https://www.debian.org/releases/bookworm/>.

**Pourquoi nous avons choisi Debian 12** : distribution stable, **préseedable à 100 %**
(Installation automatique via `preseed.cfg`, aucune intervention), légère et standard sur les
serveurs d'enseignement — garantissant la **parité** avec l'environnement `linserv-info-01`
de l'IUT. C'est aussi la cible la plus documentée pour BIND/Postfix/MariaDB.

---

## 11. VirtualBox 7 — virtualisation locale

**Rôle** : héberge les VM `sae-server` et `sae-client` en local (reproductibilité, démo).

**Benchmarks** (Phoronix, CPU) [17][18]
| Hyperviseur | Kernel compile (s) | Redis (ops) | Apache bench (req/s) |
| --- | --- | --- | --- |
| Bare metal | — | — | — |
| **VirtualBox 6/7** | 143 | 121k | 4 970 |
| VMware | 137 | 132k | 5 220 |
| KVM/QEMU | 132 | 141k | 5 510 |

KVM devance VirtualBox d'environ **10 %** en CPU moyen [17] ; VirtualBox « tient son rang » [18].

**Documentation officielle** : <https://www.virtualbox.org/>.

**Pourquoi nous avons choisi VirtualBox** : pour un projet étudiant, la performance brute du
type-1 (KVM) n'est pas le critère — VirtualBox est **multiplateforme** (Linux/macOS/Windows),
**gratuit**, dispose d'une **interface graphique**, de **snapshots/clones** (87 % des devs
l'utilisent) [18] et supporte le **preseed** pour l'installation automatique. C'est le
meilleur compromis reproductibilité ↔ simplicité ↔ accessibilité.

---

## 12. HTML5 / CSS3 / JavaScript + jQuery — présentation

**Rôle** : vues (catalogue, espace client, admin, facture), interactivité côté client.

**Benchmarks** : non applicable (contrainte de sujet, pas de comparaison de framework).

**Documentation officielle** : <https://developer.mozilla.org/>, <https://jquery.com/>.

**Pourquoi ce choix** : le sujet **interdit tout framework** (côté serveur comme côté
client) ; nous restons en HTML/CSS/JS natif. **jQuery est optionnel** (précisé « un plus ») :
il peut simplifier le DOM/AJAX sans violer la règle « pas de framework » (jQuery est une
bibliothèque, pas un framework d'application). Aucun benchmark n'est requis ici car le choix
est dicté par la contrainte pédagogique.

---

## 13. TCPDF / FPDF — génération des factures PDF

**Rôle** : produit les factures au format PDF (mensuelles/ponctuelles/annuelles) exigées
par le sujet.

**Benchmarks** : librairie PHP, non soumise à benchmark (génération unitaire, charge nulle).

**Documentation officielle** : <https://tcpdf.org/>, <https://www.fpdf.org/>.

**Pourquoi nous avons choisi TCPDF/FPDF** : génération PDF **100 % PHP, sans dépendance
externe ni binary**, ce qui respecte la contrainte « aucun framework » et fonctionne sur
`linserv-info-01`. TCPDF gère nativement les colonnes, le TVA et le multilangue (fr) ; FPDF
en version allégée si besoin. Le format de facture reproduit exactement l'exemple fourni
(colonnes Référence/Désignation/Quantité/Prix HT/Total HT + Total HT/TVA 20 %/TTC).

---

## 14. Navigateur, éditeurs et accès distant

Les outils du poste de développement et l’administration du serveur ne sont pas des dépendances de l’API. Ils sont ajoutés au périmètre pour comparer les choix d’usage, pas pour les installer sur le serveur :

| Outil | Alternatives | Motif du choix / comparaison | État du benchmark |
| --- | --- | --- | --- |
| **Brave Browser** | Firefox, Chromium/Chrome | Candidat navigateur Chromium pour la compatibilité web et les outils développeur ; comparer aussi Firefox pour couvrir un moteur différent. | Aucun résultat local ; performances et compatibilité à mesurer avec le même poste, les mêmes pages et profils. |
| **Neovim (`nvim`)** | Vim, Emacs, VS Code | Candidat CLI/SSH léger ; l’expérience IDE dépend de la configuration LSP/plugins. | Aucun résultat local ; comparer démarrage, navigation, complétion, CPU/RAM et temps de tâches sur le même dépôt. |
| **VS Code + Codeium** | VS Code sans IA, VSCodium/extensions compatibles, Neovim | Interface graphique et assistance IA candidate ; le gain doit être vérifié et les règles de traitement du code contrôlées. | Aucun résultat local ; mesurer latence, suggestions acceptées/corrigées, ressources et temps de tâches. |
| **Tailscale + OpenSSH** | Tailscale SSH, WireGuard auto-géré, SSH public | Administration de l’EliteDesk via Tailnet, ACL et MagicDNS ; ne pas exposer SSH publiquement. | Aucun test de réseau local ; vérifier `tailscale ping`, SSH, chemin direct/DERP et, si nécessaire, débit Tailnet. |

La portée, les risques de confidentialité et le protocole de test sont détaillés dans [`BENCHMARK_OUTILS_DEVELOPPEMENT.md`](./BENCHMARK_OUTILS_DEVELOPPEMENT.md). Les références matérielles et l’accès SSH du HP EliteDesk sont dans [`HARDWARE_BENCHMARK_SERVEUR_API.md`](./HARDWARE_BENCHMARK_SERVEUR_API.md). Le nom « VS Code + Codeium » est employé pour désigner l’éditeur et son extension, pas un produit unique ; relever leur nom/version exacts avant l’essai.

---

## 15. Conclusion

Ce dossier rassemble des **benchmarks documentaires**, des grilles de décision qualitatives et des protocoles de mesures à effectuer. Les données publiques (TechEmpower, Phoronix, sysbench, RFC 8219, tests MTA, rsync, VirtualBox) concernent d’autres versions et matériels ; elles ne sont pas des résultats sur l’API DataMining ou le HP EliteDesk. Les décisions initiales privilégient les contraintes du sujet, la compatibilité du code, la simplicité d’exploitation et l’accès privé via Tailscale. Les résultats propres au projet restent **non mesurés** jusqu’à l’exécution des protocoles décrits.

---

## Références

- [1] TechEmpower Framework Benchmarks — Round 22 : <https://www.techempower.com/benchmarks/#hw=ph&test=plaintext&section=data-r22>
- [2] PHP 8.x Benchmarks (Phoronix) : <https://www.codesoltech.com/blog/php-8-x-performance-benchmarks/>
- [3] PHP 8 Performance Upgrade : <https://massivegrid.com/blog/php-8-performance-hosting-upgrade/>
- [4] Nginx vs Apache 2026 (tested) : <https://tech-insider.org/nginx-vs-apache-2026-2/>
- [5] Nginx vs Apache : <https://alexbobes.com/tech/nginx-vs-apache/>
- [6] PostgreSQL vs MySQL vs MariaDB (sysbench) : <https://computingforgeeks.com/database-benchmark-postgresql-mysql-mariadb/>
- [7] MariaDB vs MySQL vs PostgreSQL vs SQLite : <https://medium.com/@peymaan.abedinpour/mariadb-vs-mysql-vs-postgresql-vs-sqlite-a-comprehensive-comparison-for-web-applications-0523cc3bc9d8>
- [8] Benchmarking Authoritative DNS Servers (IEEE, RFC 8219) : <https://ieeexplore.ieee.org/document/9139929/>
- [9] DNS64 Performance Evaluation (Springer) : <https://link.springer.com/article/10.1007/s11235-021-00780-3>
- [10] RIPE Labs — DNS TCP retries : <https://labs.ripe.net/author/eline-stehouwer/dnssec-and-pqc-practical-impact-of-increased-tcp-in-dns/>
- [11] Benchmarking Mail Relays (Postfix/Sendmail/Exim) : <https://www.coker.com.au/postal/postal-osdc.html>
- [12] Postfix vs Sendmail (FreeBSD) : <https://freebsdsoftware.org/blog/postfix-vs-sendmail-freebsd.html>
- [13] The Great MTA Wars : <https://emailcloud.com/timeline/mta-wars/>
- [14] rsync vs rclone benchmark : <https://blog.zulfahmy.net/rsync-vs-rclone-i-benchmarked-both-on-a-160-mb-dataset/>
- [15] rclone vs rsync 4× speed gap : <https://byteiota.com/rclone-vs-rsync-4x-speed-gap-in-network-file-sync/>
- [16] Borg vs Restic vs Kopia : <https://computingforgeeks.com/borg-restic-kopia-comparison/>
- [17] VirtualBox 6.0 vs KVM (Phoronix) : <https://www.phoronix.com/review/virtualbox-60-kvm>
- [18] VirtualBox vs VMware/KVM (benchmarks) : <https://www.bomberbot.com/virtualbox/virtualbox-the-unsung-hero-of-every-developers-toolbox/>

Documentation officielle : PHP <https://www.php.net/> · Apache <https://httpd.apache.org/docs/2.4/> ·
MariaDB <https://mariadb.org/> · PostgreSQL <https://www.postgresql.org/> · BIND <https://www.isc.org/bind/> ·
Postfix <https://www.postfix.org/> · Dovecot <https://doc.dovecot.org/> · rsync <https://rsync.samba.org/> ·
phpMyAdmin <https://www.phpmyadmin.net/docs/> · Debian <https://www.debian.org/releases/bookworm/> ·
VirtualBox <https://www.virtualbox.org/> · jQuery <https://jquery.com/> · TCPDF <https://tcpdf.org/> · FPDF <https://www.fpdf.org/>
