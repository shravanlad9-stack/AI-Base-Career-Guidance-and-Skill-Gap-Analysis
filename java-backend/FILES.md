# Created file inventory

This inventory lists the complete separate Java project, including the authentication migration, schema mappings, copied frontend resources, tests, and configuration. The original Flask project is not modified.

| File | Purpose |
|---|---|
| `.env.example` | Sample environment variable names for local database/server configuration; contains no live credentials. |
| `.gitignore` | Excludes build outputs, IDE files, local credentials, logs, and uploads. |
| `AUTHENTICATION.md` | Documents Flask authentication behavior, Java mappings, security decisions, and required verification. |
| `FILES.md` | Complete file-by-file inventory for this separate Java project. |
| `pom.xml` | Maven definition for Java 25, Spring Boot, JPA, Security, MySQL, Jinja rendering, and tests. |
| `README.md` | Setup, database safety, authentication overview, run instructions, and verification status. |
| `SCHEMA_MAPPING.md` | Live MySQL table, column, key, constraint, entity, and relationship inventory. |
| `src/main/java/com/career/CareerGuidanceApplication.java` | Spring Boot entry point and explicit entity/repository scanning. |
| `src/main/java/com/career/config/package-info.java` | Declares the package for the layered project structure. |
| `src/main/java/com/career/controller/AdminDashboardController.java` | Serves the existing admin dashboard template at the role-protected admin path. |
| `src/main/java/com/career/controller/AuthController.java` | Serves existing login/registration templates and handles registration, admin login, and 403 pages. |
| `src/main/java/com/career/controller/DashboardController.java` | Serves the existing user dashboard template at the authenticated user path. |
| `src/main/java/com/career/controller/HealthController.java` | Exposes application and read-only database health endpoint. |
| `src/main/java/com/career/controller/HomeController.java` | Serves the existing frontend landing page. |
| `src/main/java/com/career/dto/HealthResponse.java` | Request or response data type for its Spring endpoint. |
| `src/main/java/com/career/dto/RegistrationForm.java` | Validated registration DTO retaining the existing Flask form field names. |
| `src/main/java/com/career/entity/ActivityLogEntity.java` | JPA mapping for existing MySQL 'activity_logs' table. |
| `src/main/java/com/career/entity/CareerAliasEntity.java` | JPA mapping for existing MySQL 'career_aliases' table. |
| `src/main/java/com/career/entity/CareerEntity.java` | JPA mapping for existing MySQL 'careers' table. |
| `src/main/java/com/career/entity/CareerInterestEntity.java` | JPA mapping for existing MySQL 'career_interests' table. |
| `src/main/java/com/career/entity/CareerSkillEntity.java` | JPA mapping for existing MySQL 'career_skills' table. |
| `src/main/java/com/career/entity/CertificationEntity.java` | JPA mapping for existing MySQL 'certifications' table. |
| `src/main/java/com/career/entity/EducationEntity.java` | JPA mapping for existing MySQL 'education' table. |
| `src/main/java/com/career/entity/ExperienceEntity.java` | JPA mapping for existing MySQL 'experience' table. |
| `src/main/java/com/career/entity/LearningResourceEntity.java` | JPA mapping for existing MySQL 'learning_resources' table. |
| `src/main/java/com/career/entity/ModelAuditLogEntity.java` | JPA mapping for existing MySQL 'model_audit_logs' table. |
| `src/main/java/com/career/entity/ModelRegistryEntity.java` | JPA mapping for existing MySQL 'model_registry' table. |
| `src/main/java/com/career/entity/NotificationEntity.java` | JPA mapping for existing MySQL 'notifications' table. |
| `src/main/java/com/career/entity/package-info.java` | Declares the package for the layered project structure. |
| `src/main/java/com/career/entity/ProfileEntity.java` | JPA mapping for existing MySQL 'profiles' table. |
| `src/main/java/com/career/entity/ProjectEntity.java` | JPA mapping for existing MySQL 'projects' table. |
| `src/main/java/com/career/entity/RecommendationEntity.java` | JPA mapping for existing MySQL 'recommendations' table. |
| `src/main/java/com/career/entity/ResumeEntity.java` | JPA mapping for existing MySQL 'resumes' table. |
| `src/main/java/com/career/entity/RoadmapEntity.java` | JPA mapping for existing MySQL 'roadmaps' table. |
| `src/main/java/com/career/entity/RoadmapNodeEntity.java` | JPA mapping for existing MySQL 'roadmap_nodes' table. |
| `src/main/java/com/career/entity/SkillAliasEntity.java` | JPA mapping for existing MySQL 'skill_aliases' table. |
| `src/main/java/com/career/entity/SkillEntity.java` | JPA mapping for existing MySQL 'skills' table. |
| `src/main/java/com/career/entity/SkillGapAnalysisEntity.java` | JPA mapping for existing MySQL 'skill_gap_analysis' table. |
| `src/main/java/com/career/entity/SkillGapEntity.java` | JPA mapping for existing MySQL 'skill_gaps' table. |
| `src/main/java/com/career/entity/UserEntity.java` | JPA mapping for existing MySQL 'users' table. |
| `src/main/java/com/career/entity/UserSkillEntity.java` | JPA mapping for existing MySQL 'user_skills' table. |
| `src/main/java/com/career/exception/AuthBusinessException.java` | Authentication/domain exception type. |
| `src/main/java/com/career/exception/package-info.java` | Declares the shared exception package. |
| `src/main/java/com/career/matching/package-info.java` | Declares the package for the layered project structure. |
| `src/main/java/com/career/nlp/package-info.java` | Declares the package for the layered project structure. |
| `src/main/java/com/career/repository/ActivityLogRepository.java` | Spring Data JPA queries for existing 'activity_logs' table. |
| `src/main/java/com/career/repository/CareerAliasRepository.java` | Spring Data JPA queries for existing 'career_aliases' table. |
| `src/main/java/com/career/repository/CareerInterestRepository.java` | Spring Data JPA queries for existing 'career_interests' table. |
| `src/main/java/com/career/repository/CareerRepository.java` | Spring Data JPA queries for existing 'careers' table. |
| `src/main/java/com/career/repository/CareerSkillRepository.java` | Spring Data JPA queries for existing 'career_skills' table. |
| `src/main/java/com/career/repository/CertificationRepository.java` | Spring Data JPA queries for existing 'certifications' table. |
| `src/main/java/com/career/repository/DatabaseProbeRepository.java` | Read-only SELECT 1 query for database health checks. |
| `src/main/java/com/career/repository/EducationRepository.java` | Spring Data JPA queries for existing 'education' table. |
| `src/main/java/com/career/repository/ExperienceRepository.java` | Spring Data JPA queries for existing 'experience' table. |
| `src/main/java/com/career/repository/LearningResourceRepository.java` | Spring Data JPA queries for existing 'learning_resources' table. |
| `src/main/java/com/career/repository/ModelAuditLogRepository.java` | Spring Data JPA queries for existing 'model_audit_logs' table. |
| `src/main/java/com/career/repository/ModelRegistryRepository.java` | Spring Data JPA queries for existing 'model_registry' table. |
| `src/main/java/com/career/repository/NotificationRepository.java` | Spring Data JPA queries for existing 'notifications' table. |
| `src/main/java/com/career/repository/ProfileRepository.java` | Spring Data JPA queries for existing 'profiles' table. |
| `src/main/java/com/career/repository/ProjectRepository.java` | Spring Data JPA queries for existing 'projects' table. |
| `src/main/java/com/career/repository/RecommendationRepository.java` | Spring Data JPA queries for existing 'recommendations' table. |
| `src/main/java/com/career/repository/ResumeRepository.java` | Spring Data JPA queries for existing 'resumes' table. |
| `src/main/java/com/career/repository/RoadmapNodeRepository.java` | Spring Data JPA queries for existing 'roadmap_nodes' table. |
| `src/main/java/com/career/repository/RoadmapRepository.java` | Spring Data JPA queries for existing 'roadmaps' table. |
| `src/main/java/com/career/repository/SkillAliasRepository.java` | Spring Data JPA queries for existing 'skill_aliases' table. |
| `src/main/java/com/career/repository/SkillGapAnalysisRepository.java` | Spring Data JPA queries for existing 'skill_gap_analysis' table. |
| `src/main/java/com/career/repository/SkillGapRepository.java` | Spring Data JPA queries for existing 'skill_gaps' table. |
| `src/main/java/com/career/repository/SkillRepository.java` | Spring Data JPA queries for existing 'skills' table. |
| `src/main/java/com/career/repository/UserRepository.java` | Spring Data JPA queries for existing 'users' table. |
| `src/main/java/com/career/repository/UserSkillRepository.java` | Spring Data JPA queries for existing 'user_skills' table. |
| `src/main/java/com/career/security/ActiveAccountFilter.java` | Rechecks active status on authenticated requests and invalidates deactivated sessions. |
| `src/main/java/com/career/security/AdminAuthenticationEntryPoint.java` | Routes anonymous admin pages to admin login and returns JSON 401 for API calls. |
| `src/main/java/com/career/security/AuthAccessDeniedHandler.java` | Returns the existing 403 page or a JSON forbidden response. |
| `src/main/java/com/career/security/AuthenticationRedirectHandler.java` | Logs admin login and redirects users to the correct role dashboard. |
| `src/main/java/com/career/security/CredentialPasswordEncoder.java` | Writes BCrypt-based password hashes and verifies Flask Werkzeug/legacy formats. |
| `src/main/java/com/career/security/DatabaseUserDetailsService.java` | Loads existing users by email and maps schema roles to Spring authorities. |
| `src/main/java/com/career/security/JsonAuthenticationEntryPoint.java` | JSON 401 handler for API requests. |
| `src/main/java/com/career/security/LoginFailureHandler.java` | Handles failed logins without exposing email addresses in redirect URLs. |
| `src/main/java/com/career/security/SecurityConfiguration.java` | Configures form authentication, role authorization, CSRF, session fixation protection, and logout. |
| `src/main/java/com/career/service/AuthService.java` | Validates registration and persists users, profiles, and auth activity in the existing schema. |
| `src/main/java/com/career/service/DatabaseHealthService.java` | Runs business-layer database health checks. |
| `src/main/java/com/career/util/FlaskTemplateRenderer.java` | Renders existing Jinja templates, maps Flask URL helpers, and injects CSRF form tokens. |
| `src/main/java/com/career/util/PageSupport.java` | Builds legacy session, flash, and request context for preserved frontend templates. |
| `src/main/resources/application.properties` | Spring server, environment-based MySQL credentials, Hibernate validate-only mode, and session cookie settings. |
| `src/main/resources/static/css/design-system.css` | Existing frontend design-system stylesheet copied without redesign. |
| `src/main/resources/static/css/style.css` | Existing frontend stylesheet copied without redesign. |
| `src/main/resources/static/js/script.js` | Existing frontend browser interactions copied from Flask assets. |
| `src/main/resources/templates/403.html` | Existing Flask/Jinja page or partial '403.html' copied into Spring resources. |
| `src/main/resources/templates/404.html` | Existing Flask/Jinja page or partial '404.html' copied into Spring resources. |
| `src/main/resources/templates/500.html` | Existing Flask/Jinja page or partial '500.html' copied into Spring resources. |
| `src/main/resources/templates/admin/_nav.html` | Existing Flask/Jinja page or partial '_nav.html' copied into Spring resources. |
| `src/main/resources/templates/admin/activity.html` | Existing Flask/Jinja page or partial 'activity.html' copied into Spring resources. |
| `src/main/resources/templates/admin/career_form.html` | Existing Flask/Jinja page or partial 'career_form.html' copied into Spring resources. |
| `src/main/resources/templates/admin/career_skills.html` | Existing Flask/Jinja page or partial 'career_skills.html' copied into Spring resources. |
| `src/main/resources/templates/admin/careers.html` | Existing Flask/Jinja page or partial 'careers.html' copied into Spring resources. |
| `src/main/resources/templates/admin/dashboard.html` | Existing Flask/Jinja page or partial 'dashboard.html' copied into Spring resources. |
| `src/main/resources/templates/admin/experiments.html` | Existing Flask/Jinja page or partial 'experiments.html' copied into Spring resources. |
| `src/main/resources/templates/admin/matches.html` | Existing Flask/Jinja page or partial 'matches.html' copied into Spring resources. |
| `src/main/resources/templates/admin/models.html` | Existing Flask/Jinja page or partial 'models.html' copied into Spring resources. |
| `src/main/resources/templates/admin/profile.html` | Existing admin profile page; its sign-out control keeps the same styling and submits a CSRF-protected POST. |
| `src/main/resources/templates/admin/resume_view.html` | Existing Flask/Jinja page or partial 'resume_view.html' copied into Spring resources. |
| `src/main/resources/templates/admin/resumes.html` | Existing Flask/Jinja page or partial 'resumes.html' copied into Spring resources. |
| `src/main/resources/templates/admin/roadmap_detail.html` | Existing Flask/Jinja page or partial 'roadmap_detail.html' copied into Spring resources. |
| `src/main/resources/templates/admin/roadmaps.html` | Existing Flask/Jinja page or partial 'roadmaps.html' copied into Spring resources. |
| `src/main/resources/templates/admin/skill_aliases.html` | Existing Flask/Jinja page or partial 'skill_aliases.html' copied into Spring resources. |
| `src/main/resources/templates/admin/skill_gaps.html` | Existing Flask/Jinja page or partial 'skill_gaps.html' copied into Spring resources. |
| `src/main/resources/templates/admin/skills.html` | Existing Flask/Jinja page or partial 'skills.html' copied into Spring resources. |
| `src/main/resources/templates/admin/user_detail.html` | Existing Flask/Jinja page or partial 'user_detail.html' copied into Spring resources. |
| `src/main/resources/templates/admin/users.html` | Existing Flask/Jinja page or partial 'users.html' copied into Spring resources. |
| `src/main/resources/templates/analytics.html` | Existing Flask/Jinja page or partial 'analytics.html' copied into Spring resources. |
| `src/main/resources/templates/base.html` | Existing shared layout; retains visual styling and submits logout as a CSRF-protected POST. |
| `src/main/resources/templates/career_compare.html` | Existing Flask/Jinja page or partial 'career_compare.html' copied into Spring resources. |
| `src/main/resources/templates/career_detail.html` | Existing Flask/Jinja page or partial 'career_detail.html' copied into Spring resources. |
| `src/main/resources/templates/career_result.html` | Existing Flask/Jinja page or partial 'career_result.html' copied into Spring resources. |
| `src/main/resources/templates/careers.html` | Existing Flask/Jinja page or partial 'careers.html' copied into Spring resources. |
| `src/main/resources/templates/dashboard.html` | Existing Flask/Jinja page or partial 'dashboard.html' copied into Spring resources. |
| `src/main/resources/templates/index.html` | Existing Flask/Jinja page or partial 'index.html' copied into Spring resources. |
| `src/main/resources/templates/login.html` | Original shared Flask login page, copied without a design change. |
| `src/main/resources/templates/presentation.html` | Existing Flask/Jinja page or partial 'presentation.html' copied into Spring resources. |
| `src/main/resources/templates/profile.html` | Existing Flask/Jinja page or partial 'profile.html' copied into Spring resources. |
| `src/main/resources/templates/recommendation_history.html` | Existing Flask/Jinja page or partial 'recommendation_history.html' copied into Spring resources. |
| `src/main/resources/templates/recommendations.html` | Existing Flask/Jinja page or partial 'recommendations.html' copied into Spring resources. |
| `src/main/resources/templates/register.html` | Existing Flask/Jinja page or partial 'register.html' copied into Spring resources. |
| `src/main/resources/templates/resume_result.html` | Existing Flask/Jinja page or partial 'resume_result.html' copied into Spring resources. |
| `src/main/resources/templates/roadmap.html` | Existing Flask/Jinja page or partial 'roadmap.html' copied into Spring resources. |
| `src/main/resources/templates/roadmap_history.html` | Existing Flask/Jinja page or partial 'roadmap_history.html' copied into Spring resources. |
| `src/main/resources/templates/search_results.html` | Existing Flask/Jinja page or partial 'search_results.html' copied into Spring resources. |
| `src/main/resources/templates/skill_gap.html` | Existing Flask/Jinja page or partial 'skill_gap.html' copied into Spring resources. |
| `src/main/resources/templates/skill_gap_history.html` | Existing Flask/Jinja page or partial 'skill_gap_history.html' copied into Spring resources. |
| `src/main/resources/templates/upload_resume.html` | Existing Flask/Jinja page or partial 'upload_resume.html' copied into Spring resources. |
| `src/test/java/com/career/repository/UserRepositoryCrudIntegrationTest.java` | MySQL CRUD and FK integration test, transactional and restricted to a *_test database. |
| `src/test/java/com/career/security/AuthSecurityIntegrationTest.java` | MySQL-backed auth/authorization tests, transactional and restricted to a *_test database. |
| `src/test/java/com/career/security/CredentialPasswordEncoderTest.java` | Unit tests for BCrypt, Flask legacy hash formats, long passwords, and hash upgrades. |
