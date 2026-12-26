-- DataMining: contrôles de conformité SQL en lecture seule.
-- Compatible MySQL/MariaDB. Connexionner explicitement à la base de recette,
-- puis exécuter ce fichier avec le client mysql/mariadb.
-- Chaque ligne retourne: ID | contrôle | PASS/FAIL | détails.
-- Ce fichier ne crée/modifie/supprime aucune donnée métier.

SELECT 'SQL-01' AS id, 'Schéma datamining sélectionné' AS controle,
       IF(DATABASE() = 'datamining', 'PASS', 'FAIL') AS resultat,
       COALESCE(DATABASE(), '<aucune base>') AS details;

SELECT 'SQL-02' AS id, 'Tables métier et auxiliaires présentes' AS controle,
       IF(COUNT(*) = 13, 'PASS', 'FAIL') AS resultat,
       CONCAT('présentes=', COUNT(*), '/13') AS details
FROM information_schema.tables
WHERE table_schema = DATABASE()
  AND table_name IN ('clients','offres','commandes','commande_lignes','services','domaines','factures','facture_lignes','avoirs','client_notifications','admin_audit_log','admin_campaign_controls','pages_recherche');

SELECT 'SQL-03' AS id, 'Tables principales en moteur transactionnel InnoDB' AS controle,
       IF(COUNT(*) = 13, 'PASS', 'FAIL') AS resultat,
       CONCAT('InnoDB=', COUNT(*), '/13') AS details
FROM information_schema.tables
WHERE table_schema = DATABASE()
  AND table_name IN ('clients','offres','commandes','commande_lignes','services','domaines','factures','facture_lignes','avoirs','client_notifications','admin_audit_log','admin_campaign_controls','pages_recherche')
  AND engine = 'InnoDB';

SELECT 'SQL-04' AS id, 'Colonnes indispensables présentes' AS controle,
       IF(COUNT(*) = 36, 'PASS', 'FAIL') AS resultat,
       CONCAT('présentes=', COUNT(*), '/36') AS details
FROM information_schema.columns
WHERE table_schema = DATABASE()
  AND ((table_name='clients' AND column_name IN ('id','email','mot_de_passe','est_actif'))
    OR (table_name='offres' AND column_name IN ('id','type','prix_ht','periode','actif'))
    OR (table_name='commandes' AND column_name IN ('id','client_id','total_ht','total_ttc','statut','reference'))
    OR (table_name='commande_lignes' AND column_name IN ('commande_id','offre_id','qte','prix_ht'))
    OR (table_name='services' AND column_name IN ('client_id','offre_id','statut'))
    OR (table_name='factures' AND column_name IN ('client_id','numero','montant_ht','montant_ttc','statut','date_emission','echeance'))
    OR (table_name='facture_lignes' AND column_name IN ('facture_id','offre_id','qte','prix_unitaire_ht','total_ht','periode','duree_mois')));

SELECT 'SQL-05' AS id, 'Catalogue contient au moins une offre active' AS controle,
       IF(COUNT(*) > 0, 'PASS', 'FAIL') AS resultat, CONCAT('actives=', COUNT(*)) AS details
FROM offres WHERE actif = 1;

SELECT 'SQL-06' AS id, 'Types d’offre autorisés' AS controle,
       IF(COUNT(*) = 0, 'PASS', 'FAIL') AS resultat, CONCAT('invalides=', COUNT(*)) AS details
FROM offres WHERE type NOT IN ('espace','serveur','base','domaine','mail') OR type IS NULL;

SELECT 'SQL-07' AS id, 'Périodes d’offre autorisées' AS controle,
       IF(COUNT(*) = 0, 'PASS', 'FAIL') AS resultat, CONCAT('invalides=', COUNT(*)) AS details
FROM offres WHERE periode NOT IN ('mensuel','annuel') OR periode IS NULL;

SELECT 'SQL-08' AS id, 'Prix et quotas du catalogue non négatifs' AS controle,
       IF(COUNT(*) = 0, 'PASS', 'FAIL') AS resultat, CONCAT('lignes invalides=', COUNT(*)) AS details
FROM offres WHERE prix_ht < 0 OR COALESCE(espace_mo,0) < 0 OR COALESCE(courriels,0) < 0
   OR COALESCE(bases,0) < 0 OR COALESCE(cpus,0) < 0 OR COALESCE(ram_go,0) < 0 OR COALESCE(stockage_go,0) < 0;

SELECT 'SQL-09' AS id, 'Indicateurs booléens du catalogue dans {0,1}' AS controle,
       IF(COUNT(*) = 0, 'PASS', 'FAIL') AS resultat, CONCAT('lignes invalides=', COUNT(*)) AS details
