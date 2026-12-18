# Database schema mapping

Inspected the live MySQL schema `career_guidance_db` on 2026-12-03 using read-only `information_schema` queries. It contains 24 InnoDB tables and 28 foreign keys. No application rows were read or changed during schema discovery.

The `database/database.sql` and `database/schema.sql` files are byte-identical. Their table and column-name inventory matches the live schema. The live `experience.company_name` column has an empty-string default due to the existing safe Flask migration in `database/db.py`; the base SQL declaration omits that default. This difference does not require a Java migration.

## Entity and repository inventory

Each table has an entity and a `JpaRepository<Entity, Integer>` interface with the same table name. Java fields map every live column; FK columns are represented by entity associations instead of duplicate scalar ID fields.

### `activity_logs` ? `ActivityLogEntity` / `ActivityLogRepository

- Primary key: `id`.
- Columns:
  - `id` `int` NOT NULL PRIMARY KEY AUTO_INCREMENT
  - `user_id` `int` NOT NULL
  - `activity_type` `varchar(50)` NOT NULL
  - `title` `varchar(255)` NOT NULL
  - `description` `text` NULL
  - `created_at` `datetime` NULL DEFAULT `CURRENT_TIMESTAMP`
- Foreign keys:
  - `fk_act_user`: `user_id` ? `users.id` (`ON DELETE CASCADE`, `ON UPDATE NO ACTION`).

### `career_aliases` ? `CareerAliasEntity` / `CareerAliasRepository

- Primary key: `id`.
- Columns:
  - `id` `int` NOT NULL PRIMARY KEY AUTO_INCREMENT
  - `career_id` `int` NOT NULL
  - `alias_name` `varchar(100)` NOT NULL
  - `created_at` `datetime` NULL DEFAULT `CURRENT_TIMESTAMP`
- Unique constraints/indexes:
  - `uk_career_alias` (`career_id, alias_name`)
- Foreign keys:
  - `fk_ca_career`: `career_id` ? `careers.id` (`ON DELETE CASCADE`, `ON UPDATE NO ACTION`).

### `career_interests` ? `CareerInterestEntity` / `CareerInterestRepository

- Primary key: `id`.
- Columns:
  - `id` `int` NOT NULL PRIMARY KEY AUTO_INCREMENT
  - `user_id` `int` NOT NULL
  - `career_name` `varchar(100)` NOT NULL
  - `interest_level` `varchar(20)` NULL DEFAULT `High`
  - `created_at` `datetime` NULL DEFAULT `CURRENT_TIMESTAMP`
- Unique constraints/indexes:
  - `uk_ci_user_career` (`user_id, career_name`)
- Foreign keys:
  - `fk_ci_user`: `user_id` ? `users.id` (`ON DELETE CASCADE`, `ON UPDATE NO ACTION`).

### `career_skills` ? `CareerSkillEntity` / `CareerSkillRepository

- Primary key: `id`.
- Columns:
  - `id` `int` NOT NULL PRIMARY KEY AUTO_INCREMENT
  - `career_id` `int` NOT NULL
  - `skill_id` `int` NOT NULL
  - `importance` `int` NOT NULL DEFAULT `3`
  - `minimum_level` `enum('Beginner','Intermediate','Advanced','Expert')` NOT NULL DEFAULT `Intermediate`
  - `recommended_years` `int` NULL DEFAULT `1`
  - `skill_type` `enum('Technical','Soft Skill','Tool','Framework','Domain')` NOT NULL DEFAULT `Technical`
  - `is_required` `tinyint(1)` NOT NULL DEFAULT `1`
  - `created_at` `datetime` NULL DEFAULT `CURRENT_TIMESTAMP`
- Unique constraints/indexes:
  - `uk_career_skill` (`career_id, skill_id`)
- Foreign keys:
  - `fk_cs_career`: `career_id` ? `careers.id` (`ON DELETE CASCADE`, `ON UPDATE NO ACTION`).
  - `fk_cs_skill`: `skill_id` ? `skills.id` (`ON DELETE CASCADE`, `ON UPDATE NO ACTION`).

### `careers` ? `CareerEntity` / `CareerRepository

