# API & Route Documentation

All routes below are verified directly in `src/main/java/com/career/controller/`.

## Authentication & Error Conventions
- **Authentication:** Session-cookie (`JSESSIONID`) authentication managed by Spring Security (`SecurityConfiguration.java`). Unauthenticated browser requests redirect to `/login`.
- **CSRF:** State-changing `POST`/`PUT` requests require `_csrf` form parameter or `X-XSRF-TOKEN` header.
- **Error Responses:** `GlobalErrorHandler` returns JSON `{"success": false, "status": <code>, "error": "<message>"}` for `/api/**` and `Accept: application/json` requests (`400`, `401`, `403`, `404`, `500`), and `403.html`/`404.html`/`500.html` for browser requests. Rate-limited requests return HTTP `429`.

---

## 1. Public & Health Endpoints

| Method | Path | Auth | Parameters / Body | Response |
|---|---|---|---|---|
| `GET` | `/` | Public | — | HTML landing page (`index.html`) |
| `GET` | `/presentation` | Public | — | HTML project presentation (`presentation.html`) |
| `GET` | `/login` | Public | Optional `?error`, `?logout`, `?next` | HTML login page (`login.html`) |
| `POST` | `/login` | Public (CSRF) | Form: `email`, `password` | Redirect `/dashboard` or `/admin/dashboard` (`/login?error` on failure) |
| `GET` | `/register` | Public | — | HTML registration page (`register.html`) |
| `POST` | `/register` | Public (CSRF) | Form: `full_name`, `email`, `password` (8–72 chars), `confirm_password`, optional `phone` | Redirect `/login` or `/register` with flash error |
| `GET/POST` | `/logout` | Authenticated | — | Invalidates session, clears `JSESSIONID`, redirects `/login?logout` |
| `GET` | `/careers` | Public | Query: `q`, `category`, `demand`, `growth` | HTML career catalog (`careers.html`) |
| `GET` | `/career/{id}` | Public | Path: `id` | HTML career detail (`career_detail.html`) or `404` |
| `GET` | `/api/careers` | Public | Query: `q` / `search`, `category`, `demand`, `growth`, `skill` | JSON `{success, count, careers}` |
| `GET` | `/api/careers/{id}`, `/api/career/{id}` | Public | Path: `id` | JSON `{success, career, required_skills, preferred_skills, all_skills, summary}` |
| `GET` | `/api/careers/{id}/skills` | Public | Path: `id`, Query: `type` (`Required`/`Preferred`) | JSON `{success, career_id, career_name, count, skills}` |
| `GET` | `/search` | Public | Query: `q` | HTML search results (`search_results.html`) |
| `GET` | `/health` | Public | — | JSON `{status, database, database_latency_ms, sbert_available, sbert_status, sbert_model, embedding_dimension, sbert_metrics, jvm}` |
| `GET` | `/actuator/health` | Public (`details`: `ADMIN`) | — | Spring Boot Actuator health (`db`, `diskSpace`, `sbert`) |

---

## 2. Authenticated Student Endpoints

### Dashboard & Profile
| Method | Path | Parameters / Body | Response |
|---|---|---|---|
| `GET` | `/dashboard` | — | HTML dashboard (`dashboard.html`) with profile, skills, matches, gap, roadmap, activities |
| `GET` | `/profile` | — | HTML profile editor (`profile.html`) |
| `GET` | `/profile/api` | — | JSON `{profile, skills, education, experience, projects, certifications, interests, completion}` |
| `POST` | `/profile/update` | Form: `full_name`, `phone`, `date_of_birth`, `gender`, `location`, `preferred_location`, `career_goal`, `degree`, `experience_years`, `bio` | Redirect `/profile` |
| `POST` | `/profile/skills/add`, `/profile/skill/add` | Form: `skill_id` or `custom_skill_name`, `skill_level`, `years_experience` | Redirect `/profile` |
| `POST` | `/profile/skills/delete/{id}` | Path: `id` (owner-scoped) | Redirect `/profile` |
| `POST` | `/profile/education/add` / `delete/{id}` | Form fields / Path `id` | Redirect `/profile` |
| `POST` | `/profile/experience/add` / `delete/{id}` | Form fields / Path `id` | Redirect `/profile` |
| `POST` | `/profile/projects/add` / `delete/{id}` | Form fields / Path `id` | Redirect `/profile` |
| `POST` | `/profile/certifications/add` / `delete/{id}` | Form fields / Path `id` | Redirect `/profile` |
| `POST` | `/profile/interests/update` | Form: `career_name`, `interest_level` | Redirect `/profile` |

### Resume & NLP Skill Extraction
| Method | Path | Parameters / Body | Response |
|---|---|---|---|
| `GET` | `/resume` | — | HTML resume upload & list (`upload_resume.html`) |
| `POST` | `/resume/upload` | Multipart: `resume_file` (`.pdf`/`.docx`, max 5 MB) | Redirect `/resume/result/{id}` or JSON `{success, message, resume}` |
| `POST` | `/api/resume/upload` | Multipart: `resume_file` | JSON `{success, message, resume}` (`400`/`413` on invalid/oversize) |
| `GET` | `/resume/result/{id}` | Path: `id` (owner-scoped) | HTML extracted skills preview (`resume_result.html`) |
| `GET` | `/api/resume/{id}` | Path: `id` (owner-scoped) | JSON `{success, resume}` with extracted `skills` (`404` if not owner) |
| `GET` | `/resume/preview/{id}` | Path: `id` (owner-scoped) | Binary PDF/DOCX stream (`X-Content-Type-Options: nosniff`, `CSP: sandbox`) |
| `POST` | `/resume/confirm-skills` | Form: `confirmed_skills[]` | Saves skills to `user_skills` and redirects `/profile` |
| `POST` | `/resume/reprocess/{id}` | Path: `id` (owner-scoped) | Re-extracts text/skills and redirects `/resume/result/{id}` |
| `POST` | `/resume/delete/{id}` | Path: `id` (owner-scoped) | Deletes resume record + disk file and redirects `/resume` |
| `POST` | `/api/extract-skills` | JSON or form: `text` ($\le$ 200,000 chars) or `resume_id` | JSON `{success, skill_count, skills, categories}` |
| `POST` | `/api/normalize-skills` | JSON or form: `skills` array ($\le$ 500 items) | JSON `{success, raw_count, canonical_count, canonical_skills, normalized_items}` |

