# Python to Java Spring Boot Initial Analysis & Migration Plan

**Project:** AI-Based Career Guidance and Skill Gap Analysis System Using Machine Learning  
**Source Prototype:** Python 3 / Flask (`app.py`, `routes/`, `services/`, `ml/`, `utils/`, `database/`, `templates/`, `static/`)  
**Target Platform:** Java + Spring Boot `3.5.16` + Maven + MySQL `8.0`  

> [!NOTE]
> **Current Workspace State Disclosure:**  
> This analysis reflects a direct inspection of the original Python Flask project files alongside the existing Spring Boot codebase (`pom.xml`, `61` main Java files in `src/main/java/com/career/`, `26` Java test suites in `src/test/java/com/career/`, and downloaded ONNX assets in `models/all-MiniLM-L6-v2/`). Python source files (`app.py`, `routes/`, `ml/`, `services/`, `utils/`, `config.py`, `database/`) have not been altered or deleted.

---

## 1. Existing Project Structure

- **Entry & Config:** [app.py](file:///d:/Recharch%20Project/app.py), [config.py](file:///d:/Recharch%20Project/config.py), [requirements.txt](file:///d:/Recharch%20Project/requirements.txt), `.env`
- **Flask Blueprints (`routes/`):** `auth.py`, `dashboard.py`, `profile.py`, `resume.py`, `career.py`, `skill_gap.py`, `roadmap.py`, `analytics.py`, `notifications.py`, `search.py`, `admin.py`
- **Python Application Services (`services/`):** `dashboard_service.py`, `analytics_service.py`, `activity_service.py`, `notification_service.py`
- **ML, NLP & Matching (`ml/`):** `resume_parser.py`, `skills_data.py`, `skill_extractor.py`, `skill_normalizer.py`, `semantic_matcher.py`, `career_matcher.py`, `recommendation.py`, `explanation_engine.py`, `skill_gap.py`, `roadmap_generator.py`, `roadmap_knowledge_base.py`, `matching_evaluator.py`, `model_config.py`, `model_registry.py`, `experiment_config.py`, `data_validation.py`
- **Utilities & Database (`utils/`, `database/`):** `auth.py`, `profile.py`, `career_fallback.py`, `db.py`, `schema.sql`, `database.sql`, `seed_data.py`, `migrations/001` & `002`
- **Frontend (`templates/`, `static/`):** `24` user/public HTML templates + `19` `admin/` HTML templates (`43` total), `static/css/design-system.css`, `static/css/style.css`, `static/js/script.js`
- **Datasets & Models (`dataset/`, `models/`):** `careers.csv`, `career_skills.csv`, `skills.csv`, `learning_knowledge_base.json`, `candidate_profiles.csv`, `career_profiles.csv`, `career_ground_truth.csv`, `models/all-MiniLM-L6-v2/`

---

## 2. Python Functionality Inventory

| Python File | Existing Functionality | Java Replacement | Migration Status |
|---|---|---|---|
| `app.py` | Flask factory, blueprint registration, `/health`, 403/404/500 handlers | `CareerApplication`, `HealthController`, `GlobalErrorHandler` | Implemented in `src/main/java/com/career/` |
| `config.py` | `.env` loading, MySQL, upload limits (`16 MB`, `pdf`/`docx`), secret key | `CareerAiProperties`, `application.properties`, `application-{dev,test,prod}.properties` | Implemented |
| `database/db.py` | MySQL Connector pool, schema bootstrap, CRUD queries across 24 tables | `SqlAccess` (`JdbcTemplate`) + 7 JPA `@Entity` + `@Repository` classes | Implemented (`ddl-auto=none`) |
| `database/seed_data.py` | CSV seeding for `careers`, `career_skills`, `skills`, aliases | `DatasetSeeder` (`ApplicationRunner`) | Implemented |
| `routes/auth.py` | `/register`, `/login`, `/logout`, Werkzeug hashes (`scrypt`/`PBKDF2`) | `AuthController`, `SecurityConfiguration`, `CredentialPasswordEncoder`, `DatabaseUserDetailsService` | Implemented (BCrypt + legacy upgrade) |
| `utils/auth.py` | `@login_required`, `@admin_required`, active-user check, email/password validators | `SecurityConfiguration` + `AuthenticationRedirectHandler` + `AuthController` validation | Implemented |
| `routes/dashboard.py`, `services/dashboard_service.py` | `/`, `/dashboard`, `/presentation`, readiness & next-step computation | `HomeController` | Implemented |
| `routes/profile.py`, `utils/profile.py` | Profile, education, skills, experience, projects, certs, interests CRUD + completion % | `ProfileController`, `ProfileService` | Implemented |
| `routes/resume.py`, `ml/resume_parser.py` | PDF (`PyPDF2`) / DOCX (`python-docx`) upload, magic bytes, UUID save, preview/reprocess/delete | `ResumeController`, `ResumeService`, `ResumeUploadService`, `PdfProcessingService` (PDFBox), `DocxProcessingService` (POI), `ResumeParser` | Implemented |
| `ml/skills_data.py`, `ml/skill_extractor.py` | Curated + DB skill taxonomy, boundary regex extraction, occurrence counts, blacklist | `CuratedSkillVocabulary`, `SkillExtractor`, `SkillExtractionService` | Implemented |
| `ml/skill_normalizer.py` | Alias-to-canonical mapping, category resolution, deduplication | `SkillNormalizer`, `SkillPersistenceService` | Implemented |
| `ml/semantic_matcher.py` | Lazy `all-MiniLM-L6-v2` SBERT embeddings (`384`-d), PII masking, cosine similarity | `OnnxSbertService` (`onnxruntime` `1.25.0` + `model.onnx` + `vocab.txt`) | Implemented |
| `ml/career_matcher.py`, `ml/model_config.py`, `ml/recommendation.py`, `ml/explanation_engine.py` | `80/20` required/preferred rule weights, `70/30` rule+SBERT hybrid, stale-hash check, match labels | `CareerMatchingService`, `CareerController` | Implemented (Java persists `tfidf_similarity = 0.0`) |
| `ml/skill_gap.py`, `routes/skill_gap.py` | `0..4` levels (`None`–`Expert`), `Matched`/`Partial`/`Missing`, severity multipliers, DB save | `SkillGapService`, `SkillGapRoadmapController` | Implemented |
| `ml/roadmap_generator.py`, `ml/roadmap_knowledge_base.py`, `routes/roadmap.py` | 4-stage topological dependency order, JSON KB + DB learning resources, progress updates | `RoadmapService`, `SkillGapRoadmapController` | Implemented |
| `routes/analytics.py`, `services/analytics_service.py` | `/analytics` & 5 Chart.js JSON endpoints (`/api/analytics/*`, `/api/admin/analytics`) | `AnalyticsController` | Implemented |
| `routes/notifications.py`, `services/notification_service.py` | `/notifications/api`, `/<id>/read`, `/read-all` | `NotificationController` | Implemented |
| `routes/search.py`, `services/activity_service.py` | `/search` + `activity_logs` persistence & feed | `SearchController`, `ProfileService`, `SqlAccess` | Implemented |
| `routes/admin.py`, `ml/model_registry.py`, `ml/matching_evaluator.py`, `ml/data_validation.py` | Admin dashboard, users/careers/skills/aliases/resumes CRUD, matches/gaps/roadmaps, experiments, model promote/rollback | `AdminController`, `AdminMonitoringController`, `ExperimentResultsService`, `ResumeController.adminPreview` | Implemented (promote/rollback updates registry metadata; ONNX path via config/reload) |
| `utils/career_fallback.py` | CSV career fallback if DB offline | `DatasetSeeder` (DB-backed) | Intentional DB-first difference |

---

## 3. Module-by-Module Java Migration Plan

1. **Configuration & Data Access (`config.py`, `database/db.py`) -> `CareerAiProperties`, `SqlAccess`, JPA Entities**
   - *Libraries:* `spring-boot-starter-data-jpa`, `mysql-connector-j`.
   - *DB Tables:* All 24 tables in `career_guidance_db`.
   - *Dependencies:* Required by every service and controller.
   - *Testing:* `@DataJpaTest` against H2 `MODE=MySQL` + `test-schema.sql`; live MySQL read-only `/health` probe.
2. **Authentication & Security (`routes/auth.py`, `utils/auth.py`) -> `AuthController`, `SecurityConfiguration`, `CredentialPasswordEncoder`**
   - *Libraries:* `spring-boot-starter-security`, `com.lambdaworks:scrypt`.
   - *DB Tables:* `users`, `profiles`, `activity_logs`.
   - *Dependencies:* Enforces RBAC (`STUDENT` vs `ADMIN`) and owner isolation across all controllers.
   - *Testing:* `AuthControllerTest`, `CredentialPasswordEncoderTest`, `SecurityRateLimitFilterTest`, `CareerWorkflowMockMvcTest`.
3. **Profile Management (`routes/profile.py`, `utils/profile.py`) -> `ProfileController`, `ProfileService`**
   - *DB Tables:* `users`, `profiles`, `education`, `experience`, `projects`, `certifications`, `career_interests`, `user_skills`, `skills`, `resumes`.
   - *Testing:* End-to-end MockMvc CRUD & profile completion checks.
4. **Resume Processing (`routes/resume.py`, `ml/resume_parser.py`) -> `ResumeUploadService`, `PdfProcessingService`, `DocxProcessingService`, `ResumeService`, `ResumeController`**
   - *Libraries:* `org.apache.pdfbox:pdfbox:3.0.8`, `org.apache.poi:poi-ooxml:6.0.0`.
   - *DB Tables:* `resumes`, `user_skills`, `skills`, `activity_logs`, `notifications`.
   - *Testing:* `ResumeUploadServiceTest`, `ResumeProcessingServiceTest`, `ResumeServiceTest`, `ResumeControllerTest`, `ResumeRepositoryIntegrationTest`.
5. **NLP Skill Extraction & Normalization (`ml/skill_extractor.py`, `ml/skill_normalizer.py`, `ml/skills_data.py`) -> `SkillExtractor`, `SkillNormalizer`, `CuratedSkillVocabulary`, `SkillPersistenceService`**
   - *Libraries:* Java standard `java.util.regex` + Unicode normalization (no `spaCy` or OpenNLP runtime required).
   - *DB Tables:* `skills`, `skill_aliases`, `user_skills`.
   - *Testing:* `SkillExtractorTest`, `SkillNormalizerTest`, `SkillPersistenceServiceTest`, `ResumeNlpWorkflowIntegrationTest`.
6. **SBERT ONNX & Career Matching (`ml/semantic_matcher.py`, `ml/career_matcher.py`) -> `OnnxSbertService`, `CareerMatchingService`, `CareerController`**
   - *Libraries:* `com.microsoft.onnxruntime:onnxruntime:1.25.0`.
   - *DB Tables:* `careers`, `career_skills`, `skills`, `user_skills`, `profiles`, `resumes`, `recommendations`.
   - *Testing:* `OnnxSbertServiceTest`, `OnnxSbertIntegrationTest`, `CareerMatchingServiceTest`.
7. **Skill Gap & Roadmap (`ml/skill_gap.py`, `ml/roadmap_generator.py`) -> `SkillGapService`, `RoadmapService`, `SkillGapRoadmapController`**
   - *DB Tables:* `skill_gap_analysis`, `skill_gaps`, `roadmaps`, `roadmap_nodes`, `learning_resources`, `careers`, `career_skills`.
   - *Testing:* `SkillGapServiceTest`, `RoadmapServiceTest`, `SkillGapAndRoadmapServiceTest`.
8. **Dashboards, Analytics, Admin & Templates -> `HomeController`, `AnalyticsController`, `NotificationController`, `SearchController`, `AdminController`, `FlaskTemplateRenderer`**
   - *Libraries:* `com.hubspot.jinjava:jinjava:2.8.4` (preserves original Jinja2 templates without redesigning HTML/CSS/JS).
   - *Testing:* `HomeControllerTest`, `HealthControllerTest`, `FlaskTemplateRendererTest`, `CareerWorkflowMockMvcTest`.

---

## 4. Database Analysis & Safe Preservation Strategy

`database/schema.sql` defines **24 normalized InnoDB tables** in `career_guidance_db`:
- **Identity & Profile (7):** `users` (`id`, `username`, `email`, `password_hash`, `role`, `is_active`), `profiles` (`1:1` FK `user_id`), `education`, `experience`, `projects`, `certifications`, `career_interests` (`1:N` FKs to `users` with `ON DELETE CASCADE`).
- **Resumes & Skills Taxonomy (4):** `resumes` (`user_id` FK), `skills` (unique `name`), `skill_aliases` (`skill_id` FK), `user_skills` (unique `(user_id, skill_id)` with `source` `'Profile'` / `'Resume'` / `'Manual'`).
- **Careers, Matching & Gaps (6):** `careers`, `career_aliases` (`career_id` FK), `career_skills` (unique `(career_id, skill_id)`, `importance`, `minimum_level`, `is_required`), `recommendations` (`rule_score`, `semantic_score`, `tfidf_similarity`, `match_score`, `input_profile_hash`), `skill_gap_analysis`, `skill_gaps` (`analysis_id`, `user_id`, `career_id`, `skill_id` FKs).
- **Roadmaps, UX & MLOps (7):** `roadmaps` (unique `(user_id, career_id)`), `roadmap_nodes` (`roadmap_id`, `skill_id` FKs), `learning_resources` (`skill_id` FK), `activity_logs`, `notifications` (`read_at` migration `001`), `model_registry`, `model_audit_logs`.

**Safe Migration Strategy:**
- Set `spring.jpa.hibernate.ddl-auto=none` and `spring.sql.init.mode=never` — never run `create-drop`.
- Preserve all existing rows and legacy Werkzeug password hashes (`scrypt:` / `pbkdf2:sha256:`), verifying once and transparently upgrading to BCrypt.
- Keep unit/integration tests completely isolated using H2 `MODE=MySQL` + `src/test/resources/test-schema.sql`.
- Handle MySQL Connector/J `TINYINT(1)` -> `Boolean` coercion explicitly when reading `is_required` and `is_active` via `JdbcTemplate`.

---

## 5. Flask Route Mapping Summary

All **88** Flask route decorators across `app.py` and the 11 blueprints in `routes/` map to dedicated Spring Boot `@Controller` classes (`HomeController`, `AuthController`, `ProfileController`, `ResumeController`, `CareerController`, `SkillGapRoadmapController`, `AnalyticsController`, `NotificationController`, `SearchController`, `AdminController`, `AdminMonitoringController`, `HealthController`). Full route-by-route table: [ROUTE_MIGRATION_MAPPING.md](file:///d:/Recharch%20Project/ROUTE_MIGRATION_MAPPING.md).

---

## 6. SBERT Migration Strategy (ONNX Runtime)

- **Python Model (`ml/model_config.py`, `ml/semantic_matcher.py`):** `sentence-transformers/all-MiniLM-L6-v2`, `384`-dimensional embeddings (`normalize_embeddings=True`), PII sanitization (stripping emails and phone numbers), `0.70` rule weight + `0.30` semantic weight.
- **Java ONNX Runtime Migration (`OnnxSbertService.java`):**
  1. Load `models/all-MiniLM-L6-v2/model.onnx` (SHA-256 verified) and `vocab.txt` (`30,522` tokens) via `ai.onnxruntime.OrtEnvironment` / `OrtSession`.
  2. Tokenize text in pure Java using NFD normalization + BERT WordPiece greedy longest-match (`##` subwords, `[CLS]` ... `[SEP]`, `MAX_TOKENS = 256`).
  3. Supply `input_ids`, `attention_mask`, and optional `token_type_ids` (`long[1][len]`) tensors.
  4. Apply attention-masked mean pooling across `last_hidden_state` (`384` dims) and L2 unit normalization.
  5. Compute clamped `[0.0, 1.0]` cosine similarity and fall back transparently to rule-only scoring if the ONNX model is disabled or unavailable.

---

## 7. Java Project Structure (Recommended vs. Existing)

Target Spring Boot structure (recommended in prompt as `com.career.guidance.*`; implemented in this repo under `com.career.*`):

```text
src/main/java/com/career/
  CareerApplication.java
  config/       (CareerAiProperties, DatasetSeeder)
  controller/   (13 MVC & REST controllers + GlobalErrorHandler)
  entity/       (7 core JPA entities)
  repository/   (7 JpaRepository interfaces + SqlAccess)
  security/     (SecurityConfiguration, CredentialPasswordEncoder, UserDetailsService, rate-limit, audit)
  service/      (Profile, Resume, Upload, PDFBox, POI, SkillExtraction, SkillPersistence, ExperimentResults)
  nlp/          (SkillExtractor, SkillNormalizer, CuratedSkillVocabulary, ResumeParser)
  matching/     (OnnxSbertService, CareerMatchingService, SkillGapService, RoadmapService)
  monitoring/   (ApiRequestLoggingFilter, SbertHealthIndicator)
  util/         (FlaskTemplateRenderer, PageSupport)
src/main/resources/
  application.properties, application-{dev,test,prod}.properties, logback-spring.xml
  templates/ (43 HTML files) & static/ (css/, js/)
src/test/java/com/career/ (26 JUnit 5 test suites + test-schema.sql)
```

---

## 8. Required Maven Dependencies (`pom.xml`)

- `spring-boot-starter-parent` (`3.5.16`)
- `spring-boot-starter-web`, `spring-boot-starter-security`, `spring-boot-starter-data-jpa`, `spring-boot-starter-validation`, `spring-boot-starter-actuator`
- `com.mysql:mysql-connector-j` (runtime)
- `com.lambdaworks:scrypt:1.4.0` (legacy hash migration support)
- `com.hubspot.jinjava:jinjava:2.8.4` (Jinja2 template rendering)
- `org.apache.pdfbox:pdfbox:3.0.8` & `org.apache.poi:poi-ooxml:6.0.0` (PDF/DOCX parsing)
- `com.microsoft.onnxruntime:onnxruntime:1.25.0` (SBERT inference)
- `spring-boot-starter-test`, `spring-security-test`, `com.h2database:h2` (`test` scope), `jacoco-maven-plugin:0.8.14`

---

## 9. Recommended Migration Sequence (Module Order & Why)

1. **Module 1 — Database & Config (`CareerAiProperties`, `SqlAccess`, JPA Entities):** Foundation for every service without modifying MySQL data (`ddl-auto=none`).
2. **Module 2 — Authentication & Security (`SecurityConfiguration`, `CredentialPasswordEncoder`, `AuthController`):** Protects all downstream user/admin routes and supports legacy Python password hashes.
3. **Module 3 — Profile & Taxonomy Services (`ProfileService`, `CuratedSkillVocabulary`):** Supplies normalized user skills and career taxonomy data.
4. **Module 4 — Resume Processing & NLP (`PdfProcessingService`, `DocxProcessingService`, `SkillExtractor`, `SkillNormalizer`, `SkillPersistenceService`):** Feeds verified skills cleanly into matching.
5. **Module 5 — SBERT ONNX & Career Matching (`OnnxSbertService`, `CareerMatchingService`):** Depends on profiles, resumes, and normalized skills.
6. **Module 6 — Skill Gap & Learning Roadmap (`SkillGapService`, `RoadmapService`):** Builds on normalized skills and career requirements.
7. **Module 7 — Dashboards, Admin, Analytics & Monitoring:** Ties all services into UI templates and operational endpoints.

---

## 10. Risks, Missing Information & Testing Strategy

- **Key Risks Identified:**
  1. **Java Version Alignment:** Project `pom.xml`, `Dockerfile`, and CI target **Java 25** (`25.0.5.1+2`) rather than Java 21.
  2. **MySQL Type Differences:** MySQL Connector/J returns `TINYINT(1)` as `Boolean` (`is_required`), and H2 returns multi-column generated key maps — both explicitly handled in Java.
  3. **TF-IDF Omission:** Java runtime persists `tfidf_similarity = 0.0` and uses 80/20 rule + 70/30 Rule/SBERT hybrid scoring.
  4. **Jinjava vs. Jinja2 Syntax:** Python `'%02d' % val` and slicing `java.sql.Timestamp` values (`[:19]`) fail in Jinjava unless converted to `|format(...)` and `String`.
  5. **Admin Model Promotion Hot-Swap:** Admin UI updates `model_registry` status; `OnnxSbertService` loads from `SBERT_MODEL_PATH` (`POST /api/admin/sbert/reload`).
- **Testing Strategy:**
  - **Unit Tests:** JUnit 5 + Mockito per service/controller (password hashing, PDF/DOCX edge cases, NLP boundary/alias rules, 80/20 weights, gap severity, roadmap stage sorting).
  - **Integration Tests:** `@DataJpaTest`, `ResumeNlpWorkflowIntegrationTest`, `OnnxSbertIntegrationTest` (real `model.onnx`), and `@SpringBootTest` + `MockMvc` end-to-end (`CareerWorkflowMockMvcTest`) on H2 `MODE=MySQL`.
  - **Code Coverage & Live Verification:** JaCoCo `0.8.14` reporting (`mvn clean verify`) plus live `mvn spring-boot:run` health/endpoint smoke tests against MySQL `career_guidance_db`.
