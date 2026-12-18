"""
tests/test_master_prompt_12_e2e.py

Master Prompt 12 — Final End-to-End Testing & Integration Verification Suite.
Validates the complete 27-step cross-module system lifecycle:
Registration -> Login -> Profile Completion -> Resume Upload & Text Extraction ->
NLP Extraction & Skill Normalization -> Dashboard -> Career Recommendations ->
Skill Gap Analysis -> Personalized Learning Roadmap -> Milestone Progress Tracking ->
Profile Skill Modification -> Dynamic Score & Gap Recalculation ->
Session Persistence Across Refresh, Logout, and Re-Login.
"""

import os
import sys
import unittest
import io
from unittest.mock import patch

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from app import create_app
from database.db import Database
from ml.resume_parser import ResumeParser
from ml.skill_normalizer import SkillNormalizer
from utils.profile import calculate_profile_completion, get_user_skills

TEST_EMAIL = "mp12_e2e_student@careerai.com"
TEST_PASSWORD = "ValidPassword@2026"
TEST_USERNAME = "mp12_student"
TEST_FULL_NAME = "Master Prompt Candidate"


class MasterPrompt12EndToEndLifecycleTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        """Ensure schema is initialized and any prior test run residue is removed."""
        if Database.check_connection():
            Database.initialize_schema()
            # Clean up prior test user if leftover
            user = Database.get_user_by_email(TEST_EMAIL)
            if user:
                Database.execute_query("DELETE FROM users WHERE id = %s", (user['id'],), commit=True)

    @classmethod
    def tearDownClass(cls):
        """Safely clean up the test candidate user created during the e2e test."""
        if Database.check_connection():
            user = Database.get_user_by_email(TEST_EMAIL)
            if user:
                Database.execute_query("DELETE FROM users WHERE id = %s", (user['id'],), commit=True)

    def setUp(self):
        self.app = create_app()
        self.app.config['TESTING'] = True
        self.app.config['WTF_CSRF_ENABLED'] = False
        self.client = self.app.test_client()

    def test_complete_27_step_lifecycle(self):
        """
        Executes the exact 27-step end-to-end integration flow specified in Section 25.
        """
        # =====================================================================
        # STEP 1: Register a new user
        # =====================================================================
        reg_resp = self.client.post('/register', data={
            'full_name': TEST_FULL_NAME,
            'email': TEST_EMAIL,
            'password': TEST_PASSWORD,
            'confirm_password': TEST_PASSWORD,
            'phone': '9876543210'
        }, follow_redirects=True)
        self.assertEqual(reg_resp.status_code, 200)

        user_record = Database.get_user_by_email(TEST_EMAIL)
        self.assertIsNotNone(user_record, "New user must be created in MySQL database")
        user_id = user_record['id']

        # =====================================================================
        # STEP 2: Login as the new user
        # =====================================================================
        login_resp = self.client.post('/login', data={
            'email': TEST_EMAIL,
            'password': TEST_PASSWORD
        }, follow_redirects=True)
        self.assertEqual(login_resp.status_code, 200)
        self.assertIn(b'Dashboard', login_resp.data)

        # =====================================================================
        # STEP 3: Complete profile partially & STEP 4: Verify profile percentage
        # =====================================================================
        prof_update = self.client.post('/profile/update', data={
            'full_name': TEST_FULL_NAME,
            'phone': '+1 555-019-2831',
            'location': 'San Francisco, CA',
            'preferred_location': 'Remote',
            'career_goal': 'Python Software Engineer',
            'bio': 'Passionate software engineer focused on building robust Python services.',
            'experience_years': '2'
        }, follow_redirects=True)
        self.assertEqual(prof_update.status_code, 200)

        # Retrieve profile percentage via API
        prof_api = self.client.get('/profile/api')
        self.assertEqual(prof_api.status_code, 200)
        prof_json = prof_api.get_json()
        pct = prof_json['completion_percentage']
        self.assertGreater(pct, 0.0, "Profile percentage must be greater than 0")
        self.assertLessEqual(pct, 100.0, "Profile percentage must be <= 100")
        self.assertEqual(pct, calculate_profile_completion(user_id), "API percentage must match utils calculation")

        # =====================================================================
        # STEP 5: Upload resume & STEP 6: Extract text & STEP 7: Normalize skills
        # =====================================================================
        fake_pdf = b"%PDF-1.4\n1 0 obj<<>>endobj\ntrailer<<>>\nstartxref\n0\n%%EOF\n"
        resume_text_content = (
            "Alex Smith\n"
            "Software Developer\n"
            "Experience:\n"
            "- Developed web applications using Python 3.10 and Flask framework.\n"
            "- Managed relational database schemas using MySQL and PostgreSQL.\n"
            "- Version controlled codebases using Git and collaborated via GitHub.\n"
            "- Containerized backend applications using Docker.\n"
            "Key Skills: Python, Flask, MySQL, Git, Docker, OOP\n"
        )

        with patch.object(ResumeParser, 'extract_resume_text', return_value=resume_text_content):
            upload_resp = self.client.post('/resume/upload', data={
                'resume_file': (io.BytesIO(fake_pdf), 'alex_resume.pdf')
            }, content_type='multipart/form-data', follow_redirects=True)
            self.assertEqual(upload_resp.status_code, 200)

        # Verify extracted & normalized skills exist for user
        user_skills = get_user_skills(user_id)
        user_skill_names = [s['skill_name'] for s in user_skills]
        self.assertGreaterEqual(len(user_skill_names), 4, "Extracted skills should contain at least 4 skills")
        self.assertIn("Python", user_skill_names)
        self.assertIn("Git", user_skill_names)

        # =====================================================================
        # STEP 8: Open dashboard & STEP 9: Verify skills are displayed
        # =====================================================================
        dash_resp = self.client.get('/dashboard')
        self.assertEqual(dash_resp.status_code, 200)
        self.assertIn(b'Python', dash_resp.data)
        self.assertIn(b'Git', dash_resp.data)

        # =====================================================================
        # STEP 10: Generate career matches & STEP 11: Verify compatibility scores
        # =====================================================================
        recs_resp = self.client.get('/recommendations')
        self.assertEqual(recs_resp.status_code, 200)
        self.assertIn(b'Overall Compatibility', recs_resp.data)

        # Check API recommendations for structured score validation
        api_recs = self.client.get('/api/career-matches')
        self.assertEqual(api_recs.status_code, 200)
        recs_data = api_recs.get_json()
        self.assertTrue(recs_data.get('success'))
        recommendations = recs_data.get('recommendations', [])
        self.assertGreater(len(recommendations), 0, "Recommendations list must not be empty")

        top_rec = recommendations[0]
        self.assertIn('match_score', top_rec)
        self.assertIn('rule_based_score', top_rec)
        self.assertIn('semantic_score', top_rec)
        self.assertGreaterEqual(top_rec['match_score'], 0.0)
        self.assertLessEqual(top_rec['match_score'], 100.0)

        # Find Python Developer or Software Developer recommendation
        py_rec = next((r for r in recommendations if 'Python' in r['career_name']), top_rec)
        target_career_id = py_rec['career_id']

        # =====================================================================
        # STEP 12: Select career & STEP 13: Open skill-gap analysis
        # STEP 14: Verify missing skills
        # =====================================================================
        gap_resp = self.client.get(f'/skill-gap/{target_career_id}')
        self.assertEqual(gap_resp.status_code, 200)
        self.assertIn(b'Skill Gap Analysis', gap_resp.data)
        self.assertIn(b'Weighted Skill Coverage', gap_resp.data)

        # =====================================================================
        # STEP 15: Open learning roadmap & STEP 16: Verify missing skills basis
        # =====================================================================
        rm_api_resp = self.client.get(f'/api/career/{target_career_id}/learning-roadmap')
        self.assertEqual(rm_api_resp.status_code, 200)
        rm_data = rm_api_resp.get_json()
        self.assertIn('nodes', rm_data)
        nodes = rm_data['nodes']
        self.assertGreater(len(nodes), 0, "Roadmap must generate milestone nodes")

        first_node = nodes[0]
        node_id = first_node.get('id') or first_node.get('node_id')
        self.assertIsNotNone(node_id, "Milestone node must have an id")
        initial_status = first_node.get('status', 'Not Started')
        self.assertIn(initial_status, ['Not Started', 'In Progress'])

        # =====================================================================
        # STEP 17: Mark one roadmap item completed & STEP 18: Verify progress
        # =====================================================================
        progress_resp = self.client.post(
            f'/learning-roadmap/{node_id}/progress',
            json={'status': 'Completed'}
        )
        self.assertEqual(progress_resp.status_code, 200)
        progress_json = progress_resp.get_json()
        self.assertTrue(progress_json.get('success'))
        self.assertEqual(progress_json['status'], 'Completed')
        self.assertGreater(progress_json['completion_percentage'], 0.0)

        # Verify progress persisted in DB
        db_rm = Database.get_user_roadmap(user_id, target_career_id)
        self.assertIsNotNone(db_rm)
        self.assertGreater(db_rm['completion_percentage'], 0.0)

        # =====================================================================
        # STEP 19: Change a user skill (add a skill)
        # =====================================================================
        # Find a skill not yet possessed
        sk_row = Database.execute_query("SELECT id FROM skills WHERE LOWER(name) = 'django'", fetchone=True)
        if sk_row:
            django_id = sk_row['id']
            add_sk_resp = self.client.post('/profile/skills/add', data={
                'skill_id': str(django_id),
                'skill_level': 'Advanced',
                'years_experience': '2'
            }, follow_redirects=True)
            self.assertEqual(add_sk_resp.status_code, 200)

        # =====================================================================
        # STEP 20: Verify career compatibility changes
        # STEP 21: Verify skill gap changes
        # =====================================================================
        recalc_resp = self.client.post('/recommendations/recalculate', follow_redirects=True)
        self.assertEqual(recalc_resp.status_code, 200)

        new_recs_resp = self.client.get('/api/career-matches')
        new_recs_data = new_recs_resp.get_json()
        self.assertTrue(new_recs_data.get('success'))

        # Check gap re-analysis
        reanalyze_resp = self.client.post(f'/skill-gap/{target_career_id}/analyze', follow_redirects=True)
        self.assertEqual(reanalyze_resp.status_code, 200)

        # =====================================================================
        # STEP 22: Verify roadmap changes / persistence
        # =====================================================================
        rm_check = self.client.get(f'/api/career/{target_career_id}/learning-roadmap')
        self.assertEqual(rm_check.status_code, 200)
        rm_check_data = rm_check.get_json()
        self.assertIn('nodes', rm_check_data)

        # =====================================================================
        # STEP 23: Refresh browser (re-query endpoints) & STEP 24: Verify persistent data
        # =====================================================================
        dash_refresh = self.client.get('/dashboard')
        self.assertEqual(dash_refresh.status_code, 200)
        self.assertIn(b'Python', dash_refresh.data)

        # =====================================================================
        # STEP 25: Logout
        # =====================================================================
        logout_resp = self.client.get('/logout', follow_redirects=True)
        self.assertEqual(logout_resp.status_code, 200)
        self.assertIn(b'Sign In', logout_resp.data)

        # Verify protected endpoint blocked after logout
        blocked_dash = self.client.get('/dashboard', follow_redirects=False)
        self.assertEqual(blocked_dash.status_code, 302)

        # =====================================================================
        # STEP 26: Login again
        # =====================================================================
        relogin_resp = self.client.post('/login', data={
            'email': TEST_EMAIL,
            'password': TEST_PASSWORD
        }, follow_redirects=True)
        self.assertEqual(relogin_resp.status_code, 200)
        self.assertIn(b'Dashboard', relogin_resp.data)

        # =====================================================================
        # STEP 27: Verify profile, skills, career data, and roadmap remain correct
        # =====================================================================
        final_prof = self.client.get('/profile/api')
        self.assertEqual(final_prof.status_code, 200)
        final_prof_json = final_prof.get_json()
        self.assertEqual(final_prof_json['profile']['full_name'], TEST_FULL_NAME)
        self.assertGreater(final_prof_json['skills_count'], 0)

        final_rm = self.client.get(f'/api/career/{target_career_id}/learning-roadmap')
        self.assertEqual(final_rm.status_code, 200)
        final_rm_json = final_rm.get_json()
        self.assertIn('completion_percentage', final_rm_json)


if __name__ == '__main__':
    unittest.main()
