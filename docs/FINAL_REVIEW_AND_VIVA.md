# Final Java Project Review, Documentation and Viva Pack

**Project:** AI-Based Career Guidance and Skill Gap Analysis System Using Machine Learning  
**Review date:** 4 December 2026  
**Reviewed runtime:** repository-root Spring Boot application (`src/main/java/com/career`, root `pom.xml`)

## Review scope and evidence boundary

The root project is the implemented Java application. The repository also retains the former Flask/Python code and a separate `java-backend/` Maven scaffold. The root README describes the root Spring Boot app as the runtime; the root POM does not include `java-backend/` as a module. Treat the second Java tree and Python files as migration/reference material, not as components used by the root app.

This review inspects the root Java source, templates, configuration, Maven files, SQL scripts, and generated Surefire reports. The reports dated 3 December 2026 record a successful `mvn clean install` and 40 passing tests. I could not reproduce those commands in this environment: it exposes Java 8.0.45 and no Maven, while the root POM requires Java 25. No live MySQL workflow or SBERT inference was verified here. The sections below distinguish implemented code from runtime verification.

## Final review summary

The root application implements a broad server-rendered career-guidance workflow: session login, profile management, PDF/DOCX resume upload and extraction, skill normalization, career matching, weighted skill-gap analysis, roadmap generation/progress, analytics, and role-protected admin pages. The application is a single Spring Boot web application, not a set of services.

**Review disposition: conditional, not fully signed off for a live demonstration.** Before claiming all requested features work, fix the notification SQL/schema mismatch, preserve skill provenance during resume synchronization, and verify the app against a disposable MySQL database. SBERT must be installed and its health status checked before demonstrating semantic scores. The existing report's unit/integration test pass is useful evidence, but it does not cover those live-system checks.

## 1. Code review

### Root Java source inventory

There are 55 Java source files in the root application:

| Package | Classes | Responsibility |
|---|---|---|
| `com.career` | `CareerApplication` | Spring Boot entry point and configuration-property scanning. |
| `config` | `CareerAiProperties`, `DatasetSeeder`, `WebConfiguration` | Upload/model/matching settings, optional dataset import, and static resource paths. |
| `controller` | `AdminController`, `AnalyticsController`, `AuthController`, `CareerController`, `HealthController`, `HomeController`, `NotificationController`, `ProfileController`, `ResumeController`, `SearchController`, `SkillGapRoadmapController` | HTTP routes for pages, form submissions, JSON endpoints, and admin operations. |
| `entity` | `CareerEntity`, `CareerSkillEntity`, `ProfileEntity`, `ResumeEntity`, `SkillEntity`, `UserEntity`, `UserSkillEntity` | JPA mappings for the seven tables used through Spring Data JPA. |
| `matching` | `CareerMatchingService`, `OnnxSbertService`, `RoadmapService`, `SkillGapService` | Rule/hybrid matching, optional ONNX inference, skill-gap analysis, and roadmap generation. |
| `nlp` | `CuratedSkillVocabulary`, `ResumeParser`, `ResumeTextProcessor`, `SkillExtractor`, `SkillNormalizer` | File signature/text cleanup, vocabulary-based extraction, and canonicalization. |
| `repository` | `CareerRepository`, `CareerSkillRepository`, `ProfileRepository`, `ResumeRepository`, `SkillRepository`, `SqlAccess`, `UserRepository`, `UserSkillRepository` | JPA repositories plus a parameterized `JdbcTemplate` helper for legacy/aggregate queries. |
| `security` | `AuthenticationRedirectHandler`, `CredentialPasswordEncoder`, `DatabaseUserDetailsService`, `SecurityConfiguration` | Session login, roles, CSRF, logout, password verification, and legacy hash upgrade. |
| `service` | `DocxProcessingService`, `ExperimentResultsService`, `PdfProcessingService`, `ProfileService`, `ResumeProcessingException`, `ResumeProcessingService`, `ResumeService`, `ResumeUploadService`, `SkillExtractionService`, `SkillPersistenceService` | Business workflows for profiles, resumes, skills, and experiment report data. |
| `util` | `FlaskTemplateRenderer`, `PageSupport` | Renders retained Jinja-style templates and supplies shared page model/session helpers. |

### Findings

