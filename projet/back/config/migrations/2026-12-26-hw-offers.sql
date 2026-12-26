-- =====================================================================
-- 2026-12-26-hw-offers.sql — gamme d'espaces web alignée sur le cahier §4.1
-- =====================================================================
-- Le cahier des charges vend cinq espaces web : HW-S (10 Mo / 3 boîtes / 5 €),
-- HW-L (50 Mo / 10 boîtes / 10 €), HW-X (100 Mo / 30 boîtes / 20 €),
-- HW-XL (500 Mo / 100 boîtes / 50 €) et HW-XXL (1000 Mo / 200 boîtes / 100 €).
-- Le catalogue historique ne proposait que HW-S, `m` (libellé « M », 100 Mo,
-- 20 boîtes) et `xxl` (libellé « XXL »).
--
-- Cette migration :
--   1. crée les références manquantes `hw-l`, `hw-x`, `hw-xl` et `hw-xxl` aux
--      valeurs du cahier des charges, en conservant l'identifiant historique
--      `xxl` comme alias quand il existe ;
--   2. reprend les références historiques `m` → `hw-x` et `xxl` → `hw-xxl`
--      dans les services, lignes de commande et lignes de facture ;
--   3. supprime les identifiants historiques `m` et `xxl`.
--
-- Idempotente : la rejouer ne crée aucun doublon et ne casse aucune référence.
-- À appliquer aux bases existantes avant de redémarrer l'application :
--   mysql datamining < projet/back/config/migrations/2026-12-26-hw-offers.sql
-- =====================================================================

-- 1. Références du cahier des charges (upsert portable : UPDATE puis INSERT).
UPDATE `offres` SET `type` = 'espace', `nom` = 'HW-S', `description` = 'Espace web 10 Mo · 3 boîtes mail · 1 domaine',
  `prix_ht` = 5.00, `periode` = 'mensuel', `espace_mo` = 10, `courriels` = 3, `bases` = 0, `featured` = 0, `actif` = 1
  WHERE `id` = 'hw-s';
INSERT INTO `offres` (`id`, `type`, `nom`, `description`, `prix_ht`, `periode`, `espace_mo`, `courriels`, `bases`, `featured`, `actif`)
  SELECT 'hw-s', 'espace', 'HW-S', 'Espace web 10 Mo · 3 boîtes mail · 1 domaine', 5.00, 'mensuel', 10, 3, 0, 0, 1
  WHERE NOT EXISTS (SELECT 1 FROM `offres` WHERE `id` = 'hw-s');

UPDATE `offres` SET `type` = 'espace', `nom` = 'HW-L', `description` = 'Espace web 50 Mo · 10 boîtes mail · 1 domaine',
  `prix_ht` = 10.00, `periode` = 'mensuel', `espace_mo` = 50, `courriels` = 10, `bases` = 0, `featured` = 0, `actif` = 1
  WHERE `id` = 'hw-l';
INSERT INTO `offres` (`id`, `type`, `nom`, `description`, `prix_ht`, `periode`, `espace_mo`, `courriels`, `bases`, `featured`, `actif`)
  SELECT 'hw-l', 'espace', 'HW-L', 'Espace web 50 Mo · 10 boîtes mail · 1 domaine', 10.00, 'mensuel', 50, 10, 0, 0, 1
  WHERE NOT EXISTS (SELECT 1 FROM `offres` WHERE `id` = 'hw-l');

UPDATE `offres` SET `type` = 'espace', `nom` = 'HW-X', `description` = 'Espace web 100 Mo · 30 boîtes mail · 1 domaine',
  `prix_ht` = 20.00, `periode` = 'mensuel', `espace_mo` = 100, `courriels` = 30, `bases` = 0, `featured` = 0, `actif` = 1
  WHERE `id` = 'hw-x';
INSERT INTO `offres` (`id`, `type`, `nom`, `description`, `prix_ht`, `periode`, `espace_mo`, `courriels`, `bases`, `featured`, `actif`)
  SELECT 'hw-x', 'espace', 'HW-X', 'Espace web 100 Mo · 30 boîtes mail · 1 domaine', 20.00, 'mensuel', 100, 30, 0, 0, 1
  WHERE NOT EXISTS (SELECT 1 FROM `offres` WHERE `id` = 'hw-x');

UPDATE `offres` SET `type` = 'espace', `nom` = 'HW-XL', `description` = 'Espace web 500 Mo · 100 boîtes mail · 1 domaine',
  `prix_ht` = 50.00, `periode` = 'mensuel', `espace_mo` = 500, `courriels` = 100, `bases` = 0, `featured` = 0, `actif` = 1
  WHERE `id` = 'hw-xl';
INSERT INTO `offres` (`id`, `type`, `nom`, `description`, `prix_ht`, `periode`, `espace_mo`, `courriels`, `bases`, `featured`, `actif`)
  SELECT 'hw-xl', 'espace', 'HW-XL', 'Espace web 500 Mo · 100 boîtes mail · 1 domaine', 50.00, 'mensuel', 500, 100, 0, 0, 1
  WHERE NOT EXISTS (SELECT 1 FROM `offres` WHERE `id` = 'hw-xl');

UPDATE `offres` SET `type` = 'espace', `nom` = 'HW-XXL', `description` = 'Espace web 1000 Mo · 200 boîtes mail · 1 domaine',
  `prix_ht` = 100.00, `periode` = 'mensuel', `espace_mo` = 1000, `courriels` = 200, `bases` = 0, `featured` = 1, `actif` = 1
  WHERE `id` = 'hw-xxl';
INSERT INTO `offres` (`id`, `type`, `nom`, `description`, `prix_ht`, `periode`, `espace_mo`, `courriels`, `bases`, `featured`, `actif`)
  SELECT 'hw-xxl', 'espace', 'HW-XXL', 'Espace web 1000 Mo · 200 boîtes mail · 1 domaine', 100.00, 'mensuel', 1000, 200, 0, 1, 1
  WHERE NOT EXISTS (SELECT 1 FROM `offres` WHERE `id` = 'hw-xxl');

-- 2. Reprise des références historiques avant suppression des anciens identifiants.
UPDATE `services` SET `offre_id` = 'hw-x' WHERE `offre_id` = 'm';
UPDATE `commande_lignes` SET `offre_id` = 'hw-x' WHERE `offre_id` = 'm';
UPDATE `facture_lignes` SET `offre_id` = 'hw-x' WHERE `offre_id` = 'm';
UPDATE `services` SET `offre_id` = 'hw-xxl' WHERE `offre_id` = 'xxl';
UPDATE `commande_lignes` SET `offre_id` = 'hw-xxl' WHERE `offre_id` = 'xxl';
UPDATE `facture_lignes` SET `offre_id` = 'hw-xxl' WHERE `offre_id` = 'xxl';

-- 3. Suppression des identifiants historiques (plus aucun ne doit rester référencé).
DELETE FROM `offres` WHERE `id` IN ('m', 'xxl');

-- Vérification : les cinq références du cahier des charges sont présentes.
SELECT `id`, `nom`, `prix_ht`, `espace_mo`, `courriels`, `actif`
FROM `offres`
WHERE `id` IN ('hw-s', 'hw-l', 'hw-x', 'hw-xl', 'hw-xxl')
ORDER BY `prix_ht`;
