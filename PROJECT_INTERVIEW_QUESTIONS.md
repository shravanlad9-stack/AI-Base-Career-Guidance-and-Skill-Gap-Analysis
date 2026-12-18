# Technical Interview Questions & Answers (Java Developer Prep)

All answers below are grounded in your actual Spring Boot codebase so you can explain exact implementation decisions to Java interviewers.

---

### 1. Java & Object-Oriented Design
**Q1. How did you structure your Java project?**  
Into clean layered packages under `com.career`: `controller` (HTTP routes), `service` (resume, upload, profile, skill extraction/persistence), `matching` (rule + ONNX SBERT matching, skill gap, roadmap), `nlp` (parser, regex extractor, normalizer), `repository` (7 JPA interfaces + `SqlAccess`), `entity`, `security`, `monitoring`, `config`, and `util`.

**Q2. Give an example of polymorphism and thread safety in your project.**  
- **Polymorphism:** `CredentialPasswordEncoder implements PasswordEncoder` provides one `matches()` contract while supporting BCrypt, Werkzeug `scrypt`, and `PBKDF2`.  
- **Thread safety:** `OnnxSbertService` shares one `OrtSession` across concurrent user requests, uses `ConcurrentHashMap` for bounded embedding caching, and uses `AtomicLong` counters for inference metrics.

---

### 2. Spring Boot & REST APIs
**Q3. How does Spring Boot handle errors across browser pages and REST APIs?**  
`GlobalErrorHandler` (`@ControllerAdvice` + `ErrorController`) checks whether the request targets `/api/**` or sends `Accept: application/json`. API clients receive structured JSON (`{"success": false, "status": ..., "error": ...}`) without stack traces, while browser users get `403.html`, `404.html`, or `500.html`.

**Q4. Why did you use Jinjava instead of Thymeleaf?**  
The existing frontend templates from the Flask version used Jinja2 syntax (`url_for`, `extends`). `FlaskTemplateRenderer` uses Jinjava with auto-escaping, caches rewritten templates in a `ConcurrentHashMap`, maps `url_for()` endpoints to Spring MVC routes, and injects CSRF tokens automatically.

---

### 3. MySQL, Hibernate & JPA
**Q5. Why do you combine Spring Data JPA with `JdbcTemplate` (`SqlAccess`)?**  
JPA handles clean CRUD on core entities (`users`, `resumes`, `skills`, `user_skills`, `careers`, `career_skills`), while `SqlAccess` executes parameterized multi-table `JOIN`s, `COUNT` aggregates, and `batchUpdate` upserts across all 24 tables without mapping 24 entity classes.

**Q6. What SQL performance bottleneck did you find and fix?**  
`CareerMatchingService.evaluate()` originally ran an `N+1` loop querying `career_skills` once per active career and running individual `INSERT ... ON DUPLICATE KEY UPDATE` calls. I replaced it with a single `allActiveCareerSkills()` bulk query grouped by `career_id` in Java and a single `SqlAccess.batchUpdate(...)`, plus composite indexes (`002_performance_indexes.sql`).

---

### 4. Spring Security
**Q7. How do you protect passwords, sessions, and admin endpoints?**  
- New passwords use `BCryptPasswordEncoder(12)`; legacy Werkzeug `scrypt`/`PBKDF2` hashes upgrade to BCrypt on login (`DatabaseUserDetailsService.updatePassword`); plaintext fallback is disabled in production (`ALLOW_LEGACY_PLAINTEXT=false`).  
- `/admin/**`, `/api/admin/**`, and `/actuator/**` (except `/actuator/health/**`) require `ROLE_ADMIN`.  
- Student controllers resolve `userId` strictly from `Authentication`, preventing IDOR (Insecure Direct Object Reference).  
- `SecurityRateLimitFilter` limits `POST /login`, `/register`, and `/resume/upload` per IP, and `SecurityConfiguration` sets CSRF, CSP, Referrer-Policy, and Permissions-Policy headers.

---

### 5. Resume Processing & NLP
**Q8. How do you validate uploaded resumes against malicious files?**  
`ResumeUploadService` checks non-empty bytes, enforces the 5 MiB size limit, checks `.pdf`/`.docx` extensions, validates magic bytes (`%PDF` / `PK\x03\x04`), strips unsafe filename characters, prepends a UUID, verifies `destination.startsWith(realRoot)` against path traversal, and sandboxes inline PDF previews (`Content-Security-Policy: sandbox`, `X-Content-Type-Options: nosniff`).

**Q9. How does NLP skill extraction work in Java?**  
`PdfProcessingService` (PDFBox) and `DocxProcessingService` (Apache POI) extract text, `ResumeParser` applies `NFKC` Unicode cleanup, `SkillExtractor` runs cached boundary-aware regexes (`Pattern`) over `CuratedSkillVocabulary` + MySQL `skills` (avoiding substring collisions like `Java` inside `JavaScript`), and `SkillNormalizer` maps aliases to canonical names. *(Note: Apache OpenNLP is not used.)*

---

### 6. SBERT, ONNX Runtime, Cosine Similarity, Rule Matching, Gap & Roadmap
**Q10. How do you run SBERT inside Java without a Python server?**  
`OnnxSbertService` loads the pinned `all-MiniLM-L6-v2` ONNX model (`model.onnx`) and `vocab.txt` using Microsoft's `onnxruntime` Java library, tokenizes up to 256 WordPiece tokens, executes `OrtSession.run(...)`, applies attention-masked mean pooling, and L2-normalizes the 384-dimensional vector.

**Q11. How do Rule-Based Matching and SBERT work together?**  
Rule matching scores `80%` required skills + `20%` preferred skills. When SBERT is available, `CareerMatchingService` computes cosine similarity between candidate and career embeddings and blends `70% * RuleScore + 30% * (CosineSimilarity * 100)`. If the model is absent, it falls back transparently to `100%` rule-based scoring.

**Q12. How do Skill Gap Analysis and Learning Roadmaps work?**  
`SkillGapService` maps user and required skill levels to `0..4`, classifies `Matched`/`Partial`/`Missing`, and prioritizes gaps by `importance * (1 - proficiency) * severityMultiplier`. `RoadmapService` enriches deficient skills with `learning_knowledge_base.json` and `learning_resources`, sorts them topologically across 4 stages, and preserves user completion progress.

---

### 7. Docker, GitHub Actions & Testing
**Q13. How did you containerize the app and protect database data?**  
Using a multi-stage `Dockerfile` (non-root user `careerai`) and `docker-compose.yml` running `app` and `db` (`mysql:8.0`) on a private `careerai-net` bridge network with persistent `mysql_data` and `uploads_data` volumes (`schema.sql` runs only on initial empty-volume creation, and `down -v` is avoided).

**Q14. What does your GitHub Actions CI pipeline do?**  
`.github/workflows/ci.yml` runs on push/PR to `main` and manual dispatch: sets up JDK 25 + Maven cache, compiles code, validates `database/schema.sql` + migrations on an ephemeral MySQL 8 container, caches & SHA-256-verifies the SBERT model, runs `mvn -B verify` (JUnit/MockMvc/H2/ONNX SBERT + JaCoCo coverage), packages the JAR, uploads artifacts, and verifies `docker build`.

**Q15. How did you test the application?**  
With JUnit 5 + Mockito unit tests, `@DataJpaTest` repository tests, `CareerWorkflowMockMvcTest` (`@SpringBootTest` + `@AutoConfigureMockMvc` + Spring Security Test on H2 `MODE=MySQL`), and `OnnxSbertIntegrationTest` for real ONNX inference, with JaCoCo (`0.8.14`) configured for code coverage.
