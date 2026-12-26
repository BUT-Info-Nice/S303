-- =====================================================================
-- 2026-12-26-sgbd-offers.sql — déclinaisons SGBD du catalogue (MySQL/MariaDB)
-- =====================================================================
-- Cahier des charges §4.1 : deux déclinaisons distinctes, SGBD-MSQL (MySQL) et
-- SGBD-PGSQL (PostgreSQL), 10 €/mois, une base et un compte SGBD par unité
-- commandée. L'ancienne offre générique `base` (« MySQL ou PostgreSQL ») est
-- remplacée ; les services, lignes de commande et lignes de facture qui la
-- référencent sont repris par `sgbd-msql` : la migration ne peut pas deviner le moteur
-- d'origine d'un service générique, elle choisit donc la déclinaison historique MySQL.
--
-- À appliquer aux bases existantes avant de redémarrer l'application :
--   mysql datamining < projet/back/config/migrations/2026-12-26-sgbd-offers.sql
-- =====================================================================

INSERT INTO `offres`
  (`id`, `type`, `nom`, `description`, `prix_ht`, `periode`, `espace_mo`, `courriels`, `bases`, `featured`, `actif`)
VALUES
  ('sgbd-msql', 'base', 'SGBD-MSQL', 'Base de données MySQL — compte SGBD et accès phpMyAdmin', 10.00, 'mensuel', 0, 0, 1, 0, 1),
  ('sgbd-pgsql', 'base', 'SGBD-PGSQL', 'Base de données PostgreSQL — compte SGBD dédié', 10.00, 'mensuel', 0, 0, 1, 0, 1)
ON DUPLICATE KEY UPDATE
  `type` = 'base',
  `nom` = VALUES(`nom`),
  `description` = VALUES(`description`),
  `prix_ht` = VALUES(`prix_ht`),
  `periode` = 'mensuel',
  `bases` = 1,
  `actif` = 1;

-- Reprise des enregistrements historiques avant suppression de l'offre générique.
UPDATE `services` SET `offre_id` = 'sgbd-msql' WHERE `offre_id` = 'base';
UPDATE `commande_lignes` SET `offre_id` = 'sgbd-msql' WHERE `offre_id` = 'base';
UPDATE `facture_lignes` SET `offre_id` = 'sgbd-msql' WHERE `offre_id` = 'base';

DELETE FROM `offres` WHERE `id` = 'base';

SELECT `id`, `type`, `nom`, `prix_ht`, `periode`, `bases`, `actif`
FROM `offres`
WHERE `type` = 'base'
ORDER BY `id`;