| Priority | Finding | Evidence and effect |
|---|---|---|
| High | Notification read actions reference a column absent from both supplied schemas. | `NotificationController` updates `notifications.read_at`, but `database/schema.sql` and `database/database.sql` define only `is_read` and `created_at` for that table. The unread list can work; marking one or all notifications read will fail with an SQL error on the documented schema. See `src/main/java/com/career/controller/NotificationController.java` and the `notifications` DDL near line 342 of each SQL file. |
| Medium | Resume skill synchronization can overwrite the source of a manually supplied skill. | When an extracted skill already exists in `user_skills`, `SkillPersistenceService` changes its `source` to `Resume`. Deleting the resume then removes all rows with source `Resume`, including that formerly profile-supplied skill. See `SkillPersistenceService.synchronizeResumeSkills` and `deleteResumeSkills`. |
| Medium | Admin model promotion is registry metadata, not live model deployment. | Admin routes change `model_registry.status` and append an audit row. `OnnxSbertService` loads the configured `careerai.sbert.model-path` at application startup and does not select the active `model_registry` entry. The UI can record a promotion without changing the inference model serving recommendations. |
| Medium | MySQL startup/schema readiness is not established by the existing tests. | `spring.jpa.hibernate.ddl-auto=none` and SQL initialization is disabled. The app needs a pre-existing schema. Health runs `SELECT 1`, which checks connectivity but not all table/column compatibility. No successful live root-app workflow against MySQL is recorded. |
| Medium | Dataset seeding can fail without failing application startup. | `DatasetSeeder` catches a broad exception, logs a warning, and allows startup to continue. A reachable database can therefore report healthy while career/skill seed data is incomplete. Check startup logs and required catalog rows. |
| Medium | Registration is a multi-step database write without a transaction. | `AuthController.register` inserts the user and then the profile as separate `SqlAccess` calls. If the profile insert fails, an account row can remain without its expected profile. |
| Medium | Password verification retains a legacy plaintext compatibility fallback. | `CredentialPasswordEncoder.matches` accepts a literal stored password after BCrypt/scrypt/PBKDF2 checks. Successful login upgrades it, but old plaintext database values remain a risk until their accounts authenticate or are reset. |
| Low | `spring-boot-starter-validation` is declared but the root source has no Bean Validation annotations or `@Valid` use. | No `jakarta.validation`/`@Valid` references appear in `src/main/java`. Registration and other forms use controller/service checks instead. The dependency is unused by the current root implementation unless validation is planned. |
| Low | Recalculation flags do not currently control caching or persistence scope. | `CareerMatchingService.evaluate` accepts `forceRecalculate`, but does not read it; calculations are performed on each call. The `topK` argument passed to `persist` is unused, and persistence writes all career recommendations. This is confusing API intent rather than evidence of a cache. |
| Low | Large controllers and helpers are difficult to maintain. | Several controllers compress multiple fields, methods, SQL statements, and route handlers into single lines. User ID lookup and parameter/result map shaping are repeated across controllers. Generic `Map<String,Object>` payloads reduce compile-time checking. |
| Low | No common exception/validation response layer is present. | `ResumeController` has a local upload-size handler and services handle some known errors, but there is no application-wide `@ControllerAdvice`. Unhandled SQL/business errors will not receive a consistent application response. `DatasetSeeder` also catches too broadly. |

### Naming, duplication, exceptions, dependencies

Package and class naming generally follow Java conventions: lowercase packages and PascalCase types. Legacy request/database field names such as `career_id` are retained to keep the existing Flask templates and schema compatible. Some controller local variables use underscore names, and several files are overly compressed; these should be normalized during future cleanup.

The primary code duplication is repeated authenticated-email-to-user-ID lookups in controllers, plus repeated response-map construction. A shared current-user service and typed response records would reduce this duplication. The `java-backend/` tree duplicates the project namespace and has its own POM and older staged implementation; it is outside the root build and is a source of ambiguity. The Python `app.py`/`routes`/`ml` tree, Python `venv`, `experiments/`, `scratch/`, and generated root `target/` are not part of the root Spring Boot runtime/package. They appear to be retained for migration, research, local tooling, or build output; decide whether to archive or exclude them based on project reproducibility needs rather than deleting them as part of this review.

Root dependency use observed in source:

| Dependency | Use in root application |
|---|---|
| Spring Web | MVC controllers, forms, JSON endpoints, uploads, and static resources. |
| Spring Security | Session authentication, CSRF, role authorization, and logout. |
| Spring Data JPA | User, profile, resume, skill, and association persistence. |
| MySQL Connector/J | Runtime MySQL driver. |
| scrypt library | Verification of the legacy Flask/Werkzeug scrypt hashes. New hashes are BCrypt. |
| Jinjava | Rendering retained Jinja-style Flask templates. |
| PDFBox | PDF text extraction. |
| Apache POI OOXML | DOCX text extraction. |
| ONNX Runtime | Optional local SBERT ONNX inference. |
| Spring Boot Test and H2 | Unit and isolated/in-memory integration tests. |
| Spring Boot Validation | No current annotation-based use found in root Java sources. |

