from flask import Blueprint, render_template, request, flash, redirect, url_for, session
from utils.auth import login_required
from database.db import Database
from ml.skill_gap import SkillGapAnalyzer
from utils.career_fallback import load_fallback_careers

skill_gap_bp = Blueprint('skill_gap', __name__, url_prefix='/skill-gap')

@skill_gap_bp.route('/', methods=['GET'])
@login_required
def skill_gap_default():
    """
    Renders skill gap analysis for candidate's top recommended career or default role.
    """
    user_id = session.get('user_id')

    # Get active careers list for career selector dropdown
    if Database.check_connection():
        all_careers = Database.get_all_careers(active_only=True)
    else:
        all_careers = load_fallback_careers()

    if not all_careers:
        flash('No active careers found in database.', 'warning')
        return redirect(url_for('dashboard.dashboard'))

    # Select career_id from request arg or select top career (id=10 Machine Learning Engineer or first)
    career_id = request.args.get('career_id', type=int)
    if not career_id:
        career_id = all_careers[0]['id']

    return redirect(url_for('skill_gap.analyze_career_skill_gap', career_id=career_id))


@skill_gap_bp.route('/analyze/<int:career_id>', methods=['GET'])
@skill_gap_bp.route('/<int:career_id>', endpoint='analyze_career_skill_gap', methods=['GET'])
@login_required
def analyze_career_skill_gap(career_id):
    """
    Executes SkillGapAnalyzer service for target career and renders analysis dashboard.
    Supports both HTML rendering and JSON API output.
    """
    user_id = session.get('user_id')

    if Database.check_connection():
        all_careers = Database.get_all_careers(active_only=True)
    else:
        all_careers = load_fallback_careers()

    analyzer = SkillGapAnalyzer()
    analysis = analyzer.analyze_skill_gap(user_id, career_id)

    # Check if candidate has zero skills
    candidate_skills = analyzer.get_candidate_skill_levels(user_id)
    has_skills = len(candidate_skills) > 0

    if request.is_json or request.args.get('format') == 'json':
        from flask import jsonify
        return jsonify({
            'success': True,
            'career_id': career_id,
            'gap_analysis': analysis,
            'skill_gaps': analysis.get('skill_gaps', [])
        }), 200

    return render_template(
        'skill_gap.html',
        analysis=analysis,
        careers=all_careers,
        current_career_id=career_id,
        has_skills=has_skills
    )


@skill_gap_bp.route('/api/<int:career_id>', endpoint='api_career_skill_gap', methods=['GET'])
@login_required
def api_career_skill_gap(career_id):
    """
    REST API endpoint for career skill gap analysis.
    If accessed directly via browser document navigation, redirects to the interactive UI page.
    """
    if request.headers.get('Sec-Fetch-Dest') == 'document' or request.headers.get('Sec-Fetch-Mode') == 'navigate':
        return redirect(url_for('skill_gap.analyze_career_skill_gap', career_id=career_id))

    user_id = session.get('user_id')
    analyzer = SkillGapAnalyzer()
    analysis = analyzer.analyze_skill_gap(user_id, career_id)
    from flask import jsonify
    return jsonify({
        'success': True,
        'career_id': career_id,
        'gap_analysis': analysis,
        'skill_gaps': analysis.get('skill_gaps', [])
    }), 200


@skill_gap_bp.route('/<int:career_id>/analyze', methods=['POST'])
@login_required
def force_reanalyze(career_id):
    """Forces re-analysis of skill gap for selected career."""
    user_id = session.get('user_id')
    analyzer = SkillGapAnalyzer()
    analyzer.analyze_skill_gap(user_id, career_id)
    flash('Skill gap analysis updated successfully!', 'success')
    return redirect(url_for('skill_gap.analyze_career_skill_gap', career_id=career_id))


@skill_gap_bp.route('/history', methods=['GET'])
@login_required
def history():
    """Renders candidate's historical skill gap analysis summary table."""
    user_id = session.get('user_id')
    if Database.check_connection():
        history_records = Database.get_user_skill_gap_history(user_id)
    else:
        history_records = []

    return render_template('skill_gap_history.html', history=history_records)
