# Fiche de suivi — tests manuels de l’application

**Date de campagne :** 11 décembre 2026<br>
**Client :** VM `sae-client`<br>
**Serveur :** `sae-server`, autre PC, adresse Tailscale observée `100.127.64.111`<br>
**Accès :** Tailscale/SOCKS5, SSH et HTTPS<br>
**Référence détaillée :** [`PLAN_TESTS_MANUELS.md`](./PLAN_TESTS_MANUELS.md) et [`MATRICE_EXECUTION.csv`](./MATRICE_EXECUTION.csv)

> Les résultats serveur/HTTPS ci-dessous reflètent les commandes et captures partagées. Les contrôles front-end ajoutés sont explicitement identifiés comme des tests locaux sur prévisualisation avec API simulée ; ils ne valident pas le serveur HTTPS distant. Les tests d’achat/provisionnement modifient la base et doivent être exécutés uniquement sur un environnement de test. Les statuts exécutés sont reportés dans la matrice CSV.

## Résultats confirmés

| ID | Statut | Preuve / commentaire |
|---|---|---|
| NET-TS-01 | Réussi | Le service utilisateur `sae-tailscale-userspace.service` était `active (running)`. |
| NET-TS-02 | Réussi | Le proxy SOCKS5 écoutait sur `127.0.0.1:1080`. |
| NET-SSH-01 | Réussi | `ssh sae-server-ts-userspace` a ouvert une session sur `sae-server` avec l’utilisateur `sae`. |
| ENV-VM-LOCAL | Réussi | La VM locale `sae-server` a été désenregistrée et supprimée. Le serveur distant n’a pas été touché. |
| DEP-01 | Réussi | La page d’accueil répond HTTP 200 et a été visible dans le navigateur. La coupure initialement observée a été corrigée et ne se reproduit pas sur la prévisualisation locale testée ; vérifier à nouveau sur le serveur HTTPS après déploiement. |
| DEP-02 | Réussi | Depuis `sae-client`, `GET https://100.127.64.111/api/csrf` répond HTTP 200 avec un `csrfToken` non vide. Le cookie observé contient `Secure`, `HttpOnly` et `SameSite=Lax`. |
| CAT-01 | Réussi | Depuis `sae-client`, `GET https://100.127.64.111/api/offers` répond HTTP 200 et renvoie neuf offres actives en JSON. Voir les anomalies CAT-11 et CAT-12. |
| DEP-06 | Réussi | Les en-têtes de sécurité attendus sont présents. Certains sont dupliqués ; une réponse API a aussi montré un cookie `Secure; HttpOnly; SameSite=Lax`. |
| DEP-07 | Réussi | Depuis le shell de `sae-client`, les pages testées et les deux routes API répondent HTTP 200 en HTTPS avec `curl -k`. Le certificat Apache est auto-signé : le test confirme TLS/réponse, pas la confiance du certificat. |
| APP-HTTPS-ROUTES | Réussi | Les routes `/`, `/offres.html`, `/serveurs.html`, `/domaines.html`, `/docs.html`, `/contact.html` et `/client/login.html` ont toutes répondu HTTP 200 depuis `sae-client` en HTTPS. Les ressources CSS/JS ont ensuite répondu HTTP 200 dans la prévisualisation locale headless ; leur chargement dans le navigateur sur le serveur HTTPS distant reste à confirmer après déploiement. |
| HTTPS-SRV-01 | Réussi | Sur le serveur, `apache2ctl configtest` a affiché `Syntax OK` et `curl -kI https://127.0.0.1/` a répondu HTTP 200. |

## Vérifications front-end locales — 11 décembre 2026

Prévisualisation statique locale de `projet/front` en HTTP, contrôlée dans Chromium headless via Playwright. L’API était simulée pour produire des réponses valides ou des erreurs déterministes ; ces essais ne sont pas des appels au backend `sae-server`.