FROM offres WHERE actif NOT IN (0,1) OR featured NOT IN (0,1);

SELECT 'SQL-10' AS id, 'E-mails clients non vides et uniques' AS controle,
       IF((SELECT COUNT(*) FROM clients WHERE TRIM(email) = '') = 0
          AND (SELECT COUNT(*) FROM (SELECT email FROM clients GROUP BY email HAVING COUNT(*) > 1) d) = 0,
          'PASS', 'FAIL') AS resultat,
       CONCAT('vides=', (SELECT COUNT(*) FROM clients WHERE TRIM(email) = ''),
              ', doublons=', (SELECT COUNT(*) FROM (SELECT email FROM clients GROUP BY email HAVING COUNT(*) > 1) d)) AS details;

SELECT 'SQL-11' AS id, 'Clients avec indicateur actif binaire et hash non vide' AS controle,
       IF(COUNT(*) = 0, 'PASS', 'FAIL') AS resultat, CONCAT('invalides=', COUNT(*)) AS details
FROM clients WHERE est_actif NOT IN (0,1) OR TRIM(mot_de_passe) = '';

SELECT 'SQL-12' AS id, 'Références et états de commandes valides' AS controle,
       IF(COUNT(*) = 0, 'PASS', 'FAIL') AS resultat, CONCAT('invalides=', COUNT(*)) AS details
FROM commandes WHERE TRIM(reference) = '' OR statut NOT IN ('en_attente','payee','provisionnee','annulee');

SELECT 'SQL-13' AS id, 'Totaux de commande positifs ou nuls et TTC >= HT' AS controle,
       IF(COUNT(*) = 0, 'PASS', 'FAIL') AS resultat, CONCAT('invalides=', COUNT(*)) AS details
FROM commandes WHERE total_ht < 0 OR total_ttc < total_ht;

SELECT 'SQL-14' AS id, 'Client de chaque commande existant' AS controle,
       IF(COUNT(*) = 0, 'PASS', 'FAIL') AS resultat, CONCAT('orphelines=', COUNT(*)) AS details
FROM commandes c LEFT JOIN clients cl ON cl.id=c.client_id WHERE cl.id IS NULL;

SELECT 'SQL-15' AS id, 'Lignes de commande: quantité positive et prix non négatif' AS controle,
       IF(COUNT(*) = 0, 'PASS', 'FAIL') AS resultat, CONCAT('invalides=', COUNT(*)) AS details
FROM commande_lignes WHERE qte < 1 OR prix_ht < 0;

SELECT 'SQL-16' AS id, 'Chaque ligne référence une commande existante' AS controle,
       IF(COUNT(*) = 0, 'PASS', 'FAIL') AS resultat, CONCAT('orphelines=', COUNT(*)) AS details
FROM commande_lignes l LEFT JOIN commandes c ON c.id=l.commande_id WHERE c.id IS NULL;

SELECT 'SQL-17' AS id, 'Chaque ligne référence une offre existante' AS controle,
       IF(COUNT(*) = 0, 'PASS', 'FAIL') AS resultat, CONCAT('orphelines=', COUNT(*)) AS details
FROM commande_lignes l LEFT JOIN offres o ON o.id=l.offre_id WHERE o.id IS NULL;

SELECT 'SQL-18' AS id, 'Montant HT des commandes cohérent avec les lignes (écart > 0,02€)' AS controle,
       IF(COUNT(*) = 0, 'PASS', 'FAIL') AS resultat, CONCAT('écarts=', COUNT(*)) AS details
FROM commandes c
JOIN (SELECT commande_id, ROUND(SUM(qte * prix_ht), 2) AS lignes_ht FROM commande_lignes GROUP BY commande_id) x ON x.commande_id=c.id
WHERE ABS(c.total_ht - x.lignes_ht) > 0.02;

SELECT 'SQL-19' AS id, 'Services: états autorisés et client existant' AS controle,
       IF(COUNT(*) = 0, 'PASS', 'FAIL') AS resultat, CONCAT('invalides/orphelins=', COUNT(*)) AS details
FROM services s LEFT JOIN clients c ON c.id=s.client_id
WHERE c.id IS NULL OR s.statut NOT IN ('actif','suspendu','en_attente');

SELECT 'SQL-20' AS id, 'Chaque service référence une offre existante' AS controle,
       IF(COUNT(*) = 0, 'PASS', 'FAIL') AS resultat, CONCAT('orphelins=', COUNT(*)) AS details