- Primary key: `id`.
- Columns:
  - `id` `int` NOT NULL PRIMARY KEY AUTO_INCREMENT
  - `career_name` `varchar(100)` NOT NULL
  - `category` `varchar(50)` NOT NULL
  - `short_description` `varchar(255)` NOT NULL
  - `detailed_description` `text` NOT NULL
  - `education_requirement` `varchar(255)` NULL
  - `experience_requirement` `varchar(255)` NULL
  - `min_salary` `decimal(12,2)` NULL DEFAULT `0.00`
  - `max_salary` `decimal(12,2)` NULL DEFAULT `0.00`
  - `demand_level` `enum('High','Very High','Moderate')` NULL DEFAULT `High`
  - `growth_level` `enum('Fast','Very Fast','Steady')` NULL DEFAULT `Fast`
  - `is_active` `tinyint(1)` NULL DEFAULT `1`
  - `created_at` `datetime` NULL DEFAULT `CURRENT_TIMESTAMP`
  - `updated_at` `datetime` NULL DEFAULT `CURRENT_TIMESTAMP`
- Unique constraints/indexes:
  - `career_name` (`career_name`)
- Foreign keys: none.

### `certifications` ? `CertificationEntity` / `CertificationRepository

- Primary key: `id`.
- Columns:
  - `id` `int` NOT NULL PRIMARY KEY AUTO_INCREMENT
  - `user_id` `int` NOT NULL
  - `certificate_name` `varchar(255)` NOT NULL
  - `issuing_organization` `varchar(255)` NULL
  - `issue_date` `date` NULL
  - `credential_id` `varchar(100)` NULL
  - `credential_url` `varchar(255)` NULL
  - `created_at` `datetime` NULL DEFAULT `CURRENT_TIMESTAMP`
- Foreign keys:
  - `fk_cert_user`: `user_id` ? `users.id` (`ON DELETE CASCADE`, `ON UPDATE NO ACTION`).

### `education` ? `EducationEntity` / `EducationRepository

- Primary key: `id`.
- Columns:
  - `id` `int` NOT NULL PRIMARY KEY AUTO_INCREMENT
  - `user_id` `int` NOT NULL
  - `institution` `varchar(255)` NOT NULL
  - `degree` `varchar(100)` NOT NULL
  - `field_of_study` `varchar(100)` NULL
  - `start_year` `int` NULL
  - `end_year` `int` NULL
  - `grade` `varchar(20)` NULL
  - `created_at` `datetime` NULL DEFAULT `CURRENT_TIMESTAMP`
- Foreign keys:
  - `fk_edu_user`: `user_id` ? `users.id` (`ON DELETE CASCADE`, `ON UPDATE NO ACTION`).

### `experience` ? `ExperienceEntity` / `ExperienceRepository

- Primary key: `id`.
- Columns:
  - `id` `int` NOT NULL PRIMARY KEY AUTO_INCREMENT
  - `user_id` `int` NOT NULL
  - `company_name` `varchar(255)` NOT NULL DEFAULT ``
  - `employment_type` `varchar(50)` NULL DEFAULT `Full-time`
  - `job_title` `varchar(100)` NOT NULL
  - `location` `varchar(100)` NULL
  - `start_date` `date` NULL
  - `end_date` `date` NULL
  - `currently_working` `tinyint(1)` NULL DEFAULT `0`
  - `description` `text` NULL
  - `created_at` `datetime` NULL DEFAULT `CURRENT_TIMESTAMP`
- Foreign keys:
  - `fk_exp_user`: `user_id` ? `users.id` (`ON DELETE CASCADE`, `ON UPDATE NO ACTION`).

### `learning_resources` ? `LearningResourceEntity` / `LearningResourceRepository

- Primary key: `id`.
- Columns:
  - `id` `int` NOT NULL PRIMARY KEY AUTO_INCREMENT
  - `skill_id` `int` NOT NULL
  - `title` `varchar(255)` NOT NULL
  - `resource_type` `enum('Course','Documentation','Video','Book','Project')` NOT NULL DEFAULT `Course`
  - `url` `varchar(500)` NOT NULL
  - `platform` `varchar(100)` NULL DEFAULT `Online`
  - `difficulty` `enum('Beginner','Intermediate','Advanced')` NOT NULL DEFAULT `Intermediate`
  - `estimated_hours` `int` NULL DEFAULT `5`
