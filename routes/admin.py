import os
import json
import logging
import pandas as pd
from flask import Blueprint, render_template, request, flash, redirect, url_for, jsonify, session
from utils.auth import admin_required
from database.db import Database
from utils.profile import get_all_available_skills
from utils.career_fallback import load_fallback_careers, load_fallback_career_skills
from services.analytics_service import (
    get_admin_statistics, get_popular_careers, get_popular_skills, get_common_skill_gaps
)

logger = logging.getLogger(__name__)

admin_bp = Blueprint('admin', __name__, url_prefix='/admin')
api_admin_bp = Blueprint('api_admin', __name__, url_prefix='/api/admin')


# ============================================================
# 1. ADMIN DASHBOARD & OVERVIEW
# ============================================================

@admin_bp.route('/')
@admin_bp.route('/dashboard')
@admin_required
def dashboard():
    """Renders administrator statistics overview dashboard with real DB counts, recent registrations, and activity logs."""
    stats = get_admin_statistics()
    popular_careers = get_popular_careers(5)
    popular_skills = get_popular_skills(10)
    common_gaps = get_common_skill_gaps(10)

    if Database.check_connection():
        recent_careers = Database.get_all_careers(active_only=False)[:5]
        recent_users_data = Database.get_all_users_paginated(page=1, per_page=5)
        recent_users = recent_users_data['items']
        recent_resumes_data = Database.get_all_resumes_paginated(page=1, per_page=5)
        recent_resumes = recent_resumes_data['items']
        recent_activities_data = Database.get_all_activities_paginated(page=1, per_page=6)
        recent_activities = recent_activities_data['items']
    else:
        recent_careers = load_fallback_careers()[:5]
        recent_users = []
        recent_resumes = []
        recent_activities = []

    base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
    exp_summary = {}
    comp_path = os.path.join(base_dir, 'results', 'model_comparison.csv')
    log_path = os.path.join(base_dir, 'results', 'experiment_log.json')
    if os.path.exists(comp_path) and os.path.exists(log_path):
        try:
            with open(log_path, 'r', encoding='utf-8') as f:
                ldata = json.load(f)
            df_c = pd.read_csv(comp_path)
            best_r = df_c.sort_values(by=['f1', 'ndcg_at_5'], ascending=False).iloc[0]
            exp_summary = {
                'has_results': True,
                'last_experiment': ldata.get('timestamp', 'N/A'),
                'best_model': best_r['model'],
                'best_f1': round(float(best_r['f1']) * 100.0, 2),
                'best_ndcg': round(float(best_r['ndcg_at_5']) * 100.0, 2)
            }
        except Exception:
            exp_summary = {'has_results': False}

    return render_template(
        'admin/dashboard.html',
        stats=stats,
        recent_careers=recent_careers,
        recent_users=recent_users,
        recent_resumes=recent_resumes,
        recent_activities=recent_activities,
        popular_careers=popular_careers,
        popular_skills=popular_skills,
        common_gaps=common_gaps,
        exp_summary=exp_summary
    )


# ============================================================
# 2. USER MANAGEMENT
# ============================================================

@admin_bp.route('/users')
@admin_required
def users():
    """Renders user management view with database search, status filter, resume filter, role filter, and server pagination."""
    search = request.args.get('search', '').strip()
    role_filter = request.args.get('role', '').strip()
    status_filter = request.args.get('status', '').strip()
    resume_filter = request.args.get('resume', '').strip()
    profile_filter = request.args.get('profile', '').strip()

    try:
        page = int(request.args.get('page', 1))
    except (ValueError, TypeError):
        page = 1

    per_page = 10

    if Database.check_connection():
        data = Database.get_all_users_paginated(
            search=search,
            role=role_filter,
            status=status_filter,
            has_resume=resume_filter,
            profile_complete=profile_filter,
            page=page,
            per_page=per_page
        )
    else:
        data = {'items': [], 'total_items': 0, 'total_pages': 1, 'page': 1, 'per_page': per_page}

    return render_template(
        'admin/users.html',
        users=data['items'],
        total_items=data['total_items'],
        total_pages=data['total_pages'],
        page=data['page'],
        per_page=data['per_page'],
        search=search,
        role_filter=role_filter,
        status_filter=status_filter,
        resume_filter=resume_filter,
        profile_filter=profile_filter
    )


@admin_bp.route('/users/<int:user_id>')
@admin_required
def user_detail(user_id):
    """Renders complete user details profile: basic info, resumes, skills, career matches, skill gaps, roadmaps, and activity."""
    if not Database.check_connection():
        flash('Database connection unavailable.', 'danger')
        return redirect(url_for('admin.users'))

    user_data = Database.get_user_full_details(user_id)
    if not user_data or not user_data.get('user'):
        flash(f'User #{user_id} was not found.', 'danger')
        return redirect(url_for('admin.users'))

    return render_template('admin/user_detail.html', data=user_data)


