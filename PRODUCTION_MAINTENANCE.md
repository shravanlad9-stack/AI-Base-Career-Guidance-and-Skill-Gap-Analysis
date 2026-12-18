# Production Monitoring, Maintenance, Backup & Recovery Guide

**Project:** AI-Based Career Guidance and Skill Gap Analysis System Using Machine Learning  
**Runtime Stack:** Spring Boot `3.5.16` (Maven `pom.xml` targets Java 25; Spring Security, Spring Data JPA/Hibernate, MySQL 8, Jinjava, PDFBox `3.0.8`, Apache POI `6.0.0`, ONNX Runtime `1.25.0` with `all-MiniLM-L6-v2`).

> [!IMPORTANT]
> **Verification Boundary:**
> - **Tested in this workspace:** Resume backup/deduplication (`scripts/backup_resumes.ps1`), resume recovery (`scripts/restore_resumes.ps1`), maintenance inspection (`scripts/maintenance_check.ps1`), and SBERT ONNX SHA-256 verification (`models/all-MiniLM-L6-v2/model.onnx` and `vocab.txt`).
> - **Not yet executed at runtime in this workspace:** Spring Boot startup, `/actuator/health`, `/actuator/metrics`, Logback runtime file creation, `mvn clean test`, MySQL `mysqldump` backup/restore, and live SBERT reload/inference remain **unverified at runtime** here because the local machine only has Java `1.8.0_45` and no `mvn` executable. Re-build and run the verification steps below on a JDK 25 + Maven + MySQL host before signing off production readiness.

---

## 1. Application & SBERT Monitoring Setup

