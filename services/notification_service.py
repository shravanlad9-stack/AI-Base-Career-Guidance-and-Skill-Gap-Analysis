import logging
from database.db import Database

logger = logging.getLogger(__name__)

def create_notification(user_id, title, message, notification_type='INFO'):
    """
    Creates a user notification entry.
    """
    if not user_id:
        return False

    valid_types = ['INFO', 'SUCCESS', 'WARNING', 'REMINDER']
    if notification_type not in valid_types:
        notification_type = 'INFO'

    if Database.check_connection():
        return Database.create_notification(user_id, title, message, notification_type)
    return True

def get_unread_notifications(user_id, limit=10):
    """
    Retrieves unread notifications and unread count for top navigation bar.
    """
    if Database.check_connection():
        notifs = Database.get_user_notifications(user_id, unread_only=True, limit=limit)
        return notifs if notifs else []
    return []

def mark_as_read(user_id, notification_id):
    """
    Marks single notification as read.
    """
    if Database.check_connection():
        return Database.mark_notification_read(user_id, notification_id)
    return True

def mark_all_as_read(user_id):
    """
    Marks all notifications as read for a candidate.
    """
    if Database.check_connection():
        return Database.mark_all_notifications_read(user_id)
    return True
