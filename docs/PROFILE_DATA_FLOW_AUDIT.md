# Profile Data Flow Audit
**Project:** AI-Based Career Guidance and Skill Gap Analysis System  
**Audited:** 2026-08-18  
**Status:** CRITICAL BUGS FOUND — See Fixes Below

---

## Data Flow Stages

```
Frontend form
    ↓
HTTP Request (POST /profile/update, /profile/education/add, etc.)
    ↓
Flask route (routes/profile.py)
    ↓
Validation
    ↓
Database UPDATE / INSERT
    ↓
Database SELECT (re-query after save)
    ↓
Template render / redirect
    ↓
UI display
```

---

## Stage-by-Stage Status

### Stage 1 — Frontend Form
**Status: WORKING (mostly)**

| Section | Form action | Method | Submit button | Status |
|---|---|---|---|---|
| Personal Information | `/profile/update` | POST | `type="submit"` | ✅ WORKING |
| Add Skill | `/profile/skills/add` | POST | `type="submit"` | ✅ WORKING |
| Add Education | `/profile/education/add` | POST | `type="submit"` | ✅ WORKING |
| Add Experience | `/profile/experience/add` | POST | `type="submit"` | ✅ WORKING |
| Add Project | `/profile/projects/add` | POST | `type="submit"` | ✅ WORKING |
| Add Certification | `/profile/certifications/add` | POST | `type="submit"` | ✅ WORKING |
| Career Interests | `/profile/interests/update` | POST | `type="submit"` | ✅ WORKING |

All forms use standard HTML POST with named inputs. No JavaScript fetch/AJAX is used for saves.  
No JavaScript errors prevent form submission.

### Stage 2 — Flask Routes
**Status: PARTIAL — Personal info update has no UPSERT guard**

| Route | Method | Auth guarded | Reads session user_id | Status |
|---|---|---|---|---|
| `GET /profile` | GET | ✅ | ✅ | ✅ WORKING |
| `POST /profile/update` | POST | ✅ | ✅ | ⚠️ NO UPSERT |
| `POST /profile/education/add` | POST | ✅ | ✅ | ✅ WORKING |
| `POST /profile/skills/add` | POST | ✅ | ✅ | ✅ WORKING |
| `POST /profile/experience/add` | POST | ✅ | ✅ | ✅ WORKING |
| `POST /profile/projects/add` | POST | ✅ | ✅ | ✅ WORKING |
| `POST /profile/certifications/add` | POST | ✅ | ✅ | ✅ WORKING |
| `POST /profile/interests/update` | POST | ✅ | ✅ | ✅ WORKING |

**Security:** All routes correctly use `session.get('user_id')` and all DELETEs include  
`AND user_id = %s` ensuring users cannot delete/modify other users' data. ✅

### Stage 3 — Database INSERT/UPDATE
**Status: BROKEN — 5 silent failures due to column name mismatches**

#### Bug 1: `education` table — CRITICAL
```sql
-- Route sends (profile.py line 128):
INSERT INTO education (user_id, degree, institution, field_of_study, start_year, end_year, grade)
-- But initialize_schema() created column named:
cgpa_percentage  ← WRONG NAME
-- Result: Unknown column 'grade' — silent INSERT failure
```

#### Bug 2: `experience` table — CRITICAL
```sql
-- Route sends (profile.py line 240):
INSERT INTO experience (user_id, job_title, company_name, employment_type, start_date, end_date, currently_working, description)
-- But initialize_schema() created column named:
company  ← WRONG NAME (missing company_name)
-- Also missing: employment_type column entirely
-- Result: Unknown column 'company_name' — silent INSERT failure
```

#### Bug 3: `projects` table — CRITICAL
```sql
-- Route sends (profile.py line 278):
INSERT INTO projects (user_id, project_name, description, technologies, project_url)
-- But initialize_schema() created columns named:
title  ← wrong (should be project_name)
technologies_used  ← wrong (should be technologies)
-- Result: Unknown column 'project_name' — silent INSERT failure
```

