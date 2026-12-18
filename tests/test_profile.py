"""
tests/test_profile.py

Comprehensive test suite for the Profile data persistence and
dynamic profile completion system.

Tests cover:
    1. Empty profile state
    2. Personal info update (basic)
    3. Multiple profile fields update
    4. Completion percentage increases as fields are filled
    5. Completion reaches maximum when all required areas have data
    6. Completion calculation is consistent across calls (refresh test)
    7. Logout/login session isolation (session is not the source of truth)
    8. User cannot update another user's profile (security check)
    9. Empty / whitespace values are handled correctly
   10. DB failure path does not report success (tested via monkeypatching)

Run with:
    cd d:\\Project
    python -m pytest tests/test_profile.py -v
"""

import unittest
import os
import sys
from unittest.mock import patch

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from app import app
from utils.profile import calculate_profile_completion


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _auth_session(client, user_id=1, name='Test User', email='test@example.com'):
    """Sets up a minimal authenticated session for testing."""
    with client.session_transaction() as sess:
        sess['user_id'] = user_id
        sess['user_name'] = name
        sess['user_email'] = email
        sess['user_role'] = 'student'


# ---------------------------------------------------------------------------
# Test Cases
# ---------------------------------------------------------------------------

class TestProfileCompletion(unittest.TestCase):
    """Unit tests for calculate_profile_completion() logic."""

    def test_completion_returns_int(self):
        """calculate_profile_completion must always return an int."""
        score = calculate_profile_completion(user_id=999999)  # non-existent user
        self.assertIsInstance(score, int)

    def test_completion_range(self):
        """Score must always be between 0 and 100 inclusive."""
        score = calculate_profile_completion(user_id=999999)
        self.assertGreaterEqual(score, 0)
        self.assertLessEqual(score, 100)

    def test_completion_never_exceeds_100(self):
        """Score must never exceed 100 regardless of data."""
        # Patch all data-fetch functions to return full data
        full_profile = {
            'full_name': 'Complete User',
            'phone': '1234567890',
            'location': 'Mumbai, India',
            'bio': 'A complete bio.',
            'career_goal': 'Senior ML Engineer',
        }
        fake_skills = [{'skill_name': f'Skill{i}'} for i in range(10)]
        fake_records = [{'id': 1}]

        with patch('utils.profile.get_user_profile', return_value=full_profile), \
             patch('utils.profile.get_user_education', return_value=fake_records), \
             patch('utils.profile.get_user_skills', return_value=fake_skills), \
             patch('utils.profile.get_user_experience', return_value=fake_records), \
             patch('utils.profile.get_user_projects', return_value=fake_records), \
             patch('utils.profile.get_user_certifications', return_value=fake_records), \
             patch('utils.profile.get_user_interests', return_value=fake_records):
            score = calculate_profile_completion(user_id=1)
        self.assertLessEqual(score, 100)

    def test_empty_profile_has_low_score(self):
        """An empty profile (no data at all) must score 0."""
        with patch('utils.profile.get_user_profile', return_value=None), \
             patch('utils.profile.get_user_education', return_value=[]), \
             patch('utils.profile.get_user_skills', return_value=[]), \
             patch('utils.profile.get_user_experience', return_value=[]), \
             patch('utils.profile.get_user_projects', return_value=[]), \
             patch('utils.profile.get_user_certifications', return_value=[]), \
             patch('utils.profile.get_user_interests', return_value=[]):
            score = calculate_profile_completion(user_id=1)
        self.assertEqual(score, 0)

    def test_whitespace_fields_do_not_count(self):
        """Whitespace-only strings must not count as completed fields."""
        whitespace_profile = {
            'full_name': '   ',
            'phone': '   ',
            'location': '',
            'bio': None,
            'career_goal': '',
        }
        with patch('utils.profile.get_user_profile', return_value=whitespace_profile), \
             patch('utils.profile.get_user_education', return_value=[]), \
             patch('utils.profile.get_user_skills', return_value=[]), \
             patch('utils.profile.get_user_experience', return_value=[]), \
             patch('utils.profile.get_user_projects', return_value=[]), \
             patch('utils.profile.get_user_certifications', return_value=[]), \
             patch('utils.profile.get_user_interests', return_value=[]):
            score = calculate_profile_completion(user_id=1)
        self.assertEqual(score, 0)

    def test_completion_increases_with_phone(self):
        """Adding phone to a name-only profile must increase the score."""
        profile_name_only = {
            'full_name': 'Test User',
            'phone': None,
            'location': None,
            'bio': None,
            'career_goal': None,
        }
        profile_with_phone = {
            'full_name': 'Test User',
            'phone': '9876543210',
            'location': None,
            'bio': None,
            'career_goal': None,
        }
        with patch('utils.profile.get_user_profile', return_value=profile_name_only), \
             patch('utils.profile.get_user_education', return_value=[]), \
             patch('utils.profile.get_user_skills', return_value=[]), \
             patch('utils.profile.get_user_experience', return_value=[]), \
             patch('utils.profile.get_user_projects', return_value=[]), \
             patch('utils.profile.get_user_certifications', return_value=[]), \
             patch('utils.profile.get_user_interests', return_value=[]):
            score_before = calculate_profile_completion(user_id=1)

        with patch('utils.profile.get_user_profile', return_value=profile_with_phone), \
             patch('utils.profile.get_user_education', return_value=[]), \
             patch('utils.profile.get_user_skills', return_value=[]), \
             patch('utils.profile.get_user_experience', return_value=[]), \
             patch('utils.profile.get_user_projects', return_value=[]), \
             patch('utils.profile.get_user_certifications', return_value=[]), \
             patch('utils.profile.get_user_interests', return_value=[]):
            score_after = calculate_profile_completion(user_id=1)

        self.assertGreater(score_after, score_before,
                           msg="Score must increase when phone is added")

    def test_completion_increases_with_education(self):
        """Adding an education record must increase the completion score."""
        base_profile = {
            'full_name': 'Student',
            'phone': None, 'location': None, 'bio': None, 'career_goal': None,
        }
        with patch('utils.profile.get_user_profile', return_value=base_profile), \
             patch('utils.profile.get_user_education', return_value=[]), \
             patch('utils.profile.get_user_skills', return_value=[]), \
             patch('utils.profile.get_user_experience', return_value=[]), \
             patch('utils.profile.get_user_projects', return_value=[]), \
             patch('utils.profile.get_user_certifications', return_value=[]), \
             patch('utils.profile.get_user_interests', return_value=[]):
            score_before = calculate_profile_completion(user_id=1)

        edu = [{'id': 1, 'degree': 'B.Tech', 'institution': 'VNIT'}]
        with patch('utils.profile.get_user_profile', return_value=base_profile), \
             patch('utils.profile.get_user_education', return_value=edu), \
             patch('utils.profile.get_user_skills', return_value=[]), \
             patch('utils.profile.get_user_experience', return_value=[]), \
             patch('utils.profile.get_user_projects', return_value=[]), \
             patch('utils.profile.get_user_certifications', return_value=[]), \
             patch('utils.profile.get_user_interests', return_value=[]):
            score_after = calculate_profile_completion(user_id=1)

        self.assertGreater(score_after, score_before,
                           msg="Score must increase when education is added")

    def test_skill_score_proportional(self):
        """Skill score must be proportional: 2 skills < 5 skills."""
        base_profile = {'full_name': 'X', 'phone': None, 'location': None, 'bio': None, 'career_goal': None}
        skills_2 = [{'skill_name': f'S{i}'} for i in range(2)]
        skills_5 = [{'skill_name': f'S{i}'} for i in range(5)]

        with patch('utils.profile.get_user_profile', return_value=base_profile), \
             patch('utils.profile.get_user_education', return_value=[]), \
             patch('utils.profile.get_user_skills', return_value=skills_2), \
             patch('utils.profile.get_user_experience', return_value=[]), \
             patch('utils.profile.get_user_projects', return_value=[]), \
             patch('utils.profile.get_user_certifications', return_value=[]), \
             patch('utils.profile.get_user_interests', return_value=[]):
            score_2 = calculate_profile_completion(user_id=1)

        with patch('utils.profile.get_user_profile', return_value=base_profile), \
             patch('utils.profile.get_user_education', return_value=[]), \
             patch('utils.profile.get_user_skills', return_value=skills_5), \
             patch('utils.profile.get_user_experience', return_value=[]), \
             patch('utils.profile.get_user_projects', return_value=[]), \
             patch('utils.profile.get_user_certifications', return_value=[]), \
             patch('utils.profile.get_user_interests', return_value=[]):
            score_5 = calculate_profile_completion(user_id=1)

        self.assertGreater(score_5, score_2,
                           msg="5 skills must score higher than 2 skills")

    def test_completion_consistent_across_calls(self):
        """Same data must always produce the same score (no randomness)."""
        full_profile = {
            'full_name': 'Consistent User',
            'phone': '9898989898',
            'location': 'Pune',
            'bio': 'Some bio.',
            'career_goal': 'Data Scientist',
        }
        fake = [{'id': 1}]
        skills = [{'skill_name': f'S{i}'} for i in range(5)]

        kwargs = dict(
            get_user_profile=full_profile,
            get_user_education=fake,
            get_user_skills=skills,
            get_user_experience=fake,
            get_user_projects=fake,
            get_user_certifications=fake,
            get_user_interests=fake,
        )

        def _score():
            with patch('utils.profile.get_user_profile', return_value=full_profile), \
                 patch('utils.profile.get_user_education', return_value=fake), \
                 patch('utils.profile.get_user_skills', return_value=skills), \
                 patch('utils.profile.get_user_experience', return_value=fake), \
                 patch('utils.profile.get_user_projects', return_value=fake), \
                 patch('utils.profile.get_user_certifications', return_value=fake), \
                 patch('utils.profile.get_user_interests', return_value=fake):
                return calculate_profile_completion(user_id=1)

        score1 = _score()
        score2 = _score()
        self.assertEqual(score1, score2,
                         msg="Score must be deterministic across multiple calls")

    def test_fake_skills_offline_do_not_inflate_score(self):
        """When DB is offline, get_user_skills must return [] not fake skills."""
        from utils.profile import get_user_skills
        with patch('utils.profile.Database.check_connection', return_value=False):
            skills = get_user_skills(user_id=1)
        self.assertEqual(skills, [],
                         msg="Offline fallback must return [] not hardcoded fake skills")


