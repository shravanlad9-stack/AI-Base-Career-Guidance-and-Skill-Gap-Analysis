from flask import Blueprint, render_template, request, flash, redirect, url_for, session, jsonify
from utils.auth import login_required
from database.db import Database
from services.activity_service import log_activity
from utils.profile import (
    get_user_profile, get_user_education, get_user_skills,
    get_user_experience, get_user_projects, get_user_certifications,
    get_user_interests, get_all_available_skills, calculate_profile_completion,
    get_user_resumes, get_latest_user_resume
)

profile_bp = Blueprint('profile', __name__)

@profile_bp.route('/profile', methods=['GET'])
@login_required
def profile():
    """
    Renders the complete candidate profile dashboard.
    """
    user_id = session.get('user_id')

    user_info = get_user_profile(user_id)
    if not user_info:
        user_info = {
            'user_id': user_id,
            'full_name': session.get('user_name', ''),
            'email': session.get('user_email', ''),
            'phone': session.get('user_phone', ''),
            'gender': '',
            'date_of_birth': '',
            'location': session.get('user_location', ''),
            'preferred_location': session.get('user_preferred_location', ''),
            'career_goal': session.get('user_career_goal', ''),
            'degree': '',
            'experience_years': 0,
            'bio': session.get('user_bio', '')
        }

    education_list = get_user_education(user_id)
    skills_list = get_user_skills(user_id)
    experience_list = get_user_experience(user_id)
    projects_list = get_user_projects(user_id)
    certifications_list = get_user_certifications(user_id)
    interests_list = get_user_interests(user_id)
    all_skills = get_all_available_skills()
    user_resumes = get_user_resumes(user_id)
    latest_resume = get_latest_user_resume(user_id)

    completion_percentage = calculate_profile_completion(
        user_id,
        profile=user_info,
        education=education_list,
        skills=skills_list,
        experience=experience_list,
        projects=projects_list,
        certifications=certifications_list,
        interests=interests_list
    )

    return render_template(
        'profile.html',
        profile=user_info,
        education=education_list,
        skills=skills_list,
        experience=experience_list,
        projects=projects_list,
        certifications=certifications_list,
        interests=interests_list,
        all_skills=all_skills,
        resumes=user_resumes,
        latest_resume=latest_resume,
        completion_percentage=completion_percentage
    )


@profile_bp.route('/profile/api', methods=['GET'])
@login_required
def profile_api():
    """Returns the authenticated candidate profile in JSON format."""
    user_id = session.get('user_id')
    user_info = get_user_profile(user_id)
    completion_percentage = calculate_profile_completion(user_id)
    latest_resume = get_latest_user_resume(user_id)
    return jsonify({
        'success': True,
        'profile': user_info,
        'completion_percentage': completion_percentage,
        'education_count': len(get_user_education(user_id)),
        'skills_count': len(get_user_skills(user_id)),
        'experience_count': len(get_user_experience(user_id)),
        'projects_count': len(get_user_projects(user_id)),
        'certifications_count': len(get_user_certifications(user_id)),
        'interests_count': len(get_user_interests(user_id)),
        'has_resume': latest_resume is not None,
        'latest_resume': {
            'id': latest_resume['id'],
            'filename': latest_resume['original_filename'],
            'status': latest_resume['processing_status'],
            'file_type': latest_resume['file_type']
        } if latest_resume else None
    })