- Foreign keys:
  - `fk_lr_skill`: `skill_id` ? `skills.id` (`ON DELETE CASCADE`, `ON UPDATE NO ACTION`).

### `model_audit_logs` ? `ModelAuditLogEntity` / `ModelAuditLogRepository

- Primary key: `id`.
- Columns:
  - `id` `int` NOT NULL PRIMARY KEY AUTO_INCREMENT
  - `model_id` `int` NOT NULL
  - `admin_id` `int` NOT NULL
  - `action` `enum('PROMOTED','ROLLED_BACK','ARCHIVED')` NOT NULL
  - `experiment_id` `varchar(50)` NULL
  - `notes` `text` NULL
  - `timestamp` `datetime` NULL DEFAULT `CURRENT_TIMESTAMP`
- Foreign keys: none.

### `model_registry` ? `ModelRegistryEntity` / `ModelRegistryRepository

- Primary key: `id`.
- Columns:
  - `id` `int` NOT NULL PRIMARY KEY AUTO_INCREMENT
  - `model_name` `varchar(50)` NOT NULL
  - `model_version` `varchar(50)` NOT NULL
  - `experiment_id` `varchar(50)` NULL
  - `dataset_version` `varchar(20)` NULL DEFAULT `1.0`
  - `status` `enum('Candidate','Production','Archived')` NOT NULL DEFAULT `Candidate`
  - `f1_score` `decimal(5,4)` NULL DEFAULT `0.0000`
  - `ndcg_at_5` `decimal(5,4)` NULL DEFAULT `0.0000`
  - `validation_status` `enum('UNVALIDATED','VALIDATED','DEPRECATED')` NOT NULL DEFAULT `VALIDATED`
  - `created_at` `datetime` NULL DEFAULT `CURRENT_TIMESTAMP`
  - `promoted_at` `datetime` NULL
- Foreign keys: none.

### `notifications` ? `NotificationEntity` / `NotificationRepository

- Primary key: `id`.
- Columns:
  - `id` `int` NOT NULL PRIMARY KEY AUTO_INCREMENT
  - `user_id` `int` NOT NULL
  - `title` `varchar(255)` NOT NULL
  - `message` `text` NOT NULL
  - `notification_type` `enum('INFO','SUCCESS','WARNING','REMINDER')` NOT NULL DEFAULT `INFO`
  - `is_read` `tinyint(1)` NOT NULL DEFAULT `0`
  - `created_at` `datetime` NULL DEFAULT `CURRENT_TIMESTAMP`
- Foreign keys:
  - `fk_notif_user`: `user_id` ? `users.id` (`ON DELETE CASCADE`, `ON UPDATE NO ACTION`).

### `profiles` ? `ProfileEntity` / `ProfileRepository

- Primary key: `id`.
- Columns:
  - `id` `int` NOT NULL PRIMARY KEY AUTO_INCREMENT
  - `user_id` `int` NOT NULL
  - `full_name` `varchar(100)` NOT NULL
  - `phone` `varchar(20)` NULL
  - `date_of_birth` `date` NULL
  - `gender` `varchar(20)` NULL
  - `location` `varchar(100)` NULL
  - `preferred_location` `varchar(100)` NULL
  - `career_goal` `varchar(255)` NULL
  - `degree` `varchar(100)` NULL
  - `experience_years` `int` NULL DEFAULT `0`
  - `bio` `text` NULL
  - `created_at` `datetime` NULL DEFAULT `CURRENT_TIMESTAMP`
  - `updated_at` `datetime` NULL DEFAULT `CURRENT_TIMESTAMP`
- Unique constraints/indexes:
  - `user_id` (`user_id`)
- Foreign keys:
  - `fk_profiles_user`: `user_id` ? `users.id` (`ON DELETE CASCADE`, `ON UPDATE NO ACTION`).

### `projects` ? `ProjectEntity` / `ProjectRepository

- Primary key: `id`.
- Columns:
  - `id` `int` NOT NULL PRIMARY KEY AUTO_INCREMENT
  - `user_id` `int` NOT NULL
  - `project_name` `varchar(255)` NOT NULL
  - `description` `text` NULL
  - `technologies` `varchar(255)` NULL
  - `project_url` `varchar(255)` NULL
  - `created_at` `datetime` NULL DEFAULT `CURRENT_TIMESTAMP`
