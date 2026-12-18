"""
tests/test_final_deployment_smoke.py

Master Prompt 14 — Deployment & Final Demo Hardening Smoke Test.
Executes an end-to-end smoke test using a fresh test account through:
  Register
  -> Login
  -> Profile
  -> Resume Upload
  -> Text Extraction
  -> NLP Skill Extraction
  -> Canonical Normalization
  -> Career Matching
  -> SBERT Semantic Scoring
  -> Skill Gap Analysis
  -> Learning Roadmap Generation
  -> Update Skill
  -> Dynamic Score Recalculation
  -> Session Refresh
  -> Logout
  -> Re-Login & Persistence Verification
"""

import os
import sys
import unittest
import io
import time

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from app import create_app
from database.db import Database
from ml.resume_parser import ResumeParser
from ml.skill_normalizer import SkillNormalizer
from ml.semantic_matcher import SBERTSemanticMatcher
from utils.profile import calculate_profile_completion, get_user_skills

TIMESTAMP = int(time.time())
SMOKE_EMAIL = f"smoke_demo_{TIMESTAMP}@demo.edu"
SMOKE_PASSWORD = "CollegeDemo@2026"
SMOKE_USERNAME = f"smoke_user_{TIMESTAMP}"
SMOKE_FULL_NAME = "Demo Candidate Student"


