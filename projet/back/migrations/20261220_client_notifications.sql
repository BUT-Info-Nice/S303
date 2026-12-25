-- Persistent in-app notifications for client accounts; no email transport is involved.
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