- Foreign keys:
  - `fk_proj_user`: `user_id` ? `users.id` (`ON DELETE CASCADE`, `ON UPDATE NO ACTION`).

### `recommendations` ? `RecommendationEntity` / `RecommendationRepository

- Primary key: `id`.
- Columns:
  - `id` `int` NOT NULL PRIMARY KEY AUTO_INCREMENT
  - `user_id` `int` NOT NULL
  - `career_id` `int` NOT NULL
  - `match_score` `decimal(5,2)` NOT NULL DEFAULT `0.00`
  - `weighted_skill_score` `decimal(5,2)` NOT NULL DEFAULT `0.00`
  - `sbert_similarity` `decimal(5,2)` NOT NULL DEFAULT `0.00`
  - `tfidf_similarity` `decimal(5,2)` NOT NULL DEFAULT `0.00`
  - `matched_skills_count` `int` NOT NULL DEFAULT `0`
  - `missing_skills_count` `int` NOT NULL DEFAULT `0`
  - `recommendation_rank` `int` NOT NULL DEFAULT `1`
  - `created_at` `datetime` NULL DEFAULT `CURRENT_TIMESTAMP`
  - `input_profile_hash` `varchar(64)` NULL
  - `model_version` `varchar(50)` NULL
- Unique constraints/indexes:
  - `uk_user_career` (`user_id, career_id`)
- Foreign keys:
  - `fk_rec_career`: `career_id` ? `careers.id` (`ON DELETE CASCADE`, `ON UPDATE NO ACTION`).
  - `fk_rec_user`: `user_id` ? `users.id` (`ON DELETE CASCADE`, `ON UPDATE NO ACTION`).

### `resumes` ? `ResumeEntity` / `ResumeRepository

- Primary key: `id`.
- Columns:
  - `id` `int` NOT NULL PRIMARY KEY AUTO_INCREMENT
  - `user_id` `int` NOT NULL
  - `original_filename` `varchar(255)` NOT NULL
  - `stored_filename` `varchar(255)` NOT NULL
  - `file_type` `varchar(10)` NOT NULL
  - `file_size` `int` NOT NULL DEFAULT `0`
  - `extracted_text` `longtext` NULL
  - `processing_status` `enum('uploaded','processing','completed','failed')` NOT NULL DEFAULT `uploaded`
  - `uploaded_at` `datetime` NULL DEFAULT `CURRENT_TIMESTAMP`
  - `updated_at` `datetime` NULL DEFAULT `CURRENT_TIMESTAMP`
- Foreign keys:
  - `fk_resumes_user`: `user_id` ? `users.id` (`ON DELETE CASCADE`, `ON UPDATE NO ACTION`).

### `roadmap_nodes` ? `RoadmapNodeEntity` / `RoadmapNodeRepository

- Primary key: `id`.
- Columns:
  - `id` `int` NOT NULL PRIMARY KEY AUTO_INCREMENT
  - `roadmap_id` `int` NOT NULL
  - `skill_id` `int` NOT NULL
  - `step_number` `int` NOT NULL DEFAULT `1`
  - `phase_name` `varchar(100)` NOT NULL DEFAULT `Foundation`
  - `target_level` `varchar(20)` NOT NULL DEFAULT `Intermediate`
  - `estimated_hours` `int` NOT NULL DEFAULT `10`
  - `status` `enum('Not Started','In Progress','Completed')` NOT NULL DEFAULT `Not Started`
  - `prerequisite_skill_ids` `varchar(255)` NULL
  - `updated_at` `datetime` NULL DEFAULT `CURRENT_TIMESTAMP`
- Unique constraints/indexes:
  - `uk_roadmap_step` (`roadmap_id, step_number`)
- Foreign keys:
  - `fk_rmn_roadmap`: `roadmap_id` ? `roadmaps.id` (`ON DELETE CASCADE`, `ON UPDATE NO ACTION`).
  - `fk_rmn_skill`: `skill_id` ? `skills.id` (`ON DELETE CASCADE`, `ON UPDATE NO ACTION`).

### `roadmaps` ? `RoadmapEntity` / `RoadmapRepository

