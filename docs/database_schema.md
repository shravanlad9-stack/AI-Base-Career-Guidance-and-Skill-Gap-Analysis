# Entity-Relationship (ER) Database Schema Documentation

---

## 1. Entity-Relationship Diagram (Mermaid)

```mermaid
erDiagram
    users ||--o{ user_profiles : "has"
    users ||--o{ user_skills : "owns"
    users ||--o{ resumes : "uploads"
    users ||--o{ recommendations : "receives"
    users ||--o{ notifications : "receives"

    skills ||--o{ user_skills : "categorizes"
    skills ||--o{ career_skills : "maps"

    careers ||--o{ career_skills : "requires"
    careers ||--o{ recommendations : "targets"
    careers ||--o{ skill_gaps : "analyzes"
    careers ||--o{ learning_roadmaps : "guides"

    skill_gaps ||--o{ learning_roadmaps : "generates"
    learning_roadmaps ||--o{ roadmap_items : "contains"
    skills ||--o{ learning_resources : "resources_for"

    users {
        int user_id PK
        string email UK
        string password_hash
        string full_name
        string role
        datetime created_at
    }

    careers {
        int career_id PK
        string career_name
        string category
        text description
        double avg_salary
        boolean active
    }

    skills {
        int skill_id PK
        string skill_name UK
        string category
        string skill_type
    }

    user_skills {
        int user_skill_id PK
        int user_id FK
        int skill_id FK
        string proficiency_level
        int years_experience
    }

    career_skills {
        int career_skill_id PK
        int career_id FK
        int skill_id FK
        int importance_weight
        string required_proficiency
    }

    recommendations {
        int recommendation_id PK
        int user_id FK
        int career_id FK
        double match_score
        double skill_coverage
        string profile_hash
        datetime created_at
    }

    skill_gaps {
        int gap_id PK
        int user_id FK
        int career_id FK
        double skill_coverage
        double gap_percentage
        string readiness_label
    }

    learning_roadmaps {
        int roadmap_id PK
        int user_id FK
        int career_id FK
        int total_skills
        double completion_percentage
    }
```

---

## 2. Table Specifications

### 2.1 `users` Table
Stores user account authentication credentials. Password hashes use Python `hashlib.scrypt` with random 16-byte salt.

| Column Name | Data Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `user_id` | INT | PRIMARY KEY, AUTO_INCREMENT | Unique user identifier |
| `email` | VARCHAR(255) | UNIQUE, NOT NULL | Account login email |
| `password_hash` | VARCHAR(255) | NOT NULL | `scrypt` salted password hash |
| `full_name` | VARCHAR(100) | NOT NULL | User's full name |
| `role` | VARCHAR(20) | DEFAULT 'student' | Access role (`student`/`admin`) |
| `created_at` | TIMESTAMP | DEFAULT CURRENT_TIMESTAMP | Account registration timestamp |

---

### 2.2 `careers` Table
Stores target career titles, categories, and descriptions.

| Column Name | Data Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `career_id` | INT | PRIMARY KEY, AUTO_INCREMENT | Unique career identifier |
| `career_name` | VARCHAR(100) | UNIQUE, NOT NULL | Job role title |
| `category` | VARCHAR(50) | NOT NULL | Industry category |
| `description` | TEXT | NULL | Role description |
| `avg_salary` | DECIMAL(12,2) | NULL | Benchmark annual compensation |
