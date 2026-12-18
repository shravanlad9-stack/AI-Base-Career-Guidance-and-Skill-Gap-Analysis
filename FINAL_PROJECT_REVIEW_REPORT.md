# Final Project Review Report

**Project:** AI-Based Career Guidance and Skill Gap Analysis System Using Machine Learning  
**Review Date:** 2026-12-05  
**Reviewed Runtime:** Root Spring Boot Application (`pom.xml`, `src/main/java/com/career/`, `src/main/resources/`, `database/`)

---

## 1. Project Overview
CareerAI is a server-rendered Java Spring Boot web application migrated from an earlier Python/Flask prototype (`app.py`, `routes/`, `ml/`). It allows students to register, build profiles, upload PDF/DOCX resumes, extract and normalize skills, receive hybrid Rule-Based + SBERT career recommendations, analyze skill gaps, and track a 4-stage learning roadmap, while administrators manage users, careers, skills, resumes, experiments, and monitoring.

---

## 2. Final Technology Stack (Verified in Source)
- **Java:** `pom.xml` targets **Java 25** (`<java.version>25</java.version>`), Spring Boot **`3.5.16`**
- **Web & View:** Spring MVC, **Jinjava (`2.8.4`)** (`FlaskTemplateRenderer`), HTML, CSS, JavaScript, Chart.js
- **Security:** Spring Security, BCrypt (`strength 12`), legacy `scrypt`/`PBKDF2` verification, CSRF, CSP/Referrer/Permissions headers, per-IP rate limiting
- **Database:** MySQL 8.0 (`mysql-connector-j`), Spring Data JPA / Hibernate (`ddl-auto=none`), `SqlAccess` (`JdbcTemplate`), HikariCP
- **Document & NLP:** Apache PDFBox (`3.0.8`), Apache POI OOXML (`6.0.0`), Java Regex + `CuratedSkillVocabulary` + `SkillNormalizer` *(Apache OpenNLP is NOT used)*
- **AI Semantic Matching:** Microsoft ONNX Runtime (`1.25.0`) + `sentence-transformers/all-MiniLM-L6-v2` (`model.onnx` + `vocab.txt`)
- **Monitoring, Testing, Containers & CI/CD:** Spring Boot Actuator, Logback, JUnit 5, Mockito, MockMvc, Spring Security Test, H2, JaCoCo (`0.8.14`), Docker, Docker Compose, GitHub Actions

---

## 3. Implemented Modules & Honest Status Matrix

| Module | Status | Evidence & Notes |
|---|---|---|
| **Authentication & Registration** | **Implemented & unit/integration tested** | `AuthController`, `SecurityConfiguration`, `CredentialPasswordEncoder`, `DatabaseUserDetailsService`, `SecurityRateLimitFilter`. Verified in `AuthControllerTest` (`3`), `CredentialPasswordEncoderTest` (`3`), and `CareerWorkflowMockMvcTest` (fixed `SqlAccess.insert` multi-key extraction). |
| **User Profile & Portfolio** | **Implemented & MockMvc-verified** | `ProfileController`, `ProfileService` (education, experience, projects, certifications, skills, interests). Verified parameterized SQL and student workflow. |
| **Resume Upload & PDF/DOCX Parsing** | **Implemented & tested (`19` unit + `2` integration tests)** | `ResumeUploadService`, `PdfProcessingService`, `DocxProcessingService`, `ResumeParser`, `ResumeService`, `ResumeController`. Magic-byte, size, and path-traversal guards passed. |
| **NLP Skill Extraction & Normalization** | **Implemented & tested (`8` unit + `2` workflow integration tests)** | `SkillExtractor`, `SkillNormalizer`, `SkillPersistenceService` (fixed manual skill preservation). |
| **Rule-Based Career Matching** | **Implemented & tested (`2` unit + workflow tests)** | `CareerMatchingService` (`80%` required / `20%` preferred). Eliminated N+1 queries and batched DB upserts. |
| **SBERT ONNX Semantic Matching** | **Implemented & real ONNX integration tested** | `OnnxSbertService` + `models/all-MiniLM-L6-v2/model.onnx` (SHA-256 verified) & `vocab.txt`. `OnnxSbertIntegrationTest` & `OnnxSbertServiceTest` passed. |
| **Skill Gap Analysis** | **Implemented & tested** | `SkillGapService` (`0..4` levels, `Matched`/`Partial`/`Missing`, priority scoring) verified in `SkillGapServiceTest` & `SkillGapAndRoadmapServiceTest`. |
| **4-Stage Learning Roadmap** | **Implemented & tested** | `RoadmapService` (`learning_knowledge_base.json` + DB `learning_resources`, prerequisite ordering, progress tracking) verified in `RoadmapServiceTest` & `SkillGapAndRoadmapServiceTest`. |
| **User & Admin Dashboards** | **Implemented & MockMvc-verified** | `HomeController`, `AdminController`, `AnalyticsController`. Fixed `dashboard.html` timestamp slice / `%02d` filter, `password_hash` projection, `redirectBack` host validation, and verified `168` `url_for()` links. |
| **Notifications & Search** | **Implemented & tested** | `NotificationController`, `SearchController`. Fixed `notifications.read_at` schema mismatch and DOM XSS in `base.html`. |
| **Error Handling & Monitoring** | **Implemented & tested** | `GlobalErrorHandler`, `HealthController`, `SbertHealthIndicator`, `ApiRequestLoggingFilter`, `SecurityAuditListener`, `AdminMonitoringController`, `logback-spring.xml`. |
| **Backup & Recovery Scripts** | **Resume backup/restore tested; MySQL scripts unexecuted locally** | `backup_resumes.ps1` & `restore_resumes.ps1` tested on `106` files in scratch; `backup_mysql.ps1` & `restore_mysql.ps1` require live MySQL run. |
| **Docker & CI/CD** | **Configured & YAML-validated; container/CI execution pending** | `Dockerfile`, `.dockerignore`, `docker-compose.yml`, `.github/workflows/ci.yml`, `cd-prepare.yml` validated syntactically; no local `docker` or `.git` remote yet. |
| **TF-IDF Matcher in Java** | **Not implemented in Java** | Intentionally omitted in Java path (`tfidf_similarity` persisted as `0.0`); matching uses Rule-Based + ONNX SBERT. |
| **Dynamic Model Hot-Swap from `model_registry`** | **Partially implemented** | Admin UI updates `model_registry` status/audit logs; `OnnxSbertService` loads `SBERT_MODEL_PATH` (`POST /api/admin/sbert/reload` reloads from configured path). |

