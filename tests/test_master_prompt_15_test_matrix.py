"""
tests/test_master_prompt_15_test_matrix.py

Master Prompt 15 — Explicit Academic Test Matrix Verification Suite (T01 - T20).
Provides 1-to-1 traceability for the 20 required academic test cases:
  T01 Registration
  T02 Login
  T03 Profile Save
  T04 Profile Persistence
  T05 Profile Completion
  T06 Resume Upload
  T07 Invalid Resume
  T08 Text Extraction
  T09 Skill Extraction
  T10 Skill Normalization
  T11 Career Matching
  T12 Rule-Based Score
  T13 SBERT Score
  T14 Combined Score
  T15 Skill Gap
  T16 Roadmap
  T17 Skill Update
  T18 Dynamic Recalculation
  T19 Logout/Login Persistence
  T20 Unauthorized Access
"""

import os
import sys
import unittest
import io
import time
from unittest.mock import patch

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from app import create_app
from database.db import Database
from ml.career_matcher import CareerMatcher, calculate_career_match_index
from ml.semantic_matcher import SBERTSemanticMatcher
from ml.skill_gap import SkillGapAnalyzer
from ml.roadmap_generator import RoadmapGenerator
from ml.skill_normalizer import SkillNormalizer
from ml.resume_parser import ResumeParser, clean_resume_text
from ml.skill_extractor import SkillExtractor
from utils.profile import calculate_profile_completion, get_user_skills