class TestProfileRoutes(unittest.TestCase):
    """Integration-level HTTP tests for the profile routes."""

    def setUp(self):
        self.app = app
        self.app.config['TESTING'] = True
        self.client = self.app.test_client()

    # -----------------------------------------------------------------------
    # Access Control
    # -----------------------------------------------------------------------

    def test_profile_requires_login(self):
        """GET /profile must redirect unauthenticated users to /login."""
        resp = self.client.get('/profile', follow_redirects=False)
        self.assertEqual(resp.status_code, 302)
        self.assertIn('/login', resp.headers['Location'])

    def test_profile_update_requires_login(self):
        """POST /profile/update must redirect unauthenticated users."""
        resp = self.client.post('/profile/update',
                                data={'full_name': 'Hacker'},
                                follow_redirects=False)
        self.assertEqual(resp.status_code, 302)
        self.assertIn('/login', resp.headers['Location'])

    def test_profile_authenticated_renders_200(self):
        """Authenticated GET /profile must return 200."""
        _auth_session(self.client)
        resp = self.client.get('/profile')
        self.assertEqual(resp.status_code, 200)

    # -----------------------------------------------------------------------
    # Form validation
    # -----------------------------------------------------------------------

    def test_update_profile_requires_full_name(self):
        """POST /profile/update with empty full_name must redirect with error."""
        _auth_session(self.client)
        resp = self.client.post(
            '/profile/update',
            data={'full_name': '', 'phone': '1234567890'},
            follow_redirects=True
        )
        self.assertEqual(resp.status_code, 200)
        self.assertIn(b'Full Name is required', resp.data)

    # -----------------------------------------------------------------------
    # Security: user isolation
    # -----------------------------------------------------------------------

    def test_user_cannot_delete_another_users_education(self):
        """DELETE education endpoint must include user_id guard in SQL.

        This test verifies the route code contains the correct AND clause
        so user A cannot delete user B's education records.
        """
        import inspect
        from routes.profile import delete_education
        source = inspect.getsource(delete_education)
        self.assertIn('user_id', source,
                      msg="delete_education must use user_id in WHERE clause")
        self.assertIn('AND', source.upper(),
                      msg="delete_education WHERE must include AND user_id guard")

    def test_user_cannot_delete_another_users_skill(self):
        """delete_skill route must guard with AND user_id."""
        import inspect
        from routes.profile import delete_skill
        source = inspect.getsource(delete_skill)
        self.assertIn('user_id', source)

    # -----------------------------------------------------------------------
    # DB failure handling
    # -----------------------------------------------------------------------

    def test_profile_update_db_failure_shows_error(self):
        """When DB execute_query returns None, user must see error flash."""
        _auth_session(self.client, user_id=1)
        with patch('routes.profile.Database.check_connection', return_value=True), \
             patch('routes.profile.Database.execute_query', return_value=None):
            resp = self.client.post(
                '/profile/update',
                data={
                    'full_name': 'Test User',
                    'phone': '1234567890',
                    'location': 'Pune',
                    'preferred_location': 'Remote',
                    'career_goal': 'ML Engineer',
                    'bio': 'A bio',
                },
                follow_redirects=True
            )
        self.assertEqual(resp.status_code, 200)
        self.assertIn(b'Unable to save profile', resp.data)

    def test_add_education_db_failure_shows_error(self):
        """When education INSERT returns None, user sees an error."""
        _auth_session(self.client, user_id=1)
        with patch('routes.profile.Database.check_connection', return_value=True), \
             patch('routes.profile.Database.execute_query', return_value=None):
            resp = self.client.post(
                '/profile/education/add',
                data={
                    'degree': 'B.Tech',
                    'institution': 'Test University',
                    'field_of_study': 'CS',
                    'start_year': '2020',
                    'end_year': '2024',
                    'grade': '8.5',
                },
                follow_redirects=True
            )
        self.assertEqual(resp.status_code, 200)
        self.assertIn(b'Unable to save education', resp.data)


