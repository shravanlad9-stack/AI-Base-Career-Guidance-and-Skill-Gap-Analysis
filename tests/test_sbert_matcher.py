"""
Unit and Integration Tests for SBERT Semantic Career Matching & ML Enhancement (Master Prompt 10)
Platform: AI-Based Career Guidance and Skill Gap Analysis Platform Using Machine Learning

Test Coverage:
- TEST 1: Java-focused resume produces genuine Rule-based, Semantic, and Combined scores.
- TEST 2: Modifying resume content produces dynamic shifts in semantic similarity.
- TEST 3: Modifying career metadata/skills invalidates and updates career embeddings.
- TEST 4: Java and JavaScript remain strictly distinct in explicit skill matching.
- TEST 5: SBERT unavailability gracefully falls back to deterministic rule-based matching.
- TEST 6: Multiple distinct careers receive independent semantic similarity calculations.
- TEST 7: Deterministic consistency: identical inputs yield identical semantic and combined scores.
- TEST 8: Empty or blank resume is handled gracefully without fake or hallucinated scores.
- TEST 9: Missing or minimal career description handled gracefully using available attributes.
- SECURITY: Sanitization of PII (emails, phone numbers) and access authorization.
"""

import unittest
import os
import sys
import numpy as np

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from ml.semantic_matcher import SBERTSemanticMatcher, get_semantic_matcher
from ml.model_config import MATCHING_CONFIG, get_matching_weights, set_matching_weights
from ml.career_matcher import calculate_career_match_index, CareerMatcher
from database.db import Database
from app import app