#### Bug 4: `certifications` table — CRITICAL
```sql
-- Route sends (profile.py line 319):
INSERT INTO certifications (user_id, certificate_name, issuing_organization, issue_date, credential_id, credential_url)
-- But initialize_schema() created column named:
title  ← wrong (should be certificate_name)
-- Result: Unknown column 'certificate_name' — silent INSERT failure
```

#### Bug 5: `career_interests.interest_level` — CRITICAL
```sql
-- Route sends (profile.py line 357):
INSERT INTO career_interests (user_id, career_name, interest_level) VALUES (%s, %s, 'High')
-- But initialize_schema() created:
interest_level INT DEFAULT 3  ← INT type, but route sends VARCHAR 'High'/'Medium'/'Low'
-- Also: no UNIQUE KEY on (user_id, career_name), so ON DUPLICATE KEY UPDATE has no key to match
-- Result: Data type mismatch error, ON DUPLICATE KEY fails
```

#### Bug 6: `update_profile` — no UPSERT (MAJOR)
```python
# routes/profile.py line 87-92:
Database.execute_query("UPDATE profiles SET ... WHERE user_id = %s", ...)
# If profile row does not exist → rowcount = 0 → silent no-op
# Should be: INSERT INTO profiles ... ON DUPLICATE KEY UPDATE ...
```

### Stage 4 — Profile Completion Calculation
**Status: BROKEN — Fake data inflates score**

```python
# utils/profile.py lines 33-40:
def get_user_skills(user_id):
    if Database.check_connection():
        # real query ...
    else:
        # Fallback for development/offline testing
        return [
            {'skill_name': 'Python', ...},   ← FAKE
            {'skill_name': 'SQL', ...},       ← FAKE
            {'skill_name': 'Pandas', ...},    ← FAKE
            {'skill_name': 'Machine Learning', ...},  ← FAKE
            {'skill_name': 'Git', ...}        ← FAKE
        ]
```

When DB is offline: `calculate_profile_completion()` receives 5 fake skills, awards  
`(5/5) * 25 = 25` skill points → final score ≈ 18-25% even with empty real profile.  
When DB IS online but education/experience INSERTs fail: those sections score 0.

### Stage 5 — UI Display (Completion Status Text)
**Status: MISSING — No human-readable status label**

The template shows `{{ completion_percentage }}%` badge and progress bar, but no  
status label (Getting Started / In Progress / Almost Complete / etc.)

---

## Complete Field Mapping

### Personal Information

| Frontend field | HTML name | Flask var | DB column | DB table | Status |
|---|---|---|---|---|---|
| Full Name | `full_name` | `full_name` | `full_name` | `profiles` | ✅ |
| Email (readonly) | — | — | `email` | `users` | ✅ display only |
| Phone | `phone` | `phone` | `phone` | `profiles` | ✅ |
| Current Location | `location` | `location` | `location` | `profiles` | ✅ |
| Preferred Work Location | `preferred_location` | `preferred_location` | `preferred_location` | `profiles` | ✅ |
| Career Goal | `career_goal` | `career_goal` | `career_goal` | `profiles` | ✅ |
| Bio | `bio` | `bio` | `bio` | `profiles` | ✅ |

### Education (modal form → add_education route)

| Frontend field | HTML name | Flask var | DB column | DB table | Status |
|---|---|---|---|---|---|
| Degree | `degree` | `degree` | `degree` | `education` | ✅ |
| Institution | `institution` | `institution` | `institution` | `education` | ✅ |
| Field of Study | `field_of_study` | `field_of_study` | `field_of_study` | `education` | ✅ |
| Start Year | `start_year` | `start_year` | `start_year` | `education` | ✅ |
| End Year | `end_year` | `end_year` | `end_year` | `education` | ✅ |
| Grade | `grade` | `grade` | `grade` | `education` | ❌ BROKEN — column named `cgpa_percentage` in schema |

