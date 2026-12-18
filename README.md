# AI-Based Career Guidance and Skill Gap Analysis System Using Machine Learning

A full-stack **Java / Spring Boot 3** web application that helps students and job seekers upload resumes, extract and normalize technical skills, discover matching career roles through **Rule-Based Matching + SBERT (ONNX Runtime)**, analyze proficiency gaps, and follow a personalized 4-stage learning roadmap.

*(Legacy Flask/Python files in `app.py`, `routes/`, `ml/`, and `services/` and the unused `java-backend/` scaffold are retained in the repository for migration reference only and are not used by the Spring Boot runtime.)*

---

## 1. Project Introduction
Choosing the right career path and identifying missing technical skills are major challenges for college students and entry-level job seekers. This system automates resume parsing, skill standardization, semantic career matching, skill-gap quantification, and structured learning roadmap generation in one secure Spring Boot application.

---

## 2. Problem Statement
- Students often apply for roles without knowing how closely their skills match real job requirements.
- Keyword-only search tools miss context and phrasing variations across resumes and career descriptions.
- Generic career portals do not measure partial skill proficiency or build an ordered, prerequisite-aware study plan.

---

## 3. Project Objectives
1. Parse PDF and DOCX resumes safely and extract normalized technical and professional skills.
2. Rank career opportunities using a hybrid engine (**70% Rule-Based Skill Coverage + 30% SBERT Cosine Similarity** via ONNX Runtime).
3. Classify skill readiness (`Matched`, `Partial`, `Missing`) using a `0–4` proficiency scale and priority scoring.
4. Generate a 4-stage personalized learning roadmap with progress tracking.
5. Provide role-protected User and Administrator dashboards with health monitoring, backups, Docker support, and CI/CD automation.

---

## 4. Key Features
- **Secure Authentication & RBAC:** Session login, BCrypt (`strength 12`) hashing, CSRF protection, per-IP rate limiting, security headers (CSP, Referrer-Policy, Permissions-Policy), and `ADMIN` role isolation.
- **Resume Upload & Extraction:** Extension, 5 MiB size limit, and magic-byte validation (`%PDF` / `PK\x03\x04`), UUID-prefixed safe storage, PDFBox (`3.0.8`) and Apache POI (`6.0.0`) parsing, and owner-scoped file preview.
- **NLP Skill Extraction & Normalization:** Boundary-aware Java regular expressions (`SkillExtractor`) combined with curated taxonomy + MySQL `skills` table and canonical alias mapping (`SkillNormalizer`).
- **Hybrid Career Matching & ONNX SBERT:** `80%` required / `20%` preferred rule matching combined with `384`-dimensional `all-MiniLM-L6-v2` embeddings via ONNX Runtime (`1.25.0`), falling back cleanly to rule-only scoring if model files are missing.
- **Skill Gap Analysis & 4-Stage Roadmap:** Weighted readiness score, severity levels (`LOW`–`CRITICAL`), prerequisite-ordered milestones from `dataset/learning_knowledge_base.json`, and progress updates.
- **Analytics, Monitoring & DevOps:** Chart.js analytics, `/health` + Spring Boot Actuator, Logback rolling logs, MySQL/resume backup scripts, Docker Compose, and GitHub Actions CI/CD.

---

## 5. Technologies Used (Verified in `pom.xml`)

| Category | Technologies Implemented |
|---|---|
| **Language & Framework** | Java (`pom.xml` targets Java 25; Spring Boot `3.5.16`, Spring MVC) |
| **Security** | Spring Security, BCrypt (`strength 12`), legacy `scrypt` (`1.4.0`) verification |
| **Database & ORM** | MySQL 8.0, Spring Data JPA / Hibernate (`ddl-auto=none`), `JdbcTemplate` (`SqlAccess`), HikariCP |
| **Frontend** | HTML5, CSS3, JavaScript, Chart.js, rendered server-side via Jinjava (`2.8.4`) |
| **Document & NLP** | Apache PDFBox (`3.0.8`), Apache POI OOXML (`6.0.0`), Java Regex (`Pattern`) + Curated Vocabulary |
| **AI Semantic Inference** | Microsoft ONNX Runtime (`1.25.0`) with `sentence-transformers/all-MiniLM-L6-v2` |
| **Testing & Quality** | JUnit 5, Mockito, MockMvc, Spring Security Test, H2 (`MODE=MySQL`), JaCoCo (`0.8.14`) |
| **DevOps & Monitoring** | Spring Boot Actuator, Logback, Maven, Docker, Docker Compose, Nginx, GitHub Actions |

---

## 6. System Architecture

```text
Browser (HTML / CSS / JS / Chart.js)
   │
   ▼
Security Filters (Rate Limiter → Spring Security Session/CSRF/Headers → API Logger)
   │
   ▼
Spring MVC Controllers (12 Controllers + GlobalErrorHandler) ──► Jinjava Templates
   │
   ├──► Resume & NLP Services (PDFBox, Apache POI, SkillExtractor, SkillNormalizer)
   ├──► Career Matching & AI (CareerMatchingService + OnnxSbertService [ONNX Runtime])
   ├──► Gap & Roadmap Services (SkillGapService + RoadmapService)
   └──► Data Layer (7 JPA Repositories + SqlAccess JdbcTemplate) ──► MySQL 8.0 (24 Tables)
```

