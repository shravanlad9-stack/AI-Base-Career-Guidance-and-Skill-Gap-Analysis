# Flask to Spring Boot Route Migration Mapping

Every Python Flask route (`app.py` and `routes/*.py`) has been mapped to a Spring Boot controller endpoint in `src/main/java/com/career/controller/`.

## 1. Public, Auth & Dashboard Routes

| Flask Route | HTTP | Spring Boot Endpoint | Controller / Handler | Auth |
|---|---|---|---|---|
| `/` | GET | `/` | `HomeController.index` | Public |
| `/presentation` | GET | `/presentation` | `HomeController.presentation` | Public |
| `/health` | GET | `/health` | `HealthController.health` | Public |
| `/register` | GET, POST | `/register` | `AuthController.registerPage`, `register` | Public |
| `/login` | GET, POST | `/login` | `AuthController.loginPage` + Spring Security | Public |
| `/logout` | GET, POST | `/logout` | Spring Security logout handler | Authenticated |
| `/dashboard` | GET | `/dashboard` | `HomeController.dashboard` | User / Admin |
| `/search` | GET | `/search` | `SearchController.search` | User / Admin |

## 2. Profile Routes (`routes/profile.py` -> `ProfileController`)

| Flask Route | HTTP | Spring Boot Endpoint | Auth |
|---|---|---|---|
| `/profile` | GET | `/profile` | User / Admin |
| `/profile/api` | GET | `/profile/api` | User / Admin |
| `/profile/update` | POST | `/profile/update` | User / Admin |
| `/profile/education/add` | POST | `/profile/education/add` | User / Admin |
| `/profile/education/delete/<id>` | POST | `/profile/education/delete/{id}` | Owner |
| `/profile/skills/add`, `/profile/skill/add` | POST | `/profile/skills/add`, `/profile/skill/add` | User / Admin |
| `/profile/skills/delete/<id>` | POST | `/profile/skills/delete/{id}` | Owner |
| `/profile/experience/add` | POST | `/profile/experience/add` | User / Admin |
| `/profile/experience/delete/<id>` | POST | `/profile/experience/delete/{id}` | Owner |
| `/profile/projects/add` | POST | `/profile/projects/add` | User / Admin |
| `/profile/projects/delete/<id>` | POST | `/profile/projects/delete/{id}` | Owner |
| `/profile/certifications/add` | POST | `/profile/certifications/add` | User / Admin |
| `/profile/certifications/delete/<id>` | POST | `/profile/certifications/delete/{id}` | Owner |
| `/profile/interests/update` | POST | `/profile/interests/update` | User / Admin |

## 3. Resume & NLP Routes (`routes/resume.py` -> `ResumeController`)

| Flask Route | HTTP | Spring Boot Endpoint | Auth |
|---|---|---|---|
| `/resume` | GET | `/resume` | User / Admin |
| `/resume/upload` | POST | `/resume/upload` | User / Admin |
| `/api/resume/upload` | POST | `/api/resume/upload` | User / Admin |
| `/api/extract-skills` | POST | `/api/extract-skills` | User / Admin |
| `/api/normalize-skills` | POST | `/api/normalize-skills` | User / Admin |
| `/api/resume/<id>` | GET | `/api/resume/{id}` | Owner |
| `/resume/result/<id>` | GET | `/resume/result/{id}` | Owner |
| `/resume/confirm-skills` | POST | `/resume/confirm-skills` | Owner |
| `/resume/preview/<id>` | GET | `/resume/preview/{id}` | Owner |
| `/resume/delete/<id>` | POST | `/resume/delete/{id}` | Owner |
| `/resume/reprocess/<id>` | POST | `/resume/reprocess/{id}` | Owner |

## 4. Career, Matching, Skill Gap & Roadmap Routes (`CareerController`, `SkillGapRoadmapController`)

| Flask Route | HTTP | Spring Boot Endpoint | Auth |
|---|---|---|---|
| `/careers` | GET | `/careers` | Public |
| `/career/<id>` | GET | `/career/{id}` | Public (with optional user match) |
| `/api/careers`, `/api/careers/<id>`, `/api/career/<id>`, `/api/careers/<id>/skills` | GET | `/api/careers`, `/api/careers/{id}`, `/api/career/{id}`, `/api/careers/{id}/skills` | Public |
| `/recommendations`, `/career/recommendations` | GET | `/recommendations`, `/career/recommendations` | User / Admin |
| `/recommendations/recalculate` | POST | `/recommendations/recalculate` | User / Admin |
| `/career/recommendation-history` | GET | `/career/recommendation-history` | User / Admin |
| `/career-matches`, `/api/career-matches`, `/api/career/recommendations` | GET | `/career-matches`, `/api/career-matches`, `/api/career/recommendations` | User / Admin |
| `/career/compare` | GET | `/career/compare` | User / Admin |
| `/skill-gap`, `/skill-gap/` | GET | `/skill-gap`, `/skill-gap/` | User / Admin |
| `/skill-gap/analyze/<id>`, `/skill-gap/<id>` | GET | `/skill-gap/analyze/{id}`, `/skill-gap/{id}` | User / Admin |
| `/skill-gap/api/<id>` | GET | `/skill-gap/api/{id}` | User / Admin |
| `/skill-gap/<id>/analyze` | POST | `/skill-gap/{id}/analyze` | User / Admin |
| `/skill-gap/history` | GET | `/skill-gap/history` | User / Admin |
| `/roadmap`, `/roadmap/` | GET | `/roadmap`, `/roadmap/` | User / Admin |
| `/career/<id>/learning-roadmap`, `/roadmap/<id>` | GET | `/career/{id}/learning-roadmap`, `/roadmap/{id}` | User / Admin |
| `/api/career/<id>/learning-roadmap` | GET | `/api/career/{id}/learning-roadmap` | User / Admin |
| `/roadmap/<id>/generate`, `/roadmap/generate/<id>` | POST | `/roadmap/{id}/generate`, `/roadmap/generate/{id}` | User / Admin |
| `/roadmap/node/<id>/status`, `/learning-roadmap/<id>/progress` | POST, PUT | `/roadmap/node/{id}/status`, `/learning-roadmap/{id}/progress` | Owner |
| `/roadmap/history` | GET | `/roadmap/history` | User / Admin |