@admin_bp.route('/users/<int:user_id>/toggle-status', methods=['POST'])
@admin_required
def toggle_user_status(user_id):
    """Toggles active/inactive account status. Prevents self-deactivation."""
    is_api = request.is_json or request.headers.get('Accept') == 'application/json'

    if user_id == session.get('user_id'):
        msg = 'Security restriction: You cannot deactivate your own administrative account.'
        if is_api:
            return jsonify({'success': False, 'error': msg}), 400
        flash(msg, 'danger')
        return redirect(request.referrer or url_for('admin.users'))

    if not Database.check_connection():
        if is_api:
            return jsonify({'success': False, 'error': 'Database unavailable'}), 503
        flash('Database connection unavailable.', 'danger')
        return redirect(url_for('admin.users'))

    success, new_status = Database.toggle_user_status(user_id)
    if success:
        status_str = 'ACTIVE' if new_status == 1 else 'INACTIVE'
        Database.log_activity(
            session.get('user_id', 1),
            'USER_ACTIVATED' if new_status == 1 else 'USER_DEACTIVATED',
            f'User Account {status_str.title()}',
            f"Admin updated account status for user ID #{user_id} to {status_str}."
        )
        flash(f"User account #{user_id} is now {status_str}.", 'success')
        if is_api:
            return jsonify({'success': True, 'user_id': user_id, 'is_active': new_status, 'status': status_str})
    else:
        flash(f"Failed to update status for user #{user_id}: {new_status}", 'danger')
        if is_api:
            return jsonify({'success': False, 'error': str(new_status)}), 400

    return redirect(request.referrer or url_for('admin.users'))


@admin_bp.route('/users/<int:user_id>/delete', methods=['POST'])
@admin_required
def delete_user(user_id):
    """Safely cascades and deletes user and dependent records with foreign-key preservation. Prevents self-deletion."""
    if user_id == session.get('user_id'):
        flash('Security restriction: You cannot delete your own administrative account.', 'danger')
        return redirect(url_for('admin.users'))

    if not Database.check_connection():
        flash('Database connection unavailable.', 'danger')
        return redirect(url_for('admin.users'))

    target_user = Database.get_user_by_id(user_id)
    if not target_user:
        flash(f'User #{user_id} not found.', 'danger')
        return redirect(url_for('admin.users'))

    username = target_user.get('username')
    email = target_user.get('email')

    success, msg = Database.delete_user_safely(user_id)
    if success:
        Database.log_activity(
            session.get('user_id', 1),
            'USER_DELETED',
            'User Account Safely Deleted',
            f"Admin safely deleted user #{user_id} ({username} - {email}) and all dependent records."
        )
        flash(f"User #{user_id} ({username}) and all associated records deleted safely.", 'success')
    else:
        flash(f"Deletion failed: {msg}", 'danger')

    return redirect(url_for('admin.users'))


# ============================================================
# 3. RESUME MANAGEMENT
# ============================================================

@admin_bp.route('/resumes')
@admin_required
def resumes():
    """Renders resume monitoring and management view with server-side pagination and filters."""
    search = request.args.get('search', '').strip()
    status_filter = request.args.get('status', '').strip()

    try:
        page = int(request.args.get('page', 1))
    except (ValueError, TypeError):
        page = 1

    per_page = 10

    if Database.check_connection():
        data = Database.get_all_resumes_paginated(
            search=search,
            status=status_filter,
            page=page,
            per_page=per_page
        )
    else:
        data = {'items': [], 'total_items': 0, 'total_pages': 1, 'page': 1, 'per_page': per_page}

    return render_template(
        'admin/resumes.html',
        resumes=data['items'],
        total_items=data['total_items'],
        total_pages=data['total_pages'],
        page=data['page'],
        per_page=data['per_page'],
        search=search,
        status_filter=status_filter
    )


@admin_bp.route('/resumes/<int:resume_id>/view')
@admin_required
def view_resume(resume_id):
    """Secure administrative inspector for candidate resume parsing results."""
    if not Database.check_connection():
        flash('Database connection unavailable.', 'danger')
        return redirect(url_for('admin.resumes'))

    resume = Database.get_resume_by_id(resume_id)
    if not resume:
        flash(f'Resume #{resume_id} not found.', 'danger')
        return redirect(url_for('admin.resumes'))

    user = Database.get_user_by_id(resume['user_id'])
    profile = Database.get_user_profile(resume['user_id'])
    resume_skills = Database.execute_query("""
        SELECT us.*, s.name as skill_name, s.category as skill_category
        FROM user_skills us
        JOIN skills s ON us.skill_id = s.id
        WHERE us.user_id = %s AND us.source = 'Resume'
        ORDER BY s.name ASC
    """, (resume['user_id'],), fetchall=True) or []

    return render_template('admin/resume_view.html', resume=resume, user=user, profile=profile, skills=resume_skills)


