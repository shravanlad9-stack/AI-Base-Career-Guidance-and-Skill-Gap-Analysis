# Project Viva Questions & Simple-English Answers

All answers below describe **only what is actually implemented** in your Java Spring Boot codebase (`src/main/java/com/career/`, `pom.xml`, `database/schema.sql`, `Dockerfile`, `.github/workflows/ci.yml`).

---

### 1. Project Introduction, Problem Statement & Objectives
**Q1. What is your project in simple words?**  
It is a Java Spring Boot web application that helps students upload a PDF or DOCX resume, automatically detects their skills, recommends suitable IT/technical careers using rules + AI semantic matching, shows missing skills, and creates a 4-stage learning roadmap.

**Q2. What problem does it solve?**  
Students often pick jobs without knowing if they meet the requirements, and normal keyword portals miss context. Our system measures both exact skill matches and overall semantic similarity, then tells the student step by step what to learn next.

**Q3. What are the main objectives?**  
1. Securely upload and parse PDF/DOCX resumes.  
2. Extract and normalize technical/soft skills.  
3. Match candidates to careers using Rule-Based + SBERT ONNX scoring.  
4. Identify matched, partial, and missing skills with priority scores.  
5. Generate a personalized 4-stage learning roadmap and track progress.

---

### 2. Java & Spring Boot
**Q4. Which Java and Spring Boot versions does your project use?**  
Root `pom.xml` uses **Spring Boot `3.5.16`** and targets **Java 25** (`<java.version>25</java.version>`, upgraded from Java 21).

**Q5. Why did you migrate from Flask/Python to Spring Boot?**  
Spring Boot provides strong compile-time type safety, built-in Spring Security (CSRF, BCrypt, sessions, role guards), HikariCP database connection pooling, JPA repositories, and single-JAR / Docker deployment while keeping the existing MySQL schema and HTML templates.

**Q6. How do you render the existing Flask HTML templates in Java?**  
`FlaskTemplateRenderer` uses **Jinjava (`2.8.4`)** to render Jinja HTML templates, rewrites `url_for()` links to Spring Boot URLs, caches rewritten templates in a `ConcurrentHashMap`, and injects CSRF tokens automatically.

---

### 3. MySQL, Hibernate & JPA
**Q7. How does the application connect to MySQL?**  
It connects via `mysql-connector-j` and HikariCP using environment variables (`DB_URL`/`DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER`, `DB_PASSWORD`) configured in `application.properties` and `application-prod.properties`.

**Q8. Why do you use both JPA/Hibernate and `JdbcTemplate` (`SqlAccess`)?**  
Spring Data JPA cleanly handles core entities (`UserEntity`, `ProfileEntity`, `ResumeEntity`, `SkillEntity`, `UserSkillEntity`, `CareerEntity`, `CareerSkillEntity`), while `SqlAccess` runs parameterized `JdbcTemplate` queries and batch upserts for complex multi-table `JOIN`s, analytics, gaps, roadmaps, and admin tables across all 24 tables.

**Q9. Why is `spring.jpa.hibernate.ddl-auto` set to `none`?**  
So Hibernate never drops or alters our pre-existing 24-table MySQL schema (`database/schema.sql`) or deletes user records on startup.

---

### 4. REST APIs & Spring Security
**Q10. What REST APIs exist in your system?**  
Public career APIs (`/api/careers`, `/api/careers/{id}`), resume/NLP APIs (`/api/resume/upload`, `/api/extract-skills`, `/api/normalize-skills`), matching/gap/roadmap APIs (`/api/career-matches`, `/skill-gap/api/{id}`, `/api/career/{id}/learning-roadmap`), analytics/notifications (`/api/analytics/*`, `/notifications/api`), `/health`, and admin APIs (`/api/admin/*`).

**Q11. How does Spring Security protect users and admins?**  
- Passwords are hashed with **BCrypt (cost 12)** in `CredentialPasswordEncoder` (legacy Werkzeug `scrypt`/`PBKDF2` hashes upgrade automatically on login).  
- `/admin/**`, `/api/admin/**`, and `/actuator/**` (except `/actuator/health/**`) require `ROLE_ADMIN`.  
- Student pages derive `userId` strictly from `Authentication` (never URL parameters).  
- CSRF tokens protect `POST`/`PUT` requests, `SecurityRateLimitFilter` limits brute-force login/upload requests, and HTTP headers (`CSP`, `Referrer-Policy`, `Permissions-Policy`) harden responses.