@profile_bp.route('/profile/update', methods=['POST'])
@login_required
def update_profile():
    """Updates personal information and career goal.

    Uses INSERT ... ON DUPLICATE KEY UPDATE (upsert) so the operation
    succeeds whether or not a profile row already exists for this user.
    The database is always the authoritative source of truth — the session
    is only updated as a convenience cache for the display name.
    """
    user_id = session.get('user_id')

    full_name = request.form.get('full_name', '').strip()
    phone = request.form.get('phone', '').strip()
    gender = request.form.get('gender', '').strip() or None
    date_of_birth = request.form.get('date_of_birth', '').strip() or None
    location = request.form.get('location', '').strip()
    preferred_location = request.form.get('preferred_location', '').strip()
    career_goal = request.form.get('career_goal', '').strip()
    bio = request.form.get('bio', '').strip()
    degree = request.form.get('degree', '').strip() or None
    
    experience_years = request.form.get('experience_years', '0').strip()
    try:
        experience_years = int(experience_years) if experience_years else 0
    except ValueError:
        experience_years = 0

    if not full_name:
        flash('Full Name is required.', 'danger')
        return redirect(url_for('profile.profile'))

    db_success = True

    if Database.check_connection():
        # Upsert profile row — works for both new and existing profiles.
        upsert_query = """
            INSERT INTO profiles (user_id, full_name, phone, date_of_birth, gender, location, preferred_location, career_goal, degree, experience_years, bio)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            ON DUPLICATE KEY UPDATE
                full_name = VALUES(full_name),
                phone = VALUES(phone),
                date_of_birth = VALUES(date_of_birth),
                gender = VALUES(gender),
                location = VALUES(location),
                preferred_location = VALUES(preferred_location),
                career_goal = VALUES(career_goal),
                degree = VALUES(degree),
                experience_years = VALUES(experience_years),
                bio = VALUES(bio)
        """
        result = Database.execute_query(
            upsert_query,
            (user_id, full_name, phone, date_of_birth, gender, location, preferred_location, career_goal, degree, experience_years, bio),
            commit=True
        )
        if result is None:
            db_success = False

        # Also keep the username in sync with the first word of the full name.
        if db_success:
            Database.execute_query(
                "UPDATE users SET username = %s WHERE id = %s",
                (full_name.split()[0].lower(), user_id),
                commit=True
            )
            log_activity(user_id, 'PROFILE_UPDATED', 'Personal Information Updated', 'Updated contact and profile details.')

    if not db_success:
        flash('Unable to save profile. Please try again.', 'danger')
        return redirect(url_for('profile.profile'))

    # Update session display name cache (cosmetic only — DB is source of truth).
    session['user_name'] = full_name

    flash('Profile updated successfully.', 'success')
    return redirect(url_for('profile.profile'))


@profile_bp.route('/profile/education/add', methods=['POST'])
@login_required
def add_education():
    """Adds a new education entry for the logged in user."""
    user_id = session.get('user_id')

    degree = request.form.get('degree', '').strip()
    institution = request.form.get('institution', '').strip()
    field_of_study = request.form.get('field_of_study', '').strip()
    start_year = request.form.get('start_year')
    end_year = request.form.get('end_year')
    grade = request.form.get('grade', '').strip()

    if not degree or not institution:
        flash('Degree and Institution are required.', 'danger')
        return redirect(url_for('profile.profile'))

    try:
        start_year = int(start_year) if start_year else None
        end_year = int(end_year) if end_year else None
    except ValueError:
        flash('Years must be valid numbers.', 'danger')
        return redirect(url_for('profile.profile'))

    if start_year and end_year and end_year < start_year:
        flash('End year cannot be before start year.', 'danger')
        return redirect(url_for('profile.profile'))

    if Database.check_connection():
        query = """
            INSERT INTO education (user_id, degree, institution, field_of_study, start_year, end_year, grade)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
        """
        result = Database.execute_query(query, (user_id, degree, institution, field_of_study, start_year, end_year, grade), commit=True)
        if result is None:
            flash('Unable to save education record. Please try again.', 'danger')
            return redirect(url_for('profile.profile'))
        log_activity(user_id, 'PROFILE_UPDATED', f'Education Added: {degree}', f'Institution: {institution}')

    flash('Education added successfully.', 'success')
    return redirect(url_for('profile.profile'))


@profile_bp.route('/profile/education/delete/<int:edu_id>', methods=['POST'])
@login_required
def delete_education(edu_id):
    """Deletes an education record owned by the logged in user."""
    user_id = session.get('user_id')
    if Database.check_connection():
        query = "DELETE FROM education WHERE id = %s AND user_id = %s"
        Database.execute_query(query, (edu_id, user_id), commit=True)
        log_activity(user_id, 'PROFILE_UPDATED', 'Education Record Removed', 'Deleted education entry.')

    flash('Education removed successfully.', 'info')
    return redirect(url_for('profile.profile'))


