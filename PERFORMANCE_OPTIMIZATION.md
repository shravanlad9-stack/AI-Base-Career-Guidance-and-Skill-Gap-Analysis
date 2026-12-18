# Performance Optimization & Scalability Report

**Project:** AI-Based Career Guidance and Skill Gap Analysis System Using Machine Learning  
**Target Runtime:** Spring Boot `3.5.16` (`pom.xml` targets Java 25; Spring Security, Spring Data JPA/Hibernate, MySQL 8, Jinjava, PDFBox `3.0.8`, Apache POI `6.0.0`, ONNX Runtime `1.25.0`).

> [!IMPORTANT]
> **Measurement & Testing Boundary (No Fabricated Metrics):**
> Because this workspace machine currently runs **Java `1.8.0_45`** and does **not** have **Maven (`mvn`)** installed, live Spring Boot compilation, JUnit execution, and runtime HTTP/SBERT latency measurements could not be executed here. All bottlenecks and optimizations below are derived directly from source-code and schema inspection; **no dummy before/after numbers are reported**. Run `mvn clean test` and `scripts/benchmark_java_endpoints.ps1` on a JDK 25 + Maven + MySQL host to capture actual timings.

---

## 1. Initial Performance Analysis & Identified Problems

| Area | File / Component | Bottleneck Identified in Source | Impact |
|---|---|---|---|
| **Career Matching DB (N+1)** | `CareerMatchingService.evaluate` | Executed `SELECT * FROM careers` followed by 1 `careerSkills(careerId)` SQL query **per active career**, plus `N` separate `sql.update` upserts in `persist(...)` | High DB round-trip overhead per `/recommendations` and `/dashboard` request |
| **Repeated Text Sanitization** | `CareerMatchingService.buildUserText` | Invoked `sanitizePii(resume)` twice on the same resume string and recomputed normalized weights per career iteration | Extra regex CPU work on every evaluation |
| **NLP Regex Compilation** | `SkillExtractor.extractSkillsStructured` | Re-compiled 6 `SPECIAL_ALIASES` regexes and ~100+ skill `Pattern.compile(...)` patterns on every extraction call | Unnecessary CPU & GC pressure on resume upload / `/api/extract-skills` |
| **Template Parsing & Rewriting** | `FlaskTemplateRenderer` | Read `.html` templates from classpath and ran `url_for()` + `strftime()` string scanning on **every HTTP page request** | Repeated classpath I/O and string parsing under concurrent users |
| **Dashboard Duplicate Query** | `HomeController.dashboard` | Fetched `profiles.profile(userId)` twice (once in `dashboard()`, once in `dashboardStats()`) | Duplicate MySQL query per `/dashboard` load |
| **PDF Extraction** | `PdfProcessingService` | Looped `1..N` calling `stripper.getText(document)` per page | Repeated page-tree traversal on multi-page PDFs |
| **Unbounded Embedding Cache** | `OnnxSbertService` | `embeddingCache` (`ConcurrentHashMap`) had no size limit | Unbounded heap growth over long production uptime with many unique resumes |
| **Frontend & Static Assets** | `WebConfiguration`, `base.html` | No `Cache-Control` headers on `/css/**`, `/js/**`, `/images/**`; render-blocking Chart.js `<script>` in `<head>` | Repeated static asset fetches and slower First Contentful Paint |
| **MySQL Composite Indexes** | `database/schema.sql` | Missing composite indexes for sorted queries (`resumes` by `user_id, uploaded_at, id`; `careers` by `is_active, career_name`; `recommendations` by `user_id, recommendation_rank`; etc.) | Filesort / extra index scans as tables grow |

---

## 2. Optimizations Implemented (Logic & UI Preserved)

