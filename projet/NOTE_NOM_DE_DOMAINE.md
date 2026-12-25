# Note de nommage du domaine principal — projet DataMining

**Nom principal déclaré pour le site SAE : `dataminer.sae.fr`.**  
**Nature :** nom d’hôte interne de laboratoire, à résoudre par DNS interne ou par `/etc/hosts` tant qu’aucun DNS contrôlé n’est déployé.

## Décision de nommage

À compter de cette mise à jour, la documentation du projet doit prendre `dataminer.sae.fr` comme nom principal du site et de l’API DataMining. Ce choix décrit le nom interne voulu pour l’application ; il ne prouve ni la propriété ni le contrôle public du domaine parent `sae.fr`.

Le nom `datamining.sae.fr` a été utilisé et testé antérieurement comme alias local de laboratoire. Il est désormais considéré comme **ancien nom de test**. Les tests et sorties historiques qui le citent restent inchangés pour conserver une trace fidèle de ce qui a réellement été testé ; ils ne valent pas validation de `dataminer.sae.fr`.

## État de migration à ne pas confondre avec la décision

La configuration et le certificat actuellement déployés ont été attestés pour `datamining.sae.fr`, avec le SAN `DNS:datamining.sae.fr`. Ils ne couvrent pas `dataminer.sae.fr`. Le nom principal déclaré ne doit donc pas être considéré comme opérationnel en HTTP ou HTTPS tant que les changements suivants n’ont pas été réalisés et retestés :

1. ajouter la résolution interne `dataminer.sae.fr` vers l’adresse Tailscale de `sae-server` ;
2. ajouter ce nom aux VirtualHosts Apache HTTP et HTTPS ;
3. émettre un certificat dont le SAN contient `DNS:dataminer.sae.fr` ;
4. distribuer et approuver la nouvelle autorité/certificat dans `sae-client` et dans le provisionnement des futures VM ;
5. retester l’accueil, l’API et TLS strict (`curl` sans `-k`) depuis la VM cliente ;
6. mettre à jour le fichier de certificat de référence et la validation du nom dans `install-vm.sh` après validation du nouveau certificat.

Pendant une période de transition, l’ancien alias peut subsister s’il est nécessaire, mais il doit être identifié comme ancien et ne pas être présenté comme le domaine principal.

## Noms distincts

- `dataminer.sae.fr` : nom principal interne déclaré pour l’application web/API DataMining.
- `datamining.sae.fr` : ancien alias local de test, utilisé dans des validations antérieures.
- `webclient.fr` : domaine de démonstration distinct employé dans certains exemples de boîtes mail, dans le cahier des charges et dans les configurations DNS internes. Il n’est pas remplacé automatiquement par le nom du site.
- `datamining.fr` : ancien nom recommandé dans une note antérieure et utilisé dans certaines adresses de contact fictives. Il ne constitue pas le nom principal retenu ici, ni une affirmation d’enregistrement ou de contrôle public.

L’enregistrement auprès d’un registre officiel et toute modification du DNS public restent hors périmètre SAE. Seule la configuration et la validation du nom interne sont visées.

## Sources de contexte

- `cahier-des-charges/Cahier_des_charges_SAE_S3.01_DataMining.md` : exemples de domaine et d’adresses mail, sans nom principal obligatoire.
- `cahier-des-charges/docs/RAPPORT_CONNEXION_VM_HEADSCALE.md` : preuve historique concernant l’ancien alias `datamining.sae.fr` et la connectivité VM.
- `cahier-des-charges/docs/FICHE_FONCTIONNALITE_GESTION_CERTIFICATS_TLS.md` : état du certificat ancien et plan de migration TLS.
