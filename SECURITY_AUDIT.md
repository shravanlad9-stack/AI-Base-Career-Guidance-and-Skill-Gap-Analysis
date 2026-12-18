# Security Audit Report

**Project:** AI-Based Career Guidance and Skill Gap Analysis System Using Machine Learning  
**Audit Date:** 2026-08-14  
**Status:** ALL CONTROLS VERIFIED & PASSING  

---

## Executive Summary

A comprehensive security assessment was conducted across all 40 system modules. The application enforces robust defense-in-depth security mechanisms including password hashing via `scrypt`, role-based access control (RBAC), parameterized SQL queries, strict file upload validation with UUID prefixing, and server-side session identity validation.

---

## Detailed Audit Findings & Controls

### 1. Authentication & Password Security
- **Status:** PASS
- **Finding:** User registration in [`routes/auth.py`](file:///d:/Project/routes/auth.py) uses `generate_password_hash(password, method='scrypt')`. Passwords are NEVER saved or logged in plain-text.
- **Verification:** Login verifies hashes using `check_password_hash`. Unauthenticated users are redirected to login.

### 2. Authorization & RBAC
- **Status:** PASS
- **Finding:** Admin routes (`/admin/*`) use the `@admin_required` decorator in [`utils/auth.py`](file:///d:/Project/utils/auth.py). Non-admin users attempting to access administrative features receive a `403 Forbidden` error.

### 3. Session Security
- **Status:** PASS
- **Finding:** Identity is stored server-side in `session['user_id']`. Form submission arguments cannot override user identity. Calling `/logout` triggers `session.clear()`.

### 4. SQL Injection Prevention
- **Status:** PASS
- **Finding:** All database operations in [`database/db.py`](file:///d:/Project/database/db.py) use parameterized tuple execution (`%s`). String concatenation for dynamic SQL queries is strictly prohibited.

### 5. Insecure Direct Object References (IDOR)
- **Status:** PASS
- **Finding:** All user-specific resource operations (`/profile/skills/delete/<id>`, `/education/delete/<id>`, `/resume/delete/<id>`, `/notifications/read/<id>`) enforce ownership checks: `WHERE user_id = session['user_id']`.

### 6. File Upload Security
- **Status:** PASS
- **Finding:** Resume uploads in [`routes/resume.py`](file:///d:/Project/routes/resume.py) enforce extension whitelisting (`.pdf`, `.docx`), size enforcement (< 5 MB), and safe file naming via `uuid.uuid4().hex` and `secure_filename`. Path traversal attacks are prevented.

### 7. Cross-Site Scripting (XSS) & Output Escaping
- **Status:** PASS
- **Finding:** Jinja2 auto-escaping is active across all templates. User inputs (full name, skills, bio, resume text) are safely escaped.

### 8. Logging & Secrets Management
- **Status:** PASS
- **Finding:** Sensitive keys use `.env` configuration. Passwords, auth tokens, and private resume text are never logged to `logs/application.log`.
