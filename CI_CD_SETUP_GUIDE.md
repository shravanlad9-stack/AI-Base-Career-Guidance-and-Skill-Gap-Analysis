# CI/CD Pipeline Setup Guide (GitHub Actions & Docker)

**Project:** AI-Based Career Guidance and Skill Gap Analysis System Using Machine Learning  
**Workflows:** [.github/workflows/ci.yml](file:///d:/Recharch%20Project/.github/workflows/ci.yml) and [.github/workflows/cd-prepare.yml](file:///d:/Recharch%20Project/.github/workflows/cd-prepare.yml)

> [!IMPORTANT]
> **Java Version Alignment Note:**
> Your root [pom.xml](file:///d:/Recharch%20Project/pom.xml) currently targets **Java 25** (`<java.version>25</java.version>`). Therefore, `.github/workflows/ci.yml` configures `java-version: '25'` (`temurin`) so Maven compiles without a target-release mismatch. If you change `<java.version>` in `pom.xml` to `21`, update `java-version` in `ci.yml`, `cd-prepare.yml`, and `Dockerfile` to `21` as well.
>
> **Verification Status:**
> - **Tested locally:** YAML syntax validation on `ci.yml`, `cd-prepare.yml`, and `docker-compose.yml`.
> - **Not yet executed locally or on GitHub Actions:** Local `.git` is not initialized yet, local machine has Java `1.8.0_45` (no `mvn`, no `docker`), so GitHub Actions execution and Docker builds have **not** run yet.

---

## 1. What CI/CD Means
- **CI (Continuous Integration):** Every time code is pushed or a pull request is opened, an automated server checks out the code, compiles it, runs all unit/integration tests, generates code coverage reports, and builds the executable JAR. Bugs are caught immediately before broken code enters `main`.
- **CD (Continuous Delivery / Deployment):** After CI passes, the tested artifact (JAR or Docker image) is packaged with environment-specific configuration and safely promoted to staging or production after approval.

---

## 2. Why GitHub Actions Is Used
- Built directly into GitHub repositories (no separate Jenkins server to maintain).
- Supports Ubuntu runners with **Temurin JDK**, **Maven dependency caching**, ephemeral **MySQL 8.0 service containers**, **JaCoCo artifact retention**, **environment approval gates**, and **Docker build verification**.

---

## 3. GitHub Repository Setup (Required First)
A local `.git` repository does not exist in `D:\Recharch Project` yet. On a workstation with `git` installed:

```powershell
cd "D:\Recharch Project"
git init -b main
git add .
git status   # Confirm .env, uploads/resumes/*, logs/*.log, target/, and model.onnx are NOT staged
git commit -m "Initial commit with Spring Boot app, CI/CD, and security/performance updates"
git remote add origin https://github.com/<your-username>/<your-repo>.git
git push -u origin main
```

---

## 4. Workflow Configuration Overview
1. **CI Workflow (`.github/workflows/ci.yml`):**
   - Triggers on `push` to `main`, `pull_request` to `main`, and manual `workflow_dispatch`.
   - Runs `build-and-test` (checkout, JDK 25 + Maven cache, compile, MySQL 8.0 schema/migration check, cached SHA-256-verified SBERT ONNX download, `mvn -B verify` with JaCoCo, `mvn -B -DskipTests package`, and artifact uploads) followed by `docker-build-check`.
2. **CD Preparation Workflow (`.github/workflows/cd-prepare.yml`):**
   - Triggered **only manually** (`workflow_dispatch`) targeting `staging` or `production`.
   - Validates required GitHub Environment Secrets without printing values, runs `mvn -B verify`, and packages a release bundle artifact (`app.jar`, Docker files, SQL scripts, backup scripts).

---

## 5. Required GitHub Secrets

Configure secrets in **GitHub Repository → Settings → Secrets and variables → Actions** (or under **Environments → staging / production**):

| Secret Name | Purpose |
|---|---|
| `DB_URL` | Production/staging JDBC URL (e.g., `jdbc:mysql://<host>:3306/career_guidance_db?useUnicode=true&characterEncoding=utf8&serverTimezone=UTC&sslMode=REQUIRED`) |
| `DB_USERNAME` | Least-privilege MySQL username |
| `DB_PASSWORD` | MySQL password (never hardcoded or echoed) |
| `APP_SECRET` | Application secret key / session signing secret |
| `MODEL_PATH` | Path to `model.onnx` on host/container (default `models/all-MiniLM-L6-v2/model.onnx`) |
| `DEPLOY_HOST` | Target server IP/hostname (for `cd-prepare.yml` / SSH deploy) |

*(Note: CI tests in `ci.yml` use an isolated ephemeral `mysql:8.0` container and H2 `MODE=MySQL`, never production MySQL.)*

---

## 6. Pipeline Stages ([ci.yml](file:///d:/Recharch%20Project/.github/workflows/ci.yml))
1. **Stage 1 — Checkout:** `actions/checkout@v4` pulls repository code.
2. **Stage 2 — Java & Maven Setup:** `actions/setup-java@v4` installs Temurin JDK 25 and caches `~/.m2/repository`.
3. **Stage 3 — Compilation:** `mvn -B compile test-compile` stops immediately on any syntax/type error.
4. **MySQL Schema & SBERT Prep:** Applies `database/schema.sql` and migrations (`001`, `002`) to the ephemeral CI MySQL container; downloads & SHA-256 verifies `all-MiniLM-L6-v2` ONNX files (cached by commit revision).
5. **Stage 4 & 5 — Automated Tests & JaCoCo Coverage:** `mvn -B verify` executes all JUnit/MockMvc/Security/SBERT tests and produces `target/site/jacoco/`.
6. **Stage 6 — Executable JAR Build:** `mvn -B -DskipTests package` builds and verifies `target/career-guidance-system-1.0.0.jar`.
7. **Stage 7 — Artifact Upload:** Uploads `career-guidance-jar`, `jacoco-coverage-report`, and `surefire-test-reports` (kept 14 days), then runs `docker build` verification.

---

## 7. How to Run the Workflow
- **Automatic:** Push to `main` or open/update a Pull Request targeting `main`.
- **Manual:** In GitHub, open the **Actions** tab → select **Java Spring Boot CI** → click **Run workflow** → choose branch `main` and click **Run workflow**.

---

## 8. How to Check Failed Builds
1. Open the **Actions** tab and click the failed workflow run (marked with a red `X`).
2. Click the failed job (`build-and-test` or `docker-build-check`) and expand the failed step.
3. Download the `surefire-test-reports` artifact from the run summary page to inspect detailed XML/TXT failure stack traces.

---

## 9. How to Download the JAR & Coverage Artifacts
1. Open a completed workflow run in GitHub **Actions**.
2. Scroll to the **Artifacts** section at the bottom.
3. Download `career-guidance-jar` (contains `career-guidance-system-1.0.0.jar`) and `jacoco-coverage-report` (extract and open `index.html` in a browser).

---

## 10. Docker Instructions

Files configured: [Dockerfile](file:///d:/Recharch%20Project/Dockerfile), [.dockerignore](file:///d:/Recharch%20Project/.dockerignore), and [docker-compose.yml](file:///d:/Recharch%20Project/docker-compose.yml).

```powershell
# 1. Ensure SBERT model files exist locally in models/all-MiniLM-L6-v2/
powershell -ExecutionPolicy Bypass -File scripts/download_sbert_model.ps1

# 2. Set database credentials in environment (never commit .env)
$env:DB_USER = "<your-db-user>"
$env:DB_PASSWORD = "<your-db-password>"
$env:MYSQL_ROOT_PASSWORD = "<strong-root-password>"
$env:SESSION_COOKIE_SECURE = "false"   # set "true" behind HTTPS reverse proxy

# 3. Start MySQL 8 + Spring Boot safely (persistent volumes mysql_data, uploads_data, app_logs)
docker compose up -d --build
```

---

## 11. Deployment Instructions (Linux / Cloud VM)
1. Provision a Linux VM (Ubuntu 24.04) with **Java 25 JRE** and **MySQL 8.0** (or Docker).
2. Download `career-guidance-jar` from GitHub Actions (or build via Docker), copy `models/all-MiniLM-L6-v2/` onto the server, and create `/var/lib/careerai/uploads/resumes` owned by a non-root service user.
3. Export `SPRING_PROFILES_ACTIVE=prod`, `DB_URL`, `DB_USER`, `DB_PASSWORD`, `UPLOAD_DIRECTORY`, `SBERT_MODEL_PATH`, `SBERT_VOCAB_PATH`, and `CAREERAI_DATASET_SEEDER_ENABLED=false` in a root-only systemd `EnvironmentFile`.
4. Start the JAR (`java -jar career-guidance-system-1.0.0.jar`) behind Nginx/Caddy with HTTPS TLS forwarding `X-Forwarded-Proto: https` to port `8080`.
5. Verify `GET https://your-domain/health` returns `UP`, `database: connected`, and `sbert_available: true`.

---

## 12. Common Errors and Solutions

| Error | Cause | Fix |
|---|---|---|
| `invalid target release: 25` | Runner JDK is 21 while `pom.xml` has `<java.version>25</java.version>` | Keep `java-version: '25'` in `ci.yml`, or change `pom.xml` `<java.version>` to `21`. |
| `Checksum mismatch` during SBERT download | Partial download or upstream cache corruption | Clear the `sbert-all-MiniLM-L6-v2-*` GitHub Actions cache and re-run. |
| `Access denied for user` in MySQL CI step | Wrong `DB_USERNAME` / `DB_PASSWORD` secret override | Check `DB_USERNAME`/`DB_PASSWORD` secrets or use CI test defaults. |
| `career-guidance-jar` artifact missing | `mvn verify` failed before packaging | Inspect `surefire-test-reports` and fix the failing test (do not skip tests). |
| `docker compose` fails on missing env var | `DB_USER` / `DB_PASSWORD` / `MYSQL_ROOT_PASSWORD` unset | Export required env vars or pass `--env-file` (uncommitted). |
