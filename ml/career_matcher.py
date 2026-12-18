"""
Career Matching Engine & Career Match Index Module.
Calculates transparent, deterministic compatibility scores between a candidate's
normalized skills and the required & preferred skills defined in the Career Knowledge Base.
"""

import math
import hashlib
import logging
from database.db import Database
from ml.skill_normalizer import SkillNormalizer
from utils.profile import get_user_skills, get_user_profile, get_user_education, get_user_experience, get_user_projects
from utils.career_fallback import load_fallback_careers, load_fallback_career_skills
from ml.explanation_engine import generate_recommendation_explanation, get_match_label
from ml.model_config import (
    REQUIRED_SKILL_WEIGHT, PREFERRED_SKILL_WEIGHT,
    MODEL_VERSION, EXPERIMENT_ID, DATASET_VERSION, CAREER_KNOWLEDGE_VERSION, VALIDATION_STATUS,
    MATCHING_CONFIG, RULE_BASED_WEIGHT, SEMANTIC_WEIGHT, SBERT_MODEL_NAME
)
from ml.semantic_matcher import SBERTSemanticMatcher

logger = logging.getLogger(__name__)

# Global cache for in-memory recommendations when Database is not available
_CACHE_STORE = {}

def calculate_profile_hash(user_id):
    """
    Creates a deterministic SHA256 hash of candidate's normalized skills, resume text, and profile state.
    Used to detect profile modifications and invalidate stale cached match scores.
    """
    skills_list = get_user_skills(user_id) if Database.check_connection() else []
    sorted_skills = sorted([SkillNormalizer.normalize_skill(s.get('skill_name', '')) for s in skills_list if s.get('skill_name')])
    
    prof = get_user_profile(user_id)
    edu = get_user_education(user_id)
    exp = get_user_experience(user_id)

    prof_goal = prof.get('career_goal', '') if (prof and isinstance(prof, dict)) else ''
    edu_len = len(edu) if edu else 0
    exp_len = len(exp) if exp else 0

    resumes = Database.get_user_resumes(user_id) if Database.check_connection() else []
    res_status = resumes[0]['processing_status'] if resumes else 'none'
    res_text_hash = hashlib.sha256((resumes[0].get('extracted_text') or '').encode('utf-8')).hexdigest()[:12] if resumes else 'none'

    raw_str = f"user:{user_id}|skills:{','.join(sorted_skills)}|goal:{prof_goal}|exp:{exp_len}|edu:{edu_len}|res:{res_status}|restext:{res_text_hash}|ver:{MODEL_VERSION}|know:{CAREER_KNOWLEDGE_VERSION}"
    return hashlib.sha256(raw_str.encode('utf-8')).hexdigest()


def is_recommendation_stale(user_id, current_hash=None):
    """
    Returns True if user profile skills, resume, or active model version has changed.
    """
    if current_hash is None:
        current_hash = calculate_profile_hash(user_id)

    if Database.check_connection():
        row = Database.execute_query(
            "SELECT input_profile_hash, model_version FROM recommendations WHERE user_id = %s LIMIT 1",
            (user_id,), fetchone=True
        )
        if not isinstance(row, dict) or not row.get('input_profile_hash'):
            return True
        return (row['input_profile_hash'] != current_hash) or (row.get('model_version') != MODEL_VERSION)
    else:
        cached = _CACHE_STORE.get(user_id)
        if not cached:
            return True
        return (cached.get('profile_hash') != current_hash) or (cached.get('model_version') != MODEL_VERSION)