| Contrôle | Résultat observé |
|---|---|
| Pages et ressources | Les huit pages (`/`, Offres, Serveurs, Domaines, Docs, Contact, Connexion et Tableau de bord) se chargent en HTTP 200. Les feuilles CSS et scripts JS chargent en HTTP 200 ; aucun 404 de ressource, aucune erreur console ni exception JavaScript non gérée pendant le parcours avec réponses API simulées valides. |
| Contact | La page a été restructurée en blocs de support, horaires, préparation de demande, liens utiles et FAQ. Vérifiée à 320, 360, 390, 490, 560, 768, 1024, 1280 et 1440 px sans débordement ; l’accordéon FAQ et le lien `mailto:` ont été contrôlés. Le lancement d’un client e-mail externe n’a pas été vérifié. |
| Navigation supérieure | Les sept liens Accueil, Offres, Serveurs, Domaines, Docs, Contact et Espace client ont été suivis depuis le menu ; chacun ouvre la route attendue. À 320, 360, 414, 768, 1024, 1280 et 1440 px, les liens restent dans la fenêtre. |
| Débordement | Les huit pages ont été vérifiées à ces sept largeurs (56 combinaisons). La largeur de défilement du document et du corps correspond à la fenêtre. Les cartes d’offres chargées depuis des données API simulées ont aussi été contrôlées sur Accueil, Offres et Serveurs à 320, 360, 414, 768 et 1280 px (15 combinaisons). Les tableaux explicitement défilables restent dans leurs conteneurs. |
| Documentation | Les onze liens du sommaire ont été activés ; les ancres correspondent aux sections et le repère actif suit la navigation. |
| Thème | Le basculement clair/sombre a été vérifié à 360 et 1280 px. Le fond et les icônes changent ; le thème sombre et l’icône correspondante restent synchronisés après navigation vers Accueil et après rechargement à 360 px. Aucun audit de contraste WCAG n’a été réalisé. |
| Domaine — état normal | Avec une réponse API de succès simulée pour l’offre domaine, la bande d’état demeure masquée et sans texte. |
| Domaine — erreur API | Avec une réponse 503 simulée, la bande affiche un message explicite. Une erreur simulée sur la route de disponibilité affiche « Vérification impossible : Service indisponible » et ne présente pas le domaine comme disponible. Le badge d’erreur reste visible en thème sombre avec la couleur de texte claire prévue pour ce thème. |

## Anomalies et vérifications à reprendre

| ID | Statut | Constat | Suite à donner |
|---|---|---|---|
| CAT-12 | Échoué | L’API renvoie `periode: "mensuel"` pour l’offre `domaine`, alors que le plan de test prévoit un renouvellement annuel. | Confirmer la règle métier, corriger la donnée source ou la spécification, puis retester le catalogue et le renouvellement. |
| CAT-11 | Non exécuté | Les offres `sd-s`, `sd-l` et `sd-x` renvoient `cpus`, `ram_go` et `stockage_go` à `null`. | Vérifier que l’interface affiche « Non renseigné » et n’invente pas de valeurs. |
| ORD-06 | Bloqué | Le test de provisionnement serveur ne peut pas être validé tant que les ressources attendues des offres serveur ne sont pas définies. | Définir CPU/RAM/stockage, puis passer une commande uniquement sur une base de test. |
| WEB-12 | Réussi en local ; distant à reprendre | Le défaut de bord gauche et le débordement horizontal ont été corrigés dans le code. Chromium headless n’a mesuré aucun débordement sur les huit pages aux largeurs 320–1440 px. Les captures initiales ne permettent pas de confirmer `Ctrl+0` ; le serveur distant n’a pas encore été redéployé/revérifié. | Déployer la version modifiée, puis refaire les captures HTTPS avec `Ctrl+0`, fenêtre maximisée et résolution connue. |
| DEP-04 | Réussi sur prévisualisation locale ; HTTPS distant à vérifier | Les huit pages du dépôt et leurs ressources CSS/JS ont chargé en HTTP 200 sur le serveur statique local. Le parcours navigateur sur `sae-server` n’a pas été exécuté après les changements. | Après déploiement, ouvrir chaque URL HTTPS depuis `sae-client` et vérifier le contenu, les ressources et l’absence de 404 dans DevTools. |
| TLS-TRUST-01 | Non exécuté | `curl -k` ignore la validation de la chaîne et du nom du certificat ; le navigateur client n’a pas encore été vérifié en HTTPS. | Ouvrir `https://100.127.64.111/` dans le navigateur. L’avertissement est attendu avec le certificat auto-signé. Pour un certificat reconnu, configurer Tailscale Serve et utiliser le nom `*.ts.net`. |

## Prochains tests — ordre conseillé

