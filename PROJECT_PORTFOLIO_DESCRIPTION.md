# Project Portfolio Description

**Project Title:** AI-Based Career Guidance and Skill Gap Analysis System Using Machine Learning  
**Developer:** MCA Student — Indira College of Engineering and Management, Pune (B.C.A.)  
**Target Roles:** Entry-Level Java Developer, Backend Engineer (Spring Boot), Full-Stack Java Developer

---

## 1. Elevator Pitch (30-Second Introduction)
> "I built a full-stack **Java and Spring Boot** career guidance platform that analyzes PDF and DOCX resumes, extracts and normalizes technical skills using Java NLP, ranks matching careers using a **70% rule-based + 30% SBERT semantic matching** engine running natively in Java via **ONNX Runtime**, quantifies skill gaps, and generates a 4-stage personalized learning roadmap backed by a 24-table MySQL database."

---

## 2. Engineering Highlights for Recruiters & Interviewers
1. **End-to-End Spring Boot 3 Architecture:** Designed a layered web application with 12 controllers, service workflows, 7 JPA entities, parameterized `JdbcTemplate` queries (`SqlAccess`), and server-rendered Jinjava templates with Chart.js dashboards.
2. **In-Process AI Inference Without Python Dependency:** Integrated the `sentence-transformers/all-MiniLM-L6-v2` ONNX model natively in Java using `onnxruntime` (`1.25.0`) with a custom WordPiece tokenizer, mean pooling, L2 normalization, bounded embedding cache, and rule-based fallback.
3. **Production Security Hardening:** Implemented Spring Security session authentication, BCrypt (`strength 12`) hashing with legacy hash migration, CSRF protection, CSP/Referrer/Permissions headers, per-IP rate limiting, magic-byte upload checks, and owner-scoped file access.
4. **Database & Performance Engineering:** Modeled 24 relational MySQL tables with foreign keys, eliminated N+1 queries via bulk loading and JDBC batch upserts, cached compiled NLP regexes and rewritten templates, and added composite database indexes.
5. **DevOps & Quality Practices:** Added Spring Boot Actuator + `/health` telemetry, Logback rolling/audit logs, multi-stage Docker + Docker Compose + Nginx HTTPS configs, GitHub Actions CI/CD with JaCoCo coverage, and automated JUnit 5 / MockMvc integration tests.

---

## 3. Live Demo Walkthrough Script (For Interviews)
1. Show `/health` endpoint reporting database connectivity, JVM metrics, and SBERT ONNX readiness (`384` dimensions).
2. Register a student account (`/register`) and log in (`/login`) to show BCrypt + CSRF + session security.
3. Upload a sample PDF resume (`/resume/upload`) and show extracted + normalized skills (`/resume/result/{id}`).
4. Open **Matches** (`/recommendations`) to explain the 70% Rule-Based + 30% SBERT semantic score breakdown.
5. Open **Skill Gap** (`/skill-gap/{id}`) and **Learning Roadmap** (`/roadmap/{id}`), toggling a node status to show persistent progress tracking.
6. Log in as Admin (`/admin/dashboard`) to show platform analytics, skill/career management, and monitoring endpoints.

*(Note: Ensure the app is built and verified on a host with JDK 25, Maven 3.9+, and MySQL 8.0 before a live demo.)*
