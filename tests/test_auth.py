import unittest
import os
import sys
from werkzeug.security import generate_password_hash, check_password_hash

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from app import app
from utils.auth import is_valid_email, is_valid_password

class TestAuthentication(unittest.TestCase):
    
    def setUp(self):
        self.app = app
        self.app.config['TESTING'] = True
        self.client = self.app.test_client()

    def test_email_validation(self):
        self.assertTrue(is_valid_email("candidate@domain.com"))
        self.assertTrue(is_valid_email("user.name+test@company.co.in"))
        self.assertFalse(is_valid_email("invalid-email"))
        self.assertFalse(is_valid_email(""))
        self.assertFalse(is_valid_email(None))

    def test_password_validation(self):
        self.assertTrue(is_valid_password("securepassword123"))
        self.assertFalse(is_valid_password("short"))
        self.assertFalse(is_valid_password(""))
        self.assertFalse(is_valid_password(None))

    def test_password_hashing(self):
        pwd = "CandidateSecretPassword123!"
        hashed = generate_password_hash(pwd, method='scrypt')
        self.assertNotEqual(pwd, hashed)
        self.assertTrue(check_password_hash(hashed, pwd))
        self.assertFalse(check_password_hash(hashed, "WrongPassword"))

    def test_login_logout_flow(self):
        # GET Login Page
        resp = self.client.get('/login')
        self.assertEqual(resp.status_code, 200)

        # GET Register Page
        resp_reg = self.client.get('/register')
        self.assertEqual(resp_reg.status_code, 200)

        # Dev Fallback Admin Login
        resp_login = self.client.post('/login', data={
            'email': 'admin@system.com',
            'password': 'admin123456'
        }, follow_redirects=True)
        self.assertEqual(resp_login.status_code, 200)

        # Logout
        resp_logout = self.client.get('/logout', follow_redirects=True)
        self.assertEqual(resp_logout.status_code, 200)

if __name__ == '__main__':
    unittest.main()
