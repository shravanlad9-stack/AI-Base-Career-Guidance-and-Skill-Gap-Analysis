import logging
from database.db import Database

logger = logging.getLogger(__name__)
_NOT_LOADED = object()

# Reusable Data Access API Functions

def get_user_profile(user_id):
    """Retrieves main profile details for the given user_id."""
    return Database.get_user_profile(user_id)

def get_user_education(user_id):
    """Retrieves all education records for a specific user ordered by start_year desc."""
    query = "SELECT * FROM education WHERE user_id = %s ORDER BY start_year DESC"
    res = Database.execute_query(query, (user_id,), fetchall=True)
    return res if isinstance(res, list) else []

def get_user_skills(user_id):
    """Retrieves all user skills with skill names and categories.

    Returns an empty list when the database is unavailable so that the
    profile completion calculation is not inflated by fake placeholder data.
    """
    if Database.check_connection():
        query = """
            SELECT us.id as user_skill_id, us.user_id, us.skill_id, us.skill_level,
                   us.years_experience, us.source, us.created_at,
                   s.name as skill_name, s.category
            FROM user_skills us
            JOIN skills s ON us.skill_id = s.id
            WHERE us.user_id = %s
            ORDER BY s.category, s.name
        """
        res = Database.execute_query(query, (user_id,), fetchall=True)
        return res if isinstance(res, list) else []
    else:
        # Return empty list when DB is offline.
        return []



def get_user_experience(user_id):
    """Retrieves all work experience records for a specific user."""
    query = "SELECT * FROM experience WHERE user_id = %s ORDER BY currently_working DESC, start_date DESC"
    res = Database.execute_query(query, (user_id,), fetchall=True)
    return res if isinstance(res, list) else []

def get_user_projects(user_id):
    """Retrieves all project records for a specific user."""
    query = "SELECT * FROM projects WHERE user_id = %s ORDER BY created_at DESC"
    res = Database.execute_query(query, (user_id,), fetchall=True)
    return res if isinstance(res, list) else []

def get_user_certifications(user_id):
    """Retrieves all certification records for a specific user."""
    query = "SELECT * FROM certifications WHERE user_id = %s ORDER BY issue_date DESC"
    res = Database.execute_query(query, (user_id,), fetchall=True)
    return res if isinstance(res, list) else []

def get_user_interests(user_id):
    """Retrieves all career interests for a specific user."""
    query = "SELECT * FROM career_interests WHERE user_id = %s ORDER BY interest_level DESC, career_name ASC"
    res = Database.execute_query(query, (user_id,), fetchall=True)
    return res if isinstance(res, list) else []

def get_user_resumes(user_id):
    """Retrieves all uploaded resumes for a user ordered by date descending."""
    if Database.check_connection():
        res = Database.get_user_resumes(user_id)
        return res if isinstance(res, list) else []
    return []

def get_latest_user_resume(user_id):
    """Retrieves the latest uploaded resume record for a user."""
    if Database.check_connection():
        res = Database.get_latest_user_resume(user_id)
        return res if isinstance(res, dict) else None
    return None

def get_all_available_skills():
    """Retrieves complete skills taxonomy dictionary from database."""
    query = "SELECT * FROM skills ORDER BY category, name"
    res = Database.execute_query(query, fetchall=True)
    return res if isinstance(res, list) else []


# Weighted Profile Completion Calculation Algorithm

def calculate_profile_completion(
    user_id, *, profile=_NOT_LOADED, education=_NOT_LOADED, skills=_NOT_LOADED,
    experience=_NOT_LOADED, projects=_NOT_LOADED, certifications=_NOT_LOADED,
    interests=_NOT_LOADED
):
    """
    Calculates weighted profile completion percentage mathematically based on DB data.

    Weights:
    - Personal Information (Full Name, Phone, Location, Bio) = 15%
    - Education Records = 15%
    - User Skills = 25%
    - Experience Records = 15%
    - Projects = 10%
    - Certifications = 5%
    - Career Interests = 10%
    - Career Goal = 5%
    Total = 100%
    """
    total_score = 0.0

    if profile is _NOT_LOADED:
        profile = get_user_profile(user_id)
    if profile and isinstance(profile, dict):
        # 1. Personal Information (15%)
        personal_fields = [profile.get('full_name'), profile.get('phone'), profile.get('location'), profile.get('bio')]
        filled_personal = sum(1 for f in personal_fields if f and str(f).strip())
        personal_score = (filled_personal / len(personal_fields)) * 15.0
        total_score += personal_score

        # 8. Career Goal (5%)
        if profile.get('career_goal') and str(profile.get('career_goal')).strip():
            total_score += 5.0

    # 2. Education (15%)
    if education is _NOT_LOADED:
        education = get_user_education(user_id)
    if isinstance(education, list) and len(education) > 0:
        total_score += 15.0

    # 3. Skills (25%)
    if skills is _NOT_LOADED:
        skills = get_user_skills(user_id)
    if isinstance(skills, list):
        if len(skills) >= 5:
            total_score += 25.0
        elif len(skills) > 0:
            total_score += (len(skills) / 5.0) * 25.0

    # 4. Experience (15%)
    if experience is _NOT_LOADED:
        experience = get_user_experience(user_id)
    if isinstance(experience, list) and len(experience) > 0:
        total_score += 15.0

    # 5. Projects (10%)
    if projects is _NOT_LOADED:
        projects = get_user_projects(user_id)
    if isinstance(projects, list) and len(projects) > 0:
        total_score += 10.0

    # 6. Certifications (5%)
    if certifications is _NOT_LOADED:
        certifications = get_user_certifications(user_id)
    if isinstance(certifications, list) and len(certifications) > 0:
        total_score += 5.0

    # 7. Career Interests (10%)
    if interests is _NOT_LOADED:
        interests = get_user_interests(user_id)
    if isinstance(interests, list) and len(interests) > 0:
        total_score += 10.0

    return min(100, int(round(total_score)))


