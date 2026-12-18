# Java Test Report

**Project:** AI-Based Career Guidance and Skill Gap Analysis System Using Machine Learning  
**Run date:** 2026-12-03  
**Command:** `mvn clean install`

## Summary

| Result | Count |
|---|---:|
| Test suites | 16 |
| Tests | 40 |
| Passed | 40 |
| Failures | 0 |
| Errors | 0 |
| Skipped | 0 |

## Coverage represented by the suite

Automated tests cover dashboard/controller and template behavior, authentication/password helpers, resume parsing/upload validation and ownership, PDF/DOCX extraction, skill processing, career rule matching, skill gaps, roadmap services, and the resume-to-NLP service workflow.

## Boundaries

- The suite uses H2 and mocks where configured; it does not certify the live MySQL schema or a full HTTP session workflow.
- It does not verify visual responsiveness in a browser.
- The ONNX SBERT model and vocabulary are missing locally, so tests do not establish actual SBERT inference.
- Full test-by-test details are available in `target/surefire-reports/` from the build.

See [FINAL_PROJECT_AUDIT.md](FINAL_PROJECT_AUDIT.md) for the verification boundary and remaining checks.
