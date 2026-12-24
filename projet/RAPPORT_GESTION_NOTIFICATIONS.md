# Rapport — Centre de notifications client

**Statut :** fonctionnalité implémentée dans le dépôt; la migration doit être appliquée sur toute base déjà créée avant utilisation.  
**Canal :** notification interne à l’application uniquement; aucun courriel n’est envoyé.

## 1. Objectif et périmètre

Permettre à un administrateur d’adresser un message à un compte client et au client de le consulter dans son Espace client. Le centre distingue les notifications **non lues** et **lues**; le client peut marquer un message comme lu.

La solution conserve le périmètre simulé du projet : elle ne dépend ni d’un serveur SMTP ni d’un service externe. Le message est réellement accessible au client connecté dans l’application; l’état « lu » est conservé en base.

## 2. Parcours administrateur

1. Dans Administration, ouvrir **Notifications**.
2. Sélectionner un client et saisir un message (1 à 2 000 caractères).
3. Cliquer **Enregistrer la notification**.
4. Le serveur insère le message pour le compte choisi, l’ajoute au journal d’audit administrateur et répond avec son identifiant. L’interface confirme qu’il apparaîtra dans le centre client et précise qu’aucun courriel n’est envoyé.

Le titre créé est « Message de l’administration ». L’enregistrement ne déclenche pas de livraison SMTP.

## 3. Parcours client

1. Une cloche dans l’en-tête donne accès à l’onglet **Notifications** du tableau de bord. Elle devient pleine lorsqu’au moins une notification existe; sa bulle bleue affiche le nombre de non lues.
2. Le client peut ouvrir l’onglet ou le lien latéral **Notifications**. Une recherche par texte, un filtre toutes/non lues/lues et un tri chronologique l’aident à retrouver un message.
3. Le navigateur charge uniquement les notifications appartenant au compte connecté.
4. Chaque carte affiche le titre, le message, la date et l’état **Non lue** ou **Lue**. Un compteur signale les notifications non lues.
5. Pour une notification non lue, le client choisit **Marquer comme lue**. L’état est mis à jour sur le serveur, la carte et le compteur sont rafraîchis.
6. Sans notification, un état vide explicite est présenté.

## 4. API et autorisations

| Méthode | Route | Usage | Accès |
|---|---|---|---|
| `POST` | `/api/admin/notifications` | Créer une notification pour le client indiqué | Jeton Bearer administrateur |
| `GET` | `/api/notifications` | Lister les notifications du client connecté et le nombre de non lues | Session client |
| `POST` | `/api/notifications/{id}/read` | Marquer une notification comme lue | Session client + CSRF |

Le serveur détermine le propriétaire à partir de la session, jamais d’un identifiant fourni par le navigateur pour le listing. La mise à jour inclut à la fois l’identifiant de notification et l’identifiant du client connecté; une notification appartenant à un autre compte répond comme introuvable. La mutation de lecture exige un jeton CSRF. Les messages sont rendus avec `textContent` côté navigateur, pas interprétés comme du HTML.

## 5. Stockage

La table `client_notifications` contient :

- `id` : identifiant de notification;
- `client_id` : propriétaire, avec clé étrangère vers `clients` et suppression en cascade;
- `title` et `message`;
- `created_at` : date d’enregistrement;
- `read_at` : date de lecture, `NULL` tant que le message est non lu.

Des index couvrent l’ordre chronologique par client et la recherche des non lues. Le schéma de création est dans `back/config/database.sql`; la migration pour les bases existantes est `back/migrations/20261220_client_notifications.sql`.

## 6. Journal et audit

La création ajoute une entrée dans `admin_audit_log` avec l’action `client_notification_created` et l’identifiant de la notification. Le centre de notifications de la base est la source de vérité pour l’affichage et l’état lu/non lu. Il n’y a pas de statut d’envoi courriel, puisqu’aucun courriel ne part.

## 7. Déploiement d’une base existante

Depuis la racine du dépôt sur l’hôte qui peut se connecter à la base de l’application, appliquer la migration en utilisant les mêmes paramètres `DB_HOST`, `DB_PORT`, `DB_USER` et `DB_NAME` que l’application. L’option `--password` demande le mot de passe de façon interactive; ne pas mettre le mot de passe dans la commande ni dans l’historique du shell :

```sh
mariadb --host="${DB_HOST:-127.0.0.1}" \
  --port="${DB_PORT:-3306}" \
  --user="${DB_USER:-sae}" \
  --password "${DB_NAME:-datamining}" \
  < projet/back/migrations/20261220_client_notifications.sql
```

Vérification de présence de la table :

```sh
mariadb --host="${DB_HOST:-127.0.0.1}" \
  --port="${DB_PORT:-3306}" \
  --user="${DB_USER:-sae}" \
  --password "${DB_NAME:-datamining}" \
  --execute="SHOW TABLES LIKE 'client_notifications';"
```

Cette migration crée uniquement la nouvelle table; elle ne supprime ni ne modifie les comptes ou les données existantes. Les nouvelles bases doivent aussi être créées à partir du schéma `back/config/database.sql` à jour.

## 8. Vérifications et limites connues

Vérifications locales effectuées pendant l’implémentation : contrôles syntaxiques JavaScript (`node --check`), compilation syntaxique Python des tests modifiés (`py_compile`) et `git diff --check`. Des tests navigateur simulés ont été ajoutés pour l’affichage, le compteur, le marquage lu/non lu et la création côté administration.

Les tests Playwright, les contrôles PHP et l’application de la migration à une base réelle n’ont pas été exécutés dans cet environnement. Le fonctionnement après déploiement dépend donc de l’application effective de la migration. Aucun vrai courriel, SMS, notification push ou accusé de réception externe n’est généré.
