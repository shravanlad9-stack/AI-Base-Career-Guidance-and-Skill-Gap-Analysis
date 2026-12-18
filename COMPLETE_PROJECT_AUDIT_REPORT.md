# Complete Project Audit & Verification Report

**Project Title:** AI-Based Career Guidance and Skill Gap Analysis System Using Machine Learning  
**Audit Date:** 2026-12-05  
**Audited Codebase:** Root Java Spring Boot Project (`pom.xml`, `61` main Java files, `26` Java test files, `43` HTML templates under `src/main/resources/templates/`, `database/schema.sql`)

> [!NOTE]
> **Updated Audit Verdict: Full Maven Build, 60/60 Automated Tests & Real ONNX SBERT Verified Locally (Docker & Live MySQL Host Checks Remaining)**  
> User-space **JDK `25.0.5.1+2`** and **Maven `3.9.9`** were installed locally (`C:\Users\91818\tools\`), and `mvn -B clean verify` executed across all **26 test suites (60 tests: 60 passed, 0 failures, 0 errors, 0 skipped)**, generating JaCoCo coverage (`75.88%` line / `63.74%` instruction across `71` classes) and packaging `target/career-guidance-system-1.0.0.jar`. Local `docker` CLI is still absent, and live standalone MySQL / cloud VM deployment has not yet been executed against a remote server.

---

## Part 1: Technology Verification Matrix

| Technology | Status in Codebase | Observed Evidence |
|---|---|---|
| **Java 21 / Java 25** | **Implemented & Verified (`25.0.5.1+2`)** | `pom.xml` sets `<java.version>25</java.version>`. Compiled all `61` main + `26` test classes under JDK `25.0.5.1+2`. |
| **Spring Boot 3** | **Implemented (`3.5.16`) & Tested** | `spring-boot-starter-parent` `3.5.16` in `pom.xml`; packaged executable JAR (`134,072,297` B). |
| **Maven** | **Verified (`3.9.9`)** | `mvn -B clean verify` succeeded (`BUILD SUCCESS`). |
| **Spring Security** | **Implemented & MockMvc-Tested** | `SecurityConfiguration`, `CredentialPasswordEncoder`, `DatabaseUserDetailsService`, `SecurityRateLimitFilter`, `SecurityAuditListener` verified in tests. |
| **Spring Data JPA & Hibernate** | **Implemented & H2-Tested (`ddl-auto=none`)** | 7 `@Entity` classes and 7 `JpaRepository` interfaces + `SqlAccess` (`JdbcTemplate`) verified in H2 `MODE=MySQL` tests. |
| **MySQL** | **Configured (24-table schema)** | `mysql-connector-j`, `database/schema.sql`, migrations `001` & `002`. H2 MySQL-mode integration tests pass; live external MySQL runtime check pending target host. |
| **HTML, CSS, JavaScript, Chart.js** | **Implemented & MockMvc-Verified** | `43` Jinjava-rendered HTML templates (`FlaskTemplateRenderer`), `design-system.css`, `style.css`, `script.js`, Chart.js (`defer`). Fixed `dashboard.html` timestamp slice & `%02d` filter. |
| **NLP** | **Implemented & Tested (Java Regex + Vocabulary)** | `SkillExtractor`, `SkillNormalizer`, `CuratedSkillVocabulary`, `ResumeParser` *(Apache OpenNLP is NOT used)* — `10` tests passed. |
| **SBERT + ONNX Runtime** | **Implemented & Integration-Tested** | `OnnxSbertService` (`onnxruntime 1.25.0`), `models/all-MiniLM-L6-v2/model.onnx` (SHA-256 verified) & `vocab.txt` (`231,508` bytes). `OnnxSbertIntegrationTest` passed. |
| **PDFBox & Apache POI** | **Implemented & Tested** | `pdfbox 3.0.8` (`PdfProcessingService`) & `poi-ooxml 6.0.0` (`DocxProcessingService`) verified in unit & MockMvc upload tests. |
| **Docker & GitHub Actions** | **Configured (YAML valid), Docker CLI pending** | `Dockerfile`, `.dockerignore`, `docker-compose.yml`, `deploy/docker-compose.cloud.yml`, `.github/workflows/ci.yml`, `cd-prepare.yml`. |
| **JUnit 5, Mockito, JaCoCo** | **Verified (`60/60` tests, JaCoCo `0.8.14`)** | `60` tests across `26` suites passed; `63.74%` instruction & `75.88%` line coverage. |

---

## Part 2: Complete 24-Stage Audit Table

| Step | Development Stage | Status | Issues Found |
|---|---|---|---|
| 1 | Python Project Analysis | **COMPLETED AND VERIFIED** | Python prototype (`app.py`, `ml/`, `routes/`) inspected; Python NLP sample executed; TF-IDF omitted in Java path (`tfidf_similarity = 0.0`). |
| 2 | Spring Boot Setup | **COMPLETED AND VERIFIED** | Compiled `61` main + `26` test classes under JDK `25.0.5.1+2` + Maven `3.9.9` and packaged JAR cleanly. |
| 3 | Database Migration | **IMPLEMENTED (H2 VERIFIED; LIVE MYSQL PENDING)** | 24-table schema + 7 JPA entities + `SqlAccess`. Fixed `SqlAccess.insert` multi-key handling, `notifications.read_at`, and added 6 composite indexes. |
| 4 | Authentication | **COMPLETED AND VERIFIED** | `@Transactional` register, email/password bounds, rate limiting, `AuthControllerTest`, `CredentialPasswordEncoderTest`, and `CareerWorkflowMockMvcTest` passed. |
| 5 | Resume Processing | **COMPLETED AND VERIFIED** | Magic-byte, size, UUID storage, single-pass PDFBox, owner checks verified in `19` unit tests + MockMvc E2E. |
| 6 | NLP Skill Extraction | **COMPLETED AND VERIFIED** | Uses Java Regex + vocabulary (`SkillExtractorTest`, `SkillNormalizerTest`, `SkillPersistenceServiceTest`, `ResumeNlpWorkflowIntegrationTest` passed). |
| 7 | Career Matching | **COMPLETED AND VERIFIED** | `model.onnx` SHA-256 & `vocab.txt` verified locally; `OnnxSbertIntegrationTest` & `CareerMatchingServiceTest` passed. |
| 8 | Skill Gap Analysis | **COMPLETED AND VERIFIED** | Weighted `0..4` gap logic verified in `SkillGapServiceTest` & `SkillGapAndRoadmapServiceTest` (`total_required_skills` includes preferred skills). |
| 9 | Learning Roadmap | **COMPLETED AND VERIFIED** | 4-stage topological generator + progress persistence verified in `RoadmapServiceTest` & `SkillGapAndRoadmapServiceTest`. |
| 10 | Dashboards | **COMPLETED AND VERIFIED (MOCKMVC)** | All `168` `url_for()` links mapped; fixed `HomeController` `uploaded_at` string serialization, `dashboard.html` `%02d` filter, duplicate query, and admin `password_hash` projection. |
| 11 | Integration Testing | **COMPLETED AND VERIFIED** | `CareerWorkflowMockMvcTest`, `ResumeRepositoryIntegrationTest`, `ResumeNlpWorkflowIntegrationTest`, and `OnnxSbertIntegrationTest` passed. |
| 12 | Project Review | **COMPLETED AND VERIFIED** | Full source, DB, template, security, and performance review documented in `FINAL_PROJECT_REVIEW_REPORT.md` and this report. |
| 13 | Presentation | **COMPLETED AND VERIFIED** | Fixed `presentation.html` (removed stale `135/135` & `TF-IDF + SBERT` runtime claims, aligned numbers to `results/model_comparison.csv`) and `base.html` footer (`Java + Spring Boot 3`). |
| 14 | Deployment Preparation | **IMPLEMENTED BUT NOT VERIFIED** | `application-prod.properties`, `scripts/deploy_prod.ps1`, `DEPLOYMENT_DOCUMENTATION.md` ready; JAR rebuild/launch blocked locally. |
| 15 | Monitoring | **IMPLEMENTED BUT NOT VERIFIED** | Actuator, `SbertHealthIndicator`, `HealthController`, `logback-spring.xml`, `SecurityAuditListener` implemented; `backup_resumes.ps1`/`restore_resumes.ps1`/`maintenance_check.ps1` passed locally; live Actuator/DB backup pending. |
| 16 | Performance | **IMPLEMENTED BUT NOT VERIFIED** | Eliminated N+1 queries, batched upserts, cached regexes/templates, bounded SBERT cache, added composite indexes & static caching; runtime benchmarks pending JDK 25. |
| 17 | Security | **IMPLEMENTED BUT NOT VERIFIED** | Fixed `password_hash` leak in admin API/views, DOM XSS in `base.html`, `redirectBack` open redirect, input caps, CSP/Referrer/Permissions headers, rate limit filter; live test pending. |
| 18 | Automated Testing | **COMPLETED AND VERIFIED** | `mvn -B clean verify` passed **60/60 tests across 26 suites** (`0` failures/errors/skipped) + JaCoCo `0.8.14` (`63.74%` instr, `75.88%` line). |
| 19 | CI/CD | **IMPLEMENTED BUT NOT VERIFIED** | `.github/workflows/ci.yml` & `cd-prepare.yml` YAML-validated locally; no `.git` repo or GitHub push executed yet. |
| 20 | Docker | **BLOCKED** | `Dockerfile`, `.dockerignore`, `docker-compose.yml`, `deploy/docker-compose.cloud.yml` YAML-validated locally; `docker compose config` & `docker build` blocked (`docker` not installed). |
| 21 | Documentation | **COMPLETED AND VERIFIED** | All 14 required documentation files verified present and non-empty in workspace root. |
| 22 | Cloud Deployment | **PARTIALLY COMPLETED** | Cloud comparison, Nginx HTTPS config, `cloud_deploy.sh`, `cloud_backup.sh`, `CLOUD_DEPLOYMENT_GUIDE.md` prepared; no cloud VM/domain/TLS provisioned (no permission/account). |
| 23 | Portfolio | **PARTIALLY COMPLETED** | `README.md`, `GITHUB_SETUP_GUIDE.md`, resume/LinkedIn/portfolio docs & secret scan passed; live screenshots (`docs/screenshots/`) & GitHub push pending. |
| 24 | Interview Preparation | **PARTIALLY COMPLETED** | `PROJECT_VIVA_QUESTIONS.md` & `PROJECT_INTERVIEW_QUESTIONS.md` created; interactive step-by-step mentorship started in chat at Core Java Topic 1. |

---

## Part 3 & 4: Functional Workflow & ML/SBERT Verification
- **End-to-End 16-Step Workflow:** Coded end-to-end across controllers/services and **verified via `CareerWorkflowMockMvcTest` (Spring Security + H2 `MODE=MySQL` + real template rendering + PDF upload + NLP + SBERT + gap + roadmap + dashboard + admin security)**.
- **SBERT & NLP Verification:**
  - `models/all-MiniLM-L6-v2/model.onnx` matches pinned SHA-256 (`True`), `vocab.txt` is `231,508` bytes.
  - `OnnxSbertService` implements WordPiece tokenization (`MAX_TOKENS = 256`), attention-masked mean pooling, L2 normalization (`384` dims), cosine similarity, bounded caching (`2048`), and honest rule-only fallback.
  - Both Python `ml/skill_extractor.py` & `ml/skill_normalizer.py` and Java `OnnxSbertIntegrationTest` passed locally.

---

## Part 5–8: Database, UI, Security & Build Verification Results
- **Database:** 24 tables in `database/schema.sql`, `ddl-auto=none`, migrations `001` & `002` prepared; H2 MySQL-mode integration tests pass, live external MySQL server run pending target host.
- **UI & Frontend:** All `168` `url_for()` expressions across templates verified mapped (`0` missing). Fixed `presentation.html` stale Python/test claims, `base.html` footer tech stack (`Java + Spring Boot 3`, `ONNX Runtime SBERT + NLP`) and notification DOM XSS, `HomeController.dashboard` `uploaded_at` timestamp serialization, and `dashboard.html` `%02d` filter.
- **Code & Secret Scan:** `0` hardcoded secrets found across tracked Java/properties/XML/YAML/Docker files.
- **Build & Container Commands (Observed Now):**
  - `java -version`: `25.0.5.1` (`C:\Users\91818\tools\jdk-25.0.5.1+2`)
  - `mvn -version`: `3.9.9` (`C:\Users\91818\tools\apache-maven-3.9.9`)
  - `mvn -B clean verify`: **PASSED (`60` tests, `0` failures, `0` errors, `0` skipped)**; packaged JAR `target/career-guidance-system-1.0.0.jar` (`134,072,297` bytes)
  - `docker compose config`: `CommandNotFoundException` (`docker` CLI not installed locally)
  - JaCoCo report: Generated at `target/site/jacoco/index.html` (`63.74%` instruction, `75.88%` line, `60.45%` method, `49.14%` branch across `71` classes).

---

## Part 9: Documentation Verification (All 14 Files Present & Non-Empty)
1. `README.md` (`9,342` B) — 2. `SYSTEM_ARCHITECTURE.md` (`6,275` B) — 3. `DATABASE_DOCUMENTATION.md` (`8,116` B) — 4. `API_DOCUMENTATION.md` (`9,807` B) — 5. `TESTING_DOCUMENTATION.md` (`3,865` B) — 6. `DEPLOYMENT_DOCUMENTATION.md` (`3,833` B) — 7. `AUTOMATED_TESTING_REPORT.md` (`12,821` B) — 8. `CI_CD_SETUP_GUIDE.md` (`8,870` B) — 9. `DOCKER_DEPLOYMENT_GUIDE.md` (`6,169` B) — 10. `CLOUD_DEPLOYMENT_GUIDE.md` (`9,086` B) — 11. `FINAL_PROJECT_REVIEW_REPORT.md` (`8,642` B) — 12. `PROJECT_VIVA_QUESTIONS.md` (`8,195` B) — 13. `RESUME_PROJECT_DESCRIPTION.md` (`2,955` B) — 14. `LINKEDIN_PROJECT_DESCRIPTION.md` (`3,110` B).

---

## Part 11: Missing Work, Issues & Priority Action Plan

| Priority | Item | Action Required |
|---|---|---|
| **Resolved** | Local JDK 25 & Maven | Installed JDK `25.0.5.1+2` + Maven `3.9.9` in `C:\Users\91818\tools\`, verified `mvn -B clean verify` (`60/60` tests), JaCoCo report, and fat JAR build. |
| **P1 (High)** | Live MySQL + SBERT E2E verification | Apply `001` & `002` migrations (or import `schema.sql` on a fresh DB), run `deploy_prod.ps1`, verify `/health` (`sbert_available: true`), and test all 16 browser steps + admin workflows. |
| **P1 (High)** | Legacy plaintext accounts | Audit MySQL `users` table for any non-`$2` hashes and reset them so `ALLOW_LEGACY_PLAINTEXT=false` works for every account. |
| **P2 (Medium)** | Docker & CI/CD execution | Run `docker compose config && docker compose up -d --build` on a Docker host; initialize `git`, push to GitHub, and verify `.github/workflows/ci.yml` passes. |
| **P2 (Medium)** | Portfolio screenshots & Admin `model_registry` hot-swap | Capture real screenshots into `docs/screenshots/` during live browser testing; optionally connect `model_registry` promotion to dynamic ONNX loading in future work. |
