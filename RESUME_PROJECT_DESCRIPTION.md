# Resume Project Description (Entry-Level Java Developer)

Use either the **Compact Version** (for a 1-page fresher resume) or the **Detailed Version** (for project-focused resumes). Every bullet reflects verified features implemented in the codebase, with no invented numbers.

---

## Option A: Compact 1-Page Resume Format

**AI-Based Career Guidance and Skill Gap Analysis System** | *Java, Spring Boot 3, Spring Security, MySQL, Hibernate/JPA, ONNX Runtime (SBERT), PDFBox, Apache POI, Docker*
- Migrated and engineered a full-stack Spring Boot career guidance platform that parses PDF/DOCX resumes, extracts and normalizes technical skills, recommends careers, and generates 4-stage learning roadmaps.
- Implemented hybrid career scoring combining weighted Rule-Based skill matching (required/preferred) with local **SBERT (`all-MiniLM-L6-v2`)** 384-dimensional cosine similarity in Java via **ONNX Runtime** and a custom WordPiece tokenizer.
- Secured authentication, file uploads, and APIs using Spring Security (BCrypt, CSRF, role-based access, security headers, per-IP rate limiting), magic-byte validation, and parameterized SQL across a 24-table MySQL schema.
- Eliminated N+1 database queries via batch upserts and bulk skill loading, cached compiled NLP regex patterns and templates, and configured Docker Compose, Actuator monitoring, and GitHub Actions CI with JUnit 5/MockMvc/JaCoCo.

---

## Option B: Detailed Academic / Technical Resume Format

**Project Title:** AI-Based Career Guidance and Skill Gap Analysis System Using Machine Learning  
**Role:** Java Backend & Full-Stack Developer (MCA Capstone Project — Indira College of Engineering and Management, Pune)  
**Tech Stack:** Java, Spring Boot 3, Spring Security, Spring Data JPA, Hibernate, MySQL 8, Jinjava, HTML/CSS/JS, Chart.js, Apache PDFBox, Apache POI, ONNX Runtime, Maven, JUnit 5, Mockito, MockMvc, Docker, GitHub Actions

**Key Responsibilities & Achievements:**
- **Backend & Database Architecture:** Built 12 Spring MVC/REST controllers, service layers, 7 JPA entities, and parameterized `JdbcTemplate` repositories backed by a 24-table normalized MySQL schema with composite indexes.
- **Resume & NLP Pipeline:** Built secure PDF/DOCX upload validation (extension, size, magic bytes, UUID storage, owner-scoped preview) and deterministic skill extraction/normalization using boundary-aware Java Regex and canonical alias mapping.
- **AI Semantic Matching & Roadmap Engine:** Integrated `all-MiniLM-L6-v2` ONNX inference natively in Java with WordPiece tokenization, mean pooling, L2 normalization, bounded embedding cache, weighted skill-gap severity analysis, and prerequisite-ordered 4-stage roadmaps.
- **Security, Monitoring & DevOps:** Fixed XSS and admin data-projection risks, added Spring Boot Actuator + Logback audit logging, automated JUnit/MockMvc/H2 integration tests with JaCoCo, and prepared multi-stage Docker and GitHub Actions CI/CD workflows.
