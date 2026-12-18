# Database Documentation

**Database Engine:** MySQL 8.0 (`InnoDB`, `utf8mb4_unicode_ci`)  
**Schema Name:** `career_guidance_db` (`database/schema.sql`, `24` tables)  
**JPA / SQL Policy:** `spring.jpa.hibernate.ddl-auto=none`, `spring.sql.init.mode=never` (existing schema and records are always preserved).

---

## 1. Entity-Relationship Overview

```mermaid
erDiagram
    users ||--o| profiles : "has"
    users ||--o{ education : "has"
    users ||--o{ experience : "has"
    users ||--o{ projects : "has"
    users ||--o{ certifications : "has"
    users ||--o{ career_interests : "selects"
    users ||--o{ resumes : "uploads"
    users ||--o{ user_skills : "possesses"
    skills ||--o{ user_skills : "classified_as"
    skills ||--o{ skill_aliases : "aliased_by"
    skills ||--o{ learning_resources : "linked_to"
    careers ||--o{ career_skills : "requires"
    skills ||--o{ career_skills : "required_in"
    careers ||--o{ career_aliases : "aliased_by"
    users ||--o{ recommendations : "receives"
    careers ||--o{ recommendations : "recommended_as"
    users ||--o{ skill_gap_analysis : "runs"
    careers ||--o{ skill_gap_analysis : "evaluated_against"
    skill_gap_analysis ||--o{ skill_gaps : "contains"
    users ||--o{ roadmaps : "follows"
    careers ||--o{ roadmaps : "targets"
    roadmaps ||--o{ roadmap_nodes : "contains"
    users ||--o{ activity_logs : "generates"
    users ||--o{ notifications : "receives"
    model_registry ||--o{ model_audit_logs : "audited_in"
```

---

## 2. Table Catalog (All 24 Tables)

### A. User & Profile Domain

| Table | Primary Key | Key Columns | Foreign Keys & Constraints |
|---|---|---|---|
| `users` | `id` | `username`, `email`, `password_hash`, `role` (`student`/`admin`), `is_active`, `created_at`, `updated_at` | `UNIQUE(username)`, `UNIQUE(email)`, `idx_users_email` |
| `profiles` | `id` | `user_id`, `full_name`, `phone`, `date_of_birth`, `gender`, `location`, `preferred_location`, `career_goal`, `degree`, `experience_years`, `bio` | `UNIQUE(user_id)`, `fk_profiles_user → users(id) ON DELETE CASCADE` |
| `education` | `id` | `user_id`, `institution`, `degree`, `field_of_study`, `start_year`, `end_year`, `grade` | `fk_edu_user → users(id) ON DELETE CASCADE`, `idx_edu_user` |
| `experience` | `id` | `user_id`, `company_name`, `job_title`, `employment_type`, `location`, `start_date`, `end_date`, `currently_working`, `description` | `fk_exp_user → users(id) ON DELETE CASCADE`, `idx_exp_user` |
| `projects` | `id` | `user_id`, `project_name`, `description`, `technologies`, `project_url` | `fk_proj_user → users(id) ON DELETE CASCADE`, `idx_proj_user` |
| `certifications` | `id` | `user_id`, `certificate_name`, `issuing_organization`, `issue_date`, `credential_id`, `credential_url` | `fk_cert_user → users(id) ON DELETE CASCADE`, `idx_cert_user` |
| `career_interests` | `id` | `user_id`, `career_name`, `interest_level` | `UNIQUE(user_id, career_name)`, `fk_ci_user → users(id) ON DELETE CASCADE` |

### B. Resume & Skill Taxonomy Domain