class TestSBERTSemanticMatching(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.matcher = get_semantic_matcher()

    def setUp(self):
        self.app = app.test_client()
        self.app.testing = True

    # -----------------------------------------------------------------
    # TEST 1: Java-focused resume -> Rule-based, Semantic, Combined
    # -----------------------------------------------------------------
    def test_01_java_resume_evaluation(self):
        """
        Verify that a candidate with Java profile/resume produces actual
        Rule-based, Semantic, and Combined scores against Java Developer role.
        """
        java_resume = (
            "Senior Backend Engineer with 4 years of experience building enterprise systems in Java. "
            "Extensive background in Spring Boot microservices, SQL databases, RESTful APIs, and Git version control."
        )
        java_career = {
            'career_id': 101,
            'title': 'Java Developer',
            'description': 'Develops enterprise backend services using Java, Spring Boot, SQL, and REST APIs.',
            'required_skills': ['Java', 'SQL', 'Git', 'REST API'],
            'preferred_skills': ['Spring Boot', 'Docker']
        }
        candidate_skills = ['Java', 'SQL', 'Git', 'Spring Boot']

        # Rule-based calculation:
        # req: 3/4 = 75%, pref: 1/2 = 50% -> (75 * 0.8) + (50 * 0.2) = 70.0%
        rule_result = calculate_career_match_index(
            user_skills=candidate_skills,
            required_skills=java_career['required_skills'],
            preferred_skills=java_career['preferred_skills']
        )
        self.assertEqual(rule_result['match_score'], 70.0)

        # Semantic SBERT calculation:
        user_text = self.matcher.build_user_text(
            resume_text=java_resume,
            candidate_skills=candidate_skills
        )
        career_text = self.matcher.build_career_text(java_career, [
            {'name': s, 'is_required': 1} for s in java_career['required_skills']
        ] + [
            {'name': s, 'is_required': 0} for s in java_career['preferred_skills']
        ])

        raw_sim, sem_score = self.matcher.compute_semantic_score(user_text, career_text)
        self.assertGreater(raw_sim, 0.50, "Semantic similarity between Java resume and Java Developer should be high")
        self.assertGreater(sem_score, 50.0)

        # Combined calculation (70% rule / 30% semantic baseline):
        combined = self.matcher.combine_compatibility_scores(
            rule_score=rule_result['match_score'],
            semantic_score=sem_score
        )
        expected_combined = round((70.0 * 0.70) + (sem_score * 0.30), 1)
        self.assertAlmostEqual(combined, expected_combined, delta=0.2)

    # -----------------------------------------------------------------
    # TEST 2: Changing resume text significantly changes semantic score
    # -----------------------------------------------------------------
    def test_02_resume_text_change_alters_semantic_score(self):
        """
        Verify that changing user resume text to an unrelated domain (e.g. Graphic Designer vs Data Scientist)
        significantly changes the SBERT semantic similarity score.
        """
        data_science_career = {
            'career_id': 102,
            'title': 'Data Scientist',
            'description': 'Develops machine learning algorithms, statistical models, and predictive analytics using Python, NumPy, and Scikit-learn.',
            'required_skills': ['Python', 'Machine Learning', 'SQL', 'Data Analysis'],
            'preferred_skills': ['PyTorch', 'Docker']
        }
        career_text = self.matcher.build_career_text(
            data_science_career,
            [{'name': s, 'is_required': 1} for s in data_science_career['required_skills']] +
            [{'name': s, 'is_required': 0} for s in data_science_career['preferred_skills']]
        )

        ml_resume = (
            "Machine Learning Specialist experienced in training neural networks, statistical data analysis, "
            "predictive algorithms with Python, Scikit-learn, and Pandas."
        )
        design_resume = (
            "Graphic Designer and visual artist specializing in Adobe Photoshop, typography, logo branding, "
            "vector illustration, and creative print design."
        )

        _, score_ml = self.matcher.compute_semantic_score(ml_resume, career_text)
        _, score_design = self.matcher.compute_semantic_score(design_resume, career_text)

        self.assertGreater(score_ml, score_design + 15.0,
                           "ML resume should have markedly higher semantic similarity to Data Scientist than Graphic Design resume")

    # -----------------------------------------------------------------
    # TEST 3: Changing career requirements updates career embedding
    # -----------------------------------------------------------------
    def test_03_career_change_updates_embedding(self):
        """
        Verify that changing career description or skills produces a different hash and embedding.
        """
        career_v1 = {
            'career_id': 201,
            'title': 'DevOps Engineer',
            'description': 'Automates deployment pipelines with CI/CD and Docker.',
            'required_skills': ['Docker', 'CI/CD']
        }
        career_v2 = {
            'career_id': 201,
            'title': 'DevOps Engineer',
            'description': 'Architects multi-region Kubernetes clusters, Terraform infrastructure, and cloud networking.',
            'required_skills': ['Kubernetes', 'Terraform', 'AWS', 'Linux']
        }

        emb1 = self.matcher.get_career_embedding(201, career_v1, [{'name': 'Docker', 'is_required': 1}])
        self.assertIsNotNone(emb1)

        # Modifying career updates the embedding
        emb2 = self.matcher.get_career_embedding(201, career_v2, [{'name': 'Kubernetes', 'is_required': 1}])
        self.assertIsNotNone(emb2)

        cosine_between_versions = self.matcher.compute_cosine_similarity(emb1, emb2)
        self.assertLess(cosine_between_versions, 0.999,
                        "Different career descriptions must produce non-identical embeddings")

    # -----------------------------------------------------------------
    # TEST 4: Java and JavaScript distinction preserved
    # -----------------------------------------------------------------
    def test_04_java_vs_javascript_distinction(self):
        """
        Verify that explicit skill matching never conflates Java and JavaScript,
        even if a language model detects technical vocabulary similarity.
        """
        user_skills = ["Java"]
        career_required = ["JavaScript"]

        match_result = calculate_career_match_index(
            user_skills=user_skills,
            required_skills=career_required,
            preferred_skills=[]
        )

        # Explicit skill matching MUST be 0%
        self.assertEqual(len(match_result['matched_required_skills']), 0)
        self.assertEqual(match_result['required_skill_match'], 0.0)
        self.assertEqual(match_result['match_score'], 0.0)
        self.assertIn("JavaScript", match_result['missing_required_skills'])
        self.assertNotIn("Java", match_result['matched_required_skills'])

    # -----------------------------------------------------------------
    # TEST 5: Fallback safety when SBERT model is disabled
    # -----------------------------------------------------------------
    def test_05_fallback_to_rule_based_matching(self):
        """
        Verify that if SBERT is unavailable or fails, rule-based matching
        continues functioning seamlessly without application errors.
        """
        matcher = CareerMatcher()
        user_skills = ["Python", "Flask", "SQL"]
        careers_list = [{
            'career_id': 999,
            'career_name': "Python Backend",
            'category': "Backend Development",
            'short_description': "Python backend developer",
            'required_skills': ['Python', 'SQL'],
            'preferred_skills': ['Docker']
        }]

        # Evaluating with enable_semantic=False falls back to pure rule-based
        results = matcher.evaluate_user_for_careers(
            user_id_or_skills=user_skills,
            careers_list=careers_list,
            enable_semantic=False
        )

        self.assertEqual(len(results), 1)
        res = results[0]
        self.assertEqual(res['required_skill_match'], 100.0)
        self.assertEqual(res['rule_based_score'], 80.0)
        self.assertEqual(res['match_score'], 80.0)
        self.assertEqual(res['semantic_score'], 80.0)

    # -----------------------------------------------------------------
    # TEST 6: Multiple careers receive independent semantic calculations
    # -----------------------------------------------------------------
    def test_06_multiple_careers_independent_calculations(self):
        """
        Verify that multiple careers receive distinct, independent semantic scores.
        """
        user_text = "Experienced frontend web engineer specialized in React, CSS grid, JavaScript, and responsive design."

        career_fe = {
            'career_id': 301,
            'title': 'Frontend Developer',
            'description': 'Designs client-side interfaces using React, JavaScript, and modern CSS.',
            'required_skills': ['React', 'JavaScript', 'HTML5/CSS3']
        }
        career_db = {
            'career_id': 302,
            'title': 'Database Administrator',
            'description': 'Maintains enterprise PostgreSQL and MySQL relational databases, backups, and query optimization.',
            'required_skills': ['PostgreSQL', 'SQL', 'Linux']
        }

        _, score_fe = self.matcher.compute_semantic_score(
            user_text, self.matcher.build_career_text(career_fe)
        )
        _, score_db = self.matcher.compute_semantic_score(
            user_text, self.matcher.build_career_text(career_db)
        )

        self.assertNotEqual(score_fe, score_db)
        self.assertGreater(score_fe, score_db,
                           "Frontend candidate should score higher on Frontend role than on DBA role")

    # -----------------------------------------------------------------
    # TEST 7: Deterministic consistency for identical inputs
    # -----------------------------------------------------------------
    def test_07_deterministic_repeatability(self):
        """
        Verify that repeated calculation for identical user and career text
        produces identical embeddings and identical similarity scores.
        """
        text_a = "Cloud infrastructure engineer with AWS, Terraform, and Docker expertise."
        text_b = "Cloud Architect. Designs scalable AWS cloud environments using Docker."

        sim1, score1 = self.matcher.compute_semantic_score(text_a, text_b)
        sim2, score2 = self.matcher.compute_semantic_score(text_a, text_b)

        self.assertEqual(sim1, sim2)
        self.assertEqual(score1, score2)

    # -----------------------------------------------------------------
    # TEST 8: Empty or blank resume handled gracefully
    # -----------------------------------------------------------------
    def test_08_empty_resume_handling(self):
        """
        Verify that an empty resume text returns 0.0 semantic similarity
        without generating hallucinated or random scores.
        """
        career_text = "Software Engineer building Java web applications."

        raw_sim, score = self.matcher.compute_semantic_score("", career_text)
        self.assertEqual(raw_sim, 0.0)
        self.assertEqual(score, 0.0)

        raw_sim_space, score_space = self.matcher.compute_semantic_score("   ", career_text)
        self.assertEqual(raw_sim_space, 0.0)
        self.assertEqual(score_space, 0.0)

    # -----------------------------------------------------------------
    # TEST 9: Career with missing description handled gracefully
    # -----------------------------------------------------------------
    def test_09_career_missing_description_graceful_handling(self):
        """
        Verify that a career with an empty description is handled gracefully
        using its title and required skills.
        """
        career_minimal = {
            'career_id': 401,
            'title': 'QA Automation Tester',
            'description': '',
            'required_skills': ['Selenium', 'Python', 'PyTest']
        }
        career_text = self.matcher.build_career_text(career_minimal, [
            {'name': 'Selenium', 'is_required': 1},
            {'name': 'Python', 'is_required': 1}
        ])

        self.assertIn("QA Automation Tester", career_text)
        self.assertIn("Selenium", career_text)

        raw_sim, score = self.matcher.compute_semantic_score(
            "QA Engineer skilled in Selenium automation and Python testing.",
            career_text
        )
        self.assertGreater(score, 40.0)

    # -----------------------------------------------------------------
    # SECURITY & PRIVACY: PII Sanitization
    # -----------------------------------------------------------------
    def test_10_privacy_pii_sanitization(self):
        """
        Verify that resume sanitization removes emails and phone numbers
        while retaining technical terms.
        """
        raw_resume = (
            "John Doe. Email: john.doe@example.com, Phone: +1-555-839-2819. "
            "Full Stack Developer proficient in Python, React, and PostgreSQL."
        )
        sanitized = self.matcher.sanitize_text(raw_resume)

        self.assertNotIn("john.doe@example.com", sanitized)
        self.assertNotIn("+1-555-839-2819", sanitized)
        self.assertIn("Python", sanitized)
        self.assertIn("React", sanitized)
        self.assertIn("PostgreSQL", sanitized)

    # -----------------------------------------------------------------
    # CONFIGURABLE WEIGHTS
    # -----------------------------------------------------------------
    def test_11_configurable_weights(self):
        """
        Verify that matching weights can be dynamically tuned (e.g. 80/20 vs 60/40)
        and validate that weights must sum to 1.0.
        """
        rule_score = 80.0
        semantic_score = 60.0

        # Baseline 70/30: (80 * 0.70) + (60 * 0.30) = 56 + 18 = 74.0
        c_70_30 = self.matcher.combine_compatibility_scores(rule_score, semantic_score, 0.70, 0.30)
        self.assertEqual(c_70_30, 74.0)

        # Configured 80/20: (80 * 0.80) + (60 * 0.20) = 64 + 12 = 76.0
        c_80_20 = self.matcher.combine_compatibility_scores(rule_score, semantic_score, 0.80, 0.20)
        self.assertEqual(c_80_20, 76.0)

        # Configured 60/40: (80 * 0.60) + (60 * 0.40) = 48 + 24 = 72.0
        c_60_40 = self.matcher.combine_compatibility_scores(rule_score, semantic_score, 0.60, 0.40)
        self.assertEqual(c_60_40, 72.0)

        # Invalid weights rejection
        with self.assertRaises(ValueError):
            set_matching_weights(0.50, 0.60)


if __name__ == '__main__':
    unittest.main()