# ============================================================
# 4. SKILLS TAXONOMY & ALIASES MANAGEMENT
# ============================================================

@admin_bp.route('/skills')
@admin_required
def skills():
    """Renders canonical skills taxonomy management view with search, category filtering, and alias counters."""
    search = request.args.get('search', '').strip()
    category = request.args.get('category', '').strip()
    status = request.args.get('status', '').strip()

    try:
        page = int(request.args.get('page', 1))
    except (ValueError, TypeError):
        page = 1

    per_page = 15

    if Database.check_connection():
        data = Database.get_all_skills_paginated(
            search=search,
            category=category,
            is_active=status,
            page=page,
            per_page=per_page
        )
    else:
        fallback = get_all_available_skills()
        data = {'items': fallback, 'total_items': len(fallback), 'total_pages': 1, 'page': 1, 'per_page': per_page}

    return render_template(
        'admin/skills.html',
        skills=data['items'],
        total_items=data['total_items'],
        total_pages=data['total_pages'],
        page=data['page'],
        per_page=data['per_page'],
        search=search,
        category=category,
        status=status
    )


@admin_bp.route('/skills/add', methods=['POST'])
@admin_required
def add_skill():
    """Registers a new canonical skill with duplicate validation and optional aliases."""
    name = request.form.get('name', '').strip()
    category = request.form.get('category', 'Technical').strip()
    description = request.form.get('description', '').strip()
    aliases_raw = request.form.get('aliases', '').strip()
    aliases = [a.strip() for a in aliases_raw.split(',') if a.strip()] if aliases_raw else []

    if not name:
        flash('Skill Name is required.', 'danger')
        return redirect(url_for('admin.skills'))

    if not Database.check_connection():
        flash('Database connection unavailable.', 'danger')
        return redirect(url_for('admin.skills'))

    success, res = Database.add_canonical_skill(name, category, description, aliases=aliases)
    if success:
        Database.log_activity(
            session.get('user_id', 1),
            'SKILL_CREATED',
            'Canonical Skill Added',
            f"Admin registered new skill '{name}' under '{category}' category."
        )
        flash(f"Canonical skill '{name}' registered successfully.", 'success')
    else:
        flash(f"Error adding skill: {res}", 'danger')

    return redirect(url_for('admin.skills'))


@admin_bp.route('/skills/edit/<int:skill_id>', methods=['POST'])
@admin_required
def edit_skill(skill_id):
    """Updates an existing canonical skill."""
    name = request.form.get('name', '').strip()
    category = request.form.get('category', 'Technical').strip()
    description = request.form.get('description', '').strip()
    is_active = 1 if request.form.get('is_active') in ['1', 'on', 'true', 'True'] else 0

    if not name:
        flash('Skill Name is required.', 'danger')
        return redirect(url_for('admin.skills'))

    if not Database.check_connection():
        flash('Database connection unavailable.', 'danger')
        return redirect(url_for('admin.skills'))

    success, msg = Database.update_canonical_skill(skill_id, name, category, description, is_active)
    if success:
        Database.log_activity(
            session.get('user_id', 1),
            'SKILL_UPDATED',
            'Canonical Skill Updated',
            f"Admin updated canonical skill ID #{skill_id} to '{name}' ({category})."
        )
        flash(f"Skill '{name}' updated successfully.", 'success')
    else:
        flash(f"Error updating skill: {msg}", 'danger')

    return redirect(url_for('admin.skills'))


@admin_bp.route('/skills/<int:skill_id>/toggle', methods=['POST'])
@admin_required
def toggle_skill(skill_id):
    """Toggles active/inactive status of a canonical skill."""
    if Database.check_connection():
        success, new_status = Database.toggle_skill_status(skill_id)
        if success:
            st = 'ACTIVE' if new_status == 1 else 'INACTIVE'
            flash(f"Skill status updated to {st}.", 'success')
        else:
            flash(f"Failed to update skill status: {new_status}", 'danger')
    return redirect(request.referrer or url_for('admin.skills'))


@admin_bp.route('/skills/<int:skill_id>/aliases', methods=['GET', 'POST'])
@admin_required
def manage_skill_aliases(skill_id):
    """Manages synonyms and aliases for normalizing candidate resumes to canonical skills."""
    if not Database.check_connection():
        flash('Database connection unavailable.', 'danger')
        return redirect(url_for('admin.skills'))

    skill = Database.execute_query("SELECT * FROM skills WHERE id = %s", (skill_id,), fetchone=True)
    if not skill:
        flash(f'Skill #{skill_id} not found.', 'danger')
        return redirect(url_for('admin.skills'))

    if request.method == 'POST':
        alias_name = request.form.get('alias_name', '').strip()
        if alias_name:
            Database.add_skill_alias(skill_id, alias_name)
            Database.log_activity(
                session.get('user_id', 1),
                'SKILL_ALIAS_ADDED',
                'Skill Alias Registered',
                f"Added alias '{alias_name}' for canonical skill '{skill['name']}'."
            )
            flash(f"Alias '{alias_name}' added successfully.", 'success')
        return redirect(url_for('admin.manage_skill_aliases', skill_id=skill_id))

    aliases_list = Database.get_skill_aliases(skill_id)
    return render_template('admin/skill_aliases.html', skill=skill, aliases=aliases_list)