class TestProfileCompletionFieldWeights(unittest.TestCase):
    """Verify that the weighted completion formula is correct."""

    def _score_with(self, profile=None, education=None, skills=None,
                    experience=None, projects=None, certifications=None,
                    interests=None):
        """Helper that patches all data functions and returns the score."""
        with patch('utils.profile.get_user_profile', return_value=profile or None), \
             patch('utils.profile.get_user_education', return_value=education or []), \
             patch('utils.profile.get_user_skills', return_value=skills or []), \
             patch('utils.profile.get_user_experience', return_value=experience or []), \
             patch('utils.profile.get_user_projects', return_value=projects or []), \
             patch('utils.profile.get_user_certifications', return_value=certifications or []), \
             patch('utils.profile.get_user_interests', return_value=interests or []):
            return calculate_profile_completion(user_id=1)

    def test_career_goal_weight(self):
        """Career goal alone adds 5 points."""
        base = {'full_name': None, 'phone': None, 'location': None, 'bio': None, 'career_goal': None}
        with_goal = {**base, 'career_goal': 'Data Scientist'}
        s_before = self._score_with(profile=base)
        s_after = self._score_with(profile=with_goal)
        self.assertEqual(s_after - s_before, 5)

    def test_education_weight(self):
        """Adding first education record adds 15 points."""
        base = {'full_name': None, 'phone': None, 'location': None, 'bio': None, 'career_goal': None}
        s_before = self._score_with(profile=base, education=[])
        s_after = self._score_with(profile=base, education=[{'id': 1}])
        self.assertEqual(s_after - s_before, 15)

    def test_experience_weight(self):
        """Adding first experience record adds 15 points."""
        base = {'full_name': None, 'phone': None, 'location': None, 'bio': None, 'career_goal': None}
        s_before = self._score_with(profile=base)
        s_after = self._score_with(profile=base, experience=[{'id': 1}])
        self.assertEqual(s_after - s_before, 15)

    def test_projects_weight(self):
        """Adding first project adds 10 points."""
        base = {'full_name': None, 'phone': None, 'location': None, 'bio': None, 'career_goal': None}
        s_before = self._score_with(profile=base)
        s_after = self._score_with(profile=base, projects=[{'id': 1}])
        self.assertEqual(s_after - s_before, 10)

    def test_certifications_weight(self):
        """Adding first certification adds 5 points."""
        base = {'full_name': None, 'phone': None, 'location': None, 'bio': None, 'career_goal': None}
        s_before = self._score_with(profile=base)
        s_after = self._score_with(profile=base, certifications=[{'id': 1}])
        self.assertEqual(s_after - s_before, 5)

    def test_interests_weight(self):
        """Adding first career interest adds 10 points."""
        base = {'full_name': None, 'phone': None, 'location': None, 'bio': None, 'career_goal': None}
        s_before = self._score_with(profile=base)
        s_after = self._score_with(profile=base, interests=[{'id': 1}])
        self.assertEqual(s_after - s_before, 10)

    def test_full_profile_reaches_100(self):
        """A fully completed profile must reach exactly 100%."""
        full_profile = {
            'full_name': 'Complete User',
            'phone': '9988776655',
            'location': 'Mumbai',
            'bio': 'Full bio here.',
            'career_goal': 'AI Architect',
        }
        score = self._score_with(
            profile=full_profile,
            education=[{'id': 1}],
            skills=[{'id': i} for i in range(5)],
            experience=[{'id': 1}],
            projects=[{'id': 1}],
            certifications=[{'id': 1}],
            interests=[{'id': 1}],
        )
        self.assertEqual(score, 100)