| Table | Primary Key | Key Columns | Foreign Keys & Constraints |
|---|---|---|---|
| `resumes` | `id` | `user_id`, `original_filename`, `stored_filename`, `file_type`, `file_size`, `extracted_text` (`LONGTEXT`), `processing_status` (`uploaded`/`processing`/`completed`/`failed`), `uploaded_at` | `fk_resumes_user → users(id) ON DELETE CASCADE`, `idx_resumes_user`, `idx_resumes_user_uploaded` |
| `skills` | `id` | `name`, `category`, `description`, `is_active` | `UNIQUE(name)`, `idx_skills_category`, `idx_skills_active_name` |
| `skill_aliases` | `id` | `skill_id`, `alias_name` | `UNIQUE(skill_id, alias_name)`, `fk_sa_skill → skills(id) ON DELETE CASCADE`, `idx_sa_alias` |
| `user_skills` | `id` | `user_id`, `skill_id`, `skill_level` (`Beginner`/`Intermediate`/`Advanced`/`Expert`), `years_experience`, `source` (`Profile`/`Resume`/`System`) | `UNIQUE(user_id, skill_id)`, `fk_us_user → users(id)`, `fk_us_skill → skills(id)` (`ON DELETE CASCADE`) |

### C. Careers & Matching Domain

| Table | Primary Key | Key Columns | Foreign Keys & Constraints |
|---|---|---|---|
| `careers` | `id` | `career_name`, `category`, `short_description`, `detailed_description`, `education_requirement`, `experience_requirement`, `min_salary`, `max_salary`, `demand_level`, `growth_level`, `is_active` | `UNIQUE(career_name)`, `idx_careers_category`, `idx_careers_active_name` |
| `career_aliases` | `id` | `career_id`, `alias_name` | `UNIQUE(career_id, alias_name)`, `fk_ca_career → careers(id) ON DELETE CASCADE` |
| `career_skills` | `id` | `career_id`, `skill_id`, `importance` (`1..5`), `minimum_level`, `recommended_years`, `skill_type`, `is_required` | `UNIQUE(career_id, skill_id)`, `fk_cs_career → careers(id)`, `fk_cs_skill → skills(id)` |
| `recommendations` | `id` | `user_id`, `career_id`, `match_score`, `weighted_skill_score`, `sbert_similarity`, `tfidf_similarity`, `matched_skills_count`, `missing_skills_count`, `recommendation_rank`, `input_profile_hash`, `model_version`, `created_at` | `UNIQUE(user_id, career_id)`, `fk_rec_user → users(id)`, `fk_rec_career → careers(id)`, `idx_rec_user_rank` |

### D. Skill Gap & Learning Roadmap Domain

| Table | Primary Key | Key Columns | Foreign Keys & Constraints |
|---|---|---|---|
| `skill_gap_analysis` | `id` | `user_id`, `career_id`, `skill_coverage`, `gap_percentage`, `matched_count`, `partial_count`, `missing_count`, `total_required_skills`, `analyzed_at` | `UNIQUE(user_id, career_id)`, `fk_sga_user → users(id)`, `fk_sga_career → careers(id)`, `idx_sga_user_analyzed` |
| `skill_gaps` | `id` | `analysis_id`, `user_id`, `career_id`, `skill_id`, `status` (`Matched`/`Partial`/`Missing`), `user_level`, `required_level`, `importance`, `proficiency_gap`, `priority_score`, `severity` (`LOW`/`MEDIUM`/`HIGH`/`CRITICAL`) | `UNIQUE(analysis_id, skill_id)`, FKs to `skill_gap_analysis`, `users`, `careers`, `skills` (`ON DELETE CASCADE`) |
| `roadmaps` | `id` | `user_id`, `career_id`, `title`, `total_skills`, `completed_skills`, `completion_percentage`, `estimated_duration_weeks`, `updated_at` | `UNIQUE(user_id, career_id)`, `fk_rm_user → users(id)`, `fk_rm_career → careers(id)`, `idx_rm_user_updated` |
| `roadmap_nodes` | `id` | `roadmap_id`, `skill_id`, `step_number`, `phase_name`, `target_level`, `estimated_hours`, `status` (`Not Started`/`In Progress`/`Completed`), `prerequisite_skill_ids` | `UNIQUE(roadmap_id, step_number)`, `fk_rmn_roadmap → roadmaps(id)`, `fk_rmn_skill → skills(id)` |
| `learning_resources` | `id` | `skill_id`, `title`, `resource_type`, `url`, `platform`, `difficulty`, `estimated_hours` | `fk_lr_skill → skills(id) ON DELETE CASCADE` |