@admin_bp.route('/skills/aliases/<int:alias_id>/delete', methods=['POST'])
@admin_required
def delete_skill_alias(alias_id):
    """Deletes a skill alias mapping."""
    skill_id = request.form.get('skill_id')
    if Database.check_connection():
        Database.remove_skill_alias(alias_id)
        flash('Skill alias removed.', 'info')
    if skill_id:
        return redirect(url_for('admin.manage_skill_aliases', skill_id=int(skill_id)))
    return redirect(url_for('admin.skills'))


# ============================================================
# 5. CAREER & CAREER-SKILL MANAGEMENT
# ============================================================

@admin_bp.route('/careers')
@admin_required
def careers():
    """Renders career taxonomy management view with search and filters."""
    search = request.args.get('search', '').strip()
    category = request.args.get('category', '').strip()

    if Database.check_connection():
        careers_list = Database.get_all_careers(active_only=False, search=search, category=category)
    else:
        all_c = load_fallback_careers()
        careers_list = [
            c for c in all_c
            if (not search or search.lower() in c['career_name'].lower()) and (not category or c['category'] == category)
        ]

    return render_template('admin/careers.html', careers=careers_list, search=search, category=category)


@admin_bp.route('/careers/add', methods=['GET', 'POST'])
@admin_required
def add_career():
    """Adds a new career role entry with duplicate validation."""
    if request.method == 'POST':
        career_name = request.form.get('career_name', '').strip()
        category = request.form.get('category', '').strip()
        short_description = request.form.get('short_description', '').strip()
        detailed_description = request.form.get('detailed_description', '').strip()
        education_requirement = request.form.get('education_requirement', '').strip()
        experience_requirement = request.form.get('experience_requirement', '').strip()
        min_salary = request.form.get('min_salary', 0.0)
        max_salary = request.form.get('max_salary', 0.0)
        demand_level = request.form.get('demand_level', 'High')
        growth_level = request.form.get('growth_level', 'Fast')

        if not career_name or not category or not short_description:
            flash('Career Name, Category, and Short Description are required.', 'danger')
            return render_template('admin/career_form.html', action='Add', career={})

        if Database.check_connection():
            existing = Database.get_career_by_name(career_name)
            if existing:
                flash('A career with this name already exists in the knowledge base.', 'danger')
                return render_template('admin/career_form.html', action='Add', career=request.form)

            query = """
                INSERT INTO careers (career_name, category, short_description, detailed_description,
                                    education_requirement, experience_requirement, min_salary, max_salary,
                                    demand_level, growth_level, is_active)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, 1)
            """
            cid = Database.execute_query(query, (
                career_name, category, short_description, detailed_description,
                education_requirement, experience_requirement, min_salary, max_salary,
                demand_level, growth_level
            ), commit=True)

            Database.log_activity(
                session.get('user_id', 1),
                'CAREER_CREATED',
                'New Career Profile Added',
                f"Admin added career benchmark role '{career_name}' ({category})."
            )

        flash('Career profile created successfully.', 'success')
        return redirect(url_for('admin.careers'))

    return render_template('admin/career_form.html', action='Add', career={})


@admin_bp.route('/careers/edit/<int:career_id>', methods=['GET', 'POST'])
@admin_required
def edit_career(career_id):
    """Edits an existing career role entry with collision prevention."""
    if Database.check_connection():
        career_record = Database.get_career_by_id(career_id)
    else:
        all_c = load_fallback_careers()
        career_record = next((c for c in all_c if c['id'] == career_id), None)

    if not career_record:
        flash('Career profile not found.', 'danger')
        return redirect(url_for('admin.careers'))

    if request.method == 'POST':
        career_name = request.form.get('career_name', '').strip()
        category = request.form.get('category', '').strip()
        short_description = request.form.get('short_description', '').strip()
        detailed_description = request.form.get('detailed_description', '').strip()
        education_requirement = request.form.get('education_requirement', '').strip()
        experience_requirement = request.form.get('experience_requirement', '').strip()
        min_salary = request.form.get('min_salary', 0.0)
        max_salary = request.form.get('max_salary', 0.0)
        demand_level = request.form.get('demand_level', 'High')
        growth_level = request.form.get('growth_level', 'Fast')
        is_active = 1 if request.form.get('is_active') in ['1', 'on', 'true', 'True'] else 0

        if not career_name or not category:
            flash('Career Name and Category are required.', 'danger')
            return render_template('admin/career_form.html', action='Edit', career=career_record)

        if Database.check_connection():
            existing = Database.get_career_by_name(career_name)
            if existing and existing['id'] != career_id:
                flash('Another career profile with this title already exists.', 'danger')
                return render_template('admin/career_form.html', action='Edit', career=career_record)

            query = """
                UPDATE careers
                SET career_name = %s, category = %s, short_description = %s, detailed_description = %s,
                    education_requirement = %s, experience_requirement = %s, min_salary = %s, max_salary = %s,
                    demand_level = %s, growth_level = %s, is_active = %s
                WHERE id = %s
            """
            Database.execute_query(query, (
                career_name, category, short_description, detailed_description,
                education_requirement, experience_requirement, min_salary, max_salary,
                demand_level, growth_level, is_active, career_id
            ), commit=True)

            Database.log_activity(
                session.get('user_id', 1),
                'CAREER_UPDATED',
                'Career Profile Updated',
                f"Admin updated career #{career_id} '{career_name}'."
            )

        flash('Career profile updated successfully.', 'success')
        return redirect(url_for('admin.careers'))

    return render_template('admin/career_form.html', action='Edit', career=career_record)