FROM services s LEFT JOIN offres o ON o.id=s.offre_id WHERE o.id IS NULL;

SELECT 'SQL-21' AS id, 'Domaines uniques, rattachés à un client, état autorisé' AS controle,
       IF((SELECT COUNT(*) FROM domaines d LEFT JOIN clients c ON c.id=d.client_id WHERE c.id IS NULL OR d.statut NOT IN ('disponible','enregistre','expire')) = 0
          AND (SELECT COUNT(*) FROM (SELECT nom,extension FROM domaines GROUP BY nom,extension HAVING COUNT(*) > 1) x) = 0,
          'PASS','FAIL') AS resultat,
       CONCAT('orphelins/états invalides=', (SELECT COUNT(*) FROM domaines d LEFT JOIN clients c ON c.id=d.client_id WHERE c.id IS NULL OR d.statut NOT IN ('disponible','enregistre','expire')),
              ', doublons=', (SELECT COUNT(*) FROM (SELECT nom,extension FROM domaines GROUP BY nom,extension HAVING COUNT(*) > 1) x)) AS details;

SELECT 'SQL-22' AS id, 'Factures: numéro non vide, montants cohérents, échéance >= émission' AS controle,
       IF(COUNT(*) = 0, 'PASS', 'FAIL') AS resultat, CONCAT('invalides=', COUNT(*)) AS details
FROM factures WHERE TRIM(numero) = '' OR montant_ht < 0 OR montant_ttc < montant_ht OR echeance < date_emission
   OR statut NOT IN ('payee','impayee','en_attente') OR type NOT IN ('mensuelle','ponctuelle','annuelle');

SELECT 'SQL-23' AS id, 'Factures rattachées à un client existant' AS controle,
       IF(COUNT(*) = 0, 'PASS', 'FAIL') AS resultat, CONCAT('orphelines=', COUNT(*)) AS details
FROM factures f LEFT JOIN clients c ON c.id=f.client_id WHERE c.id IS NULL;

SELECT 'SQL-24' AS id, 'Avoirs rattachés à une facture avec montants positifs' AS controle,
       IF(COUNT(*) = 0, 'PASS', 'FAIL') AS resultat, CONCAT('invalides/orphelins=', COUNT(*)) AS details
FROM avoirs a LEFT JOIN factures f ON f.id=a.facture_id
WHERE f.id IS NULL OR a.montant_ht <= 0 OR a.montant_ttc <= 0 OR a.montant_ttc > f.montant_ttc OR TRIM(a.motif) = '';

SELECT 'SQL-25' AS id, 'Cumul des avoirs TTC ne dépasse pas la facture' AS controle,
       IF(COUNT(*) = 0, 'PASS', 'FAIL') AS resultat, CONCAT('factures dépassées=', COUNT(*)) AS details
FROM (SELECT f.id, f.montant_ttc, SUM(a.montant_ttc) AS avoirs_ttc
      FROM factures f JOIN avoirs a ON a.facture_id=f.id GROUP BY f.id,f.montant_ttc
      HAVING SUM(a.montant_ttc) > f.montant_ttc + 0.01) x;

SELECT 'SQL-26' AS id, 'Notifications rattachées à un client et contenu non vide' AS controle,
       IF(COUNT(*) = 0, 'PASS', 'FAIL') AS resultat, CONCAT('invalides/orphelines=', COUNT(*)) AS details
FROM client_notifications n LEFT JOIN clients c ON c.id=n.client_id
WHERE c.id IS NULL OR TRIM(n.title) = '' OR TRIM(n.message) = '' OR (n.read_at IS NOT NULL AND n.read_at < n.created_at);

SELECT 'SQL-27' AS id, 'Compteurs de rappels non négatifs' AS controle,
       IF(COUNT(*) = 0, 'PASS', 'FAIL') AS resultat, CONCAT('invalides=', COUNT(*)) AS details
FROM factures WHERE rappel_count < 0;

SELECT 'SQL-28' AS id, 'Numéros de facture uniques' AS controle,
       IF(COUNT(*) = 0, 'PASS', 'FAIL') AS resultat, CONCAT('groupes dupliqués=', COUNT(*)) AS details
FROM (SELECT numero FROM factures GROUP BY numero HAVING COUNT(*) > 1) x;

SELECT 'SQL-29' AS id, 'Relations physiques attendues déclarées en contraintes FK' AS controle,
       IF(COUNT(*) = 8, 'PASS', 'FAIL') AS resultat, CONCAT('FK trouvées=', COUNT(*), '/8') AS details
