from flask import Blueprint, render_template, jsonify, session
from utils.auth import login_required, admin_required
from services.analytics_service import (
    get_user_skill_distribution, get_user_career_matches,
    get_user_skill_gap_summary, get_user_learning_progress,
    get_admin_statistics, get_popular_careers, get_popular_skills, get_common_skill_gaps
)

analytics_bp = Blueprint('analytics', __name__)

@analytics_bp.route('/analytics', methods=['GET'])
@login_required
def analytics_dashboard():
    """
    Renders candidate personal analytics view with dynamic Chart.js charts.
    """
    user_id = session.get('user_id')
    matches_data = get_user_career_matches(user_id)
    skills_dist = get_user_skill_distribution(user_id)
    gap_summary = get_user_skill_gap_summary(user_id)
    learning_progress = get_user_learning_progress(user_id)

    return render_template(
        'analytics.html',
        matches=matches_data,
        skills_dist=skills_dist,
        gap_summary=gap_summary,
        learning=learning_progress
    )

# API ENDPOINTS FOR LIGHTWEIGHT AJAX FETCHING
@analytics_bp.route('/api/analytics/skills', methods=['GET'])
@login_required
def api_skills():
    user_id = session.get('user_id')
    return jsonify({'success': True, 'data': get_user_skill_distribution(user_id)})

@analytics_bp.route('/api/analytics/career-matches', methods=['GET'])
@login_required
def api_matches():
    user_id = session.get('user_id')
    return jsonify({'success': True, 'data': get_user_career_matches(user_id)})

@analytics_bp.route('/api/analytics/skill-gap', methods=['GET'])
@login_required
def api_gap():
    user_id = session.get('user_id')
    return jsonify({'success': True, 'data': get_user_skill_gap_summary(user_id)})

@analytics_bp.route('/api/analytics/learning-progress', methods=['GET'])
@login_required
def api_learning():
    user_id = session.get('user_id')
    return jsonify({'success': True, 'data': get_user_learning_progress(user_id)})

@analytics_bp.route('/api/admin/analytics', methods=['GET'])
@admin_required
def api_admin_analytics():
    return jsonify({
        'success': True,
        'stats': get_admin_statistics(),
        'popular_careers': get_popular_careers(5),
        'popular_skills': get_popular_skills(10),
        'common_gaps': get_common_skill_gaps(10)
    })