- Primary key: `id`.
- Columns:
  - `id` `int` NOT NULL PRIMARY KEY AUTO_INCREMENT
  - `user_id` `int` NOT NULL
  - `career_id` `int` NOT NULL
  - `title` `varchar(255)` NOT NULL
  - `total_skills` `int` NOT NULL DEFAULT `0`
  - `completed_skills` `int` NOT NULL DEFAULT `0`
  - `completion_percentage` `decimal(5,2)` NOT NULL DEFAULT `0.00`
  - `estimated_duration_weeks` `int` NOT NULL DEFAULT `4`
  - `created_at` `datetime` NULL DEFAULT `CURRENT_TIMESTAMP`
  - `updated_at` `datetime` NULL DEFAULT `CURRENT_TIMESTAMP`
- Unique constraints/indexes:
  - `uk_user_career_roadmap` (`user_id, career_id`)
- Foreign keys:
  - `fk_rm_career`: `career_id` ? `careers.id` (`ON DELETE CASCADE`, `ON UPDATE NO ACTION`).
  - `fk_rm_user`: `user_id` ? `users.id` (`ON DELETE CASCADE`, `ON UPDATE NO ACTION`).

### `skill_aliases` ? `SkillAliasEntity` / `SkillAliasRepository

- Primary key: `id`.
- Columns:
  - `id` `int` NOT NULL PRIMARY KEY AUTO_INCREMENT
  - `skill_id` `int` NOT NULL
  - `alias_name` `varchar(100)` NOT NULL
  - `created_at` `datetime` NULL DEFAULT `CURRENT_TIMESTAMP`
- Unique constraints/indexes:
  - `uk_skill_alias` (`skill_id, alias_name`)
- Foreign keys:
  - `fk_sa_skill`: `skill_id` ? `skills.id` (`ON DELETE CASCADE`, `ON UPDATE NO ACTION`).

### `skill_gap_analysis` ? `SkillGapAnalysisEntity` / `SkillGapAnalysisRepository

- Primary key: `id`.
- Columns:
  - `id` `int` NOT NULL PRIMARY KEY AUTO_INCREMENT
  - `user_id` `int` NOT NULL
  - `career_id` `int` NOT NULL
  - `skill_coverage` `decimal(5,2)` NOT NULL DEFAULT `0.00`
  - `gap_percentage` `decimal(5,2)` NOT NULL DEFAULT `100.00`
  - `matched_count` `int` NOT NULL DEFAULT `0`
  - `partial_count` `int` NOT NULL DEFAULT `0`
  - `missing_count` `int` NOT NULL DEFAULT `0`
  - `total_required_skills` `int` NOT NULL DEFAULT `0`
  - `analyzed_at` `datetime` NULL DEFAULT `CURRENT_TIMESTAMP`
- Unique constraints/indexes:
  - `uk_user_career_analysis` (`user_id, career_id`)
- Foreign keys:
  - `fk_sga_career`: `career_id` ? `careers.id` (`ON DELETE CASCADE`, `ON UPDATE NO ACTION`).
  - `fk_sga_user`: `user_id` ? `users.id` (`ON DELETE CASCADE`, `ON UPDATE NO ACTION`).

### `skill_gaps` ? `SkillGapEntity` / `SkillGapRepository

- Primary key: `id`.
- Columns:
  - `id` `int` NOT NULL PRIMARY KEY AUTO_INCREMENT
  - `analysis_id` `int` NOT NULL
  - `user_id` `int` NOT NULL
  - `career_id` `int` NOT NULL
  - `skill_id` `int` NOT NULL
  - `status` `enum('Matched','Partial','Missing')` NOT NULL
  - `user_level` `varchar(20)` NULL DEFAULT `None`
  - `required_level` `varchar(20)` NULL DEFAULT `Intermediate`
  - `importance` `int` NOT NULL DEFAULT `3`
  - `proficiency_gap` `decimal(5,2)` NOT NULL DEFAULT `1.00`
  - `priority_score` `decimal(5,2)` NOT NULL DEFAULT `0.00`
  - `severity` `enum('LOW','MEDIUM','HIGH','CRITICAL')` NOT NULL DEFAULT `MEDIUM`
  - `created_at` `datetime` NULL DEFAULT `CURRENT_TIMESTAMP`
- Unique constraints/indexes:
  - `uk_analysis_skill` (`analysis_id, skill_id`)
