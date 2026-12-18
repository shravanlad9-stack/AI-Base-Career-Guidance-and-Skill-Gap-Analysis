from flask import Blueprint, render_template, request, flash, redirect, url_for, session, jsonify
from utils.auth import login_required
from database.db import Database
from ml.roadmap_generator import RoadmapGenerator
from utils.career_fallback import load_fallback_careers

roadmap_bp = Blueprint('roadmap', __name__)

@roadmap_bp.route('/roadmap', methods=['GET'])
@roadmap_bp.route('/roadmap/', methods=['GET'])
@login_required
def roadmap_default():
    """
    Renders roadmap for candidate's top target career or default role.
    """
    user_id = session.get('user_id')

    if Database.check_connection():
        all_careers = Database.get_all_careers(active_only=True)
    else:
        all_careers = load_fallback_careers()

    if not all_careers:
        flash('No active careers found in database.', 'warning')
        return redirect(url_for('dashboard.dashboard'))

    career_id = request.args.get('career_id', type=int)
    if not career_id:
        career_id = all_careers[0]['id']

    return redirect(url_for('roadmap.view_career_roadmap', career_id=career_id))


@roadmap_bp.route('/career/<int:career_id>/learning-roadmap', methods=['GET'])
@roadmap_bp.route('/roadmap/<int:career_id>', endpoint='view_career_roadmap', methods=['GET'])
@login_required
def view_career_roadmap(career_id):
    """
    Generates or retrieves candidate personalized learning roadmap for target career.
    Supports HTML rendering and JSON REST API response when requested.
    """
    user_id = session.get('user_id')

    if Database.check_connection():
        all_careers = Database.get_all_careers(active_only=True)
    else:
        all_careers = load_fallback_careers()

    generator = RoadmapGenerator()
    roadmap_data = generator.generate_roadmap(user_id, career_id)

    # Return JSON if requested via API header or format parameter
    if request.is_json or request.args.get('format') == 'json' or 'application/json' in request.headers.get('Accept', ''):
        return jsonify(roadmap_data)

    return render_template(
        'roadmap.html',
        roadmap=roadmap_data,
        careers=all_careers,
        current_career_id=career_id
    )


@roadmap_bp.route('/api/career/<int:career_id>/learning-roadmap', endpoint='api_career_roadmap', methods=['GET'])
@login_required
def api_career_roadmap(career_id):
    """
    REST API endpoint for candidate personalized learning roadmap.
    If accessed directly via browser document navigation, redirects to the interactive UI page.
    """
    if request.headers.get('Sec-Fetch-Dest') == 'document' or request.headers.get('Sec-Fetch-Mode') == 'navigate':
        return redirect(url_for('roadmap.view_career_roadmap', career_id=career_id))

    user_id = session.get('user_id')
    generator = RoadmapGenerator()
    roadmap_data = generator.generate_roadmap(user_id, career_id)
    return jsonify(roadmap_data)


@roadmap_bp.route('/roadmap/<int:career_id>/generate', methods=['POST'])
@roadmap_bp.route('/roadmap/generate/<int:career_id>', methods=['POST'])
@login_required
def force_regenerate_roadmap(career_id):
    """Forces re-generation of learning roadmap for target career."""
    user_id = session.get('user_id')
    generator = RoadmapGenerator()
    generator.generate_roadmap(user_id, career_id)
    flash('Learning roadmap re-generated successfully!', 'success')
    return redirect(url_for('roadmap.view_career_roadmap', career_id=career_id))


@roadmap_bp.route('/roadmap/node/<int:node_id>/status', methods=['POST', 'PUT'])
@roadmap_bp.route('/learning-roadmap/<int:node_id>/progress', methods=['POST', 'PUT'])
@login_required
def update_node_status(node_id):
    """
    Updates milestone node progress status (Not Started / In Progress / Completed)
    with strict user ownership verification and returns updated completion percentage.
    """
    user_id = session.get('user_id')

    # Support both form POST and AJAX JSON
    if request.is_json:
        data = request.get_json(silent=True) or {}
        new_status = data.get('status')
    else:
        new_status = request.form.get('status')

    valid_statuses = ['Not Started', 'In Progress', 'Completed']
    if not new_status or new_status not in valid_statuses:
        if request.is_json or request.path.startswith('/learning-roadmap/'):
            return jsonify({'error': 'Invalid status. Must be one of: Not Started, In Progress, Completed'}), 400
        flash('Invalid status selection.', 'danger')
        return redirect(request.referrer or url_for('roadmap.roadmap_default'))

    if Database.check_connection():
        res = Database.update_roadmap_node_status(user_id, node_id, new_status)
        if not res:
            if request.is_json or request.path.startswith('/learning-roadmap/'):
                return jsonify({'error': 'Update failed or milestone not owned by current user'}), 403
            flash('Failed to update status or milestone not found.', 'danger')
            return redirect(request.referrer or url_for('roadmap.roadmap_default'))

        if request.is_json or request.path.startswith('/learning-roadmap/'):
            return jsonify({
                'success': True,
                'node_id': node_id,
                'status': new_status,
                'roadmap_id': res['roadmap_id'],
                'completed_skills': res['completed_skills'],
                'total_skills': res['total_skills'],
                'completion_percentage': res['completion_percentage']
            })

    if request.is_json or request.path.startswith('/learning-roadmap/'):
        return jsonify({
            'success': True,
            'node_id': node_id,
            'status': new_status,
            'completed_skills': 1 if new_status == 'Completed' else 0,
            'total_skills': 1,
            'completion_percentage': 100.0 if new_status == 'Completed' else 0.0
        })

    flash(f'Milestone status updated to {new_status}.', 'success')
    return redirect(request.referrer or url_for('roadmap.roadmap_default'))


@roadmap_bp.route('/roadmap/history', methods=['GET'])
@login_required
def history():
    """Renders candidate's learning roadmaps history table."""
    user_id = session.get('user_id')
    if Database.check_connection():
        history_records = Database.get_user_roadmaps_history(user_id)
    else:
        history_records = []

    return render_template('roadmap_history.html', history=history_records)
