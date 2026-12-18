"""
tests/test_phase4_profile_deep_verification.py

Phase 4 Verification Suite:
Testing the exact user-reported profile bug:
'When the user fills the profile form, the percentage/progress line does not increase
and the entered details do not appear on screen.'

Verifies:
FORM -> BACKEND -> DATABASE -> API/UI RESPONSE -> PERSISTENCE ACROSS SESSIONS & USER ISOLATION
"""

import os
import sys
import unittest

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from app import create_app
from database.db import Database
from utils.profile import calculate_profile_completion, get_user_profile

USER1_EMAIL = "p4_user1@careerai.com"
USER2_EMAIL = "p4_user2@careerai.com"
TEST_PASSWORD = "Password@2026"


class Phase4ProfileDeepVerification(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        if Database.check_connection():
            Database.initialize_schema()
            for email in [USER1_EMAIL, USER2_EMAIL]:
                u = Database.get_user_by_email(email)
                if u:
                    Database.execute_query("DELETE FROM users WHERE id = %s", (u['id'],), commit=True)

    @classmethod
    def tearDownClass(cls):
        if Database.check_connection():
            for email in [USER1_EMAIL, USER2_EMAIL]:
                u = Database.get_user_by_email(email)
                if u:
                    Database.execute_query("DELETE FROM users WHERE id = %s", (u['id'],), commit=True)

    def setUp(self):
        self.app = create_app()
        self.app.config['TESTING'] = True
        self.app.config['WTF_CSRF_ENABLED'] = False
        self.client = self.app.test_client()

    def test_profile_form_submission_progress_and_isolation(self):
        # 1. Register User 1
        reg_resp = self.client.post('/register', data={
            'full_name': 'Profile Tester One',
            'email': USER1_EMAIL,
            'password': TEST_PASSWORD,
            'confirm_password': TEST_PASSWORD,
            'phone': '1112223333'
        }, follow_redirects=True)
        self.assertEqual(reg_resp.status_code, 200)

        # 2. Login as User 1
        login_resp = self.client.post('/login', data={
            'email': USER1_EMAIL,
            'password': TEST_PASSWORD
        }, follow_redirects=True)
        self.assertEqual(login_resp.status_code, 200)

        u1 = Database.get_user_by_email(USER1_EMAIL)
        u1_id = u1['id']

        # 3. Check initial profile state
        prof_get = self.client.get('/profile')
        self.assertEqual(prof_get.status_code, 200)
        initial_pct = calculate_profile_completion(u1_id)

        # 4. Fill in personal information form
        post_data = {
            'full_name': 'Dr. Alex Morgan',
            'phone': '+1 (555) 777-8888',
            'location': 'Seattle, WA',
            'preferred_location': 'Remote / Seattle',
            'gender': 'Female',
            'date_of_birth': '1995-04-12',
            'experience_years': '4',
            'career_goal': 'Principal AI Architect',
            'bio': 'Experienced machine learning specialist focusing on NLP and transformer systems.'
        }
        update_resp = self.client.post('/profile/update', data=post_data, follow_redirects=True)
        self.assertEqual(update_resp.status_code, 200)

        # 5. Verify entered details appear immediately in HTML UI
        self.assertIn(b'Dr. Alex Morgan', update_resp.data)
        self.assertIn(b'Seattle, WA', update_resp.data)
        self.assertIn(b'Principal AI Architect', update_resp.data)
        self.assertIn(b'+1 (555) 777-8888', update_resp.data)

        # 6. Verify percentage increased dynamically
        pct_after_personal = calculate_profile_completion(u1_id)
        self.assertGreater(pct_after_personal, initial_pct, "Profile completion must increase after filling personal info and career goal")
        self.assertIn(f"{pct_after_personal}%".encode('utf-8'), update_resp.data)

        # 7. Add education record
        edu_resp = self.client.post('/profile/education/add', data={
            'institution': 'University of Washington',
            'degree': 'Master of Science',
            'field_of_study': 'Computer Science',
            'start_year': '2020',
            'end_year': '2022',
            'grade': '3.9 GPA'
        }, follow_redirects=True)
        self.assertEqual(edu_resp.status_code, 200)
        self.assertIn(b'University of Washington', edu_resp.data)

        pct_after_edu = calculate_profile_completion(u1_id)
        self.assertGreater(pct_after_edu, pct_after_personal, "Completion percentage must increase after adding education")

        # 8. Add a skill record
        sk_row = Database.execute_query("SELECT id FROM skills LIMIT 1", fetchone=True)
        sk_id = sk_row['id']
        skill_resp = self.client.post('/profile/skills/add', data={
            'skill_id': str(sk_id),
            'skill_level': 'Advanced',
            'years_experience': '4'
        }, follow_redirects=True)
        self.assertEqual(skill_resp.status_code, 200)

        pct_after_skill = calculate_profile_completion(u1_id)
        self.assertGreater(pct_after_skill, pct_after_edu, "Completion percentage must increase after adding skills")

        # 9. Verify refresh does not lose values
        refresh_resp = self.client.get('/profile')
        self.assertEqual(refresh_resp.status_code, 200)
        self.assertIn(b'Dr. Alex Morgan', refresh_resp.data)
        self.assertIn(b'University of Washington', refresh_resp.data)
        self.assertIn(f"{pct_after_skill}%".encode('utf-8'), refresh_resp.data)

        # 10. Logout and Login again
        self.client.get('/logout', follow_redirects=True)
        relogin_resp = self.client.post('/login', data={
            'email': USER1_EMAIL,
            'password': TEST_PASSWORD
        }, follow_redirects=True)
        self.assertEqual(relogin_resp.status_code, 200)

        relogin_prof = self.client.get('/profile')
        self.assertIn(b'Dr. Alex Morgan', relogin_prof.data)
        self.assertIn(b'Principal AI Architect', relogin_prof.data)
        self.assertIn(f"{pct_after_skill}%".encode('utf-8'), relogin_prof.data)

        # 11. User Isolation: Register User 2 and verify User 2 does NOT see User 1 data
        self.client.get('/logout', follow_redirects=True)
        self.client.post('/register', data={
            'full_name': 'Profile Tester Two',
            'email': USER2_EMAIL,
            'password': TEST_PASSWORD,
            'confirm_password': TEST_PASSWORD,
            'phone': '9998887777'
        }, follow_redirects=True)

        self.client.post('/login', data={
            'email': USER2_EMAIL,
            'password': TEST_PASSWORD
        }, follow_redirects=True)

        user2_prof = self.client.get('/profile')
        self.assertNotIn(b'Dr. Alex Morgan', user2_prof.data)
        self.assertNotIn(b'University of Washington', user2_prof.data)
        self.assertNotIn(b'Principal AI Architect', user2_prof.data)


if __name__ == '__main__':
    unittest.main()