def get_profile_completion_details(
    user_id, *, profile=_NOT_LOADED, education=_NOT_LOADED, skills=_NOT_LOADED,
    experience=_NOT_LOADED, projects=_NOT_LOADED, certifications=_NOT_LOADED,
    interests=_NOT_LOADED
):
    """
    Returns structured breakdown of profile completion:
    percentage, completed fields, and remaining fields based on real DB data.
    """
    total_score = 0.0
    completed_fields = []
    remaining_fields = []

    if profile is _NOT_LOADED:
        profile = get_user_profile(user_id)
    if profile and isinstance(profile, dict):
        personal_fields = [profile.get('full_name'), profile.get('phone'), profile.get('location'), profile.get('bio')]
        filled_personal = sum(1 for f in personal_fields if f and str(f).strip())
        personal_score = (filled_personal / len(personal_fields)) * 15.0
        total_score += personal_score
        if filled_personal >= 3:
            completed_fields.append("Personal Information")
        else:
            remaining_fields.append("Personal Information (phone, bio, location)")

        if profile.get('career_goal') and str(profile.get('career_goal')).strip():
            total_score += 5.0
            completed_fields.append("Target Career Goal")
        else:
            remaining_fields.append("Target Career Goal")
    else:
        remaining_fields.append("Personal Information")
        remaining_fields.append("Target Career Goal")

    if education is _NOT_LOADED:
        education = get_user_education(user_id)
    if isinstance(education, list) and len(education) > 0:
        total_score += 15.0
        completed_fields.append(f"Education Record ({len(education)})")
    else:
        remaining_fields.append("Education Background")

    if skills is _NOT_LOADED:
        skills = get_user_skills(user_id)
    if isinstance(skills, list) and len(skills) >= 5:
        total_score += 25.0
        completed_fields.append(f"Technical & Soft Skills ({len(skills)})")
    elif isinstance(skills, list) and len(skills) > 0:
        total_score += (len(skills) / 5.0) * 25.0
        completed_fields.append(f"Skills Added ({len(skills)}/5 recommended)")
        remaining_fields.append(f"Add {5 - len(skills)} more skills for full verification")
    else:
        remaining_fields.append("Technical & Soft Skills")

    if experience is _NOT_LOADED:
        experience = get_user_experience(user_id)
    if isinstance(experience, list) and len(experience) > 0:
        total_score += 15.0
        completed_fields.append(f"Work Experience ({len(experience)})")
    else:
        remaining_fields.append("Work Experience")

    if projects is _NOT_LOADED:
        projects = get_user_projects(user_id)
    if isinstance(projects, list) and len(projects) > 0:
        total_score += 10.0
        completed_fields.append(f"Projects Portfolio ({len(projects)})")
    else:
        remaining_fields.append("Projects Portfolio")

    if certifications is _NOT_LOADED:
        certifications = get_user_certifications(user_id)
    if isinstance(certifications, list) and len(certifications) > 0:
        total_score += 5.0
        completed_fields.append(f"Certifications ({len(certifications)})")
    else:
        remaining_fields.append("Certifications & Credentials")

    if interests is _NOT_LOADED:
        interests = get_user_interests(user_id)
    if isinstance(interests, list) and len(interests) > 0:
        total_score += 10.0
        completed_fields.append(f"Career Interests ({len(interests)})")
    else:
        remaining_fields.append("Career Field Interests")

    pct = min(100, int(round(total_score)))
    return {
        'percentage': pct,
        'completed_fields': completed_fields,
        'remaining_fields': remaining_fields,
        'completed_count': len(completed_fields),
        'remaining_count': len(remaining_fields)
    }

