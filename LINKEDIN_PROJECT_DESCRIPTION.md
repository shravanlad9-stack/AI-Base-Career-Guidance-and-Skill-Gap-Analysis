# LinkedIn Project Presentation

## 1. LinkedIn Profile → "Projects" Section Entry

**Project Name:**  
AI-Based Career Guidance and Skill Gap Analysis System Using Machine Learning

**Associated With:**  
Indira College of Engineering and Management, Pune (MCA)

**Description (Ready to Paste):**  
Built a Java & Spring Boot web application that helps students and job seekers match their resumes to suitable IT careers, identify missing skills, and follow a structured learning roadmap.

Key Highlights:
- **Resume Parsing & Skill NLP:** Validates and extracts text from PDF (Apache PDFBox) and DOCX (Apache POI) resumes, then extracts and normalizes technical skills using curated vocabulary and boundary-aware regex matching.
- **Hybrid AI Career Matching:** Combines Rule-Based skill coverage (required & preferred skills) with semantic similarity from Sentence-BERT (`all-MiniLM-L6-v2`) running natively inside Java via Microsoft ONNX Runtime (`384`-d embeddings & cosine similarity).
- **Skill Gap & 4-Stage Roadmap:** Evaluates proficiency levels (`Beginner` to `Expert`), prioritizes gaps, and generates a prerequisite-ordered 4-stage learning plan with progress tracking.
- **Security & Architecture:** Built on a 24-table MySQL 8 schema using Spring Data JPA, JdbcTemplate, Spring Security (BCrypt, CSRF, RBAC, rate limiting, security headers), Actuator monitoring, Logback logging, Docker Compose, and GitHub Actions CI.

**Skills to Tag on LinkedIn:**  
`Java` · `Spring Boot` · `Spring Security` · `MySQL` · `Spring Data JPA` · `Hibernate` · `ONNX Runtime` · `Natural Language Processing (NLP)` · `REST APIs` · `Docker` · `GitHub Actions` · `JUnit`

---

## 2. LinkedIn Post Template (When You Publish Your Repo & Screenshots)

> Excited to share my MCA capstone project: **AI-Based Career Guidance and Skill Gap Analysis System** built with **Java, Spring Boot 3, MySQL, and ONNX Runtime**!
>
> Many students struggle to know which career roles match their skills and what to learn next. To solve this, I engineered a full-stack Java application that:
> 1. Securely parses PDF/DOCX resumes (Apache PDFBox & Apache POI) and extracts normalized technical skills.
> 2. Ranks matching careers using **Rule-Based Matching + Sentence-BERT (`all-MiniLM-L6-v2`)** cosine similarity directly in Java via ONNX Runtime.
> 3. Quantifies weighted skill gaps and generates a **4-stage personalized learning roadmap** with interactive Chart.js analytics.
> 4. Includes Spring Security hardening (BCrypt, CSRF, RBAC, rate limiting), Actuator health monitoring, Docker Compose, and GitHub Actions CI with JUnit 5 + MockMvc + JaCoCo.
>
> Key learning outcomes from building this project: migrating a Python ML prototype into a type-safe Java architecture, optimizing SQL queries (eliminating N+1 lookups with batching and composite indexes), running transformer inference natively in the JVM, and securing user data end to end.
>
> Check out the repository here: `<your-github-repo-link>`
>
> #Java #SpringBoot #MySQL #ONNXRuntime #NLP #MachineLearning #SoftwareEngineering #MCA #BackendDevelopment