@admin_bp.route('/careers/delete/<int:career_id>', methods=['POST'])
@admin_required
def delete_career(career_id):
    """Soft deletes a career role (is_active = 0)."""
    if Database.check_connection():
        Database.execute_query("UPDATE careers SET is_active = 0 WHERE id = %s", (career_id,), commit=True)
        Database.log_activity(
            session.get('user_id', 1),
            'CAREER_DEACTIVATED',
            'Career Profile Deactivated',
            f"Admin deactivated career ID #{career_id}."
        )
    flash('Career profile deactivated successfully.', 'info')
    return redirect(url_for('admin.careers'))


@admin_bp.route('/careers/<int:career_id>/skills', methods=['GET'])
@admin_required
def manage_career_skills(career_id):
    """Renders required and preferred skill management for a specific career profile."""
    if Database.check_connection():
        career_record = Database.get_career_by_id(career_id)
        req_skills = Database.get_career_skills(career_id)
        all_skills = get_all_available_skills()
    else:
        all_c = load_fallback_careers()
        career_record = next((c for c in all_c if c['id'] == career_id), None)
        req_skills = load_fallback_career_skills(career_record['career_name']) if career_record else []
        all_skills = get_all_available_skills()

    if not career_record:
        flash('Career profile not found.', 'danger')
        return redirect(url_for('admin.careers'))

    return render_template('admin/career_skills.html', career=career_record, req_skills=req_skills, all_skills=all_skills)


@admin_bp.route('/careers/<int:career_id>/skills/add', methods=['POST'])
@admin_required
def add_career_skill(career_id):
    """Adds a required or preferred skill assignment to a career with importance rating (1-5)."""
    skill_id = request.form.get('skill_id')
    importance = request.form.get('importance', 3)
    minimum_level = request.form.get('minimum_level', 'Intermediate')
    recommended_years = request.form.get('recommended_years', 1)
    skill_type = request.form.get('skill_type', 'Technical')
    is_required = 1 if request.form.get('is_required', '1') in ['1', 'on', 'true', 'True'] else 0

    if not skill_id:
        flash('Please select a skill to assign.', 'danger')
        return redirect(url_for('admin.manage_career_skills', career_id=career_id))

    try:
        importance = int(importance)
        recommended_years = int(recommended_years)
    except ValueError:
        importance = 3
        recommended_years = 1

    if Database.check_connection():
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
        Database.execute_query(query, (career_id, int(skill_id), importance, minimum_level, recommended_years, skill_type, is_required), commit=True)
        Database.log_activity(
            session.get('user_id', 1),
            'CAREER_SKILL_UPDATED',
            'Career Skill Requirement Configured',
            f"Assigned skill #{skill_id} to career #{career_id} (Required={is_required}, Importance={importance})."
        )

    flash('Skill requirement added to career profile successfully.', 'success')
    return redirect(url_for('admin.manage_career_skills', career_id=career_id))


@admin_bp.route('/careers/<int:career_id>/skills/delete/<int:skill_id>', methods=['POST'])
@admin_required
def delete_career_skill(career_id, skill_id):
    """Deletes a skill assignment from a career profile."""
    if Database.check_connection():
        Database.execute_query("DELETE FROM career_skills WHERE career_id = %s AND skill_id = %s", (career_id, skill_id), commit=True)
    flash('Skill requirement removed from career profile.', 'info')
    return redirect(url_for('admin.manage_career_skills', career_id=career_id))


# ============================================================
# 6. MATCHES & SKILL GAP INSPECTION
# ============================================================

