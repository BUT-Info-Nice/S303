# Rappel — rôles du serveur et du client

- **Serveur (`sae-server`)** : héberge et exécute le backend, l’API et la base de données SQL. Les vérifications ou commandes d’administration concernant Apache, PHP, MySQL/MariaDB et les fichiers du serveur se font sur cette VM.
- **Client (`sae-client`)** : sert à accéder à l’application avec un navigateur et à exécuter les tests côté utilisateur. Il n’héberge pas la base de données ni le backend.

En bref : **le serveur traite et stocke les données ; le client affiche l’application dans le navigateur.**
