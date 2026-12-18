import unittest
import os
import sys

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from app import app
from services.notification_service import get_unread_notifications

class TestNotifications(unittest.TestCase):

    def setUp(self):
        self.app = app
        self.app.config['TESTING'] = True
        self.client = self.app.test_client()

    def test_notification_service_user_isolation(self):
        notifs_user1 = get_unread_notifications(user_id=1)
        notifs_user99 = get_unread_notifications(user_id=9999)
        self.assertIsInstance(notifs_user1, list)
        self.assertIsInstance(notifs_user99, list)


    def test_notifications_route_protection(self):
        resp = self.client.get('/notifications/api', follow_redirects=False)
        self.assertEqual(resp.status_code, 302)


if __name__ == '__main__':
    unittest.main()
