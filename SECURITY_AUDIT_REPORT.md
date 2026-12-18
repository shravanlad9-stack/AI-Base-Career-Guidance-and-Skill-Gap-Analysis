# Security Audit Report

**Project:** AI-Based Career Guidance and Skill Gap Analysis System Using Machine Learning  
**Audit Target:** Root Spring Boot Application (`pom.xml`, `src/main/java/com/career/`, `src/main/resources/`, `database/`)  
**Stack Verified in Code:** Spring Boot `3.5.16`, `pom.xml` `<java.version>25</java.version>` (compatible with Java 21+ if configured), Spring Security, Spring Data JPA/Hibernate, MySQL 8, Jinjava `2.8.4`, PDFBox `3.0.8`, Apache POI `6.0.0`, ONNX Runtime `1.25.0`, Java Regex/Vocabulary NLP (Apache OpenNLP is not used).

> [!IMPORTANT]
> **Testing & Verification Boundary:**
> This audit performed a full source-code, template, SQL, dependency, and configuration inspection and verified the `all-MiniLM-L6-v2` ONNX model SHA-256 checksum locally. **Automated Maven compilation/JUnit execution and live HTTP security tests did not run on this machine** because the environment currently exposes Java `1.8.0_45` and no `mvn` binary. Do not treat the fixes below as runtime-verified until `mvn clean test` and the security test checklist in Section 5 are executed on a JDK 25 + Maven + MySQL host.

---

## 1. Identified Vulnerabilities & Fixes Implemented

