# Java Spring Boot Project Setup Report

**Project Title:** AI-Based Career Guidance and Skill Gap Analysis System Using Machine Learning  
**Maven Artifact:** `com.career:career-guidance-system:1.0.0` ([pom.xml](file:///d:/Recharch%20Project/pom.xml))  

---

## 1. Runtime & Framework Versions
- **Java Runtime / Compiler:** **Java 25** (`JDK 25.0.5.1+2` Eclipse Temurin, `<java.version>25</java.version>` in `pom.xml`, upgraded from the earlier Java 21 baseline).
- **Spring Boot Version:** **Spring Boot `3.5.16`** (`spring-boot-starter-parent`).
- **Build Tool:** **Apache Maven `3.9.9`**.

---

## 2. Maven Dependencies (`pom.xml`)
- **Web, Security & Monitoring:** `spring-boot-starter-web`, `spring-boot-starter-security`, `spring-boot-starter-validation`, `spring-boot-starter-actuator`
- **Persistence:** `spring-boot-starter-data-jpa`, `com.mysql:mysql-connector-j` (runtime)
- **Templates & Legacy Compatibility:** `com.hubspot.jinjava:jinjava:2.8.4` (renders the existing 43 Jinja2 HTML templates cleanly instead of rewriting all templates into Thymeleaf), `com.lambdaworks:scrypt:1.4.0`
- **Document & ML Processing:** `org.apache.pdfbox:pdfbox:3.0.8`, `org.apache.poi:poi-ooxml:6.0.0`, `com.microsoft.onnxruntime:onnxruntime:1.25.0`
- **Testing & Coverage:** `spring-boot-starter-test`, `spring-security-test`, `com.h2database:h2` (`test` scope), `jacoco-maven-plugin:0.8.14`

---

## 3. Project Structure (`src/main/java/com/career/`)
Adjusted package root from `com.careerguidance` to `com.career` matching the verified codebase:
- [CareerApplication.java](file:///d:/Recharch%20Project/src/main/java/com/career/CareerApplication.java) (`@SpringBootApplication`, `@ConfigurationPropertiesScan`)
- `config/` (`CareerAiProperties`, `DatasetSeeder`)
- `controller/` (`HealthController`, `HomeController`, `AuthController`, `ProfileController`, `ResumeController`, `CareerController`, `SkillGapRoadmapController`, `AnalyticsController`, `NotificationController`, `SearchController`, `AdminController`, `AdminMonitoringController`, `GlobalErrorHandler`)
- `entity/` & `repository/` (`UserEntity`, `ProfileEntity`, `ResumeEntity`, `SkillEntity`, `UserSkillEntity`, `CareerEntity`, `CareerSkillEntity`, 7 `JpaRepository` interfaces, and `SqlAccess`)
- `security/` (`SecurityConfiguration`, `CredentialPasswordEncoder`, `DatabaseUserDetailsService`, `AuthenticationRedirectHandler`, `SecurityRateLimitFilter`, `SecurityAuditListener`)
- `service/`, `nlp/`, `matching/`, `monitoring/`, `util/`
- **Resources (`src/main/resources/`):** [application.properties](file:///d:/Recharch%20Project/src/main/resources/application.properties), [application-dev.properties](file:///d:/Recharch%20Project/src/main/resources/application-dev.properties), [application-test.properties](file:///d:/Recharch%20Project/src/main/resources/application-test.properties), [application-prod.properties](file:///d:/Recharch%20Project/src/main/resources/application-prod.properties), `logback-spring.xml`, `templates/` (`43` HTML templates), `static/` (`css/`, `js/`)
- **Tests (`src/test/java/com/career/`):** `27` test classes including [CareerApplicationTests.java](file:///d:/Recharch%20Project/src/test/java/com/career/CareerApplicationTests.java) and `src/test/resources/test-schema.sql`.
- **Original Python Archive Preserved:** `app.py`, `routes/`, `services/`, `ml/`, `utils/`, `config.py`, `database/` remain untouched.

---

## 4. Database & Profile Configuration Status
- **Environment Variable Mapping:** Supports `DB_URL`, `DB_HOST`, `DB_PORT`, `DB_NAME` (`career_guidance_db`), `${DB_USERNAME:${DB_USER}}`, and `${DB_PASSWORD}` with `spring.config.import=optional:file:.env[.properties]`. No credentials are hardcoded.
- **Hibernate Mode (`ddl-auto=none`):** Deliberately uses `spring.jpa.hibernate.ddl-auto=none` and `spring.sql.init.mode=never` rather than `create`/`create-drop` or `validate`, because existing Python MySQL tables use `INT` primary keys (`id`) while JPA entities map `Long` IDs (so strict `validate` would raise type mismatches without altering the production MySQL schema). All existing records remain untouched.
- **Profiles Configured:**
  - `application.properties` (default MySQL `8.0` via `.env`/env vars, port `8080`, `5 MB` resume / `16 MB` multipart limits)
  - `application-dev.properties` (`DEBUG` logging, `allow-legacy-plaintext=true`, `SESSION_COOKIE_SECURE=false`)
  - `application-test.properties` (`career_guidance_test_db`, `allow-legacy-plaintext=false`)
  - `application-prod.properties` (Pooled HikariCP, `SESSION_COOKIE_SECURE=true`, `allow-legacy-plaintext=false`, error trace suppression, `logs/career-guidance.log`)
- **Live MySQL Connectivity Verified:** Probed `GET /api/health` on the running Spring Boot server -> `"status": "UP"`, `"database": "connected"` (`9 ms`), `"sbert_status": "ready"`.

---

## 5. Build, Packaging & Test Results
Executed directly after all configuration and health endpoint additions:
- **`mvn -B clean test`:** **63 tests run, 0 failures, 0 errors, 0 skipped** across **27 test classes** (`BUILD SUCCESS`), including [CareerApplicationTests.java](file:///d:/Recharch%20Project/src/test/java/com/career/CareerApplicationTests.java) verifying Spring context startup, `CareerApplication` bean loading, and unauthenticated `200 OK` responses on `/api/health` and `/health`.
- **`mvn -B clean package`:** **63 tests passed, 0 failures**, packaged executable fat JAR at `target/career-guidance-system-1.0.0.jar` (`134,074,242` bytes) (`BUILD SUCCESS`).
- **Live Server Startup (`java -jar target\career-guidance-system-1.0.0.jar`):** Started Tomcat on port `8080`, connected to live MySQL `career_guidance_db`, initialized `OnnxSbertService` (`384` dims, `495 ms`), and returned HTTP `200 UP` on `GET /api/health` without exposing credentials or internal filesystem paths.

---

## 6. Remaining Setup Work / Notes
1. **Java 21 vs. Java 25 Alignment:** If an external host only provides JDK 21 (rather than JDK 25), update `<java.version>21</java.version>` in [pom.xml](file:///d:/Recharch%20Project/pom.xml) and `Dockerfile` / `.github/workflows/ci.yml`, then re-run `mvn -B clean package`.
2. **Container Build Verification:** Run `docker compose up -d --build` on a host with Docker Engine installed (`docker` CLI is absent locally).
3. **Production Deployment Checks:** Configure strong production environment variables (`DB_PASSWORD`, `DB_USERNAME`/`DB_USER`, `SESSION_COOKIE_SECURE=true`) and run with `--spring.profiles.active=prod`.