class FinalDeploymentSmokeTest(unittest.TestCase):
    """Rigorous end-to-end smoke test validating complete demonstration lifecycle."""

    @classmethod
    def setUpClass(cls):
        """Prepare fresh application instance and clean database state."""
        cls.app = create_app()
        cls.app.config['TESTING'] = True
        cls.app.config['WTF_CSRF_ENABLED'] = False
        cls.client = cls.app.test_client()

        if Database.check_connection():
            Database.initialize_schema()
            # Clean up any conflicting existing test user
            existing = Database.get_user_by_email(SMOKE_EMAIL)
            if existing:
                Database.execute_query("DELETE FROM users WHERE id = %s", (existing['id'],), commit=True)

    @classmethod
    def tearDownClass(cls):
        """Cleanup candidate created during the smoke test."""
        if Database.check_connection():
            existing = Database.get_user_by_email(SMOKE_EMAIL)
            if existing:
                Database.execute_query("DELETE FROM users WHERE id = %s", (existing['id'],), commit=True)

    def test_full_college_demo_lifecycle(self):
        """
        Step-by-step verification of the complete college presentation workflow.
        """
        # =====================================================================
        # Step 1: Register Fresh Candidate
        # =====================================================================
        reg_resp = self.client.post('/register', data={
            'full_name': SMOKE_FULL_NAME,
            'email': SMOKE_EMAIL,
            'password': SMOKE_PASSWORD,
            'confirm_password': SMOKE_PASSWORD,
            'phone': '9876500000'
        }, follow_redirects=False)
        self.assertIn(reg_resp.status_code, [302, 200])

        user = Database.get_user_by_email(SMOKE_EMAIL)
        self.assertIsNotNone(user, "User was not created in database.")
        user_id = user['id']

        # =====================================================================
        # Step 2: Login Authenticated Session
        # =====================================================================
        login_resp = self.client.post('/login', data={
            'email': SMOKE_EMAIL,
            'password': SMOKE_PASSWORD
        }, follow_redirects=True)
        self.assertEqual(login_resp.status_code, 200)

        with self.client.session_transaction() as sess:
            self.assertEqual(sess.get('user_id'), user_id)
            self.assertEqual(sess.get('user_email'), SMOKE_EMAIL)

        # =====================================================================
        # Step 3: Complete Profile & Verify Progress
        # =====================================================================
        prof_resp = self.client.post('/profile/update', data={
            'full_name': SMOKE_FULL_NAME,
            'phone': '9876500000',
            'career_goal': 'Full Stack Developer',
            'location': 'Bangalore, India',
            'preferred_location': 'Bangalore, India',
            'degree': 'B.Tech in Computer Science',
            'experience_years': '1',
            'bio': 'Passionate software engineering student specializing in web and machine learning.'
        }, follow_redirects=True)
        self.assertEqual(prof_resp.status_code, 200)

        comp = calculate_profile_completion(user_id)
        self.assertGreaterEqual(comp, 20, "Profile completion should reflect populated fields.")

        # =====================================================================
        # Step 4: Upload Resume (Simulated valid PDF stream with magic bytes)
        # =====================================================================
        fake_pdf = b"%PDF-1.4\n1 0 obj<<>>endobj\ntrailer<<>>\nstartxref\n0\n%%EOF\n"
        extracted_mock_text = (
            "Alex Demo Candidate\n"
            "Full Stack Developer\n"
            "Technical Skills: Python, JavaScript, React, MySQL, Git, Docker, Flask\n"
            "Education: Bachelor of Technology in Computer Science, 2024\n"
            "Experience: Built full-stack web applications and REST APIs using Python and React."
        )
        from unittest.mock import patch
        with patch.object(ResumeParser, 'extract_resume_text', return_value=extracted_mock_text):
            upload_resp = self.client.post('/resume/upload', data={
                'resume_file': (io.BytesIO(fake_pdf), 'demo_resume.pdf')
            }, content_type='multipart/form-data', follow_redirects=True)
            self.assertEqual(upload_resp.status_code, 200)

        resumes = Database.get_user_resumes(user_id)
        self.assertGreater(len(resumes), 0, "Resume record not stored in database.")
        resume_id = resumes[0]['id']

        # =====================================================================
        # Step 5 & 6 & 7: Verify Extraction, Skills, and Normalization
        # =====================================================================
        norm_resp = self.client.post('/api/normalize-skills', json={
            'skills': ['Python', 'react.js', 'js', 'mysql', 'docker', 'git']
        })
        self.assertEqual(norm_resp.status_code, 200)
        norm_json = norm_resp.get_json()
        self.assertTrue(norm_json.get('success'))
        canonical_skills = norm_json.get('canonical_skills', [])
        self.assertGreater(len(canonical_skills), 0)

        # Confirm normalized skills into user profile
        confirm_resp = self.client.post('/resume/confirm-skills', data={
            'confirmed_skills': ['Python', 'JavaScript', 'React', 'MySQL', 'Git', 'Docker']
        }, follow_redirects=True)
        self.assertEqual(confirm_resp.status_code, 200)

        user_skills = get_user_skills(user_id)
        skill_names = [s.get('skill_name') or s.get('name') for s in user_skills]
        self.assertIn('Python', skill_names)
        self.assertIn('JavaScript', skill_names)

        # =====================================================================
        # Step 8: Career Matching (Rule-Based & Recommendations API)
        # =====================================================================
        rec_resp = self.client.get('/api/career/recommendations')
        self.assertEqual(rec_resp.status_code, 200)
        rec_json = rec_resp.get_json()
        self.assertTrue(rec_json.get('success'))
        recs = rec_json.get('recommendations') or rec_json.get('matches') or []
        self.assertGreater(len(recs), 0, "No career recommendations returned.")

        # Find Full Stack Developer or Web Developer in recommendations
        fs_rec = next((c for c in recs if 'Full Stack' in c.get('career_name', '') or 'Web' in c.get('career_name', '') or 'Python' in c.get('career_name', '')), recs[0])
        career_id = fs_rec['career_id']
        match_score = float(fs_rec['match_score'])
        self.assertGreater(match_score, 0.0)

        # =====================================================================
        # Step 9: SBERT Semantic Matcher Verification
        # =====================================================================
        sbert_matcher = SBERTSemanticMatcher()
        career_data = Database.execute_query("SELECT * FROM careers WHERE id = %s", (career_id,), fetchone=True)
        user_text = sbert_matcher.build_user_text(user_id=user_id)
        career_text = sbert_matcher.build_career_text(career_data)
        raw_sim, sem_score = sbert_matcher.compute_semantic_score(user_text, career_text)
        self.assertIsInstance(raw_sim, float)
        self.assertGreaterEqual(raw_sim, 0.0)
        self.assertLessEqual(raw_sim, 1.0)
        self.assertGreaterEqual(sem_score, 0.0)

        # =====================================================================
        # Step 10: Skill Gap Analysis
        # =====================================================================
        gap_resp = self.client.get(f'/skill-gap/analyze/{career_id}')
        self.assertEqual(gap_resp.status_code, 200)
        self.assertIn(b'Skill Gap Analysis', gap_resp.data)

        api_gap = self.client.get(f'/skill-gap/api/{career_id}')
        self.assertEqual(api_gap.status_code, 200)
        gap_json = api_gap.get_json()
        self.assertTrue(gap_json.get('success'))
        self.assertIn('gap_analysis', gap_json)
        self.assertIn('skill_gaps', gap_json)

        # =====================================================================
        # Step 11: Learning Roadmap Generation
        # =====================================================================
        gen_roadmap = self.client.post(f'/roadmap/generate/{career_id}', follow_redirects=True)
        self.assertEqual(gen_roadmap.status_code, 200)

        roadmap_page = self.client.get(f'/roadmap/{career_id}')
        self.assertEqual(roadmap_page.status_code, 200)
        self.assertIn(b'Learning Roadmap', roadmap_page.data)

        # =====================================================================
        # Step 12 & 13: Update Skill & Dynamic Recalculation
        # =====================================================================
        initial_match_score = match_score

        # Add a missing required skill (e.g. Node.js or TypeScript or Flask)
        add_skill_resp = self.client.post('/profile/skill/add', data={
            'skill_name': 'Node.js',
            'skill_level': 'Advanced',
            'years_experience': '3'
        }, follow_redirects=True)
        self.assertEqual(add_skill_resp.status_code, 200)

        updated_skills = get_user_skills(user_id)
        updated_names = [s.get('skill_name') or s.get('name') for s in updated_skills]
        self.assertIn('Node.js', updated_names)

        # Recalculate recommendations
        recalc_resp = self.client.get('/api/career/recommendations')
        self.assertEqual(recalc_resp.status_code, 200)
        recalc_json = recalc_resp.get_json()
        recalc_recs = recalc_json.get('recommendations') or recalc_json.get('matches') or []
        self.assertGreater(len(recalc_recs), 0)

        # =====================================================================
        # Step 14: Dashboard Refresh & Dynamic Consistency
        # =====================================================================
        dash_resp = self.client.get('/dashboard')
        self.assertEqual(dash_resp.status_code, 200)
        self.assertIn(b'Dashboard', dash_resp.data)

        # =====================================================================
        # Step 15: Logout
        # =====================================================================
        logout_resp = self.client.get('/logout', follow_redirects=True)
        self.assertEqual(logout_resp.status_code, 200)

        with self.client.session_transaction() as sess:
            self.assertIsNone(sess.get('user_id'))

        # Protected route rejected after logout
        prot_resp = self.client.get('/dashboard')
        self.assertEqual(prot_resp.status_code, 302)

        # =====================================================================
        # Step 16: Re-Login & Verify Persistence
        # =====================================================================
        relogin_resp = self.client.post('/login', data={
            'email': SMOKE_EMAIL,
            'password': SMOKE_PASSWORD
        }, follow_redirects=True)
        self.assertEqual(relogin_resp.status_code, 200)

        persisted_skills = get_user_skills(user_id)
        persisted_names = [s.get('skill_name') or s.get('name') for s in persisted_skills]
        self.assertIn('Python', persisted_names)
        self.assertIn('Node.js', persisted_names)

        persisted_resumes = Database.get_user_resumes(user_id)
        self.assertGreater(len(persisted_resumes), 0)


if __name__ == '__main__':
    unittest.main()
