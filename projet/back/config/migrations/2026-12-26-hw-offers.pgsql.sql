-- =====================================================================
-- 2026-12-26-hw-offers.pgsql.sql — gamme d'espaces web (PostgreSQL)
-- =====================================================================
-- Équivalent PostgreSQL de `2026-12-26-hw-offers.sql` : mêmes cinq références
-- HW-S/L/X/XL/XXL, mêmes reprises `m` → `hw-x` et `xxl` → `hw-xxl`, mêmes
-- suppressions, mêmes contrôles. Idempotente.
--
--   psql -d datamining -f projet/back/config/migrations/2026-12-26-hw-offers.pgsql.sql
-- =====================================================================

INSERT INTO offres
  (id, type, nom, description, prix_ht, periode, espace_mo, courriels, bases, featured, actif)
VALUES
  ('hw-s', 'espace', 'HW-S', 'Espace web 10 Mo · 3 boîtes mail · 1 domaine', 5.00, 'mensuel', 10, 3, 0, 0, 1),
  ('hw-l', 'espace', 'HW-L', 'Espace web 50 Mo · 10 boîtes mail · 1 domaine', 10.00, 'mensuel', 50, 10, 0, 0, 1),
  ('hw-x', 'espace', 'HW-X', 'Espace web 100 Mo · 30 boîtes mail · 1 domaine', 20.00, 'mensuel', 100, 30, 0, 0, 1),
  ('hw-xl', 'espace', 'HW-XL', 'Espace web 500 Mo · 100 boîtes mail · 1 domaine', 50.00, 'mensuel', 500, 100, 0, 0, 1),
  ('hw-xxl', 'espace', 'HW-XXL', 'Espace web 1000 Mo · 200 boîtes mail · 1 domaine', 100.00, 'mensuel', 1000, 200, 0, 1, 1)
ON CONFLICT (id) DO UPDATE SET
  type = EXCLUDED.type,
  nom = EXCLUDED.nom,
  description = EXCLUDED.description,
  prix_ht = EXCLUDED.prix_ht,
  periode = 'mensuel',
  espace_mo = EXCLUDED.espace_mo,
  courriels = EXCLUDED.courriels,
  bases = EXCLUDED.bases,
  featured = EXCLUDED.featured,
  actif = 1;

-- Reprise des références historiques avant suppression des anciens identifiants.
UPDATE services SET offre_id = 'hw-x' WHERE offre_id = 'm';
UPDATE commande_lignes SET offre_id = 'hw-x' WHERE offre_id = 'm';
UPDATE facture_lignes SET offre_id = 'hw-x' WHERE offre_id = 'm';
UPDATE services SET offre_id = 'hw-xxl' WHERE offre_id = 'xxl';
UPDATE commande_lignes SET offre_id = 'hw-xxl' WHERE offre_id = 'xxl';
UPDATE facture_lignes SET offre_id = 'hw-xxl' WHERE offre_id = 'xxl';

DELETE FROM offres WHERE id IN ('m', 'xxl');

SELECT id, nom, prix_ht, espace_mo, courriels, actif
FROM offres
WHERE id IN ('hw-s', 'hw-l', 'hw-x', 'hw-xl', 'hw-xxl')
ORDER BY prix_ht;
