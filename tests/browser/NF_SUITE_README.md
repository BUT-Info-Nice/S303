# Suite Playwright NF-01 à NF-14

La suite `run_nf_suite.py` crée une couverture browser-run pour chaque cas non fonctionnel du plan. Par défaut, elle n’envoie que des GET/HEAD/OPTIONS; les formulaires et mutations sont bloqués. Les données de NF-10 sont synthétiques. **NF-09 est interdit sur un hôte non local** et requiert un opt-in explicite; il ne charge pas le backend en parallèle (voir limites ci-dessous).

## Installation Python et navigateurs

Depuis la racine du dépôt, Linux Debian/Ubuntu :

```bash
python3 -m venv .venv-playwright
source .venv-playwright/bin/activate
python -m pip install --upgrade pip
python -m pip install -e '.[browser-test]'
python -m playwright install-deps chromium firefox webkit
python -m playwright install chromium firefox webkit
```

Si les dépendances système sont déjà installées, l’étape `install-deps` peut être omise. Installation ciblée :

```bash
python -m playwright install firefox
# ou
python -m playwright install chromium
python -m playwright install webkit
```

`webkit` est le moteur proche de Safari; Safari lui-même n’est disponible que sur macOS. Pour Microsoft Edge (optionnel, Chromium) : installez Edge depuis le dépôt officiel Microsoft, puis lancez Chromium Playwright avec `channel="msedge"` (non inclus dans ce runner par défaut).

## Exécution

```bash
# Les 14 cas, adresse par défaut SAE_BASE_URL ou http://datamining.sae.fr/
python tests/browser/run_nf_suite.py

# Cibler un environnement de recette explicitement
SAE_BASE_URL=http://127.0.0.1:8080/ python tests/browser/run_nf_suite.py

# Sélection modulaire
python tests/browser/run_nf_suite.py --tests NF-01 NF-02 NF-04 NF-06
python tests/browser/run_nf_suite.py --tests NF-08 --api-threshold-ms 2000

# Rejouer les cas précédemment en échec (NF-09 sera BLOQUÉ sur datamining.sae.fr)
python tests/browser/run_nf_suite.py --tests NF-05 NF-08 NF-09 NF-12 NF-14
```

### NF-09 : garde-fou charge

NF-09 est limité par défaut à `localhost`, `127.0.0.1` ou `::1`, avec opt-in `SAE_NF_ALLOW_LOCAL_LOAD=1`. Pour le serveur distant explicitement autorisé par l’utilisateur, `--allow-remote-load` n’accepte que `https://datamining.sae.fr/`. Toutes les requêtes vers d’autres hôtes et toutes les méthodes autres que GET/HEAD/OPTIONS sont bloquées. Sans autorisation/URL conforme, le cas est `ATTENTION/BLOQUÉ` et n’envoie aucune requête de charge. En cible autorisée, 1 à 50 navigations sont lancées simultanément; ce n’est pas un benchmark de capacité complet.

```bash
SAE_BASE_URL=http://127.0.0.1:8080/ \
SAE_NF_ALLOW_LOCAL_LOAD=1 \
python tests/browser/run_nf_suite.py --tests NF-09 --users 20
```

Pour exécuter le run distant explicitement autorisé vers le seul hôte approuvé, utiliser HTTPS et exactement 20 sessions :

```bash
python tests/browser/run_nf_suite.py --tests NF-09 --users 20 \\
  --allow-remote-load --ignore-https-errors --url https://datamining.sae.fr/
```

Ce run est en lecture seule (hôte différent et méthodes mutatives bloqués), mais il génère bien 20 navigations simultanées sur le serveur. `--ignore-https-errors` est requis uniquement si le certificat lab n’est pas approuvé; il permet les contrôles fonctionnels mais ne valide pas TLS et ne corrige pas le certificat. Ne pas l’exécuter pendant un incident ou une période de pointe. Il ne remplace pas un outil de charge concurrent (k6/Locust) ni une mesure complète de capacité backend.

## Interprétation / limites

Chaque contrôle rapporte OK/ÉCHEC et le code final est non nul en cas d’échec. NF-01/02/03 lancent Chromium, Firefox et WebKit et vérifient navigation réelle accueil→offres, navigation principale et débordement sur plusieurs largeurs. NF-04 parcourt les contrôles visibles des cinq pages publiques au clavier et vérifie l’atteignabilité/focus visible. NF-05 mesure tous les textes essentiels sélectionnés sur les thèmes clair et sombre. NF-06 inspecte les landmarks, titres, noms accessibles, labels et attributs alt sur les cinq pages; un vrai lecteur d’écran reste à vérifier manuellement. NF-07 ajoute 250 ms aux API et vérifie le rendu des cinq pages publiques. NF-08 mesure trois routes GET API. NF-09 lance 20 parcours catalogue→connexion en parallèle et observe les réponses 5xx. NF-10 injecte 36 services et factures et vérifie les listes/pagination; NF-11 vérifie des dates limites en Europe/Paris. NF-12 simule l’API de recherche et vérifie l’encodage et le rendu UTF-8, sans écriture partagée. NF-13 réutilise FACT-09 et vérifie le PDF généré, ses champs et une page; il ne vérifie pas l’ouverture du PDF depuis une session client. NF-14 vérifie l’avertissement `<noscript>`. Le runner affiche la durée de chaque cas et la durée totale. Les vérifications automatisées ne remplacent pas les essais assistifs manuels ni la validation TLS.
