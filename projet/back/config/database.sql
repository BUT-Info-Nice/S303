-- =====================================================================
-- database.sql — Schéma de la base de données DataMining (MariaDB/MySQL)
-- =====================================================================

CREATE DATABASE IF NOT EXISTS `datamining`
  CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE `datamining`;

-- ---------------------------------------------------------------------
-- Clients (comptes)
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS `clients` (
  `id` INT AUTO_INCREMENT PRIMARY KEY,
  `nom` VARCHAR(120) NOT NULL,
  `email` VARCHAR(160) NOT NULL UNIQUE,
  `mot_de_passe` VARCHAR(255) NOT NULL,
  `telephone` VARCHAR(30) DEFAULT NULL,
  `adresse` TEXT DEFAULT NULL,
  `est_actif` TINYINT(1) NOT NULL DEFAULT 1,
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ---------------------------------------------------------------------
-- Offertes (catalogue) — cahier des charges §4.1 : SGBD-MSQL et SGBD-PGSQL sont
-- deux déclinaisons distinctes (10 €/mois chacune), une base par unité commandée.
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS `offres` (
  `id` VARCHAR(30) PRIMARY KEY,
  `type` ENUM('espace','serveur','base','domaine','mail') NOT NULL,
  `nom` VARCHAR(60) NOT NULL,
  `description` TEXT DEFAULT NULL,
  `prix_ht` DECIMAL(10,2) NOT NULL,
  `periode` ENUM('mensuel','annuel') NOT NULL DEFAULT 'mensuel',
  `espace_mo` INT DEFAULT 0,
  `courriels` INT DEFAULT 0,
  `bases` INT DEFAULT 0,
  `cpus` INT DEFAULT NULL,
  `ram_go` INT DEFAULT NULL,
  `stockage_go` INT DEFAULT NULL,
  `featured` TINYINT(1) NOT NULL DEFAULT 0,
  `actif` TINYINT(1) NOT NULL DEFAULT 1
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ---------------------------------------------------------------------
-- Commandes (panier finalisé)
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS `commandes` (
  `id` INT AUTO_INCREMENT PRIMARY KEY,
  `client_id` INT NOT NULL,
  `total_ht` DECIMAL(10,2) NOT NULL,
  `total_ttc` DECIMAL(10,2) NOT NULL,
  `statut` ENUM('en_attente','payee','provisionnee','annulee') NOT NULL DEFAULT 'en_attente',
  `reference` VARCHAR(40) NOT NULL UNIQUE,
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_commande_client FOREIGN KEY (client_id) REFERENCES clients(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ---------------------------------------------------------------------
-- Lignes de commande
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS `commande_lignes` (
  `id` INT AUTO_INCREMENT PRIMARY KEY,
  `commande_id` INT NOT NULL,
  `offre_id` VARCHAR(30) NOT NULL,
  `qte` INT NOT NULL DEFAULT 1,
  `prix_ht` DECIMAL(10,2) NOT NULL,
  `options` TEXT DEFAULT NULL,
  CONSTRAINT fk_ligne_commande FOREIGN KEY (commande_id) REFERENCES commandes(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ---------------------------------------------------------------------
-- Services provisionnés (résultat d'une commande payée)
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS `services` (
  `id` INT AUTO_INCREMENT PRIMARY KEY,
  `client_id` INT NOT NULL,
  `offre_id` VARCHAR(30) NOT NULL,
  `nom` VARCHAR(120) NOT NULL,
  `ressource` JSON DEFAULT NULL,
  `statut` ENUM('actif','suspendu','en_attente') NOT NULL DEFAULT 'en_attente',
  `renouvellement` DATE DEFAULT NULL,
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_service_client FOREIGN KEY (client_id) REFERENCES clients(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ---------------------------------------------------------------------
-- Noms de domaine (DD)
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS `domaines` (
  `id` INT AUTO_INCREMENT PRIMARY KEY,
  `client_id` INT NOT NULL,
  `nom` VARCHAR(160) NOT NULL,
  `extension` VARCHAR(10) NOT NULL,
  `statut` ENUM('disponible','enregistre','expire') NOT NULL DEFAULT 'disponible',
  `renouvellement` DATE DEFAULT NULL,
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  UNIQUE KEY uq_domaine (nom, extension),
  CONSTRAINT fk_domaine_client FOREIGN KEY (client_id) REFERENCES clients(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ---------------------------------------------------------------------
-- Factures
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS `factures` (
  `id` INT AUTO_INCREMENT PRIMARY KEY,
  `commande_id` INT DEFAULT NULL,
  `client_id` INT NOT NULL,
  `numero` VARCHAR(40) NOT NULL UNIQUE,
  `montant_ht` DECIMAL(10,2) NOT NULL,
  `montant_ttc` DECIMAL(10,2) NOT NULL,
  `type` ENUM('mensuelle','ponctuelle','annuelle') NOT NULL DEFAULT 'ponctuelle',
  `statut` ENUM('payee','impayee','en_attente') NOT NULL DEFAULT 'en_attente',
  `date_emission` DATE NOT NULL,
  `echeance` DATE NOT NULL,
  `rappel_count` INT NOT NULL DEFAULT 0,
  `pdf_path` VARCHAR(255) DEFAULT NULL,
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_facture_client FOREIGN KEY (client_id) REFERENCES clients(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Détail facturé par service et par période (un mois d'abonnement, un an de domaine).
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

-- Credit notes issued against invoices.
CREATE TABLE IF NOT EXISTS `avoirs` (
  `id` INT AUTO_INCREMENT PRIMARY KEY,
  `facture_id` INT NOT NULL,
  `numero` VARCHAR(40) NOT NULL UNIQUE,
  `montant_ht` DECIMAL(10,2) NOT NULL,
  `montant_ttc` DECIMAL(10,2) NOT NULL,
  `motif` VARCHAR(500) NOT NULL,
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_avoir_facture FOREIGN KEY (facture_id) REFERENCES factures(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- In-app client notifications (not email delivery).
CREATE TABLE IF NOT EXISTS `client_notifications` (
  `id` BIGINT AUTO_INCREMENT PRIMARY KEY,
  `client_id` INT NOT NULL,
  `title` VARCHAR(160) NOT NULL,
  `message` VARCHAR(2000) NOT NULL,
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `read_at` DATETIME DEFAULT NULL,
  KEY `idx_client_notifications_client_created` (`client_id`,`created_at`),
  KEY `idx_client_notifications_unread` (`client_id`,`read_at`),
  CONSTRAINT `fk_client_notifications_client` FOREIGN KEY (`client_id`) REFERENCES `clients` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Admin audit and mailing campaign controls (no mass-mail transport is implied).
CREATE TABLE IF NOT EXISTS `admin_audit_log` (
  `id` BIGINT AUTO_INCREMENT PRIMARY KEY,
  `actor` VARCHAR(120) NOT NULL,
  `action` VARCHAR(80) NOT NULL,
  `entity` VARCHAR(80) NOT NULL,
  `entity_id` VARCHAR(120) DEFAULT NULL,
  `details` JSON DEFAULT NULL,
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  KEY `idx_admin_audit_created` (`created_at`),
  KEY `idx_admin_audit_entity` (`entity`,`entity_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS `admin_campaign_controls` (
  `id` BIGINT AUTO_INCREMENT PRIMARY KEY,
  `campaign_id` VARCHAR(120) NOT NULL UNIQUE,
  `reason` VARCHAR(1000) NOT NULL,
  `status` ENUM('blocked') NOT NULL DEFAULT 'blocked',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ---------------------------------------------------------------------
-- Contenu de recherche (index pour la recherche globale du front)
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS `pages_recherche` (
  `id` INT AUTO_INCREMENT PRIMARY KEY,
  `label` VARCHAR(120) NOT NULL,
  `keywords` TEXT DEFAULT NULL,
  `href` VARCHAR(255) NOT NULL,
  `actif` TINYINT(1) NOT NULL DEFAULT 1,
  UNIQUE KEY uq_pages_label (label)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ---------------------------------------------------------------------
-- Données de démonstration (pour la démo / le dev local)
-- ---------------------------------------------------------------------
-- Hash bcrypt du mot de passe de démonstration "sae2026".
-- Un hash statique est nécessaire : MariaDB/MySQL ne fournit pas cette fonction PHP.
INSERT IGNORE INTO `clients` (`nom`, `email`, `mot_de_passe`, `telephone`) VALUES
  ('Client Alpha', 'client@webclient.fr', '$2y$12$FqcrgGpxQd/mMeL2RyjyBOTse7z5K3mgxsg7znwSvBiq29WqL2xNy', '0600000000');

INSERT IGNORE INTO `offres` (`id`, `type`, `nom`, `description`, `prix_ht`, `periode`, `espace_mo`, `courriels`, `bases`, `featured`) VALUES
  ('hw-s', 'espace', 'HW-S', 'Espace web 10 Mo · 3 boîtes mail · 1 domaine', 5.00, 'mensuel', 10, 3, 0, 0),
  ('hw-l', 'espace', 'HW-L', 'Espace web 50 Mo · 10 boîtes mail · 1 domaine', 10.00, 'mensuel', 50, 10, 0, 0),
  ('hw-x', 'espace', 'HW-X', 'Espace web 100 Mo · 30 boîtes mail · 1 domaine', 20.00, 'mensuel', 100, 30, 0, 0),
  ('hw-xl', 'espace', 'HW-XL', 'Espace web 500 Mo · 100 boîtes mail · 1 domaine', 50.00, 'mensuel', 500, 100, 0, 0),
  ('hw-xxl', 'espace', 'HW-XXL', 'Espace web 1000 Mo · 200 boîtes mail · 1 domaine', 100.00, 'mensuel', 1000, 200, 0, 1),
  ('sd-s', 'serveur', 'SD-S', 'Serveur dédié petit', 200.00, 'mensuel', 0, 0, 0, 0),
  ('sd-l', 'serveur', 'SD-L', 'Serveur dédié moyen', 300.00, 'mensuel', 0, 0, 0, 1),
  ('sd-x', 'serveur', 'SD-X', 'Serveur dédié puissant', 400.00, 'mensuel', 0, 0, 0, 0),
  ('sgbd-msql', 'base', 'SGBD-MSQL', 'Base de données MySQL — compte SGBD et accès phpMyAdmin', 10.00, 'mensuel', 0, 0, 1, 0),
  ('sgbd-pgsql', 'base', 'SGBD-PGSQL', 'Base de données PostgreSQL — compte SGBD dédié', 10.00, 'mensuel', 0, 0, 1, 0),
  ('domaine', 'domaine', 'Nom de domaine', '.fr / .com / .eu', 10.00, 'annuel', 0, 0, 0, 0),
  ('mail-lot', 'mail', 'Envoi mails par lots', 'Par bloc de 1000', 5.00, 'mensuel', 0, 0, 0, 0);

-- Caractéristiques matérielles déclarées pour les offres serveur.
-- COALESCE préserve toute valeur personnalisée déjà configurée.
UPDATE `offres` SET `cpus` = COALESCE(`cpus`, 2), `ram_go` = COALESCE(`ram_go`, 8), `stockage_go` = COALESCE(`stockage_go`, 100) WHERE `id` = 'sd-s' AND `type` = 'serveur';
UPDATE `offres` SET `cpus` = COALESCE(`cpus`, 4), `ram_go` = COALESCE(`ram_go`, 16), `stockage_go` = COALESCE(`stockage_go`, 200) WHERE `id` = 'sd-l' AND `type` = 'serveur';
UPDATE `offres` SET `cpus` = COALESCE(`cpus`, 8), `ram_go` = COALESCE(`ram_go`, 64), `stockage_go` = COALESCE(`stockage_go`, 500) WHERE `id` = 'sd-x' AND `type` = 'serveur';

INSERT IGNORE INTO `pages_recherche` (`label`, `keywords`, `href`) VALUES
  ('Formules d\'espace web', 'hébergement espace web offert tarification', '/offres.html'),
  ('Serveurs dédiés', 'dédié sds sd-l sdx serveur', '/serveurs.html'),
  ('Noms de domaine', 'domaine fr com eu dd', '/domaines.html'),
  ('Bases de données', 'mysql postgresql sgbd base', '/offres.html'),
  ('Envoi de mails par lots', 'mail campagne lot 1000', '/domaines.html'),
  ('Espace client', 'connexion dashboard compte', '/client/login.html'),
  ('Documentation', 'docs guide aide', '/docs.html'),
  ('Contact & support', 'contact assistance', '/contact.html');
