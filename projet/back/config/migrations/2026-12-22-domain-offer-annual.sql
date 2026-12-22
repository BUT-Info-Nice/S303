-- CAT-12 data correction: domain pricing is specified per year in the project requirements.
-- Review target DB before applying. This changes only the existing domain offer period.
UPDATE `offres`
SET `periode` = 'annuel'
WHERE `id` = 'domaine'
  AND `periode` = 'mensuel';

SELECT `id`, `prix_ht`, `periode`
FROM `offres`
WHERE `id` = 'domaine';