- Foreign keys:
  - `fk_sg_analysis`: `analysis_id` ? `skill_gap_analysis.id` (`ON DELETE CASCADE`, `ON UPDATE NO ACTION`).
  - `fk_sg_career`: `career_id` ? `careers.id` (`ON DELETE CASCADE`, `ON UPDATE NO ACTION`).
  - `fk_sg_skill`: `skill_id` ? `skills.id` (`ON DELETE CASCADE`, `ON UPDATE NO ACTION`).
  - `fk_sg_user`: `user_id` ? `users.id` (`ON DELETE CASCADE`, `ON UPDATE NO ACTION`).

### `skills` ? `SkillEntity` / `SkillRepository

- Primary key: `id`.
- Columns:
  - `id` `int` NOT NULL PRIMARY KEY AUTO_INCREMENT
  - `name` `varchar(100)` NOT NULL
  - `category` `varchar(50)` NOT NULL DEFAULT `Technical`
  - `description` `text` NULL
  - `is_active` `tinyint(1)` NOT NULL DEFAULT `1`
  - `created_at` `datetime` NULL DEFAULT `CURRENT_TIMESTAMP`
  - `updated_at` `datetime` NULL DEFAULT `CURRENT_TIMESTAMP`
- Unique constraints/indexes:
  - `name` (`name`)
- Foreign keys: none.

### `user_skills` ? `UserSkillEntity` / `UserSkillRepository

- Primary key: `id`.
- Columns:
  - `id` `int` NOT NULL PRIMARY KEY AUTO_INCREMENT
  - `user_id` `int` NOT NULL
  - `skill_id` `int` NOT NULL
  - `skill_level` `enum('Beginner','Intermediate','Advanced','Expert')` NOT NULL DEFAULT `Intermediate`
  - `years_experience` `int` NULL DEFAULT `1`
  - `source` `enum('Profile','Resume','System')` NOT NULL DEFAULT `Profile`
  - `created_at` `datetime` NULL DEFAULT `CURRENT_TIMESTAMP`
- Unique constraints/indexes:
  - `uk_user_skill` (`user_id, skill_id`)
- Foreign keys:
  - `fk_us_skill`: `skill_id` ? `skills.id` (`ON DELETE CASCADE`, `ON UPDATE NO ACTION`).
  - `fk_us_user`: `user_id` ? `users.id` (`ON DELETE CASCADE`, `ON UPDATE NO ACTION`).

### `users` ? `UserEntity` / `UserRepository

- Primary key: `id`.
- Columns:
  - `id` `int` NOT NULL PRIMARY KEY AUTO_INCREMENT
  - `username` `varchar(50)` NOT NULL
  - `email` `varchar(100)` NOT NULL
  - `password_hash` `varchar(255)` NOT NULL
  - `role` `enum('student','admin')` NOT NULL DEFAULT `student`
  - `is_active` `tinyint(1)` NOT NULL DEFAULT `1`
  - `created_at` `datetime` NULL DEFAULT `CURRENT_TIMESTAMP`
  - `updated_at` `datetime` NULL DEFAULT `CURRENT_TIMESTAMP`
- Unique constraints/indexes:
  - `email` (`email`)
  - `username` (`username`)
- Foreign keys: none.

## Relationship mapping decisions

- `profiles.user_id` is unique and references `users.id`, so it is mapped as one-to-one.
- Every other live foreign key is mapped as many-to-one on the owning entity, with lazy loading and the existing constraint name. Inverse one-to-many collections are added on the referenced entity.
- No direct many-to-many exists. `user_skills` and `career_skills` are association tables with additional business columns, so they remain entities with their own repositories and two many-to-one relationships.
- `career_interests.career_name` is a string, not a foreign key. `model_audit_logs.model_id` and `admin_id` also have no declared foreign keys. They remain scalar columns; no relationship is invented.
- Foreign keys in the live schema use `ON DELETE CASCADE`. JPA relationships do not enable ORM cascade operations; the existing database constraint remains responsible for that behavior.

## Schema safety

`spring.jpa.hibernate.ddl-auto=validate` validates mapped tables and columns at startup. `spring.sql.init.mode=never` remains enabled. No table creation, alteration, seed, or deletion script is included because no column-name differences were found and JPA needs no schema migration for this mapping.
