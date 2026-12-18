-- Non-destructive migration for existing career_guidance_db databases.
-- Fixes NotificationController (/notifications/{id}/read and /notifications/read-all),
-- which updates notifications.read_at, a column missing from the initial schema.sql/database.sql.

USE `career_guidance_db`;

SET @col_exists := (
    SELECT COUNT(*)
    FROM INFORMATION_SCHEMA.COLUMNS
    WHERE TABLE_SCHEMA = DATABASE()
      AND TABLE_NAME = 'notifications'
      AND COLUMN_NAME = 'read_at'
);

SET @ddl := IF(
    @col_exists = 0,
    'ALTER TABLE `notifications` ADD COLUMN `read_at` DATETIME DEFAULT NULL AFTER `is_read`',
    'SELECT ''notifications.read_at already exists'' AS migration_status'
);

PREPARE stmt FROM @ddl;
EXECUTE stmt;
DEALLOCATE PREPARE stmt;