### Career Matching, Skill Gap, Roadmap, Analytics & Notifications
| Method | Path | Parameters / Body | Response |
|---|---|---|---|
| `GET` | `/recommendations`, `/career/recommendations` | — | HTML hybrid rule + SBERT matches (`recommendations.html`) |
| `POST` | `/recommendations/recalculate` | — | Recalculates and redirects `/recommendations` |
| `GET` | `/career-matches`, `/api/career-matches`, `/api/career/recommendations` | — | JSON `{success, user_id, candidate_skills, skills_count, recommendations, all_matches, semantic_available, semantic_status, matching_weights}` |
| `GET` | `/career/recommendation-history` | — | HTML history (`recommendation_history.html`) |
| `GET` | `/career/compare` | Query: `id` (up to 3 career IDs) | HTML career comparison (`career_compare.html`) |
| `GET` | `/skill-gap`, `/skill-gap/{id}`, `/skill-gap/analyze/{id}` | Path: `id` or Query: `career_id` | HTML skill gap analysis (`skill_gap.html`) |
| `GET` | `/skill-gap/api/{id}` | Path: `id` | JSON gap breakdown (`skill_coverage`, `matched_skills`, `partial_skills`, `missing_skills`, `priority_gaps`) |
| `POST` | `/skill-gap/{id}/analyze` | Path: `id` | Refreshes analysis and redirects `/skill-gap/{id}` |
| `GET` | `/skill-gap/history` | — | HTML gap history (`skill_gap_history.html`) |
| `GET` | `/roadmap`, `/roadmap/{id}`, `/career/{id}/learning-roadmap` | Path: `id` or Query: `career_id` | HTML 4-stage learning roadmap (`roadmap.html`) |
| `GET` | `/api/career/{id}/learning-roadmap` | Path: `id` | JSON `{career_id, career_name, total_skills, completed_skills, completion_percentage, phases, nodes}` |
| `POST` | `/roadmap/{id}/generate`, `/roadmap/generate/{id}` | Path: `id` | Regenerates roadmap preserving node progress |
| `POST`/`PUT` | `/roadmap/node/{id}/status`, `/learning-roadmap/{id}/progress` | Path: `id`, Form or JSON: `status` | JSON `{success, status}` |
| `GET` | `/roadmap/history` | — | HTML roadmap history (`roadmap_history.html`) |
| `GET` | `/analytics` | — | HTML analytics dashboard (`analytics.html`) |
| `GET` | `/api/analytics/skills`, `career-matches`, `skill-gap`, `learning-progress` | — | JSON `{success, data}` |
| `GET` | `/notifications/api` | — | JSON `{success, count, notifications}` (unread list) |
| `POST` | `/notifications/{id}/read` | Path: `id` | JSON `{success: true}` |
| `POST` | `/notifications/read-all` | — | JSON `{success: true}` |

---

## 3. Admin-Only Endpoints (`ROLE_ADMIN` Required)

| Method | Path | Purpose |
|---|---|---|
| `GET` | `/admin`, `/admin/dashboard` | Admin overview (`admin/dashboard.html`) |
| `GET` | `/admin/users`, `/admin/users/{id}` | Paginated user search and user detail view |
| `POST` | `/admin/users/{id}/toggle-status`, `/admin/users/{id}/delete` | Toggle active status or delete user (self-protection enforced) |
| `GET` | `/admin/resumes`, `/admin/resumes/{id}/view` | Admin resume list and resume metadata/skills view |
| `GET/POST` | `/admin/skills`, `/add`, `/edit/{id}`, `/{id}/toggle`, `/{id}/aliases`, `/aliases/{id}/delete` | Skill taxonomy & alias CRUD |
| `GET/POST` | `/admin/careers`, `/add`, `/edit/{id}`, `/delete/{id}`, `/{id}/skills`, `/{id}/skills/add`, `/{id}/skills/delete/{skillId}` | Career profiles & required/preferred skill CRUD |
| `GET` | `/admin/matches`, `/admin/skill-gaps`, `/admin/roadmaps`, `/admin/roadmaps/{id}`, `/admin/activity`, `/admin/profile` | Platform records & activity views |
| `GET/POST` | `/admin/experiments`, `/admin/models`, `/admin/models/{id}/promote`, `/admin/models/{id}/rollback` | Experiment metrics & model registry metadata |
| `GET` | `/api/admin/dashboard`, `users`, `users/{id}`, `careers`, `skills`, `matches`, `skill-gaps`, `roadmaps`, `activity`, `analytics` | JSON admin APIs (`password_hash` omitted) |
| `POST` | `/api/admin/users/{id}/status` | JSON `{is_active}` user status update |
| `GET` | `/api/admin/monitoring` | SBERT metrics, upload folder stats, failed resume count |
| `POST` | `/api/admin/sbert/reload` | Reload ONNX SBERT model from disk |
| `GET` | `/actuator/metrics`, `/actuator/info` | Spring Boot Actuator metrics and info |
