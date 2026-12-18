# Database Setup & Configuration Guide

**System Database:** `career_guidance_db` (MySQL 8.0+)

---

## 1. Overview
The **AI-Based Career Guidance and Skill Gap Analysis System** uses MySQL as its primary relational database. 

To ensure 100% operational uptime during live demonstrations, offline testing, or environment setups where MySQL is not installed, the application features an automatic **Offline Dataset Fallback Provider** ([`utils/career_fallback.py`](file:///d:/Project/utils/career_fallback.py)).

---

## 2. Database Schema Creation (MySQL)

### Step 1: Login to MySQL Console
```sql
mysql -u root -p
```

### Step 2: Create Database
```sql
CREATE DATABASE IF NOT EXISTS career_guidance_db 
CHARACTER SET utf8mb4 
COLLATE utf8mb4_unicode_ci;

USE career_guidance_db;
```

### Step 3: Initialize Schema & Seed Data
Execute database initialization via python script:
```powershell
python scripts/test_database.py
```
or run schema initialization inside Flask context:
```python
from database.db import Database
Database.initialize_schema()
```

---

## 3. Core Database Tables & Indexes

1. **`users`**: User account credentials, email, password hash (`scrypt`), role (`student`/`admin`), and creation timestamps.
2. **`user_profiles`**: Personal details, headline, target career preference, and completion status.
3. **`skills`**: Master taxonomy list of normalized technical skills.
4. **`user_skills`**: Candidate skill inventory mapping proficiency levels (Beginner, Intermediate, Advanced, Expert).
5. **`careers`**: Career directory records, descriptions, and salary benchmarks.
6. **`career_skills`**: Required skills per career with importance weightings (1–5) and target proficiency levels.
7. **`resumes`**: File upload metadata, extracted text, and NLP skill extraction logs.
8. **`recommendations`**: Stored career recommendation outputs, match scores, and SHA-256 profile hashes.
9. **`skill_gaps`**: Quantitative skill gap analysis results and priority scores.
10. **`learning_roadmaps`**: Milestone learning roadmaps and step-by-step progress tracking.
11. **`learning_resources`**: Curated documentation, courses, and tutorial resources.
12. **`notifications`**: User alerts and notification logs.
13. **`activity_logs`**: System audit trails for user actions.
14. **`experiments` & `models`**: Admin ML model management registry.

---

## 4. Offline Fallback Mode
If MySQL connection fails (e.g. `Access denied` or MySQL service stopped), `Database.check_connection()` returns `False`. The system catches connection errors gracefully and loads pre-populated dataset profiles from:
- `dataset/candidate_profiles.csv`
- `dataset/career_profiles.csv`
- `dataset/career_ground_truth.csv`

All application features remain fully functional in offline fallback mode.