FROM information_schema.key_column_usage
WHERE table_schema=DATABASE() AND referenced_table_name IS NOT NULL
  AND ((table_name='commandes' AND column_name='client_id' AND referenced_table_name='clients')
    OR (table_name='commande_lignes' AND column_name='commande_id' AND referenced_table_name='commandes')
    OR (table_name='services' AND column_name='client_id' AND referenced_table_name='clients')
    OR (table_name='domaines' AND column_name='client_id' AND referenced_table_name='clients')
    OR (table_name='factures' AND column_name='client_id' AND referenced_table_name='clients')
    OR (table_name='avoirs' AND column_name='facture_id' AND referenced_table_name='factures')
    OR (table_name='facture_lignes' AND column_name='facture_id' AND referenced_table_name='factures')
    OR (table_name='client_notifications' AND column_name='client_id' AND referenced_table_name='clients'));

SELECT 'SQL-30' AS id, 'Index uniques clés du schéma présents' AS controle,
       IF(COUNT(*) >= 5, 'PASS', 'FAIL') AS resultat, CONCAT('index uniques=', COUNT(*)) AS details
FROM information_schema.statistics
WHERE table_schema=DATABASE() AND non_unique=0
  AND ((table_name='clients' AND column_name='email')
    OR (table_name='commandes' AND column_name='reference')
    OR (table_name='factures' AND column_name='numero')
    OR (table_name='avoirs' AND column_name='numero')
    OR (table_name='admin_campaign_controls' AND column_name='campaign_id')
    OR (table_name='pages_recherche' AND column_name='label'));

SELECT 'SQL-31' AS id, 'Détail de facture cohérent avec le montant HT facturé' AS controle,
       IF(COUNT(*) = 0, 'PASS', 'FAIL') AS resultat,
       CONCAT('incohérentes=', COUNT(*)) AS details
FROM factures f
JOIN (SELECT facture_id, SUM(total_ht) AS total FROM facture_lignes GROUP BY facture_id) l
  ON l.facture_id = f.id
WHERE ROUND(l.total, 2) <> ROUND(f.montant_ht, 2);

SELECT 'SQL-32' AS id, 'Déclinaisons SGBD du catalogue présentes (CDC §4.1)' AS controle,
       IF(COUNT(*) = 2, 'PASS', 'FAIL') AS resultat,
       CONCAT('déclinaisons=', COUNT(*), '/2') AS details
FROM offres
WHERE id IN ('sgbd-msql', 'sgbd-pgsql')
  AND type = 'base' AND actif = 1 AND prix_ht = 10.00 AND periode = 'mensuel' AND bases >= 1;

SELECT 'SQL-33' AS id, 'Offre générique base supprimée du catalogue' AS controle,
       IF(COUNT(*) = 0, 'PASS', 'FAIL') AS resultat,
       CONCAT('offres génériques restantes=', COUNT(*)) AS details
FROM offres WHERE id = 'base';

SELECT 'SQL-34' AS id, 'Lignes de facture rattachées à une offre existante' AS controle,
       IF(COUNT(*) = 0, 'PASS', 'FAIL') AS resultat,
       CONCAT('lignes orphelines=', COUNT(*)) AS details
FROM facture_lignes fl
LEFT JOIN offres o ON o.id = fl.offre_id
WHERE o.id IS NULL;

SELECT 'SQL-35' AS id, 'Service SGBD du catalogue porteur d''un moteur connu' AS controle,
       IF(COUNT(*) = 0, 'PASS', 'FAIL') AS resultat,
       CONCAT('services sans moteur=', COUNT(*)) AS details
FROM services s
JOIN offres o ON o.id = s.offre_id
WHERE o.id IN ('sgbd-msql', 'sgbd-pgsql')
  AND (s.ressource IS NULL
       OR JSON_UNQUOTE(JSON_EXTRACT(s.ressource, '$.type')) NOT IN ('mysql', 'pgsql'));

SELECT 'SQL-36' AS id, 'Moteur du service cohérent avec son offre SGBD' AS controle,
       IF(COUNT(*) = 0, 'PASS', 'FAIL') AS resultat,
       CONCAT('incohérents=', COUNT(*)) AS details
FROM services s
JOIN offres o ON o.id = s.offre_id
WHERE (o.id = 'sgbd-msql' AND JSON_UNQUOTE(JSON_EXTRACT(s.ressource, '$.type')) <> 'mysql')
   OR (o.id = 'sgbd-pgsql' AND JSON_UNQUOTE(JSON_EXTRACT(s.ressource, '$.type')) <> 'pgsql');
