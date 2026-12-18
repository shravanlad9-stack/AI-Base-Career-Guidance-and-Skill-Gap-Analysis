# Deployment Documentation

**Project:** AI-Based Career Guidance and Skill Gap Analysis System Using Machine Learning  
**Artifact:** `target/career-guidance-system-1.0.0.jar`

---

## 1. Runtime & Build Requirements
- **Java:** **JDK 25** (matching `<java.version>25</java.version>` in [pom.xml](file:///d:/Recharch%20Project/pom.xml); Spring Boot `3.5.16`).
- **Maven:** **Apache Maven 3.9+** (for building from source).
- **Database:** **MySQL 8.0** (InnoDB, `utf8mb4`).
- **Optional Container Runtime:** Docker Engine + Docker Compose v2.

---

## 2. MySQL Database Setup
1. **Fresh Database (run once):**
   ```powershell
   mysql -u root -p < database/schema.sql
   ```
2. **Existing Database (non-destructive migrations):**
   ```powershell
   mysql -u root -p < database/migrations/001_add_notifications_read_at.sql
   mysql -u root -p < database/migrations/002_performance_indexes.sql
   ```
3. Create a least-privilege application user (`SELECT, INSERT, UPDATE, DELETE` on `career_guidance_db`). Hibernate uses `ddl-auto=none` and never drops or alters tables.

---

## 3. Environment Configuration
Set via process environment variables (or `.env` for Docker Compose; never commit `.env`):

| Variable | Purpose / Default |
|---|---|
| `SPRING_PROFILES_ACTIVE` | Set to `prod` in production (`application-prod.properties`) |
| `PORT` | HTTP bind port (`8080`) |
| `DB_HOST`, `DB_PORT`, `DB_NAME` | MySQL host/port/DB (`localhost`, `3306`, `career_guidance_db`) |
| `DB_URL` | Optional explicit JDBC URL (overrides `DB_HOST`/`DB_PORT`/`DB_NAME`) |
| `DB_USER`, `DB_PASSWORD` | Required MySQL credentials |
| `DB_SSL_MODE` | `PREFERRED` (or `REQUIRED` for remote MySQL; `DISABLED` inside private Docker network) |
| `UPLOAD_DIRECTORY` | Persistent resume storage path (`/var/lib/careerai/uploads/resumes`) |
| `MAX_RESUME_BYTES` | `5242880` (5 MiB) |
| `SBERT_ENABLED`, `SBERT_MODEL_PATH`, `SBERT_VOCAB_PATH` | `true`, `models/all-MiniLM-L6-v2/model.onnx`, `models/all-MiniLM-L6-v2/vocab.txt` |
| `CAREERAI_DATASET_SEEDER_ENABLED` | `false` in `prod` after initial seed (`true` on first empty DB start) |
| `ALLOW_LEGACY_PLAINTEXT` | `false` in `prod` |
| `SESSION_COOKIE_SECURE` | `true` behind HTTPS TLS (`false` only for local HTTP tests) |

---

## 4. Direct JAR Production Deployment
```powershell
powershell -ExecutionPolicy Bypass -File scripts/download_sbert_model.ps1
mvn clean package
powershell -ExecutionPolicy Bypass -File scripts/deploy_prod.ps1
```
Run behind Nginx/Caddy/Cloud Load Balancer terminating TLS 1.2/1.3 and forwarding `X-Forwarded-Proto: https` to `127.0.0.1:8080`.

---

## 5. Docker Deployment
See [DOCKER_DEPLOYMENT_GUIDE.md](file:///d:/Recharch%20Project/DOCKER_DEPLOYMENT_GUIDE.md):
```bash
cp .env.example .env   # edit credentials
docker compose build
docker compose up -d
docker compose ps
```
*(Never run `docker compose down -v` in normal maintenance, as `-v` deletes persistent database and resume volumes.)*

---

## 6. CI/CD Pipeline (GitHub Actions)
See [CI_CD_SETUP_GUIDE.md](file:///d:/Recharch%20Project/CI_CD_SETUP_GUIDE.md):
- [.github/workflows/ci.yml](file:///d:/Recharch%20Project/.github/workflows/ci.yml): Automated compile, MySQL 8 schema/migration check, cached SHA-256 SBERT download, `mvn -B verify` (tests + JaCoCo), `package`, artifact upload, and `docker build` check.
- [.github/workflows/cd-prepare.yml](file:///d:/Recharch%20Project/.github/workflows/cd-prepare.yml): Manual `workflow_dispatch` release preparation gated by GitHub Environment secrets.

---

## 7. Operations & Backups
- **Health:** `GET /health` and `GET /actuator/health`
- **Backups:** `scripts/backup_mysql.ps1` and `scripts/backup_resumes.ps1` (see [PRODUCTION_MAINTENANCE.md](file:///d:/Recharch%20Project/PRODUCTION_MAINTENANCE.md))
- **Benchmark:** `scripts/benchmark_java_endpoints.ps1`