---

### 5. NLP, SBERT, ONNX Runtime & Cosine Similarity
**Q12. How does your NLP skill extraction work? Do you use Apache OpenNLP?**  
No, Apache OpenNLP is not used. `ResumeProcessingService` uses **PDFBox** (PDF) and **Apache POI** (DOCX) to extract text, `ResumeParser` cleans Unicode/control characters, `SkillExtractor` runs cached boundary-aware Java regular expressions against `CuratedSkillVocabulary` + MySQL `skills` (plus special handling for `AI`, `ML`, `NLP`, `AWS`, `K8s`, `CI/CD`), and `SkillNormalizer` maps aliases (e.g., `K8s` → `Kubernetes`) to canonical names.

**Q13. What is SBERT and how is it executed inside Java?**  
SBERT (`sentence-transformers/all-MiniLM-L6-v2`) converts text into a **384-dimensional vector** representing semantic meaning. `OnnxSbertService` runs the exported `model.onnx` model locally inside Java using **ONNX Runtime (`1.25.0`)**, WordPiece tokenization (`vocab.txt`, max 256 tokens), mean pooling, and L2 normalization.

**Q14. What is Cosine Similarity?**  
It measures the angle between two normalized 384-d vectors (`0.0` to `1.0`). Higher values mean the candidate's resume/profile text and the career description have closer meaning.

**Q15. How does Rule-Based Matching combine with SBERT?**  
- **Rule-Based Score:** `80%` required skills + `20%` preferred skills.  
- **Hybrid Score:** `70%` Rule-Based Score + `30%` SBERT Cosine Similarity ($\times 100$).  
- If `model.onnx` is unavailable, `CareerMatchingService` falls back honestly to `100%` rule-based scoring and reports `semantic_available: false`.

---

### 6. Skill Gap Analysis & Learning Roadmap
**Q16. How does Skill Gap Analysis classify skills?**  
`SkillGapService` maps levels (`None=0`, `Beginner=1`, `Intermediate=2`, `Advanced=3`, `Expert=4`). If `userLevel >= requiredLevel` → **Matched**; `0 < userLevel < requiredLevel` → **Partial**; `0` → **Missing**. Priority = `importance * (1 - proficiency) * severityMultiplier`.

**Q17. How is the Learning Roadmap generated?**  
`RoadmapService` takes every career skill where `userLevel < minimum_level`, looks up topics, prerequisites, and hours from `dataset/learning_knowledge_base.json` plus `learning_resources` from MySQL, orders them topologically across 4 stages (`Foundations` → `Frameworks` → `Advanced APIs` → `Deployment/DevOps`), and preserves node completion progress.

---

### 7. Docker, GitHub Actions, Testing, Challenges & Future Scope
**Q18. How is the project containerized with Docker?**  
A multi-stage `Dockerfile` builds the Spring Boot JAR with Maven/Temurin 25 and runs it as non-root user `careerai`. `docker-compose.yml` runs `db` (`mysql:8.0`) and `app` on a private `careerai-net` network with persistent volumes (`mysql_data`, `uploads_data`, `app_logs`) and read-only `./models`.

**Q19. How is CI/CD configured?**  
`.github/workflows/ci.yml` triggers on push/PR to `main` and manual dispatch: sets up JDK 25 + Maven cache, compiles code, verifies MySQL 8 schema/migrations, downloads & SHA-256 verifies the pinned SBERT ONNX model, runs `mvn -B verify` (tests + JaCoCo coverage), packages the JAR, uploads artifacts, and verifies `docker build`.

**Q20. How is the project tested?**  
Using JUnit 5, Mockito, MockMvc, Spring Security Test, H2 (`MODE=MySQL`), and `OnnxSbertIntegrationTest` (testing real ONNX embeddings), with JaCoCo (`0.8.14`) configured for coverage reporting.

**Q21. What are the main challenges, limitations, and future scope?**  
- **Challenges/Limitations:** Skill extraction relies on vocabulary/regex (unlisted terms aren't extracted); roadmaps use a curated JSON knowledge base rather than a generative LLM; admin model promotion updates registry metadata rather than hot-swapping binary files; live MySQL/Docker/JDK 25 runtime verification awaits a host with JDK 25, Maven, and Docker installed.  
- **Future Scope:** Transformer-based NER for unseen skill extraction, live job-market API integration, S3 resume storage for horizontal scaling, and dynamic model artifact loading from `model_registry`.
