from flask import Blueprint, render_template, session
from utils.auth import login_required
from database.db import Database
from services.dashboard_service import get_user_dashboard_stats, get_intelligent_next_action
from services.activity_service import get_recent_activities

dashboard_bp = Blueprint('dashboard', __name__)

@dashboard_bp.route('/')
def index():
    """Renders the AI Career Guidance landing page."""
    return render_template('index.html')

@dashboard_bp.route('/dashboard')
@login_required
def dashboard():
    """
    Renders the SaaS command center dashboard with dynamic analytics and Chart.js integration.
    """
    user_id = session.get('user_id')

    stats = get_user_dashboard_stats(user_id)
    next_step = get_intelligent_next_action(stats)
    activities = get_recent_activities(user_id, limit=5)
    if not isinstance(activities, list):
        activities = []

    user_info = {
        'user_id': user_id,
        'username': session.get('user_name', 'Student'),
        'role': session.get('user_role', 'student'),
        'profile': stats['profile'],
        'top_skills': stats['skills_list'][:5],
        'top_recommendations': stats['top_recommendations'],
        'gap_analysis': stats['gap_analysis']
    }

    return render_template(
        'dashboard.html',
        user=user_info,
        stats=stats,
        next_step=next_step,
        activities=activities
    )

@dashboard_bp.route('/presentation')
def presentation():
    """
    Renders academic project presentation & demonstration mode for MCA capstone defense.
    Exhibits system architecture, AI matching pipeline, model comparison metrics, and interactive demo.
    """
    return render_template('presentation.html')

