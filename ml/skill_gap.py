import logging
from database.db import Database
from ml.skill_normalizer import SkillNormalizer
from utils.profile import get_user_skills
from utils.career_fallback import load_fallback_careers, load_fallback_career_skills

logger = logging.getLogger(__name__)

# CONFIGURATION CONSTANTS
LEVEL_MAP = {
    'none': 0,
    'beginner': 1,
    'intermediate': 2,
    'advanced': 3,
    'expert': 4
}

REV_LEVEL_MAP = {
    0: 'None',
    1: 'Beginner',
    2: 'Intermediate',
    3: 'Advanced',
    4: 'Expert'
}

SEVERITY_MULTIPLIERS = {
    'CRITICAL': 2.5,
    'HIGH': 2.0,
    'MEDIUM': 1.5,
    'LOW': 1.0
}

class SkillGapAnalyzer:
    """
    AI Skill Gap Analysis Engine comparing candidate skill vectors against target career requirements.
    Calculates proficiency matches, weighted skill coverage, proficiency gaps, severity, and gap priority scores.
    """

    def get_candidate_skill_levels(self, user_id):
        """
        Retrieves user skill inventory mapping normalized skill names to numerical proficiency levels.
        """
        user_skills_list = get_user_skills(user_id)

        cand_map = {}

        for s in user_skills_list:
            raw_name = s.get('skill_name', '')
            norm_name = SkillNormalizer.normalize_skill(raw_name)
            level_str = (s.get('skill_level') or 'Intermediate').strip().lower()
            num_level = LEVEL_MAP.get(level_str, 2)

            if norm_name:
                # Keep highest level if skill appears in multiple sources
                cand_map[norm_name.lower()] = max(cand_map.get(norm_name.lower(), 0), num_level)

        return cand_map

    def analyze_skill_gap(self, user_id, career_id):
        """
        Main Analysis Engine Method: Analyzes candidate skills against target career ID.
        """
        # Load Career Role Info
        if Database.check_connection():
            career = Database.get_career_by_id(career_id)
            req_skills = Database.get_career_skills(career_id)
        else:
            all_c = load_fallback_careers()
            career = next((c for c in all_c if c['id'] == career_id), None)
            req_skills = load_fallback_career_skills(career['career_name']) if career else []

        if not isinstance(career, dict):
            return {
                'error': 'Career role not found',
                'career_name': 'Unknown Career',
                'skill_coverage': 0.0,
                'gap_percentage': 100.0,
                'total_required_skills': 0
            }

        if not isinstance(req_skills, list):
            req_skills = []

        candidate_map = self.get_candidate_skill_levels(user_id)

        if not req_skills:
            return {
                'career_id': career_id,
                'career_name': career.get('career_name', ''),
                'category': career.get('category', ''),
                'short_description': career.get('short_description', ''),
                'skill_coverage': 100.0 if len(candidate_map) > 0 else 0.0,
                'gap_percentage': 0.0 if len(candidate_map) > 0 else 100.0,
                'matched_count': 0,
                'partial_count': 0,
                'missing_count': 0,
                'total_required_skills': 0,
                'matched_skills': [],
                'partial_skills': [],
                'missing_skills': [],
                'priority_gaps': [],
                'notice': 'This career has no defined skill requirements.'
            }

        total_weight = 0
        matched_weight = 0.0

        matched_skills = []
        partial_skills = []
        missing_skills = []
        priority_gaps = []
        detail_db_list = []

        for req in req_skills:
            skill_id = req.get('skill_id', 0)
            skill_name = req['skill_name']
            importance = req.get('importance', 3)
            req_level_str = (req.get('minimum_level') or 'Intermediate').strip().lower()
            req_num_level = LEVEL_MAP.get(req_level_str, 2)
            skill_type = req.get('skill_type', 'Technical')

            user_num_level = candidate_map.get(skill_name.lower(), 0)
            user_level_str = REV_LEVEL_MAP.get(user_num_level, 'None')

            total_weight += importance

            # Calculate Proficiency Match (0.0 to 1.0)
            if user_num_level >= req_num_level:
                proficiency_match = 1.0
                status = 'Matched'
            elif user_num_level > 0:
                proficiency_match = user_num_level / req_num_level
                status = 'Partial'
            else:
                proficiency_match = 0.0
                status = 'Missing'

            proficiency_gap = round(1.0 - proficiency_match, 2)
            matched_weight += (importance * proficiency_match)

            # Determine Severity Classification
            if status == 'Missing':
                if importance >= 5:
                    severity = 'CRITICAL'
                elif importance >= 4:
                    severity = 'HIGH'
                elif importance == 3:
                    severity = 'MEDIUM'
                else:
                    severity = 'LOW'
            elif status == 'Partial':
                if importance >= 4:
                    severity = 'HIGH'
                elif importance == 3:
                    severity = 'MEDIUM'
                else:
                    severity = 'LOW'
            else:
                severity = 'LOW'

            # Priority Score Calculation
            sev_mult = SEVERITY_MULTIPLIERS.get(severity, 1.0)
            priority_score = round(importance * proficiency_gap * sev_mult, 2)

            skill_item = {
                'skill_id': skill_id,
                'skill_name': skill_name,
                'skill_category': req.get('skill_category', 'Technical'),
                'skill_type': skill_type,
                'importance': importance,
                'user_level': user_level_str,
                'required_level': REV_LEVEL_MAP.get(req_num_level, 'Intermediate'),
                'user_num_level': user_num_level,
                'req_num_level': req_num_level,
                'proficiency_match': round(proficiency_match * 100, 1),
                'proficiency_gap': round(proficiency_gap * 100, 1),
                'status': status,
                'severity': severity,
                'priority_score': priority_score
            }

            detail_db_list.append({
                'skill_id': skill_id,
                'status': status,
                'user_level': user_level_str,
                'required_level': REV_LEVEL_MAP.get(req_num_level, 'Intermediate'),
                'importance': importance,
                'proficiency_gap': round(proficiency_gap * 100, 2),
                'priority_score': priority_score,
                'severity': severity
            })

            if status == 'Matched':
                matched_skills.append(skill_item)
            elif status == 'Partial':
                skill_item['advice'] = f"Improve {skill_name} proficiency from {user_level_str} to {REV_LEVEL_MAP.get(req_num_level, 'Intermediate')}."
                partial_skills.append(skill_item)
                priority_gaps.append(skill_item)
            else:
                skill_item['reason'] = f"{severity.capitalize()} skill required for {career['career_name']} currently missing from candidate profile."
                missing_skills.append(skill_item)
                priority_gaps.append(skill_item)

        # Calculate Overall Weighted Coverage & Skill Gap Index (SGI)
        skill_coverage = round((matched_weight / total_weight * 100.0) if total_weight > 0 else 0.0, 2)
        gap_percentage = round(max(0.0, 100.0 - skill_coverage), 2)

        # Sort priority gaps by priority_score descending
        priority_gaps.sort(key=lambda x: x['priority_score'], reverse=True)
        missing_skills.sort(key=lambda x: x['priority_score'], reverse=True)
        partial_skills.sort(key=lambda x: x['priority_score'], reverse=True)

        readiness_label = "High Readiness" if skill_coverage >= 75.0 else ("Moderate Readiness" if skill_coverage >= 50.0 else "Low Readiness")

        summary_dict = {
            'career_id': career_id,
            'career_name': career['career_name'],
            'category': career.get('category', 'Technical'),
            'short_description': career.get('short_description', ''),
            'skill_coverage': skill_coverage,
            'overall_readiness_score': skill_coverage,
            'readiness_label': readiness_label,
            'gap_percentage': gap_percentage,
            'matched_count': len(matched_skills),
            'partial_count': len(partial_skills),
            'missing_count': len(missing_skills),
            'total_required_skills': len(req_skills),

            'matched_skills': matched_skills,
            'partial_skills': partial_skills,
            'missing_skills': missing_skills,
            'priority_gaps': priority_gaps
        }

        # Save analysis to MySQL database if connected
        if Database.check_connection():
            Database.save_skill_gap_analysis(user_id, career_id, summary_dict, detail_db_list)

        return summary_dict