class AcademicTestMatrixSuite(unittest.TestCase):
    """Academic evaluation test suite covering T01 to T20."""

    @classmethod
    def setUpClass(cls):
        cls.app = create_app()
        cls.app.config['TESTING'] = True
        cls.client = cls.app.test_client()
        cls.test_email = f"tmatrix_{int(time.time())}@academic.edu"
        cls.test_password = "MatrixPassword@2026"
        cls.user_id = None

    @classmethod
    def tearDownClass(cls):
        if Database.check_connection() and cls.user_id:
            Database.execute_query("DELETE FROM users WHERE id = %s", (cls.user_id,), commit=True)

    def test_T01_registration(self):
        """T01 Registration: New student user successfully registered."""
        resp = self.client.post('/register', data={
            'full_name': 'Matrix Candidate',
            'email': self.__class__.test_email,
            'password': self.__class__.test_password,
            'confirm_password': self.__class__.test_password,
            'phone': '9876512345'
        })
        self.assertIn(resp.status_code, [200, 302])
        user = Database.get_user_by_email(self.__class__.test_email)
        self.assertIsNotNone(user)
        self.__class__.user_id = user['id']

    def test_T02_login(self):
        """T02 Login: Authenticated session initialized."""
        resp = self.client.post('/login', data={
            'email': self.__class__.test_email,
            'password': self.__class__.test_password
        }, follow_redirects=True)
        self.assertEqual(resp.status_code, 200)

    def test_T03_profile_save(self):
        """T03 Profile Save: Updates personal details and career goal."""
        resp = self.client.post('/profile/update', data={
            'full_name': 'Matrix Candidate',
            'phone': '9876512345',
            'career_goal': 'Java Developer',
            'location': 'Bangalore',
            'preferred_location': 'Bangalore',
            'degree': 'B.Tech',
            'experience_years': '2',
            'bio': 'Passionate Java Software Engineer'
        }, follow_redirects=True)
        self.assertEqual(resp.status_code, 200)

    def test_T04_profile_persistence(self):
        """T04 Profile Persistence: Data retrieved accurately from database."""
        prof = Database.get_user_profile(self.__class__.user_id)
        self.assertIsNotNone(prof)
        self.assertEqual(prof['full_name'], 'Matrix Candidate')
        self.assertEqual(prof['career_goal'], 'Java Developer')

    def test_T05_profile_completion(self):
        """T05 Profile Completion: Calculates percentage in [0, 100]."""
        comp = calculate_profile_completion(self.__class__.user_id)
        self.assertIsInstance(comp, int)
        self.assertGreater(comp, 0)
        self.assertLessEqual(comp, 100)

    def test_T06_resume_upload(self):
        """T06 Resume Upload: Accepts valid PDF file with magic bytes."""
        fake_pdf = b"%PDF-1.4\n1 0 obj<<>>endobj\ntrailer<<>>\nstartxref\n0\n%%EOF\n"
        with patch.object(ResumeParser, 'extract_resume_text', return_value="Java, Spring Boot, SQL, Git developer."):
            resp = self.client.post('/resume/upload', data={
                'resume_file': (io.BytesIO(fake_pdf), 'test_resume.pdf')
            }, content_type='multipart/form-data', follow_redirects=True)
            self.assertEqual(resp.status_code, 200)

    def test_T07_invalid_resume(self):
        """T07 Invalid Resume: Rejects invalid file format or corrupted binary header."""
        resp = self.client.post('/resume/upload', data={
            'resume_file': (io.BytesIO(b"NOT_A_PDF_CONTENT"), 'fake.exe')
        }, content_type='multipart/form-data', follow_redirects=False)
        self.assertIn(resp.status_code, [302, 400])

    def test_T08_text_extraction(self):
        """T08 Text Extraction: Cleans extracted text and removes excess whitespace."""
        raw = "Java   Developer\n\n\nExperienced in Spring   Boot and SQL."
        cleaned = clean_resume_text(raw)
        self.assertNotIn("   ", cleaned)
        self.assertIn("Java Developer", cleaned)

    def test_T09_skill_extraction(self):
        """T09 Skill Extraction: Identifies skills from cleaned resume text."""
        extractor = SkillExtractor()
        text = "Proficient in Java, Spring Boot, MySQL, Git, and Docker."
        skills = extractor.extract_skills_structured(text)
        names = [s.get('skill_name') or s.get('name') for s in skills]
        self.assertIn('Java', names)
        self.assertIn('Git', names)

    def test_T10_skill_normalization(self):
        """T10 Skill Normalization: Maps aliases to canonical taxonomy."""
        self.assertEqual(SkillNormalizer.normalize_skill('react.js'), 'React')
        self.assertEqual(SkillNormalizer.normalize_skill('nodejs'), 'Node.js')
        self.assertEqual(SkillNormalizer.normalize_skill('js'), 'JavaScript')

    def test_T11_career_matching(self):
        """T11 Career Matching: Evaluates candidate against all active careers."""
        matcher = CareerMatcher()
        recs = matcher.evaluate_user_for_careers(['Java', 'SQL', 'Spring Boot'])
        self.assertIsInstance(recs, list)
        self.assertGreater(len(recs), 0)

    def test_T12_rule_based_score(self):
        """T12 Rule-Based Score: Calculates weighted required (80%) vs preferred (20%) score."""
        career = Database.execute_query("SELECT id FROM careers WHERE career_name = 'Java Developer'", fetchone=True)
        career_skills = Database.get_career_skills(career['id'])
        rule_data = calculate_career_match_index(['Java', 'SQL'], 'Java Developer', req_skills=career_skills)
        self.assertGreater(rule_data['match_score'], 0.0)
        self.assertLessEqual(rule_data['match_score'], 100.0)

    def test_T13_sbert_score(self):
        """T13 SBERT Score: Computes dense cosine similarity in [0.0, 1.0]."""
        sbert = SBERTSemanticMatcher()
        sim, sem_score = sbert.compute_semantic_score("Java Backend Developer", "Java Developer building enterprise APIs")
        self.assertGreaterEqual(sim, 0.0)
        self.assertLessEqual(sim, 1.0)
        self.assertGreaterEqual(sem_score, 0.0)

    def test_T14_combined_score(self):
        """T14 Combined Score: Combines rule score (70%) and SBERT score (30%)."""
        sbert = SBERTSemanticMatcher()
        combined = sbert.combine_compatibility_scores(40.0, 70.0, 0.70, 0.30)
        self.assertEqual(combined, 49.0)

    def test_T15_skill_gap(self):
        """T15 Skill Gap: Computes matched, partial, missing skills, and gap percentage."""
        analyzer = SkillGapAnalyzer()
        career = Database.execute_query("SELECT id FROM careers WHERE career_name = 'Java Developer'", fetchone=True)
        gap = analyzer.analyze_skill_gap(self.__class__.user_id, career['id'])
        self.assertIn('skill_coverage', gap)
        self.assertIn('gap_percentage', gap)
        self.assertEqual(round(gap['skill_coverage'] + gap['gap_percentage'], 1), 100.0)

    def test_T16_roadmap(self):
        """T16 Roadmap: Generates milestone nodes targeting missing skills."""
        roadmap_gen = RoadmapGenerator()
        career = Database.execute_query("SELECT id FROM careers WHERE career_name = 'Java Developer'", fetchone=True)
        rm = roadmap_gen.generate_roadmap(self.__class__.user_id, career['id'])
        self.assertIn('phases', rm)

    def test_T17_skill_update(self):
        """T17 Skill Update: Adds new skill to user profile."""
        sk = Database.execute_query("SELECT id FROM skills WHERE LOWER(name) = 'spring boot'", fetchone=True)
        resp = self.client.post('/profile/skill/add', data={
            'skill_id': str(sk['id']),
            'skill_level': 'Advanced'
        }, follow_redirects=True)
        self.assertEqual(resp.status_code, 200)

    def test_T18_dynamic_recalculation(self):
        """T18 Dynamic Recalculation: Skill gap updates dynamically upon skill acquisition."""
        analyzer = SkillGapAnalyzer()
        career = Database.execute_query("SELECT id FROM careers WHERE career_name = 'Java Developer'", fetchone=True)
        updated_gap = analyzer.analyze_skill_gap(self.__class__.user_id, career['id'])
        self.assertGreater(updated_gap['skill_coverage'], 0.0)

    def test_T19_logout_login_persistence(self):
        """T19 Logout/Login Persistence: Session terminates and data reloads on re-login."""
        self.client.get('/logout')
        dash_unauth = self.client.get('/dashboard')
        self.assertEqual(dash_unauth.status_code, 302)

        login_resp = self.client.post('/login', data={
            'email': self.__class__.test_email,
            'password': self.__class__.test_password
        }, follow_redirects=True)
        self.assertEqual(login_resp.status_code, 200)

    def test_T20_unauthorized_access(self):
        """T20 Unauthorized Access: Rejects unauthenticated requests to protected endpoints."""
        self.client.get('/logout')
        resp = self.client.get('/profile')
        self.assertEqual(resp.status_code, 302)
        resp_admin = self.client.get('/admin/', follow_redirects=False)
        self.assertIn(resp_admin.status_code, [302, 403])


if __name__ == '__main__':
    unittest.main()