@admin_bp.route('/matches')
@admin_required
def matches():
    """Renders system-generated career recommendation audit log with real ML similarity scores."""
    search = request.args.get('search', '').strip()
    try:
        page = int(request.args.get('page', 1))
    except (ValueError, TypeError):
        page = 1

    per_page = 15

    if Database.check_connection():
        data = Database.get_all_matches_paginated(search=search, page=page, per_page=per_page)
    else:
        data = {'items': [], 'total_items': 0, 'total_pages': 1, 'page': 1, 'per_page': per_page}

    return render_template(
        'admin/matches.html',
        matches=data['items'],
        total_items=data['total_items'],
        total_pages=data['total_pages'],
        page=data['page'],
        per_page=data['per_page'],
        search=search
    )


@admin_bp.route('/skill-gaps')
@admin_required
def skill_gaps():
    """Renders candidate skill-gap evaluations monitoring log."""
    search = request.args.get('search', '').strip()
    try:
        page = int(request.args.get('page', 1))
    except (ValueError, TypeError):
        page = 1

    per_page = 15

    if Database.check_connection():
        data = Database.get_all_skill_gaps_paginated(search=search, page=page, per_page=per_page)
    else:
        data = {'items': [], 'total_items': 0, 'total_pages': 1, 'page': 1, 'per_page': per_page}

    return render_template(
        'admin/skill_gaps.html',
        gaps=data['items'],
        total_items=data['total_items'],
        total_pages=data['total_pages'],
        page=data['page'],
        per_page=data['per_page'],
        search=search
    )


# ============================================================
# 7. ROADMAP MANAGEMENT
# ============================================================

@admin_bp.route('/roadmaps')
@admin_required
def roadmaps():
    """Renders user roadmaps monitoring view with completion percentages."""
    search = request.args.get('search', '').strip()
    try:
        page = int(request.args.get('page', 1))
    except (ValueError, TypeError):
        page = 1

    per_page = 15

    if Database.check_connection():
        data = Database.get_all_roadmaps_paginated(search=search, page=page, per_page=per_page)
    else:
        data = {'items': [], 'total_items': 0, 'total_pages': 1, 'page': 1, 'per_page': per_page}

    return render_template(
        'admin/roadmaps.html',
        roadmaps=data['items'],
        total_items=data['total_items'],
        total_pages=data['total_pages'],
        page=data['page'],
        per_page=data['per_page'],
        search=search
    )


@admin_bp.route('/roadmaps/<int:roadmap_id>')
@admin_required
def roadmap_detail(roadmap_id):
    """Renders detailed roadmap milestones for a specific user roadmap."""
    if not Database.check_connection():
        flash('Database connection unavailable.', 'danger')
        return redirect(url_for('admin.roadmaps'))

    query = """
        SELECT rm.*, u.username, u.email, p.full_name, c.career_name
        FROM roadmaps rm
        JOIN users u ON rm.user_id = u.id
        JOIN careers c ON rm.career_id = c.id
        LEFT JOIN profiles p ON u.id = p.user_id
        WHERE rm.id = %s
    """
    roadmap = Database.execute_query(query, (roadmap_id,), fetchone=True)
    if not roadmap:
        flash(f'Roadmap #{roadmap_id} not found.', 'danger')
        return redirect(url_for('admin.roadmaps'))

    nodes_query = """
        SELECT rn.*, s.name as skill_name, s.category as skill_category
        FROM roadmap_nodes rn
        JOIN skills s ON rn.skill_id = s.id
        WHERE rn.roadmap_id = %s
        ORDER BY rn.step_number ASC
    """
    nodes = Database.execute_query(nodes_query, (roadmap_id,), fetchall=True) or []

    return render_template('admin/roadmap_detail.html', roadmap=roadmap, nodes=nodes)


# ============================================================
# 8. ACTIVITY & AUDIT LOGS
# ============================================================

@admin_bp.route('/activity')
@admin_required
def activity():
    """Renders comprehensive administrative activity and system audit log view."""
    search = request.args.get('search', '').strip()
    activity_type = request.args.get('type', '').strip()

    try:
        page = int(request.args.get('page', 1))
    except (ValueError, TypeError):
        page = 1

    per_page = 20

    if Database.check_connection():
        data = Database.get_all_activities_paginated(
            search=search,
            activity_type=activity_type,
            page=page,
            per_page=per_page
        )
    else:
        data = {'items': [], 'total_items': 0, 'total_pages': 1, 'page': 1, 'per_page': per_page}

    return render_template(
        'admin/activity.html',
        activities=data['items'],
        total_items=data['total_items'],
        total_pages=data['total_pages'],
        page=data['page'],
        per_page=data['per_page'],
        search=search,
        activity_type=activity_type
    )


# ============================================================
# 9. ADMIN PROFILE
# ============================================================

@admin_bp.route('/profile')
@admin_required
def profile():
    """Renders administrator profile and security information."""
    admin_id = session.get('user_id', 1)
    admin_user = Database.get_user_by_id(admin_id) if Database.check_connection() else {
        'id': admin_id, 'username': session.get('user_name', 'admin'), 'email': session.get('user_email', 'admin@system.com'),
        'role': 'admin', 'is_active': 1, 'created_at': None
    }
    user_profile = Database.get_user_profile(admin_id) if Database.check_connection() else {}

    return render_template('admin/profile.html', user=admin_user, profile=user_profile)


