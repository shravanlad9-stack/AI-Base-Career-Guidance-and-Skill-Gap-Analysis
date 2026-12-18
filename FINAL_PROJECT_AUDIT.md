# Java Project Verification Report

**Project:** AI-Based Career Guidance and Skill Gap Analysis System Using Machine Learning  
**Verification date:** 2026-12-03

## Scope

This report records checks performed against the Java 25 / Spring Boot 3.5.16 application in the repository root. The build and test results below were recorded on 2026-12-03; they were not re-run during the 2026-12-04 final source review. It replaces earlier reports that described Python-only checks and unverified production features as complete.

## Verified

- `mvn clean install` completed successfully after the Java changes.
- The fresh Surefire reports contain **40 tests across 16 suites: 40 passed, 0 failures, 0 errors, 0 skipped**. These tests use H2 and mocks where configured; they do not prove every workflow against the live MySQL database.
- The test suite covers authentication helpers/security-related behavior, resume parsing and upload validation, NLP extraction/normalization, resume workflow, rule matching, gap analysis, roadmap services, templates, and dashboard/controller behavior.
- `spring.jpa.hibernate.ddl-auto=none` and SQL initialization is disabled, so application startup does not ask Hibernate or Spring SQL init to recreate the schema.
- A safe opt-out was added for startup catalog seeding: `--careerai.dataset-seeder.enabled=false`. This supports read-only runtime checks against a populated database.

## Not verified in this environment

- No live MySQL application startup or schema compatibility check completed. The server was reachable in an earlier connectivity probe, but later JDBC connections were aborted; no database writes were made.
- The packaged JAR was built, but a successful launch against the project MySQL schema was not demonstrated. The first attempted launch used an intentionally unreachable database and failed during Hibernate metadata initialization.
- No end-to-end HTTP workflow against MySQL (registration through dashboard), admin CRUD, session flow, or browser/mobile visual inspection was completed.
- The ONNX model and tokenizer are absent from `models/all-MiniLM-L6-v2/`. The pinned download attempt ended with a network receive error. Actual SBERT inference and hybrid recommendation results are therefore unverified; rule-based fallback behavior must not be described as semantic inference.
- No deployment to a production-like host was performed.

## Test result details

The 40 passing tests are automated Java tests, not the stale Python report’s 25 tests. See [TEST_REPORT.md](TEST_REPORT.md) for the suite summary. Build artifact: `target/career-guidance-system-1.0.0.jar`.

See [docs/FINAL_REVIEW_AND_VIVA.md](docs/FINAL_REVIEW_AND_VIVA.md) for the source-based architecture review, findings, project documentation, demonstration script, viva questions, and current verification boundaries.

## Safe next verification steps

1. Confirm the database schema has been imported from `database/database.sql` or otherwise matches the mapped legacy tables.
2. Set `DB_URL`, `DB_USER`, and `DB_PASSWORD` in the process environment without sharing secrets.
3. Start with `--careerai.dataset-seeder.enabled=false` for read-only health and page checks; do not enable catalog seeding against a valuable database without reviewing its upsert behavior.
4. Retrieve the pinned ONNX model and tokenizer with `scripts/download_sbert_model.ps1`, verify their pinned hashes, then test actual inference.
5. Exercise user/admin browser flows and mobile layouts against a disposable or backed-up database before deployment.
