-- =====================================================================
-- 2026-12-26-sgbd-offers.pgsql.sql — déclinaisons SGBD (PostgreSQL)
-- =====================================================================
-- Équivalent PostgreSQL de `2026-12-26-sgbd-offers.sql` : mêmes offres, même
-- reprise de l'ancienne offre générique `base`, mêmes vérifications finales.
--
--   psql -d datamining -f projet/back/config/migrations/2026-12-26-sgbd-offers.pgsql.sql
-- =====================================================================

INSERT INTO offres
  (id, type, nom, description, prix_ht, periode, espace_mo, courriels, bases, featured, actif)
VALUES
  ('sgbd-msql', 'base', 'SGBD-MSQL', 'Base de données MySQL — compte SGBD et accès phpMyAdmin', 10.00, 'mensuel', 0, 0, 1, 0, 1),
  ('sgbd-pgsql', 'base', 'SGBD-PGSQL', 'Base de données PostgreSQL — compte SGBD dédié', 10.00, 'mensuel', 0, 0, 1, 0, 1)
ON CONFLICT (id) DO UPDATE SET
  type = EXCLUDED.type,
  nom = EXCLUDED.nom,
  description = EXCLUDED.description,
  prix_ht = EXCLUDED.prix_ht,
  periode = 'mensuel',
  bases = 1,
  actif = 1;

-- Reprise des enregistrements historiques avant suppression de l'offre générique.
UPDATE services SET offre_id = 'sgbd-msql' WHERE offre_id = 'base';
UPDATE commande_lignes SET offre_id = 'sgbd-msql' WHERE offre_id = 'base';
UPDATE facture_lignes SET offre_id = 'sgbd-msql' WHERE offre_id = 'base';

DELETE FROM offres WHERE id = 'base';

SELECT id, type, nom, prix_ht, periode, bases, actif
FROM offres
WHERE type = 'base'
ORDER BY id;