## 5. Analytics & Notifications Routes (`AnalyticsController`, `NotificationController`)

| Flask Route | HTTP | Spring Boot Endpoint | Auth |
|---|---|---|---|
| `/analytics` | GET | `/analytics` | User / Admin |
| `/api/analytics/skills` | GET | `/api/analytics/skills` | User / Admin |
| `/api/analytics/career-matches` | GET | `/api/analytics/career-matches` | User / Admin |
| `/api/analytics/skill-gap` | GET | `/api/analytics/skill-gap` | User / Admin |
| `/api/analytics/learning-progress` | GET | `/api/analytics/learning-progress` | User / Admin |
| `/api/admin/analytics` | GET | `/api/admin/analytics` | Admin |
| `/notifications/api` | GET | `/notifications/api` | User / Admin |
| `/notifications/<id>/read` | POST | `/notifications/{id}/read` | Owner |
| `/notifications/read-all` | POST | `/notifications/read-all` | User / Admin |

## 6. Admin & Monitoring Routes (`AdminController`, `ResumeController`, `AdminMonitoringController`)

| Flask Route | HTTP | Spring Boot Endpoint | Auth |
|---|---|---|---|
| `/admin`, `/admin/`, `/admin/dashboard` | GET | `/admin`, `/admin/`, `/admin/dashboard` | Admin |
| `/admin/users`, `/admin/users/<id>` | GET | `/admin/users`, `/admin/users/{id}` | Admin |
| `/admin/users/<id>/toggle-status`, `/admin/users/<id>/delete` | POST | `/admin/users/{id}/toggle-status`, `/admin/users/{id}/delete` | Admin |
| `/admin/resumes`, `/admin/resumes/<id>/view` | GET | `/admin/resumes`, `/admin/resumes/{id}/view` | Admin |
| `/admin/skills`, `/admin/skills/add`, `/admin/skills/edit/<id>`, `/admin/skills/<id>/toggle` | GET / POST | `/admin/skills`, `/admin/skills/add`, `/admin/skills/edit/{id}`, `/admin/skills/{id}/toggle` | Admin |
| `/admin/skills/<id>/aliases`, `/admin/skills/aliases/<id>/delete` | GET, POST / POST | `/admin/skills/{id}/aliases`, `/admin/skills/aliases/{id}/delete` | Admin |
| `/admin/careers`, `/admin/careers/add`, `/admin/careers/edit/<id>`, `/admin/careers/delete/<id>` | GET / POST | `/admin/careers`, `/admin/careers/add`, `/admin/careers/edit/{id}`, `/admin/careers/delete/{id}` | Admin |
| `/admin/careers/<id>/skills`, `/admin/careers/<id>/skills/add`, `/admin/careers/<id>/skills/delete/<skillId>` | GET / POST | `/admin/careers/{id}/skills`, `/admin/careers/{id}/skills/add`, `/admin/careers/{id}/skills/delete/{skillId}` | Admin |
| `/admin/matches`, `/admin/skill-gaps`, `/admin/roadmaps`, `/admin/roadmaps/<id>` | GET | `/admin/matches`, `/admin/skill-gaps`, `/admin/roadmaps`, `/admin/roadmaps/{id}` | Admin |
| `/admin/activity`, `/admin/profile`, `/admin/experiments`, `/admin/models` | GET | `/admin/activity`, `/admin/profile`, `/admin/experiments`, `/admin/models` | Admin |
| `/admin/models/<id>/promote`, `/admin/models/<id>/rollback` | POST | `/admin/models/{id}/promote`, `/admin/models/{id}/rollback` | Admin |
| `/api/admin/{dashboard,users,users/{id},careers,skills,matches,skill-gaps,roadmaps,activity}` | GET | Identical paths in `AdminController` | Admin |
| `/api/admin/users/<id>/status` | POST | `/api/admin/users/{id}/status` | Admin |
| *(New Java Monitoring)* | GET / POST | `/api/admin/monitoring`, `/api/admin/sbert/reload` | Admin |
