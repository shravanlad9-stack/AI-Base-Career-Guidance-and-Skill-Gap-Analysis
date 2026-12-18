"""
tests/test_master_prompt_17_security.py

Master Prompt 17 — Security Verification Test Suite
Practical automated tests for:
  S01: Unauthorized profile access
  S02: Unauthorized resume access
  S03: Unauthorized skill-gap access
  S04: Unauthorized roadmap access & mutation
  S05: Invalid API input handling
  S06: SQL injection prevention
  S07: Invalid file upload rejection
  S08: Oversized file upload rejection
  S09: Malicious filename / path traversal prevention
  S10: Cross-user data isolation (skills & resume deletion)
  S11: Secret exposure prevention in HTTP responses
  S12: Authentication bypass prevention
"""

import os
import sys
import io
import unittest

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from app import create_app
from database.db import Database


class MasterPrompt17SecurityTests(unittest.TestCase):
    """Rigorous security test suite testing S01 through S12."""

    @classmethod
    def setUpClass(cls):
        cls.app = create_app()
        cls.app.config['TESTING'] = True
        cls.app.config['WTF_CSRF_ENABLED'] = False

        if Database.check_connection():
            Database.initialize_schema()

    def setUp(self):
        """Provide a completely isolated, unauthenticated client for each test."""
        self.client = self.app.test_client()

    def _create_test_user(self, user_id, email, username="test_sec_user"):
        """Helper to safely insert a test user satisfying foreign keys."""
        if Database.check_connection():
            Database.execute_query(
                "INSERT INTO users (id, username, email, password_hash, role) "
                "VALUES (%s, %s, %s, 'hash123', 'student') "
                "ON DUPLICATE KEY UPDATE username = VALUES(username)",
                (user_id, username, email),
                commit=True
            )

    def _delete_test_user(self, user_id):
        """Helper to clean up a test user and all cascading child records."""
        if Database.check_connection():
            Database.execute_query("DELETE FROM users WHERE id = %s", (user_id,), commit=True)

    def test_s01_unauthorized_profile_access(self):
        """S01: Unauthenticated request to /profile must redirect to /login."""
        resp = self.client.get('/profile', follow_redirects=False)
        self.assertEqual(resp.status_code, 302)
        self.assertIn('/login', resp.headers.get('Location', ''))

    def test_s02_unauthorized_resume_access(self):
        """S02: User B cannot access User A's resume records or extracted text."""
        if Database.check_connection():
            self._create_test_user(901, "victim901@sec.edu")
            self._create_test_user(902, "attacker902@sec.edu")

            res_id = Database.create_resume_record(
                user_id=901,
                original_filename="user901_confidential.pdf",
                stored_filename="user901_confidential.pdf",
                file_type="pdf",
                file_size=1024,
                processing_status="completed"
            )

            # Authenticate as User 902
            with self.client.session_transaction() as sess:
                sess['user_id'] = 902
                sess['user_name'] = 'User 902'
                sess['user_role'] = 'student'

            # User 902 tries to view User 901's resume via /resume/result/<id>
            resp = self.client.get(f'/resume/result/{res_id}', follow_redirects=False)
            self.assertEqual(resp.status_code, 302)
            self.assertIn('/resume', resp.headers.get('Location', ''))

            # User 902 tries to get User 901's resume via /api/resume/<id>
            api_resp = self.client.get(f'/api/resume/{res_id}')
            self.assertEqual(api_resp.status_code, 404)
            api_data = api_resp.get_json()
            self.assertFalse(api_data['success'])

            # Clean up
            self._delete_test_user(901)
            self._delete_test_user(902)

    def test_s03_unauthorized_skill_gap_access(self):
        """S03: Unauthenticated request to skill gap analysis must be blocked."""
        resp = self.client.get('/skill-gap/1', follow_redirects=False)
        self.assertEqual(resp.status_code, 302)
        self.assertIn('/login', resp.headers.get('Location', ''))

    def test_s04_unauthorized_roadmap_access_and_mutation(self):
        """S04: Unauthenticated access blocked; cross-user milestone update rejected."""
        resp = self.client.get('/roadmap/1', follow_redirects=False)
        self.assertEqual(resp.status_code, 302)
        self.assertIn('/login', resp.headers.get('Location', ''))

        if Database.check_connection():
            self._create_test_user(881, "user881@sec.edu")
            self._create_test_user(882, "user882@sec.edu")

            Database.execute_query(
                "INSERT INTO roadmaps (id, user_id, career_id, title) VALUES (881, 881, 1, 'Roadmap A') "
                "ON DUPLICATE KEY UPDATE title = 'Roadmap A'",
                commit=True
            )
            Database.execute_query(
                "INSERT INTO roadmap_nodes (id, roadmap_id, skill_id, step_number, phase_name, target_level, status) "
                "VALUES (8810, 881, 1, 1, 'Stage 1', 'Intermediate', 'Not Started') "
                "ON DUPLICATE KEY UPDATE status = 'Not Started'",
                commit=True
            )

            with self.client.session_transaction() as sess:
                sess['user_id'] = 882
                sess['user_name'] = 'User B'
                sess['user_role'] = 'student'

            mutate_resp = self.client.post(
                '/learning-roadmap/8810/progress',
                json={'status': 'Completed'}
            )
            self.assertEqual(mutate_resp.status_code, 403)
            data = mutate_resp.get_json()
            self.assertIn('not owned by current user', data.get('error', ''))

            # Clean up
            self._delete_test_user(881)
            self._delete_test_user(882)

    def test_s05_invalid_api_input_handling(self):
        """S05: APIs handle invalid payloads gracefully without 500 crashes."""
        with self.client.session_transaction() as sess:
            sess['user_id'] = 1
            sess['user_name'] = 'Test User'

        resp = self.client.post('/api/normalize-skills', json={'skills': 'not_an_array'})
        self.assertEqual(resp.status_code, 400)
        data = resp.get_json()
        self.assertFalse(data['success'])

        resp_career = self.client.get('/career/9999999', follow_redirects=False)
        self.assertIn(resp_career.status_code, [302, 404])

    def test_s06_sql_injection_prevention(self):
        """S06: SQL injection vectors in query strings and forms are safely neutralized."""
        sql_payload = "' OR '1'='1' -- "

        resp = self.client.get(f'/careers?q={sql_payload}')
        self.assertEqual(resp.status_code, 200)

        login_resp = self.client.post('/login', data={
            'email': sql_payload,
            'password': "' OR '1'='1"
        }, follow_redirects=True)
        self.assertEqual(login_resp.status_code, 200)
        self.assertIn(b'Invalid email or password', login_resp.data)

    def test_s07_invalid_file_upload_rejection(self):
        """S07: Disallowed file extensions (e.g. .exe, .py, .sh) are rejected."""
        with self.client.session_transaction() as sess:
            sess['user_id'] = 1
            sess['user_name'] = 'Test User'

        fake_exe = io.BytesIO(b'MZ\x90\x00\x03\x00\x00\x00')
        resp = self.client.post(
            '/resume/upload',
            data={'resume_file': (fake_exe, 'malicious_script.exe')},
            content_type='multipart/form-data',
            headers={'Accept': 'application/json'}
        )
        self.assertEqual(resp.status_code, 400)
        data = resp.get_json()
        self.assertFalse(data['success'])
        self.assertIn('PDF or DOCX', data['error'])

    def test_s08_oversized_file_upload_rejection(self):
        """S08: Files exceeding MAX_FILE_SIZE (5 MB) are rejected before extraction."""
        with self.client.session_transaction() as sess:
            sess['user_id'] = 1
            sess['user_name'] = 'Test User'

        oversized = io.BytesIO(b'%PDF-1.4\n' + (b'A' * (6 * 1024 * 1024)))
        resp = self.client.post(
            '/resume/upload',
            data={'resume_file': (oversized, 'oversized_document.pdf')},
            content_type='multipart/form-data',
            headers={'Accept': 'application/json'}
        )
        self.assertEqual(resp.status_code, 400)
        data = resp.get_json()
        self.assertFalse(data['success'])
        self.assertIn('Maximum size is 5 MB', data['error'])

    def test_s09_path_traversal_prevention(self):
        """S09: Filenames containing path traversal tokens are sanitized."""
        with self.client.session_transaction() as sess:
            sess['user_id'] = 1
            sess['user_name'] = 'Test User'

        pdf_content = b"%PDF-1.4\n1 0 obj\n<< /Type /Catalog >>\nendobj\ntrailer\n<< /Root 1 0 R >>\n%%EOF"
        traversal_name = "../../../../etc/passwd.pdf"
        resp = self.client.post(
            '/resume/upload',
            data={'resume_file': (io.BytesIO(pdf_content), traversal_name)},
            content_type='multipart/form-data',
            headers={'Accept': 'application/json'}
        )
        self.assertFalse(os.path.exists(os.path.join(BASE_DIR, 'etc', 'passwd.pdf')))
        self.assertFalse(os.path.exists('/etc/passwd.pdf'))

    def test_s10_cross_user_data_isolation(self):
        """S10: User B cannot delete User A's profile skill or resume records."""
        if Database.check_connection():
            self._create_test_user(771, "victim771@sec.edu")
            self._create_test_user(772, "attacker772@sec.edu")

            skill_id = Database.execute_query(
                "INSERT INTO user_skills (user_id, skill_id, skill_level, years_experience, source) "
                "VALUES (771, 1, 'Expert', 5, 'Profile')",
                commit=True
            )

            with self.client.session_transaction() as sess:
                sess['user_id'] = 772
                sess['user_name'] = 'Attacker User 772'
                sess['user_role'] = 'student'

            self.client.post(f'/profile/skills/delete/{skill_id}')

            check = Database.execute_query("SELECT id FROM user_skills WHERE id = %s", (skill_id,), fetchone=True)
            self.assertIsNotNone(check, "Cross-user skill deletion was not prevented!")

            self._delete_test_user(771)
            self._delete_test_user(772)

    def test_s11_secret_exposure_prevention(self):
        """S11: Sensitive database credentials and secret keys are never exposed in responses."""
        resp_health = self.client.get('/health')
        health_text = resp_health.data.decode('utf-8')
        self.assertNotIn('DB_PASSWORD', health_text)
        self.assertNotIn('SECRET_KEY', health_text)
        self.assertNotIn('Shravan@17', health_text)

        resp_careers = self.client.get('/api/careers')
        careers_text = resp_careers.data.decode('utf-8')
        self.assertNotIn('DB_PASSWORD', careers_text)
        self.assertNotIn('Shravan@17', careers_text)

    def test_s12_authentication_bypass_prevention(self):
        """S12: Protected endpoints consistently block unauthenticated sessions."""
        protected_endpoints = [
            ('/dashboard', 302),
            ('/admin/dashboard', 302),
            ('/career/recommendation-history', 302),
            ('/resume', 302),
            ('/profile/api', 302),
        ]
        for endpoint, expected_status in protected_endpoints:
            with self.subTest(endpoint=endpoint):
                resp = self.client.get(endpoint, follow_redirects=False)
                self.assertEqual(resp.status_code, expected_status)
                self.assertIn('/login', resp.headers.get('Location', ''))


if __name__ == '__main__':
    unittest.main()
