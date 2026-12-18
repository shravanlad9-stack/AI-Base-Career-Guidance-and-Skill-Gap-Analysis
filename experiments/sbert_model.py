"""
SBERT Semantic Embedding Career Matching Model.
Uses SentenceTransformers ('all-MiniLM-L6-v2') 384-dimensional dense vectors
and cosine similarity for semantic matching.
"""

import os
import sys
import numpy as np
import logging

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from ml.experiment_config import SBERT_MODEL_NAME

logger = logging.getLogger(__name__)

# Global singleton model cache to prevent reload overhead
_SBERT_MODEL = None

def get_sbert_model():
    """Singleton getter for SentenceTransformer model."""
    global _SBERT_MODEL
    if _SBERT_MODEL is None:
        try:
            from sentence_transformers import SentenceTransformer
            _SBERT_MODEL = SentenceTransformer(SBERT_MODEL_NAME)
        except Exception as e:
            logger.error(f"Failed to load SentenceTransformer model {SBERT_MODEL_NAME}: {e}")
            _SBERT_MODEL = None
    return _SBERT_MODEL

def build_candidate_sbert_text(candidate):
    """Format candidate text for SBERT encoder."""
    skills = candidate.get('skills', '')
    if isinstance(skills, list):
        skills = ", ".join(skills)
    edu = candidate.get('education', '')
    proj = candidate.get('projects', '')
    interest = candidate.get('career_interest', '')
    return f"Candidate profile with skills: {skills}. Education: {edu}. Projects: {proj}. Career Interest: {interest}"

def build_career_sbert_text(career):
    """Format career text for SBERT encoder."""
    name = career.get('career_name', '')
    cat = career.get('category', '')
    desc = career.get('description', '') or career.get('short_description', '')
    skills = career.get('required_skills', '')
    if isinstance(skills, list):
        skills = ", ".join([s['skill_name'] if isinstance(s, dict) else str(s) for s in skills])
    return f"Career Role {name} in {cat}: {desc}. Key required skills: {skills}"

def rank_careers_sbert(candidate, careers):
    """
    Ranks careers using SBERT sentence embeddings and cosine similarity.
    """
    model = get_sbert_model()
    if model is None:
        results = []
        for rank_idx, car in enumerate(careers, start=1):
            cid = car.get('career_id') or car.get('id')
            results.append({'career_id': int(cid), 'score': 0.0, 'rank': rank_idx})
        return results

    cand_text = build_candidate_sbert_text(candidate)
    career_texts = [build_career_sbert_text(c) for c in careers]

    all_texts = [cand_text] + career_texts
    embeddings = model.encode(all_texts, convert_to_numpy=True, show_progress_bar=False)

    cand_emb = embeddings[0]
    career_embs = embeddings[1:]

    cand_norm = np.linalg.norm(cand_emb)
    results = []

    for idx, career in enumerate(careers):
        cid = career.get('career_id') or career.get('id')
        car_emb = career_embs[idx]
        car_norm = np.linalg.norm(car_emb)

        if cand_norm > 0 and car_norm > 0:
            sim = float(np.dot(cand_emb, car_emb) / (cand_norm * car_norm))
        else:
            sim = 0.0

        score = round(max(0.0, sim) * 100.0, 4)
        results.append({
            'career_id': int(cid),
            'score': score
        })

    results.sort(key=lambda x: x['score'], reverse=True)
    for rank_idx, res in enumerate(results, start=1):
        res['rank'] = rank_idx

    return results

def batch_rank_careers_sbert(candidates, careers):
    """
    High performance batch encoder: Encodes all candidates and careers in a single batch matrix operation.
    Returns: dict mapping (cand_id, car_id) -> {'score': float, 'rank': int}
    """
    model = get_sbert_model()
    if model is None:
        res_map = {}
        for cand in candidates:
            cand_id = int(cand['candidate_id'])
            for rank_idx, car in enumerate(careers, start=1):
                car_id = int(car.get('career_id') or car.get('id'))
                res_map[(cand_id, car_id)] = {'score': 0.0, 'rank': rank_idx}
        return res_map

    cand_texts = [build_candidate_sbert_text(c) for c in candidates]
    career_texts = [build_career_sbert_text(c) for c in careers]

    cand_embs = model.encode(cand_texts, convert_to_numpy=True, show_progress_bar=False)
    career_embs = model.encode(career_texts, convert_to_numpy=True, show_progress_bar=False)

    # Normalize vectors
    cand_norms = np.linalg.norm(cand_embs, axis=1, keepdims=True)
    cand_norms[cand_norms == 0] = 1e-10
    cand_normed = cand_embs / cand_norms

    car_norms = np.linalg.norm(career_embs, axis=1, keepdims=True)
    car_norms[car_norms == 0] = 1e-10
    car_normed = career_embs / car_norms

    # Matrix multiplication for cosine similarity (NumCandidates x NumCareers)
    sim_matrix = np.matmul(cand_normed, car_normed.T)

    results_map = {}
    for i, cand in enumerate(candidates):
        cand_id = int(cand['candidate_id'])
        cand_scores = []
        for j, car in enumerate(careers):
            car_id = int(car.get('career_id') or car.get('id'))
            sim = float(sim_matrix[i, j])
            score = round(max(0.0, sim) * 100.0, 4)
            cand_scores.append((car_id, score))

        cand_scores.sort(key=lambda x: x[1], reverse=True)
        for rank_idx, (car_id, score) in enumerate(cand_scores, start=1):
            results_map[(cand_id, car_id)] = {'score': score, 'rank': rank_idx}

    return results_map

