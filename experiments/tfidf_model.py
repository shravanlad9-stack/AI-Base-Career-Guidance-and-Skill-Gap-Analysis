"""
TF-IDF Baseline Career Matching Model.
Performs text preprocessing, TF-IDF vectorization, cosine similarity computation, and ranking.
"""

import os
import sys
import re
import numpy as np

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from ml.experiment_config import TFIDF_NGRAM_RANGE, TFIDF_MIN_DF

def preprocess_text(text):
    """Clean and normalize text tokens."""
    if not text or not isinstance(text, str):
        return ""
    # Lowercase, replace non-alphanumeric (except plus, sharp, dot for C++, C#, Node.js)
    cleaned = re.sub(r'[^a-zA-Z0-9\+\#\.\s]', ' ', text.lower())
    return " ".join(cleaned.split())

def build_candidate_text(candidate):
    """Extract and format textual candidate representation."""
    skills = candidate.get('skills', '')
    if isinstance(skills, list):
        skills = " ".join(skills)
    edu = candidate.get('education', '')
    proj = candidate.get('projects', '')
    interest = candidate.get('career_interest', '')
    
    text = f"skills: {skills} education: {edu} projects: {proj} interest: {interest}"
    return preprocess_text(text)

def build_career_text(career):
    """Extract and format textual career representation."""
    name = career.get('career_name', '')
    cat = career.get('category', '')
    desc = career.get('description', '') or career.get('short_description', '')
    skills = career.get('required_skills', '')
    if isinstance(skills, list):
        skills = " ".join([s['skill_name'] if isinstance(s, dict) else str(s) for s in skills])
    
    text = f"role: {name} category: {cat} description: {desc} required skills: {skills}"
    return preprocess_text(text)

def rank_careers_tfidf(candidate, careers):
    """
    Ranks careers for a given candidate using TF-IDF vector space model and cosine similarity.
    
    Returns:
      List of dicts: [{'career_id': int, 'score': float, 'rank': int}]
    """
    cand_text = build_candidate_text(candidate)
    career_texts = [build_career_text(c) for c in careers]
    
    corpus = [cand_text] + career_texts
    
    vectorizer = TfidfVectorizer(
        ngram_range=TFIDF_NGRAM_RANGE,
        min_df=TFIDF_MIN_DF,
        token_pattern=r'(?u)\b[\w\+\#\.]+\b'
    )
    
    tfidf_matrix = vectorizer.fit_transform(corpus)
    cand_vec = tfidf_matrix[0:1]
    career_vecs = tfidf_matrix[1:]
    
    sim_scores = cosine_similarity(cand_vec, career_vecs)[0]
    
    results = []
    for idx, career in enumerate(careers):
        cid = career.get('career_id') or career.get('id')
        score = round(float(sim_scores[idx]) * 100.0, 4)
        results.append({
            'career_id': int(cid),
            'score': score
        })
        
    # Sort by score descending
    results.sort(key=lambda x: x['score'], reverse=True)
    
    # Assign ranks
    for rank_idx, res in enumerate(results, start=1):
        res['rank'] = rank_idx
        
    return results
