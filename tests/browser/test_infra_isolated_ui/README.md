# Suite INFRA — diagnostics Bash du serveur

Utilise les scripts de diagnostic déjà présents dans le dépôt :

- Tous les cas : `python3 tests/browser/run_infra_suite.py`
- Un cas : `python3 tests/browser/run_infra_suite.py --tests INFRA-07`
- Plusieurs cas : `python3 tests/browser/run_infra_suite.py --tests INFRA-02 INFRA-07 INFRA-20`
- À partir d’un cas : `python3 tests/browser/run_infra_suite.py --from INFRA-09`

Le lanceur délègue à `cahier-des-charges/scripts/test-suite-server.sh` et `verif_server.sh`, qui contrôlent les services réellement installés (Apache, PHP/API, MariaDB, BIND/DNS, Postfix/Dovecot, SSH, quotas, sauvegardes). Le script de diagnostic serveur est actuellement indivisible : une sélection d’un ou plusieurs identifiants affiche le périmètre associé, puis exécute **une seule fois** le diagnostic complet pour éviter de répéter les commandes système.

Ces scripts de vérification sont en lecture seule : ils font des GET/SELECT, inspectent configuration et état de services. Le runner ne lance aucun des scripts `setup_*` / `install_*`, ne crée ni ne recrée de base, n’envoie pas de courriel, ne déclenche pas de sauvegarde/restauration et ne change pas DNS/SSH. Les opérations de bout en bout explicitement exclues par le script Bash ne sont pas déclarées réussies par ce runner.

Pour exécuter sur le serveur depuis un compte nécessitant sudo, initialiser l’autorisation interactive avant l’exécution (`sudo -v`). Variables optionnelles conservées : `SAE_SERVER_ROOT`, `SAE_BACK_DIR`, `SAE_FRONT_DIR`, `SAE_TEST_BACK_DIR`, `SAE_API_URL`, `DB_NAME`, `INFRA_SUDO=0` (ne pas élever les privilèges) et `INFRA_SUITE_TIMEOUT`.