def calculate_career_match_index(
    candidate_skills=None,
    career_name="",
    req_skills=None,
    req_weight=REQUIRED_SKILL_WEIGHT,
    pref_weight=PREFERRED_SKILL_WEIGHT,
    user_skills=None,
    required_skills=None,
    preferred_skills=None,
    required_weight=None,
    preferred_weight=None
):
    """
    Calculates deterministic Career Match Index comparing candidate normalized skills
    against career required and preferred competencies.

    Scoring formula:
      - Required Skill Match = |Matched Required| / |Total Required| * 100
      - Preferred Skill Match = |Matched Preferred| / |Total Preferred| * 100
      - Career Match Score = (Required Match * req_weight) + (Preferred Match * pref_weight)
        (When career has only required or only preferred skills, available category carries 100% weight).

    Returns structured matching breakdown dictionary.
    """
    # Harmonize input parameters
    active_cand_skills = user_skills if user_skills is not None else (candidate_skills or [])
    active_req_weight = required_weight if required_weight is not None else req_weight
    active_pref_weight = preferred_weight if preferred_weight is not None else pref_weight

    # If career_name was passed as a list of required skills positionally
    actual_career_name = career_name if isinstance(career_name, str) else ""
    if isinstance(career_name, (list, tuple, set)) and required_skills is None and req_skills is None:
        required_skills = career_name
        if isinstance(req_skills, (list, tuple, set)) and preferred_skills is None:
            preferred_skills = req_skills

    if isinstance(career_name, (list, tuple, set)) and isinstance(req_skills, (list, tuple, set)) and required_skills is None:
        required_skills = career_name
        preferred_skills = req_skills

    # Clean candidate skills into normalized set
    cand_normalized = []
    for s in active_cand_skills:
        if isinstance(s, dict):
            s_name = s.get('skill_name', s.get('name', ''))
        else:
            s_name = str(s)
        norm_s = SkillNormalizer.normalize_skill(s_name)
        if norm_s:
            cand_normalized.append(norm_s)

    cand_set = set([s.lower() for s in cand_normalized])

    # Segregate career skills into Required and Preferred
    req_skill_items = []
    pref_skill_items = []

    # If explicitly passed required_skills and preferred_skills lists
    if required_skills is not None or preferred_skills is not None:
        for req in (required_skills or []):
            if isinstance(req, dict):
                sname = req.get('skill_name', req.get('name', ''))
                imp = req.get('importance', 4)
                min_lvl = req.get('minimum_level', 'Intermediate')
                stype = req.get('skill_type', 'Technical')
            else:
                sname = str(req)
                imp = 4
                min_lvl = 'Intermediate'
                stype = 'Technical'
            
            norm_sname = SkillNormalizer.normalize_skill(sname)
            if norm_sname:
                req_skill_items.append({
                    'skill_name': norm_sname,
                    'importance': imp,
                    'minimum_level': min_lvl,
                    'skill_type': stype,
                    'is_required': 1
                })

        for pref in (preferred_skills or []):
            if isinstance(pref, dict):
                sname = pref.get('skill_name', pref.get('name', ''))
                imp = pref.get('importance', 2)
                min_lvl = pref.get('minimum_level', 'Intermediate')
                stype = pref.get('skill_type', 'Technical')
            else:
                sname = str(pref)
                imp = 2
                min_lvl = 'Intermediate'
                stype = 'Technical'

            norm_sname = SkillNormalizer.normalize_skill(sname)
            if norm_sname:
                pref_skill_items.append({
                    'skill_name': norm_sname,
                    'importance': imp,
                    'minimum_level': min_lvl,
                    'skill_type': stype,
                    'is_required': 0
                })
    else:
        for req in (req_skills or []):
            if isinstance(req, dict):
                sname = req.get('skill_name', req.get('name', ''))
                is_req = int(req.get('is_required', 1 if req.get('importance', 3) >= 4 else 0))
                imp = req.get('importance', 3)
                min_lvl = req.get('minimum_level', 'Intermediate')
                stype = req.get('skill_type', 'Technical')
            else:
                sname = str(req)
                is_req = 1
                imp = 3
                min_lvl = 'Intermediate'
                stype = 'Technical'

            norm_sname = SkillNormalizer.normalize_skill(sname)
            if norm_sname:
                skill_item = {
                    'skill_name': norm_sname,
                    'importance': imp,
                    'minimum_level': min_lvl,
                    'skill_type': stype,
                    'is_required': is_req
                }
                if is_req == 1:
                    req_skill_items.append(skill_item)
                else:
                    pref_skill_items.append(skill_item)

    # Match required skills
    matched_req_objs = []
    missing_req_objs = []
    for s in req_skill_items:
        if s['skill_name'].lower() in cand_set:
            matched_req_objs.append(s)
        else:
            missing_req_objs.append(s)

    # Match preferred skills
    matched_pref_objs = []
    missing_pref_objs = []
    for s in pref_skill_items:
        if s['skill_name'].lower() in cand_set:
            matched_pref_objs.append(s)
        else:
            missing_pref_objs.append(s)

    matched_required_names = [s['skill_name'] for s in matched_req_objs]
    missing_required_names = [s['skill_name'] for s in missing_req_objs]
    matched_preferred_names = [s['skill_name'] for s in matched_pref_objs]
    missing_preferred_names = [s['skill_name'] for s in missing_pref_objs]

    # Calculate match percentages
    if len(req_skill_items) > 0:
        req_match_pct = (len(matched_req_objs) / len(req_skill_items)) * 100.0
    else:
        req_match_pct = 0.0

    if len(pref_skill_items) > 0:
        pref_match_pct = (len(matched_pref_objs) / len(pref_skill_items)) * 100.0
    else:
        pref_match_pct = 0.0

    # Composite Match Score Calculation with configured weights
    if len(req_skill_items) > 0 and len(pref_skill_items) > 0:
        composite_score = (req_match_pct * active_req_weight) + (pref_match_pct * active_pref_weight)
    elif len(req_skill_items) > 0:
        composite_score = req_match_pct
    elif len(pref_skill_items) > 0:
        composite_score = pref_match_pct
    else:
        composite_score = 0.0

    # Ensure bounds strictly within [0.0, 100.0]
    final_match_score = max(0.0, min(100.0, round(composite_score, 1)))

    all_matched = matched_req_objs + matched_pref_objs
    all_missing = missing_req_objs + missing_pref_objs

    return {
        'career_name': actual_career_name,
        'match_score': final_match_score,
        'final_score': round(final_match_score / 100.0, 4),
        'required_skill_match': round(req_match_pct, 1),
        'preferred_skill_match': round(pref_match_pct, 1),
        'matched_required_skills': matched_required_names,
        'missing_required_skills': missing_required_names,
        'matched_preferred_skills': matched_preferred_names,
        'missing_preferred_skills': missing_preferred_names,
        'matched_skills': all_matched,
        'missing_skills': all_missing,
        'matched_skills_count': len(all_matched),
        'missing_skills_count': len(all_missing),
        'total_required_count': len(req_skill_items),
        'total_preferred_count': len(pref_skill_items),
        'total_skills_count': len(req_skill_items) + len(pref_skill_items)
    }