Exception handling is mixed but has useful safeguards in core paths: resume input has allow-listed PDF/DOCX extensions, size and magic-byte checks; processing errors set status and return user-facing messages; upload paths use generated names and normalized path checks; ONNX initialization reports unavailable status instead of pretending to infer. The template renderer enables auto-escaping and injects CSRF tokens into POST forms. The gaps are central error mapping, broad exception swallowing in seeding, registration transactionality, the legacy plaintext password fallback, and no live database proof.

### Database connection and persistence review

`application.properties` builds a MySQL JDBC URL from `DB_URL` or `DB_HOST`/`DB_PORT`/`DB_NAME` and requires `DB_USER` and `DB_PASSWORD` in the environment. Spring Boot does not automatically load the repository `.env`. Hibernate schema creation/update and Spring SQL initialization are disabled. The application combines Spring Data JPA for mapped entities with parameterized `JdbcTemplate` access through `SqlAccess` for many aggregates/admin operations. Most query values are bound as parameters.

The SQL scripts define 24 tables. The root JPA entities cover seven; the remainder are accessed with SQL as needed. There is no Flyway/Liquibase migration chain. `DatasetSeeder` can import bundled careers, skills, and career-skill requirements on startup when enabled. Against an existing database, verify the effect and logs before enabling this behavior.

## 2. Architecture review

### System architecture

```mermaid
flowchart LR
    B[Browser: HTML, CSS, JavaScript] --> S[Spring Security filters: session, CSRF, roles]
    S --> C[Spring MVC controllers]
    C --> P[PageSupport and Jinjava templates]
    C --> U[Application services]
    U --> N[Resume text and skill NLP]
    U --> M[Rule matcher and optional ONNX SBERT]
    U --> G[Skill gap and roadmap]
    U --> J[Spring Data JPA repositories]
    U --> Q[SqlAccess / JdbcTemplate]
    N --> F[Local uploads directory]
    M --> O[Local ONNX model and vocabulary]
    J --> D[(MySQL)]
    Q --> D
    U --> K[CSV/JSON career and learning datasets]
```

This is a layered monolith. Spring Boot wires components and serves HTML pages and JSON routes from one process. The frontend is not a separate SPA: existing HTML templates, CSS, JavaScript, and charts are rendered/served by the backend. Browser forms use normal HTTP POST/redirect flows; JavaScript can call JSON endpoints for data such as career listings, skills, matches, analytics, resume upload, and notifications. Spring Security runs before controller handling, uses server-side HTTP sessions, checks CSRF tokens for state-changing requests, and restricts `/admin/**` and `/api/admin/**` to `ADMIN`.

### Spring Boot and MySQL integration

Controllers receive HTTP parameters and authenticated session identity, call services, then return a rendered template, redirect, or JSON-compatible object. Services contain workflow/scoring logic. Repositories encapsulate some entity operations; `SqlAccess` executes parameterized SQL for tables and summaries not expressed as JPA entity operations. MySQL remains the authoritative store; uploaded binary files are stored in the configured filesystem directory, while extracted text and file metadata are stored in `resumes`.

The database design is relational and mostly normalized. `users` is the account root; `profiles` is one-to-one; `user_skills` associates users and taxonomy skills; `career_skills` associates careers and required/preferred skills with importance and minimum level. Recommendations, gap summaries/details, roadmap headers/nodes, and activity records are separate tables linked by IDs and foreign keys.

### Resume processing workflow

1. An authenticated user submits a PDF or DOCX to `/resume/upload` or `/api/resume/upload`.
2. `ResumeUploadService` checks extension, nonempty content, application size limit (default 5 MiB), and PDF/ZIP magic bytes. It sanitizes the display filename and saves the bytes under a generated stored name.
3. `ResumeService` creates a `resumes` row and marks it `processing`.
4. PDFBox or Apache POI extracts document text. `ResumeParser` cleans Unicode/control characters and whitespace; encrypted/invalid files or empty text fail processing.
5. `SkillExtractor` searches a curated vocabulary plus database skill names using boundary-aware regular expressions, with explicit handling for abbreviations such as AI, ML, NLP, AWS, K8s, and CI/CD.
6. `SkillNormalizer` maps aliases/versions to canonical skills and deduplicates them. The UI can display the extracted skills for confirmation; synchronization stores skills in `skills` and `user_skills`.
7. The resume row is updated with extracted text and completed/failed status; successful processing also adds an activity log entry.

This is deterministic vocabulary/rule-based skill NLP. The Java resume workflow does not train a new model or infer arbitrary entities. Extraction depends on the curated/database vocabulary and can miss synonyms or context not represented there.

### Career matching: rules and SBERT

The rule matcher gets a user's normalized skills from `user_skills`, loads each active career's `career_skills`, and compares canonical names. It reports matched and missing required/preferred items. With both classes present, the rule score is 80% required-skill coverage plus 20% preferred-skill coverage; if one class is empty it uses the available class. This score is based on skill presence, not user proficiency level.