For full architectural details, see [SYSTEM_ARCHITECTURE.md](file:///d:/Recharch%20Project/SYSTEM_ARCHITECTURE.md).

---

## 7. Project Workflow
1. **Register & Login:** Student registers (`/register`) and authenticates (`/login`).
2. **Upload Resume:** Uploads a PDF/DOCX file (`/resume/upload`); text is extracted and cleaned.
3. **Extract & Confirm Skills:** NLP extracts and normalizes skills; confirmed skills save to `user_skills`.
4. **Career Matching:** System computes Rule-Based (70%) + SBERT semantic similarity (30%) scores (`/recommendations`).
5. **Skill Gap & Roadmap:** Identifies missing/partial skills (`/skill-gap`) and builds a 4-stage roadmap (`/roadmap`) tracked on `/dashboard`.

---

## 8. Database Overview
MySQL 8.0 (`career_guidance_db`) uses **24 relational tables** with foreign keys (`ON DELETE CASCADE`) and unique constraints across users/profiles, resumes, skills/aliases, careers/requirements, recommendations, skill gaps, roadmaps/nodes, notifications, activity logs, and model registry. See [DATABASE_DOCUMENTATION.md](file:///d:/Recharch%20Project/DATABASE_DOCUMENTATION.md).

---

## 9. Installation, Configuration & Running

### Prerequisites
- **JDK 25** (matching `<java.version>25</java.version>` in [pom.xml](file:///d:/Recharch%20Project/pom.xml))
- **Maven 3.9+**
- **MySQL 8.0** (or Docker + Docker Compose)

### Setup Steps
```powershell
# 1. Download & SHA-256 verify pinned SBERT ONNX model (~86 MB)
powershell -ExecutionPolicy Bypass -File scripts/download_sbert_model.ps1

# 2. Initialize MySQL schema once (for a fresh database)
mysql -u root -p < database/schema.sql

# 3. Set required environment variables (never commit real passwords)
$env:DB_HOST = "localhost"
$env:DB_PORT = "3306"
$env:DB_NAME = "career_guidance_db"
$env:DB_USER = "<your-mysql-user>"
$env:DB_PASSWORD = "<your-mysql-password>"
$env:SESSION_COOKIE_SECURE = "false"   # set "true" behind HTTPS in production

# 4. Build and run
mvn clean package
java -jar target/career-guidance-system-1.0.0.jar --spring.profiles.active=prod
```
Visit `http://localhost:8080` and check `http://localhost:8080/health`.  
For Docker execution, see [DOCKER_DEPLOYMENT_GUIDE.md](file:///d:/Recharch%20Project/DOCKER_DEPLOYMENT_GUIDE.md).

---

## 10. Testing Instructions
```powershell
mvn clean test
mvn verify
```
Automated tests cover unit behavior, MockMvc + Spring Security workflows on H2 (`MODE=MySQL`), and real ONNX SBERT inference (`OnnxSbertIntegrationTest`), with JaCoCo coverage output at `target/site/jacoco/index.html`. See [TESTING_DOCUMENTATION.md](file:///d:/Recharch%20Project/TESTING_DOCUMENTATION.md) for current verification status (awaiting JDK 25 + Maven runtime execution on this machine).

---

## 11. Screenshots Checklist
Place real captured screenshots in [docs/screenshots/](file:///d:/Recharch%20Project/docs/screenshots/) after running the application locally or via Docker:
- [ ] Login page (`/login`)
- [ ] Registration page (`/register`)
- [ ] User Dashboard (`/dashboard`)
- [ ] Resume Upload & Extracted Skills (`/resume`, `/resume/result/{id}`)
- [ ] Career Recommendations (`/recommendations`)
- [ ] Skill Gap Analysis (`/skill-gap/{id}`)
- [ ] Learning Roadmap (`/roadmap/{id}`)
- [ ] Admin Dashboard (`/admin/dashboard`)

---

## 12. Future Scope
- Fine-tuned NER models for detecting unseen skills and years of experience from free text.
- Live job-market API integration for dynamic salary and demand updates.
- Cloud object storage (S3) and Redis session/rate-limit backing for horizontal multi-instance scaling.
- Dynamic hot-loading of ONNX model files directly from `model_registry` entries.

---

## 13. Developer Information
- **Developer:** MCA Student — Indira College of Engineering and Management, Pune (B.C.A. Graduate)
- **Project Type:** MCA Research & Capstone Project
- **Documentation Index:** [SYSTEM_ARCHITECTURE.md](file:///d:/Recharch%20Project/SYSTEM_ARCHITECTURE.md) | [DATABASE_DOCUMENTATION.md](file:///d:/Recharch%20Project/DATABASE_DOCUMENTATION.md) | [API_DOCUMENTATION.md](file:///d:/Recharch%20Project/API_DOCUMENTATION.md) | [TESTING_DOCUMENTATION.md](file:///d:/Recharch%20Project/TESTING_DOCUMENTATION.md) | [DEPLOYMENT_DOCUMENTATION.md](file:///d:/Recharch%20Project/DEPLOYMENT_DOCUMENTATION.md) | [SECURITY_AUDIT_REPORT.md](file:///d:/Recharch%20Project/SECURITY_AUDIT_REPORT.md) | [FINAL_PROJECT_REVIEW_REPORT.md](file:///d:/Recharch%20Project/FINAL_PROJECT_REVIEW_REPORT.md)