@profile_bp.route('/profile/skills/add', methods=['POST'])
@profile_bp.route('/profile/skill/add', methods=['POST'])
@login_required
def add_skill():
    """Adds a skill to the user skill inventory, preventing duplicates."""
    user_id = session.get('user_id')

    skill_id = request.form.get('skill_id')
    custom_skill_name = (request.form.get('custom_skill_name') or request.form.get('skill_name') or '').strip()
    skill_level = request.form.get('skill_level', 'Intermediate')
    years_experience = request.form.get('years_experience', 1)

    try:
        years_experience = int(years_experience) if years_experience else 1
    except ValueError:
        years_experience = 1

    if not skill_id and not custom_skill_name:
        flash('Please select or enter a valid skill.', 'danger')
        return redirect(url_for('profile.profile'))

    target_skill_name = custom_skill_name
    if Database.check_connection():
        target_skill_id = None
        if skill_id:
            target_skill_id = int(skill_id)
            sk_obj = Database.execute_query("SELECT name FROM skills WHERE id = %s", (target_skill_id,), fetchone=True)
            if sk_obj:
                target_skill_name = sk_obj.get('name', 'Skill')
        elif custom_skill_name:
            from ml.skill_normalizer import SkillNormalizer
            canonical_custom = SkillNormalizer.normalize_skill(custom_skill_name)
            existing = Database.get_skill_by_name_or_alias(canonical_custom)
            if existing:
                target_skill_id = existing['id']
                target_skill_name = existing['name']
            else:
                norm_item = SkillNormalizer.normalize_skill_item(custom_skill_name)
                target_skill_id = Database.execute_query(
                    "INSERT INTO skills (name, category) VALUES (%s, %s)",
                    (canonical_custom, norm_item.get('category', 'Technical')),
                    commit=True
                )
                target_skill_name = canonical_custom

        duplicate = Database.execute_query("SELECT id FROM user_skills WHERE user_id = %s AND skill_id = %s", (user_id, target_skill_id), fetchone=True)
        if duplicate:
            flash('Skill already added to your profile.', 'warning')
            return redirect(url_for('profile.profile'))

        query = """
            INSERT INTO user_skills (user_id, skill_id, skill_level, years_experience, source)
            VALUES (%s, %s, %s, %s, 'Profile')
        """
        Database.execute_query(query, (user_id, target_skill_id, skill_level, years_experience), commit=True)
        log_activity(user_id, 'PROFILE_UPDATED', f'Skill Added: {target_skill_name}', f'Proficiency: {skill_level} ({years_experience}y)')

    flash('Skill added successfully.', 'success')
    return redirect(url_for('profile.profile'))


@profile_bp.route('/profile/skills/delete/<int:user_skill_id>', methods=['POST'])
@login_required
def delete_skill(user_skill_id):
    """Deletes a skill record owned by the logged in user."""
    user_id = session.get('user_id')
    if Database.check_connection():
        query = "DELETE FROM user_skills WHERE id = %s AND user_id = %s"
        Database.execute_query(query, (user_skill_id, user_id), commit=True)
        log_activity(user_id, 'PROFILE_UPDATED', 'Skill Removed', 'Removed skill from candidate profile.')

    flash('Skill removed successfully.', 'info')
    return redirect(url_for('profile.profile'))


@profile_bp.route('/profile/experience/add', methods=['POST'])
@login_required
def add_experience():
    """Adds a new work experience entry."""
    user_id = session.get('user_id')

    job_title = request.form.get('job_title', '').strip()
    company_name = request.form.get('company_name', '').strip()
    employment_type = request.form.get('employment_type', 'Full-time')
    start_date = request.form.get('start_date') or None
    end_date = request.form.get('end_date') or None
    currently_working = 1 if request.form.get('currently_working') == 'on' else 0
    description = request.form.get('description', '').strip()

    if not job_title or not company_name:
        flash('Job Title and Company Name are required.', 'danger')
        return redirect(url_for('profile.profile'))

    if currently_working:
        end_date = None

    if start_date and end_date and end_date < start_date:
        flash('End date cannot be before start date.', 'danger')
        return redirect(url_for('profile.profile'))

    if Database.check_connection():
        query = """
            INSERT INTO experience (user_id, job_title, company_name, employment_type, start_date, end_date, currently_working, description)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        """
        result = Database.execute_query(query, (user_id, job_title, company_name, employment_type, start_date, end_date, currently_working, description), commit=True)
        if result is None:
            flash('Unable to save experience record. Please try again.', 'danger')
            return redirect(url_for('profile.profile'))
        log_activity(user_id, 'PROFILE_UPDATED', f'Experience Added: {job_title}', f'Company: {company_name}')

    flash('Experience added successfully.', 'success')
    return redirect(url_for('profile.profile'))


@profile_bp.route('/profile/experience/delete/<int:exp_id>', methods=['POST'])
@login_required
def delete_experience(exp_id):
    """Deletes an experience record owned by user."""
    user_id = session.get('user_id')
    if Database.check_connection():
        query = "DELETE FROM experience WHERE id = %s AND user_id = %s"
        Database.execute_query(query, (exp_id, user_id), commit=True)
        log_activity(user_id, 'PROFILE_UPDATED', 'Experience Record Removed', 'Deleted work experience entry.')

    flash('Experience removed successfully.', 'info')
    return redirect(url_for('profile.profile'))