When configured and available, `OnnxSbertService` loads the local `all-MiniLM-L6-v2` ONNX model and WordPiece vocabulary, builds up to 256 tokens, runs ONNX inference, pools/normalizes a 384-dimensional vector, and compares the candidate text with a career description using cosine similarity. Candidate text includes a sanitized/truncated portion of resume text plus profile and skill details; career text includes role, category, description, skill requirements, education, and experience. The hybrid score uses the configured weights (defaults: 0.70 rule and 0.30 semantic), normalized to sum to one. If the model is unavailable, recommendations are rule-only and the status should be shown as unavailable. No TF-IDF matcher is implemented in this Java path; the corresponding persisted `tfidf_similarity` is set to zero.

The configured SBERT files are missing in the reviewed workspace (`model.onnx` and `vocab.txt` both absent), so semantic scores are not presently demonstrable here. The source implements optional SBERT, but its live inference is not verified.

### Skill-gap analysis

`SkillGapService` maps skill levels to ordered values: None=0, Beginner=1, Intermediate=2, Advanced=3, Expert=4. For each career requirement it compares the profile's level with the minimum level and marks it Matched, Partial, or Missing. Importance-weighted proficiency contributes to the readiness/coverage percentage; priority is based on importance, remaining proficiency gap, and a severity multiplier. The summary and per-skill details are saved to `skill_gap_analysis` and `skill_gaps`.

The service currently loads every row in `career_skills`, including preferred requirements, while the result key is named `total_required_skills`. Interpret that count as all defined requirements unless the query is changed to exclude preferred skills.

### Learning roadmap

`RoadmapService` creates nodes for career skills whose current user level is below the configured minimum level. It reads learning metadata (topics, practice, prerequisite names, estimates, and descriptions) from `dataset/learning_knowledge_base.json`, groups skills into four deterministic stages, and attaches any `learning_resources` rows from MySQL. It orders nodes using the stored prerequisite information, persists the roadmap/nodes, preserves prior node status where a skill remains, and updates completion counts as the user changes progress. This is a curated/rule-generated roadmap, not an LLM-generated plan. If learning metadata is absent, fallback descriptions are used; learning links depend on populated database rows.

## 3. Project documentation

### Abstract

The AI-Based Career Guidance and Skill Gap Analysis System is a web application that helps a user compare their profile and resume skills with defined career requirements. The Java implementation uses Spring Boot for web and security features, MySQL for user and career data, PDFBox/Apache POI for resume text extraction, curated vocabulary and regular expressions for skill extraction, a weighted rule-based career matcher, and an optional local SBERT ONNX model for semantic similarity. It calculates proficiency gaps against career requirements and creates a staged learning roadmap from local knowledge-base data and database learning resources. The system is designed to make career recommendations and missing-skill evidence visible to students and administrators. In the reviewed environment, the application tests have historical pass records, while live MySQL end-to-end behavior and SBERT inference remain unverified.

### Introduction

Students and early-career professionals often have difficulty relating their education, projects, experience, and technical skills to concrete job roles. A resume contains useful evidence, but it is unstructured text and does not directly explain which skills are already present, which career options align with the profile, or what a candidate should learn next. This project provides a structured workflow to extract resume text and skills, compare those skills against a career-skill catalog, and present recommendations, gap analysis, and learning steps through a web interface.

The current implementation is the Java Spring Boot migration of a Flask application. It retains the existing MySQL schema and Jinja-style templates while moving request handling, authentication, NLP workflow, matching, and roadmap logic to Java.

### Problem statement

Career information is often spread across job descriptions, skill lists, and learning resources. A user may not know how their current skills align with career requirements or which gaps should receive attention first. Manual resume review is time-consuming and may not provide a repeatable comparison. The system addresses this by extracting known skills, comparing a profile with stored career requirements, ranking careers, and explaining missing or under-level skills with a learning roadmap.

### Main objectives

- Accept user registration/login and maintain a profile and career interests.
- Process PDF and DOCX resumes and extract readable text.
- Identify and normalize skills using the project's curated vocabulary and aliases.
- Recommend careers using transparent skill coverage and optional SBERT semantic similarity.
- Compare user proficiency to career minimum levels and prioritize skill gaps.
- Generate and persist staged learning steps and progress.
- Provide analytics and admin views for user, career, skill, recommendation, gap, roadmap, activity, and model-registry data.
- Preserve the existing MySQL schema and existing frontend templates during migration.

### Existing system

The retained Flask/Python implementation is the previous version. It used Flask routes and Python modules for resume handling, skill processing, career matching, and database access. Manual comparison of resumes and job requirements is the general baseline problem described by the project; it is not a claim about a measured external product. Python source remains in the repository for migration/reference use and is not part of the root Spring Boot runtime.

