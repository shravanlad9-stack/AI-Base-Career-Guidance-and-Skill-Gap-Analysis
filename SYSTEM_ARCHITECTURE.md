# System Architecture Documentation

**Project:** AI-Based Career Guidance and Skill Gap Analysis System Using Machine Learning  
**Architecture Style:** Layered Monolithic Web Application (Spring Boot `3.5.16`)

---

## 1. Overall System Architecture

```mermaid
flowchart TD
    U["Browser (HTML / CSS / JS / Chart.js)"] --> F["Security Filters (Rate Limit -> Spring Security Session/CSRF/Headers -> API Logging)"]
    F --> C["Controllers (Auth, Home, Profile, Resume, Career, SkillGap/Roadmap, Analytics, Notifications, Search, Admin, Health, Error)"]
    C --> V["View Layer (PageSupport + FlaskTemplateRenderer / Jinjava)"]
    C --> S["Application & AI Services"]
    S --> RP["Resume Pipeline (ResumeUploadService -> PDFBox / Apache POI -> ResumeParser)"]
    S --> NLP["Skill NLP Engine (SkillExtractor Regex + CuratedSkillVocabulary + SkillNormalizer)"]
    S --> AI["Career Matching (CareerMatchingService 70/30 + OnnxSbertService all-MiniLM-L6-v2)"]
    S --> GR["Gap & Roadmap (SkillGapService + RoadmapService + learning_knowledge_base.json)"]
    S --> DA["Data Access (7 Spring Data JPA Repositories + SqlAccess JdbcTemplate)"]
    RP --> FS["Persistent File Storage (uploads/resumes/)"]
    AI --> ONNX["Local ONNX Model & WordPiece Vocab (models/all-MiniLM-L6-v2/)"]
    DA --> DB[("MySQL 8.0 (24 Tables)")]
```

---

## 2. Layer Breakdown

### 2.1 Frontend Layer
- Server-rendered HTML templates (`src/main/resources/templates/`, 40 templates including `base.html`, `dashboard.html`, `profile.html`, `upload_resume.html`, `recommendations.html`, `skill_gap.html`, `roadmap.html`, `analytics.html`, and `admin/*`).
- Static CSS/JS (`design-system.css`, `style.css`, `script.js`) served with 24-hour browser caching (`WebConfiguration.java`) and non-blocking `defer` Chart.js loading.
- `FlaskTemplateRenderer` renders Jinja syntax using **Jinjava (`2.8.4`)** with HTML auto-escaping, caches rewritten templates in a `ConcurrentHashMap`, maps Flask `url_for()` expressions to Spring routes, and injects CSRF tokens into POST forms and `window.fetch`.

### 2.2 Backend & Security Layer
- **Filter Chain:**
  1. `SecurityRateLimitFilter`: Per-IP sliding/fixed-window rate limiting on `/login`, `/register` (20/min) and upload/NLP endpoints (15/min).
  2. `SecurityConfiguration`: Form session authentication, `CredentialPasswordEncoder` (BCrypt strength 12 + legacy scrypt/PBKDF2 upgrade), CSRF protection, `ADMIN` role enforcement on `/admin/**`, `/api/admin/**`, and `/actuator/**` (excluding `/actuator/health/**`), plus CSP, Referrer-Policy, and Permissions-Policy headers.
  3. `ApiRequestLoggingFilter`: Records `4xx`/`5xx` API/admin/resume responses and slow requests ($\ge$ `2000 ms`).
- **Controllers & Error Handling:** 12 Spring MVC/REST controllers plus `GlobalErrorHandler` (`ErrorController` + `@ControllerAdvice`) returning JSON for `/api/**` and `403.html`/`404.html`/`500.html` for browsers.

### 2.3 Database Layer
- **MySQL 8.0** (InnoDB, `utf8mb4_unicode_ci`) with 24 relational tables (`database/schema.sql`), `spring.jpa.hibernate.ddl-auto=none`, and HikariCP pooling.
- **Hybrid Access:** 7 core tables (`users`, `profiles`, `resumes`, `skills`, `user_skills`, `careers`, `career_skills`) are mapped via Spring Data JPA Entities/Repositories; complex aggregates, batch upserts, and admin queries use parameterized `JdbcTemplate` via `SqlAccess`.

### 2.4 NLP Skill Extraction Engine
- `ResumeUploadService` validates extension, size ($\le$ 5 MiB), and PDF/DOCX magic bytes before storing UUID-prefixed files.
- `PdfProcessingService` (PDFBox single-pass stripper) and `DocxProcessingService` (Apache POI paragraphs + tables) extract raw text; `ResumeParser` applies `NFKC` Unicode normalization and control-character removal.
- `SkillExtractor` merges `CuratedSkillVocabulary` with active `skills` rows from MySQL, caches compiled boundary-aware regex `Pattern`s, handles special uppercase abbreviations (`AI`, `ML`, `NLP`, `AWS`, `K8s`, `CI/CD`), and passes matches to `SkillNormalizer` for alias canonicalization and deduplication.

### 2.5 SBERT Semantic Matching Engine
- `CareerMatchingService` bulk-loads active `career_skills` in a single query, computes **Rule-Based Score** (`80%` required + `20%` preferred skill coverage), and combines it with **SBERT Cosine Similarity** (`70%` rule + `30%` semantic) using normalized weights.
- `OnnxSbertService` loads `models/all-MiniLM-L6-v2/model.onnx` and `vocab.txt` into a shared `OrtSession`, runs WordPiece tokenization (max `256` tokens), mean pooling, and L2 normalization to generate `384`-dimensional vectors cached in a bounded (`2048`-entry) `ConcurrentHashMap`. If model files are unavailable, it cleanly falls back to `100%` rule-based scoring without dummy embeddings.

### 2.6 Skill Gap Analysis & Learning Roadmap
- `SkillGapService` maps candidate and required skill levels to `0..4` (`None` to `Expert`), classifies each requirement as `Matched`, `Partial`, or `Missing`, computes importance-weighted readiness %, and prioritizes gaps (`importance * (1 - proficiency) * severityMultiplier`).
- `RoadmapService` filters requirements where `userLevel < minimum_level`, enriches skills with `dataset/learning_knowledge_base.json` and `learning_resources`, orders nodes topologically across 4 stages (`Foundations` → `Frameworks` → `Advanced APIs` → `Deployment/DevOps`), preserves prior progress, and persists `roadmaps` + `roadmap_nodes`.

---

## 3. End-to-End Data Flow

1. **Register / Login:** `AuthController` creates `users` + `profiles` transactionally (`BCrypt`) → `SecurityConfiguration` establishes `JSESSIONID`.
2. **Resume → Skills:** `ResumeController` → `ResumeUploadService` (disk) → `ResumeService` (`resumes` DB) → `Pdf/DocxProcessingService` → `SkillExtractionService` → user confirmation → `SkillPersistenceService` (`user_skills` preserving `Profile` skills).
3. **Skills → Recommendations:** `CareerController` → `CareerMatchingService` + `OnnxSbertService` → batch upsert into `recommendations`.
4. **Target Career → Gap & Roadmap:** `SkillGapRoadmapController` → `SkillGapService` (`skill_gap_analysis`, `skill_gaps`) → `RoadmapService` (`roadmaps`, `roadmap_nodes`) → rendered on `/dashboard` and `/analytics`.