---

## 4. System Architecture, Database, NLP/SBERT, Security & Performance Summary

- **Architecture:** Clean layered monolith ([SYSTEM_ARCHITECTURE.md](file:///d:/Recharch%20Project/SYSTEM_ARCHITECTURE.md)). Legacy Python (`app.py`, `ml/`, `routes/`) and `java-backend/` are isolated from the root Maven build.
- **Database:** 24 normalized InnoDB tables ([DATABASE_DOCUMENTATION.md](file:///d:/Recharch%20Project/DATABASE_DOCUMENTATION.md)) with FK cascades, unique constraints, `ddl-auto=none`, and 6 newly added composite performance indexes.
- **Security ([SECURITY_AUDIT_REPORT.md](file:///d:/Recharch%20Project/SECURITY_AUDIT_REPORT.md)):** Fixed `password_hash` exposure in admin user queries, stored DOM XSS in `base.html`, `redirectBack` open redirect risk, unbounded API text/array sizes, and added per-IP rate limiting, security headers, and strict `allow-legacy-plaintext=false` in `prod`.
- **Performance ([PERFORMANCE_OPTIMIZATION.md](file:///d:/Recharch%20Project/PERFORMANCE_OPTIMIZATION.md)):** Eliminated N+1 career skill queries, batched recommendation upserts, cached compiled NLP regexes and rewritten Jinjava templates, deduplicated dashboard profile queries, switched PDFBox to single-pass extraction, bounded SBERT cache, and enabled 24h static asset caching + `defer` Chart.js.

---

## 5. Testing, Docker & CI/CD Summary

- **Verified in `mvn -B clean verify` (JDK `25.0.5.1+2` + Maven `3.9.9`):**
  - **60 / 60 tests passed** across **26 test suites** (`0` failures, `0` errors, `0` skipped), including `OnnxSbertIntegrationTest` and `CareerWorkflowMockMvcTest`.
  - **JaCoCo `0.8.14`:** `63.74%` instruction coverage, `75.88%` line coverage, `60.45%` method coverage, `49.14%` branch coverage (`71` classes).
  - **Packaged JAR:** `target/career-guidance-system-1.0.0.jar` (`134,072,297` bytes) built cleanly.
- **Statically / PowerShell verified earlier:**
  - All 168 `url_for()` references across 40 templates mapped cleanly (`0` missing).
  - `models/all-MiniLM-L6-v2/model.onnx` SHA-256 checksum verified (`True`).
  - `backup_resumes.ps1`, `restore_resumes.ps1`, and `maintenance_check.ps1` ran and passed.
  - `.github/workflows/ci.yml`, `cd-prepare.yml`, `docker-compose.yml`, and `pom.xml` validated syntactically.
- **Not executed locally:**
  - `docker compose build/up`, cloud VM deployment, and live standalone MySQL + browser E2E verification could **not** run locally because Docker CLI (`docker`), `.git` remote, and a provisioned cloud/MySQL server target were not run here.

---

## 6. Remaining Issues & Production Readiness Assessment

### Remaining Issues
1. **Docker & Live MySQL Check:** `docker` is not installed locally, so container build/up and live external MySQL smoke test must be verified on a Docker/MySQL host (`deploy_prod.ps1`).
2. **Legacy Plaintext Accounts:** Any pre-existing unhashed rows in MySQL should be reset before deploying with `ALLOW_LEGACY_PLAINTEXT=false`.
3. **Inline CSP:** Templates still use inline CSS/JS blocks (`'unsafe-inline'` in CSP).
4. **In-Memory Rate Limiter:** `SecurityRateLimitFilter` is per-JVM (use Nginx/Redis rate limiting if horizontally scaling).

### Production Readiness Assessment
**Status: Application Build, Automated Tests & Real ONNX SBERT Verified Locally — Ready for Docker / Live MySQL Staging Verification.**  
Code, security hardening, performance optimizations, monitoring, Docker, CI/CD, and documentation are in place, `60/60` automated tests pass (including MockMvc E2E + real ONNX SBERT inference), and the executable JAR is built. Final production sign-off requires running `docker compose up -d --build` (or `scripts/deploy_prod.ps1`) and verifying the live MySQL + browser E2E + DB backup drills on the target server.