### Proposed system

The proposed/current Java application uses Spring Boot MVC and Security, server-rendered templates, MySQL, JPA plus parameterized JDBC, PDF/DOCX parsing libraries, deterministic skill extraction/normalization, rule-based career coverage, optional ONNX SBERT inference, weighted proficiency gap analysis, and knowledge-base-driven roadmaps. Recommendations explain matched/missing requirements; administrators can manage users, career and skill catalog data, inspect system records, and manage model-registry metadata.

### Hardware and software requirements

| Type | Requirement |
|---|---|
| Software | Java 25 JDK/runtime and Maven 3.9+ for build/run, as specified by the root README/POM. |
| Software | MySQL 8-compatible server with the project's 24-table schema imported and credentials supplied as environment variables. |
| Software | Modern browser with JavaScript enabled for the existing interface. |
| Software | Optional local SBERT files: `models/all-MiniLM-L6-v2/model.onnx` and `vocab.txt`. |
| Hardware | Suggested student-demo baseline, not enforced by code: 64-bit dual-core CPU, 8 GB RAM, and at least 1 GB free storage for application/database plus room for local resume uploads. |
| Hardware | For local SBERT, CPU-only inference is implemented; performance depends on processor, concurrency, and resume/career text sizes. No GPU requirement is defined in the source. |

The running application defaults to port 8080. Upload storage defaults to `uploads/resumes`; application upload limit defaults to 5 MiB (Spring multipart transport defaults are higher, but the service applies the 5 MiB validation).

### Module descriptions

| Module | Functionality implemented in Java |
|---|---|
| Authentication and security | Registration, login, logout, user/admin roles, session fixation protection, CSRF, BCrypt writes, and legacy Flask hash verification/upgrading. New self-registration assigns the student role. |
| Profile | Read/update profile, education, skills, experience, projects, certifications, and career interests. |
| Resume | PDF/DOCX validation, local storage, parsing, text cleanup, extracted-skill view/confirmation, reprocessing, preview, and owner-scoped delete/access. |
| Skill NLP | Curated and DB vocabulary matching, abbreviation handling, alias normalization, duplicate merging, and confidence labels based on occurrences/casing. |
| Career catalog | Public career search/filter/details and JSON catalog endpoints. |
| Recommendations | Required/preferred coverage scoring, optional semantic similarity, match labels/explanations, persistence, history, and career comparison. |
| Skill gap | Level comparisons, readiness, matched/partial/missing lists, severity/priority, history, and saved details. |
| Roadmap | Four deterministic stages, prerequisites/learning metadata, MySQL resources, node status updates, history, and completion progress. |
| Analytics | Skill/category, career recommendation, gap, learning-progress, and admin aggregate endpoints/pages. |
| Admin | Dashboard; user status/delete; resume records; career and requirement management; skill and alias management; recommendation/gap/roadmap inspection; activity; experiments; model-registry promotion/rollback metadata. |
| Health | `/health` reports a simple database connectivity check and SBERT status/model/dimension. It is not a full schema-compatibility test. |

### Database design

The supplied SQL describes 24 MySQL/InnoDB tables:

1. Accounts and profile: `users`, `profiles`, `education`, `experience`, `projects`, `certifications`, `career_interests`.
2. Resume and taxonomy: `resumes`, `skills`, `skill_aliases`, `user_skills`.
3. Career catalog and matching: `careers`, `career_aliases`, `career_skills`, `recommendations`.
4. Analysis and learning: `skill_gap_analysis`, `skill_gaps`, `roadmaps`, `roadmap_nodes`, `learning_resources`.
5. Operations and model records: `activity_logs`, `notifications`, `model_registry`, `model_audit_logs`.

The key relationships are users-to-profile (one-to-one), users-to-resumes/profile records, users-to-user-skills, careers-to-career-skills, skills-to-user/career skills, and user/career-to-recommendation/gap/roadmap records. Association tables carry extra fields such as skill level, source, importance, required flag, minimum level, and status, so they are modeled as separate records rather than bare many-to-many links.

### Testing

The generated Surefire XML reports in `target/surefire-reports/` contain 16 suites and 40 tests, with 40 passes, zero failures/errors/skips. Coverage represented includes resume parsing/upload and ownership, PDF/DOCX extraction, skill extraction/normalization, resume-to-NLP integration, rule matching, skill-gap/roadmap services, ONNX service startup behavior, templates, controllers, and password encoding.

These tests use H2 and mocks where configured. They do not establish a complete MySQL workflow, all schema mappings, browser responsiveness, real SBERT inference, or production deployment. The repository's `FINAL_PROJECT_AUDIT.md` records the last successful `mvn clean install` on 3 December 2026. That build/test result was not re-run in this review environment because its available Java is too old and Maven is absent.

