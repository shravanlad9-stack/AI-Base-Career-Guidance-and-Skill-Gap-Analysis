import unittest
import os
import sys

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from ml.skill_gap import SkillGapAnalyzer

class TestSkillGapAnalysis(unittest.TestCase):

    def setUp(self):
        self.analyzer = SkillGapAnalyzer()

    def test_skill_gap_calculation(self):
        analysis = self.analyzer.analyze_skill_gap(user_id=1, career_id=10)
        self.assertIsNotNone(analysis)
        self.assertIn('career_id', analysis)
        self.assertIn('career_name', analysis)
        self.assertIn('skill_coverage', analysis)
        self.assertIn('readiness_label', analysis)
        self.assertIn('matched_skills', analysis)
        self.assertIn('missing_skills', analysis)
        
        score = analysis['skill_coverage']
        self.assertGreaterEqual(score, 0.0)
        self.assertLessEqual(score, 100.0)

if __name__ == '__main__':
    unittest.main()