### Experience (modal form → add_experience route)

| Frontend field | HTML name | Flask var | DB column | DB table | Status |
|---|---|---|---|---|---|
| Job Title | `job_title` | `job_title` | `job_title` | `experience` | ✅ |
| Company Name | `company_name` | `company_name` | `company_name` | `experience` | ❌ BROKEN — column named `company` in schema |
| Employment Type | `employment_type` | `employment_type` | `employment_type` | `experience` | ❌ BROKEN — column missing in schema |
| Start Date | `start_date` | `start_date` | `start_date` | `experience` | ✅ |
| End Date | `end_date` | `end_date` | `end_date` | `experience` | ✅ |
| Currently Working | `currently_working` | `currently_working` | `currently_working` | `experience` | ✅ |
| Description | `description` | `description` | `description` | `experience` | ✅ |

### Projects (modal form → add_project route)

| Frontend field | HTML name | Flask var | DB column | DB table | Status |
|---|---|---|---|---|---|
| Project Name | `project_name` | `project_name` | `project_name` | `projects` | ❌ BROKEN — column named `title` in schema |
| Technologies | `technologies` | `technologies` | `technologies` | `projects` | ❌ BROKEN — column named `technologies_used` in schema |
| Project URL | `project_url` | `project_url` | `project_url` | `projects` | ✅ |
| Description | `description` | `description` | `description` | `projects` | ✅ |

### Certifications (modal form → add_certification route)

| Frontend field | HTML name | Flask var | DB column | DB table | Status |
|---|---|---|---|---|---|
| Certificate Name | `certificate_name` | `certificate_name` | `certificate_name` | `certifications` | ❌ BROKEN — column named `title` in schema |
| Issuing Organization | `issuing_organization` | `issuing_organization` | `issuing_organization` | `certifications` | ✅ |
| Issue Date | `issue_date` | `issue_date` | `issue_date` | `certifications` | ✅ |
| Credential ID | `credential_id` | `credential_id` | `credential_id` | `certifications` | ✅ |
| Credential URL | `credential_url` | `credential_url` | `credential_url` | `certifications` | ✅ |

### Career Interests (inline form → update_interests route)

| Frontend field | HTML name | Flask var | DB column | DB table | Status |
|---|---|---|---|---|---|
| Career Name | `career_name` | `career_name` | `career_name` | `career_interests` | ✅ |
| Interest Level | `interest_level` | `interest_level` | `interest_level` | `career_interests` | ❌ BROKEN — column is INT but route sends VARCHAR |

---

## Profile Completion Calculation

**Algorithm:** Weighted, fully dynamic from real DB data.

| Category | Weight | Counts as complete when |
|---|---|---|
| Personal Info (name, phone, location, bio) | 15% | Each filled field = 15/4 per field |
| Career Goal | 5% | `career_goal` is non-empty |
| Education | 15% | ≥ 1 education record exists |
| Skills | 25% | Proportional: (count/5) × 25, max 25 |
| Experience | 15% | ≥ 1 experience record exists |
| Projects | 10% | ≥ 1 project record exists |
| Certifications | 5% | ≥ 1 certification record exists |
| Career Interests | 10% | ≥ 1 interest record exists |
| **Total** | **100%** | |

**Empty/NULL/whitespace-only fields** count as incomplete. ✅  
**Single source of truth:** Backend Python calculates; frontend only displays. ✅

---

## Security Verification

- ✅ All profile endpoints use `@login_required`
- ✅ `session.get('user_id')` used — no hardcoded IDs
- ✅ DELETE queries use `WHERE id = %s AND user_id = %s`
- ✅ UPDATE/INSERT profile uses authenticated user_id only
- ✅ Parameterized queries throughout — no SQL injection risk
- ✅ Email field is `readonly` in template — users cannot change email via profile form