### 2.1 Backend & Database Query Optimization
- **Eliminated N+1 Career Skill Queries:** [CareerMatchingService.java](file:///d:/Recharch%20Project/src/main/java/com/career/matching/CareerMatchingService.java) now loads all active career skill requirements in a single `allActiveCareerSkills()` query and groups them by `career_id` in memory. Existing `70/30` hybrid and `80/20` required/preferred formulas remain untouched.
- **Batched Recommendation Persistence:** Added `batchUpdate(String sql, List<Object[]> batchArgs)` to [SqlAccess.java](file:///d:/Recharch%20Project/src/main/java/com/career/repository/SqlAccess.java) and updated `CareerMatchingService.persist(...)` to persist all recommendation rows in one JDBC batch.
- **Eliminated Duplicate Regex & Weight Work:** `buildUserText` now sanitizes resume text once, and `evaluate` computes normalized rule/semantic weights once outside the career loop.
- **Eliminated Duplicate Dashboard Profile Query:** [HomeController.java](file:///d:/Recharch%20Project/src/main/java/com/career/controller/HomeController.java) reuses `stats.get("profile")` instead of calling `profiles.profile(userId)` twice.
- **Template Caching:** [FlaskTemplateRenderer.java](file:///d:/Recharch%20Project/src/main/java/com/career/util/FlaskTemplateRenderer.java) caches rewritten Jinjava template strings in a thread-safe `ConcurrentHashMap`.

### 2.2 NLP, SBERT & Resume Processing Optimization
- **Compiled Regex Caching:** [SkillExtractor.java](file:///d:/Recharch%20Project/src/main/java/com/career/nlp/SkillExtractor.java) pre-compiles `SPECIAL_ALIASES` as `static final Pattern` constants and caches compiled skill `Pattern` objects in `PATTERN_CACHE` (`ConcurrentHashMap`).
- **Single-Pass PDF Extraction:** [PdfProcessingService.java](file:///d:/Recharch%20Project/src/main/java/com/career/service/PdfProcessingService.java) extracts multi-page PDFs in a single `PDFTextStripper.getText(document)` pass with `setPageEnd("\n\n")`.
- **Bounded SBERT Cache & Singleton Session:** [OnnxSbertService.java](file:///d:/Recharch%20Project/src/main/java/com/career/matching/OnnxSbertService.java) initializes the `OrtSession` once at startup (shared across threads), caches normalized 384-d embeddings, and bounds `embeddingCache` at `MAX_CACHE_ENTRIES = 2048` to prevent memory leaks.

### 2.3 Database Indexes & Connection Pooling
- **Composite Indexes Added:** Updated [schema.sql](file:///d:/Recharch%20Project/database/schema.sql), [database.sql](file:///d:/Recharch%20Project/database/database.sql), and added idempotent migration [002_performance_indexes.sql](file:///d:/Recharch%20Project/database/migrations/002_performance_indexes.sql):
  - `resumes(user_id, uploaded_at, id)` (`idx_resumes_user_uploaded`)
  - `skills(is_active, name)` (`idx_skills_active_name`)
  - `careers(is_active, career_name)` (`idx_careers_active_name`)
  - `recommendations(user_id, recommendation_rank)` (`idx_rec_user_rank`)
  - `skill_gap_analysis(user_id, analyzed_at)` (`idx_sga_user_analyzed`)
  - `roadmaps(user_id, updated_at)` (`idx_rm_user_updated`)
- **Connection Pooling:** [application-prod.properties](file:///d:/Recharch%20Project/src/main/resources/application-prod.properties) configures HikariCP (`maximum-pool-size=15`, `minimum-idle=3`, `open-in-view=false`).

### 2.4 Frontend Optimization (UI Unchanged)
- **Browser Caching:** [WebConfiguration.java](file:///d:/Recharch%20Project/src/main/java/com/career/config/WebConfiguration.java) adds `Cache-Control: max-age=86400, public` (`24h`) to `/css/**`, `/js/**`, and `/images/**`.
- **Non-Blocking Chart.js Load:** [base.html](file:///d:/Recharch%20Project/src/main/resources/templates/base.html#L13) adds `defer` to the Chart.js `<script>` tag (all chart initializers run inside `DOMContentLoaded`), removing render blocking on initial page paint.
- **Response Compression:** `server.compression.enabled=true` is enabled in `application-prod.properties`.

---

## 3. Multi-User Concurrency Readiness (Code Audit)

| Aspect | Current Design | Status |
|---|---|---|
| **Concurrent Sessions** | Spring Security `HttpSession` + `migrateSession()` session fixation protection | Thread-safe per user |
| **User Data Isolation** | Controllers resolve `userId` from `Authentication` (never request parameters); resumes use `findByIdAndUser_Id` | Isolated per user |
| **Simultaneous Resume Uploads** | `ResumeUploadService` uses UUID-prefixed filenames + `StandardOpenOption.CREATE_NEW` | No filename collisions |
| **SBERT Thread Safety** | `OrtSession.run(...)` is thread-safe for concurrent inference; `embeddingCache` uses `ConcurrentHashMap`; `reload()` is `synchronized` | Safe under concurrent requests |
| **Regex & Template Caches** | `PATTERN_CACHE` and `templateCache` use `ConcurrentHashMap` | Safe under concurrent requests |
| **DB Connection Handling** | HikariCP connection pool (`15` max connections) + `@Transactional` on registration & skill sync | Safe; scale pool with MySQL `max_connections` |

---

## 4. Performance Testing Plan (To Run on JDK 25 + Maven + MySQL Host)

Compile and test with:
```powershell
mvn clean test
mvn clean package
powershell -ExecutionPolicy Bypass -File scripts/deploy_prod.ps1
```

Then run [benchmark_java_endpoints.ps1](file:///d:/Recharch%20Project/scripts/benchmark_java_endpoints.ps1) to measure real timings for login, dashboard, recommendations (rule + SBERT), skill gap, and roadmap endpoints, and inspect `GET /health` (`database_latency_ms`, `sbert_metrics.avg_latency_ms`, `sbert_metrics.last_latency_ms`, `jvm.memory_used_mb`) and `/actuator/metrics/http.server.requests`.

| Metric to Record | Before (Baseline) | After Optimization | Source |
|---|---|---|---|
| `POST /login` | *Pending live JDK 25 run* | *Pending live JDK 25 run* | `benchmark_java_endpoints.ps1` |
| `POST /resume/upload` (PDF / DOCX) | *Pending live JDK 25 run* | *Pending live JDK 25 run* | `/actuator/metrics/http.server.requests` |
| `GET /recommendations` (Rule + SBERT) | *Pending live JDK 25 run* | *Pending live JDK 25 run* | `benchmark_java_endpoints.ps1` + `/health` |
| `GET /skill-gap/{id}` | *Pending live JDK 25 run* | *Pending live JDK 25 run* | `benchmark_java_endpoints.ps1` |
| `GET /roadmap/{id}` | *Pending live JDK 25 run* | *Pending live JDK 25 run* | `benchmark_java_endpoints.ps1` |
| `GET /dashboard` | *Pending live JDK 25 run* | *Pending live JDK 25 run* | `benchmark_java_endpoints.ps1` |

---

## 5. Remaining Bottlenecks & Scalability Recommendations

### Remaining Bottlenecks
1. **Dashboard Combined Evaluation:** `HomeController.dashboard` still sequentially calls `CareerMatchingService.evaluate`, `SkillGapService.analyze`, and `RoadmapService.generate` on each visit (keeping cached/persisted reads separate from forced recalculation would cut dashboard latency further if user traffic scales).
2. **Cold SBERT Latency:** The first `/recommendations` request embeds all active careers sequentially until `embeddingCache` warms up (can be warmed at startup via an `ApplicationRunner` if career catalog grows large).

### Recommended Scalability Steps (Only When Needed)
- **Caching:** Add Spring Cache (`Caffeine` in-memory for single-node, `Redis` for multi-node) on `careers`, `skills`, and `learning_knowledge_base` lookups.
- **Horizontal Scaling & Load Balancing:** Run 2+ Spring Boot instances behind Nginx/ALB using sticky sessions (or Spring Session + Redis) and shared **S3/object storage** instead of local `uploads/resumes/` disk.
- **Separate AI Inference Service:** Keep ONNX Runtime embedded in-process for low/medium traffic (lowest latency, zero network hop). Split SBERT into a dedicated inference service only if concurrent recommendation volume saturates JVM CPU cores.
