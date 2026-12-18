-- Idempotent performance indexes for existing career_guidance_db instances.
-- Safe to run multiple times; skips any index that already exists.

USE `career_guidance_db`;

DROP PROCEDURE IF EXISTS `careerai_add_index_if_missing`;
DELIMITER $$
CREATE PROCEDURE `careerai_add_index_if_missing`(
    IN tbl VARCHAR(64),
    IN idx VARCHAR(64),
    IN cols VARCHAR(255)
)
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM INFORMATION_SCHEMA.STATISTICS
        WHERE TABLE_SCHEMA = DATABASE()
          AND TABLE_NAME = tbl
          AND INDEX_NAME = idx
    ) THEN
        SET @sql_stmt = CONCAT('CREATE INDEX `', idx, '` ON `', tbl, '` (', cols, ')');
        PREPARE stmt FROM @sql_stmt;
        EXECUTE stmt;
        DEALLOCATE PREPARE stmt;
    END IF;
END$$
DELIMITER ;

CALL careerai_add_index_if_missing('resumes', 'idx_resumes_user_uploaded', '`user_id`, `uploaded_at`, `id`');
CALL careerai_add_index_if_missing('skills', 'idx_skills_active_name', '`is_active`, `name`');
CALL careerai_add_index_if_missing('careers', 'idx_careers_active_name', '`is_active`, `career_name`');
CALL careerai_add_index_if_missing('recommendations', 'idx_rec_user_rank', '`user_id`, `recommendation_rank`');
CALL careerai_add_index_if_missing('skill_gap_analysis', 'idx_sga_user_analyzed', '`user_id`, `analyzed_at`');
CALL careerai_add_index_if_missing('roadmaps', 'idx_rm_user_updated', '`user_id`, `updated_at`');

DROP PROCEDURE IF EXISTS `careerai_add_index_if_missing`;
