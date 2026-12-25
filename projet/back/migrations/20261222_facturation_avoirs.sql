-- Apply once to existing installations before enabling credit-note management.
ALTER TABLE `factures`
  ADD COLUMN `rappel_count` INT NOT NULL DEFAULT 0,
  MODIFY COLUMN `type` ENUM('mensuelle','ponctuelle','annuelle') NOT NULL DEFAULT 'ponctuelle';

CREATE TABLE IF NOT EXISTS `avoirs` (
  `id` INT AUTO_INCREMENT PRIMARY KEY,
  `facture_id` INT NOT NULL,
  `numero` VARCHAR(40) NOT NULL UNIQUE,
  `montant_ht` DECIMAL(10,2) NOT NULL,
  `montant_ttc` DECIMAL(10,2) NOT NULL,
  `motif` VARCHAR(500) NOT NULL,
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_avoir_facture FOREIGN KEY (`facture_id`) REFERENCES `factures` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
