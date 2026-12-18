-- ============================================================
-- AI-Based Career Guidance and Skill Gap Analysis System
-- Database Schema Script (MySQL / InnoDB / utf8mb4)
-- Comprehensive Schema Synchronized with db.py (All 24 Tables)
-- ============================================================

CREATE DATABASE IF NOT EXISTS `career_guidance_db`
CHARACTER SET utf8mb4
COLLATE utf8mb4_unicode_ci;

USE `career_guidance_db`;

-- Disable foreign key checks during setup
SET FOREIGN_KEY_CHECKS = 0;

-- 1. Users Table
CREATE TABLE IF NOT EXISTS `users` (
  `id` INT AUTO_INCREMENT PRIMARY KEY,
  `username` VARCHAR(50) NOT NULL UNIQUE,
  `email` VARCHAR(100) NOT NULL UNIQUE,
  `password_hash` VARCHAR(255) NOT NULL,
  `role` ENUM('student', 'admin') NOT NULL DEFAULT 'student',
  `is_active` TINYINT(1) NOT NULL DEFAULT 1,
  `created_at` DATETIME DEFAULT CURRENT_TIMESTAMP,
  `updated_at` DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  INDEX `idx_users_email` (`email`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 2. Profiles Table
CREATE TABLE IF NOT EXISTS `profiles` (
  `id` INT AUTO_INCREMENT PRIMARY KEY,
  `user_id` INT NOT NULL UNIQUE,
  `full_name` VARCHAR(100) NOT NULL,
  `phone` VARCHAR(20) DEFAULT NULL,
  `date_of_birth` DATE DEFAULT NULL,
  `gender` VARCHAR(20) DEFAULT NULL,
  `location` VARCHAR(100) DEFAULT NULL,
  `preferred_location` VARCHAR(100) DEFAULT NULL,
  `career_goal` VARCHAR(255) DEFAULT NULL,
  `degree` VARCHAR(100) DEFAULT NULL,
  `experience_years` INT DEFAULT 0,
  `bio` TEXT DEFAULT NULL,
  `created_at` DATETIME DEFAULT CURRENT_TIMESTAMP,
  `updated_at` DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  CONSTRAINT `fk_profiles_user` FOREIGN KEY (`user_id`) REFERENCES `users` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 3. Education Table
CREATE TABLE IF NOT EXISTS `education` (
  `id` INT AUTO_INCREMENT PRIMARY KEY,
  `user_id` INT NOT NULL,
  `institution` VARCHAR(255) NOT NULL,
  `degree` VARCHAR(100) NOT NULL,
  `field_of_study` VARCHAR(100) DEFAULT NULL,
  `start_year` INT DEFAULT NULL,
  `end_year` INT DEFAULT NULL,
  `grade` VARCHAR(20) DEFAULT NULL,
  `created_at` DATETIME DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT `fk_edu_user` FOREIGN KEY (`user_id`) REFERENCES `users` (`id`) ON DELETE CASCADE,
  INDEX `idx_edu_user` (`user_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 4. Experience Table
CREATE TABLE IF NOT EXISTS `experience` (
  `id` INT AUTO_INCREMENT PRIMARY KEY,
  `user_id` INT NOT NULL,
  `company_name` VARCHAR(255) NOT NULL,
  `job_title` VARCHAR(100) NOT NULL,
  `employment_type` VARCHAR(50) DEFAULT 'Full-time',
  `location` VARCHAR(100) DEFAULT NULL,
  `start_date` DATE DEFAULT NULL,
  `end_date` DATE DEFAULT NULL,
  `currently_working` TINYINT(1) DEFAULT 0,
  `description` TEXT DEFAULT NULL,
  `created_at` DATETIME DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT `fk_exp_user` FOREIGN KEY (`user_id`) REFERENCES `users` (`id`) ON DELETE CASCADE,
  INDEX `idx_exp_user` (`user_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 5. Projects Table
CREATE TABLE IF NOT EXISTS `projects` (
  `id` INT AUTO_INCREMENT PRIMARY KEY,
  `user_id` INT NOT NULL,
  `project_name` VARCHAR(255) NOT NULL,
  `description` TEXT DEFAULT NULL,
  `technologies` VARCHAR(255) DEFAULT NULL,
  `project_url` VARCHAR(255) DEFAULT NULL,
  `created_at` DATETIME DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT `fk_proj_user` FOREIGN KEY (`user_id`) REFERENCES `users` (`id`) ON DELETE CASCADE,
  INDEX `idx_proj_user` (`user_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 6. Certifications Table
CREATE TABLE IF NOT EXISTS `certifications` (
  `id` INT AUTO_INCREMENT PRIMARY KEY,
  `user_id` INT NOT NULL,
  `certificate_name` VARCHAR(255) NOT NULL,
  `issuing_organization` VARCHAR(255) DEFAULT NULL,
  `issue_date` DATE DEFAULT NULL,
  `credential_id` VARCHAR(100) DEFAULT NULL,
  `credential_url` VARCHAR(255) DEFAULT NULL,
  `created_at` DATETIME DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT `fk_cert_user` FOREIGN KEY (`user_id`) REFERENCES `users` (`id`) ON DELETE CASCADE,
  INDEX `idx_cert_user` (`user_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 7. Career Interests Table
CREATE TABLE IF NOT EXISTS `career_interests` (
  `id` INT AUTO_INCREMENT PRIMARY KEY,
  `user_id` INT NOT NULL,
  `career_name` VARCHAR(100) NOT NULL,
  `interest_level` VARCHAR(20) DEFAULT 'High',
  `created_at` DATETIME DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT `fk_ci_user` FOREIGN KEY (`user_id`) REFERENCES `users` (`id`) ON DELETE CASCADE,
  UNIQUE KEY `uk_ci_user_career` (`user_id`, `career_name`),
  INDEX `idx_ci_user` (`user_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 8. Resumes Table
CREATE TABLE IF NOT EXISTS `resumes` (
  `id` INT AUTO_INCREMENT PRIMARY KEY,
  `user_id` INT NOT NULL,
  `original_filename` VARCHAR(255) NOT NULL,
  `stored_filename` VARCHAR(255) NOT NULL,
  `file_type` VARCHAR(10) NOT NULL,
  `file_size` INT NOT NULL DEFAULT 0,
  `extracted_text` LONGTEXT DEFAULT NULL,
  `processing_status` ENUM('uploaded', 'processing', 'completed', 'failed') NOT NULL DEFAULT 'uploaded',
  `uploaded_at` DATETIME DEFAULT CURRENT_TIMESTAMP,
  `updated_at` DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  CONSTRAINT `fk_resumes_user` FOREIGN KEY (`user_id`) REFERENCES `users` (`id`) ON DELETE CASCADE,
  INDEX `idx_resumes_user` (`user_id`),
  INDEX `idx_resumes_user_uploaded` (`user_id`, `uploaded_at`, `id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 9. Skills Taxonomy Table
CREATE TABLE IF NOT EXISTS `skills` (
  `id` INT AUTO_INCREMENT PRIMARY KEY,
  `name` VARCHAR(100) NOT NULL UNIQUE,
  `category` VARCHAR(50) NOT NULL DEFAULT 'Technical',
  `description` TEXT DEFAULT NULL,
  `is_active` TINYINT(1) NOT NULL DEFAULT 1,
  `created_at` DATETIME DEFAULT CURRENT_TIMESTAMP,
  `updated_at` DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  INDEX `idx_skills_category` (`category`),
  INDEX `idx_skills_active_name` (`is_active`, `name`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 10. Skill Aliases Table
CREATE TABLE IF NOT EXISTS `skill_aliases` (
  `id` INT AUTO_INCREMENT PRIMARY KEY,
  `skill_id` INT NOT NULL,
  `alias_name` VARCHAR(100) NOT NULL,
  `created_at` DATETIME DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT `fk_sa_skill` FOREIGN KEY (`skill_id`) REFERENCES `skills` (`id`) ON DELETE CASCADE,
  UNIQUE KEY `uk_skill_alias` (`skill_id`, `alias_name`),
  INDEX `idx_sa_alias` (`alias_name`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 11. User Skills Junction Table
CREATE TABLE IF NOT EXISTS `user_skills` (
  `id` INT AUTO_INCREMENT PRIMARY KEY,
  `user_id` INT NOT NULL,
  `skill_id` INT NOT NULL,
  `skill_level` ENUM('Beginner', 'Intermediate', 'Advanced', 'Expert') NOT NULL DEFAULT 'Intermediate',
  `years_experience` INT DEFAULT 1,
  `source` ENUM('Profile', 'Resume', 'System') NOT NULL DEFAULT 'Profile',
  `created_at` DATETIME DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT `fk_us_user` FOREIGN KEY (`user_id`) REFERENCES `users` (`id`) ON DELETE CASCADE,
  CONSTRAINT `fk_us_skill` FOREIGN KEY (`skill_id`) REFERENCES `skills` (`id`) ON DELETE CASCADE,
  UNIQUE KEY `uk_user_skill` (`user_id`, `skill_id`),
  INDEX `idx_us_user` (`user_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 12. Careers Table
CREATE TABLE IF NOT EXISTS `careers` (
  `id` INT AUTO_INCREMENT PRIMARY KEY,
  `career_name` VARCHAR(100) NOT NULL UNIQUE,
  `category` VARCHAR(50) NOT NULL,
  `short_description` VARCHAR(255) NOT NULL,
  `detailed_description` TEXT NOT NULL,
  `education_requirement` VARCHAR(255) DEFAULT NULL,
  `experience_requirement` VARCHAR(255) DEFAULT NULL,
  `min_salary` DECIMAL(12, 2) DEFAULT 0.00,
  `max_salary` DECIMAL(12, 2) DEFAULT 0.00,
  `demand_level` ENUM('High', 'Very High', 'Moderate') DEFAULT 'High',
  `growth_level` ENUM('Fast', 'Very Fast', 'Steady') DEFAULT 'Fast',
  `is_active` TINYINT(1) DEFAULT 1,
  `created_at` DATETIME DEFAULT CURRENT_TIMESTAMP,
  `updated_at` DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  INDEX `idx_careers_category` (`category`),
  INDEX `idx_careers_active_name` (`is_active`, `career_name`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 13. Career Aliases Table
CREATE TABLE IF NOT EXISTS `career_aliases` (
  `id` INT AUTO_INCREMENT PRIMARY KEY,
  `career_id` INT NOT NULL,
  `alias_name` VARCHAR(100) NOT NULL,
  `created_at` DATETIME DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT `fk_ca_career` FOREIGN KEY (`career_id`) REFERENCES `careers` (`id`) ON DELETE CASCADE,
  UNIQUE KEY `uk_career_alias` (`career_id`, `alias_name`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 14. Career Skill Requirements Table
CREATE TABLE IF NOT EXISTS `career_skills` (
  `id` INT AUTO_INCREMENT PRIMARY KEY,
  `career_id` INT NOT NULL,
  `skill_id` INT NOT NULL,
  `importance` INT NOT NULL DEFAULT 3,
  `minimum_level` ENUM('Beginner', 'Intermediate', 'Advanced', 'Expert') NOT NULL DEFAULT 'Intermediate',
  `recommended_years` INT DEFAULT 1,
  `skill_type` ENUM('Technical', 'Soft Skill', 'Tool', 'Framework', 'Domain') NOT NULL DEFAULT 'Technical',
  `is_required` TINYINT(1) NOT NULL DEFAULT 1,
  `created_at` DATETIME DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT `fk_cs_career` FOREIGN KEY (`career_id`) REFERENCES `careers` (`id`) ON DELETE CASCADE,
  CONSTRAINT `fk_cs_skill` FOREIGN KEY (`skill_id`) REFERENCES `skills` (`id`) ON DELETE CASCADE,
  UNIQUE KEY `uk_career_skill` (`career_id`, `skill_id`),
  INDEX `idx_cs_career` (`career_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 15. Recommendations Table
CREATE TABLE IF NOT EXISTS `recommendations` (
  `id` INT AUTO_INCREMENT PRIMARY KEY,
  `user_id` INT NOT NULL,
  `career_id` INT NOT NULL,
  `match_score` DECIMAL(5, 2) NOT NULL DEFAULT 0.00,
  `weighted_skill_score` DECIMAL(5, 2) NOT NULL DEFAULT 0.00,
  `sbert_similarity` DECIMAL(5, 2) NOT NULL DEFAULT 0.00,
  `tfidf_similarity` DECIMAL(5, 2) NOT NULL DEFAULT 0.00,
  `matched_skills_count` INT NOT NULL DEFAULT 0,
  `missing_skills_count` INT NOT NULL DEFAULT 0,
  `recommendation_rank` INT NOT NULL DEFAULT 1,
  `input_profile_hash` VARCHAR(64) DEFAULT NULL,
  `model_version` VARCHAR(50) DEFAULT NULL,
  `created_at` DATETIME DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT `fk_rec_user` FOREIGN KEY (`user_id`) REFERENCES `users` (`id`) ON DELETE CASCADE,
  CONSTRAINT `fk_rec_career` FOREIGN KEY (`career_id`) REFERENCES `careers` (`id`) ON DELETE CASCADE,
  UNIQUE KEY `uk_user_career` (`user_id`, `career_id`),
  INDEX `idx_rec_user` (`user_id`),
  INDEX `idx_rec_user_rank` (`user_id`, `recommendation_rank`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 16. Skill Gap Analysis Summary Table
CREATE TABLE IF NOT EXISTS `skill_gap_analysis` (
  `id` INT AUTO_INCREMENT PRIMARY KEY,
  `user_id` INT NOT NULL,
  `career_id` INT NOT NULL,
  `skill_coverage` DECIMAL(5, 2) NOT NULL DEFAULT 0.00,
  `gap_percentage` DECIMAL(5, 2) NOT NULL DEFAULT 100.00,
  `matched_count` INT NOT NULL DEFAULT 0,
  `partial_count` INT NOT NULL DEFAULT 0,
  `missing_count` INT NOT NULL DEFAULT 0,
  `total_required_skills` INT NOT NULL DEFAULT 0,
  `analyzed_at` DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  CONSTRAINT `fk_sga_user` FOREIGN KEY (`user_id`) REFERENCES `users` (`id`) ON DELETE CASCADE,
  CONSTRAINT `fk_sga_career` FOREIGN KEY (`career_id`) REFERENCES `careers` (`id`) ON DELETE CASCADE,
  UNIQUE KEY `uk_user_career_analysis` (`user_id`, `career_id`),
  INDEX `idx_sga_user` (`user_id`),
  INDEX `idx_sga_user_analyzed` (`user_id`, `analyzed_at`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 17. Skill Gap Details Table
CREATE TABLE IF NOT EXISTS `skill_gaps` (
  `id` INT AUTO_INCREMENT PRIMARY KEY,
  `analysis_id` INT NOT NULL,
  `user_id` INT NOT NULL,
  `career_id` INT NOT NULL,
  `skill_id` INT NOT NULL,
  `status` ENUM('Matched', 'Partial', 'Missing') NOT NULL,
  `user_level` VARCHAR(20) DEFAULT 'None',
  `required_level` VARCHAR(20) DEFAULT 'Intermediate',
  `importance` INT NOT NULL DEFAULT 3,
  `proficiency_gap` DECIMAL(5, 2) NOT NULL DEFAULT 1.00,
  `priority_score` DECIMAL(5, 2) NOT NULL DEFAULT 0.00,
  `severity` ENUM('LOW', 'MEDIUM', 'HIGH', 'CRITICAL') NOT NULL DEFAULT 'MEDIUM',
  `created_at` DATETIME DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT `fk_sg_analysis` FOREIGN KEY (`analysis_id`) REFERENCES `skill_gap_analysis` (`id`) ON DELETE CASCADE,
  CONSTRAINT `fk_sg_user` FOREIGN KEY (`user_id`) REFERENCES `users` (`id`) ON DELETE CASCADE,
  CONSTRAINT `fk_sg_career` FOREIGN KEY (`career_id`) REFERENCES `careers` (`id`) ON DELETE CASCADE,
  CONSTRAINT `fk_sg_skill` FOREIGN KEY (`skill_id`) REFERENCES `skills` (`id`) ON DELETE CASCADE,
  UNIQUE KEY `uk_analysis_skill` (`analysis_id`, `skill_id`),
  INDEX `idx_sg_user` (`user_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 18. Roadmaps Table
CREATE TABLE IF NOT EXISTS `roadmaps` (
  `id` INT AUTO_INCREMENT PRIMARY KEY,
  `user_id` INT NOT NULL,
  `career_id` INT NOT NULL,
  `title` VARCHAR(255) NOT NULL,
  `total_skills` INT NOT NULL DEFAULT 0,
  `completed_skills` INT NOT NULL DEFAULT 0,
  `completion_percentage` DECIMAL(5, 2) NOT NULL DEFAULT 0.00,
  `estimated_duration_weeks` INT NOT NULL DEFAULT 4,
  `created_at` DATETIME DEFAULT CURRENT_TIMESTAMP,
  `updated_at` DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  CONSTRAINT `fk_rm_user` FOREIGN KEY (`user_id`) REFERENCES `users` (`id`) ON DELETE CASCADE,
  CONSTRAINT `fk_rm_career` FOREIGN KEY (`career_id`) REFERENCES `careers` (`id`) ON DELETE CASCADE,
  UNIQUE KEY `uk_user_career_roadmap` (`user_id`, `career_id`),
  INDEX `idx_rm_user` (`user_id`),
  INDEX `idx_rm_user_updated` (`user_id`, `updated_at`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 19. Roadmap Milestone Nodes Table
CREATE TABLE IF NOT EXISTS `roadmap_nodes` (
  `id` INT AUTO_INCREMENT PRIMARY KEY,
  `roadmap_id` INT NOT NULL,
  `skill_id` INT NOT NULL,
  `step_number` INT NOT NULL DEFAULT 1,
  `phase_name` VARCHAR(100) NOT NULL DEFAULT 'Foundation',
  `target_level` VARCHAR(20) NOT NULL DEFAULT 'Intermediate',
  `estimated_hours` INT NOT NULL DEFAULT 10,
  `status` ENUM('Not Started', 'In Progress', 'Completed') NOT NULL DEFAULT 'Not Started',
  `prerequisite_skill_ids` VARCHAR(255) DEFAULT NULL,
  `updated_at` DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  CONSTRAINT `fk_rmn_roadmap` FOREIGN KEY (`roadmap_id`) REFERENCES `roadmaps` (`id`) ON DELETE CASCADE,
  CONSTRAINT `fk_rmn_skill` FOREIGN KEY (`skill_id`) REFERENCES `skills` (`id`) ON DELETE CASCADE,
  UNIQUE KEY `uk_roadmap_step` (`roadmap_id`, `step_number`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 20. Learning Resources Table
CREATE TABLE IF NOT EXISTS `learning_resources` (
  `id` INT AUTO_INCREMENT PRIMARY KEY,
  `skill_id` INT NOT NULL,
  `title` VARCHAR(255) NOT NULL,
  `resource_type` ENUM('Course', 'Documentation', 'Video', 'Book', 'Project') NOT NULL DEFAULT 'Course',
  `url` VARCHAR(500) NOT NULL,
  `platform` VARCHAR(100) DEFAULT 'Online',
  `difficulty` ENUM('Beginner', 'Intermediate', 'Advanced') NOT NULL DEFAULT 'Intermediate',
  `estimated_hours` INT DEFAULT 5,
  CONSTRAINT `fk_lr_skill` FOREIGN KEY (`skill_id`) REFERENCES `skills` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 21. Activity Logs Table
CREATE TABLE IF NOT EXISTS `activity_logs` (
  `id` INT AUTO_INCREMENT PRIMARY KEY,
  `user_id` INT NOT NULL,
  `activity_type` VARCHAR(50) NOT NULL,
  `title` VARCHAR(255) NOT NULL,
  `description` TEXT DEFAULT NULL,
  `created_at` DATETIME DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT `fk_act_user` FOREIGN KEY (`user_id`) REFERENCES `users` (`id`) ON DELETE CASCADE,
  INDEX `idx_activity_user` (`user_id`, `created_at`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 22. Notifications Table
CREATE TABLE IF NOT EXISTS `notifications` (
  `id` INT AUTO_INCREMENT PRIMARY KEY,
  `user_id` INT NOT NULL,
  `title` VARCHAR(255) NOT NULL,
  `message` TEXT NOT NULL,
  `notification_type` ENUM('INFO', 'SUCCESS', 'WARNING', 'REMINDER') NOT NULL DEFAULT 'INFO',
  `is_read` TINYINT(1) NOT NULL DEFAULT 0,
  `read_at` DATETIME DEFAULT NULL,
  `created_at` DATETIME DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT `fk_notif_user` FOREIGN KEY (`user_id`) REFERENCES `users` (`id`) ON DELETE CASCADE,
  INDEX `idx_notif_user` (`user_id`, `is_read`, `created_at`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 23. Model Registry Table
CREATE TABLE IF NOT EXISTS `model_registry` (
  `id` INT AUTO_INCREMENT PRIMARY KEY,
  `model_name` VARCHAR(50) NOT NULL,
  `model_version` VARCHAR(50) NOT NULL,
  `experiment_id` VARCHAR(50) DEFAULT NULL,
  `dataset_version` VARCHAR(20) DEFAULT '1.0',
  `status` ENUM('Candidate', 'Production', 'Archived') NOT NULL DEFAULT 'Candidate',
  `f1_score` DECIMAL(5, 4) DEFAULT 0.0000,
  `ndcg_at_5` DECIMAL(5, 4) DEFAULT 0.0000,
  `validation_status` ENUM('UNVALIDATED', 'VALIDATED', 'DEPRECATED') NOT NULL DEFAULT 'VALIDATED',
  `created_at` DATETIME DEFAULT CURRENT_TIMESTAMP,
  `promoted_at` DATETIME DEFAULT NULL,
  INDEX `idx_mr_status` (`status`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 24. Model Audit Logs Table
CREATE TABLE IF NOT EXISTS `model_audit_logs` (
  `id` INT AUTO_INCREMENT PRIMARY KEY,
  `model_id` INT NOT NULL,
  `admin_id` INT NOT NULL,
  `action` ENUM('PROMOTED', 'ROLLED_BACK', 'ARCHIVED') NOT NULL,
  `experiment_id` VARCHAR(50) DEFAULT NULL,
  `notes` TEXT DEFAULT NULL,
  `timestamp` DATETIME DEFAULT CURRENT_TIMESTAMP,
  INDEX `idx_mal_model` (`model_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Seed initial model registry records if not already populated
INSERT INTO `model_registry` (`model_name`, `model_version`, `experiment_id`, `dataset_version`, `status`, `f1_score`, `ndcg_at_5`, `validation_status`, `promoted_at`)
VALUES
  ('Hybrid', 'career-matcher-v1.0', 'EXP-2026-002', '1.0', 'Production', 0.7794, 0.9613, 'VALIDATED', NOW()),
  ('TF-IDF', 'tfidf-baseline-v1.0', 'EXP-2026-002', '1.0', 'Candidate', 0.6538, 0.8596, 'VALIDATED', NULL),
  ('SBERT', 'sbert-transformer-v1.0', 'EXP-2026-002', '1.0', 'Candidate', 0.5765, 0.7861, 'VALIDATED', NULL),
  ('Word2Vec', 'w2v-baseline-v1.0', 'EXP-2026-002', '1.0', 'Candidate', 0.5636, 0.7392, 'VALIDATED', NULL)
ON DUPLICATE KEY UPDATE `model_name` = VALUES(`model_name`);

-- Re-enable foreign key checks
SET FOREIGN_KEY_CHECKS = 1;
