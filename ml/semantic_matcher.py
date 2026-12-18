"""
Sentence-BERT (SBERT) Semantic Matching Engine.
Generates dense contextual embeddings for candidate profiles and career specifications,
computes cosine similarity, and integrates with deterministic rule-based matching.
"""

import hashlib
import logging
import re
import numpy as np
from database.db import Database
from ml.skill_normalizer import SkillNormalizer
from utils.profile import get_user_skills, get_user_profile, get_user_education, get_user_experience
from ml.model_config import (
    MATCHING_CONFIG, SBERT_MODEL_NAME, RULE_BASED_WEIGHT, SEMANTIC_WEIGHT
)

logger = logging.getLogger(__name__)

class SBERTSemanticMatcher:
    """
    Singleton service managing Sentence-BERT embedding generation,
    caching, cosine similarity calculations, and combined career compatibility scoring.
    """
    _instance = None
    _model = None
    _model_loaded = False
    _model_load_failed = False
    _embedding_dim = 384
    _career_cache = {}  # {career_id: {'hash': str, 'embedding': np.ndarray}}
    _user_cache = {}    # {profile_hash: np.ndarray}

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(SBERTSemanticMatcher, cls).__new__(cls)
            cls._instance._init_model()
        return cls._instance

    def _init_model(self):
        """Lazily loads SentenceTransformer model once on startup."""
        if not self._model_loaded and not self._model_load_failed:
            try:
                from sentence_transformers import SentenceTransformer
                try:
                    self._model = SentenceTransformer(SBERT_MODEL_NAME, local_files_only=True)
                except Exception:
                    self._model = SentenceTransformer(SBERT_MODEL_NAME)
                self._model_loaded = True
                if hasattr(self._model, 'get_embedding_dimension'):
                    self._embedding_dim = self._model.get_embedding_dimension() or 384
                elif hasattr(self._model, 'get_sentence_embedding_dimension'):
                    self._embedding_dim = self._model.get_sentence_embedding_dimension() or 384
                else:
                    self._embedding_dim = 384
                logger.info(f"SBERT model loaded successfully. Embedding dimension: {self._embedding_dim}")
            except Exception as e:
                logger.warning(f"Failed to load SBERT model ({SBERT_MODEL_NAME}): {e}. Fallback to rule-based matching active.")
                self._model = None
                self._model_load_failed = True

    @property
    def is_available(self):
        """Returns True if SBERT model is successfully initialized and available for inference."""
        return self._model_loaded and self._model is not None

    @property
    def embedding_dimension(self):
        """Returns dimensionality of SBERT embedding vector (384 for all-MiniLM-L6-v2)."""
        return self._embedding_dim

    @property
    def model_name(self):
        """Returns configured SBERT model name."""
        return SBERT_MODEL_NAME

    def sanitize_text(self, text):
        """
        Strips private personal identifiable information (emails, phone numbers)
        while preserving technical vocabulary and career context.
        """
        if not text:
            return ""
        # Remove emails
        text = re.sub(r'[\w\.-]+@[\w\.-]+\.\w+', '', text)
        # Remove phone numbers
        text = re.sub(r'(\+?\d{1,3}[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}', '', text)
        # Collapse multiple whitespace
        text = re.sub(r'\s+', ' ', text)
        return text.strip()

    def build_user_text(self, user_id=None, profile_data=None, resume_text=None, candidate_skills=None):
        """
        Constructs a structured, professional text representation of candidate from actual project data.
        Combines resume extracted text, career goal, degree, experience, and normalized skills.
        """
        parts = []

        # 1. Resume Extracted Text
        actual_resume_text = ""
        if resume_text:
            actual_resume_text = resume_text
        elif user_id and Database.check_connection():
            resumes = Database.get_user_resumes(user_id)
            if resumes and isinstance(resumes, list) and resumes[0].get('extracted_text'):
                actual_resume_text = resumes[0]['extracted_text']

        if actual_resume_text:
            cleaned_resume = self.sanitize_text(actual_resume_text)
            # Use top salient portion of resume (up to ~1500 chars) to stay within transformer token windows
            parts.append(cleaned_resume[:1500])

        # 2. Profile Details
        prof = profile_data or (get_user_profile(user_id) if user_id else None)
        if isinstance(prof, dict):
            goal = prof.get('career_goal')
            degree = prof.get('degree')
            exp_yrs = prof.get('experience_years')
            bio = prof.get('bio')

            if goal:
                parts.append(f"Career Objective: {goal}.")
            if degree:
                parts.append(f"Education: {degree}.")
            if exp_yrs:
                parts.append(f"Professional Experience: {exp_yrs} years.")
            if bio:
                parts.append(f"Professional Summary: {self.sanitize_text(bio)}.")

        # 3. Normalized Technical and Domain Skills
        skills_list = candidate_skills
        if skills_list is None and user_id:
            raw_skills = get_user_skills(user_id)
            skills_list = [
                SkillNormalizer.normalize_skill(s.get('skill_name', ''))
                for s in raw_skills if s.get('skill_name')
            ]

        if skills_list:
            unique_skills = sorted(list(set([str(s).strip() for s in skills_list if str(s).strip()])))
            parts.append(f"Competencies and Verified Skills: {', '.join(unique_skills)}.")

        full_text = " ".join(parts).strip()
        return full_text

    def build_career_text(self, career, career_skills=None):
        """
        Constructs a structured semantic representation of a career role from actual career data.
        Combines career title, category, description, required skills, preferred skills, and requirements.
        """
        if not isinstance(career, dict):
            return ""

        parts = []
        c_name = career.get('career_name') or career.get('title') or 'Career Role'
        parts.append(f"Career Role: {c_name}.")

        cat = career.get('category')
        if cat:
            parts.append(f"Field: {cat}.")

        short_desc = career.get('short_description')
        if short_desc:
            parts.append(short_desc.strip('.'))
        
        det_desc = career.get('detailed_description')
        if det_desc and det_desc != short_desc:
            parts.append(f"Responsibilities: {det_desc.strip('.')[:600]}.")

        # Required & Preferred skills from passed skills list
        if career_skills and isinstance(career_skills, list):
            req_names = []
            pref_names = []
            for s in career_skills:
                if isinstance(s, dict):
                    sname = s.get('skill_name') or s.get('name') or ''
                    is_req = int(s.get('is_required', 1)) == 1 or s.get('requirement_type') == 'Required'
                else:
                    sname = str(s)
                    is_req = True
                if sname:
                    if is_req:
                        req_names.append(sname)
                    else:
                        pref_names.append(sname)

            if req_names:
                parts.append(f"Required Technical Skills: {', '.join(req_names)}.")
            if pref_names:
                parts.append(f"Preferred Skills: {', '.join(pref_names)}.")

        edu = career.get('education_requirement')
        if edu:
            parts.append(f"Education Requirement: {edu}.")

        exp = career.get('experience_requirement')
        if exp:
            parts.append(f"Experience Requirement: {exp}.")

        return " ".join(parts).strip()

    def get_embedding(self, text):
        """
        Generates normalized SBERT embedding vector for given text.
        Returns 1D numpy array of shape (embedding_dim,).
        """
        if not text or not str(text).strip() or not self.is_available:
            return None

        try:
            emb = self._model.encode(str(text).strip(), convert_to_numpy=True, normalize_embeddings=True)
            return emb
        except Exception as e:
            logger.error(f"Error computing SBERT embedding: {e}")
            return None

    def compute_cosine_similarity(self, vec_a, vec_b):
        """
        Computes cosine similarity between two 1D vectors:
                 A · B
        sim = -------------
              ||A|| ||B||
        Returns float clamped within [0.0, 1.0].
        """
        if vec_a is None or vec_b is None:
            return 0.0

        try:
            a = np.asarray(vec_a, dtype=np.float32)
            b = np.asarray(vec_b, dtype=np.float32)

            norm_a = np.linalg.norm(a)
            norm_b = np.linalg.norm(b)

            if norm_a == 0.0 or norm_b == 0.0:
                return 0.0

            dot = np.dot(a, b)
            sim = float(dot / (norm_a * norm_b))
            return max(0.0, min(1.0, sim))
        except Exception as e:
            logger.error(f"Error computing cosine similarity: {e}")
            return 0.0

    def get_career_embedding(self, career_id, career, career_skills=None):
        """
        Retrieves cached career embedding or computes and caches it.
        Invalidates cache if career text hash changes.
        """
        career_text = self.build_career_text(career, career_skills)
        text_hash = hashlib.sha256(career_text.encode('utf-8')).hexdigest()

        cached = self._career_cache.get(career_id)
        if cached and cached.get('hash') == text_hash and cached.get('embedding') is not None:
            return cached['embedding']

        emb = self.get_embedding(career_text)
        if emb is not None:
            self._career_cache[career_id] = {
                'hash': text_hash,
                'embedding': emb
            }
        return emb

    def get_user_embedding(self, user_id=None, profile_text=None, profile_hash=None):
        """
        Retrieves cached user embedding or generates and caches it.
        """
        text = profile_text
        if text is None and user_id:
            text = self.build_user_text(user_id=user_id)

        if not text:
            return None

        h = profile_hash or hashlib.sha256(text.encode('utf-8')).hexdigest()
        if h in self._user_cache:
            return self._user_cache[h]

        emb = self.get_embedding(text)
        if emb is not None:
            self._user_cache[h] = emb
        return emb

    def compute_semantic_score(self, user_text_or_emb, career_text_or_emb):
        """
        Computes semantic similarity and semantic score (0.0 to 100.0) between user and career.
        Returns:
            raw_cosine (float in 0.0 - 1.0)
            semantic_score (float in 0.0 - 100.0)
        """
        if not self.is_available:
            return 0.0, 0.0

        # Resolve user vector
        if isinstance(user_text_or_emb, np.ndarray):
            u_vec = user_text_or_emb
        elif isinstance(user_text_or_emb, str) and user_text_or_emb.strip():
            u_vec = self.get_embedding(user_text_or_emb)
        else:
            return 0.0, 0.0

        # Resolve career vector
        if isinstance(career_text_or_emb, np.ndarray):
            c_vec = career_text_or_emb
        elif isinstance(career_text_or_emb, str) and career_text_or_emb.strip():
            c_vec = self.get_embedding(career_text_or_emb)
        else:
            return 0.0, 0.0

        raw_sim = self.compute_cosine_similarity(u_vec, c_vec)
        semantic_score = round(raw_sim * 100.0, 1)
        return round(raw_sim, 4), semantic_score

    def combine_compatibility_scores(self, rule_score, semantic_score, rule_weight=None, semantic_weight=None):
        """
        Combines deterministic rule-based match score and SBERT semantic score:
        Combined = (RuleScore * rule_weight) + (SemanticScore * semantic_weight)
        Ensures rule_weight + semantic_weight == 1.0.
        """
        r_w = rule_weight if rule_weight is not None else MATCHING_CONFIG.get('rule_based_weight', RULE_BASED_WEIGHT)
        s_w = semantic_weight if semantic_weight is not None else MATCHING_CONFIG.get('semantic_weight', SEMANTIC_WEIGHT)

        # Normalize weights if sum differs from 1.0
        total_w = r_w + s_w
        if total_w > 0:
            r_w = r_w / total_w
            s_w = s_w / total_w
        else:
            r_w, s_w = 0.70, 0.30

        combined = (float(rule_score) * r_w) + (float(semantic_score) * s_w)
        return max(0.0, min(100.0, round(combined, 1)))

    def compute_semantic_similarity(self, user_text, career_data=None, career_text=None):
        """
        Convenience method returning (semantic_score, raw_cosine).
        """
        if career_text is None and isinstance(career_data, dict):
            career_skills = (
                [{'name': s, 'is_required': 1} for s in career_data.get('required_skills', [])] +
                [{'name': s, 'is_required': 0} for s in career_data.get('preferred_skills', [])]
            )
            career_text = self.build_career_text(career_data, career_skills)
        raw_sim, sem_score = self.compute_semantic_score(user_text, career_text)
        return sem_score, raw_sim

    def clear_caches(self):
        """Clears in-memory embeddings caches."""
        self._career_cache.clear()
        self._user_cache.clear()

def get_semantic_matcher() -> SBERTSemanticMatcher:
    """Helper function to obtain SBERTSemanticMatcher singleton instance."""
    return SBERTSemanticMatcher()