1. **TLS-TRUST-01 / WEB-12** : dans le navigateur de `sae-client`, ouvrir `https://100.127.64.111/`, noter l’avertissement de certificat, faire `Ctrl+0`, maximiser la fenêtre et vérifier que le contenu n’est pas coupé.
2. **DEP-04, WEB-02, WEB-13** : après déploiement, ouvrir chaque page HTTPS et vérifier les ressources CSS/JS et la console sur le serveur distant ; liens et ressources ont déjà été contrôlés en prévisualisation locale.
3. **CAT-02, CAT-03, CAT-08, CAT-11, CAT-12** : vérifier les cartes, périodes et caractéristiques affichées ; résoudre l’écart domaine annuel/mensuel.
4. **AUTH-01, CLI-01 à CLI-03, AUTH-08** : se connecter avec `client@webclient.fr` / `sae2026`, vérifier le tableau de bord et ses onglets, puis se déconnecter.
5. **DOM-01, DOM-02, DOM-04** : tester un domaine disponible, un domaine déjà enregistré et une extension invalide.
6. **CART-01, CART-07, CART-10** : ajouter `hw-s`, recharger la page, retirer l’offre et vérifier le panier.
7. **ORD-01 à ORD-03, FACT-01, FACT-08** : uniquement en base de test, commander une offre, vérifier le paiement simulé, les statuts, le panier vidé et le PDF.
8. **Sécurité/isolation** : vérifier le refus anonyme (`401`), le refus de mutation sans CSRF (`403`) et l’impossibilité d’accéder aux données d’un autre client (`404`).

## Exécution complémentaire — suite REG automatisée

**Source du résultat :** sortie `tests/browser/run_reg_suite.py --admin-via-sudo` fournie par l’équipe dans la conversation. La date et l’identifiant du serveur ayant produit cette sortie ne sont pas indiqués; ces résultats sont donc consignés comme **exécution rapportée**, et non comme une exécution indépendante reproduite ici.

| Sous-suite / cas | Statut rapporté | Portée et limites |
|---|---|---|
| REG-07 — index de traçabilité | Réussi : 137 rattachements, identifiants uniques. | Contrôle documentaire uniquement; ne vérifie pas l’exécution ni la conformité fonctionnelle. |
| Checkout UI — REG-01/02/08/09/10/15/16 | Réussi, aucun échec. | Interface testée avec réponses API simulées. REG-01 n’est donc pas le parcours navigateur→API réelle→base jetable. |
| REG-06 — contrat API | Réussi : 128/128 assertions. | Suite de contrat/sécurité API telle qu’exécutée par le runner. |
| AUTH-01 à AUTH-20 | Réussis, aucun ignoré, aucun échec. | Les contrôles DB indiqués ont utilisé des schémas temporaires supprimés ensuite; le groupe inclut aussi des contrôles UI séparés. |
| CART-01 à CART-14 | Réussis, aucun échec. | Scénarios isolés; schémas et comptes temporaires supprimés selon la sortie. |
| ORD-01 à ORD-25 | Réussis, aucun échec ni cas non exécuté. | Scénarios isolés; le résultat ne prouve pas un parcours UI complet branché sur la même base. |
| FACT-01/02/03/07/08/09/11/16/18 | Réussis, aucun échec dans la sélection lancée. | Les cas UI utilisent des réponses API simulées; les cas backend utilisent fixtures ou schémas isolés. |
| FACT-04/05/06/10/12/13/14/15/17 | Non exécutés dans cette commande. | Ils ne doivent pas être marqués réussis sur la base de cette sortie. Plusieurs ont des tests individuels disponibles dans `tests/browser/test_fact_isolated_ui/`. |
| REG-01 + REG-17 | Réussis selon la sortie utilisateur fournie. | REG-01 : Playwright réel, front → API PHP → schéma MySQL jetable; onglets Services/Factures et PDF du propriétaire vérifiés. REG-17 : suppression limitée au client de campagne, données liées absentes et sentinelle préservée. La date exacte et le commit exécuté sur sae-server ne sont pas fournis. |
| REG-18 | Réussi selon la sortie utilisateur fournie. | Migrations appliquées sur schéma legacy non vide; données client/commande/facture conservées avec 2 migrations. Exécuté sur sae-server avec `--admin-via-sudo`; date et commit exacts non fournis. |

**Bilan REG :** REG-01 et REG-17 sont validés selon la sortie E2E réelle communiquée précédemment; REG-18 est maintenant également réussi selon la sortie fournie. Les trois cas sont terminés sur la base de ces résultats rapportés et ne sont pas assimilés aux tests UI avec fixtures simulées. Date et commit serveur restent à préciser pour une traçabilité complète. Les cas FACT listés « non exécutés » ne sont pas couverts par ces résultats REG.

### Cas REG validés par la sortie fournie