### Advantages

- Recommendations can show which career requirements matched and which remain missing.
- Resume handling supports the two implemented formats, PDF and DOCX, with signature and size checks.
- Rule-based coverage is explainable and still works if the optional SBERT files are absent.
- Skill aliases help map common spellings and abbreviations to canonical taxonomy names.
- Gap analysis accounts for importance and proficiency level, rather than only listing missing strings.
- Roadmap steps and progress are saved for later viewing.
- Spring Security enforces authenticated user and admin route access; owned resume lookups use the authenticated account.
- Existing schema/templates can be reused during migration rather than requiring a separate frontend rewrite.

### Limitations

- Skill extraction is vocabulary/regex based and can miss unlisted synonyms, context, or skills implied but not named.
- Rule match score checks whether a skill exists and does not incorporate the user's level; skill levels are handled separately by the gap calculation.
- SBERT is optional and unavailable in the reviewed workspace because its local files are missing; therefore current recommendations are rule-only until installed and checked.
- No Java model training pipeline is run during requests. The only learned model used for matching is the optional pretrained SBERT artifact.
- Learning guidance quality depends on the local JSON knowledge base and populated `learning_resources` rows; fallback descriptions may be generic.
- MySQL schema changes are manual; there is no versioned migration tool.
- The notification read SQL does not match the checked-in schema.
- Resume skill source handling can remove profile-origin skills when a resume is deleted.
- Model-registry promotion currently does not switch the ONNX model used by inference.
- Live MySQL behavior, complete user/admin browser flows, and real SBERT inference are not verified by the recorded tests.
- Recommendations and user-uploaded resumes contain personal data; deployment must protect database/filesystem access and configure HTTPS/session-cookie security.

### Future scope

- Add database migrations and automated schema-compatibility checks.
- Fix notification read schema/query alignment and add an integration test for notification actions.
- Track resume and profile skill provenance separately so deleting one source does not remove another.
- Connect validated model registry selection to actual model loading, or label model actions clearly as metadata-only.
- Add domain-specific exception mapping and bean validation for input DTOs.
- Add OCR for scanned documents, more document formats, richer skill ontology/context handling, and measured extraction evaluation.
- Add a live MySQL end-to-end test profile and browser-level user/admin regression checks using disposable data.
- Install and validate the pinned SBERT model; add repeatable inference tests with known sample texts and record model checksum/version.
- Improve roadmap resource coverage and collect user feedback on recommendation usefulness.
- Add observability for failed database seeding, upload processing, and model availability.

### Conclusion

The repository-root Java application has implemented the major career-guidance workflow and has a recorded 40-test pass and build pass from 3 December 2026. Its architecture is a Spring Boot monolith with server-rendered Jinja-compatible pages, MySQL persistence, PDF/DOCX parsing, vocabulary-based NLP, rule-based matching, optional SBERT, weighted skill-gap analysis, and curated roadmap generation. The project is not ready for an unconditional live-demo or production sign-off until the schema mismatch and skill provenance issue are fixed and the root application is revalidated against MySQL. SBERT should only be presented as operational after model setup and health/inference verification.

## 4. Viva questions with simple answers

### Java and application design

1. **What is Java?** Java is an object-oriented programming language that runs on a Java Virtual Machine.
2. **What is a class?** A class is a blueprint that defines data and behavior for objects.
3. **What is an object?** An object is a runtime instance of a class.
4. **What is an interface?** An interface defines methods that implementing classes agree to provide.
5. **What is dependency injection?** It is supplying a class's dependencies from the framework instead of constructing them directly.
6. **How does this project use dependency injection?** Spring creates controllers and services and injects repositories and other services through constructors.
7. **What is a Java record?** A record is a concise class for data-carrying values; the project uses one for upload results and small internal values.
8. **Why are packages used?** Packages group related classes and avoid name collisions.
9. **What does `@Service` mean?** It marks a Spring-managed component that holds business workflow logic.
10. **Why use logging?** Logging records operational failures and status without printing diagnostic output to the browser.

### Spring Boot and Spring Security

11. **What is Spring Boot?** It is a framework that configures and starts Spring applications with sensible defaults.
12. **What is Spring MVC?** It maps HTTP requests to controller methods and returns views or response data.
13. **What is a controller?** A controller accepts web requests and delegates work to services.
14. **What is a service layer?** It contains reusable application rules and workflows between controllers and persistence.
15. **What is Spring Security used for here?** It handles login, session authentication, CSRF, logout, and role-based access.
16. **What is role-based access control?** It allows or denies features based on a user's assigned role; admin routes require `ADMIN`.
17. **What is CSRF?** Cross-Site Request Forgery is an attack that tricks a logged-in browser into submitting an unwanted request.
18. **How does the app manage login state?** It uses an HTTP session and a session cookie.
19. **How are new passwords stored?** They are hashed with BCrypt; plaintext passwords are not stored for new accounts.
20. **Why does the encoder support scrypt and PBKDF2?** It must verify legacy password hashes created by the earlier Flask system and can upgrade them after successful login.

