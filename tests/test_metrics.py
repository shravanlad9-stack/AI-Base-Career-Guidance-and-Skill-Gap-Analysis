import unittest
import os
import sys

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from metrics.evaluation import (
    calculate_precision, calculate_recall, calculate_f1,
    calculate_precision_at_k, calculate_recall_at_k, calculate_candidate_ndcg_at_k
)
from metrics.ndcg import calculate_dcg_at_k, calculate_ndcg_at_k

class TestMetrics(unittest.TestCase):

    def test_precision_recall_f1(self):
        p = calculate_precision(tp=8, fp=2)
        self.assertEqual(p, 0.80)

        r = calculate_recall(tp=8, fn=2)
        self.assertEqual(r, 0.80)

        f1 = calculate_f1(precision=0.80, recall=0.80)
        self.assertEqual(f1, 0.80)

        # Zero denominator safety checks
        self.assertEqual(calculate_precision(0, 0), 0.0)
        self.assertEqual(calculate_recall(0, 0), 0.0)
        self.assertEqual(calculate_f1(0.0, 0.0), 0.0)

    def test_precision_recall_at_k(self):
        actual_relevant = [10, 12, 15]
        predicted_top_k = [10, 11, 12, 14, 16] # 2 relevant in top 5
        
        pk = calculate_precision_at_k(actual_relevant, predicted_top_k, k=5)
        self.assertEqual(pk, 0.40) # 2/5 = 0.4

        rk = calculate_recall_at_k(actual_relevant, predicted_top_k, k=5)
        self.assertEqual(rk, 0.6667) # 2/3 = 0.6667

    def test_ndcg_calculation_and_edge_cases(self):
        rel_dict = {10: 1, 12: 1, 15: 1}
        pred_top_5 = [10, 12, 15, 11, 14]
        ndcg = calculate_candidate_ndcg_at_k(rel_dict, pred_top_5, k=5)
        self.assertEqual(ndcg, 1.0)

        # Edge case: No relevant careers exist (IDCG = 0)
        empty_rel_dict = {}
        ndcg_zero = calculate_candidate_ndcg_at_k(empty_rel_dict, pred_top_5, k=5)
        self.assertEqual(ndcg_zero, 0.0)

if __name__ == '__main__':
    unittest.main()
