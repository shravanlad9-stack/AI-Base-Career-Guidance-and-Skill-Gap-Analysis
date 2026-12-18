"""
Metric module for Normalized Discounted Cumulative Gain (NDCG@K).
"""

import math
import numpy as np

def calculate_dcg_at_k(relevances, k):
    """
    Calculates Discounted Cumulative Gain (DCG) at K.
    relevances: List or array of relevance scores for ranked items.
    k: Cut-off rank position.
    """
    relevances = np.asarray(relevances, dtype=float)[:k]
    if not relevances.size:
        return 0.0
    
    # DCG@K formula: sum(rel_i / log2(i + 1)) for i in 1..k
    discounts = np.log2(np.arange(2, len(relevances) + 2))
    return float(np.sum(relevances / discounts))

def calculate_idcg_at_k(relevances, k):
    """
    Calculates Ideal Discounted Cumulative Gain (IDCG) at K by sorting relevances descending.
    """
    sorted_relevances = sorted(relevances, reverse=True)
    return calculate_dcg_at_k(sorted_relevances, k)

def calculate_ndcg_at_k(relevances, k):
    """
    Calculates Normalized Discounted Cumulative Gain (NDCG) at K.
    relevances: Ordered list of relevance labels for model-predicted rankings.
    k: Cut-off rank position.
    Returns value between 0.0 and 1.0 (or 0.0 if IDCG is zero).
    """
    idcg = calculate_idcg_at_k(relevances, k)
    if idcg == 0.0:
        return 0.0
    dcg = calculate_dcg_at_k(relevances, k)
    return round(dcg / idcg, 4)
