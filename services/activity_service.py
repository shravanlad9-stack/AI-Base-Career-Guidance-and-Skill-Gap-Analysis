import logging
from database.db import Database

logger = logging.getLogger(__name__)

def log_activity(user_id, activity_type, title, description=None):
    """
    Logs candidate system events into activity_logs table.
    """
    if not user_id:
        return False

    valid_types = [
        'PROFILE_UPDATED', 'RESUME_ANALYZED', 'CAREER_ANALYZED',
        'SKILL_GAP_ANALYZED', 'ROADMAP_GENERATED', 'LEARNING_COMPLETED'
    ]

    if activity_type not in valid_types:
        activity_type = 'PROFILE_UPDATED'

    if Database.check_connection():
        return Database.log_activity(user_id, activity_type, title, description)
    return True

def get_recent_activities(user_id, limit=5):
    """
    Retrieves recent activity log items for candidate dashboard feed.
    """
    if Database.check_connection():
        acts = Database.get_recent_activities(user_id, limit)
        return acts if isinstance(acts, list) else []
    return [
        {'id': 1, 'activity_type': 'PROFILE_UPDATED', 'title': 'Candidate Profile Initialized', 'description': 'Profile preferences set up.', 'created_at': 'Just now'}
    ]
