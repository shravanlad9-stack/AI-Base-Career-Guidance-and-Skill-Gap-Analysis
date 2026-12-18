"""
Unit and Integration Tests for Career Matching Engine (Master Prompt 7)
AI-Based Career Guidance and Skill Gap Analysis Platform Using Machine Learning

Deterministic Verification for:
- Required Skill Match Calculation (80% Weight)
- Preferred Skill Match Calculation (20% Weight)
- Deterministic Match Score in [0.0, 100.0]
- Zero-skill profile handling
- Exact Canonical identity comparison without false positive substring matches (Java vs JavaScript, C++ vs C#)
- Dynamic recalculation on profile skill updates and career requirement modifications
- API endpoint responses for GET /career-matches and GET /api/career-matches
"""

import unittest
import os
import sys

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from ml.career_matcher import (
    calculate_career_match_index,
    CareerMatcher,
    generate_career_recommendations,
    calculate_profile_hash
)
from ml.model_config import REQUIRED_SKILL_WEIGHT, PREFERRED_SKILL_WEIGHT
from database.db import Database
from app import app


class TestCareerMatchingEngine(unittest.TestCase):

    def setUp(self):
        self.app = app.test_client()
        self.app.testing = True

    # -------------------------------------------------------------
    # TEST 1: Standard 80/20 weighted required/preferred calculation
    # -------------------------------------------------------------
    def test_01_standard_weighted_matching(self):
        """
        Career:
          Required: Java, SQL, Git, OOP
          Preferred: Spring Boot, Docker
        User:
          Java, SQL, Git, Spring Boot
        Expected:
          Required match: 3/4 = 75.0%
          Preferred match: 1/2 = 50.0%
          80/20 weighting: (75 * 0.8) + (50 * 0.2) = 60 + 10 = 70.0%
        """
        user_skills = ["Java", "SQL", "Git", "Spring Boot"]
        req_skills = ["Java", "SQL", "Git", "OOP"]
        pref_skills = ["Spring Boot", "Docker"]

        result = calculate_career_match_index(
            user_skills=user_skills,
            required_skills=req_skills,
            preferred_skills=pref_skills,
            required_weight=0.80,
            preferred_weight=0.20
        )

        self.assertEqual(result["required_skill_match"], 75.0)
        self.assertEqual(result["preferred_skill_match"], 50.0)
        self.assertEqual(result["match_score"], 70.0)
        self.assertEqual(set(result["matched_required_skills"]), {"Java", "SQL", "Git"})
        self.assertEqual(set(result["missing_required_skills"]), {"OOP"})
        self.assertEqual(set(result["matched_preferred_skills"]), {"Spring Boot"})
        self.assertEqual(set(result["missing_preferred_skills"]), {"Docker"})

    # -------------------------------------------------------------
    # TEST 2: 100% Match Case
    # -------------------------------------------------------------
    def test_02_full_100_percent_match(self):
        """
        User possesses all required and preferred skills.
        Expected: 100.0% without artificial capping.
        """
        user_skills = ["Java", "SQL", "Git", "OOP", "Spring Boot", "Docker"]
        req_skills = ["Java", "SQL", "Git", "OOP"]
        pref_skills = ["Spring Boot", "Docker"]

        result = calculate_career_match_index(
            user_skills=user_skills,
            required_skills=req_skills,
            preferred_skills=pref_skills
        )

        self.assertEqual(result["required_skill_match"], 100.0)
        self.assertEqual(result["preferred_skill_match"], 100.0)
        self.assertEqual(result["match_score"], 100.0)
        self.assertEqual(len(result["missing_required_skills"]), 0)
        self.assertEqual(len(result["missing_preferred_skills"]), 0)

    # -------------------------------------------------------------
    # TEST 3: Zero matching skills
    # -------------------------------------------------------------
    def test_03_zero_overlap_matching(self):
        """
        User has Python. Career requires Java, SQL, Git.
        Expected: Required match = 0%, Preferred match = 0%, Final = 0.0%
        """
        user_skills = ["Python"]
        req_skills = ["Java", "SQL", "Git"]
        pref_skills = ["Spring Boot"]

        result = calculate_career_match_index(
            user_skills=user_skills,
            required_skills=req_skills,
            preferred_skills=pref_skills
        )

        self.assertEqual(result["required_skill_match"], 0.0)
        self.assertEqual(result["preferred_skill_match"], 0.0)
        self.assertEqual(result["match_score"], 0.0)
        self.assertEqual(len(result["matched_required_skills"]), 0)
        self.assertEqual(len(result["matched_preferred_skills"]), 0)

    # -------------------------------------------------------------
    # TEST 4: Zero user skills (Empty profile state)
    # -------------------------------------------------------------
    def test_04_empty_user_skills(self):
        """
        Empty user skills vector must return 0.0 score or prompt user rather than fake score.
        """
        result = calculate_career_match_index(
            user_skills=[],
            required_skills=["Java", "SQL"],
            preferred_skills=["Docker"]
        )

        self.assertEqual(result["match_score"], 0.0)
        self.assertEqual(result["required_skill_match"], 0.0)
        self.assertEqual(result["preferred_skill_match"], 0.0)
        self.assertEqual(len(result["matched_required_skills"]), 0)

    # -------------------------------------------------------------
    # TEST 5: Java vs JavaScript distinction
    # -------------------------------------------------------------
    def test_05_java_vs_javascript_no_false_match(self):
        """
        User has 'Java'. Career requires 'JavaScript'.
        Must NOT match as substring.
        """
        result = calculate_career_match_index(
            user_skills=["Java"],
            required_skills=["JavaScript"],
            preferred_skills=[]
        )

        self.assertEqual(result["match_score"], 0.0)
        self.assertEqual(len(result["matched_required_skills"]), 0)
        self.assertIn("JavaScript", result["missing_required_skills"])

    # -------------------------------------------------------------
    # TEST 6: C++ vs C# distinction
    # -------------------------------------------------------------
    def test_06_cpp_vs_csharp_no_false_match(self):
        """
        User has 'C++'. Career requires 'C#'.
        Must NOT match.
        """
        result = calculate_career_match_index(
            user_skills=["C++"],
            required_skills=["C#"],
            preferred_skills=[]
        )

        self.assertEqual(result["match_score"], 0.0)
        self.assertEqual(len(result["matched_required_skills"]), 0)
        self.assertIn("C#", result["missing_required_skills"])

    # -------------------------------------------------------------
    # TEST 7: Career with only required skills
    # -------------------------------------------------------------
    def test_07_only_required_skills_weight_adjustment(self):
        """
        When a career has no preferred skills, required skills take 100% effective weight.
        """
        result = calculate_career_match_index(
            user_skills=["Python", "Django"],
            required_skills=["Python", "Django", "PostgreSQL", "Docker"],
            preferred_skills=[]
        )

        self.assertEqual(result["required_skill_match"], 50.0)
        self.assertEqual(result["preferred_skill_match"], 0.0)
        self.assertEqual(result["match_score"], 50.0)

    # -------------------------------------------------------------
    # TEST 8: Career with only preferred skills
    # -------------------------------------------------------------
    def test_08_only_preferred_skills_weight_adjustment(self):
        """
        When a career has no required skills, preferred skills take 100% effective weight.
        """
        result = calculate_career_match_index(
            user_skills=["Docker"],
            required_skills=[],
            preferred_skills=["Docker", "Kubernetes"]
        )

        self.assertEqual(result["required_skill_match"], 0.0)
        self.assertEqual(result["preferred_skill_match"], 50.0)
        self.assertEqual(result["match_score"], 50.0)

    # -------------------------------------------------------------
    # TEST 9: Dynamic Match Recalculation on User Skill Changes
    # -------------------------------------------------------------
    def test_09_dynamic_skill_addition_and_removal(self):
        """
        Simulate user adding a skill and removing a skill to verify score updates.
        """
        req = ["Java", "SQL", "Git", "Spring Boot"]
        pref = ["Docker"]

        # Initial skills: Java, SQL (2/4 required = 50% * 0.8 = 40.0%)
        initial_res = calculate_career_match_index(["Java", "SQL"], req, pref)
        self.assertEqual(initial_res["match_score"], 40.0)

        # Add Git (3/4 required = 75% * 0.8 = 60.0%)
        updated_res = calculate_career_match_index(["Java", "SQL", "Git"], req, pref)
        self.assertEqual(updated_res["match_score"], 60.0)

        # Add Docker (3/4 required = 75% * 0.8 + 1/1 preferred = 100% * 0.2 = 60 + 20 = 80.0%)
        updated_res_2 = calculate_career_match_index(["Java", "SQL", "Git", "Docker"], req, pref)
        self.assertEqual(updated_res_2["match_score"], 80.0)

        # Remove SQL (2/4 required = 50% * 0.8 + 1/1 preferred = 100% * 0.2 = 40 + 20 = 60.0%)
        updated_res_3 = calculate_career_match_index(["Java", "Git", "Docker"], req, pref)
        self.assertEqual(updated_res_3["match_score"], 60.0)

    # -------------------------------------------------------------
    # TEST 10: Dynamic Career Requirements Change
    # -------------------------------------------------------------
    def test_10_career_requirement_change_updates_score(self):
        """
        If administrator modifies career required skills from 4 to 2, user score adjusts.
        """
        user_skills = ["Java", "SQL"]
        
        # Requirements version A (4 skills): Java, SQL, Git, OOP -> 2/4 = 50% * 0.8 = 40.0%
        res_a = calculate_career_match_index(user_skills, ["Java", "SQL", "Git", "OOP"], ["Docker"])
        self.assertEqual(res_a["match_score"], 40.0)

        # Requirements version B (2 skills): Java, SQL -> 2/2 = 100% * 0.8 = 80.0%
        res_b = calculate_career_match_index(user_skills, ["Java", "SQL"], ["Docker"])
        self.assertEqual(res_b["match_score"], 80.0)

    # -------------------------------------------------------------
    # TEST 11: End-to-End Recommendations Engine API Integration
    # -------------------------------------------------------------
    def test_11_career_matcher_evaluation_pipeline(self):
        """
        Test CareerMatcher.evaluate_user_for_careers in-memory calculation.
        """
        matcher = CareerMatcher()
        career_list = [
            {
                "career_id": 101,
                "title": "Java Backend Engineer",
                "category": "Software Engineering",
                "description": "Build high-throughput backend services in Java",
                "required_skills": ["Java", "Spring Boot", "SQL", "Git"],
                "preferred_skills": ["Docker", "Kubernetes"]
            },
            {
                "career_id": 102,
                "title": "Frontend React Developer",
                "category": "Frontend Development",
                "description": "Design modern user interfaces",
                "required_skills": ["JavaScript", "React", "HTML5", "CSS3"],
                "preferred_skills": ["TypeScript"]
            }
        ]

        candidate_skills = ["Java", "Spring Boot", "SQL", "Git", "Docker"]
        results = matcher.evaluate_user_for_careers(candidate_skills, career_list)

        self.assertEqual(len(results), 2)
        top_rec = results[0]
        self.assertEqual(top_rec["career_id"], 101)
        self.assertEqual(top_rec["career_name"], "Java Backend Engineer")
        # Required: 4/4 = 100% * 0.80 = 80.0%, Preferred: 1/2 = 50% * 0.20 = 10.0% -> Total 90.0%
        self.assertEqual(top_rec["required_skill_match"], 100.0)
        self.assertEqual(top_rec["preferred_skill_match"], 50.0)
        self.assertEqual(top_rec["match_score"], 90.0)

    # -------------------------------------------------------------
    # TEST 12: GET /career-matches API Endpoint
    # -------------------------------------------------------------
    def test_12_career_matches_api_endpoint(self):
        """
        Verify authenticated GET /career-matches endpoint.
        """
        with self.app as client:
            with client.session_transaction() as sess:
                sess['user_id'] = 1
                sess['user_role'] = 'student'

            response = client.get('/career-matches')
            self.assertEqual(response.status_code, 200)
            data = response.get_json()
            self.assertTrue(data.get('success', False))
            self.assertIn('matches', data)
            self.assertIn('matching_formula', data)
            self.assertEqual(data['matching_formula']['required_skill_weight'], 0.80)
            self.assertEqual(data['matching_formula']['preferred_skill_weight'], 0.20)


if __name__ == '__main__':
    unittest.main()
