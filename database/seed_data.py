import os
import sys
import csv
import logging

# Ensure root project directory is on sys.path
basedir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, basedir)

from database.db import Database

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

CAREERS_CSV = os.path.join(basedir, 'dataset', 'careers.csv')
CAREER_SKILLS_CSV = os.path.join(basedir, 'dataset', 'career_skills.csv')

CAREER_ALIASES_MAP = {
    'Software Developer': ['Software Engineer', 'Application Developer'],
    'Python Developer': ['Python Software Engineer', 'Python Backend Developer'],
    'Java Developer': ['Java Software Engineer', 'Java Enterprise Developer'],
    'Full Stack Developer': ['Full Stack Engineer', 'Full Stack Web Developer'],
    'Frontend Developer': ['Frontend Engineer', 'UI Developer'],
    'Backend Developer': ['Backend Engineer', 'API Developer'],
    'Web Developer': ['Web Applications Developer', 'Website Developer'],
    'Data Analyst': ['Data Analytics', 'Business Data Analyst'],
    'Data Scientist': ['Data Science Specialist', 'Quantitative Data Scientist'],
    'Machine Learning Engineer': ['ML Engineer', 'Machine Learning Developer'],
    'AI Engineer': ['Artificial Intelligence Engineer', 'AI Developer'],
    'Data Engineer': ['Big Data Engineer', 'Data Pipeline Developer'],
    'Business Intelligence Analyst': ['BI Analyst', 'BI Developer'],
    'Cloud Engineer': ['Cloud Architect', 'Cloud Infrastructure Engineer'],
    'DevOps Engineer': ['DevOps Architect', 'Site Reliability Engineer'],
    'Cybersecurity Analyst': ['Security Analyst', 'Information Security Specialist'],
    'Database Administrator': ['DBA', 'Database Engineer'],
    'QA Engineer': ['Quality Assurance Engineer', 'Test Automation Engineer'],
    'Mobile App Developer': ['Mobile Engineer', 'Android/iOS Developer'],
    'UI/UX Designer': ['User Experience Designer', 'Product Designer']
}

