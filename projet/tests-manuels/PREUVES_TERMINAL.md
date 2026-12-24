# Configurations et exécutions terminal

Les captures d’exécution sont produites par [`generer_preuves_terminal.py`](./generer_preuves_terminal.py). Le programme lance réellement la suite Python unitaire/dry-run (`unittest discover`), puis rend ses sorties stdout/stderr et son code retour. Il ne transforme pas les lignes de la matrice en résultats de terminal.

Exécution depuis la racine du dépôt :

```bash
python3 projet/tests-manuels/generer_preuves_terminal.py
```

Le programme ajoute ci-dessous les PNG créés lors de cette exécution. Il capture notamment `ip address`, `ip route`, `ping -c 3` vers le serveur documenté `100.64.0.4`, `tailscale ping`, la résolution de `dataminer.sae.fr` et des GET HTTP pour l’accueil et `/api/offers`. La cible pingable se change par `SAE_SERVER_IP`; l’URL HTTP par `SAE_BASE_URL`. Les configurations restent des liens directs vers les fichiers source, pas des sorties `cat` simulées. L’adresse `192.168.100.1` de l’exemple fourni appartient à un autre réseau et n’est donc pas reprise telle quelle.

Le contrôle facultatif des services et paramètres système de la VM est distinct : `bash projet/tests-manuels/test-vbox-safe.sh`. Il exige le helper de labo `/usr/local/sbin/sae-provision-customer`; si celui-ci manque, le contrôle s’arrête et le résultat ne doit pas être présenté comme une validation système réussie. Il est laissé hors de la suite automatique par défaut pour ne pas confondre les tests unitaires réussis avec un contrôle de VM bloqué.

## Sources de configuration

- SQL initial : [`projet/back/config/database.sql`](../back/config/database.sql)
- Migration domaine/offre annuelle : [`2026-12-22-domain-offer-annual.sql`](../back/config/migrations/2026-12-22-domain-offer-annual.sql)
- Migration console admin : [`20261220_admin_console.sql`](../back/migrations/20261220_admin_console.sql)
- Migration notifications client : [`20261220_client_notifications.sql`](../back/migrations/20261220_client_notifications.sql)
- Migration factures/avoirs : [`20261222_facturation_avoirs.sql`](../back/migrations/20261222_facturation_avoirs.sql)
- Règles Apache / réécriture : [`.htaccess`](../back/public/.htaccess)
- Génération de configuration Apache : [`apache.py`](../../sae_provision/setup_server/apache.py)
- Génération de configuration BIND : [`bind.py`](../../sae_provision/setup_server/bind.py)
- Génération de configuration MariaDB : [`database.py`](../../sae_provision/setup_server/database.py)
- Génération des sauvegardes : [`backups.py`](../../sae_provision/setup_server/backups.py)
- Génération de configuration mail : [`mail.py`](../../sae_provision/setup_server/mail.py)
- Configuration réseau : [`network.py`](../../sae_provision/setup_server/network.py)
- Configuration sécurité : [`security.py`](../../sae_provision/setup_server/security.py)
- Provisionnement applicatif : [`customer_resources.py`](../../sae_provision/customer_resources.py)
- Configuration VM : [`sae_vm/config.py`](../../sae_vm/config.py)
