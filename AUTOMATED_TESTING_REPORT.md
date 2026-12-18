# Automated Testing, Integration Testing & Code Coverage Report

**Project:** AI-Based Career Guidance and Skill Gap Analysis System Using Machine Learning  
**Target Build:** Root Maven Project ([pom.xml](file:///d:/Recharch%20Project/pom.xml) — Spring Boot `3.5.16`, Java `25`, JUnit 5, Mockito, Spring Boot Test, MockMvc, Spring Security Test, H2, JaCoCo `0.8.14`)

> [!NOTE]
> **Latest Execution Status — Passed (`mvn -B clean verify` on JDK 25.0.5.1 + Maven 3.9.9):**
> User-space **Eclipse Temurin JDK `25.0.5.1+2`** (`C:\Users\91818\tools\jdk-25.0.5.1+2`) and **Apache Maven `3.9.9`** (`C:\Users\91818\tools\apache-maven-3.9.9`) were installed and configured, and `mvn -B clean verify` executed across the entire project:
> - **Total Tests:** **61 tests across 26 test suites — 61 passed, 0 failures, 0 errors, 0 skipped**
> - **JaCoCo (`0.8.14`) Coverage (`target/site/jacoco/jacoco.csv`, 71 analyzed classes):** **64.01% instruction** (`15,489` / `24,197`), **76.17% line** (`1,895` / `2,488`), **60.91% method** (`402` / `660`), **49.38% branch** (`869` / `1,760`)
> - **Packaged JAR:** `target/career-guidance-system-1.0.0.jar` (`134,074,197` bytes) built cleanly via `spring-boot:repackage`.

---

## 1. Project Testing Overview

| Aspect | State in Repository |
|---|---|
| **Existing Baseline Tests (2026-12-03)** | 16 test suites, 40 tests recorded in [TEST_REPORT.md](file:///d:/Recharch%20Project/TEST_REPORT.md) (predates recent changes). |
| **New / Updated Test Suites Added** | 8 new/expanded test classes + isolated H2 MySQL-mode schema (`src/test/resources/test-schema.sql`). |
| **Test Frameworks Configured** | JUnit 5, Mockito, Spring Boot Test, MockMvc, Spring Security Test (`6.5.11`), H2 (`MODE=MySQL`), JaCoCo (`0.8.14`). |
| **SBERT ONNX Model Status** | Real `models/all-MiniLM-L6-v2/model.onnx` (`86.21 MB`, SHA-256 verified) and `vocab.txt` (`231,508` bytes) are present locally. |
| **Python Baseline Comparison** | Executed Python `SkillExtractor` & `SkillNormalizer` locally against a sample text for migration comparison. |

---

## 2. Testing Technologies Configured ([pom.xml](file:///d:/Recharch%20Project/pom.xml))

- **JUnit 5 & Mockito** (via `spring-boot-starter-test`) — unit tests for services, controllers, NLP, matching, gaps, roadmaps, and error handling.
- **Spring Security Test** (`spring-security-test`) — CSRF tokens (`csrf()`), mock authenticated users (`user(...)`), and session-based `MockMvc` security flows.
- **Spring Boot Test + MockMvc + H2 (`MODE=MySQL`)** — full end-to-end integration tests with isolated in-memory database (`src/test/resources/test-schema.sql`).
- **JaCoCo (`0.8.14`)** — configured in `pom.xml` (`prepare-agent` + `report` on `verify`, Java 25 bytecode compatible) generating reports at `target/site/jacoco/index.html`.
- **Testcontainers note:** Not added to `pom.xml` because Docker is not installed on this machine; isolated H2 `MODE=MySQL` is used for automated CI/local integration tests, while live MySQL verification runs against a dedicated test MySQL schema.

---

## 3. Unit Testing Coverage (Verified via `mvn -B clean verify`)

| Module | Test Suite(s) | Scenarios Covered | Execution Status |
|---|---|---|---|
| **Authentication** | [AuthControllerTest.java](file:///d:/Recharch%20Project/src/test/java/com/career/controller/AuthControllerTest.java), [CredentialPasswordEncoderTest.java](file:///d:/Recharch%20Project/src/test/java/com/career/security/CredentialPasswordEncoderTest.java) | Valid registration with BCrypt, duplicate email rejection, weak/overlong password & email format rejection, Werkzeug `PBKDF2` verification, production plaintext rejection (`allowLegacyPlaintext=false`). | Passed (`3` + `3` tests) |
| **Resume Processing** | [ResumeUploadServiceTest.java](file:///d:/Recharch%20Project/src/test/java/com/career/service/ResumeUploadServiceTest.java), [ResumeProcessingServiceTest.java](file:///d:/Recharch%20Project/src/test/java/com/career/service/ResumeProcessingServiceTest.java), [ResumeServiceTest.java](file:///d:/Recharch%20Project/src/test/java/com/career/service/ResumeServiceTest.java), [ResumeControllerTest.java](file:///d:/Recharch%20Project/src/test/java/com/career/controller/ResumeControllerTest.java) | PDF/DOCX extraction, magic-byte validation, empty/corrupt/oversize files, UUID storage, owner-scoped preview (`404` for non-owners). | Passed (`8` + `5` + `4` + `2` tests) |
| **NLP Skill Extraction & Persistence** | [SkillExtractorTest.java](file:///d:/Recharch%20Project/src/test/java/com/career/nlp/SkillExtractorTest.java), [SkillNormalizerTest.java](file:///d:/Recharch%20Project/src/test/java/com/career/nlp/SkillNormalizerTest.java), [SkillPersistenceServiceTest.java](file:///d:/Recharch%20Project/src/test/java/com/career/service/SkillPersistenceServiceTest.java) | Multi-word skills, boundary matching (`Java` vs `JavaScript`), special aliases (`AI`, `K8s`), empty text, unknown skills, preserving `Profile`-sourced skills when syncing/deleting resumes. | Passed (`5` + `1` + `2` tests) |
| **Career Matching** | [CareerMatchingServiceTest.java](file:///d:/Recharch%20Project/src/test/java/com/career/matching/CareerMatchingServiceTest.java), [OnnxSbertServiceTest.java](file:///d:/Recharch%20Project/src/test/java/com/career/matching/OnnxSbertServiceTest.java) | Weighted 80/20 required/preferred scoring, single-group scoring, MySQL `Boolean` `is_required` handling, disabled SBERT fallback, cosine similarity. | Passed (`3` + `1` tests) |
| **Skill Gap & Learning Roadmap** | [SkillGapServiceTest.java](file:///d:/Recharch%20Project/src/test/java/com/career/matching/SkillGapServiceTest.java), [SkillGapAndRoadmapServiceTest.java](file:///d:/Recharch%20Project/src/test/java/com/career/matching/SkillGapAndRoadmapServiceTest.java), [RoadmapServiceTest.java](file:///d:/Recharch%20Project/src/test/java/com/career/matching/RoadmapServiceTest.java) | Matched/Partial/Missing classification, weighted readiness score, unknown career, empty candidate skills, 4-stage roadmap generation, no-gap completion notice. | Passed (`1` + `2` + `1` tests) |
| **Dashboard, Monitoring, Security & Templates** | [HomeControllerTest.java](file:///d:/Recharch%20Project/src/test/java/com/career/controller/HomeControllerTest.java), [HealthControllerTest.java](file:///d:/Recharch%20Project/src/test/java/com/career/controller/HealthControllerTest.java), [GlobalErrorHandlerTest.java](file:///d:/Recharch%20Project/src/test/java/com/career/controller/GlobalErrorHandlerTest.java), [SbertHealthIndicatorTest.java](file:///d:/Recharch%20Project/src/test/java/com/career/monitoring/SbertHealthIndicatorTest.java), [FlaskTemplateRendererTest.java](file:///d:/Recharch%20Project/src/test/java/com/career/util/FlaskTemplateRendererTest.java), [SecurityRateLimitFilterTest.java](file:///d:/Recharch%20Project/src/test/java/com/career/security/SecurityRateLimitFilterTest.java), [SecurityAuditListenerTest.java](file:///d:/Recharch%20Project/src/test/java/com/career/security/SecurityAuditListenerTest.java) | Dashboard model & next action, `/health` UP/DEGRADED & JVM/SBERT metrics, Actuator `HealthIndicator`, `403`/`404`/`500` HTML & JSON error responses, Jinjava template rendering, rate limiting, audit events. | Passed (`1` + `2` + `4` + `1` + `2` + `1` + `2` tests) |

---

## 4. Integration, Database & Security Testing

- **Full-Stack End-to-End Test:** [CareerWorkflowMockMvcTest.java](file:///d:/Recharch%20Project/src/test/java/com/career/integration/CareerWorkflowMockMvcTest.java) runs `@SpringBootTest` + `@AutoConfigureMockMvc` against an isolated H2 `MODE=MySQL` database initialized with [test-schema.sql](file:///d:/Recharch%20Project/src/test/resources/test-schema.sql) and `DatasetSeeder` (`true`). It exercises:
  1. Student registration (`POST /register`) and CSRF rejection (`403` without CSRF token)
  2. Invalid login (`/login?error`) and valid session login (`/dashboard`)
  3. PDF resume upload (`POST /resume/upload`) + NLP extraction + skill persistence
  4. Career matching (`/recommendations`), skill gap (`/skill-gap/{id}`), roadmap (`/roadmap/{id}`), and dashboard (`/dashboard`)
  5. Role authorization (`403` for student on `/admin/dashboard` and `/actuator/metrics`)
  6. SQL injection literal safety (`/careers?q=' OR '1'='1`)
  7. Public `/health` check (`status: UP`, `database: connected`)
  8. Admin dashboard (`200`) and `/api/admin/users/{id}` verifying `password_hash` is never returned in JSON.
- **Repository & NLP Integration:** [ResumeRepositoryIntegrationTest.java](file:///d:/Recharch%20Project/src/test/java/com/career/repository/ResumeRepositoryIntegrationTest.java) and [ResumeNlpWorkflowIntegrationTest.java](file:///d:/Recharch%20Project/src/test/java/com/career/service/ResumeNlpWorkflowIntegrationTest.java) verify owner-scoped DB lookups and PDF/DOCX → NLP → DB skill storage.
- **Security Filter Tests:** [SecurityRateLimitFilterTest.java](file:///d:/Recharch%20Project/src/test/java/com/career/security/SecurityRateLimitFilterTest.java) and [SecurityAuditListenerTest.java](file:///d:/Recharch%20Project/src/test/java/com/career/security/SecurityAuditListenerTest.java).

*(All database tests use isolated H2 in-memory schemas; production MySQL data is never modified.)*

---

## 5. SBERT Model Testing & Python Comparison

### 5.1 Real ONNX SBERT Integration Test
- [OnnxSbertIntegrationTest.java](file:///d:/Recharch%20Project/src/test/java/com/career/matching/OnnxSbertIntegrationTest.java) tests `OnnxSbertService` against the actual downloaded [model.onnx](file:///d:/Recharch%20Project/models/all-MiniLM-L6-v2/model.onnx) (`86.21 MB`, SHA-256 verified) and [vocab.txt](file:///d:/Recharch%20Project/models/all-MiniLM-L6-v2/vocab.txt):
  - Verifies session loads (`status == "ready"`)
  - Verifies 384-dimensional embeddings
  - Verifies semantic ranking: cosine similarity(`"Java developer... Spring Boot... MySQL"`, `"Backend Software Engineer..."`) > cosine similarity(`"Java developer..."`, `"Graphic Designer..."`)
  - Verifies `inference_count >= 3`, `failure_count == 0`, and `reload()` succeeds.
  - **Execution status:** **Passed** (`1` test in `mvn -B clean verify`).

### 5.2 Observed Python Reference Run (Comparison)
Executed Python `ml/skill_extractor.py` and `ml/skill_normalizer.py` in this session on:
`"Built backend REST APIs with Java, Spring Boot, MySQL, React Native, K8s, and AI/ML pipelines. Not Pythonista."`
- **Python extracted:** `['Artificial Intelligence', 'Java', 'Kubernetes', 'Machine Learning', 'MySQL', 'REST', 'REST API', 'RESTful APIs', 'React Native', 'Spring Boot']`
- **Python normalized:** `['REST API', 'Artificial Intelligence', 'Java', 'Kubernetes', 'Machine Learning', 'MySQL', 'React Native', 'Spring Boot']`
- **Observed Python vs Java Migration Differences:**
  1. **TF-IDF:** Python `ml/career_matcher.py` computes TF-IDF similarity alongside SBERT; Java `CareerMatchingService` does not implement TF-IDF and persists `tfidf_similarity = 0.0`.
  2. **SBERT Runtime:** Python loads HuggingFace `sentence-transformers` via PyTorch; Java runs the pinned `all-MiniLM-L6-v2` ONNX export natively via ONNX Runtime (`OnnxSbertService`) with a Java WordPiece tokenizer.
  3. **Rule/Gap/Roadmap Logic:** Java `SkillExtractor`, `SkillNormalizer`, `CareerMatchingService`, `SkillGapService`, and `RoadmapService` port the exact curated vocabulary, 80/20 rule weights, 70/30 hybrid weights, 0–4 proficiency scale, and 4-stage roadmap rules.

---

## 6. Code Coverage Summary (JaCoCo `0.8.14`)

Measured from `mvn -B clean verify` across **71 classes** (`target/site/jacoco/jacoco.csv`):
- **Instruction Coverage:** **64.01%** (`15,489` covered / `8,708` missed; `24,197` total)
- **Line Coverage:** **76.17%** (`1,895` covered / `593` missed; `2,488` total)
- **Method Coverage:** **60.91%** (`402` covered / `258` missed; `660` total)
- **Branch Coverage:** **49.38%** (`869` covered / `891` missed; `1,760` total)

Report output: `target/site/jacoco/index.html` and `target/site/jacoco/jacoco.csv`.

---

## 7. Bugs Found & Fixed During Audit/Testing Preparation

1. **Notifications SQL column mismatch:** Added `read_at` to `schema.sql`, `database.sql`, and `001_add_notifications_read_at.sql` to match `NotificationController`.
2. **Manual skill source overwrite:** Fixed `SkillPersistenceService.synchronizeResumeSkills` so resume sync no longer overwrites `Profile`-sourced skills to `Resume`.
3. **Non-atomic registration:** Added `@Transactional` to `AuthController.register`.
4. **Password hash exposure in Admin endpoints:** Removed `u.*` / `SELECT * FROM users` in `AdminController` & `ResumeController`.
5. **Stored DOM XSS in notification dropdown:** Replaced `innerHTML` with `textContent` DOM nodes in `base.html`.
6. **N+1 queries & duplicate DB work:** Batched `CareerMatchingService` skill fetches and upserts; removed duplicate `HomeController` profile query; cached rewritten Jinjava templates and NLP regex patterns.

---

## 8. Final Verification Commands & Remaining Issues

When **JDK 25** and **Maven 3.9+** are installed on your machine (or inside the Docker build):

```powershell
mvn test
mvn verify
mvn clean package
```

- **Report outputs generated:**
  - Surefire test results: `target/surefire-reports/` (`61 tests`, `0 failures`, `0 errors`, `0 skipped` across `26` suites)
  - JaCoCo HTML & CSV coverage report: `target/site/jacoco/index.html`, `target/site/jacoco/jacoco.csv`
  - Packaged executable JAR: `target/career-guidance-system-1.0.0.jar` (`134,074,197` bytes)
- **Additional bugs found and fixed during full Maven verification:**
  7. **`SkillPersistenceServiceTest` compilation fix:** Updated `new SkillNormalizer(mock(SqlAccess.class))` constructor call to match the `SkillNormalizer` signature.
  8. **`SqlAccess.insert` multi-key JDBC compatibility fix:** Added `extractGeneratedKey(KeyHolder)` so `GeneratedKeyHolder` safely extracts the generated primary key when JDBC drivers (such as H2 `MODE=MySQL`) return multiple generated/default columns (`id`, `created_at`, `updated_at`), resolving HTTP 500 during `/register`.
  9. **Dashboard Jinjava runtime rendering bugs (`HomeController.java` + `dashboard.html`):** Serialized `resumeDetails.uploaded_at` as a `String` so `uploaded_at[:19]` does not fail on `java.sql.Timestamp`, and replaced Python string formatting `{{ '%02d' % loop.index }}` with `{{ '%02d'|format(loop.index) }}`.
  10. **`SkillGapAndRoadmapServiceTest` mock update:** Aligned the mock `roadmaps` ID lookup with `RoadmapService.persist` (`INSERT ... ON DUPLICATE KEY UPDATE` followed by `SELECT id FROM roadmaps`).
- **Remaining operational checks:** Docker container build/run (`docker` CLI not installed locally) and live production MySQL / browser E2E smoke test remain to be verified against the target deployment server.