### MySQL, Hibernate, and JPA

21. **What is MySQL?** MySQL is a relational database that stores project accounts, career data, skills, analyses, and progress.
22. **What is a primary key?** It uniquely identifies a row in a table.
23. **What is a foreign key?** It links a row to a related row in another table.
24. **What is JPA?** JPA is the Java standard for mapping objects to relational database tables.
25. **What is Hibernate?** Hibernate is the JPA implementation used by Spring Data JPA.
26. **What is a JPA entity?** It is a Java class mapped to a database table.
27. **What does a Spring Data repository provide?** It provides common database operations without writing each query manually.
28. **Why does this project also use `JdbcTemplate`?** Some reports and legacy table workflows use direct parameterized SQL through `SqlAccess`.
29. **What is SQL injection?** It is an attack where input changes the meaning of a SQL query; bound parameters help prevent it.
30. **Does Hibernate create the production schema here?** No. `ddl-auto=none` is configured, so the MySQL schema must already exist.

### REST APIs and frontend

31. **What is a REST API?** It is an HTTP interface that exposes resources or operations, commonly using JSON.
32. **Does this project have a separate frontend application?** No. Spring serves the existing HTML templates and static assets, with some JavaScript JSON calls.
33. **What is the difference between a page route and a JSON route?** A page route returns rendered HTML; a JSON route returns structured data to the browser.
34. **What is the purpose of `/health`?** It reports a basic database connection check and whether SBERT initialized.
35. **What does HTTP POST usually do in this app?** It submits a form or state-changing action such as uploading a resume or updating roadmap progress.

### NLP and resume processing

36. **What is NLP?** Natural Language Processing is software work that extracts or interprets information from human language.
37. **How does the project extract resume text?** PDFBox handles PDF files and Apache POI handles DOCX files.
38. **Which resume formats are supported?** PDF and DOCX.
39. **How does skill extraction work in the Java app?** It searches text using boundary-aware regular expressions over curated and database vocabularies.
40. **What is skill normalization?** It maps variants such as aliases or abbreviations to a canonical skill name.
41. **Is the skill extractor a trained machine-learning model?** No. The Java extractor is a curated vocabulary and rule-based matcher.
42. **Why validate file magic bytes?** It checks that the content resembles the claimed PDF or DOCX format rather than trusting the filename alone.
43. **Where are uploaded resumes stored?** The binary file is stored in the configured local upload directory; metadata and extracted text are in MySQL.

### SBERT, machine learning, and career matching

44. **What is SBERT?** Sentence-BERT is a transformer model that creates vector embeddings for sentences or text passages.
45. **What does an embedding represent?** It is a numeric vector used to compare semantic meaning.
46. **How does the system compare SBERT embeddings?** It uses cosine similarity between the candidate text and a career description.
47. **What is the SBERT model used by this project?** The Java service is configured for the pretrained `all-MiniLM-L6-v2` ONNX model, which produces 384-dimensional embeddings.
48. **Is SBERT available in the reviewed workspace?** No. The model and vocabulary files are absent, so actual semantic inference is unavailable until they are installed and checked.
49. **How does the rule-based career score work?** It measures required and preferred skill coverage, weighting required coverage more heavily.
50. **What are the default hybrid matching weights?** When SBERT is available, the default is 70% rule score and 30% semantic score.
51. **What happens if SBERT is unavailable?** The application returns rule-based recommendations and reports the semantic model status.
52. **Does the Java request workflow train a model?** No. It performs deterministic matching and can run a pretrained local SBERT model; it does not train one during requests.
53. **Is TF-IDF implemented in the Java matcher?** No. The Java recommendation path writes zero to the TF-IDF similarity field.

### Skill gaps, roadmaps, and architecture

54. **How are proficiency levels ordered?** None, Beginner, Intermediate, Advanced, and Expert.
55. **What does Partial mean in a skill gap?** The user has the skill but their recorded level is below the career's minimum level.
56. **How is gap priority calculated?** It combines requirement importance, the remaining proficiency gap, and a severity multiplier.
57. **Where does the roadmap content come from?** From the bundled learning knowledge-base JSON and any matching `learning_resources` rows in MySQL.
58. **Is the roadmap generated by an LLM?** No. It is generated with deterministic rules, stages, prerequisites, and curated data.
59. **What architecture style does the app use?** It is a layered monolith with controllers, services, repositories/data access, entities, and templates.
60. **What is one known database issue to disclose in a viva?** The notification read endpoints use a `read_at` column absent from the checked-in MySQL schema.
61. **What is the status of the project tests?** Existing Surefire reports show 40 tests passing, but they do not certify live MySQL or SBERT inference.
62. **What should be checked before demonstrating admin pages?** Confirm that an existing database account has the `admin` role; public registration only creates student accounts.

