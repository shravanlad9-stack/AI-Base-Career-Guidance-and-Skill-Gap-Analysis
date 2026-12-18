# System Architecture & Project Audit Report

**Project:** AI-Based Career Guidance and Skill Gap Analysis System Using Machine Learning  
**Audit Date:** 2026-08-14  
**Audit Scope:** End-to-End System Architecture, Code Quality, Dependencies, Database Schema, ML Pipelines, Security Audit & Verification.

---

## 1. System Architecture Overview

The system is structured as a modular Flask web application featuring a multi-tiered architecture:

```
                  ┌─────────────────────────────────────────┐
                  │          Flask Web Presentation         │
                  │   (Jinja2 HTML5 Templates + CSS)        │
                  └────────────────────┬────────────────────┘
                                       │
                  ┌────────────────────▼────────────────────┐
                  │        RESTful & Session Routes         │
                  │ (Auth, Profile, Resume, Career, Admin)  │
                  └────────────────────┬────────────────────┘
                                       │
                  ┌────────────────────▼────────────────────┐
                  │      Business & Analytics Services      │
                  │ (Dashboard, Activity, Analytics, Notif) │
                  └────────────────────┬────────────────────┘
                                       │
        ┌──────────────────────────────┼──────────────────────────────┐
        │                              │                              │
┌───────▼──────────────┐   ┌───────────▼────────────┐   ┌─────────────▼────────────┐
│  NLP & Resume Parser │   │ Production ML Matcher  │   │ Research Evaluation      │
│ (PyPDF2, python-docx)│   │ (TF-IDF, SBERT, Hybrid)│   │ (run_experiments, plots) │
└───────┬──────────────┘   └───────────┬────────────┘   └─────────────┬────────────┘
        │                              │                              │
        └──────────────────────────────┼──────────────────────────────┘
                                       │
                  ┌────────────────────▼────────────────────┐
                  │  MySQL Database / Fallback Provider     │
                  │    (Parameterized SQL Execution)        │
                  └─────────────────────────────────────────┘
```

---

## 2. Directory Structure & Key Components

- `app.py`: Flask application factory, blueprint registration, error handlers (`404`, `403`, `500`).
- `config.py`: Environment configuration loader (`DB_HOST`, `SECRET_KEY`, `UPLOAD_FOLDER`).
- `database/db.py`: Reusable MySQL database connection manager and schema initialization.
- `ml/`:
  - `model_config.py`: Deployed production model parameters and experiment traceability metadata.
  - `model_registry.py`: Abstract matcher classes (`HybridMatcher`, `SBERTMatcher`, `TFIDFMatcher`, `Word2VecMatcher`), factory pattern, model promotion/rollback lifecycle, audit logs.
  - `explanation_engine.py`: Data-driven qualitative recommendation explanation generator and match presentation labels.
  - `career_matcher.py`: Production recommendation engine, SHA-256 profile hashing (`calculate_profile_hash`), stale detection (`is_recommendation_stale`).
  - `skill_extractor.py`: Keyword and regular expression skill extraction engine.
  - `skill_normalizer.py`: Canonical dictionary skill normalization.
  - `resume_parser.py`: Text extraction for PDF (`PyPDF2`) and DOCX (`python-docx`).
  - `skill_gap.py`: Skill gap calculation and severity prioritization.
  - `roadmap_generator.py`: Structured milestone learning roadmap generator.
- `routes/`: Flask blueprints for `auth`, `dashboard`, `profile`, `resume`, `career`, `admin`, `skill_gap`, `roadmap`, `analytics`, `notifications`, `search`.
- `experiments/`: Offline research benchmark pipeline (`run_experiments.py`, `analysis.py`, `visualize_results.py`).
- `results/`: Experiment output artifacts (`model_comparison.csv`, `final_results.json`, `experiment_history.csv`, LaTeX tables, PNG charts).
- `paper_results/`: Research paper LaTeX sections (`experimental_results.tex`, `model_comparison.tex`, `production_model.tex`, figures).

---

## 3. Dependency Audit

| Dependency | Purpose | Status |
|---|---|---|
| `Flask` | Web framework & routing | Verified |
| `mysql-connector-python` | MySQL database driver | Verified |
| `python-dotenv` | Environment variable loader | Verified |
| `Werkzeug` | Security password hashing (`scrypt`) & utilities | Verified |
| `pandas` | Experiment metrics & dataset processing | Verified |
| `numpy` | Matrix operations & array math | Verified |
| `scikit-learn` | TF-IDF vectorization & confusion matrix | Verified |
| `sentence-transformers` | SBERT dense embedding generation (`all-MiniLM-L6-v2`) | Verified |
| `PyPDF2` | PDF resume text extraction | Verified |
| `python-docx` | DOCX resume text extraction | Verified |
| `matplotlib` | High-resolution chart visualization generation | Verified |

---

## 4. Security Audit Findings & Controls

1. **Password Hashing:** All passwords are hashed using Werkzeug's `scrypt` algorithm during registration. Plain-text passwords are never stored or logged.
2. **Session Security:** Identity is bound server-side to `session['user_id']`. Form parameters cannot forge user identity.
3. **Role Authorization:** Admin routes (`/admin/*`) are protected by the `@admin_required` decorator.
4. **SQL Injection Prevention:** All database operations in [`database/db.py`](file:///d:/Project/database/db.py) use parameterized tuple execution (`%s`). String concatenation for SQL is forbidden.
5. **IDOR Protection:** All user data mutation routes (`/profile/skills/delete/<id>`, `/education/delete/<id>`, `/resume/delete/<id>`) enforce `WHERE user_id = session['user_id']`.
6. **File Upload Security:** File extensions are validated (`.pdf`, `.docx`), sizes are restricted (< 5 MB), and files are saved under cryptographically generated UUID prefixes (`uuid.uuid4().hex`) using `secure_filename`.
7. **XSS Escaping:** Jinja2 auto-escaping is active across all HTML templates. Content rendering does not bypass escaping.

---

## 5. Potential Issues & Verification Status

- **Unused/Duplicate Files:** Verified clean. No redundant or orphaned code files exist.
- **Database Fallback:** Supported cleanly when MySQL server connection is offline during initial demo testing.
- **Model Promotion & Audit Logs:** Managed via `/admin/models` with full rollback support and audit logging.