class CareerMatcher:
    """
    Career Matching Engine.
    Executes transparent, deterministic Career Match Index calculations comparing
    candidate normalized skills against the Career Knowledge Base.
    """

    def __init__(self):
        self.name = "Career Match Index (Deterministic Engine)"

    def get_candidate_skills(self, user_id):
        """Returns sorted list of unique normalized candidate skills."""
        user_skills_list = get_user_skills(user_id)
        if not isinstance(user_skills_list, list):
            return []

        skills_set = set()
        for s in user_skills_list:
            if isinstance(s, dict):
                norm = SkillNormalizer.normalize_skill(s.get('skill_name', ''))
                if norm:
                    skills_set.add(norm)

        return sorted(list(skills_set))

    def check_user_eligibility(self, user_id):
        """
        Checks eligibility before running matching calculation:
        - Blocked if user has 0 normalized skills in profile or resume (EMPTY_PROFILE).
        - Blocked if resume is actively being parsed (RESUME_PROCESSING).
        """
        if Database.check_connection():
            resumes = Database.get_user_resumes(user_id)
            if isinstance(resumes, list) and len(resumes) > 0 and isinstance(resumes[0], dict):
                if resumes[0].get('processing_status') == 'processing':
                    return False, "RESUME_PROCESSING", "Resume analysis is still processing. Please wait a moment."

        skills = self.get_candidate_skills(user_id)
        if not skills:
            return False, "EMPTY_PROFILE", "No sufficient skill data available. Please complete your profile or upload a resume to generate career matches."

        return True, "OK", ""

    def evaluate_user_for_careers(
        self,
        user_id_or_skills,
        careers_list=None,
        top_k=5,
        force_recalculate=False,
        enable_semantic=None,
        rule_weight=None,
        semantic_weight=None
    ):
        """
        Calculates career compatibility scores comparing candidate profile & skills
        against the Career Knowledge Base. Combines deterministic Career Match Index (rule-based)
        with Sentence-BERT (SBERT) dense semantic similarity using configurable weights.

        When enable_semantic is False or SBERT is unavailable, cleanly falls back to rule-based baseline.
        """
        sbert = None
        active_r_w = rule_weight if rule_weight is not None else MATCHING_CONFIG.get('rule_based_weight', RULE_BASED_WEIGHT)
        active_s_w = semantic_weight if semantic_weight is not None else MATCHING_CONFIG.get('semantic_weight', SEMANTIC_WEIGHT)

        # Normalize weights
        tot_w = active_r_w + active_s_w
        if tot_w > 0:
            active_r_w = active_r_w / tot_w
            active_s_w = active_s_w / tot_w

        # Direct list evaluation (in-memory mode for direct scoring)
        if isinstance(user_id_or_skills, (list, set, tuple)):
            use_semantic = bool(enable_semantic) if enable_semantic is not None else False
            if use_semantic:
                sbert = SBERTSemanticMatcher()
            candidate_skills = sorted(list(set([SkillNormalizer.normalize_skill(s) for s in user_id_or_skills if s])))
            db_available = Database.check_connection()
            if careers_list is None:
                careers_list = Database.get_all_careers(active_only=True) if db_available else load_fallback_careers()
            career_skill_map = Database.get_all_career_skills() if db_available else {}

            user_emb = None
            if use_semantic and sbert.is_available:
                cand_text = sbert.build_user_text(candidate_skills=candidate_skills)
                user_emb = sbert.get_embedding(cand_text)

            recs = []
            for career in careers_list:
                career_id = career.get('career_id', career.get('id', 0))
                career_name = career.get('career_name', career.get('title', ''))

                if 'required_skills' in career or 'preferred_skills' in career:
                    req_skills = career.get('required_skills', [])
                    pref_skills = career.get('preferred_skills', [])
                    match_data = calculate_career_match_index(
                        candidate_skills=candidate_skills,
                        career_name=career_name,
                        required_skills=req_skills,
                        preferred_skills=pref_skills,
                        required_weight=REQUIRED_SKILL_WEIGHT,
                        preferred_weight=PREFERRED_SKILL_WEIGHT
                    )
                    all_c_skills = (req_skills or []) + (pref_skills or [])
                else:
                    if db_available and career_id:
                        req_skills = career_skill_map.get(career_id, [])
                    else:
                        req_skills = load_fallback_career_skills(career_name)

                    match_data = calculate_career_match_index(
                        candidate_skills=candidate_skills,
                        career_name=career_name,
                        req_skills=req_skills,
                        req_weight=REQUIRED_SKILL_WEIGHT,
                        pref_weight=PREFERRED_SKILL_WEIGHT
                    )
                    all_c_skills = req_skills

                rule_score = match_data['match_score']

                if use_semantic and user_emb is not None:
                    career_emb = sbert.get_career_embedding(career_id, career, all_c_skills)
                    raw_sim = sbert.compute_cosine_similarity(user_emb, career_emb)
                    sem_score = round(raw_sim * 100.0, 1)
                    combined_score = sbert.combine_compatibility_scores(rule_score, sem_score, active_r_w, active_s_w)
                else:
                    raw_sim = round(rule_score / 100.0, 4)
                    sem_score = rule_score
                    combined_score = rule_score

                explanation = generate_recommendation_explanation(
                    career_name, match_data['matched_skills'], match_data['missing_skills'], combined_score / 100.0
                )

                rec_obj = {
                    'career_id': career_id,
                    'career_name': career_name,
                    'category': career.get('category', 'Technical'),
                    'short_description': career.get('short_description', career.get('description', '')),
                    'demand_level': career.get('demand_level', 'High'),
                    'growth_level': career.get('growth_level', 'Fast'),
                    'final_score': round(combined_score / 100.0, 4),
                    'match_score': combined_score,
                    'combined_score': combined_score,
                    'compatibility_score': combined_score,
                    'rule_based_score': rule_score,
                    'weighted_skill_score': rule_score,
                    'semantic_score': sem_score,
                    'sbert_similarity': raw_sim,
                    'raw_semantic_similarity': raw_sim,
                    'tfidf_similarity': 0.0,
                    'required_skill_match': match_data['required_skill_match'],
                    'preferred_skill_match': match_data['preferred_skill_match'],
                    'matched_required_skills': match_data['matched_required_skills'],
                    'missing_required_skills': match_data['missing_required_skills'],
                    'matched_preferred_skills': match_data['matched_preferred_skills'],
                    'missing_preferred_skills': match_data['missing_preferred_skills'],
                    'matched_skills': match_data['matched_skills'],
                    'missing_skills': match_data['missing_skills'],
                    'matched_skills_count': match_data['matched_skills_count'],
                    'missing_skills_count': match_data['missing_skills_count'],
                    'explanation': explanation,
                    'match_label': explanation['match_label'],
                    'matching_weights': {
                        'rule_based_weight': active_r_w,
                        'semantic_weight': active_s_w
                    },
                    'model_name': self.name,
                    'model_version': MODEL_VERSION,
                    'experiment_id': EXPERIMENT_ID,
                    'dataset_version': DATASET_VERSION,
                    'career_knowledge_version': CAREER_KNOWLEDGE_VERSION
                }
                recs.append(rec_obj)

            recs.sort(key=lambda x: (x['match_score'], x['required_skill_match']), reverse=True)
            for i, r in enumerate(recs, start=1):
                r['rank'] = i

            return recs

        # User ID standard evaluation
        user_id = int(user_id_or_skills)
        is_eligible, block_code, block_msg = self.check_user_eligibility(user_id)
        if not is_eligible:
            return {
                'success': False,
                'blocked_reason': block_code,
                'message': block_msg,
                'recommendations': [],
                'matches': []
            }

        use_semantic = True if enable_semantic is None else bool(enable_semantic)
        candidate_skills = self.get_candidate_skills(user_id)
        profile_hash = calculate_profile_hash(user_id)

        # Check caching unless recalculation is forced
        if not force_recalculate and not is_recommendation_stale(user_id, profile_hash):
            if Database.check_connection():
                cached_recs = Database.get_user_recommendations(user_id)
                if cached_recs:
                    return {
                        'success': True,
                        'is_stale': False,
                        'user_id': user_id,
                        'candidate_skills': candidate_skills,
                        'skills_count': len(candidate_skills),
                        'weights': {
                            'rule_based_weight': active_r_w,
                            'semantic_weight': active_s_w,
                            'required_weight': REQUIRED_SKILL_WEIGHT,
                            'preferred_weight': PREFERRED_SKILL_WEIGHT
                        },
                        'model_name': self.name,
                        'model_version': MODEL_VERSION,
                        'experiment_id': EXPERIMENT_ID,
                        'dataset_version': DATASET_VERSION,
                        'career_knowledge_version': CAREER_KNOWLEDGE_VERSION,
                        'recommendations': cached_recs[:top_k],
                        'all_matches': cached_recs
                    }
            elif user_id in _CACHE_STORE:
                return {
                    'success': True,
                    'is_stale': False,
                    'user_id': user_id,
                    'candidate_skills': candidate_skills,
                    'skills_count': len(candidate_skills),
                    'weights': {
                        'rule_based_weight': active_r_w,
                        'semantic_weight': active_s_w,
                        'required_weight': REQUIRED_SKILL_WEIGHT,
                        'preferred_weight': PREFERRED_SKILL_WEIGHT
                    },
                    'model_name': self.name,
                    'model_version': MODEL_VERSION,
                    'experiment_id': EXPERIMENT_ID,
                    'dataset_version': DATASET_VERSION,
                    'career_knowledge_version': CAREER_KNOWLEDGE_VERSION,
                    'recommendations': _CACHE_STORE[user_id]['recommendations'][:top_k],
                    'all_matches': _CACHE_STORE[user_id]['recommendations']
                }

        # Do not initialize/download the transformer until we know uncached
        # semantic scoring is actually needed. Lightweight callers such as the
        # dashboard can explicitly request deterministic matching only.
        if use_semantic:
            sbert = SBERTSemanticMatcher()

        # Load all active career roles
        db_available = Database.check_connection()
        if db_available:
            careers_list = Database.get_all_careers(active_only=True)
            career_skill_map = Database.get_all_career_skills()
        else:
            careers_list = load_fallback_careers()
            career_skill_map = {}

        # Compute user embedding once if semantic matching is active
        user_emb = None
        if use_semantic and sbert.is_available:
            try:
                user_text = sbert.build_user_text(user_id=user_id, candidate_skills=candidate_skills)
                if user_text:
                    user_emb = sbert.get_user_embedding(user_id=user_id, profile_text=user_text, profile_hash=profile_hash)
            except Exception as e:
                logger.warning(f"Error computing user SBERT embedding for user {user_id}: {e}")
                user_emb = None

        recs = []

        for career in careers_list:
            career_id = career['id']
            career_name = career['career_name']

            if db_available:
                req_skills = career_skill_map.get(career_id, [])
            else:
                req_skills = load_fallback_career_skills(career_name)

            # 1. Deterministic Rule-Based Career Match Index
            match_data = calculate_career_match_index(
                candidate_skills=candidate_skills,
                career_name=career_name,
                req_skills=req_skills,
                req_weight=REQUIRED_SKILL_WEIGHT,
                pref_weight=PREFERRED_SKILL_WEIGHT
            )
            rule_score = match_data['match_score']

            # 2. SBERT Dense Semantic Similarity
            if use_semantic and user_emb is not None:
                try:
                    career_emb = sbert.get_career_embedding(career_id, career, req_skills)
                    raw_sim = sbert.compute_cosine_similarity(user_emb, career_emb)
                    sem_score = round(raw_sim * 100.0, 1)
                    combined_score = sbert.combine_compatibility_scores(rule_score, sem_score, active_r_w, active_s_w)
                except Exception as e:
                    logger.warning(f"Error computing career SBERT embedding for career {career_id}: {e}")
                    raw_sim = round(rule_score / 100.0, 4)
                    sem_score = rule_score
                    combined_score = rule_score
            else:
                raw_sim = round(rule_score / 100.0, 4)
                sem_score = rule_score
                combined_score = rule_score

            # Generate qualitative explanation
            explanation = generate_recommendation_explanation(
                career_name, match_data['matched_skills'], match_data['missing_skills'], combined_score / 100.0
            )

            rec_obj = {
                'career_id': career_id,
                'career_name': career_name,
                'category': career.get('category', 'Technical'),
                'short_description': career.get('short_description', ''),
                'demand_level': career.get('demand_level', 'High'),
                'growth_level': career.get('growth_level', 'Fast'),
                'final_score': round(combined_score / 100.0, 4),
                'match_score': combined_score,
                'combined_score': combined_score,
                'compatibility_score': combined_score,
                'rule_based_score': rule_score,
                'weighted_skill_score': rule_score,
                'semantic_score': sem_score,
                'sbert_similarity': raw_sim,
                'raw_semantic_similarity': raw_sim,
                'tfidf_similarity': 0.0,
                'required_skill_match': match_data['required_skill_match'],
                'preferred_skill_match': match_data['preferred_skill_match'],
                'matched_required_skills': match_data['matched_required_skills'],
                'missing_required_skills': match_data['missing_required_skills'],
                'matched_preferred_skills': match_data['matched_preferred_skills'],
                'missing_preferred_skills': match_data['missing_preferred_skills'],
                'matched_skills': match_data['matched_skills'],
                'missing_skills': match_data['missing_skills'],
                'matched_skills_count': match_data['matched_skills_count'],
                'missing_skills_count': match_data['missing_skills_count'],
                'explanation': explanation,
                'match_label': explanation['match_label'],
                'input_profile_hash': profile_hash,
                'matching_weights': {
                    'rule_based_weight': active_r_w,
                    'semantic_weight': active_s_w
                },
                'model_name': self.name,
                'model_version': MODEL_VERSION,
                'experiment_id': EXPERIMENT_ID,
                'dataset_version': DATASET_VERSION,
                'career_knowledge_version': CAREER_KNOWLEDGE_VERSION
            }
            recs.append(rec_obj)

        # Rank by combined compatibility score descending, with tie-break on required skill match descending
        recs.sort(key=lambda x: (x['match_score'], x['required_skill_match']), reverse=True)
        for i, r in enumerate(recs, start=1):
            r['rank'] = i

        # Persist results in DB or memory
        # Dashboard rule-only scores are a fast preview. Keep them out of the
        # hybrid recommendation cache so they cannot replace full SBERT results.
        if enable_semantic is not False:
            if Database.check_connection():
                Database.save_user_recommendations(user_id, recs)
            else:
                _CACHE_STORE[user_id] = {
                    'profile_hash': profile_hash,
                    'model_version': MODEL_VERSION,
                    'recommendations': recs
                }

        return {
            'success': True,
            'is_stale': False,
            'user_id': user_id,
            'candidate_skills': candidate_skills,
            'skills_count': len(candidate_skills),
            'weights': {
                'rule_based_weight': active_r_w,
                'semantic_weight': active_s_w,
                'required_weight': REQUIRED_SKILL_WEIGHT,
                'preferred_weight': PREFERRED_SKILL_WEIGHT
            },
            'model_name': self.name,
            'model_version': MODEL_VERSION,
            'experiment_id': EXPERIMENT_ID,
            'dataset_version': DATASET_VERSION,
            'career_knowledge_version': CAREER_KNOWLEDGE_VERSION,
            'recommendations': recs[:top_k],
            'all_matches': recs
        }

def generate_career_recommendations(user_id, top_k=5, force_recalculate=False, enable_semantic=None, rule_weight=None, semantic_weight=None):
    """
    Main entry point function for career matching pipeline.
    """
    matcher = CareerMatcher()
    return matcher.evaluate_user_for_careers(
        user_id, top_k=top_k, force_recalculate=force_recalculate,
        enable_semantic=enable_semantic, rule_weight=rule_weight, semantic_weight=semantic_weight
    )


