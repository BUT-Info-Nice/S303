-- Détail des factures : une ligne par offre facturée, avec sa périodicité réelle.
--
-- Contexte : le cahier des charges (§4.2) impose que la première commande facture
-- un mois d'hébergement et de boîtes mail, plus la réservation annuelle du/des noms
-- de domaine. Une facture réduite à un montant global ne permet pas de le prouver.
--
-- Cette migration est idempotente et conserve les factures existantes : les PDF déjà
-- générés ne sont pas touchés, et les factures sans détail restent lisibles (le PDF
-- de secours utilise alors une ligne globale).
CREATE TABLE IF NOT EXISTS `facture_lignes` (
  `id` INT AUTO_INCREMENT PRIMARY KEY,
  `facture_id` INT NOT NULL,
  `offre_id` VARCHAR(30) NOT NULL,
  `description` VARCHAR(240) NOT NULL,
  `qte` INT NOT NULL DEFAULT 1,
  `prix_unitaire_ht` DECIMAL(10,2) NOT NULL,
  `total_ht` DECIMAL(10,2) NOT NULL,
  `periode` ENUM('mensuel','annuel') NOT NULL DEFAULT 'mensuel',
  `duree_mois` INT NOT NULL DEFAULT 1,
  `options` TEXT DEFAULT NULL,
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_facture_ligne_facture FOREIGN KEY (`facture_id`) REFERENCES factures(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

SELECT COUNT(*) AS facture_lignes_ready
FROM information_schema.tables
WHERE table_schema = DATABASE()
  AND table_name = 'facture_lignes';
