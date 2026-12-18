import mysql.connector
from mysql.connector import Error
from mysql.connector.pooling import MySQLConnectionPool
from mysql.connector.errors import PoolError
import logging
import threading
from config import Config

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class Database:
    """
    Reusable database connection manager using mysql.connector.
    Provides parameterized query execution to prevent SQL injection.
    """

    # Reusing authenticated MySQL connections avoids the handshake and TLS
    # setup on every small query. PooledConnection.close() returns a connection
    # to this pool, so existing data-access methods keep their current shape.
    _connection_pool = None
    _pool_lock = threading.Lock()
    _pool_size = 10

    @classmethod
    def _get_connection_pool(cls):
        if cls._connection_pool is None:
            with cls._pool_lock:
                if cls._connection_pool is None:
                    cls._connection_pool = MySQLConnectionPool(
                        pool_name='career_guidance_pool',
                        pool_size=cls._pool_size,
                        pool_reset_session=True,
                        host=Config.DB_HOST,
                        port=Config.DB_PORT,
                        user=Config.DB_USER,
                        password=Config.DB_PASSWORD,
                        database=Config.DB_NAME,
                        charset='utf8mb4'
                    )
        return cls._connection_pool

    @classmethod
    def get_connection(cls):
        """Returns a reusable connection from the process-wide MySQL pool."""
        try:
            return cls._get_connection_pool().get_connection()
        except (Error, PoolError) as err:
            logger.warning(f"Database connection error: {err}")
            return None

    @classmethod
    def execute_query(cls, query, params=None, fetchall=False, fetchone=False, commit=False):
        """
        Executes a parameterized SQL query safely.
        """
        conn = cls.get_connection()
        if not conn:
            return None

        cursor = None
        try:
            cursor = conn.cursor(dictionary=True)
            cursor.execute(query, params or ())

            result = None
            if commit:
                conn.commit()
                result = cursor.lastrowid or cursor.rowcount
            elif fetchall:
                result = cursor.fetchall()
            elif fetchone:
                result = cursor.fetchone()

            return result
        except Error as err:
            logger.error(f"SQL Execution Error: {err} | Query: {query}")
            if commit and conn:
                conn.rollback()
            return None
        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()

    @classmethod
    def check_connection(cls):
        """Helper to test database availability during application boot."""
        conn = cls.get_connection()
        if not conn:
            return False
        try:
            # Pool checkout pings/reconnects stale connections before returning
            # them, so this only checks the checked-out connection locally.
            return conn.is_connected()
        finally:
            conn.close()

    @classmethod
    def get_user_resumes(cls, user_id):
        """Fetches all resumes for a given user ordered by uploaded_at descending."""
        res = cls.execute_query(
            "SELECT * FROM resumes WHERE user_id = %s ORDER BY uploaded_at DESC",
            (user_id,),
            fetchall=True
        )
        return res if isinstance(res, list) else []

    @classmethod
    def initialize_schema(cls):
        """Ensures all Phase 9 database tables exist upon startup.

        Also runs safe ALTER TABLE migrations to fix any column name
        mismatches present in databases created before the column
        names were standardised to match the application routes.
        """
        conn = cls.get_connection()
        if not conn:
            return False

        cursor = None
        try:
            cursor = conn.cursor()

            # Helper to inspect table columns safely
            def get_existing_columns(table_name):
                try:
                    cursor.execute(f"SHOW COLUMNS FROM `{table_name}`")
                    return [row[0] for row in cursor.fetchall()]
                except Exception:
                    return []

            # 1. education: cgpa_percentage -> grade
            edu_cols = get_existing_columns('education')
            if 'cgpa_percentage' in edu_cols and 'grade' not in edu_cols:
                try:
                    cursor.execute("ALTER TABLE `education` CHANGE COLUMN `cgpa_percentage` `grade` VARCHAR(20) DEFAULT NULL")
                except Exception as err:
                    logger.warning(f"Migration education error: {err}")

            # 2. experience: company -> company_name & add employment_type
            exp_cols = get_existing_columns('experience')
            if 'company' in exp_cols and 'company_name' not in exp_cols:
                try:
                    cursor.execute("ALTER TABLE `experience` CHANGE COLUMN `company` `company_name` VARCHAR(255) NOT NULL DEFAULT ''")
                except Exception as err:
                    logger.warning(f"Migration experience rename error: {err}")
            exp_cols = get_existing_columns('experience')
            if 'employment_type' not in exp_cols and exp_cols:
                try:
                    cursor.execute("ALTER TABLE `experience` ADD COLUMN `employment_type` VARCHAR(50) DEFAULT 'Full-time' AFTER `company_name`")
                except Exception as err:
                    logger.warning(f"Migration experience add column error: {err}")

            # 3. projects: title -> project_name, technologies_used -> technologies
            proj_cols = get_existing_columns('projects')
            if 'title' in proj_cols and 'project_name' not in proj_cols:
                try:
                    cursor.execute("ALTER TABLE `projects` CHANGE COLUMN `title` `project_name` VARCHAR(255) NOT NULL")
                except Exception as err:
                    logger.warning(f"Migration projects rename title error: {err}")
            proj_cols = get_existing_columns('projects')
            if 'technologies_used' in proj_cols and 'technologies' not in proj_cols:
                try:
                    cursor.execute("ALTER TABLE `projects` CHANGE COLUMN `technologies_used` `technologies` VARCHAR(255) DEFAULT NULL")
                except Exception as err:
                    logger.warning(f"Migration projects rename tech error: {err}")

            # 4. certifications: title -> certificate_name
            cert_cols = get_existing_columns('certifications')
            if 'title' in cert_cols and 'certificate_name' not in cert_cols:
                try:
                    cursor.execute("ALTER TABLE `certifications` CHANGE COLUMN `title` `certificate_name` VARCHAR(255) NOT NULL")
                except Exception as err:
                    logger.warning(f"Migration certifications error: {err}")

            # 5. career_interests: interest_level -> VARCHAR(20) & unique key
            ci_cols = get_existing_columns('career_interests')
            if 'interest_level' in ci_cols:
                try:
                    cursor.execute("ALTER TABLE `career_interests` MODIFY COLUMN `interest_level` VARCHAR(20) DEFAULT 'High'")
                except Exception as err:
                    logger.warning(f"Migration career_interests modify error: {err}")
            if ci_cols:
                try:
                    cursor.execute("SHOW INDEX FROM `career_interests` WHERE Key_name = 'uk_ci_user_career'")
                    if not cursor.fetchall():
                        cursor.execute("ALTER TABLE `career_interests` ADD UNIQUE KEY `uk_ci_user_career` (`user_id`, `career_name`)")
                except Exception as err:
                    logger.warning(f"Migration career_interests index error: {err}")

            # 6. career_skills: add is_required column if missing
            cs_cols = get_existing_columns('career_skills')
            if 'is_required' not in cs_cols and cs_cols:
                try:
                    cursor.execute("ALTER TABLE `career_skills` ADD COLUMN `is_required` TINYINT(1) NOT NULL DEFAULT 1 AFTER `skill_type`")
                except Exception as err:
                    logger.warning(f"Migration career_skills add is_required error: {err}")

            # 7. users: add is_active column if missing
            u_cols = get_existing_columns('users')
            if 'is_active' not in u_cols and u_cols:
                try:
                    cursor.execute("ALTER TABLE `users` ADD COLUMN `is_active` TINYINT(1) NOT NULL DEFAULT 1 AFTER `role`")
                except Exception as err:
                    logger.warning(f"Migration users add is_active error: {err}")

            # 8. activity_logs: broaden activity_type from ENUM to VARCHAR(50) for admin audit logs
            act_cols = get_existing_columns('activity_logs')
            if 'activity_type' in act_cols:
                try:
                    cursor.execute("ALTER TABLE `activity_logs` MODIFY COLUMN `activity_type` VARCHAR(50) NOT NULL")
                except Exception as err:
                    logger.warning(f"Migration activity_logs modify activity_type error: {err}")

            # 9. skills: add is_active column if missing
            sk_cols = get_existing_columns('skills')
            if 'is_active' not in sk_cols and sk_cols:
                try:
                    cursor.execute("ALTER TABLE `skills` ADD COLUMN `is_active` TINYINT(1) NOT NULL DEFAULT 1 AFTER `description`")
                except Exception as err:
                    logger.warning(f"Migration skills add is_active error: {err}")

            conn.commit()

            tables = [
                """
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
                """,
                """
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
                """,
                """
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
                """,
                """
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
                """,
                """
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
                """,
                """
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
                """,
                """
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
                """,
                """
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
                  INDEX `idx_resumes_user` (`user_id`)
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
                """,
                """
                CREATE TABLE IF NOT EXISTS `skills` (
                  `id` INT AUTO_INCREMENT PRIMARY KEY,
                  `name` VARCHAR(100) NOT NULL UNIQUE,
                  `category` VARCHAR(50) NOT NULL DEFAULT 'Technical',
                  `description` TEXT DEFAULT NULL,
                  `is_active` TINYINT(1) NOT NULL DEFAULT 1,
                  `created_at` DATETIME DEFAULT CURRENT_TIMESTAMP,
                  `updated_at` DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                  INDEX `idx_skills_category` (`category`)
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
                """,
                """
                CREATE TABLE IF NOT EXISTS `skill_aliases` (
                  `id` INT AUTO_INCREMENT PRIMARY KEY,
                  `skill_id` INT NOT NULL,
                  `alias_name` VARCHAR(100) NOT NULL,
                  `created_at` DATETIME DEFAULT CURRENT_TIMESTAMP,
                  CONSTRAINT `fk_sa_skill` FOREIGN KEY (`skill_id`) REFERENCES `skills` (`id`) ON DELETE CASCADE,
                  UNIQUE KEY `uk_skill_alias` (`skill_id`, `alias_name`),
                  INDEX `idx_sa_alias` (`alias_name`)
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
                """,
                """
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
                """,
                """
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
                  INDEX `idx_careers_category` (`category`)
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
                """,
                """
                CREATE TABLE IF NOT EXISTS `career_aliases` (
                  `id` INT AUTO_INCREMENT PRIMARY KEY,
                  `career_id` INT NOT NULL,
                  `alias_name` VARCHAR(100) NOT NULL,
                  `created_at` DATETIME DEFAULT CURRENT_TIMESTAMP,
                  CONSTRAINT `fk_ca_career` FOREIGN KEY (`career_id`) REFERENCES `careers` (`id`) ON DELETE CASCADE,
                  UNIQUE KEY `uk_career_alias` (`career_id`, `alias_name`)
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
                """,
                """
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
                """,
                """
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
                  INDEX `idx_rec_user` (`user_id`)
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
                """,
                """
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
                  INDEX `idx_sga_user` (`user_id`)
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
                """,
                """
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
                """,
                """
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
                  INDEX `idx_rm_user` (`user_id`)
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
                """,
                """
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
                """,
                """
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
                """,
                """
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
                """,
                """
                CREATE TABLE IF NOT EXISTS `notifications` (
                  `id` INT AUTO_INCREMENT PRIMARY KEY,
                  `user_id` INT NOT NULL,
                  `title` VARCHAR(255) NOT NULL,
                  `message` TEXT NOT NULL,
                  `notification_type` ENUM('INFO', 'SUCCESS', 'WARNING', 'REMINDER') NOT NULL DEFAULT 'INFO',
                  `is_read` TINYINT(1) NOT NULL DEFAULT 0,
                  `created_at` DATETIME DEFAULT CURRENT_TIMESTAMP,
                  CONSTRAINT `fk_notif_user` FOREIGN KEY (`user_id`) REFERENCES `users` (`id`) ON DELETE CASCADE,
                  INDEX `idx_notif_user` (`user_id`, `is_read`, `created_at`)
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
                """,
                """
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
                """,
                """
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
                """
            ]

            for table_sql in tables:
                cursor.execute(table_sql)

            # Insert initial model registry records if empty
            cursor.execute("SELECT COUNT(*) FROM model_registry")
            cnt = cursor.fetchone()[0]
            if cnt == 0:
                cursor.execute(
                    """INSERT INTO model_registry (model_name, model_version, experiment_id, dataset_version, status, f1_score, ndcg_at_5, validation_status, promoted_at)
                       VALUES ('Hybrid', 'career-matcher-v1.0', 'EXP-2026-002', '1.0', 'Production', 0.7794, 0.9613, 'VALIDATED', NOW()),
                              ('TF-IDF', 'tfidf-baseline-v1.0', 'EXP-2026-002', '1.0', 'Candidate', 0.6538, 0.8596, 'VALIDATED', NULL),
                              ('SBERT', 'sbert-transformer-v1.0', 'EXP-2026-002', '1.0', 'Candidate', 0.5765, 0.7861, 'VALIDATED', NULL),
                              ('Word2Vec', 'w2v-baseline-v1.0', 'EXP-2026-002', '1.0', 'Candidate', 0.5636, 0.7392, 'VALIDATED', NULL)"""
                )

            conn.commit()

            # Automatically seed career knowledge base if careers or skills tables are empty
            try:
                cursor.execute("SELECT COUNT(*) FROM careers")
                c_cnt = cursor.fetchone()[0]
                cursor.execute("SELECT COUNT(*) FROM skills")
                s_cnt = cursor.fetchone()[0]
                if c_cnt == 0 or s_cnt == 0:
                    cls.seed_career_knowledge_base()
            except Exception as e:
                logger.warning(f"Auto-seeding career knowledge base skipped: {e}")

            return True
        except Error as err:
            logger.error(f"Error initializing schema: {err}")
            return False
        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()


    @classmethod
    def seed_career_knowledge_base(cls):
        """Seeds canonical careers, skills, and requirements from dataset CSV files."""
        try:
            from database.seed_data import seed_database
            return seed_database()
        except Exception as e:
            logger.error(f"Failed to seed career knowledge base: {e}")
            return False

    # ------------------------------------------------------------
    # USER & AUTH HELPER METHODS
    # ------------------------------------------------------------

    @classmethod
    def get_user_by_email(cls, email):
        """Retrieves user record by email address using parameterized SQL."""
        query = "SELECT * FROM users WHERE email = %s"
        return cls.execute_query(query, (email.strip().lower(),), fetchone=True)

    @classmethod
    def get_user_by_id(cls, user_id):
        """Retrieves user record by primary key user_id."""
        query = "SELECT id, username, email, role, is_active, created_at FROM users WHERE id = %s"
        return cls.execute_query(query, (user_id,), fetchone=True)

    @classmethod
    def user_email_exists(cls, email):
        """Checks whether an email address is already registered."""
        query = "SELECT id FROM users WHERE email = %s"
        res = cls.execute_query(query, (email.strip().lower(),), fetchone=True)
        return res is not None

    @classmethod
    def create_user(cls, username, email, password_hash, role='student', full_name=None, phone=None):
        """Registers a new user record and initializes their profile."""
        conn = cls.get_connection()
        if not conn:
            return None

        cursor = None
        try:
            conn.autocommit = False
            cursor = conn.cursor(dictionary=True)

            user_sql = "INSERT INTO users (username, email, password_hash, role) VALUES (%s, %s, %s, %s)"
            cursor.execute(user_sql, (username.strip(), email.strip().lower(), password_hash, role))
            user_id = cursor.lastrowid

            profile_name = full_name if full_name else username
            profile_sql = "INSERT INTO profiles (user_id, full_name, phone) VALUES (%s, %s, %s)"
            cursor.execute(profile_sql, (user_id, profile_name, phone))

            conn.commit()
            return user_id
        except Error as err:
            logger.error(f"Error creating user {email}: {err}")
            if conn:
                conn.rollback()
            return None
        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()

    @classmethod
    def get_user_profile(cls, user_id):
        """Fetches joined user and profile information."""
        query = """
            SELECT u.id as user_id, u.username, u.email, u.role, u.created_at,
                   p.full_name, p.phone, p.date_of_birth, p.gender, p.location,
                   p.preferred_location, p.career_goal, p.degree, p.experience_years, p.bio
            FROM users u
            LEFT JOIN profiles p ON u.id = p.user_id
            WHERE u.id = %s
        """
        return cls.execute_query(query, (user_id,), fetchone=True)

    # ------------------------------------------------------------
    # RESUME DATABASE METHODS
    # ------------------------------------------------------------

    @classmethod
    def get_user_resumes(cls, user_id):
        """Retrieves candidate resume records from database ordered by uploaded_at DESC."""
        query = "SELECT * FROM resumes WHERE user_id = %s ORDER BY uploaded_at DESC"
        res = cls.execute_query(query, (user_id,), fetchall=True)
        return res if res is not None else []

    @classmethod
    def get_resume_by_id(cls, resume_id, user_id=None):
        """Retrieves a single resume record by ID, optionally verifying ownership with user_id."""
        if user_id is not None:
            query = "SELECT * FROM resumes WHERE id = %s AND user_id = %s"
            return cls.execute_query(query, (resume_id, user_id), fetchone=True)
        query = "SELECT * FROM resumes WHERE id = %s"
        return cls.execute_query(query, (resume_id,), fetchone=True)

    @classmethod
    def get_latest_user_resume(cls, user_id):
        """Retrieves the most recently uploaded resume for a given candidate."""
        query = "SELECT * FROM resumes WHERE user_id = %s ORDER BY uploaded_at DESC LIMIT 1"
        return cls.execute_query(query, (user_id,), fetchone=True)

    @classmethod
    def create_resume_record(cls, user_id, original_filename, stored_filename, file_type, file_size, extracted_text=None, processing_status='uploaded'):
        """Inserts a new resume record and returns the auto-generated resume id."""
        query = """
            INSERT INTO resumes (user_id, original_filename, stored_filename, file_type, file_size, extracted_text, processing_status)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
        """
        return cls.execute_query(
            query,
            (user_id, original_filename, stored_filename, file_type, file_size, extracted_text, processing_status),
            commit=True
        )

    @classmethod
    def update_resume_status(cls, resume_id, user_id, status, extracted_text=None):
        """Updates processing status and extracted text for an existing resume record."""
        if extracted_text is not None:
            query = "UPDATE resumes SET processing_status = %s, extracted_text = %s WHERE id = %s AND user_id = %s"
            return cls.execute_query(query, (status, extracted_text, resume_id, user_id), commit=True)
        else:
            query = "UPDATE resumes SET processing_status = %s WHERE id = %s AND user_id = %s"
            return cls.execute_query(query, (status, resume_id, user_id), commit=True)

    @classmethod
    def delete_resume_record(cls, resume_id, user_id):
        """Deletes a resume record ensuring user_id ownership."""
        query = "DELETE FROM resumes WHERE id = %s AND user_id = %s"
        return cls.execute_query(query, (resume_id, user_id), commit=True)

    @classmethod
    def get_skill_by_name_or_alias(cls, skill_token):
        """
        Looks up a skill by exact name or registered alias.
        """
        if not skill_token or not str(skill_token).strip():
            return None
        token = str(skill_token).strip().lower()
        # Check direct skill name match
        direct = cls.execute_query("SELECT * FROM skills WHERE LOWER(name) = %s", (token,), fetchone=True)
        if direct:
            return direct
        # Check alias match
        alias_match = cls.execute_query("""
            SELECT s.* FROM skills s
            JOIN skill_aliases sa ON s.id = sa.skill_id
            WHERE LOWER(sa.alias_name) = %s
        """, (token,), fetchone=True)
        return alias_match

    @classmethod
    def get_all_skills_taxonomy(cls):
        """Retrieves all registered canonical skills."""
        query = "SELECT id, name, category, description FROM skills ORDER BY category, name"
        res = cls.execute_query(query, fetchall=True)
        return res if isinstance(res, list) else []

    # ------------------------------------------------------------
    # CAREER & RECOMMENDATION HELPER METHODS
    # ------------------------------------------------------------

    @classmethod
    def seed_career_knowledge_base(cls, force=False):
        """
        Seeds canonical skills, aliases, career profiles, and career requirements
        idempotently from the curated taxonomy and dataset files into MySQL.
        Preserves existing user data and avoids duplicate records.
        """
        conn = cls.get_connection()
        if not conn:
            return False

        cursor = None
        try:
            conn.autocommit = False
            cursor = conn.cursor(dictionary=True)

            # 1. Seed Canonical Skills
            from ml.skills_data import TECHNICAL_SKILLS, PROFESSIONAL_SKILLS
            from ml.skill_normalizer import SkillNormalizer

            for domain, skills_list in {**TECHNICAL_SKILLS, **PROFESSIONAL_SKILLS}.items():
                cat = 'Soft Skill' if domain == 'Professional & Interpersonal' else 'Technical'
                for skill_name in skills_list:
                    cursor.execute("""
                        INSERT INTO skills (name, category, description)
                        VALUES (%s, %s, %s)
                        ON DUPLICATE KEY UPDATE category = VALUES(category)
                    """, (skill_name, cat, f"Curated {cat.lower()} competency for {domain}."))

            # Load skill lookup map (name -> id)
            cursor.execute("SELECT id, name FROM skills")
            skill_map = {row['name'].lower(): row['id'] for row in cursor.fetchall()}

            # 2. Seed Skill Aliases
            for alias, canonical in SkillNormalizer.SKILL_ALIASES.items():
                c_id = skill_map.get(canonical.lower())
                if c_id and alias.lower() != canonical.lower():
                    cursor.execute("""
                        INSERT IGNORE INTO skill_aliases (skill_id, alias_name)
                        VALUES (%s, %s)
                    """, (c_id, alias.lower()))

            # 3. Seed Careers from dataset/careers.csv
            import csv
            import os
            base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
            careers_csv = os.path.join(base_dir, 'dataset', 'careers.csv')
            career_skills_csv = os.path.join(base_dir, 'dataset', 'career_skills.csv')

            if os.path.exists(careers_csv):
                with open(careers_csv, 'r', encoding='utf-8') as f:
                    reader = csv.DictReader(f)
                    for row in reader:
                        cname = row['career_name'].strip()
                        cat = row['category'].strip()
                        s_desc = row['short_description'].strip()
                        d_desc = row['detailed_description'].strip()
                        edu = row.get('education_requirement', '').strip()
                        exp = row.get('experience_requirement', '').strip()
                        try:
                            min_sal = float(row.get('min_salary', 60000))
                        except (ValueError, TypeError):
                            min_sal = 60000.0
                        try:
                            max_sal = float(row.get('max_salary', 120000))
                        except (ValueError, TypeError):
                            max_sal = 120000.0
                        demand = row.get('demand_level', 'High').strip()
                        growth = row.get('growth_level', 'Fast').strip()

                        cursor.execute("""
                            INSERT INTO careers (career_name, category, short_description, detailed_description,
                                                education_requirement, experience_requirement, min_salary, max_salary,
                                                demand_level, growth_level, is_active)
                            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, 1)
                            ON DUPLICATE KEY UPDATE
                                category = VALUES(category),
                                short_description = VALUES(short_description),
                                detailed_description = VALUES(detailed_description),
                                education_requirement = VALUES(education_requirement),
                                experience_requirement = VALUES(experience_requirement),
                                min_salary = VALUES(min_salary),
                                max_salary = VALUES(max_salary),
                                demand_level = VALUES(demand_level),
                                growth_level = VALUES(growth_level),
                                is_active = 1
                        """, (cname, cat, s_desc, d_desc, edu, exp, min_sal, max_sal, demand, growth))

            # Load career lookup map (career_name -> id)
            cursor.execute("SELECT id, career_name FROM careers")
            career_map = {row['career_name'].lower(): row['id'] for row in cursor.fetchall()}

            # 4. Seed Career Skills from dataset/career_skills.csv
            if os.path.exists(career_skills_csv):
                with open(career_skills_csv, 'r', encoding='utf-8') as f:
                    reader = csv.DictReader(f)
                    for row in reader:
                        cname = row['career_name'].strip().lower()
                        sname = row['skill_name'].strip().lower()
                        career_id = career_map.get(cname)
                        skill_id = skill_map.get(sname)

                        if career_id and skill_id:
                            try:
                                imp = int(row.get('importance', 3))
                            except (ValueError, TypeError):
                                imp = 3
                            try:
                                yrs = int(row.get('recommended_years', 1))
                            except (ValueError, TypeError):
                                yrs = 1
                            min_lvl = row.get('minimum_level', 'Intermediate').strip()
                            stype = row.get('skill_type', 'Technical').strip()
                            try:
                                is_req = int(row.get('is_required', 1))
                            except (ValueError, TypeError):
                                is_req = 1

                            cursor.execute("""
                                INSERT INTO career_skills (career_id, skill_id, importance, minimum_level,
                                                          recommended_years, skill_type, is_required)
                                VALUES (%s, %s, %s, %s, %s, %s, %s)
                                ON DUPLICATE KEY UPDATE
                                    importance = VALUES(importance),
                                    minimum_level = VALUES(minimum_level),
                                    recommended_years = VALUES(recommended_years),
                                    skill_type = VALUES(skill_type),
                                    is_required = VALUES(is_required)
                            """, (career_id, skill_id, imp, min_lvl, yrs, stype, is_req))

            conn.commit()
            return True
        except Error as err:
            logger.error(f"Error seeding career knowledge base: {err}")
            if conn:
                conn.rollback()
            return False
        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()

    @classmethod
    def get_all_careers(cls, active_only=True, search=None, category=None, demand=None, growth=None, skill_name=None):
        """Retrieves careers list with search and filtering by title, category, description, and skills."""
        where_clauses = []
        params = []

        if active_only:
            where_clauses.append("c.is_active = 1")

        if search and search.strip():
            pattern = f"%{search.strip().lower()}%"
            where_clauses.append("""(
                LOWER(c.career_name) LIKE %s 
                OR LOWER(c.category) LIKE %s 
                OR LOWER(c.short_description) LIKE %s
                OR EXISTS (
                    SELECT 1 FROM career_skills cs2 
                    JOIN skills s2 ON cs2.skill_id = s2.id 
                    WHERE cs2.career_id = c.id AND LOWER(s2.name) LIKE %s
                )
            )""")
            params.extend([pattern, pattern, pattern, pattern])

        if skill_name and skill_name.strip():
            s_pattern = f"%{skill_name.strip().lower()}%"
            where_clauses.append("""EXISTS (
                SELECT 1 FROM career_skills cs3 
                JOIN skills s3 ON cs3.skill_id = s3.id 
                WHERE cs3.career_id = c.id AND LOWER(s3.name) LIKE %s
            )""")
            params.append(s_pattern)

        if category and category.strip() and category != 'All':
            where_clauses.append("c.category = %s")
            params.append(category.strip())

        if demand and demand.strip() and demand != 'All':
            where_clauses.append("c.demand_level = %s")
            params.append(demand.strip())

        if growth and growth.strip() and growth != 'All':
            where_clauses.append("c.growth_level = %s")
            params.append(growth.strip())

        where_sql = " WHERE " + " AND ".join(where_clauses) if where_clauses else ""
        query = f"""
            SELECT c.*, 
                   COALESCE(SUM(CASE WHEN cs.is_required = 1 THEN 1 ELSE 0 END), 0) as required_skill_count,
                   COALESCE(SUM(CASE WHEN cs.is_required = 0 THEN 1 ELSE 0 END), 0) as preferred_skill_count,
                   COUNT(cs.id) as total_skill_count
            FROM careers c
            LEFT JOIN career_skills cs ON c.id = cs.career_id
            {where_sql}
            GROUP BY c.id
            ORDER BY c.category, c.career_name
        """
        res = cls.execute_query(query, tuple(params), fetchall=True)
        return res if res is not None else []

    @classmethod
    def get_career_by_id(cls, career_id):
        """Retrieves single career record by primary key."""
        query = "SELECT * FROM careers WHERE id = %s"
        return cls.execute_query(query, (career_id,), fetchone=True)

    @classmethod
    def get_career_by_name(cls, career_name):
        """Retrieves single career record by case-insensitive name."""
        if not career_name or not str(career_name).strip():
            return None
        query = "SELECT * FROM careers WHERE LOWER(career_name) = %s"
        return cls.execute_query(query, (str(career_name).strip().lower(),), fetchone=True)

    @classmethod
    def get_career_skills(cls, career_id, requirement_type=None):
        """Retrieves skills for a career ordered by is_required DESC, importance DESC."""
        where_extra = ""
        params = [career_id]
        if requirement_type == 'Required':
            where_extra = " AND cs.is_required = 1"
        elif requirement_type == 'Preferred':
            where_extra = " AND cs.is_required = 0"

        query = f"""
            SELECT cs.id as career_skill_id, cs.career_id, cs.skill_id, cs.importance,
                   cs.minimum_level, cs.recommended_years, cs.skill_type, cs.is_required,
                   s.name as skill_name, s.category as skill_category, s.description as skill_description
            FROM career_skills cs
            JOIN skills s ON cs.skill_id = s.id
            WHERE cs.career_id = %s {where_extra}
            ORDER BY cs.is_required DESC, cs.importance DESC, s.name ASC
        """
        res = cls.execute_query(query, tuple(params), fetchall=True)
        return res if isinstance(res, list) else []

    @classmethod
    def get_all_career_skills(cls):
        """Loads career skill requirements in one query and groups them by career."""
        query = """
            SELECT cs.id as career_skill_id, cs.career_id, cs.skill_id, cs.importance,
                   cs.minimum_level, cs.recommended_years, cs.skill_type, cs.is_required,
                   s.name as skill_name, s.category as skill_category, s.description as skill_description
            FROM career_skills cs
            JOIN skills s ON cs.skill_id = s.id
            ORDER BY cs.career_id, cs.is_required DESC, cs.importance DESC, s.name ASC
        """
        rows = cls.execute_query(query, fetchall=True)
        grouped = {}
        for row in rows if isinstance(rows, list) else []:
            grouped.setdefault(row['career_id'], []).append(row)
        return grouped

    @classmethod
    def get_career_required_skills(cls, career_id):
        """Retrieves required/mandatory skills for a career."""
        return cls.get_career_skills(career_id, requirement_type='Required')

    @classmethod
    def get_career_preferred_skills(cls, career_id):
        """Retrieves preferred/optional skills for a career."""
        return cls.get_career_skills(career_id, requirement_type='Preferred')

    @classmethod
    def create_career(cls, career_name, category, short_description, detailed_description=None,
                      education_requirement=None, experience_requirement=None, min_salary=0.0,
                      max_salary=0.0, demand_level='High', growth_level='Fast'):
        """Creates a new career profile ensuring case-insensitive name uniqueness."""
        cname = career_name.strip()
        existing = cls.get_career_by_name(cname)
        if existing:
            return None  # Duplicate detected
        query = """
            INSERT INTO careers (career_name, category, short_description, detailed_description,
                                education_requirement, experience_requirement, min_salary, max_salary,
                                demand_level, growth_level, is_active)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, 1)
        """
        return cls.execute_query(query, (
            cname, category.strip(), short_description.strip(),
            detailed_description.strip() if detailed_description else short_description.strip(),
            education_requirement.strip() if education_requirement else None,
            experience_requirement.strip() if experience_requirement else None,
            min_salary, max_salary, demand_level, growth_level
        ), commit=True)

    @classmethod
    def update_career(cls, career_id, career_name, category, short_description, detailed_description=None,
                      education_requirement=None, experience_requirement=None, min_salary=0.0,
                      max_salary=0.0, demand_level='High', growth_level='Fast', is_active=1):
        """Updates career metadata preventing name collisions."""
        cname = career_name.strip()
        existing = cls.get_career_by_name(cname)
        if existing and existing['id'] != career_id:
            return False  # Name collision with another career
        query = """
            UPDATE careers
            SET career_name = %s, category = %s, short_description = %s, detailed_description = %s,
                education_requirement = %s, experience_requirement = %s, min_salary = %s, max_salary = %s,
                demand_level = %s, growth_level = %s, is_active = %s
            WHERE id = %s
        """
        return cls.execute_query(query, (
            cname, category.strip(), short_description.strip(),
            detailed_description.strip() if detailed_description else short_description.strip(),
            education_requirement.strip() if education_requirement else None,
            experience_requirement.strip() if experience_requirement else None,
            min_salary, max_salary, demand_level, growth_level, is_active, career_id
        ), commit=True)

    @classmethod
    def delete_career(cls, career_id, soft_delete=True):
        """Deactivates or deletes career record."""
        if soft_delete:
            query = "UPDATE careers SET is_active = 0 WHERE id = %s"
        else:
            query = "DELETE FROM careers WHERE id = %s"
        return cls.execute_query(query, (career_id,), commit=True)

    @classmethod
    def add_career_skill(cls, career_id, skill_id, is_required=1, importance=3, minimum_level='Intermediate',
                         recommended_years=1, skill_type='Technical'):
        """Adds or updates career skill requirement."""
        query = """
            INSERT INTO career_skills (career_id, skill_id, importance, minimum_level, recommended_years, skill_type, is_required)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            ON DUPLICATE KEY UPDATE
                importance = VALUES(importance),
                minimum_level = VALUES(minimum_level),
                recommended_years = VALUES(recommended_years),
                skill_type = VALUES(skill_type),
                is_required = VALUES(is_required)
        """
        return cls.execute_query(query, (
            career_id, skill_id, importance, minimum_level, recommended_years, skill_type, is_required
        ), commit=True)

    @classmethod
    def remove_career_skill(cls, career_id, skill_id):
        """Removes skill association from a career."""
        query = "DELETE FROM career_skills WHERE career_id = %s AND skill_id = %s"
        return cls.execute_query(query, (career_id, skill_id), commit=True)

    @classmethod
    def save_user_recommendations(cls, user_id, recs_list):
        """Saves or updates ML career recommendation scores for a candidate."""
        if not recs_list:
            return False

        for rank, rec in enumerate(recs_list, 1):
            query = """
                INSERT INTO recommendations (user_id, career_id, match_score, weighted_skill_score,
                                            sbert_similarity, tfidf_similarity, matched_skills_count,
                                            missing_skills_count, recommendation_rank,
                                            input_profile_hash, model_version)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                ON DUPLICATE KEY UPDATE
                    match_score = VALUES(match_score),
                    weighted_skill_score = VALUES(weighted_skill_score),
                    sbert_similarity = VALUES(sbert_similarity),
                    tfidf_similarity = VALUES(tfidf_similarity),
                    matched_skills_count = VALUES(matched_skills_count),
                    missing_skills_count = VALUES(missing_skills_count),
                    recommendation_rank = VALUES(recommendation_rank),
                    input_profile_hash = VALUES(input_profile_hash),
                    model_version = VALUES(model_version)
            """
            cls.execute_query(query, (
                user_id, rec['career_id'], rec['match_score'], rec.get('weighted_skill_score', rec.get('rule_based_score', rec['match_score'])),
                rec.get('sbert_similarity', 0.0), rec.get('tfidf_similarity', 0.0), rec.get('matched_skills_count', 0),
                rec.get('missing_skills_count', 0), rank,
                rec.get('input_profile_hash'), rec.get('model_version')
            ), commit=True)
        return True

    @classmethod
    def get_user_recommendations(cls, user_id, limit=10):
        """Retrieves persistent AI career recommendations for a user."""
        query = """
            SELECT r.*, c.career_name, c.category, c.short_description, c.demand_level, c.growth_level
            FROM recommendations r
            JOIN careers c ON r.career_id = c.id
            WHERE r.user_id = %s AND c.is_active = 1
            ORDER BY r.match_score DESC, r.recommendation_rank ASC
            LIMIT %s
        """
        res = cls.execute_query(query, (user_id, limit), fetchall=True)
        return res if res is not None else []

    # ------------------------------------------------------------
    # SKILL GAP ANALYSIS DATABASE METHODS
    # ------------------------------------------------------------

    @classmethod
    def save_skill_gap_analysis(cls, user_id, career_id, summary_dict, detail_list):
        """Saves summary and itemized skill gap records into MySQL database."""
        conn = cls.get_connection()
        if not conn:
            return False

        cursor = None
        try:
            conn.autocommit = False
            cursor = conn.cursor(dictionary=True)

            sum_sql = """
                INSERT INTO skill_gap_analysis (user_id, career_id, skill_coverage, gap_percentage,
                                                matched_count, partial_count, missing_count, total_required_skills)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                ON DUPLICATE KEY UPDATE
                    skill_coverage = VALUES(skill_coverage),
                    gap_percentage = VALUES(gap_percentage),
                    matched_count = VALUES(matched_count),
                    partial_count = VALUES(partial_count),
                    missing_count = VALUES(missing_count),
                    total_required_skills = VALUES(total_required_skills)
            """
            cursor.execute(sum_sql, (
                user_id, career_id, summary_dict['skill_coverage'], summary_dict['gap_percentage'],
                summary_dict['matched_count'], summary_dict['partial_count'], summary_dict['missing_count'],
                summary_dict['total_required_skills']
            ))

            cursor.execute("SELECT id FROM skill_gap_analysis WHERE user_id = %s AND career_id = %s", (user_id, career_id))
            analysis_row = cursor.fetchone()
            analysis_id = analysis_row['id'] if analysis_row else cursor.lastrowid

            detail_sql = """
                INSERT INTO skill_gaps (analysis_id, user_id, career_id, skill_id, status, user_level,
                                       required_level, importance, proficiency_gap, priority_score, severity)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                ON DUPLICATE KEY UPDATE
                    status = VALUES(status),
                    user_level = VALUES(user_level),
                    required_level = VALUES(required_level),
                    importance = VALUES(importance),
                    proficiency_gap = VALUES(proficiency_gap),
                    priority_score = VALUES(priority_score),
                    severity = VALUES(severity)
            """
            for d in detail_list:
                cursor.execute(detail_sql, (
                    analysis_id, user_id, career_id, d['skill_id'], d['status'], d['user_level'],
                    d['required_level'], d['importance'], d['proficiency_gap'], d['priority_score'], d['severity']
                ))

            conn.commit()
            return True
        except Error as err:
            logger.error(f"Error saving skill gap analysis for user {user_id}: {err}")
            if conn:
                conn.rollback()
            return False
        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()

    @classmethod
    def get_user_skill_gap_history(cls, user_id):
        """Retrieves candidate skill gap analysis historical records."""
        query = """
            SELECT sga.*, c.career_name, c.category, c.short_description
            FROM skill_gap_analysis sga
            JOIN careers c ON sga.career_id = c.id
            WHERE sga.user_id = %s
            ORDER BY sga.analyzed_at DESC
        """
        res = cls.execute_query(query, (user_id,), fetchall=True)
        return res if res is not None else []

    # ------------------------------------------------------------
    # ROADMAP & RESOURCE DATABASE METHODS
    # ------------------------------------------------------------

    @classmethod
    def save_roadmap(cls, user_id, career_id, title, nodes_list):
        """Saves roadmap summary and milestone nodes into MySQL database.
        Preserves existing node progress statuses by skill_id so that
        completed activities are not reset when the roadmap is regenerated.
        """
        conn = cls.get_connection()
        if not conn:
            return False

        cursor = None
        try:
            conn.autocommit = False
            cursor = conn.cursor(dictionary=True)

            est_weeks = max(2, int(sum(n.get('estimated_hours', 10) for n in nodes_list) / 10))

            # Upsert the roadmap header row (do NOT reset completion stats here;
            # they will be recalculated after node statuses are resolved below).
            rm_sql = """
                INSERT INTO roadmaps (user_id, career_id, title, total_skills, completed_skills,
                                     completion_percentage, estimated_duration_weeks)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                ON DUPLICATE KEY UPDATE
                    title = VALUES(title),
                    total_skills = VALUES(total_skills),
                    estimated_duration_weeks = VALUES(estimated_duration_weeks)
            """
            cursor.execute(rm_sql, (user_id, career_id, title, len(nodes_list), 0, 0.0, est_weeks))

            cursor.execute("SELECT id FROM roadmaps WHERE user_id = %s AND career_id = %s", (user_id, career_id))
            rm_row = cursor.fetchone()
            roadmap_id = rm_row['id'] if rm_row else cursor.lastrowid

            # ----------------------------------------------------------------
            # Load the previously saved status for every skill in this roadmap
            # so that user progress is carried forward even when step ordering
            # changes between regenerations.
            # ----------------------------------------------------------------
            cursor.execute(
                "SELECT skill_id, status FROM roadmap_nodes WHERE roadmap_id = %s",
                (roadmap_id,)
            )
            existing_status_map = {
                row['skill_id']: row['status'] for row in cursor.fetchall()
            }

            # Collect skill_ids that will be present in the new roadmap so we
            # can delete orphaned nodes (skills no longer needed).
            new_skill_ids = [n['skill_id'] for n in nodes_list]

            # Delete nodes for skills that are no longer part of the roadmap.
            if existing_status_map:
                obsolete_ids = [
                    sid for sid in existing_status_map if sid not in new_skill_ids
                ]
                if obsolete_ids:
                    fmt = ','.join(['%s'] * len(obsolete_ids))
                    cursor.execute(
                        f"DELETE FROM roadmap_nodes WHERE roadmap_id = %s AND skill_id IN ({fmt})",
                        [roadmap_id] + obsolete_ids
                    )

            # Upsert each node, restoring the previously saved status.
            # The unique key is (roadmap_id, step_number), but we also want
            # skill-level deduplication, so we DELETE the old row for the same
            # skill_id before inserting with the new step_number.
            node_upsert_sql = """
                INSERT INTO roadmap_nodes (roadmap_id, skill_id, step_number, phase_name, target_level,
                                          estimated_hours, status, prerequisite_skill_ids)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                ON DUPLICATE KEY UPDATE
                    skill_id = VALUES(skill_id),
                    phase_name = VALUES(phase_name),
                    target_level = VALUES(target_level),
                    estimated_hours = VALUES(estimated_hours),
                    status = VALUES(status),
                    prerequisite_skill_ids = VALUES(prerequisite_skill_ids)
            """
            for step_idx, node in enumerate(nodes_list, 1):
                skill_id = node['skill_id']
                # Restore saved status if it exists; otherwise use the value
                # from the skill-gap analysis (e.g. 'In Progress' for partials).
                resolved_status = existing_status_map.get(
                    skill_id, node.get('status', 'Not Started')
                )
                cursor.execute(node_upsert_sql, (
                    roadmap_id, skill_id, step_idx, node['phase_name'], node['target_level'],
                    node['estimated_hours'], resolved_status, node.get('prerequisites_str', '')
                ))

            # Recalculate and persist accurate completion stats.
            cursor.execute(
                "SELECT COUNT(*) as total FROM roadmap_nodes WHERE roadmap_id = %s", (roadmap_id,)
            )
            total_cnt = cursor.fetchone()['total']
            cursor.execute(
                "SELECT COUNT(*) as completed FROM roadmap_nodes WHERE roadmap_id = %s AND status = 'Completed'",
                (roadmap_id,)
            )
            comp_cnt = cursor.fetchone()['completed']
            comp_pct = round((comp_cnt / total_cnt * 100.0) if total_cnt > 0 else 0.0, 2)

            cursor.execute(
                "UPDATE roadmaps SET completed_skills = %s, total_skills = %s, completion_percentage = %s WHERE id = %s",
                (comp_cnt, total_cnt, comp_pct, roadmap_id)
            )

            conn.commit()
            return True
        except Error as err:
            logger.error(f"Error saving roadmap for user {user_id}: {err}")
            if conn:
                conn.rollback()
            return False
        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()

    @classmethod
    def get_user_roadmap(cls, user_id, career_id):
        """Retrieves candidate roadmap and milestone nodes from database enriched with learning metadata."""
        from ml.roadmap_knowledge_base import RoadmapKnowledgeBase
        from ml.skill_gap import SkillGapAnalyzer
        from ml.skill_normalizer import SkillNormalizer

        rm_query = """
            SELECT r.*, c.career_name, c.category as career_category
            FROM roadmaps r
            JOIN careers c ON r.career_id = c.id
            WHERE r.user_id = %s AND r.career_id = %s
        """
        roadmap = cls.execute_query(rm_query, (user_id, career_id), fetchone=True)
        if not roadmap:
            return None

        # Load career skills to identify Required vs Preferred
        cs_query = "SELECT skill_id, is_required, importance FROM career_skills WHERE career_id = %s"
        cs_rows = cls.execute_query(cs_query, (career_id,), fetchall=True)
        cs_map = {row['skill_id']: row for row in (cs_rows or [])}

        # Load candidate's current skills
        candidate_map = SkillGapAnalyzer().get_candidate_skill_levels(user_id)
        kb = RoadmapKnowledgeBase()

        nodes_query = """
            SELECT rmn.*, s.name as skill_name, s.category as skill_category, s.description as db_description
            FROM roadmap_nodes rmn
            JOIN skills s ON rmn.skill_id = s.id
            WHERE rmn.roadmap_id = %s
            ORDER BY rmn.step_number ASC
        """
        nodes = cls.execute_query(nodes_query, (roadmap['id'],), fetchall=True)
        if nodes:
            for n in nodes:
                skill_id = n['skill_id']
                s_name = n['skill_name']
                cs_info = cs_map.get(skill_id, {})
                is_req = bool(cs_info.get('is_required', 1))

                meta = kb.get_skill_metadata(s_name)
                prereqs = meta.get('prerequisites', [])
                sat_prereqs = [p for p in prereqs if candidate_map.get(SkillNormalizer.normalize_skill(p).lower(), 0) >= 1]
                unsat_prereqs = [p for p in prereqs if p not in sat_prereqs]

                priority = 'HIGH' if is_req else 'MEDIUM'
                reason = f"Required core skill for {roadmap['career_name']}" if is_req else f"Preferred/recommended skill for {roadmap['career_name']}"

                n['is_required'] = is_req
                n['priority'] = priority
                n['priority_badge'] = priority
                n['reason'] = reason
                n['importance'] = cs_info.get('importance', 3)
                n['estimated_effort'] = meta.get('estimated_effort', f"{n['estimated_hours']} hours")
                n['description'] = meta.get('description') or n.get('db_description', '')
                n['topics'] = meta.get('topics', [])
                n['practice'] = meta.get('practice', '')
                n['has_guidance'] = meta.get('has_guidance', True)
                n['prerequisites'] = prereqs
                n['prerequisites_satisfied'] = sat_prereqs
                n['prerequisites_pending'] = unsat_prereqs
                n['prerequisites_str'] = ", ".join(prereqs) if prereqs else ""
                n['resources'] = cls.get_learning_resources_by_skill(skill_id)

            roadmap['nodes'] = nodes
        else:
            roadmap['nodes'] = []

        phases_dict = {}
        for n in roadmap['nodes']:
            pname = n.get('phase_name', 'STAGE 1 — FOUNDATIONS & PREREQUISITES')
            if pname not in phases_dict:
                phases_dict[pname] = []
            phases_dict[pname].append(n)

        roadmap['phases'] = [{'stage_name': pname, 'phase_name': pname, 'nodes': pnodes} for pname, pnodes in phases_dict.items()]
        roadmap['stages'] = roadmap['phases']
        return roadmap

    @classmethod
    def get_learning_resources_by_skill(cls, skill_id):
        """Retrieves learning resources for a specific skill_id."""
        query = "SELECT * FROM learning_resources WHERE skill_id = %s"
        res = cls.execute_query(query, (skill_id,), fetchall=True)
        return res if res is not None else []

    @classmethod
    def update_roadmap_node_status(cls, user_id, node_id, new_status):
        """Updates status of milestone node and recalculates roadmap completion %."""
        conn = cls.get_connection()
        if not conn:
            return None

        cursor = None
        try:
            conn.autocommit = False
            cursor = conn.cursor(dictionary=True)

            check_sql = """
                SELECT rmn.id, rmn.roadmap_id, r.user_id, r.career_id
                FROM roadmap_nodes rmn
                JOIN roadmaps r ON rmn.roadmap_id = r.id
                WHERE rmn.id = %s AND r.user_id = %s
            """
            cursor.execute(check_sql, (node_id, user_id))
            n_row = cursor.fetchone()
            if not n_row:
                return None

            roadmap_id = n_row['roadmap_id']

            cursor.execute("UPDATE roadmap_nodes SET status = %s WHERE id = %s", (new_status, node_id))

            cursor.execute("SELECT COUNT(*) as total FROM roadmap_nodes WHERE roadmap_id = %s", (roadmap_id,))
            total_cnt = cursor.fetchone()['total']

            cursor.execute("SELECT COUNT(*) as completed FROM roadmap_nodes WHERE roadmap_id = %s AND status = 'Completed'", (roadmap_id,))
            comp_cnt = cursor.fetchone()['completed']

            comp_pct = round((comp_cnt / total_cnt * 100.0) if total_cnt > 0 else 0.0, 2)

            cursor.execute("""
                UPDATE roadmaps
                SET completed_skills = %s, total_skills = %s, completion_percentage = %s
                WHERE id = %s
            """, (comp_cnt, total_cnt, comp_pct, roadmap_id))

            conn.commit()
            return {
                'roadmap_id': roadmap_id,
                'completed_skills': comp_cnt,
                'total_skills': total_cnt,
                'completion_percentage': comp_pct
            }
        except Error as err:
            logger.error(f"Error updating node status: {err}")
            if conn:
                conn.rollback()
            return None
        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()

    @classmethod
    def get_user_roadmaps_history(cls, user_id):
        """Retrieves history of all candidate learning roadmaps."""
        query = """
            SELECT r.*, c.career_name, c.category, c.short_description
            FROM roadmaps r
            JOIN careers c ON r.career_id = c.id
            WHERE r.user_id = %s
            ORDER BY r.updated_at DESC
        """
        res = cls.execute_query(query, (user_id,), fetchall=True)
        return res if res is not None else []

    # ------------------------------------------------------------
    # ACTIVITY LOGS & NOTIFICATIONS DATABASE METHODS (PHASE 9)
    # ------------------------------------------------------------

    @classmethod
    def log_activity(cls, user_id, activity_type, title, description=None):
        """Logs a system activity event."""
        query = """
            INSERT INTO activity_logs (user_id, activity_type, title, description)
            VALUES (%s, %s, %s, %s)
        """
        return cls.execute_query(query, (user_id, activity_type, title, description), commit=True)

    @classmethod
    def get_recent_activities(cls, user_id, limit=5):
        """Retrieves recent activity logs for a user."""
        query = """
            SELECT * FROM activity_logs
            WHERE user_id = %s
            ORDER BY created_at DESC
            LIMIT %s
        """
        res = cls.execute_query(query, (user_id, limit), fetchall=True)
        return res if res is not None else []

    @classmethod
    def create_notification(cls, user_id, title, message, notification_type='INFO'):
        """Creates a user notification entry."""
        query = """
            INSERT INTO notifications (user_id, title, message, notification_type, is_read)
            VALUES (%s, %s, %s, %s, 0)
        """
        return cls.execute_query(query, (user_id, title, message, notification_type), commit=True)

    @classmethod
    def get_user_notifications(cls, user_id, unread_only=False, limit=10):
        """Retrieves notifications for a user."""
        where_sql = "WHERE user_id = %s" + (" AND is_read = 0" if unread_only else "")
        query = f"""
            SELECT * FROM notifications
            {where_sql}
            ORDER BY created_at DESC
            LIMIT %s
        """
        res = cls.execute_query(query, (user_id, limit), fetchall=True)
        return res if res is not None else []

    @classmethod
    def mark_notification_read(cls, user_id, notif_id):
        """Marks single notification as read."""
        query = "UPDATE notifications SET is_read = 1 WHERE id = %s AND user_id = %s"
        return cls.execute_query(query, (notif_id, user_id), commit=True)

    @classmethod
    def mark_all_notifications_read(cls, user_id):
        """Marks all notifications as read for a user."""
        query = "UPDATE notifications SET is_read = 1 WHERE user_id = %s"
        return cls.execute_query(query, (user_id,), commit=True)

    # ------------------------------------------------------------
    # ADMIN ANALYTICS METHODS (PHASE 9)
    # ------------------------------------------------------------

    @classmethod
    def get_admin_dashboard_stats(cls):
        """Fetches real database statistics for administrator portal."""
        users_count = cls.execute_query("SELECT COUNT(*) as cnt FROM users", fetchone=True)
        active_users = cls.execute_query("SELECT COUNT(*) as cnt FROM users WHERE is_active = 1", fetchone=True)
        inactive_users = cls.execute_query("SELECT COUNT(*) as cnt FROM users WHERE is_active = 0", fetchone=True)
        careers_count = cls.execute_query("SELECT COUNT(*) as cnt FROM careers WHERE is_active = 1", fetchone=True)
        inactive_careers = cls.execute_query("SELECT COUNT(*) as cnt FROM careers WHERE is_active = 0", fetchone=True)
        skills_count = cls.execute_query("SELECT COUNT(*) as cnt FROM skills", fetchone=True)
        reqs_count = cls.execute_query("SELECT COUNT(*) as cnt FROM career_skills", fetchone=True)
        resumes_count = cls.execute_query("SELECT COUNT(*) as cnt FROM resumes", fetchone=True)
        recs_count = cls.execute_query("SELECT COUNT(*) as cnt FROM recommendations", fetchone=True)
        gaps_count = cls.execute_query("SELECT COUNT(*) as cnt FROM skill_gap_analysis", fetchone=True)
        roadmaps_count = cls.execute_query("SELECT COUNT(*) as cnt FROM roadmaps", fetchone=True)

        return {
            'total_users': users_count['cnt'] if users_count else 0,
            'active_users': active_users['cnt'] if active_users else 0,
            'inactive_users': inactive_users['cnt'] if inactive_users else 0,
            'total_careers': careers_count['cnt'] if careers_count else 0,
            'inactive_careers': inactive_careers['cnt'] if inactive_careers else 0,
            'total_skills': skills_count['cnt'] if skills_count else 0,
            'total_requirements': reqs_count['cnt'] if reqs_count else 0,
            'total_resumes': resumes_count['cnt'] if resumes_count else 0,
            'total_recommendations': recs_count['cnt'] if recs_count else 0,
            'total_gap_analyses': gaps_count['cnt'] if gaps_count else 0,
            'total_roadmaps': roadmaps_count['cnt'] if roadmaps_count else 0
        }

    @classmethod
    def get_most_recommended_careers(cls, limit=5):
        """Aggregates recommendation record counts by career role."""
        query = """
            SELECT c.career_name, COUNT(r.id) as recommendation_count, AVG(r.match_score) as avg_match_score
            FROM recommendations r
            JOIN careers c ON r.career_id = c.id
            GROUP BY c.id
            ORDER BY recommendation_count DESC, avg_match_score DESC
            LIMIT %s
        """
        res = cls.execute_query(query, (limit,), fetchall=True)
        return res if res is not None else []

    @classmethod
    def get_popular_user_skills(cls, limit=10):
        """Aggregates candidate registered skill counts."""
        query = """
            SELECT s.name as skill_name, s.category, COUNT(us.id) as user_count
            FROM user_skills us
            JOIN skills s ON us.skill_id = s.id
            GROUP BY s.id
            ORDER BY user_count DESC
            LIMIT %s
        """
        res = cls.execute_query(query, (limit,), fetchall=True)
        return res if res is not None else []

    @classmethod
    def get_common_skill_gaps(cls, limit=10):
        """Aggregates most frequent missing skills across all skill gap analyses."""
        query = """
            SELECT s.name as skill_name, s.category, COUNT(sg.id) as missing_count
            FROM skill_gaps sg
            JOIN skills s ON sg.skill_id = s.id
            WHERE sg.status = 'Missing'
            GROUP BY s.id
            ORDER BY missing_count DESC
            LIMIT %s
        """
        res = cls.execute_query(query, (limit,), fetchall=True)
        return res if res is not None else []

    # ------------------------------------------------------------
    # COMPREHENSIVE ADMIN MANAGEMENT SYSTEM METHODS (MP18)
    # ------------------------------------------------------------

    @classmethod
    def get_all_users_paginated(cls, search=None, role=None, status=None, has_resume=None, profile_complete=None, page=1, per_page=10):
        """Fetches paginated list of users with multi-field search and robust filter conditions."""
        where_clauses = []
        params = []

        if search:
            pattern = f"%{search.lower().strip()}%"
            where_clauses.append("(LOWER(u.username) LIKE %s OR LOWER(u.email) LIKE %s OR LOWER(COALESCE(p.full_name, '')) LIKE %s OR LOWER(COALESCE(p.location, '')) LIKE %s)")
            params.extend([pattern, pattern, pattern, pattern])

        if role and role in ('student', 'admin'):
            where_clauses.append("u.role = %s")
            params.append(role)

        if status:
            if status == 'active':
                where_clauses.append("u.is_active = 1")
            elif status == 'inactive':
                where_clauses.append("u.is_active = 0")

        if has_resume:
            if has_resume == 'with':
                where_clauses.append("COALESCE(r_cnt.res_count, 0) > 0")
            elif has_resume == 'without':
                where_clauses.append("COALESCE(r_cnt.res_count, 0) = 0")

        if profile_complete:
            if profile_complete == 'complete':
                where_clauses.append("(p.full_name IS NOT NULL AND p.full_name != '' AND p.degree IS NOT NULL AND p.degree != '')")
            elif profile_complete == 'incomplete':
                where_clauses.append("(p.full_name IS NULL OR p.full_name = '' OR p.degree IS NULL OR p.degree = '')")

        where_sql = ("WHERE " + " AND ".join(where_clauses)) if where_clauses else ""

        count_query = f"""
            SELECT COUNT(u.id) as cnt
            FROM users u
            LEFT JOIN profiles p ON u.id = p.user_id
            LEFT JOIN (SELECT user_id, COUNT(*) AS res_count FROM resumes GROUP BY user_id) r_cnt ON u.id = r_cnt.user_id
            {where_sql}
        """
        cnt_row = cls.execute_query(count_query, tuple(params), fetchone=True)
        total_items = cnt_row['cnt'] if cnt_row else 0
        total_pages = max(1, (total_items + per_page - 1) // per_page)
        page = max(1, min(page, total_pages)) if total_items > 0 else 1
        offset = (page - 1) * per_page

        query = f"""
            SELECT u.id, u.username, u.email, u.role, u.is_active, u.created_at,
                   p.full_name, p.phone, p.location, p.degree, p.experience_years,
                   COALESCE(r_cnt.res_count, 0) AS resume_count,
                   COALESCE(s_cnt.skill_count, 0) AS skill_count
            FROM users u
            LEFT JOIN profiles p ON u.id = p.user_id
            LEFT JOIN (SELECT user_id, COUNT(*) AS res_count FROM resumes GROUP BY user_id) r_cnt ON u.id = r_cnt.user_id
            LEFT JOIN (SELECT user_id, COUNT(*) AS skill_count FROM user_skills GROUP BY user_id) s_cnt ON u.id = s_cnt.user_id
            {where_sql}
            ORDER BY u.created_at DESC
            LIMIT %s OFFSET %s
        """
        data_params = list(params) + [per_page, offset]
        items = cls.execute_query(query, tuple(data_params), fetchall=True) or []

        return {
            'items': items,
            'total_items': total_items,
            'total_pages': total_pages,
            'page': page,
            'per_page': per_page
        }

    @classmethod
    def get_user_full_details(cls, user_id):
        """Retrieves comprehensive user profile, resumes, skills, career matches, skill gaps, roadmaps, and audit logs."""
        user = cls.get_user_by_id(user_id)
        if not user:
            return None

        profile = cls.get_user_profile(user_id)
        education = cls.execute_query("SELECT * FROM education WHERE user_id = %s ORDER BY end_year DESC", (user_id,), fetchall=True) or []
        experience = cls.execute_query("SELECT * FROM experience WHERE user_id = %s ORDER BY start_date DESC", (user_id,), fetchall=True) or []
        projects = cls.execute_query("SELECT * FROM projects WHERE user_id = %s", (user_id,), fetchall=True) or []
        certifications = cls.execute_query("SELECT * FROM certifications WHERE user_id = %s", (user_id,), fetchall=True) or []
        resumes = cls.execute_query("SELECT id, original_filename, stored_filename, file_type, file_size, processing_status, uploaded_at FROM resumes WHERE user_id = %s ORDER BY uploaded_at DESC", (user_id,), fetchall=True) or []
        skills = cls.execute_query("""
            SELECT us.*, s.name as skill_name, s.category as skill_category
            FROM user_skills us
            JOIN skills s ON us.skill_id = s.id
            WHERE us.user_id = %s
            ORDER BY s.name ASC
        """, (user_id,), fetchall=True) or []
        recommendations = cls.execute_query("""
            SELECT r.*, c.career_name, c.category as career_category
            FROM recommendations r
            JOIN careers c ON r.career_id = c.id
            WHERE r.user_id = %s
            ORDER BY r.match_score DESC
        """, (user_id,), fetchall=True) or []
        skill_gaps = cls.execute_query("""
            SELECT sga.*, c.career_name
            FROM skill_gap_analysis sga
            JOIN careers c ON sga.career_id = c.id
            WHERE sga.user_id = %s
            ORDER BY sga.analyzed_at DESC
        """, (user_id,), fetchall=True) or []
        roadmaps = cls.execute_query("""
            SELECT rm.*, c.career_name
            FROM roadmaps rm
            JOIN careers c ON rm.career_id = c.id
            WHERE rm.user_id = %s
            ORDER BY rm.created_at DESC
        """, (user_id,), fetchall=True) or []
        activities = cls.execute_query("SELECT * FROM activity_logs WHERE user_id = %s ORDER BY created_at DESC LIMIT 25", (user_id,), fetchall=True) or []

        return {
            'user': user,
            'profile': profile or {},
            'education': education,
            'experience': experience,
            'projects': projects,
            'certifications': certifications,
            'resumes': resumes,
            'skills': skills,
            'recommendations': recommendations,
            'skill_gaps': skill_gaps,
            'roadmaps': roadmaps,
            'activities': activities
        }

    @classmethod
    def toggle_user_status(cls, user_id):
        """Toggles active/inactive status for a user account."""
        user = cls.get_user_by_id(user_id)
        if not user:
            return False, "User not found"
        new_status = 0 if user.get('is_active', 1) else 1
        query = "UPDATE users SET is_active = %s WHERE id = %s"
        cls.execute_query(query, (new_status, user_id), commit=True)
        return True, new_status

    @classmethod
    def delete_user_safely(cls, user_id):
        """
        Safely deletes a user and associated dependent data within a single transaction.
        Preserves foreign-key integrity.
        """
        conn = cls.get_connection()
        if not conn:
            return False, "Database connection error"

        cursor = None
        try:
            conn.autocommit = False
            cursor = conn.cursor()

            # Clean up roadmaps and roadmap nodes
            cursor.execute("SELECT id FROM roadmaps WHERE user_id = %s", (user_id,))
            rm_rows = cursor.fetchall()
            for r in rm_rows:
                cursor.execute("DELETE FROM roadmap_nodes WHERE roadmap_id = %s", (r[0],))
            cursor.execute("DELETE FROM roadmaps WHERE user_id = %s", (user_id,))

            # Clean up skill gap analyses and gaps
            cursor.execute("SELECT id FROM skill_gap_analysis WHERE user_id = %s", (user_id,))
            sga_rows = cursor.fetchall()
            for s in sga_rows:
                cursor.execute("DELETE FROM skill_gaps WHERE analysis_id = %s", (s[0],))
            cursor.execute("DELETE FROM skill_gap_analysis WHERE user_id = %s", (user_id,))

            # Clean up recommendations
            cursor.execute("DELETE FROM recommendations WHERE user_id = %s", (user_id,))

            # Clean up user skills
            cursor.execute("DELETE FROM user_skills WHERE user_id = %s", (user_id,))

            # Clean up resumes
            cursor.execute("DELETE FROM resumes WHERE user_id = %s", (user_id,))

            # Clean up career interests
            cursor.execute("DELETE FROM career_interests WHERE user_id = %s", (user_id,))

            # Clean up profile sub-tables
            cursor.execute("DELETE FROM education WHERE user_id = %s", (user_id,))
            cursor.execute("DELETE FROM experience WHERE user_id = %s", (user_id,))
            cursor.execute("DELETE FROM projects WHERE user_id = %s", (user_id,))
            cursor.execute("DELETE FROM certifications WHERE user_id = %s", (user_id,))
            cursor.execute("DELETE FROM profiles WHERE user_id = %s", (user_id,))
            cursor.execute("DELETE FROM notifications WHERE user_id = %s", (user_id,))
            cursor.execute("DELETE FROM activity_logs WHERE user_id = %s", (user_id,))

            # Finally, delete user
            cursor.execute("DELETE FROM users WHERE id = %s", (user_id,))

            conn.commit()
            return True, "User and all associated records deleted safely"
        except Error as err:
            logger.error(f"Error safely deleting user {user_id}: {err}")
            if conn:
                conn.rollback()
            return False, str(err)
        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()

    @classmethod
    def get_all_resumes_paginated(cls, search=None, status=None, page=1, per_page=10):
        """Fetches paginated list of candidate resumes with user information."""
        where_clauses = []
        params = []

        if search:
            pattern = f"%{search.lower().strip()}%"
            where_clauses.append("(LOWER(r.original_filename) LIKE %s OR LOWER(u.username) LIKE %s OR LOWER(u.email) LIKE %s OR LOWER(COALESCE(p.full_name, '')) LIKE %s)")
            params.extend([pattern, pattern, pattern, pattern])

        if status:
            where_clauses.append("r.processing_status = %s")
            params.append(status)

        where_sql = ("WHERE " + " AND ".join(where_clauses)) if where_clauses else ""

        cnt_query = f"""
            SELECT COUNT(r.id) as cnt
            FROM resumes r
            JOIN users u ON r.user_id = u.id
            LEFT JOIN profiles p ON u.id = p.user_id
            {where_sql}
        """
        cnt_row = cls.execute_query(cnt_query, tuple(params), fetchone=True)
        total_items = cnt_row['cnt'] if cnt_row else 0
        total_pages = max(1, (total_items + per_page - 1) // per_page)
        page = max(1, min(page, total_pages)) if total_items > 0 else 1
        offset = (page - 1) * per_page

        query = f"""
            SELECT r.id, r.user_id, r.original_filename, r.file_type, r.file_size,
                   r.processing_status, r.uploaded_at,
                   u.username, u.email, p.full_name,
                   COALESCE(s_cnt.skill_count, 0) as skill_count
            FROM resumes r
            JOIN users u ON r.user_id = u.id
            LEFT JOIN profiles p ON u.id = p.user_id
            LEFT JOIN (SELECT user_id, COUNT(*) as skill_count FROM user_skills WHERE source = 'Resume' GROUP BY user_id) s_cnt ON r.user_id = s_cnt.user_id
            {where_sql}
            ORDER BY r.uploaded_at DESC
            LIMIT %s OFFSET %s
        """
        items = cls.execute_query(query, tuple(list(params) + [per_page, offset]), fetchall=True) or []
        return {
            'items': items,
            'total_items': total_items,
            'total_pages': total_pages,
            'page': page,
            'per_page': per_page
        }

    @classmethod
    def get_all_skills_paginated(cls, search=None, category=None, is_active=None, page=1, per_page=15):
        """Fetches paginated canonical skills with category and alias statistics."""
        where_clauses = []
        params = []

        if search:
            pattern = f"%{search.lower().strip()}%"
            where_clauses.append("(LOWER(s.name) LIKE %s OR LOWER(s.category) LIKE %s OR LOWER(COALESCE(s.description, '')) LIKE %s)")
            params.extend([pattern, pattern, pattern])

        if category:
            where_clauses.append("s.category = %s")
            params.append(category)

        if is_active is not None and is_active != '':
            where_clauses.append("s.is_active = %s")
            params.append(int(is_active))

        where_sql = ("WHERE " + " AND ".join(where_clauses)) if where_clauses else ""

        cnt_query = f"SELECT COUNT(*) as cnt FROM skills s {where_sql}"
        cnt_row = cls.execute_query(cnt_query, tuple(params), fetchone=True)
        total_items = cnt_row['cnt'] if cnt_row else 0
        total_pages = max(1, (total_items + per_page - 1) // per_page)
        page = max(1, min(page, total_pages)) if total_items > 0 else 1
        offset = (page - 1) * per_page

        query = f"""
            SELECT s.*,
                   (SELECT COUNT(*) FROM user_skills us WHERE us.skill_id = s.id) as user_usage_count,
                   (SELECT COUNT(*) FROM career_skills cs WHERE cs.skill_id = s.id) as career_usage_count,
                   (SELECT COUNT(*) FROM skill_aliases sa WHERE sa.skill_id = s.id) as alias_count
            FROM skills s
            {where_sql}
            ORDER BY s.name ASC
            LIMIT %s OFFSET %s
        """
        items = cls.execute_query(query, tuple(list(params) + [per_page, offset]), fetchall=True) or []
        return {
            'items': items,
            'total_items': total_items,
            'total_pages': total_pages,
            'page': page,
            'per_page': per_page
        }

    @classmethod
    def add_canonical_skill(cls, name, category='Technical', description=None, aliases=None):
        """Adds a canonical skill with duplicate validation and optional alias registration."""
        cleaned_name = name.strip()
        if not cleaned_name:
            return False, "Skill name cannot be empty"

        existing = cls.execute_query("SELECT id FROM skills WHERE LOWER(name) = LOWER(%s)", (cleaned_name,), fetchone=True)
        if existing:
            return False, f"A canonical skill named '{cleaned_name}' already exists."

        query = "INSERT INTO skills (name, category, description, is_active) VALUES (%s, %s, %s, 1)"
        skill_id = cls.execute_query(query, (cleaned_name, category.strip(), description), commit=True)
        if not skill_id:
            return False, "Failed to insert skill record"

        if aliases:
            alias_list = [a.strip() for a in aliases if a.strip()]
            for alias in alias_list:
                cls.execute_query(
                    "INSERT IGNORE INTO skill_aliases (skill_id, alias_name) VALUES (%s, %s)",
                    (skill_id, alias),
                    commit=True
                )
        return True, skill_id

    @classmethod
    def update_canonical_skill(cls, skill_id, name, category, description, is_active=1):
        """Updates a canonical skill and validates name collision."""
        cleaned_name = name.strip()
        existing = cls.execute_query(
            "SELECT id FROM skills WHERE LOWER(name) = LOWER(%s) AND id != %s",
            (cleaned_name, skill_id),
            fetchone=True
        )
        if existing:
            return False, f"Another skill named '{cleaned_name}' already exists."

        query = """
            UPDATE skills
            SET name = %s, category = %s, description = %s, is_active = %s
            WHERE id = %s
        """
        cls.execute_query(query, (cleaned_name, category.strip(), description, is_active, skill_id), commit=True)
        return True, "Skill updated successfully"

    @classmethod
    def toggle_skill_status(cls, skill_id):
        """Toggles active/inactive status for a canonical skill."""
        skill = cls.execute_query("SELECT is_active FROM skills WHERE id = %s", (skill_id,), fetchone=True)
        if not skill:
            return False, "Skill not found"
        new_status = 0 if skill.get('is_active', 1) else 1
        cls.execute_query("UPDATE skills SET is_active = %s WHERE id = %s", (new_status, skill_id), commit=True)
        return True, new_status

    @classmethod
    def get_skill_aliases(cls, skill_id):
        """Retrieves all aliases registered for a canonical skill."""
        return cls.execute_query("SELECT * FROM skill_aliases WHERE skill_id = %s ORDER BY alias_name ASC", (skill_id,), fetchall=True) or []

    @classmethod
    def add_skill_alias(cls, skill_id, alias_name):
        """Registers a new alias for a canonical skill."""
        cleaned = alias_name.strip()
        if not cleaned:
            return False, "Alias name cannot be empty"
        cls.execute_query("INSERT IGNORE INTO skill_aliases (skill_id, alias_name) VALUES (%s, %s)", (skill_id, cleaned), commit=True)
        return True, "Alias registered"

    @classmethod
    def remove_skill_alias(cls, alias_id):
        """Removes a skill alias."""
        cls.execute_query("DELETE FROM skill_aliases WHERE id = %s", (alias_id,), commit=True)
        return True, "Alias removed"

    @classmethod
    def get_all_matches_paginated(cls, search=None, page=1, per_page=15):
        """Fetches paginated list of system-generated recommendations/matches for admin inspection."""
        where_clauses = []
        params = []

        if search:
            pattern = f"%{search.lower().strip()}%"
            where_clauses.append("(LOWER(c.career_name) LIKE %s OR LOWER(u.username) LIKE %s OR LOWER(u.email) LIKE %s OR LOWER(COALESCE(p.full_name, '')) LIKE %s)")
            params.extend([pattern, pattern, pattern, pattern])

        where_sql = ("WHERE " + " AND ".join(where_clauses)) if where_clauses else ""

        cnt_query = f"""
            SELECT COUNT(r.id) as cnt
            FROM recommendations r
            JOIN users u ON r.user_id = u.id
            JOIN careers c ON r.career_id = c.id
            LEFT JOIN profiles p ON u.id = p.user_id
            {where_sql}
        """
        cnt_row = cls.execute_query(cnt_query, tuple(params), fetchone=True)
        total_items = cnt_row['cnt'] if cnt_row else 0
        total_pages = max(1, (total_items + per_page - 1) // per_page)
        page = max(1, min(page, total_pages)) if total_items > 0 else 1
        offset = (page - 1) * per_page

        query = f"""
            SELECT r.*, u.username, u.email, p.full_name, c.career_name
            FROM recommendations r
            JOIN users u ON r.user_id = u.id
            JOIN careers c ON r.career_id = c.id
            LEFT JOIN profiles p ON u.id = p.user_id
            {where_sql}
            ORDER BY r.created_at DESC
            LIMIT %s OFFSET %s
        """
        items = cls.execute_query(query, tuple(list(params) + [per_page, offset]), fetchall=True) or []
        return {
            'items': items,
            'total_items': total_items,
            'total_pages': total_pages,
            'page': page,
            'per_page': per_page
        }

    @classmethod
    def get_all_skill_gaps_paginated(cls, search=None, page=1, per_page=15):
        """Fetches paginated list of skill-gap analyses for admin inspection."""
        where_clauses = []
        params = []

        if search:
            pattern = f"%{search.lower().strip()}%"
            where_clauses.append("(LOWER(c.career_name) LIKE %s OR LOWER(u.username) LIKE %s OR LOWER(u.email) LIKE %s OR LOWER(COALESCE(p.full_name, '')) LIKE %s)")
            params.extend([pattern, pattern, pattern, pattern])

        where_sql = ("WHERE " + " AND ".join(where_clauses)) if where_clauses else ""

        cnt_query = f"""
            SELECT COUNT(sga.id) as cnt
            FROM skill_gap_analysis sga
            JOIN users u ON sga.user_id = u.id
            JOIN careers c ON sga.career_id = c.id
            LEFT JOIN profiles p ON u.id = p.user_id
            {where_sql}
        """
        cnt_row = cls.execute_query(cnt_query, tuple(params), fetchone=True)
        total_items = cnt_row['cnt'] if cnt_row else 0
        total_pages = max(1, (total_items + per_page - 1) // per_page)
        page = max(1, min(page, total_pages)) if total_items > 0 else 1
        offset = (page - 1) * per_page

        query = f"""
            SELECT sga.*, u.username, u.email, p.full_name, c.career_name
            FROM skill_gap_analysis sga
            JOIN users u ON sga.user_id = u.id
            JOIN careers c ON sga.career_id = c.id
            LEFT JOIN profiles p ON u.id = p.user_id
            {where_sql}
            ORDER BY sga.analyzed_at DESC
            LIMIT %s OFFSET %s
        """
        items = cls.execute_query(query, tuple(list(params) + [per_page, offset]), fetchall=True) or []
        return {
            'items': items,
            'total_items': total_items,
            'total_pages': total_pages,
            'page': page,
            'per_page': per_page
        }

    @classmethod
    def get_all_roadmaps_paginated(cls, search=None, page=1, per_page=15):
        """Fetches paginated list of generated user roadmaps for admin monitoring."""
        where_clauses = []
        params = []

        if search:
            pattern = f"%{search.lower().strip()}%"
            where_clauses.append("(LOWER(c.career_name) LIKE %s OR LOWER(u.username) LIKE %s OR LOWER(u.email) LIKE %s OR LOWER(COALESCE(p.full_name, '')) LIKE %s)")
            params.extend([pattern, pattern, pattern, pattern])

        where_sql = ("WHERE " + " AND ".join(where_clauses)) if where_clauses else ""

        cnt_query = f"""
            SELECT COUNT(rm.id) as cnt
            FROM roadmaps rm
            JOIN users u ON rm.user_id = u.id
            JOIN careers c ON rm.career_id = c.id
            LEFT JOIN profiles p ON u.id = p.user_id
            {where_sql}
        """
        cnt_row = cls.execute_query(cnt_query, tuple(params), fetchone=True)
        total_items = cnt_row['cnt'] if cnt_row else 0
        total_pages = max(1, (total_items + per_page - 1) // per_page)
        page = max(1, min(page, total_pages)) if total_items > 0 else 1
        offset = (page - 1) * per_page

        query = f"""
            SELECT rm.*, u.username, u.email, p.full_name, c.career_name
            FROM roadmaps rm
            JOIN users u ON rm.user_id = u.id
            JOIN careers c ON rm.career_id = c.id
            LEFT JOIN profiles p ON u.id = p.user_id
            {where_sql}
            ORDER BY rm.created_at DESC
            LIMIT %s OFFSET %s
        """
        items = cls.execute_query(query, tuple(list(params) + [per_page, offset]), fetchall=True) or []
        return {
            'items': items,
            'total_items': total_items,
            'total_pages': total_pages,
            'page': page,
            'per_page': per_page
        }

    @classmethod
    def get_all_activities_paginated(cls, search=None, activity_type=None, page=1, per_page=20):
        """Fetches paginated activity/audit logs for admin monitoring."""
        where_clauses = []
        params = []

        if search:
            pattern = f"%{search.lower().strip()}%"
            where_clauses.append("(LOWER(a.title) LIKE %s OR LOWER(COALESCE(a.description, '')) LIKE %s OR LOWER(u.username) LIKE %s OR LOWER(u.email) LIKE %s)")
            params.extend([pattern, pattern, pattern, pattern])

        if activity_type:
            where_clauses.append("a.activity_type = %s")
            params.append(activity_type)

        where_sql = ("WHERE " + " AND ".join(where_clauses)) if where_clauses else ""

        cnt_query = f"""
            SELECT COUNT(a.id) as cnt
            FROM activity_logs a
            JOIN users u ON a.user_id = u.id
            LEFT JOIN profiles p ON u.id = p.user_id
            {where_sql}
        """
        cnt_row = cls.execute_query(cnt_query, tuple(params), fetchone=True)
        total_items = cnt_row['cnt'] if cnt_row else 0
        total_pages = max(1, (total_items + per_page - 1) // per_page)
        page = max(1, min(page, total_pages)) if total_items > 0 else 1
        offset = (page - 1) * per_page

        query = f"""
            SELECT a.*, u.username, u.email, p.full_name
            FROM activity_logs a
            JOIN users u ON a.user_id = u.id
            LEFT JOIN profiles p ON u.id = p.user_id
            {where_sql}
            ORDER BY a.created_at DESC
            LIMIT %s OFFSET %s
        """
        items = cls.execute_query(query, tuple(list(params) + [per_page, offset]), fetchall=True) or []
        return {
            'items': items,
            'total_items': total_items,
            'total_pages': total_pages,
            'page': page,
            'per_page': per_page
        }
