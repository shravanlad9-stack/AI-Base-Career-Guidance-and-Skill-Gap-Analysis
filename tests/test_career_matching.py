import unittest
import os
import sys

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from ml.model_registry import get_production_model, HybridMatcher
from ml.career_matcher import generate_career_recommendations, calculate_profile_hash, is_recommendation_stale
from ml.explanation_engine import get_match_label

class TestCareerMatching(unittest.TestCase):

    def test_production_model_registry(self):
        matcher = get_production_model()
        self.assertIsInstance(matcher, HybridMatcher)
        self.assertEqual(matcher.name, "Hybrid")

    def test_match_presentation_labels(self):
        self.assertEqual(get_match_label(0.90), "Excellent Match")
        self.assertEqual(get_match_label(0.72), "Strong Match")
        self.assertEqual(get_match_label(0.55), "Moderate Match")
        self.assertEqual(get_match_label(0.30), "Developing Match")

    def test_profile_hash_deterministic(self):
        hash1 = calculate_profile_hash(user_id=1)
        hash2 = calculate_profile_hash(user_id=1)
        self.assertEqual(hash1, hash2)
        self.assertEqual(len(hash1), 64)

    def test_recommendation_generation(self):
        res = generate_career_recommendations(user_id=1, top_k=5, force_recalculate=True)
        self.assertTrue(res['success'])
        self.assertIn('recommendations', res)
        recs = res['recommendations']
        self.assertGreater(len(recs), 0)
        
        top_rec = recs[0]
        self.assertIn('career_id', top_rec)
        self.assertIn('career_name', top_rec)
        self.assertIn('match_score', top_rec)
        self.assertGreaterEqual(top_rec['match_score'], 0.0)
        self.assertLessEqual(top_rec['match_score'], 100.0)

if __name__ == '__main__':
    unittest.main()