# ============================================================
# 10. AI EXPERIMENTS & MODEL REGISTRY
# ============================================================

@admin_bp.route('/experiments', methods=['GET'])
@admin_required
def experiments():
    """Renders machine learning research experiment evaluation results."""
    base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
    results_dir = os.path.join(base_dir, 'results')
    log_path = os.path.join(results_dir, 'experiment_log.json')
    comp_path = os.path.join(results_dir, 'model_comparison.csv')
    cfg_path = os.path.join(results_dir, 'experiment_config.json')
    final_path = os.path.join(results_dir, 'final_results.json')
    hist_path = os.path.join(results_dir, 'experiment_history.csv')

    has_results = False
    log_data = {}
    comparison_rows = []
    best_row = None
    config_data = {}
    final_results = {}
    history_records = []
    improvements = {}

    if os.path.exists(comp_path):
        try:
            if os.path.exists(log_path):
                with open(log_path, 'r', encoding='utf-8') as f:
                    log_data = json.load(f)

            if os.path.exists(cfg_path):
                with open(cfg_path, 'r', encoding='utf-8') as f:
                    config_data = json.load(f)

            if os.path.exists(final_path):
                with open(final_path, 'r', encoding='utf-8') as f:
                    final_results = json.load(f)

            if os.path.exists(hist_path):
                hdf = pd.read_csv(hist_path)
                history_records = hdf.to_dict('records')

            df_comp = pd.read_csv(comp_path)
            comparison_rows = df_comp.to_dict('records')

            if not df_comp.empty:
                best_sorted = df_comp.sort_values(by=['f1', 'ndcg_at_5'], ascending=False)
                best_row = best_sorted.iloc[0].to_dict()

                h_row = df_comp[df_comp['model'] == 'Hybrid']
                t_row = df_comp[df_comp['model'] == 'TF-IDF']
                s_row = df_comp[df_comp['model'] == 'SBERT']

                if not h_row.empty and not t_row.empty:
                    h_f1, t_f1 = h_row.iloc[0]['f1'], t_row.iloc[0]['f1']
                    h_n, t_n = h_row.iloc[0]['ndcg_at_5'], t_row.iloc[0]['ndcg_at_5']
                    improvements['vs_tfidf_f1'] = round(((h_f1 - t_f1) / t_f1) * 100.0, 2) if t_f1 > 0 else 0.0
                    improvements['vs_tfidf_ndcg'] = round(((h_n - t_n) / t_n) * 100.0, 2) if t_n > 0 else 0.0

                if not h_row.empty and not s_row.empty:
                    h_f1, s_f1 = h_row.iloc[0]['f1'], s_row.iloc[0]['f1']
                    h_n, s_n = h_row.iloc[0]['ndcg_at_5'], s_row.iloc[0]['ndcg_at_5']
                    improvements['vs_sbert_f1'] = round(((h_f1 - s_f1) / s_f1) * 100.0, 2) if s_f1 > 0 else 0.0
                    improvements['vs_sbert_ndcg'] = round(((h_n - s_n) / s_n) * 100.0, 2) if s_n > 0 else 0.0

            has_results = True
        except Exception:
            has_results = False

    from ml.model_registry import get_all_registered_models
    prod_model_info = next((m for m in get_all_registered_models() if m['status'] == 'Production'), None)

    return render_template(
        'admin/experiments.html',
        has_results=has_results,
        log_data=log_data,
        comparison_rows=comparison_rows,
        best_row=best_row,
        config_data=config_data,
        final_results=final_results,
        history_records=history_records,
        improvements=improvements,
        prod_model_info=prod_model_info
    )


@admin_bp.route('/models', methods=['GET'])
@admin_required
def models():
    """Renders AI Model Registry and Deployment Management page."""
    from ml.model_registry import get_all_registered_models, get_model_audit_logs
    model_list = get_all_registered_models()
    audit_logs = get_model_audit_logs()
    active_model = next((m for m in model_list if m['status'] == 'Production'), None)

    return render_template(
        'admin/models.html',
        models=model_list,
        active_model=active_model,
        audit_logs=audit_logs
    )


@admin_bp.route('/models/<int:model_id>/promote', endpoint='promote_model_route', methods=['POST'])
@admin_required
def promote_model_route(model_id):
    """Promotes a candidate model to Production status."""
    from ml.model_registry import promote_model
    admin_id = session.get('user_id', 1)
    success = promote_model(model_id, admin_id=admin_id, notes="Promoted via Administrator Console.")
    if success:
        flash('Model successfully promoted to PRODUCTION!', 'success')
    else:
        flash('Failed to promote target model.', 'danger')
    return redirect(url_for('admin.models'))


