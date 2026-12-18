# Python to Java Migration Progress

## Current implementation

The repository root contains the primary Java 25 / Spring Boot 3.5 application. The `java-backend/` directory is a separate backend project and is not the main Maven entry point; use the root `pom.xml` for the workspace application.

- Spring Security session authentication and role-based access controls are implemented.
- PDFBox and Apache POI handle PDF/DOCX resume parsing; uploads are validated and stored with generated safe names and user-scoped retrieval.
- Resume text processing, skill extraction/normalization, rule matching, optional ONNX SBERT integration, skill gap analysis, roadmap services, and user/admin dashboard controllers are implemented.
- Existing MySQL tables are mapped without automatic schema creation (`ddl-auto=none`; SQL init disabled).
- Startup dataset seeding can be disabled with `--careerai.dataset-seeder.enabled=false` for cautious checks against a populated database.
- Setup and model instructions are in [README.md](README.md).

## Verification

- Root `mvn clean install`: completed successfully on 2026-12-03.
- Java test suite: 40 tests, 16 suites, 0 failures, 0 errors, 0 skipped. Tests primarily use H2/mocks; they are not a substitute for live MySQL integration or browser testing.
- MySQL schema-backed application startup and full end-to-end HTTP workflow: not verified. A read-only database connectivity probe previously succeeded, but a later schema query was aborted by the local connection; no database writes were made.
- The model directory does not contain the ONNX model or vocabulary. Pinned download attempt failed with a network receive error, so live SBERT inference remains unverified.
- No production deployment was performed.

## Remaining validation

1. Verify the actual MySQL schema and start the packaged app against a disposable or backed-up database.
2. Exercise registration, login/logout, authorization, resume upload and retrieval, dashboard, career matching, gap analysis, roadmap, and admin operations over HTTP/browser.
3. Fetch the pinned SBERT artifacts, verify checksums, and run actual inference.
4. Inspect responsive pages manually and only then update this report with those observed results.

## Java 25 runtime upgrade (2026-12-04)

- Both Maven projects now target Java 25 (`java.version`; the separate `java-backend` also sets `maven.compiler.release`).
- Root and backend setup documentation now require JDK 25. No source, dependency, Python, or runtime application behavior changes were made.
- Local environment check: Java resolves to `C:\Program Files\Oracle\Java\javapath\java.exe` and reports Java 8; `JAVA_HOME` points to `C:\Program Files (x86)\Java\jdk1.8.0_45`. JDK 25 is not installed/configured. Maven and a Maven Wrapper are not available.
- Java 25 compilation and tests remain unverified in this environment because the required JDK and Maven executable are unavailable; existing 2026-12-03 test results are Java 21 baseline evidence, not Java 25 validation.
