# GitHub Repository Preparation & Setup Guide

## 1. Recommended Repository Name
`AI-Career-Guidance-and-Skill-Gap-Analysis`

**Short GitHub Description (About field):**  
*Spring Boot 3 + MySQL + ONNX SBERT career guidance web app for PDF/DOCX resume parsing, NLP skill extraction, hybrid career matching, skill gap analysis, and 4-stage learning roadmaps.*

**Recommended GitHub Topics:**  
`java`, `spring-boot`, `spring-security`, `mysql`, `onnx-runtime`, `sbert`, `nlp`, `career-guidance`, `docker`, `github-actions`

---

## 2. Repository Structure Overview (Preserved Paths)

```text
AI-Career-Guidance-and-Skill-Gap-Analysis/
├── .github/workflows/          GitHub Actions CI/CD pipelines (ci.yml, cd-prepare.yml)
├── database/                   MySQL schema (schema.sql) and idempotent SQL migrations
├── dataset/                    Career, skill, and learning roadmap knowledge-base data
├── deploy/                     Cloud Docker Compose override & Nginx HTTPS config
├── docs/screenshots/           Directory ready for captured UI screenshots
├── models/all-MiniLM-L6-v2/    README + downloader target (large model.onnx ignored by Git)
├── scripts/                    Model download, backup/restore, deploy, and benchmark scripts
├── src/main/java/com/career/   Spring Boot controllers, services, NLP, ONNX SBERT, security, entities
├── src/main/resources/         Properties, Logback XML, Jinjava HTML templates, static CSS/JS
├── src/test/java/com/career/   JUnit 5, Mockito, MockMvc, Security, and ONNX SBERT tests
├── Dockerfile                  Multi-stage container build
├── docker-compose.yml          App + MySQL 8.0 persistent container setup
├── .env.example                Environment variable template (no real secrets)
├── .gitignore                  Protects secrets, uploads, logs, build target, and large ONNX weights
├── pom.xml                     Maven dependencies, Spring Boot 3.5.16, JaCoCo 0.8.14
└── *.md                        Architecture, DB, API, Testing, Security, Cloud, Viva & Portfolio docs
```

---

## 3. GitHub Quality & Security Check Results (Verified Locally)

| Check | Status |
|---|---|
| Hardcoded passwords, API keys, or JDBC credentials in `src/`, `.github/`, `deploy/`, `pom.xml`, Docker files | **Passed (`0` hits)** |
| `.env` and `.env.local` excluded in `.gitignore` | **Verified** |
| Private uploaded resumes (`uploads/resumes/*`) excluded in `.gitignore` (`.gitkeep` kept) | **Verified** |
| Build artifacts (`target/`), backups (`backups/`), logs (`logs/*.log`), and `venv/` excluded | **Verified** |
| Large binary `models/all-MiniLM-L6-v2/model.onnx` excluded (downloaded via `scripts/download_sbert_model.ps1`) | **Verified** |
| `.env.example` uses placeholder values only | **Verified** |

---

## 4. Safe Commands to Initialize & Push to GitHub (When Ready)

*(Do not push until you verify `git status` shows no `.env`, `target/`, `uploads/resumes/*.pdf`, or `model.onnx`.)*

```powershell
cd "D:\Recharch Project"
git init -b main
git add .
git status
git commit -m "Initial commit: Java Spring Boot CareerAI with ONNX SBERT, Docker, CI/CD, and docs"
git remote add origin https://github.com/<your-github-username>/AI-Career-Guidance-and-Skill-Gap-Analysis.git
git push -u origin main
```

After pushing, open the **Actions** tab on GitHub to confirm **Java Spring Boot CI** runs and upload your captured UI screenshots to `docs/screenshots/`.
