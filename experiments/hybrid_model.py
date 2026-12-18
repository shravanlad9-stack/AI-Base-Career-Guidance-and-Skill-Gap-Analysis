"""
Proposed Hybrid Career Matching Model.
Combines Weighted Skill Coverage (35%), SBERT Semantic Embedding Similarity (45%),
and TF-IDF Baseline Vector Similarity (20%).
"""

import os
import sys

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from ml.experiment_config import (
    HYBRID_WEIGHT_TFIDF, HYBRID_WEIGHT_SBERT, HYBRID_WEIGHT_SKILL_MATCH
)
from experiments.tfidf_model import rank_careers_tfidf
from experiments.sbert_model import rank_careers_sbert
from ml.skill_normalizer import SkillNormalizer

def compute_weighted_skill_coverage_exp(candidate_skills_str, career_skills_raw):
    """
    Computes weighted skill match coverage ratio:
    W(U, J) = sum(w_i * match_i) / sum(w_i) * 100%
    where w_i is skill importance rating (1 to 5).
    """
    if isinstance(candidate_skills_str, str):
        cand_skills_list = [s.strip() for s in candidate_skills_str.split(';') if s.strip()]
    elif isinstance(candidate_skills_str, list):
        cand_skills_list = candidate_skills_str
    else:
        cand_skills_list = []

    cand_set = set([SkillNormalizer.normalize_skill(s) for s in cand_skills_list if SkillNormalizer.normalize_skill(s)])

    if isinstance(career_skills_raw, str):
        req_skills_list = [s.strip() for s in career_skills_raw.split(';') if s.strip()]
        req_items = [{'skill_name': s, 'importance': 3} for s in req_skills_list]
    elif isinstance(career_skills_raw, list):
        req_items = career_skills_raw
    else:
        req_items = []

    if not req_items:
        return 0.0

    total_weight = 0
    matched_weight = 0

    for item in req_items:
        s_name = item['skill_name'] if isinstance(item, dict) else str(item)
        imp = item.get('importance', 3) if isinstance(item, dict) else 3
        total_weight += imp

        norm_s = SkillNormalizer.normalize_skill(s_name)
        if norm_s in cand_set:
            matched_weight += imp

    if total_weight == 0:
        return 0.0

    return round((matched_weight / total_weight) * 100.0, 4)

def rank_careers_hybrid(candidate, careers):
    """
    Ranks careers for a given candidate using the composite Hybrid formula:
    HybridScore = 0.20 * TFIDF + 0.45 * SBERT + 0.35 * SkillMatch
    """
    tfidf_results = rank_careers_tfidf(candidate, careers)
    sbert_results = rank_careers_sbert(candidate, careers)

    tfidf_map = {r['career_id']: r['score'] for r in tfidf_results}
    sbert_map = {r['career_id']: r['score'] for r in sbert_results}

    cand_skills = candidate.get('skills', '')

    hybrid_results = []
    for career in careers:
        cid = int(career.get('career_id') or career.get('id'))
        tfidf_score = tfidf_map.get(cid, 0.0)
        sbert_score = sbert_map.get(cid, 0.0)

        car_skills = career.get('required_skills', '')
        skill_score = compute_weighted_skill_coverage_exp(cand_skills, car_skills)

        hybrid_score = round(
            (HYBRID_WEIGHT_TFIDF * tfidf_score) +
            (HYBRID_WEIGHT_SBERT * sbert_score) +
            (HYBRID_WEIGHT_SKILL_MATCH * skill_score),
            4
        )

        hybrid_results.append({
            'career_id': cid,
            'score': hybrid_score,
            'tfidf_component': tfidf_score,
            'sbert_component': sbert_score,
            'skill_component': skill_score
        })

    hybrid_results.sort(key=lambda x: x['score'], reverse=True)
    for rank_idx, res in enumerate(hybrid_results, start=1):
        res['rank'] = rank_idx

    return hybrid_results

def batch_rank_careers_hybrid(candidates, careers):
    """
    Batch implementation of Hybrid Model for high performance evaluation across dataset.
    Returns dict mapping (cand_id, car_id) -> {'score': float, 'rank': int}
    """
    from experiments.sbert_model import batch_rank_careers_sbert
    sbert_map = batch_rank_careers_sbert(candidates, careers)

    results_map = {}

    for cand in candidates:
        cand_id = int(cand['candidate_id'])
        tfidf_res = rank_careers_tfidf(cand, careers)
        tfidf_dict = {r['career_id']: r['score'] for r in tfidf_res}
        cand_skills = cand.get('skills', '')

        cand_scores = []
        for car in careers:
            car_id = int(car.get('career_id') or car.get('id'))
            tfidf_s = tfidf_dict.get(car_id, 0.0)
            sbert_s = sbert_map.get((cand_id, car_id), {}).get('score', 0.0)
            car_skills = car.get('required_skills', '')
            skill_s = compute_weighted_skill_coverage_exp(cand_skills, car_skills)

            hybrid_s = round(
                (HYBRID_WEIGHT_TFIDF * tfidf_s) +
                (HYBRID_WEIGHT_SBERT * sbert_s) +
                (HYBRID_WEIGHT_SKILL_MATCH * skill_s),
                4
            )
            cand_scores.append((car_id, hybrid_s))

        cand_scores.sort(key=lambda x: x[1], reverse=True)
        for rank_idx, (car_id, score) in enumerate(cand_scores, start=1):
            results_map[(cand_id, car_id)] = {'score': score, 'rank': rank_idx}

    return results_map