| Cas REG | Statut | Preuve consignée / limite |
|---|---|---|
| REG-02 | Réussi | UI Playwright : le panier vide est refusé, aucun panneau de confirmation n’apparaît; les suites CART-01 à CART-14 sont aussi rapportées réussies en schémas isolés. |
| REG-10 | Réussi (UI) | Réponse de refus simulée : message affiché, aucune confirmation, panier conservé et bouton réactivé. Cela valide la réaction du front, pas une passerelle de paiement externe. |
| REG-15 | Réussi (UI) | API fixture renvoie HTTP 409 pour catalogue modifié; message visible et aucune confirmation. |
| REG-16 | Réussi (UI) | Playwright utilise précédent/suivant; le panier reste présent et aucune commande n’est envoyée. |
| REG-13 | Non exécuté | Le run fourni n’inclut pas de téléchargement PDF client authentifié via l’interface. Les contrôles FACT/PDF présents ne remplacent pas ce scénario complet. |

Les statuts UI ci-dessus s’appuient sur des API fixtures simulées et ne sont pas des E2E complets. À la différence de ces cas, REG-01 E2E réel et REG-17 ont été rapportés réussis sur sae-server; REG-18 reste en attente.

## Prochaine suite conseillée

1. **Compléter d’abord les cas FACT automatisables qui n’étaient pas sélectionnés**, sur l’environnement autorisé par les tests isolés :

   ```bash
   python tests/browser/run_fact_suite.py --tests FACT-04 FACT-05 FACT-06 FACT-10 FACT-12 FACT-13 FACT-14 FACT-15 FACT-17
   ```

   Vérifier les prérequis du guide `tests/browser/test_fact_isolated_ui/README.md`; ne pas lancer contre une base de production. Consigner les cas en `Réussi`, `Échoué`, `Bloqué` ou `Non livré` selon la sortie réelle.

2. REG-01, REG-17 et REG-18 sont maintenant rapportés réussis sur `sae-server`; les trois cas REG couverts par ce runner sont terminés. Pour reproduire, `python tests/browser/test_reg_lifecycle.py --admin-via-sudo --tests REG-01` lance REG-01 et son nettoyage REG-17; REG-18 se relance seul avec `python tests/browser/test_reg_lifecycle.py --admin-via-sudo --tests REG-18`.
3. Conserver les sorties complètes et compléter date/commit réellement exécutés au prochain passage de traçabilité. Aucun autre cas REG n’est déclaré par ce runner.

Ne pas utiliser de comptes ou base de production pour ces scénarios mutateurs.

## Diagnostic du blocage REG-01 E2E rapporté

La sortie du serveur a montré `POST /api/cart` en HTTP 404 avec `Offre introuvable.`. L’API catalogue renvoyait pourtant bien `hw-s`. La cause était un décalage de nom de champ : le client JavaScript envoyait `offerId`, alors que `CartController` lit `offreId`. Le client API a été corrigé pour envoyer `offreId`, et la fixture Playwright REG checkout vérifie désormais explicitement ce contrat et échoue si la mauvaise clé revient.

**Mise à jour :** l’attente REG-01 est levée par une sortie Playwright réelle : REG-01 et REG-17 sont rapportés réussis sur `sae-server` avec schéma MySQL jetable. Une sortie ultérieure confirme aussi REG-18 réussi sur schéma legacy temporaire. Les dates et commits déployés ne sont pas précisés; cette réserve de traçabilité est conservée.

## Accès utiles

Depuis la VM cliente :

```bash
SERVER_IP=100.127.64.111
curl -k -i "https://$SERVER_IP/api/csrf"
curl -k -i "https://$SERVER_IP/api/offers"
```

Pour consulter tous les cas, utiliser [`PLAN_TESTS_MANUELS.md`](./PLAN_TESTS_MANUELS.md) et reporter les statuts dans [`MATRICE_EXECUTION.csv`](./MATRICE_EXECUTION.csv).
## Exécution complémentaire — mail Docker et sauvegarde

**Source :** sorties de commandes fournies par l’utilisateur sur `sae-server`. Le commit exact exécuté au build Docker et la date d’exécution ne sont pas consignés ici. Les tests modifient uniquement un compte Unix temporaire à l’intérieur du conteneur Docker; aucun compte hôte ni base SQL n’est touché.