def seed_database():
    """
    Reads dataset CSV files and seeds careers, skills taxonomy,
    weighted career-skill requirements, and career aliases into MySQL.
    Idempotent operation (safe to run multiple times).
    """
    logger.info("Starting Database Seeding Procedure...")

    if not Database.check_connection():
        logger.error("Database connection unavailable. Aborting seeding.")
        return False

    # Initialize schema
    Database.initialize_schema()

    # 1. Seed Careers from careers.csv
    if os.path.exists(CAREERS_CSV):
        with open(CAREERS_CSV, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                c_id = int(row['id']) if row.get('id') else None
                career_name = row['career_name'].strip()
                category = row['category'].strip()
                short_desc = row['short_description'].strip()
                detailed_desc = row['detailed_description'].strip()
                edu_req = row.get('education_requirement', '').strip()
                exp_req = row.get('experience_requirement', '').strip()
                try:
                    min_sal = float(row.get('min_salary', 0.0))
                except (ValueError, TypeError):
                    min_sal = 0.0
                try:
                    max_sal = float(row.get('max_salary', 0.0))
                except (ValueError, TypeError):
                    max_sal = 0.0
                demand = row.get('demand_level', 'High').strip()
                growth = row.get('growth_level', 'Fast').strip()

                # Insert or update career
                query = """
                    INSERT INTO careers (id, career_name, category, short_description, detailed_description,
                                        education_requirement, experience_requirement, min_salary, max_salary,
                                        demand_level, growth_level, is_active)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, 1)
                    ON DUPLICATE KEY UPDATE
                        career_name = VALUES(career_name),
                        category = VALUES(category),
                        short_description = VALUES(short_description),
                        detailed_description = VALUES(detailed_description),
                        education_requirement = VALUES(education_requirement),
                        experience_requirement = VALUES(experience_requirement),
                        min_salary = VALUES(min_salary),
                        max_salary = VALUES(max_salary),
                        demand_level = VALUES(demand_level),
                        growth_level = VALUES(growth_level),
                        is_active = 1
                """
                Database.execute_query(query, (
                    c_id, career_name, category, short_desc, detailed_desc,
                    edu_req, exp_req, min_sal, max_sal, demand, growth
                ), commit=True)

        logger.info("Careers dataset seeded successfully.")

    # 2. Seed Career Aliases
    for career_name, aliases in CAREER_ALIASES_MAP.items():
        car = Database.execute_query("SELECT id FROM careers WHERE career_name = %s", (career_name,), fetchone=True)
        if car:
            career_id = car['id']
            for alias in aliases:
                query = "INSERT IGNORE INTO career_aliases (career_id, alias_name) VALUES (%s, %s)"
                Database.execute_query(query, (career_id, alias), commit=True)

    # 3. Seed Career Skills from career_skills.csv
    if os.path.exists(CAREER_SKILLS_CSV):
        with open(CAREER_SKILLS_CSV, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                c_name = row['career_name'].strip()
                s_name = row['skill_name'].strip()
                importance = int(row.get('importance', 3))
                min_level = row.get('minimum_level', 'Intermediate').strip()
                rec_years = int(row.get('recommended_years', 1))
                skill_type = row.get('skill_type', 'Technical').strip()
                is_required = int(row.get('is_required', 1))

                # Find career_id
                car = Database.execute_query("SELECT id FROM careers WHERE career_name = %s", (c_name,), fetchone=True)
                if not car:
                    continue
                career_id = car['id']

                # Find or insert skill_id
                sk = Database.execute_query("SELECT id FROM skills WHERE LOWER(name) = %s", (s_name.lower(),), fetchone=True)
                if sk:
                    skill_id = sk['id']
                else:
                    skill_id = Database.execute_query(
                        "INSERT INTO skills (name, category) VALUES (%s, %s)",
                        (s_name, 'Technical'),
                        commit=True
                    )

                if career_id and skill_id:
                    query = """
                        INSERT INTO career_skills (career_id, skill_id, importance, minimum_level, recommended_years, skill_type, is_required)
                        VALUES (%s, %s, %s, %s, %s, %s, %s)
                        ON DUPLICATE KEY UPDATE
                            importance = VALUES(importance),
                            minimum_level = VALUES(minimum_level),
                            recommended_years = VALUES(recommended_years),
                            skill_type = VALUES(skill_type),
                            is_required = VALUES(is_required)
                    """
                    Database.execute_query(query, (career_id, skill_id, importance, min_level, rec_years, skill_type, is_required), commit=True)

        logger.info("Career skills requirements dataset seeded successfully.")

    # 4. Ensure Demo Candidate User (User ID 1) exists without overwriting real user data
    from werkzeug.security import generate_password_hash
    demo_password_hash = generate_password_hash("Student@123", method='scrypt')
    existing_user = Database.get_user_by_email("student@example.com")
    if not existing_user:
        user_id = Database.create_user(
            username="student",
            email="student@example.com",
            password_hash=demo_password_hash,
            role="student",
            full_name="Demo Student",
            phone="9876543210"
        )
        sample_skills = ['Python', 'SQL', 'Pandas', 'Machine Learning', 'Git']
        for skill_name in sample_skills:
            sk = Database.execute_query("SELECT id FROM skills WHERE LOWER(name) = %s", (skill_name.lower(),), fetchone=True)
            if sk and user_id:
                Database.execute_query(
                    "INSERT IGNORE INTO user_skills (user_id, skill_id, skill_level, years_experience) VALUES (%s, %s, 'Intermediate', 2)",
                    (user_id, sk['id']),
                    commit=True
                )
    else:
        # Update demo student password hash to ensure Student@123 is valid
        Database.execute_query(
            "UPDATE users SET password_hash = %s WHERE email = 'student@example.com'",
            (demo_password_hash,),
            commit=True
        )

    logger.info("Database Seeding Procedure Completed Successfully!")
    return True

if __name__ == '__main__':
    seed_database()