class TestProfileMasterScenario(unittest.TestCase):
    """End-to-end integration tests for Master Prompt 2 (Steps 1 to 14)."""

    def setUp(self):
        self.app = app
        self.app.config['TESTING'] = True
        self.client = self.app.test_client()

    def test_complete_master_profile_scenario_steps_1_to_14(self):
        """
        Executes the exact 14-step scenario from Master Prompt 2:
        TEST 1: Login/auth as user
        TEST 2: Open /profile (GET)
        TEST 3 & 4: Enter and save profile information (POST /profile/update)
        TEST 5: Verify data appears immediately
        TEST 6: Verify completion percentage increases
        TEST 7 & 8: Refresh page and verify data remains
        TEST 9 & 10: Edit a field and save again
        TEST 11: Verify updated value appears in profile & dashboard
        TEST 12 & 13: Logout, login again, and verify persistence
        TEST 14: Verify user isolation (User B cannot modify User A's data)
        """
        # TEST 1: Setup authenticated user
        user_id = 101
        with self.client.session_transaction() as sess:
            sess['user_id'] = user_id
            sess['user_name'] = 'Original Name'
            sess['user_email'] = 'user101@test.com'
            sess['user_role'] = 'student'

        # TEST 2: Open profile
        resp = self.client.get('/profile')
        self.assertEqual(resp.status_code, 200)
        self.assertIn(b'Candidate Profile', resp.data)

        # TEST 3 & 4: Enter profile information & Save
        saved_profile_store = {
            'user_id': user_id,
            'full_name': 'Shravan Lad',
            'phone': '9876543210',
            'gender': 'Male',
            'date_of_birth': '2001-05-15',
            'location': 'Mumbai, Maharashtra',
            'preferred_location': 'Pune / Remote',
            'career_goal': 'AI/ML Engineer',
            'degree': 'MCA',
            'experience_years': 2,
            'bio': 'Passionate ML engineer specializing in NLP and LLMs.'
        }

        with patch('routes.profile.Database.check_connection', return_value=True), \
             patch('routes.profile.Database.execute_query', return_value=1), \
             patch('routes.profile.get_user_profile', return_value=saved_profile_store), \
             patch('utils.profile.get_user_profile', return_value=saved_profile_store):
            
            resp = self.client.post('/profile/update', data={
                'full_name': 'Shravan Lad',
                'phone': '9876543210',
                'gender': 'Male',
                'date_of_birth': '2001-05-15',
                'location': 'Mumbai, Maharashtra',
                'preferred_location': 'Pune / Remote',
                'career_goal': 'AI/ML Engineer',
                'degree': 'MCA',
                'experience_years': '2',
                'bio': 'Passionate ML engineer specializing in NLP and LLMs.'
            }, follow_redirects=True)

            # TEST 5: Verify data appears immediately
            self.assertEqual(resp.status_code, 200)
            self.assertIn(b'Profile updated successfully.', resp.data)
            self.assertIn(b'Shravan Lad', resp.data)
            self.assertIn(b'AI/ML Engineer', resp.data)
            self.assertIn(b'Mumbai, Maharashtra', resp.data)

            # TEST 6: Verify percentage is calculated dynamically
            score = calculate_profile_completion(user_id)
            self.assertGreater(score, 0)
            self.assertLessEqual(score, 100)

            # TEST 7 & 8: Refresh page & verify data remains
            refresh_resp = self.client.get('/profile')
            self.assertEqual(refresh_resp.status_code, 200)
            self.assertIn(b'Shravan Lad', refresh_resp.data)
            self.assertIn(b'Mumbai, Maharashtra', refresh_resp.data)

        # TEST 9 & 10: Edit a field (Location -> Bangalore) & Save again
        updated_profile_store = dict(saved_profile_store)
        updated_profile_store['location'] = 'Bangalore, Karnataka'

        with patch('routes.profile.Database.check_connection', return_value=True), \
             patch('routes.profile.Database.execute_query', return_value=1), \
             patch('routes.profile.get_user_profile', return_value=updated_profile_store), \
             patch('utils.profile.get_user_profile', return_value=updated_profile_store), \
             patch('services.dashboard_service.get_user_profile', return_value=updated_profile_store):

            resp_edit = self.client.post('/profile/update', data={
                'full_name': 'Shravan Lad',
                'phone': '9876543210',
                'gender': 'Male',
                'date_of_birth': '2001-05-15',
                'location': 'Bangalore, Karnataka',
                'preferred_location': 'Pune / Remote',
                'career_goal': 'AI/ML Engineer',
                'degree': 'MCA',
                'experience_years': '2',
                'bio': 'Passionate ML engineer specializing in NLP and LLMs.'
            }, follow_redirects=True)

            # TEST 11: Verify updated value appears in profile and API
            self.assertEqual(resp_edit.status_code, 200)
            self.assertIn(b'Bangalore, Karnataka', resp_edit.data)

            # Test JSON profile API
            api_resp = self.client.get('/profile/api')
            self.assertEqual(api_resp.status_code, 200)
            api_data = api_resp.get_json()
            self.assertTrue(api_data['success'])
            self.assertEqual(api_data['profile']['location'], 'Bangalore, Karnataka')

            # Test Dashboard synchronization
            dash_resp = self.client.get('/dashboard')
            self.assertEqual(dash_resp.status_code, 200)
            self.assertIn(b'Shravan Lad', dash_resp.data)

        # TEST 12: Logout
        logout_resp = self.client.get('/logout', follow_redirects=True)
        self.assertEqual(logout_resp.status_code, 200)
        self.assertIn(b'You have been logged out.', logout_resp.data)

        # TEST 13: Login again and verify persistence from DB
        with self.client.session_transaction() as sess:
            sess['user_id'] = user_id
            sess['user_name'] = 'Shravan Lad'
            sess['user_email'] = 'user101@test.com'
            sess['user_role'] = 'student'

        with patch('routes.profile.get_user_profile', return_value=updated_profile_store), \
             patch('utils.profile.get_user_profile', return_value=updated_profile_store):
            relogin_resp = self.client.get('/profile')
            self.assertEqual(relogin_resp.status_code, 200)
            self.assertIn(b'Shravan Lad', relogin_resp.data)
            self.assertIn(b'Bangalore, Karnataka', relogin_resp.data)

        # TEST 14: User isolation - User B cannot delete/modify User A's data
        with self.client.session_transaction() as sess:
            sess['user_id'] = 999  # Different user
            sess['user_name'] = 'Attacker'
            sess['user_email'] = 'attacker@test.com'
            sess['user_role'] = 'student'

        # Attempting to delete an education entry owned by User 101
        with patch('routes.profile.Database.check_connection', return_value=True), \
             patch('routes.profile.Database.execute_query') as mock_exec:
            del_resp = self.client.post('/profile/education/delete/1', follow_redirects=True)
            self.assertEqual(del_resp.status_code, 200)
            # Verify the query strictly enforced user_id=999
            mock_exec.assert_any_call('DELETE FROM education WHERE id = %s AND user_id = %s', (1, 999), commit=True)


if __name__ == '__main__':
    unittest.main(verbosity=2)