| Cas | Résultat consigné | Portée / limite |
|---|---|---|
| MAIL-01 — build et lancement conteneur | Réussi | Build Docker achevé en 378.2 s; lancé avec `--network none`, sans ports publiés. |
| MAIL-02 — SMTP local | Réussi | Authentification TLS et envoi à soi-même sur le port 587. |
| MAIL-03 — IMAP local | Réussi | Message reçu et lu par IMAP STARTTLS dans l’INBOX du compte jetable. |
| MAIL-04 — quota Dovecot | Réussi | `doveadm quota get` affiche `User quota STORAGE 1 1048576 0`; aucune écriture de 1 GiB n’a été tentée. |
| MAIL-05 — limite 5 MiB | Réussi | Message supérieur à 5 MiB rejeté par SMTP. |
| MAIL-06 — nettoyage | Réussi | Compte temporaire et home supprimés; conteneur supprimé avec `--rm`. |
| MAIL-07 — réseau depuis `sae-client` | Non exécuté | Docker `--network none` n’évalue pas le chemin client → serveur ni le pare-feu. |
| MAIL-08 — mail sur les services de l’hôte | Non exécuté | La pile Docker est isolée; cette preuve ne valide pas l’authentification/livraison des démons hôte avec un compte temporaire. |
| BACKUP-01 — snapshot manuel | Réussi | Sortie utilisateur : `/var/backups/sae/2026-12-23` créé, `latest` pointe dessus, arbres `back`, `front`, `storage` et dump compressé `datamining.sql.gz` de 2.8K observés. |
| BACKUP-02 — planification/rétention | Réussi pour la planification (26/12/2026) | `journalctl -u cron` montre trois exécutions à `03:00:01` les 24, 25 et 26 décembre, et `/var/log/sae-backup.log` six lignes pour les trois instantanés correspondants ; rétention éprouvée sur instantanés synthétiques (181 jours purgé, 179 conservé). Le passage réel de six mois reste non prouvé. |
| BACKUP-03 — restauration | Réussi (hors campagne, 26/12/2026) | Au 11/12 aucun dump ni fichier n’avait été restauré. Depuis, le script a été exécuté sur `sae-server` : instantané `/var/backups/sae/2026-12-26` (28 066 698 octets), image locale `mariadb:10.11.19`, 13 tables restaurées dans `datamining`, sentinelle `restore_control` préservée, copie des fichiers identique, rétention 181/179 jours rejouée. Le contrôle de propreté a de plus trouvé un conteneur résiduel du 24/12 (état `Created`). Détail : rapport §4.15.8, transcriptions annexe F.4. |

**Conclusion limitée :** la copie Docker valide SMTP/IMAP/quota/limite et nettoyage au niveau de la pile isolée; le snapshot manuel est créé et pointe via `latest`. Ces résultats ne valident ni le pare-feu depuis une autre VM, ni une boîte sur les daemons hôte, ni la restauration. Les cas correspondants restent non exécutés comme indiqué dans la matrice.

## Envoi SMTP réel via Tailscale — résultat rapporté

Depuis `sae-vbox`, les ports IMAP 143 et SMTP submission 587 de `sae-server-vm` (100.64.0.4) sont rapportés ouverts. Le compte local `tbtest` a été authentifié en SMTP STARTTLS; un message adressé à `tbtest@dataminer.sae.fr` a ensuite été retrouvé dans l’INBOX avec le même identifiant UUID. Résultat communiqué par l’utilisateur, non rejoué indépendamment. La validation du certificat était désactivée dans le script de test et le compte reste présent sur le serveur. Cela prouve le parcours local SMTP→IMAP sur le réseau Tailscale, pas une livraison Internet ni l’envoi des notifications applicatives. Voir MAIL-09 réussi et MAIL-07/08 partiels dans la matrice.

### MAIL-08 — services mail hôte, résultat rapporté

L’utilisateur rapporte une exécution réussie de `sudo python3 tests/provisioning/test_mail_acceptance.py --local` sur `sae-server`: SMTP/STARTTLS, IMAP/STARTTLS, quota Dovecot (STORAGE limit 1048576; MESSAGE sans limite), rejet >5 MiB et nettoyage de `sae-mail-test-fc137197e4` avec son home. L’ancienne copie du script a utilisé le domaine par défaut `webclient.fr`; le compte manuel `tbtest` est resté présent. Le script a signalé que la validation du certificat TLS était désactivée. La preuve est rapportée, pas rejouée indépendamment.

### MAIL-07 — connectivité cliente, résultat rapporté

Depuis `sae-vbox`, l’utilisateur rapporte `OK` pour SMTP/25, SMTP submission/587 STARTTLS et IMAP/143 STARTTLS vers `100.64.0.4` (3/3). Aucun identifiant ni message n’a été utilisé. Le certificat TLS n’a pas été validé en mode labo; cela ne clôt pas le contrôle d’identité/certificat.
