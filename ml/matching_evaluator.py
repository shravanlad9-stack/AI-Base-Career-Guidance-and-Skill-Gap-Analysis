"""
Evaluation Utility & Service for Career Matching Methods.
Benchmarks and compares:
  Method A: Deterministic Rule-Based Skill Matching
  Method B: Sentence-BERT (SBERT) Semantic Similarity
  Method C: Combined Compatibility Score

Computes information retrieval metrics (Precision@K, Recall@K, F1@K)
on labeled ground-truth datasets without inventing synthetic numbers.
"""

import os
import csv
import logging
from typing import Dict, List, Any, Optional

from ml.model_config import MATCHING_CONFIG, get_matching_weights
from ml.semantic_matcher import get_semantic_matcher
from database.db import Database

logger = logging.getLogger(__name__)

class MatchingEvaluator:
    """
    Evaluator to compare Rule-based, SBERT semantic, and Combined career matching.
    """

    def __init__(self, config: Optional[Dict[str, Any]] = None):
        self.config = config or MATCHING_CONFIG
        self.rule_weight, self.semantic_weight = get_matching_weights()
        self.semantic_matcher = get_semantic_matcher()

    def compare_single_candidate(self, skills: List[str], profile_text: str = "") -> List[Dict[str, Any]]:
        """
        Runs Rule-based, SBERT semantic, and Combined evaluation across all active careers
        for a single candidate profile.
        """
        careers = Database.get_careers() if Database.check_connection() else []
        results = []

        norm_skills = [s.strip().lower() for s in skills if s and s.strip()]
        user_skills_set = set(norm_skills)

        for career in careers:
            career_id = career['id']
            career_name = career['career_name']
            career_skills = Database.get_career_skills(career_id) or []

            req_skills = [s['skill_name'] for s in career_skills if s.get('is_required', 1) == 1]
            pref_skills = [s['skill_name'] for s in career_skills if s.get('is_required', 1) == 0]

            matched_req = [s for s in req_skills if s.strip().lower() in user_skills_set]
            missing_req = [s for s in req_skills if s.strip().lower() not in user_skills_set]
            matched_pref = [s for s in pref_skills if s.strip().lower() in user_skills_set]

            # Rule-based calculation (80% required / 20% preferred)
            req_score = (len(matched_req) / len(req_skills) * 100.0) if req_skills else 100.0
            pref_score = (len(matched_pref) / len(pref_skills) * 100.0) if pref_skills else 0.0
            rule_score = round((0.80 * req_score) + (0.20 * pref_score), 1)

            # Semantic calculation (SBERT)
            semantic_score = 0.0
            if self.semantic_matcher.is_available:
                try:
                    s_score, _ = self.semantic_matcher.compute_semantic_similarity(
                        user_text=profile_text or ", ".join(skills),
                        career_data={
                            'career_id': career_id,
                            'title': career_name,
                            'description': career.get('short_description', '') or career.get('detailed_description', ''),
                            'required_skills': req_skills,
                            'preferred_skills': pref_skills
                        }
                    )
                    semantic_score = s_score
                except Exception as e:
                    logger.warning(f"SBERT error during single candidate evaluation: {e}")
                    semantic_score = rule_score
            else:
                semantic_score = rule_score

            # Combined score
            combined_score = round(
                (rule_score * self.rule_weight) + (semantic_score * self.semantic_weight),
                1
            )

            results.append({
                'career_id': career_id,
                'career_name': career_name,
                'rule_based_score': rule_score,
                'semantic_score': semantic_score,
                'combined_score': combined_score,
                'matched_skills': matched_req + matched_pref,
                'missing_required_skills': missing_req
            })

        return sorted(results, key=lambda x: x['combined_score'], reverse=True)

    def evaluate_benchmark(
        self,
        candidate_profiles_path: str,
        ground_truth_path: str,
        career_profiles_path: Optional[str] = None,
        top_k: int = 5
    ) -> Dict[str, Any]:
        """
        Evaluates Precision@K, Recall@K, and F1@K on labeled dataset.
        Works offline with career_profiles.csv or online with database.
        """
        if not os.path.exists(candidate_profiles_path) or not os.path.exists(ground_truth_path):
            logger.warning("Benchmark files not found. Cannot run labeled evaluation.")
            return {
                'status': 'error',
                'message': 'Benchmark dataset files not found',
                'dataset_found': False
            }

        # Load career representations from career_profiles.csv if available
        careers = []
        if career_profiles_path and os.path.exists(career_profiles_path):
            with open(career_profiles_path, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    cid = int(row['career_id'])
                    req_skills = [s.strip() for s in row.get('required_skills', '').split(';') if s.strip()]
                    careers.append({
                        'career_id': cid,
                        'career_name': row.get('career_name', ''),
                        'description': row.get('description', ''),
                        'required_skills': req_skills,
                        'preferred_skills': []
                    })
        elif Database.check_connection():
            db_careers = Database.get_careers()
            for c in db_careers:
                cid = c['id']
                c_skills = Database.get_career_skills(cid) or []
                req_s = [s['skill_name'] for s in c_skills if s.get('is_required', 1) == 1]
                pref_s = [s['skill_name'] for s in c_skills if s.get('is_required', 0) == 0]
                careers.append({
                    'career_id': cid,
                    'career_name': c['career_name'],
                    'description': c.get('short_description', ''),
                    'required_skills': req_s,
                    'preferred_skills': pref_s
                })

        if not careers:
            return {'status': 'error', 'message': 'No career profiles available for evaluation', 'dataset_found': True}

        # Load ground truth: candidate_id -> set of relevant career_ids
        ground_truth: Dict[str, set] = {}
        with open(ground_truth_path, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                cand_id = str(row['candidate_id'])
                if int(row.get('relevance', 0)) == 1:
                    ground_truth.setdefault(cand_id, set()).add(int(row['career_id']))

        # Load candidate profiles
        candidates = []
        with open(candidate_profiles_path, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                cand_id = str(row['candidate_id'])
                skills = [s.strip() for s in row.get('skills', '').split(';') if s.strip()]
                context = (
                    f"{row.get('education', '')}. {row.get('experience', '')}. "
                    f"{row.get('projects', '')}. Skills: {row.get('skills', '')}"
                )
                candidates.append({
                    'candidate_id': cand_id,
                    'skills': skills,
                    'text': context,
                    'relevant_careers': ground_truth.get(cand_id, set())
                })

        if not candidates:
            return {'status': 'empty', 'message': 'No candidates loaded', 'dataset_found': True}

        metrics = {
            'rule_based': {'precision': 0.0, 'recall': 0.0, 'f1': 0.0},
            'sbert': {'precision': 0.0, 'recall': 0.0, 'f1': 0.0},
            'combined': {'precision': 0.0, 'recall': 0.0, 'f1': 0.0}
        }

        evaluated_count = 0

        for cand in candidates:
            cand_id = cand['candidate_id']
            relevant = cand['relevant_careers']
            if not relevant:
                continue

            evaluated_count += 1
            skills_set = set([s.lower() for s in cand['skills']])

            cand_scores = []
            for career in careers:
                cid = career['career_id']
                req_skills = career['required_skills']
                pref_skills = career.get('preferred_skills', [])

                matched_req = [s for s in req_skills if s.lower() in skills_set]
                matched_pref = [s for s in pref_skills if s.lower() in skills_set]

                req_s = (len(matched_req) / len(req_skills) * 100.0) if req_skills else 100.0
                pref_s = (len(matched_pref) / len(pref_skills) * 100.0) if pref_skills else 0.0
                rule_s = (0.80 * req_s) + (0.20 * pref_s)

                sem_s, _ = self.semantic_matcher.compute_semantic_similarity(
                    user_text=cand['text'],
                    career_data={
                        'career_id': cid,
                        'title': career['career_name'],
                        'description': career.get('description', ''),
                        'required_skills': req_skills,
                        'preferred_skills': pref_skills
                    }
                )

                comb_s = (rule_s * self.rule_weight) + (sem_s * self.semantic_weight)

                cand_scores.append({
                    'career_id': cid,
                    'rule_score': rule_s,
                    'sem_score': sem_s,
                    'comb_score': comb_s
                })

            for model_key, score_field in [
                ('rule_based', 'rule_score'),
                ('sbert', 'sem_score'),
                ('combined', 'comb_score')
            ]:
                sorted_recs = sorted(cand_scores, key=lambda x: x[score_field], reverse=True)[:top_k]
                retrieved_ids = set([r['career_id'] for r in sorted_recs])
                hits = len(retrieved_ids.intersection(relevant))

                prec = hits / top_k if top_k > 0 else 0.0
                rec = hits / len(relevant) if len(relevant) > 0 else 0.0
                f1 = (2 * prec * rec / (prec + rec)) if (prec + rec) > 0 else 0.0

                metrics[model_key]['precision'] += prec
                metrics[model_key]['recall'] += rec
                metrics[model_key]['f1'] += f1

        if evaluated_count > 0:
            for k in metrics:
                metrics[k]['precision'] = round(metrics[k]['precision'] / evaluated_count, 4)
                metrics[k]['recall'] = round(metrics[k]['recall'] / evaluated_count, 4)
                metrics[k]['f1'] = round(metrics[k]['f1'] / evaluated_count, 4)

        return {
            'status': 'success',
            'evaluated_candidates': evaluated_count,
            'top_k': top_k,
            'weights': {
                'rule_based_weight': self.rule_weight,
                'semantic_weight': self.semantic_weight
            },
            'metrics': metrics
        }


def get_matching_evaluator() -> MatchingEvaluator:
    return MatchingEvaluator()


if __name__ == '__main__':
    evaluator = get_matching_evaluator()
    base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
    cand_path = os.path.join(base_dir, 'dataset', 'candidate_profiles.csv')
    gt_path = os.path.join(base_dir, 'dataset', 'career_ground_truth.csv')
    car_path = os.path.join(base_dir, 'dataset', 'career_profiles.csv')

    print("Running benchmark evaluation on dataset...")
    res = evaluator.evaluate_benchmark(cand_path, gt_path, car_path, top_k=5)
    print(res)