@profile_bp.route('/profile/projects/add', methods=['POST'])
@login_required
def add_project():
    """Adds a new portfolio project entry."""
    user_id = session.get('user_id')

    project_name = request.form.get('project_name', '').strip()
    description = request.form.get('description', '').strip()
    technologies = request.form.get('technologies', '').strip()
    project_url = request.form.get('project_url', '').strip()

    if not project_name:
        flash('Project Name is required.', 'danger')
        return redirect(url_for('profile.profile'))

    if Database.check_connection():
        query = """
            INSERT INTO projects (user_id, project_name, description, technologies, project_url)
            VALUES (%s, %s, %s, %s, %s)
        """
        result = Database.execute_query(query, (user_id, project_name, description, technologies, project_url), commit=True)
        if result is None:
            flash('Unable to save project. Please try again.', 'danger')
            return redirect(url_for('profile.profile'))
        log_activity(user_id, 'PROFILE_UPDATED', f'Project Added: {project_name}', f'Tech: {technologies}')

    flash('Project added successfully.', 'success')
    return redirect(url_for('profile.profile'))


@profile_bp.route('/profile/projects/delete/<int:proj_id>', methods=['POST'])
@login_required
def delete_project(proj_id):
    """Deletes a project record owned by user."""
    user_id = session.get('user_id')
    if Database.check_connection():
        query = "DELETE FROM projects WHERE id = %s AND user_id = %s"
        Database.execute_query(query, (proj_id, user_id), commit=True)
        log_activity(user_id, 'PROFILE_UPDATED', 'Project Removed', 'Deleted portfolio project.')

    flash('Project removed successfully.', 'info')
    return redirect(url_for('profile.profile'))


@profile_bp.route('/profile/certifications/add', methods=['POST'])
@login_required
def add_certification():
    """Adds a new certification entry."""
    user_id = session.get('user_id')

    certificate_name = request.form.get('certificate_name', '').strip()
    issuing_organization = request.form.get('issuing_organization', '').strip()
    issue_date = request.form.get('issue_date') or None
    credential_id = request.form.get('credential_id', '').strip()
    credential_url = request.form.get('credential_url', '').strip()

    if not certificate_name or not issuing_organization:
        flash('Certificate Name and Issuing Organization are required.', 'danger')
        return redirect(url_for('profile.profile'))

    if Database.check_connection():
        query = """
            INSERT INTO certifications (user_id, certificate_name, issuing_organization, issue_date, credential_id, credential_url)
            VALUES (%s, %s, %s, %s, %s, %s)
        """
        result = Database.execute_query(query, (user_id, certificate_name, issuing_organization, issue_date, credential_id, credential_url), commit=True)
        if result is None:
            flash('Unable to save certification. Please try again.', 'danger')
            return redirect(url_for('profile.profile'))
        log_activity(user_id, 'PROFILE_UPDATED', f'Certification Added: {certificate_name}', f'Issuer: {issuing_organization}')

    flash('Certification added successfully.', 'success')
    return redirect(url_for('profile.profile'))


@profile_bp.route('/profile/certifications/delete/<int:cert_id>', methods=['POST'])
@login_required
def delete_certification(cert_id):
    """Deletes a certification record owned by user."""
    user_id = session.get('user_id')
    if Database.check_connection():
        query = "DELETE FROM certifications WHERE id = %s AND user_id = %s"
        Database.execute_query(query, (cert_id, user_id), commit=True)
        log_activity(user_id, 'PROFILE_UPDATED', 'Certification Removed', 'Deleted certification record.')

    flash('Certification removed successfully.', 'info')
    return redirect(url_for('profile.profile'))


@profile_bp.route('/profile/interests/update', methods=['POST'])
@login_required
def update_interests():
    """Updates career interest preferences."""
    user_id = session.get('user_id')

    career_name = request.form.get('career_name', '').strip()
    interest_level = request.form.get('interest_level', 'High')

    if not career_name:
        flash('Career Name is required.', 'danger')
        return redirect(url_for('profile.profile'))

    if Database.check_connection():
        query = """
            INSERT INTO career_interests (user_id, career_name, interest_level)
            VALUES (%s, %s, %s)
            ON DUPLICATE KEY UPDATE interest_level = VALUES(interest_level)
        """
        result = Database.execute_query(query, (user_id, career_name, interest_level), commit=True)
        if result is None:
            flash('Unable to save career interest. Please try again.', 'danger')
            return redirect(url_for('profile.profile'))
        log_activity(user_id, 'PROFILE_UPDATED', f'Career Interest Updated: {career_name}', f'Interest: {interest_level}')

    flash('Career interest preference saved.', 'success')
    return redirect(url_for('profile.profile'))
