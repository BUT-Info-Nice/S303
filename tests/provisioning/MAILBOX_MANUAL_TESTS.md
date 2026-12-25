# Vérification manuelle du parcours de création des boîtes mail

## Sources consultées

- [Sujet SAE, section 4.3 « Provisioning automatique »](../../cahier-des-charges/Cahier_des_charges_SAE_S3.01_DataMining.md) : demande la création des boîtes après commande payée et cite un formulaire dédié; section 4.7 fixe 5 Mo par message et 1 Go par boîte.
- [Documentation Dovecot — Simple Virtual User Installation](https://doc.dovecot.org/2.3/configuration_manual/howto/simple_virtual_install/) : décrit la séparation passdb/userdb, les Maildir et les quotas. Le serveur du projet utilise l’authentification locale et doit être testé dans sa configuration réelle, pas assimilé à cet exemple virtuel.
- [Documentation Dovecot — quota-plugin](https://doc.dovecot.org/2.3/settings/plugin/quota-plugin/) : précise les unités des règles de quota et les possibilités de configuration par utilisateur.

Le code crée des adresses générées à partir des identifiants techniques de client/service, plutôt qu’un alias choisi par formulaire. À la création, la confirmation affiche l’adresse, l’identifiant de connexion et le mot de passe initial. Dans l’espace client, l’adresse, l’identifiant et le quota restent consultables; le secret n’est pas réaffiché. Une réinitialisation change le mot de passe et le montre une seule fois. Le formulaire de choix de l’adresse n’est pas implémenté; ne pas présenter ce point comme couvert. Le service d’envoi de campagnes de mailing est distinct et hors de cette recette.

## Préconditions et sécurité

- J’effectue le test système uniquement sur la VM de laboratoire jetable, après vérification de son snapshot, de ses services mail et des paramètres de provisioning. Je ne lance pas ce parcours contre un serveur de production.
- Le mode système est explicitement activé (`SAE_PROVISIONING_MODE=system`) et l’opt-in de paiement simulé est réservé au laboratoire (`SAE_ALLOW_SIMULATED_PAYMENT_PROVISIONING=1`). Le paiement du site est une simulation, pas une transaction réelle.
- Je crée un compte de test dédié et vérifie avant le test que son identifiant de mailbox calculé n’existe pas déjà. Je ne réutilise pas de compte existant.
- J’utilise une offre d’hébergement de test avec au moins une boîte mail incluse. Je note la commande, l’adresse, le quota annoncé et la durée; je ne copie pas le mot de passe dans les journaux ou captures.

## Parcours manuel sur le site

1. Je me connecte avec le compte client de laboratoire, ouvre le catalogue puis ajoute au panier une offre d’hébergement qui inclut des boîtes.
2. Je vérifie dans le panier et le devis que l’offre et sa quantité sont correctes, puis je confirme la commande. Le règlement étant simulé, je note explicitement cette limite.
3. Je vérifie que la page affiche une commande traitée et un service actif. Pour chaque boîte effectivement provisionnée, la confirmation doit afficher une adresse et son mot de passe initial. Je vérifie que l’adresse a le domaine local attendu.
4. Je copie temporairement l’adresse et le secret dans un gestionnaire de mots de passe de test, puis je me connecte au serveur IMAP avec un client mail configuré sur les ports et le TLS du laboratoire. Je vérifie la connexion et l’accès à la boîte, sans exposer le secret.
5. Je vérifie le quota côté serveur avec `doveadm quota get -u <adresse-ou-login>` et compare la limite au maximum de 1 Gio attendu. Je vérifie également le quota de système de fichiers si celui-ci est la protection retenue par la configuration de la VM.
6. Je teste les limites de taille avec des messages de test inoffensifs : un message inférieur ou égal à 5 Mio doit pouvoir être soumis; un message dépassant cette limite doit être refusé. Je tiens compte du fait que l’encodage MIME peut augmenter la taille transférée et consigne la taille réellement observée.
7. Dans l’espace client, j’ouvre l’onglet **Services** puis la section **Mes boîtes mail**. Je vérifie que l’adresse, l’identifiant et le quota sont encore visibles après rechargement, sans que le mot de passe initial ne réapparaisse.
8. Je clique sur **Réinitialiser le mot de passe**, confirme l’avertissement, puis vérifie que le nouveau secret s’affiche une seule fois. Je vérifie qu’il permet une nouvelle connexion IMAP et que l’ancien secret ne fonctionne plus. Après rechargement, le nouveau secret ne doit plus être visible.
9. Je supprime les données temporaires et restaure le snapshot de la VM de test. Je ne supprime pas manuellement un compte qui ne serait pas celui créé par ce test.

## Cas négatifs à vérifier

- Mode simulation : la commande ne doit pas prétendre qu’une boîte système est créée et ne doit pas afficher de mot de passe de boîte.
- Helper absent, refus sudo ou service mail indisponible : la commande doit rester signalée en attente; aucun secret ne doit être présenté comme utilisable.
- Offre sans boîtes : aucune adresse ni mot de passe de boîte ne doit apparaître.
- Réinitialisation sans l’opt-in dédié (`SAE_ALLOW_MAILBOX_PASSWORD_RESET=1`) : le nouveau mot de passe ne doit pas être modifié ni renvoyé.
- Un mot de passe ne doit jamais être rendu dans l’historique des commandes/services, ni dans les logs.

Cette procédure est un plan de test, pas un compte rendu d’exécution. Les points ci-dessus ne sont pas réputés validés tant qu’ils ne sont pas réellement exécutés et consignés dans la matrice de tests manuels.