@admin_bp.route('/models/<int:model_id>/rollback', endpoint='rollback_model_route', methods=['POST'])
@admin_required
def rollback_model_route(model_id):
    """Rolls back production model to a previously validated version."""
    from ml.model_registry import rollback_model
    admin_id = session.get('user_id', 1)
    success, msg = rollback_model(model_id, admin_id=admin_id, notes="Rolled back via Administrator Console.")
    if success:
        flash(f'Model rollback successful! {msg}', 'success')
    else:
        flash(f'Rollback failed: {msg}', 'danger')
    return redirect(url_for('admin.models'))


# ============================================================
# 11. REST API FOR ADMIN SYSTEM (/api/admin/...)
# Strictly protected with @admin_required (401 / 403 JSON)
# ============================================================

@api_admin_bp.route('/dashboard', methods=['GET'])
@admin_required
def api_dashboard():
    """Returns system metrics JSON for administrative consumption."""
    stats = get_admin_statistics()
    return jsonify({'success': True, 'data': stats})


@api_admin_bp.route('/users', methods=['GET'])
@admin_required
def api_users():
    """Returns paginated users list JSON."""
    search = request.args.get('search', '').strip()
    role = request.args.get('role', '').strip()
    status = request.args.get('status', '').strip()
    page = int(request.args.get('page', 1))
    per_page = int(request.args.get('per_page', 10))

    data = Database.get_all_users_paginated(search=search, role=role, status=status, page=page, per_page=per_page)
    # Serialize datetime
    for u in data['items']:
        if u.get('created_at'):
            u['created_at'] = str(u['created_at'])
    return jsonify({'success': True, 'data': data})


@api_admin_bp.route('/users/<int:user_id>', methods=['GET'])
@admin_required
def api_user_details(user_id):
    """Returns full user details JSON without sensitive secrets."""
    details = Database.get_user_full_details(user_id)
    if not details or not details.get('user'):
        return jsonify({'success': False, 'error': 'User not found'}), 404

    # Format datetimes
    if details['user'].get('created_at'):
        details['user']['created_at'] = str(details['user']['created_at'])
    return jsonify({'success': True, 'data': details})


@api_admin_bp.route('/users/<int:user_id>/status', methods=['POST'])
@admin_required
def api_toggle_status(user_id):
    """Toggles user account status via API."""
    if user_id == session.get('user_id'):
        return jsonify({'success': False, 'error': 'Cannot deactivate own administrative account'}), 400

    success, new_status = Database.toggle_user_status(user_id)
    if success:
        return jsonify({'success': True, 'user_id': user_id, 'is_active': new_status})
    return jsonify({'success': False, 'error': str(new_status)}), 400


@api_admin_bp.route('/careers', methods=['GET'])
@admin_required
def api_careers():
    """Returns careers list JSON."""
    careers_list = Database.get_all_careers(active_only=False) if Database.check_connection() else load_fallback_careers()
    return jsonify({'success': True, 'data': careers_list})


@api_admin_bp.route('/skills', methods=['GET'])
@admin_required
def api_skills():
    """Returns skills list JSON."""
    search = request.args.get('search', '').strip()
    category = request.args.get('category', '').strip()
    data = Database.get_all_skills_paginated(search=search, category=category, per_page=50)
    for s in data['items']:
        if s.get('created_at'):
            s['created_at'] = str(s['created_at'])
        if s.get('updated_at'):
            s['updated_at'] = str(s['updated_at'])
    return jsonify({'success': True, 'data': data})


@api_admin_bp.route('/matches', methods=['GET'])
@admin_required
def api_matches():
    """Returns recent matches audit log JSON."""
    data = Database.get_all_matches_paginated(per_page=20)
    for m in data['items']:
        if m.get('created_at'):
            m['created_at'] = str(m['created_at'])
    return jsonify({'success': True, 'data': data})


@api_admin_bp.route('/skill-gaps', methods=['GET'])
@admin_required
def api_skill_gaps():
    """Returns recent skill gaps JSON."""
    data = Database.get_all_skill_gaps_paginated(per_page=20)
    for g in data['items']:
        if g.get('analyzed_at'):
            g['analyzed_at'] = str(g['analyzed_at'])
    return jsonify({'success': True, 'data': data})


@api_admin_bp.route('/roadmaps', methods=['GET'])
@admin_required
def api_roadmaps():
    """Returns recent roadmaps JSON."""
    data = Database.get_all_roadmaps_paginated(per_page=20)
    for r in data['items']:
        if r.get('created_at'):
            r['created_at'] = str(r['created_at'])
    return jsonify({'success': True, 'data': data})


@api_admin_bp.route('/activity', methods=['GET'])
@admin_required
def api_activity():
    """Returns recent activity audit log JSON."""
    data = Database.get_all_activities_paginated(per_page=20)
    for a in data['items']:
        if a.get('created_at'):
            a['created_at'] = str(a['created_at'])
    return jsonify({'success': True, 'data': data})