| ID | Severity | Finding | Location | Fix Implemented |
|---|---|---|---|---|
| **SEC-01** | **HIGH** | **Password Hash Exposure in Admin Queries/API:** `SELECT u.*` / `SELECT * FROM users` returned `password_hash` inside `/api/admin/users/{id}` JSON and admin view models. | [AdminController.java](file:///d:/Recharch%20Project/src/main/java/com/career/controller/AdminController.java), [ResumeController.java](file:///d:/Recharch%20Project/src/main/java/com/career/controller/ResumeController.java#L70) | Replaced `u.*` / `SELECT * FROM users` across `dashboard`, `userDetail`, `adminProfile`, `apiUser`, and `adminPreview` with explicit non-secret columns (`id, username, email, role, is_active, ...`). |
| **SEC-02** | **HIGH** | **Stored DOM XSS via `innerHTML` in Notification Dropdown:** `n.title` and `n.message` from `/notifications/api` were interpolated unescaped into `list.innerHTML`. | [base.html](file:///d:/Recharch%20Project/src/main/resources/templates/base.html#L159-L176) | Replaced template-string `innerHTML` with `document.createElement(...)` and `.textContent`. |
| **SEC-03** | **MEDIUM** | **Legacy Plaintext Password Fallback Active by Default:** `CredentialPasswordEncoder.matches` accepted literal stored passwords when not prefixed with `$2`/`scrypt:`/`pbkdf2:`. | [CredentialPasswordEncoder.java](file:///d:/Recharch%20Project/src/main/java/com/career/security/CredentialPasswordEncoder.java), [application-prod.properties](file:///d:/Recharch%20Project/src/main/resources/application-prod.properties) | Added `allowLegacyPlaintext` flag (`careerai.security.allow-legacy-plaintext=false` in `prod`) so production rejects unhashed passwords while preserving opt-in legacy migration. |
| **SEC-04** | **MEDIUM** | **Missing Rate Limiting on Auth & Upload/NLP Endpoints:** `/login`, `/register`, `/resume/upload`, `/api/resume/upload`, and `/api/extract-skills` had no brute-force or flood throttling. | [SecurityRateLimitFilter.java](file:///d:/Recharch%20Project/src/main/java/com/career/security/SecurityRateLimitFilter.java) | Added per-IP sliding/fixed-window rate limiter (`20/min` auth POSTs, `15/min` upload/NLP POSTs) using `request.getRemoteAddr()` (not spoofable raw `X-Forwarded-For`), returning HTTP `429`. |
| **SEC-05** | **MEDIUM** | **Missing CSP, Referrer-Policy, Permissions-Policy & Resume Preview Sandboxing:** No explicit CSP or Permissions-Policy headers; inline PDF previews lacked `sandbox`/`nosniff`. | [SecurityConfiguration.java](file:///d:/Recharch%20Project/src/main/java/com/career/security/SecurityConfiguration.java), [ResumeController.java](file:///d:/Recharch%20Project/src/main/java/com/career/controller/ResumeController.java) | Configured `Content-Security-Policy`, `Referrer-Policy: strict-origin-when-cross-origin`, `Permissions-Policy`, `frameOptions().sameOrigin()`, and added `X-Content-Type-Options: nosniff` + `Content-Security-Policy: sandbox` on `/resume/preview/{id}`. |
| **SEC-06** | **MEDIUM** | **Unbounded Text/Array Inputs & Weak Registration Bounds:** `/api/extract-skills` had no max text length, `/api/normalize-skills` had no item cap, and `/register` allowed >72-char passwords (silently truncated by BCrypt) and unvalidated email format. | [ResumeController.java](file:///d:/Recharch%20Project/src/main/java/com/career/controller/ResumeController.java), [AuthController.java](file:///d:/Recharch%20Project/src/main/java/com/career/controller/AuthController.java) | Capped `/api/extract-skills` at `200,000` chars, `/api/normalize-skills` at `500` items, and enforced `fullName <= 100`, email format + `<= 100`, and password `8..72` chars. |
| **SEC-07** | **LOW** | **Prefix-Match Open Redirect Risk in `AdminController.redirectBack`:** `ref.startsWith(scheme + "://" + serverName)` could match `https://host.attacker.com`. | [AdminController.java](file:///d:/Recharch%20Project/src/main/java/com/career/controller/AdminController.java) | Replaced string prefix check with strict `URI.create(ref)` scheme + host equality validation and safe relative path extraction. |
| **SEC-08** | **INFO** | **Global Error Handling & Auth Audit Logging:** Previously verified and implemented in prior hardening steps (`GlobalErrorHandler`, `SecurityAuditListener`, `application-prod.properties`). | [GlobalErrorHandler.java](file:///d:/Recharch%20Project/src/main/java/com/career/controller/GlobalErrorHandler.java), [SecurityAuditListener.java](file:///d:/Recharch%20Project/src/main/java/com/career/security/SecurityAuditListener.java) | Suppressed stack traces in production; masked emails in audit logs; never log passwords. |

---

## 2. Controls Verified in Existing Architecture

- **Authentication & Passwords:** `BCryptPasswordEncoder(12)` for all new registrations; Werkzeug `scrypt` and `PBKDF2-HMAC-SHA256` verification with automatic upgrade to BCrypt via `DatabaseUserDetailsService.updatePassword`.
- **Authorization & Data Isolation:** `/admin/**`, `/api/admin/**`, and `/actuator/**` (except `/actuator/health/**`) require `ROLE_ADMIN`. Student endpoints resolve `userId` strictly from Spring Security `Authentication` (never request parameters). Resume files and records use `findByIdAndUser_Id(id, userId)`.
- **CSRF & Sessions:** `CookieCsrfTokenRepository.withHttpOnlyFalse()` + `CsrfTokenRequestAttributeHandler`, automatic CSRF token injection in `FlaskTemplateRenderer` for `<form method="post">` and `window.fetch`, `JSESSIONID` `HttpOnly` + `SameSite=Lax` + `Secure` (prod default), and `migrateSession()` against session fixation.
- **SQL Injection:** All JPA repositories and `SqlAccess` queries use parameterized `?` bindings (`ProfileService.deleteOwned` strictly allow-lists table names and regex-checks column names).
- **Resume Upload & AI/NLP:** Extension allow-list (`pdf`, `docx`), 5 MiB limit, `%PDF`/`PK\x03\x04` magic-byte verification, UUID filename prefixing, `realRoot` path-traversal guard, PII stripping before SBERT text embedding, and SHA-256 checksum verification (`6fd5d72fe4589f189f8ebc006442dbb529bb7ce38f8082112682524616046452`) for `models/all-MiniLM-L6-v2/model.onnx`.

---

## 3. Maven Dependency Security Review ([pom.xml](file:///d:/Recharch%20Project/pom.xml))

| Dependency | Version | Security Assessment | Recommendation |
|---|---|---|---|
| `spring-boot-starter-parent` | `3.5.16` | Current Spring Boot 3.5.x line | Keep updated within `3.5.x` for Spring Security / Tomcat CVE patches. |
| `com.lambdaworks:scrypt` | `1.4.0` | Unmaintained legacy library | Retain only until all legacy `scrypt:` user hashes have upgraded to BCrypt on login, then remove. |
| `org.apache.pdfbox:pdfbox` | `3.0.8` | Modern 3.0 line | Keep updated on `3.0.x`; `Loader.loadPDF` rejects encrypted PDFs. |
| `org.apache.poi:poi-ooxml` | `6.0.0` | Current major version | Keep updated; monitor Apache POI advisories for OOXML parser CVEs. |
| `com.microsoft.onnxruntime:onnxruntime` | `1.25.0` | Current Java binding | Load only checksum-verified local `model.onnx` files. |
| `com.hubspot.jinjava:jinjava` | `2.8.4` | Auto-escaping enabled | Keep `setAutoEscape(true)` enabled; never render untrusted user templates. |
| `spring-boot-starter-validation` | Managed | Unused (`@Valid` absent) | Either add Bean Validation DTOs or remove if unused. |

---

## 4. Remaining Risks & Recommendations

1. **Inline CSP (`'unsafe-inline'`):** Existing Jinjava HTML templates rely on inline `<style>` and `<script>` blocks, so CSP currently permits `'unsafe-inline'` for `script-src`/`style-src`. Long-term, move inline JS into `/static/js/` and adopt CSP nonces.
2. **In-Memory Rate Limiter Scope:** `SecurityRateLimitFilter` enforces limits per JVM instance. If deploying multiple replicas behind a load balancer, enforce rate limiting at the reverse proxy/WAF (Nginx `limit_req`, Cloudflare) or with Redis.
3. **Plaintext Legacy Rows in DB:** Audit `SELECT id, email FROM users WHERE password_hash NOT LIKE '$2%'` in MySQL and force password resets for any unhashed accounts before permanently removing the legacy fallback code.
4. **HTTPS Enforcement:** Terminate TLS 1.2/1.3 at Nginx/Caddy/cloud load balancer forwarding `X-Forwarded-Proto: https` with `SESSION_COOKIE_SECURE=true` and `HSTS` enabled at the proxy.
5. **Untrusted X-Forwarded-For Without Reverse Proxy:** Ensure port `8080` is firewalled so only the trusted reverse proxy reaches Spring Boot directly when `server.forward-headers-strategy=framework` is active.

---

## 5. Security Testing Checklist (Pending Execution on JDK 25 + Maven + MySQL)

Run `mvn clean test` first (includes [CredentialPasswordEncoderTest.java](file:///d:/Recharch%20Project/src/test/java/com/career/security/CredentialPasswordEncoderTest.java) and [SecurityRateLimitFilterTest.java](file:///d:/Recharch%20Project/src/test/java/com/career/security/SecurityRateLimitFilterTest.java)), then start the app in staging (`SPRING_PROFILES_ACTIVE=prod`) and verify:

1. **User & Admin Auth:** Valid login succeeds; invalid login returns `/login?error` and logs masked email; `/login` rate-limits after 20 POSTs/min with HTTP `429`.
2. **Authorization:** Student session requesting `/admin/dashboard` or `/api/admin/users` receives `403`; anonymous session requesting `/dashboard` redirects to `/login`.
3. **No Hash Exposure:** `GET /api/admin/users/{id}` (as Admin) returns user fields without `password_hash`.
4. **SQL Injection:** Submitting `' OR '1'='1` in `/login`, `/careers?q=`, and `/search?q=` treats input strictly as literal strings.
5. **XSS & CSRF:** Notification payload `<img src=x onerror=alert(1)>` renders as inert text in notification dropdown; `POST /profile/update` without `_csrf` returns `403`.
6. **File Upload & Resume Privacy:** Renaming `.txt` to `.pdf` is rejected (`magic bytes`); Student A requesting `/resume/preview/{studentB_resume_id}` receives `404`; PDF preview includes `Content-Security-Policy: sandbox` and `X-Content-Type-Options: nosniff`.
7. **Session & Error Leakage:** Logout invalidates `JSESSIONID`; `/api/careers/999999` returns `404` JSON with no stack trace.
