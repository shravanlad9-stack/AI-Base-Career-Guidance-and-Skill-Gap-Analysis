# Docker Containerization & Deployment Guide

**Project:** AI-Based Career Guidance and Skill Gap Analysis System Using Machine Learning  
**Files:** [Dockerfile](file:///d:/Recharch%20Project/Dockerfile), [.dockerignore](file:///d:/Recharch%20Project/.dockerignore), [docker-compose.yml](file:///d:/Recharch%20Project/docker-compose.yml), [.env.example](file:///d:/Recharch%20Project/.env.example)

> [!IMPORTANT]
> **Java Version & Verification Status:**
> - Root [pom.xml](file:///d:/Recharch%20Project/pom.xml) currently targets **Java 25** (`<java.version>25</java.version>`), so `Dockerfile` uses `maven:3.9-eclipse-temurin-25` and `eclipse-temurin:25-jre`. (If you change `pom.xml` to Java 21, update both base images in `Dockerfile` to `21`.)
> - **Validated locally:** `docker-compose.yml` YAML syntax and presence of `models/all-MiniLM-L6-v2/model.onnx` + `vocab.txt` (SHA-256 verified).
> - **Not yet executed locally:** Docker is not installed on this Windows machine, so `docker compose build`, `docker compose up -d`, and container workflow tests have **not** run here yet.

---

## 1. Architecture Inside Docker

- **`app` container:** Builds and runs `career-guidance-system-1.0.0.jar` as non-root user `careerai` on port `8080`, connects to MySQL using hostname `db` over the private `careerai-net` bridge network, reads `./models` read-only (`/app/models`), and writes resumes to the persistent `uploads_data` volume.
- **`db` container:** Runs `mysql:8.0` on `careerai-net` (not exposed on host ports by default), stores data in the persistent `mysql_data` volume, and initializes `database/schema.sql` **only** when `mysql_data` is brand new.

---

## 2. Before Starting: Prepare `.env` and SBERT Model

1. **Ensure SBERT ONNX files exist locally** (already verified in `models/all-MiniLM-L6-v2/`):
   ```powershell
   powershell -ExecutionPolicy Bypass -File scripts/download_sbert_model.ps1
   ```
2. **Create `.env` from `.env.example`** (never commit `.env`; it is listed in `.gitignore`):
   ```powershell
   Copy-Item .env.example .env
   ```
   Edit `.env` and replace `DB_USER`, `DB_PASSWORD`, and `MYSQL_ROOT_PASSWORD` with strong local/production passwords.
   - Set `SESSION_COOKIE_SECURE=false` when testing locally over `http://localhost:8080`.
   - Set `SESSION_COOKIE_SECURE=true` behind an HTTPS reverse proxy in production.

*(If connecting to an **external** existing MySQL server instead of the Compose `db` container, set `DB_URL` / `DB_HOST` / `DB_USER` / `DB_PASSWORD` to point to that server and run only the `app` service or remove `depends_on: db`.)*

---

## 3. Essential Docker Compose Commands (Simple English)

### Build images
```bash
docker compose build
```
Compiles the Java Spring Boot project inside a temporary Maven container and creates a clean runtime image containing only the JAR, JRE, and experiment results.

### Start services in the background
```bash
docker compose up -d
```
Starts the `db` (MySQL 8.0) container first, waits until the MySQL health check passes, and then starts the `app` (Spring Boot) container on `http://localhost:8080`.

### Check running containers
```bash
docker compose ps
```
Shows whether `db` and `app` are `running (healthy)` and which ports are mapped.

### View application logs
```bash
docker compose logs -f app
```
Streams live Spring Boot, security, resume processing, and SBERT loading logs (`Ctrl+C` exits without stopping containers).

### View database logs
```bash
docker compose logs -f db
```
Streams live MySQL startup, health, and connection logs.

### Stop services safely
```bash
docker compose down
```
Stops and removes the **containers and network**, while **keeping** your persistent volumes (`mysql_data`, `uploads_data`, `app_logs`) safe!

> [!CAUTION]
> **Stopping Containers vs Deleting Persistent Volumes:**
> - `docker compose down` is **safe** — your database rows and uploaded resumes remain intact in `mysql_data` and `uploads_data`.
> - **`docker compose down -v` DELETES ALL VOLUMES** (`mysql_data` and `uploads_data`), permanently erasing all MySQL records and uploaded resumes! **Never run `docker compose down -v` during normal maintenance or deployment.**

---

## 4. Verifying the Docker Deployment (Test Data Checklist)

After running `docker compose up -d`:
1. Confirm `docker compose ps` shows both `db` and `app` as `healthy`.
2. Check health endpoint:
   ```bash
   curl http://localhost:8080/health
   ```
   Verify `"status": "UP"`, `"database": "connected"`, and `"sbert_available": true`.
3. Open `http://localhost:8080` in your browser and test with **test data only**:
   - Register a new student account and log in.
   - Upload a test PDF or DOCX resume, verify text extraction and NLP skills.
   - Open **Matches** (`/recommendations`) and confirm SBERT semantic matching works.
   - Open **Skill Gap** (`/skill-gap`), **Roadmap** (`/roadmap`), and **Dashboard** (`/dashboard`).
4. **Restart persistence test:** Run `docker compose restart app`, log back in, and verify the uploaded resume preview (`/resume/preview/{id}`) and MySQL records are still intact.

---

## 5. Linux / Cloud VM Production Deployment Checklist

- **Docker Install:** Install Docker Engine + Docker Compose v2 plugin (`docker compose version`) on Ubuntu/Debian/RHEL.
- **Firewall:** Allow ports `80` and `443` (Nginx/Caddy reverse proxy); keep port `3306` closed externally and restrict `8080` to `127.0.0.1:8080:8080` when proxied.
- **HTTPS / Reverse Proxy:** Terminate TLS at Nginx/Caddy forwarding `X-Forwarded-Proto: https` to `http://127.0.0.1:8080`, and set `SESSION_COOKIE_SECURE=true` in `.env`.
- **Restart Policy:** `restart: unless-stopped` is configured on both `db` and `app`.
- **Database & Resume Backups:**
  - Back up MySQL from the `db` container without touching live data:
    ```bash
    docker compose exec -T db mysqldump -u"$DB_USER" -p"$DB_PASSWORD" --single-transaction career_guidance_db > backup_$(date +%Y%m%d).sql
    ```
  - Back up `uploads_data` volume periodically (`docker run --rm -v <project>_uploads_data:/data:ro -v $(pwd)/backups:/backup alpine tar czf /backup/resumes_$(date +%Y%m%d).tar.gz -C /data .`).