### 1.1 Endpoints Implemented
1. **`GET /health`** ([HealthController.java](file:///d:/Recharch%20Project/src/main/java/com/career/controller/HealthController.java)) — public probe returning:
   - `status` (`UP` or `DEGRADED`), `database` (`connected` / `unavailable`), `database_latency_ms`
   - `sbert_available`, `sbert_status`, `sbert_model`, `embedding_dimension`
   - `sbert_metrics`: `load_time_ms`, `loaded_at`, `inference_count`, `failure_count`, `cache_hits`, `cache_size`, `last_latency_ms`, `avg_latency_ms`, `last_error`
   - `jvm`: `memory_used_mb`, `memory_max_mb`, `available_processors`, `system_load_average`, `uptime_seconds`
2. **Spring Boot Actuator** (`spring-boot-starter-actuator` in [pom.xml](file:///d:/Recharch%20Project/pom.xml)):
   - `GET /actuator/health` (public; detailed components shown only to authorized `ADMIN` sessions via `management.endpoint.health.show-details=when_authorized`), backed by MySQL (`db`), `diskSpace`, and custom [SbertHealthIndicator.java](file:///d:/Recharch%20Project/src/main/java/com/career/monitoring/SbertHealthIndicator.java).
   - `GET /actuator/metrics` and `GET /actuator/info` (restricted to `ROLE_ADMIN` in [SecurityConfiguration.java](file:///d:/Recharch%20Project/src/main/java/com/career/security/SecurityConfiguration.java)).
     - Key JVM/HTTP/DB metrics: `/actuator/metrics/jvm.memory.used`, `/actuator/metrics/process.cpu.usage`, `/actuator/metrics/system.cpu.usage`, `/actuator/metrics/http.server.requests`, `/actuator/metrics/hikaricp.connections.active`.
3. **Admin Monitoring & Model Reload API** ([AdminMonitoringController.java](file:///d:/Recharch%20Project/src/main/java/com/career/controller/AdminMonitoringController.java), `ADMIN` only):
   - `GET /api/admin/monitoring` — SBERT metrics, resume storage count/MB, and failed resume count.
   - `POST /api/admin/sbert/reload` — reloads `OnnxSbertService` from disk without restarting the JVM (useful after restoring missing model files).

### 1.2 SBERT Monitoring Rules
- `OnnxSbertService` never returns dummy vectors. If `model.onnx` or `vocab.txt` is missing/corrupted, `sbert_available` becomes `false`, `/actuator/health` reports `sbert` as `OUT_OF_SERVICE`, and `CareerMatchingService` falls back transparently to rule-only scoring (`rule_based_weight: 1.0`).

---

## 2. Error & Security Logging Configuration

Logback is configured in [logback-spring.xml](file:///d:/Recharch%20Project/src/main/resources/logback-spring.xml):

| Log File | Contents | Retention |
|---|---|---|
| `logs/career-guidance.log` | Application info/warn/error events (`prod`: root `WARN`, `com.career` `INFO`) | 10 MB/file, 14 archives |
| `logs/career-guidance-error.log` | `ERROR`-level events only (DB errors, resume/NLP failures, SBERT failures, unhandled 500s) | 10 MB/file, 30 archives |
| `logs/career-security.log` | Authentication successes and failures via [SecurityAuditListener.java](file:///d:/Recharch%20Project/src/main/java/com/career/security/SecurityAuditListener.java) | 10 MB/file, 30 archives |

### Privacy & Security Logging Guarantees
- **Authentication:** `SecurityAuditListener` masks emails (`st***@example.com`) and logs the exception class (`BadCredentialsException`, etc.). **Passwords are never logged.**
- **Database Errors:** [SqlAccess.java](file:///d:/Recharch%20Project/src/main/java/com/career/repository/SqlAccess.java) logs SQL operation type, truncated SQL snippet, and root cause message without printing bound parameter values.
- **Resume & NLP Errors:** [ResumeService.java](file:///d:/Recharch%20Project/src/main/java/com/career/service/ResumeService.java) and [SkillExtractionService.java](file:///d:/Recharch%20Project/src/main/java/com/career/service/SkillExtractionService.java) log failure metadata (`resumeId`, `inputLength`) without dumping private resume text.
- **API & Slow Request Tracking:** [ApiRequestLoggingFilter.java](file:///d:/Recharch%20Project/src/main/java/com/career/monitoring/ApiRequestLoggingFilter.java) logs `4xx`/`5xx` responses and requests taking $\ge$ `2000 ms` on `/api/**`, `/admin/**`, and `/resume/**` without logging request payloads.
- **Error Responses:** [GlobalErrorHandler.java](file:///d:/Recharch%20Project/src/main/java/com/career/controller/GlobalErrorHandler.java) and [application-prod.properties](file:///d:/Recharch%20Project/src/main/resources/application-prod.properties) suppress stack traces and internal exception messages (`include-stacktrace=never`, `include-message=never`).

---

## 3. Database Backup & Restoration Procedure

### 3.1 What is Preserved
Using `--single-transaction --routines --triggers --events`, `mysqldump` consistently backs up all 24 InnoDB tables and foreign-key relationships in `career_guidance_db`, including:
- User accounts and profiles (`users`, `profiles`, `education`, `experience`, `projects`, `certifications`)
- Careers and taxonomy (`careers`, `career_aliases`, `skills`, `skill_aliases`, `career_skills`, `learning_resources`)
- Extracted skills & resumes (`resumes`, `user_skills`)
- Recommendations, gaps, and learning roadmaps (`recommendations`, `skill_gap_analysis`, `skill_gaps`, `roadmaps`, `roadmap_nodes`)
- Audit/activity logs (`activity_logs`, `notifications`, `model_registry`, `model_audit_logs`)

### 3.2 Run a Safe Database Backup
Set credentials in environment variables (never on the CLI or in committed files):
```powershell
$env:DB_HOST = "localhost"
$env:DB_PORT = "3306"
$env:DB_NAME = "career_guidance_db"
$env:DB_USER = "<backup-user>"
$env:DB_PASSWORD = "<backup-password>"

powershell -ExecutionPolicy Bypass -File scripts/backup_mysql.ps1 -BackupDir "D:\careerai-backups\db" -MysqldumpPath "C:\Program Files\MySQL\MySQL Server 8.0\bin\mysqldump.exe"
```

### 3.3 Schedule Regular Backups (Windows Task Scheduler Example)
Schedule daily at 02:00 AM using a dedicated least-privilege MySQL backup account (`SELECT, LOCK TABLES, SHOW VIEW, EVENT, TRIGGER`):
```powershell
schtasks /Create /TN "CareerAI_Daily_DB_Backup" /TR "powershell -NoProfile -ExecutionPolicy Bypass -File \"D:\Recharch Project\scripts\backup_mysql.ps1\" -BackupDir \"D:\careerai-backups\db\"" /SC DAILY /ST 02:00
```
*(Store `DB_USER` and `DB_PASSWORD` in the service account's user environment or Windows Credential Manager, never inside the task argument string.)*

### 3.4 Database Restoration Instructions
Always restore first to a **disposable test database** (e.g., `career_guidance_restore_test`) to verify integrity before touching production:
```powershell
powershell -ExecutionPolicy Bypass -File scripts/restore_mysql.ps1 `
  -BackupFile "D:\careerai-backups\db\career_guidance_db_YYYYMMDD_HHMMSS.sql" `
  -TargetDatabase "career_guidance_restore_test" `
  -MysqlPath "C:\Program Files\MySQL\MySQL Server 8.0\bin\mysql.exe" `
  -ConfirmRestore
```

---

## 4. Resume File Backup & Recovery Procedure

Uploaded PDF and DOCX files are referenced by MySQL via `resumes.stored_filename` (UUID-prefixed filenames). Restoring files with their exact `stored_filename` preserves all `users` → `resumes` relationships.

### 4.1 Deduplicated Resume Backup
[backup_resumes.ps1](file:///d:/Recharch%20Project/scripts/backup_resumes.ps1) computes SHA-256 hashes (`manifest.json`), copies only new or modified `.pdf`/`.docx` files into `backups/resumes/files/`, and records a point-in-time `snapshot_<timestamp>.json`—avoiding duplicate copies of unchanged files:
```powershell
powershell -ExecutionPolicy Bypass -File scripts/backup_resumes.ps1 `
  -SourceDir "D:\careerai-data\uploads\resumes" `
  -BackupRoot "D:\careerai-backups\resumes"
```
**Security:** Restrict NTFS/POSIX permissions on both `UPLOAD_DIRECTORY` and the backup folder so only the application service account and backup administrator can read resume files.

### 4.2 Resume File Recovery
Restore missing files from the latest snapshot (or pass `-SnapshotFile`) without overwriting intact files:
```powershell
powershell -ExecutionPolicy Bypass -File scripts/restore_resumes.ps1 `
  -BackupRoot "D:\careerai-backups\resumes" `
  -TargetDir "D:\careerai-data\uploads\resumes"
```

---

## 5. Application Maintenance Audit & Checklist

### 5.1 Observed Maintenance Findings
1. **Java Runtime & Build Tooling:** `pom.xml` targets **Java 25** (`spring-boot-starter-parent 3.5.16`). Ensure all build/runtime hosts run **JDK 25** and **Maven 3.9+** (do not run on Java 8).
2. **Dependency Hygiene:**
   - `spring-boot-starter-validation` is declared in `pom.xml` without `@Valid` annotations in controllers (safe to retain for future input DTO validation).
   - Monitor CVEs via `mvn dependency-check:check` or GitHub Dependabot when online; update patch versions of `pdfbox`, `poi-ooxml`, `onnxruntime`, and `mysql-connector-j` inside `pom.xml` properties and re-run `mvn test`.
3. **Security Hygiene:**
   - `CredentialPasswordEncoder` still retains a legacy plaintext password fallback (line 62) for unhashed pre-migration rows. Schedule a database audit to reset any remaining non-BCrypt accounts, then remove the plaintext fallback.
   - Ensure `SESSION_COOKIE_SECURE=true` is active behind HTTPS termination in production.
4. **Database Performance:**
   - Core foreign keys and lookup columns (`idx_users_email`, `idx_notif_user`, `idx_activity_user`) are indexed in `schema.sql`. Keep `spring.jpa.open-in-view=false` and HikariCP sizing (`DB_POOL_MAX=15`) tuned to MySQL `max_connections`.
5. **Unused / Legacy Code:**
   - Python files (`app.py`, `routes/`, `ml/`) and `java-backend/` are migration reference artifacts outside the root Maven build; exclude them from runtime deployments (handled by `.dockerignore` and `Dockerfile`).
6. **Storage Usage:**
   - Run `scripts/maintenance_check.ps1` weekly to track `uploads/resumes` size and log archive caps (`maxHistory` / `totalSizeCap` configured in `logback-spring.xml`).

### 5.2 Routine Maintenance Checklist
- **Daily:** Verify `/health` (`UP`, `database: connected`, `sbert_available: true`), verify automated DB & resume backup completion, scan `logs/career-guidance-error.log` for new errors.
- **Weekly:** Run `powershell -ExecutionPolicy Bypass -File scripts/maintenance_check.ps1 -AppUrl https://your-domain`. Check disk space on upload and backup volumes.
- **Monthly:** Perform a non-destructive restore drill into `career_guidance_restore_test` and a temporary resume restore folder; review `logs/career-security.log` for repeated failed login attempts; check Maven dependency security advisories.

---

## 6. Recovery Testing Runbook (Safe Test Environment)

Run these 7 checks in a **staging/test environment** after installing JDK 25, Maven 3.9+, and MySQL 8:

1. **Application Restart:** Stop and start `java -jar target/career-guidance-system-1.0.0.jar --spring.profiles.active=prod`; verify `/health` and `/actuator/health` return `UP`.
2. **Database Reconnection:** Restart the test MySQL service while the app is running; confirm HikariCP recovers and `/health` transitions back to `database: connected`.
3. **Database Restoration:** Run `scripts/backup_mysql.ps1`, restore to `career_guidance_restore_test` via `scripts/restore_mysql.ps1 -ConfirmRestore`, and verify row counts on `users`, `resumes`, `user_skills`, `careers`, and `roadmaps`.
4. **Resume File Recovery:** Delete a test file from a staging upload folder, run `scripts/restore_resumes.ps1`, and confirm `/resume/preview/{id}` downloads the file cleanly.
5. **SBERT Model Reloading:** Trigger `POST /api/admin/sbert/reload` as an `ADMIN` user and verify `sbert.available == true` and `embedding_dimension == 384`.
6. **User Login After Restart:** Log in with a test student account via `/login` and confirm session authentication succeeds and `logs/career-security.log` logs masked email only.
7. **Complete Career Recommendation Workflow:** Upload a sample PDF/DOCX resume → verify NLP skill extraction → confirm skills → run `/recommendations` (check `semantic_available: true`) → check `/skill-gap` → generate/update `/roadmap`.

---

## 7. Troubleshooting Guide

| Symptom | Likely Cause | Resolution |
|---|---|---|
| `UnsupportedClassVersionError` on startup | Running with Java 8/11/17 instead of JDK 25 | Install JDK 25, update `JAVA_HOME` and `PATH`, verify `java -version`. |
| `/health` shows `"database": "unavailable"` | MySQL stopped, wrong `DB_*` env vars, or firewall block | Verify MySQL service, test credentials, check `logs/career-guidance-error.log`. |
| `/health` shows `"sbert_available": false` | Missing/corrupt `model.onnx` or `vocab.txt` | Run `scripts/download_sbert_model.ps1`, verify hash, then `POST /api/admin/sbert/reload` or restart app. |
| `notifications` mark-read returns SQL error | Legacy DB missing `notifications.read_at` | Apply `database/migrations/001_add_notifications_read_at.sql`. |
| Resume upload rejected (`413` or validation error) | File > 5 MB, encrypted PDF, or spoofed extension | Verify valid PDF/DOCX magic bytes and size $\le$ `MAX_RESUME_BYTES`. |
| Login loop / session lost behind HTTPS proxy | Missing `X-Forwarded-Proto` or `SESSION_COOKIE_SECURE=true` over plain HTTP | Set `X-Forwarded-Proto: https` on Nginx/Caddy, or set `SESSION_COOKIE_SECURE=false` for local HTTP testing only. |
