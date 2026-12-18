"""
Word2Vec Baseline Career Matching Model.
Trains or loads Word2Vec embeddings, computes mean token vector representations,
calculates cosine similarity, and ranks careers. Handles OOV words safely.
"""

import os
import sys
import re
import numpy as np

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from ml.experiment_config import RANDOM_STATE

try:
    from gensim.models import Word2Vec
    GENSIM_AVAILABLE = True
except ImportError:
    GENSIM_AVAILABLE = False

def preprocess_tokens(text):
    """Clean and tokenize text into list of normalized words."""
    if not text or not isinstance(text, str):
        return []
    cleaned = re.sub(r'[^a-zA-Z0-9\+\#\.]', ' ', text.lower())
    return [w for w in cleaned.split() if w]

def extract_candidate_tokens(candidate):
    """Extract token list from candidate profile."""
    skills = candidate.get('skills', '')
    if isinstance(skills, list):
        skills = " ".join(skills)
    text = f"{skills} {candidate.get('education', '')} {candidate.get('projects', '')} {candidate.get('career_interest', '')}"
    return preprocess_tokens(text)

def extract_career_tokens(career):
    """Extract token list from career profile."""
    name = career.get('career_name', '')
    cat = career.get('category', '')
    desc = career.get('description', '') or career.get('short_description', '')
    skills = career.get('required_skills', '')
    if isinstance(skills, list):
        skills = " ".join([s['skill_name'] if isinstance(s, dict) else str(s) for s in skills])
    text = f"{name} {cat} {desc} {skills}"
    return preprocess_tokens(text)

class Word2VecCareerMatcher:
    """
    Word2Vec representation and similarity engine.
    """
    def __init__(self, vector_size=100, window=5, min_count=1, seed=RANDOM_STATE):
        self.vector_size = vector_size
        self.window = window
        self.min_count = min_count
        self.seed = seed
        self.model = None

    def fit(self, corpus_sentences):
        """Fit Word2Vec model on domain corpus sentences."""
        if not GENSIM_AVAILABLE:
            return
        self.model = Word2Vec(
            sentences=corpus_sentences,
            vector_size=self.vector_size,
            window=self.window,
            min_count=self.min_count,
            workers=1,
            seed=self.seed
        )

    def get_document_vector(self, tokens):
        """Average word vectors for tokens present in Word2Vec vocabulary."""
        if not GENSIM_AVAILABLE or self.model is None or not tokens:
            return np.zeros(self.vector_size)

        valid_vecs = []
        vocab = self.model.wv
        for token in tokens:
            if token in vocab:
                valid_vecs.append(vocab[token])

        if not valid_vecs:
            return np.zeros(self.vector_size)

        return np.mean(valid_vecs, axis=0)

    def compute_cosine_similarity(self, vec1, vec2):
        """Computes cosine similarity between two dense vectors."""
        norm1 = np.linalg.norm(vec1)
        norm2 = np.linalg.norm(vec2)
        if norm1 == 0.0 or norm2 == 0.0:
            return 0.0
        return float(np.dot(vec1, vec2) / (norm1 * norm2))

def rank_careers_word2vec(candidate, careers, all_candidates=None):
    """
    Ranks careers using Word2Vec mean embedding cosine similarity.
    """
    if not GENSIM_AVAILABLE:
        # Return fallback rankings with documented limitation
        results = []
        for rank_idx, car in enumerate(careers, start=1):
            cid = car.get('career_id') or car.get('id')
            results.append({'career_id': int(cid), 'score': 0.0, 'rank': rank_idx})
        return results

    # Build corpus for Word2Vec training
    sentences = [extract_career_tokens(c) for c in careers]
    if all_candidates:
        sentences.extend([extract_candidate_tokens(c) for c in all_candidates])
    else:
        sentences.append(extract_candidate_tokens(candidate))

    w2v_engine = Word2VecCareerMatcher()
    w2v_engine.fit(sentences)

    cand_tokens = extract_candidate_tokens(candidate)
    cand_vec = w2v_engine.get_document_vector(cand_tokens)

    results = []
    for career in careers:
        cid = career.get('career_id') or career.get('id')
        car_tokens = extract_career_tokens(career)
        car_vec = w2v_engine.get_document_vector(car_tokens)
        sim = w2v_engine.compute_cosine_similarity(cand_vec, car_vec)
        
        results.append({
            'career_id': int(cid),
            'score': round(sim * 100.0, 4)
        })

    results.sort(key=lambda x: x['score'], reverse=True)
    for rank_idx, res in enumerate(results, start=1):
        res['rank'] = rank_idx

    return results
