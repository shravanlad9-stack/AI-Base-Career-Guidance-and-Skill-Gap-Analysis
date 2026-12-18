# CareerAI Java Backend

Separate Java backend foundation for the existing **AI-Based Career Guidance and Skill Gap Analysis System Using Machine Learning**. The original Flask application remains in the parent folder and is not changed by this project.

## Stack

- Java 25
- Spring Boot 3.5.16
- Maven
- MySQL Connector/J, Spring Data JPA, Spring Security, Spring Web, and Validation
- Jinjava to render the existing Flask/Jinja pages without changing their HTML

Thymeleaf is omitted because the current frontend uses Jinja syntax. The existing HTML templates and CSS/JavaScript assets are copied into `src/main/resources`; the copied logout button keeps its styling and submits a CSRF-protected POST.

## Database safety

The app reads `DB_URL` or `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER`, and `DB_PASSWORD` from the process environment. For local runs it can also read the existing parent project's `../.env` properties file or a local `java-backend/.env` file. Do not commit either file.

Hibernate is configured with `ddl-auto=validate`, and Spring SQL initialization is disabled. Startup validates the mapped tables and columns; `/health` runs a read-only `SELECT 1`. This project does not create, alter, seed, or delete database data. The current schema inventory contains 24 tables in `career_guidance_db`, each mapped to a JPA entity and repository; see [SCHEMA_MAPPING.md](SCHEMA_MAPPING.md) for the live table/column/FK inventory and relationship decisions.

## Run

Install a JDK 25 and Maven, then from this folder run:

```powershell
mvn spring-boot:run
```

If local credentials are not already exported, copy `.env.example` to `.env` and replace its sample credentials. The server uses port 8080 by default. Open `http://localhost:8080/` for the original landing page and `http://localhost:8080/health` for a JPA-backed database probe.

The existing homepage, login, registration, admin login alias, dashboard templates, and static assets are served now. Other Flask feature routes remain for later module-by-module migration.

## Authentication

The shared Flask login and registration pages are rendered from the copied templates. Registration inserts the existing `users` and `profiles` rows and logs `USER_REGISTERED`; new accounts receive only the existing `student` role. Admin accounts continue to use `users.role='admin'` and the shared credentials form (the existing Flask app has no separate admin table or separate admin credential flow). `/admin/login` presents the same existing form, while `/admin/**` and `/api/admin/**` require `ROLE_ADMIN`.

New passwords use BCrypt. Existing Werkzeug scrypt and PBKDF2 hashes remain verifiable, and any legacy literal password is upgraded to a BCrypt-based hash after a successful login. Authentication uses the servlet session with session ID migration, HTTP-only and SameSite=Lax cookies, and POST/CSRF-protected logout. The copied base navbar and admin profile shortcut keep their current button styling while submitting logout as POST. Set `SESSION_COOKIE_SECURE=true` when serving over HTTPS.

The authentication redirects to `/dashboard` or `/admin/dashboard` after sign in. Those paths render the existing dashboard templates; their feature data and metrics remain for later module migration.

## CRUD integration check

`UserRepositoryCrudIntegrationTest` exercises insert, read, update, delete, and the `users` to `profiles` one-to-one foreign key. `AuthSecurityIntegrationTest` covers registration, duplicate email, BCrypt storage, password failures, user/admin login, role checks, dashboard access, and logout. Both are transactional and refuse to perform DML unless the connected database name ends in `_test`. Point `DB_NAME` (or `DB_URL`) to a dedicated test database with the same schema before running `mvn test`; running against `career_guidance_db` skips their DML checks. `CredentialPasswordEncoderTest` checks BCrypt and the supported Flask password hash formats without database access.

## Current verification status

- A read-only MySQL check using the existing Flask environment connected successfully and found 24 tables. The SQL files and live database have matching table and column names.
- Java 25 / Maven compilation, Hibernate validation, and the JUnit suite still need to be run in an environment with JDK 25 and Maven. The available runtime is Java 8 and Maven is not installed.
