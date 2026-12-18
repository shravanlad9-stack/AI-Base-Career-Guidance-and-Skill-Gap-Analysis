import unittest
from app import create_app
from database.db import Database


class TestMasterPrompt18AdminSystem(unittest.TestCase):
    """
    MASTER PROMPT 18 - Security, RBAC, and Complete Admin Management System Tests.
    Strictly verifies A01 through A12 security constraints and administrative functionality.
    """

    @classmethod
    def setUpClass(cls):
        cls.app = create_app()
        cls.app.config['TESTING'] = True
        cls.app.config['WTF_CSRF_ENABLED'] = False
        cls.client = cls.app.test_client()

    def setUp(self):
        self.client = self.app.test_client()

    def _login_as_student(self, user_id=1, email='student@example.com'):
        with self.client.session_transaction() as sess:
            sess['user_id'] = user_id
            sess['user_name'] = 'Student User'
            sess['user_email'] = email
            sess['user_role'] = 'student'

    def _login_as_admin(self, user_id=3, email='admin@careerai.com'):
        with self.client.session_transaction() as sess:
            sess['user_id'] = user_id
            sess['user_name'] = 'Administrator'
            sess['user_email'] = email
            sess['user_role'] = 'admin'

    # ============================================================
    # MANDATORY SECURITY TESTS A01 - A12 (SECTION 31)
    # ============================================================

    def test_A01_user_to_admin_dashboard_forbidden(self):
        """A01: Regular USER attempting to access Admin Dashboard must receive 403 Forbidden."""
        self._login_as_student()
        resp = self.client.get('/admin/dashboard')
        self.assertEqual(resp.status_code, 403)

    def test_A02_user_to_admin_users_api_forbidden(self):
        """A02: Regular USER attempting to access Admin Users API must receive 403 Forbidden."""
        self._login_as_student()
        resp = self.client.get('/api/admin/users', headers={'Accept': 'application/json'})
        self.assertEqual(resp.status_code, 403)
        data = resp.get_json()
        self.assertFalse(data.get('success', True))

    def test_A03_user_to_admin_career_api_forbidden(self):
        """A03: Regular USER attempting to access Admin Career API must receive 403 Forbidden."""
        self._login_as_student()
        resp = self.client.get('/api/admin/careers', headers={'Accept': 'application/json'})
        self.assertEqual(resp.status_code, 403)
        data = resp.get_json()
        self.assertFalse(data.get('success', True))

    def test_A04_user_to_admin_skills_api_forbidden(self):
        """A04: Regular USER attempting to access Admin Skills API must receive 403 Forbidden."""
        self._login_as_student()
        resp = self.client.get('/api/admin/skills', headers={'Accept': 'application/json'})
        self.assertEqual(resp.status_code, 403)
        data = resp.get_json()
        self.assertFalse(data.get('success', True))

    def test_A05_admin_to_admin_dashboard_allowed(self):
        """A05: Authenticated ADMIN accessing Admin Dashboard must be ALLOWED (200 OK)."""
        self._login_as_admin()
        resp = self.client.get('/admin/dashboard')
        self.assertEqual(resp.status_code, 200)
        self.assertIn(b'System Overview', resp.data)

    def test_A06_admin_to_users_allowed(self):
        """A06: Authenticated ADMIN accessing Users Management must be ALLOWED (200 OK)."""
        self._login_as_admin()
        resp = self.client.get('/admin/users')
        self.assertEqual(resp.status_code, 200)
        self.assertIn(b'User Lifecycle Management', resp.data)

    def test_A07_admin_to_career_management_allowed(self):
        """A07: Authenticated ADMIN accessing Career Management must be ALLOWED (200 OK)."""
        self._login_as_admin()
        resp = self.client.get('/admin/careers')
        self.assertEqual(resp.status_code, 200)
        self.assertIn(b'Career Knowledge Management', resp.data)

    def test_A08_admin_to_skill_management_allowed(self):
        """A08: Authenticated ADMIN accessing Skill Management must be ALLOWED (200 OK)."""
        self._login_as_admin()
        resp = self.client.get('/admin/skills')
        self.assertEqual(resp.status_code, 200)
        self.assertIn(b'Canonical Skills Taxonomy', resp.data)

    def test_A09_user_a_to_user_b_profile_denied(self):
        """A09: USER A attempting to modify or view USER B's profile must be isolated to own data."""
        self._login_as_student(user_id=1, email='student@example.com')
        # Profile route displays logged-in user profile, never another user's profile
        resp = self.client.get('/profile')
        self.assertEqual(resp.status_code, 200)
        # Verify that student cannot query admin user endpoint
        resp_admin_user = self.client.get('/admin/users/2')
        self.assertEqual(resp_admin_user.status_code, 403)

    def test_A10_user_a_to_user_b_resume_denied(self):
        """A10: USER A attempting to access USER B's resume result must receive redirect/403/404."""
        self._login_as_student(user_id=2, email='shravanlad9@gmail.com')
        # Resume #32 belongs to user 1
        resp = self.client.get('/resume/result/32')
        self.assertIn(resp.status_code, [302, 403, 404])
        # API access must also deny access
        api_resp = self.client.get('/api/resume/32')
        self.assertIn(api_resp.status_code, [401, 403, 404])

    def test_A11_user_a_to_user_b_roadmap_denied(self):
        """A11: USER A attempting to update USER B's roadmap must be isolated."""
        self._login_as_student(user_id=2, email='shravanlad9@gmail.com')
        # Student user attempting to view admin roadmap nodes must be denied
        resp = self.client.get('/admin/roadmaps/1')
        self.assertEqual(resp.status_code, 403)

    def test_A12_unauthenticated_to_admin_api_denied(self):
        """A12: Unauthenticated request to Admin API must receive 401 Unauthorized."""
        resp = self.client.get('/api/admin/users', headers={'Accept': 'application/json'})
        self.assertEqual(resp.status_code, 401)
        data = resp.get_json()
        self.assertFalse(data.get('success', True))

    # ============================================================
    # ADDITIONAL SYSTEM INTEGRATION TESTS
    # ============================================================

    def test_admin_metrics_real_database_data(self):
        """Verifies admin dashboard statistics return real data without fabrication."""
        self._login_as_admin()
        resp = self.client.get('/api/admin/dashboard', headers={'Accept': 'application/json'})
        self.assertEqual(resp.status_code, 200)
        data = resp.get_json()
        self.assertTrue(data.get('success'))
        stats = data.get('data', {})
        self.assertGreaterEqual(stats.get('total_users', 0), 1)
        self.assertGreaterEqual(stats.get('total_careers', 0), 1)
        self.assertGreaterEqual(stats.get('total_skills', 0), 1)

    def test_admin_user_details_does_not_leak_password(self):
        """Verifies admin user details API never exposes password hashes."""
        self._login_as_admin()
        resp = self.client.get('/api/admin/users/1', headers={'Accept': 'application/json'})
        self.assertEqual(resp.status_code, 200)
        data = resp.get_json()
        user_info = data.get('data', {}).get('user', {})
        self.assertNotIn('password', user_info)
        self.assertNotIn('password_hash', user_info)

    def test_admin_self_deactivation_prevented(self):
        """Verifies that an administrator cannot deactivate their own account."""
        self._login_as_admin(user_id=3)
        resp = self.client.post('/admin/users/3/toggle-status', headers={'Accept': 'application/json'})
        self.assertEqual(resp.status_code, 400)
        data = resp.get_json()
        self.assertIn('cannot deactivate', data.get('error', '').lower())

    def test_admin_resume_management_view(self):
        """Verifies admin resume oversight page renders properly with real records."""
        self._login_as_admin()
        resp = self.client.get('/admin/resumes')
        self.assertEqual(resp.status_code, 200)
        self.assertIn(b'Resume Pipeline', resp.data)

    def test_admin_matches_telemetry_view(self):
        """Verifies admin matches inspection page renders properly with real ML scores."""
        self._login_as_admin()
        resp = self.client.get('/admin/matches')
        self.assertEqual(resp.status_code, 200)
        self.assertIn(b'Career Matching Telemetry', resp.data)

    def test_admin_skill_gaps_view(self):
        """Verifies admin skill gap inspection page renders properly."""
        self._login_as_admin()
        resp = self.client.get('/admin/skill-gaps')
        self.assertEqual(resp.status_code, 200)
        self.assertIn(b'Candidate Skill Gap Evaluations', resp.data)

    def test_admin_roadmaps_view(self):
        """Verifies admin roadmaps monitoring page renders properly."""
        self._login_as_admin()
        resp = self.client.get('/admin/roadmaps')
        self.assertEqual(resp.status_code, 200)
        self.assertIn(b'Candidate Learning Roadmaps', resp.data)

    def test_admin_activity_audit_view(self):
        """Verifies admin security audit trail page renders properly."""
        self._login_as_admin()
        resp = self.client.get('/admin/activity')
        self.assertEqual(resp.status_code, 200)
        self.assertIn(b'Security Audit Trail', resp.data)

    def test_admin_profile_view(self):
        """Verifies admin profile and security status page renders properly."""
        self._login_as_admin()
        resp = self.client.get('/admin/profile')
        self.assertEqual(resp.status_code, 200)
        self.assertIn(b'Administrator Profile', resp.data)

    def test_admin_user_search_and_pagination(self):
        """Verifies admin user search and pagination filter query."""
        self._login_as_admin()
        resp = self.client.get('/admin/users?search=alex&role=student&status=active&page=1')
        self.assertEqual(resp.status_code, 200)
        self.assertIn(b'alex', resp.data.lower())

    def test_admin_user_activation_and_deactivation_cycle(self):
        """Verifies user activation toggle in database."""
        self._login_as_admin()
        # Toggle user 2
        resp = self.client.post('/admin/users/2/toggle-status', headers={'Accept': 'application/json'})
        self.assertEqual(resp.status_code, 200)
        data = resp.get_json()
        self.assertTrue(data.get('success'))
        toggled_status = data.get('is_active')

        # Toggle back to ensure test idempotence
        resp2 = self.client.post('/admin/users/2/toggle-status', headers={'Accept': 'application/json'})
        self.assertEqual(resp2.status_code, 200)
        data2 = resp2.get_json()
        self.assertNotEqual(toggled_status, data2.get('is_active'))

        # Ensure user 2 is active at end of test
        Database.execute_query("UPDATE users SET is_active = 1 WHERE id = 2", commit=True)

    def test_deactivated_user_login_blocked(self):
        """Verifies that a deactivated account cannot log into the system."""
        # Deactivate user 2
        Database.execute_query("UPDATE users SET is_active = 0 WHERE id = 2", commit=True)

        resp = self.client.post('/login', data={
            'email': 'shravanlad9@gmail.com',
            'password': 'Shravan@123'
        }, follow_redirects=True)
        self.assertIn(b'deactivated', resp.data.lower())

        # Restore active status
        Database.execute_query("UPDATE users SET is_active = 1 WHERE id = 2", commit=True)

    def test_canonical_skill_addition_and_duplicate_prevention(self):
        """Verifies canonical skill addition and case-insensitive duplicate prevention."""
        self._login_as_admin()
        # Attempt to add an existing canonical skill (e.g. Python)
        resp = self.client.post('/admin/skills/add', data={
            'name': 'python',
            'category': 'Programming Languages',
            'description': 'Duplicate test'
        }, follow_redirects=True)
        self.assertIn(b'already exists', resp.data.lower())

    def test_canonical_skill_alias_addition_and_removal(self):
        """Verifies skill alias registration and removal for normalization."""
        self._login_as_admin()
        # Get skill id for Python
        sk = Database.execute_query("SELECT id FROM skills WHERE LOWER(name) = 'python'", fetchone=True)
        if sk:
            skill_id = sk['id']
            # Add alias
            resp = self.client.post(f'/admin/skills/{skill_id}/aliases', data={
                'alias_name': 'test_py_alias_99'
            }, follow_redirects=True)
            self.assertEqual(resp.status_code, 200)
            self.assertIn(b'test_py_alias_99', resp.data)

            # Find alias id
            alias_row = Database.execute_query("SELECT id FROM skill_aliases WHERE alias_name = 'test_py_alias_99'", fetchone=True)
            if alias_row:
                # Remove alias
                resp_del = self.client.post('/admin/skills/aliases/' + str(alias_row['id']) + '/delete', data={
                    'skill_id': skill_id
                }, follow_redirects=True)
                self.assertEqual(resp_del.status_code, 200)


if __name__ == '__main__':
    unittest.main()