### E. Operations, Notifications & Model Governance Domain

| Table | Primary Key | Key Columns | Foreign Keys & Constraints |
|---|---|---|---|
| `activity_logs` | `id` | `user_id`, `activity_type`, `title`, `description`, `created_at` | `fk_act_user → users(id) ON DELETE CASCADE`, `idx_activity_user` |
| `notifications` | `id` | `user_id`, `title`, `message`, `notification_type`, `is_read`, `read_at`, `created_at` | `fk_notif_user → users(id) ON DELETE CASCADE`, `idx_notif_user` |
| `model_registry` | `id` | `model_name`, `model_version`, `experiment_id`, `dataset_version`, `status` (`Candidate`/`Production`/`Archived`), `f1_score`, `ndcg_at_5`, `validation_status` | `idx_mr_status` |
| `model_audit_logs` | `id` | `model_id`, `admin_id`, `action` (`PROMOTED`/`ROLLED_BACK`/`ARCHIVED`), `experiment_id`, `notes`, `timestamp` | `idx_mal_model` |

---

## 3. Migration Scripts
- [001_add_notifications_read_at.sql](file:///d:/Recharch%20Project/database/migrations/001_add_notifications_read_at.sql) — adds `read_at` to `notifications` on legacy databases.
- [002_performance_indexes.sql](file:///d:/Recharch%20Project/database/migrations/002_performance_indexes.sql) — idempotently creates the 6 composite performance indexes.
- [test-schema.sql](file:///d:/Recharch%20Project/src/test/resources/test-schema.sql) — H2 `MODE=MySQL` test schema used strictly for automated integration tests.

---

## 4. Spring Data JPA Entity & Repository Mapping (All 24 Tables)

All **24** tables in `database/schema.sql` now map 1-to-1 to `@Entity` classes (`src/main/java/com/career/entity/`) and `JpaRepository<..., Long>` interfaces (`src/main/java/com/career/repository/`), using lazy `@OneToOne`/`@ManyToOne` associations with zero `CascadeType.REMOVE` or `orphanRemoval`:

- **User & Profile:** `UserEntity` / `UserRepository`, `ProfileEntity` / `ProfileRepository`, `EducationEntity` / `EducationRepository`, `ExperienceEntity` / `ExperienceRepository`, `ProjectEntity` / `ProjectRepository`, `CertificationEntity` / `CertificationRepository`, `CareerInterestEntity` / `CareerInterestRepository`
- **Resumes & Skills:** `ResumeEntity` / `ResumeRepository`, `SkillEntity` / `SkillRepository`, `SkillAliasEntity` / `SkillAliasRepository`, `UserSkillEntity` / `UserSkillRepository`
- **Careers & Matching:** `CareerEntity` / `CareerRepository`, `CareerAliasEntity` / `CareerAliasRepository`, `CareerSkillEntity` / `CareerSkillRepository`, `RecommendationEntity` / `RecommendationRepository`
- **Skill Gap & Roadmap:** `SkillGapAnalysisEntity` / `SkillGapAnalysisRepository`, `SkillGapEntity` / `SkillGapRepository`, `RoadmapEntity` / `RoadmapRepository`, `RoadmapNodeEntity` / `RoadmapNodeRepository`, `LearningResourceEntity` / `LearningResourceRepository`
- **Operations & Models:** `ActivityLogEntity` / `ActivityLogRepository`, `NotificationEntity` / `NotificationRepository`, `ModelRegistryEntity` / `ModelRegistryRepository`, `ModelAuditLogEntity` / `ModelAuditLogRepository`
- **Integration Verification:** `AllEntitiesJpaIntegrationTest` verifies all 24 entities, foreign keys, unique constraints, lazy relationships, and cascade constraints against H2 `MODE=MySQL`, alongside live MySQL startup (`GET /api/health` -> `database: connected`).
