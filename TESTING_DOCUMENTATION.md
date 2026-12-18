# Testing Documentation

**Project:** AI-Based Career Guidance and Skill Gap Analysis System Using Machine Learning  
**Test Frameworks:** JUnit 5, Mockito, Spring Boot Test, MockMvc, Spring Security Test (`6.5.11`), H2 (`MODE=MySQL`), JaCoCo (`0.8.14`)

---

## 1. Execution Status & Evidence Boundary

| Check | Outcome | Date / Notes |
|---|---|---|
| **Baseline Java Suite (`mvn clean install`)** | **40 tests / 16 suites passed** (0 failures, 0 errors, 0 skipped) | Recorded `2026-12-03` in [TEST_REPORT.md](file:///d:/Recharch%20Project/TEST_REPORT.md) (predates monitoring, security, performance, and new test additions). |
| **Current `mvn -B clean verify` (JDK 25 + Maven 3.9.9)** | **61 tests / 26 suites passed** (0 failures, 0 errors, 0 skipped) | Executed on local user-space JDK `25.0.5.1+2` + Maven `3.9.9` after all fixes (`target/career-guidance-system-1.0.0.jar` built, `134,074,197` bytes). |
| **`OnnxSbertIntegrationTest` (Real ONNX SBERT)** | **Passed** | Loaded `models/all-MiniLM-L6-v2/model.onnx` & `vocab.txt`, verified 384-d embeddings, semantic ranking, metrics, and `reload()`. |
| **Template `url_for()` Route Integrity Check** | **Passed (`168` calls, `0` unmapped)** | Verified via Python scan across all 40 HTML templates in `src/main/resources/templates/`. |
| **Resume Backup, Deduplication & Recovery Scripts** | **Passed (`106` files backed up, deduplicated, and restored)** | Tested in isolated `scratch/` directories (`uploads/resumes` untouched). |
| **Workflow & Compose YAML / POM XML Syntax** | **Passed** | Verified via Python `yaml.safe_load` and `xml.etree.ElementTree.parse`. |
| **SBERT Model SHA-256 Checksum** | **Passed** | `models/all-MiniLM-L6-v2/model.onnx` matches pinned SHA-256 `6fd5d72fe4589f189f8ebc006442dbb529bb7ce38f8082112682524616046452`. |
| **Python NLP Reference Comparison** | **Executed** | Verified `ml/skill_extractor.py` and `ml/skill_normalizer.py` outputs for parity comparison. |

---

## 2. Test Suite Inventory

### Unit Tests
- **Authentication & Security:** `AuthControllerTest`, `CredentialPasswordEncoderTest`, `SecurityRateLimitFilterTest`, `SecurityAuditListenerTest`
- **Resume & NLP:** `ResumeUploadServiceTest`, `ResumeProcessingServiceTest`, `ResumeServiceTest`, `ResumeControllerTest`, `SkillExtractorTest`, `SkillNormalizerTest`, `SkillPersistenceServiceTest`
- **Matching, Gap & Roadmap:** `CareerMatchingServiceTest`, `SkillGapServiceTest`, `RoadmapServiceTest`, `SkillGapAndRoadmapServiceTest`, `OnnxSbertServiceTest`
- **Dashboard, Monitoring, Errors & Templates:** `HomeControllerTest`, `HealthControllerTest`, `SbertHealthIndicatorTest`, `GlobalErrorHandlerTest`, `FlaskTemplateRendererTest`

### Integration, Database, Security & SBERT Tests
- `ResumeRepositoryIntegrationTest`: `@DataJpaTest` against H2 `MODE=MySQL` verifying owner-scoped resume persistence.
- `ResumeNlpWorkflowIntegrationTest`: PDF/DOCX upload → extraction → NLP skill normalization → DB persistence isolation.
- `OnnxSbertIntegrationTest`: Real ONNX Runtime loading of `models/all-MiniLM-L6-v2/model.onnx` and `vocab.txt`, 384-d embeddings, semantic similarity ranking, metrics, and `reload()`.
- `CareerWorkflowMockMvcTest`: Full `@SpringBootTest` + `@AutoConfigureMockMvc` + Spring Security Test + H2 (`test-schema.sql`) workflow testing registration, CSRF, login, PDF upload, matching, gap, roadmap, dashboard, `/admin` `403`, SQLi safety, `/health`, and `/api/admin/users/{id}` hash omission.

---

## 3. Code Coverage (JaCoCo)

[pom.xml](file:///d:/Recharch%20Project/pom.xml) configures `jacoco-maven-plugin` `0.8.14` (`prepare-agent` + `report` in `verify`).  
**Latest observed coverage (`mvn -B clean verify`, 71 classes analyzed in `target/site/jacoco/jacoco.csv`):**
- **Instruction Coverage:** **64.01%** (`15,489` covered / `8,708` missed)
- **Line Coverage:** **76.17%** (`1,895` covered / `593` missed)
- **Method Coverage:** **60.91%** (`402` covered / `258` missed)
- **Branch Coverage:** **49.38%** (`869` covered / `891` missed)
- Report generated at `target/site/jacoco/index.html`.

---

## 4. Commands to Execute Complete Testing

```powershell
mvn clean test
mvn verify
mvn clean package
```
Inspect results at `target/surefire-reports/` and open `target/site/jacoco/index.html`. See [AUTOMATED_TESTING_REPORT.md](file:///d:/Recharch%20Project/AUTOMATED_TESTING_REPORT.md) for full details.
