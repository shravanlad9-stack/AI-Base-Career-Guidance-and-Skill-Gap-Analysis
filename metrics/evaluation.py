"""
Evaluation metric suite for career matching models.
Computes Precision, Recall, F1, Precision@K, Recall@K, and NDCG@K.
"""

import pandas as pd
import numpy as np
from metrics.ndcg import calculate_ndcg_at_k as compute_ndcg

def calculate_precision(tp, fp):
    """Calculates Precision = TP / (TP + FP) safely."""
    denom = tp + fp
    if denom == 0:
        return 0.0
    return round(float(tp / denom), 4)

def calculate_recall(tp, fn):
    """Calculates Recall = TP / (TP + FN) safely."""
    denom = tp + fn
    if denom == 0:
        return 0.0
    return round(float(tp / denom), 4)

def calculate_f1(precision, recall):
    """Calculates F1 Score = 2 * P * R / (P + R) safely."""
    denom = precision + recall
    if denom == 0.0:
        return 0.0
    return round(float((2 * precision * recall) / denom), 4)

def calculate_precision_at_k(actual_relevant_ids, predicted_top_k_ids, k=5):
    """
    Calculates Precision@K for a single candidate.
    Relevant recommended careers in top K / K.
    """
    if not predicted_top_k_ids or k <= 0:
        return 0.0
    top_k = list(predicted_top_k_ids)[:k]
    relevant_in_top_k = len(set(top_k).intersection(set(actual_relevant_ids)))
    return round(float(relevant_in_top_k / k), 4)

def calculate_recall_at_k(actual_relevant_ids, predicted_top_k_ids, k=5):
    """
    Calculates Recall@K for a single candidate.
    Relevant recommended careers in top K / Total actual relevant careers.
    """
    if not actual_relevant_ids:
        return 0.0
    if not predicted_top_k_ids or k <= 0:
        return 0.0
    top_k = list(predicted_top_k_ids)[:k]
    relevant_in_top_k = len(set(top_k).intersection(set(actual_relevant_ids)))
    return round(float(relevant_in_top_k / len(actual_relevant_ids)), 4)

def calculate_candidate_ndcg_at_k(gt_relevance_dict, predicted_top_k_ids, k=5):
    """
    Calculates NDCG@K for a single candidate given ground truth relevance dictionary
    {career_id: relevance_label} and predicted top K career_ids.
    """
    top_k = list(predicted_top_k_ids)[:k]
    rel_scores = [gt_relevance_dict.get(cid, 0) for cid in top_k]
    all_gt_scores = list(gt_relevance_dict.values()) if gt_relevance_dict else []
    
    from metrics.ndcg import calculate_dcg_at_k
    dcg = calculate_dcg_at_k(rel_scores, k)
    idcg = calculate_dcg_at_k(sorted(all_gt_scores, reverse=True), k)
    
    if idcg == 0.0:
        return 0.0
    return round(float(dcg / idcg), 4)

def evaluate_model(predictions_df, ground_truth_df, k=5):
    """
    Evaluates model predictions against ground truth dataset.
    
    predictions_df columns: ['model', 'candidate_id', 'career_id', 'score', 'rank']
    ground_truth_df columns: ['candidate_id', 'career_id', 'relevance']
    
    Returns dict:
      precision, recall, f1, precision_at_k, recall_at_k, ndcg_at_k
    """
    # Merge predictions with ground truth
    merged = pd.merge(
        predictions_df,
        ground_truth_df,
        on=['candidate_id', 'career_id'],
        how='left'
    )
    merged['relevance'] = merged['relevance'].fillna(0).astype(int)

    # 1. Global / Classification Metrics at Rank <= K
    # Binary predicted positive if rank <= K, else 0
    top_k_predictions = merged[merged['rank'] <= k].copy()
    
    tp = len(top_k_predictions[top_k_predictions['relevance'] == 1])
    fp = len(top_k_predictions[top_k_predictions['relevance'] == 0])
    
    # Total actual positives in ground truth
    total_positives = len(ground_truth_df[ground_truth_df['relevance'] == 1])
    fn = max(0, total_positives - tp)

    global_precision = calculate_precision(tp, fp)
    global_recall = calculate_recall(tp, fn)
    global_f1 = calculate_f1(global_precision, global_recall)

    # 2. Per-candidate Top-K metrics (P@K, R@K, NDCG@K)
    candidate_ids = merged['candidate_id'].unique()
    
    p_at_k_list = []
    r_at_k_list = []
    ndcg_at_k_list = []

    gt_grouped = ground_truth_df.groupby('candidate_id')

    for cand_id in candidate_ids:
        cand_preds = merged[merged['candidate_id'] == cand_id].sort_values(by='rank')
        top_k_cands = cand_preds[cand_preds['rank'] <= k]['career_id'].tolist()

        cand_gt = gt_grouped.get_group(cand_id) if cand_id in gt_grouped.groups else pd.DataFrame()
        actual_relevant = cand_gt[cand_gt['relevance'] == 1]['career_id'].tolist() if not cand_gt.empty else []
        gt_map = dict(zip(cand_gt['career_id'], cand_gt['relevance'])) if not cand_gt.empty else {}

        pk = calculate_precision_at_k(actual_relevant, top_k_cands, k=k)
        rk = calculate_recall_at_k(actual_relevant, top_k_cands, k=k)
        nk = calculate_candidate_ndcg_at_k(gt_map, top_k_cands, k=k)

        p_at_k_list.append(pk)
        r_at_k_list.append(rk)
        ndcg_at_k_list.append(nk)

    mean_p_at_k = round(float(np.mean(p_at_k_list)), 4) if p_at_k_list else 0.0
    mean_r_at_k = round(float(np.mean(r_at_k_list)), 4) if r_at_k_list else 0.0
    mean_ndcg_at_k = round(float(np.mean(ndcg_at_k_list)), 4) if ndcg_at_k_list else 0.0

    return {
        "precision": global_precision,
        "recall": global_recall,
        "f1": global_f1,
        "precision_at_k": mean_p_at_k,
        "recall_at_k": mean_r_at_k,
        "ndcg_at_k": mean_ndcg_at_k
    }