## 5. Step-by-step project demonstration script

### Before the demonstration

- Start the root Spring Boot project using Java 25, Maven, and a disposable or backed-up MySQL database containing the supplied schema and catalog data.
- Set `DB_URL` (or DB host/name values), `DB_USER`, and `DB_PASSWORD` in the process environment. Do not display secrets.
- Check `/health`. Confirm `database=connected`. Check `sbert_available`; in the reviewed workspace it is false because model files are missing, so plan to demonstrate the matching status honestly as rule-only. To demonstrate actual semantic scoring, install the pinned model and vocab first and confirm the status changes to ready.
- Have one test student account, a PDF or DOCX resume under 5 MiB with recognizable listed skills, and a separate pre-existing account whose database role is `admin`. Do not expect registration to create an administrator.
- Because the schema does not include `notifications.read_at`, avoid claiming the mark-read actions work until corrected and rechecked.

### Demonstration

1. **Open the application.** Visit `http://localhost:8080/`. Show the landing page and public career listing. Open `/health` briefly to show database and AI readiness.
2. **Register a user.** Choose Register, enter a name, email, and password, submit, and show the success message/redirect. Explain that the new account receives the student role.
3. **Log in.** Sign in with the created email/password. Show the session-authenticated dashboard.
4. **Upload a resume.** Open Resume, choose the sample PDF/DOCX, upload it, and show the result page. Point out format/size checks and processing status.
5. **Show extracted skills.** Review the extracted text/skill list and categories. Confirm selected skills if the page prompts for confirmation. Explain that names come from the curated/database vocabulary and alias normalizer.
6. **Show career recommendations.** Open Recommendations. Show the ranked roles, rule score, and matched/missing skill lists. If the page has no candidate skills, add profile/resume skills before continuing.
7. **Explain Rule-Based and SBERT matching.** Show the rule-based portion. Read the SBERT availability/status from `/health` and the recommendation page. If ready, show the semantic score and explain the default 70/30 hybrid weights. If unavailable, explicitly say the results are rule-only; do not label them as semantic matches.
8. **Show skill gap analysis.** Choose a career and open Skill Gap. Explain matched/partial/missing skills, proficiency levels, importance, readiness percentage, and priority ordering.
9. **Show the learning roadmap.** Generate/open the roadmap for the same career. Show stages, prerequisite information, learning resources where populated, and update one node's status to demonstrate progress persistence.
10. **Log in as admin.** Log out using the app's logout control. Sign in with the pre-existing admin account. Show that the admin dashboard is separate and that a student cannot access `/admin/**`.
11. **Demonstrate admin features.** Show user list/status controls, resume records, career and career-skill management, skills and aliases, recommendation/gap/roadmap records, activity, and experiment/model registry pages. Describe model promote/rollback as registry metadata in the current implementation; it does not switch the loaded ONNX model.

## 6. Final project status

| Area | Status based on reviewed evidence |
|---|---|
| Completed functionality in source | Authentication/roles, profile operations, PDF/DOCX resume handling and skill extraction, career catalog/recommendations, gap analysis, roadmap/progress, analytics, and admin pages/routes are present in the root Java source. |
| Remaining issues | Notification `read_at` column mismatch; resume skill provenance can be lost; registration lacks a transaction; model registry actions are not connected to runtime model selection; legacy plaintext password fallback; unused validation dependency and recalculation flags; style/central exception-handling improvements. |
| Testing status | Existing generated records: 16 suites, 40 tests, all passing on 3 Dec 2026. No live MySQL, browser, or actual SBERT inference test is recorded. Not re-run in this environment. |
| Build status | Existing audit records `mvn clean install` success and a packaged JAR dated 3 Dec 2026. Rebuild not possible here: Java 8.0.45 is available, Java 25 is required, and Maven is not installed. |
| Database status | MySQL driver/configuration and 24-table scripts exist; schema DDL is disabled at application startup. Root Java application was not verified against a live database in this review. |
| AI model status | Regex/taxonomy extraction and rule-based matching are implemented. ONNX SBERT is optional in source, but model and vocabulary are absent locally; semantic inference is currently unavailable/unverified. No request-time model training exists. |
| Final readiness | Suitable as a substantial academic implementation and documentation/viva basis. Live-demo readiness is conditional on a working Java 25/Maven/MySQL setup, correction of schema/data-provenance issues, and honest SBERT status disclosure. Do not claim a fully verified end-to-end Java deployment based only on the unit-test report. |

