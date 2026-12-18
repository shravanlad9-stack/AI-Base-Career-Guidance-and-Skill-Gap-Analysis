from flask import Blueprint, jsonify, session, request
from utils.auth import login_required
from services.notification_service import (
    get_unread_notifications, mark_as_read, mark_all_as_read
)

notifications_bp = Blueprint('notifications', __name__, url_prefix='/notifications')

@notifications_bp.route('/api', methods=['GET'])
@login_required
def api_notifications():
    """
    Returns unread notifications and count for top navigation bar.
    """
    user_id = session.get('user_id')
    notifs = get_unread_notifications(user_id)
    return jsonify({
        'success': True,
        'count': len(notifs),
        'notifications': notifs
    })

@notifications_bp.route('/<int:notif_id>/read', methods=['POST'])
@login_required
def mark_read(notif_id):
    """
    Marks single notification as read.
    """
    user_id = session.get('user_id')
    mark_as_read(user_id, notif_id)
    return jsonify({'success': True})

@notifications_bp.route('/read-all', methods=['POST'])
@login_required
def mark_all_read():
    """
    Marks all notifications as read for candidate.
    """
    user_id = session.get('user_id')
    mark_all_as_read(user_id)
    return jsonify({'success': True})
