import unittest
import os
import sys

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from app import app

class TestAuthorization(unittest.TestCase):

    def setUp(self):
        self.app = app
        self.app.config['TESTING'] = True
        self.client = self.app.test_client()

    def test_unauthenticated_admin_access_redirects(self):
        resp = self.client.get('/admin/dashboard', follow_redirects=False)
        self.assertEqual(resp.status_code, 302)
        self.assertIn('/login', resp.headers['Location'])

    def test_student_role_admin_access_forbidden(self):
        with self.client.session_transaction() as sess:
            sess['user_id'] = 2
            sess['user_name'] = 'Student User'
            sess['user_role'] = 'student'

        resp = self.client.get('/admin/dashboard')
        self.assertEqual(resp.status_code, 403)

    def test_admin_role_access_granted(self):
        with self.client.session_transaction() as sess:
            sess['user_id'] = 1
            sess['user_name'] = 'Administrator'
            sess['user_role'] = 'admin'

        resp = self.client.get('/admin/dashboard')
        self.assertEqual(resp.status_code, 200)
        self.assertIn(b'Administrator Control Panel', resp.data)



if __name__ == '__main__':
    unittest.main()
