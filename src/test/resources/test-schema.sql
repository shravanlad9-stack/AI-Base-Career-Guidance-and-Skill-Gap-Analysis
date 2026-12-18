-- H2 MODE=MySQL compatible schema for isolated integration testing (mirrors database/schema.sql)

CREATE TABLE IF NOT EXISTS users (
  id INT AUTO_INCREMENT PRIMARY KEY,
  username VARCHAR(50) NOT NULL UNIQUE,
  email VARCHAR(100) NOT NULL UNIQUE,
  password_hash VARCHAR(255) NOT NULL,
  role VARCHAR(20) NOT NULL DEFAULT 'student',
  is_active TINYINT NOT NULL DEFAULT 1,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS profiles (
  id INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT NOT NULL UNIQUE,
  full_name VARCHAR(100) NOT NULL,
  phone VARCHAR(20) DEFAULT NULL,
  date_of_birth DATE DEFAULT NULL,
  gender VARCHAR(20) DEFAULT NULL,
  location VARCHAR(100) DEFAULT NULL,
  preferred_location VARCHAR(100) DEFAULT NULL,
  career_goal VARCHAR(255) DEFAULT NULL,
  degree VARCHAR(100) DEFAULT NULL,
  experience_years INT DEFAULT 0,
  bio CLOB DEFAULT NULL,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_profiles_user FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS education (
  id INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT NOT NULL,
  institution VARCHAR(255) NOT NULL,
  degree VARCHAR(100) NOT NULL,
  field_of_study VARCHAR(100) DEFAULT NULL,
  start_year INT DEFAULT NULL,
  end_year INT DEFAULT NULL,
  grade VARCHAR(20) DEFAULT NULL,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_edu_user FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS experience (
  id INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT NOT NULL,
  company_name VARCHAR(255) NOT NULL,
  job_title VARCHAR(100) NOT NULL,
  employment_type VARCHAR(50) DEFAULT 'Full-time',
  location VARCHAR(100) DEFAULT NULL,
  start_date DATE DEFAULT NULL,
  end_date DATE DEFAULT NULL,
  currently_working TINYINT DEFAULT 0,
  description CLOB DEFAULT NULL,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_exp_user FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS projects (
  id INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT NOT NULL,
  project_name VARCHAR(255) NOT NULL,
  description CLOB DEFAULT NULL,
  technologies VARCHAR(255) DEFAULT NULL,
  project_url VARCHAR(255) DEFAULT NULL,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_proj_user FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS certifications (
  id INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT NOT NULL,
  certificate_name VARCHAR(255) NOT NULL,
  issuing_organization VARCHAR(255) DEFAULT NULL,
  issue_date DATE DEFAULT NULL,
  credential_id VARCHAR(100) DEFAULT NULL,
  credential_url VARCHAR(255) DEFAULT NULL,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_cert_user FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS career_interests (
  id INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT NOT NULL,
  career_name VARCHAR(100) NOT NULL,
  interest_level VARCHAR(20) DEFAULT 'High',
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_ci_user FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE,
  UNIQUE (user_id, career_name)
);

CREATE TABLE IF NOT EXISTS resumes (
  id INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT NOT NULL,
  original_filename VARCHAR(255) NOT NULL,
  stored_filename VARCHAR(255) NOT NULL,
  file_type VARCHAR(10) NOT NULL,
  file_size INT NOT NULL DEFAULT 0,
  extracted_text CLOB DEFAULT NULL,
  processing_status VARCHAR(20) NOT NULL DEFAULT 'uploaded',
  uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_resumes_user FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS skills (
  id INT AUTO_INCREMENT PRIMARY KEY,
  name VARCHAR(100) NOT NULL UNIQUE,
  category VARCHAR(50) NOT NULL DEFAULT 'Technical',
  description CLOB DEFAULT NULL,
  is_active TINYINT NOT NULL DEFAULT 1,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS skill_aliases (
  id INT AUTO_INCREMENT PRIMARY KEY,
  skill_id INT NOT NULL,
  alias_name VARCHAR(100) NOT NULL,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_sa_skill FOREIGN KEY (skill_id) REFERENCES skills (id) ON DELETE CASCADE,
  UNIQUE (skill_id, alias_name)
);

CREATE TABLE IF NOT EXISTS user_skills (
  id INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT NOT NULL,
  skill_id INT NOT NULL,
  skill_level VARCHAR(20) NOT NULL DEFAULT 'Intermediate',
  years_experience INT DEFAULT 1,
  source VARCHAR(20) NOT NULL DEFAULT 'Profile',
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_us_user FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE,
  CONSTRAINT fk_us_skill FOREIGN KEY (skill_id) REFERENCES skills (id) ON DELETE CASCADE,
  UNIQUE (user_id, skill_id)
);

CREATE TABLE IF NOT EXISTS careers (
  id INT AUTO_INCREMENT PRIMARY KEY,
  career_name VARCHAR(100) NOT NULL UNIQUE,
  category VARCHAR(50) NOT NULL,
  short_description VARCHAR(255) NOT NULL,
  detailed_description CLOB NOT NULL,
  education_requirement VARCHAR(255) DEFAULT NULL,
  experience_requirement VARCHAR(255) DEFAULT NULL,
  min_salary DECIMAL(12, 2) DEFAULT 0.00,
  max_salary DECIMAL(12, 2) DEFAULT 0.00,
  demand_level VARCHAR(20) DEFAULT 'High',
  growth_level VARCHAR(20) DEFAULT 'Fast',
  is_active TINYINT DEFAULT 1,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS career_aliases (
  id INT AUTO_INCREMENT PRIMARY KEY,
  career_id INT NOT NULL,
  alias_name VARCHAR(100) NOT NULL,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_ca_career FOREIGN KEY (career_id) REFERENCES careers (id) ON DELETE CASCADE,
  UNIQUE (career_id, alias_name)
);

CREATE TABLE IF NOT EXISTS career_skills (
  id INT AUTO_INCREMENT PRIMARY KEY,
  career_id INT NOT NULL,
  skill_id INT NOT NULL,
  importance INT NOT NULL DEFAULT 3,
  minimum_level VARCHAR(20) NOT NULL DEFAULT 'Intermediate',
  recommended_years INT DEFAULT 1,
  skill_type VARCHAR(30) NOT NULL DEFAULT 'Technical',
  is_required TINYINT NOT NULL DEFAULT 1,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_cs_career FOREIGN KEY (career_id) REFERENCES careers (id) ON DELETE CASCADE,
  CONSTRAINT fk_cs_skill FOREIGN KEY (skill_id) REFERENCES skills (id) ON DELETE CASCADE,
  UNIQUE (career_id, skill_id)
);

CREATE TABLE IF NOT EXISTS recommendations (
  id INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT NOT NULL,
  career_id INT NOT NULL,
  match_score DECIMAL(5, 2) NOT NULL DEFAULT 0.00,
  weighted_skill_score DECIMAL(5, 2) NOT NULL DEFAULT 0.00,
  sbert_similarity DECIMAL(5, 2) NOT NULL DEFAULT 0.00,
  tfidf_similarity DECIMAL(5, 2) NOT NULL DEFAULT 0.00,
  matched_skills_count INT NOT NULL DEFAULT 0,
  missing_skills_count INT NOT NULL DEFAULT 0,
  recommendation_rank INT NOT NULL DEFAULT 1,
  input_profile_hash VARCHAR(64) DEFAULT NULL,
  model_version VARCHAR(50) DEFAULT NULL,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_rec_user FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE,
  CONSTRAINT fk_rec_career FOREIGN KEY (career_id) REFERENCES careers (id) ON DELETE CASCADE,
  UNIQUE (user_id, career_id)
);

CREATE TABLE IF NOT EXISTS skill_gap_analysis (
  id INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT NOT NULL,
  career_id INT NOT NULL,
  skill_coverage DECIMAL(5, 2) NOT NULL DEFAULT 0.00,
  gap_percentage DECIMAL(5, 2) NOT NULL DEFAULT 100.00,
  matched_count INT NOT NULL DEFAULT 0,
  partial_count INT NOT NULL DEFAULT 0,
  missing_count INT NOT NULL DEFAULT 0,
  total_required_skills INT NOT NULL DEFAULT 0,
  analyzed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_sga_user FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE,
  CONSTRAINT fk_sga_career FOREIGN KEY (career_id) REFERENCES careers (id) ON DELETE CASCADE,
  UNIQUE (user_id, career_id)
);

CREATE TABLE IF NOT EXISTS skill_gaps (
  id INT AUTO_INCREMENT PRIMARY KEY,
  analysis_id INT NOT NULL,
  user_id INT NOT NULL,
  career_id INT NOT NULL,
  skill_id INT NOT NULL,
  status VARCHAR(20) NOT NULL,
  user_level VARCHAR(20) DEFAULT 'None',
  required_level VARCHAR(20) DEFAULT 'Intermediate',
  importance INT NOT NULL DEFAULT 3,
  proficiency_gap DECIMAL(5, 2) NOT NULL DEFAULT 1.00,
  priority_score DECIMAL(5, 2) NOT NULL DEFAULT 0.00,
  severity VARCHAR(20) NOT NULL DEFAULT 'MEDIUM',
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_sg_analysis FOREIGN KEY (analysis_id) REFERENCES skill_gap_analysis (id) ON DELETE CASCADE,
  CONSTRAINT fk_sg_user FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE,
  CONSTRAINT fk_sg_career FOREIGN KEY (career_id) REFERENCES careers (id) ON DELETE CASCADE,
  CONSTRAINT fk_sg_skill FOREIGN KEY (skill_id) REFERENCES skills (id) ON DELETE CASCADE,
  UNIQUE (analysis_id, skill_id)
);

CREATE TABLE IF NOT EXISTS roadmaps (
  id INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT NOT NULL,
  career_id INT NOT NULL,
  title VARCHAR(255) NOT NULL,
  total_skills INT NOT NULL DEFAULT 0,
  completed_skills INT NOT NULL DEFAULT 0,
  completion_percentage DECIMAL(5, 2) NOT NULL DEFAULT 0.00,
  estimated_duration_weeks INT NOT NULL DEFAULT 4,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_rm_user FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE,
  CONSTRAINT fk_rm_career FOREIGN KEY (career_id) REFERENCES careers (id) ON DELETE CASCADE,
  UNIQUE (user_id, career_id)
);

CREATE TABLE IF NOT EXISTS roadmap_nodes (
  id INT AUTO_INCREMENT PRIMARY KEY,
  roadmap_id INT NOT NULL,
  skill_id INT NOT NULL,
  step_number INT NOT NULL DEFAULT 1,
  phase_name VARCHAR(100) NOT NULL DEFAULT 'Foundation',
  target_level VARCHAR(20) NOT NULL DEFAULT 'Intermediate',
  estimated_hours INT NOT NULL DEFAULT 10,
  status VARCHAR(20) NOT NULL DEFAULT 'Not Started',
  prerequisite_skill_ids VARCHAR(255) DEFAULT NULL,
  updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_rmn_roadmap FOREIGN KEY (roadmap_id) REFERENCES roadmaps (id) ON DELETE CASCADE,
  CONSTRAINT fk_rmn_skill FOREIGN KEY (skill_id) REFERENCES skills (id) ON DELETE CASCADE,
  UNIQUE (roadmap_id, step_number)
);

CREATE TABLE IF NOT EXISTS learning_resources (
  id INT AUTO_INCREMENT PRIMARY KEY,
  skill_id INT NOT NULL,
  title VARCHAR(255) NOT NULL,
  resource_type VARCHAR(30) NOT NULL DEFAULT 'Course',
  url VARCHAR(500) NOT NULL,
  platform VARCHAR(100) DEFAULT 'Online',
  difficulty VARCHAR(20) NOT NULL DEFAULT 'Intermediate',
  estimated_hours INT DEFAULT 5,
  CONSTRAINT fk_lr_skill FOREIGN KEY (skill_id) REFERENCES skills (id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS activity_logs (
  id INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT NOT NULL,
  activity_type VARCHAR(50) NOT NULL,
  title VARCHAR(255) NOT NULL,
  description CLOB DEFAULT NULL,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_act_user FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS notifications (
  id INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT NOT NULL,
  title VARCHAR(255) NOT NULL,
  message CLOB NOT NULL,
  notification_type VARCHAR(20) NOT NULL DEFAULT 'INFO',
  is_read TINYINT NOT NULL DEFAULT 0,
  read_at TIMESTAMP DEFAULT NULL,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_notif_user FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS model_registry (
  id INT AUTO_INCREMENT PRIMARY KEY,
  model_name VARCHAR(50) NOT NULL,
  model_version VARCHAR(50) NOT NULL,
  experiment_id VARCHAR(50) DEFAULT NULL,
  dataset_version VARCHAR(20) DEFAULT '1.0',
  status VARCHAR(20) NOT NULL DEFAULT 'Candidate',
  f1_score DECIMAL(5, 4) DEFAULT 0.0000,
  ndcg_at_5 DECIMAL(5, 4) DEFAULT 0.0000,
  validation_status VARCHAR(20) NOT NULL DEFAULT 'VALIDATED',
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  promoted_at TIMESTAMP DEFAULT NULL
);

CREATE TABLE IF NOT EXISTS model_audit_logs (
  id INT AUTO_INCREMENT PRIMARY KEY,
  model_id INT NOT NULL,
  admin_id INT NOT NULL,
  action VARCHAR(30) NOT NULL,
  experiment_id VARCHAR(50) DEFAULT NULL,
  notes CLOB DEFAULT NULL,
  timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_mal_model FOREIGN KEY (model_id) REFERENCES model_registry (id) ON DELETE CASCADE,
  CONSTRAINT fk_mal_admin FOREIGN KEY (admin_id) REFERENCES users (id) ON DELETE CASCADE
);
