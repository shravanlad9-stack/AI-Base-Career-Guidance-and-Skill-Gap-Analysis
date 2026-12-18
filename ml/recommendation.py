import logging
from ml.career_matcher import CareerMatcher
from ml.skill_gap import SkillGapAnalyzer

logger = logging.getLogger(__name__)

class RecommendationEngine:
    """
    Orchestrates candidate skill matching, gap analysis, and top career recommendations.
    """

    def __init__(self):
        self.matcher = CareerMatcher()
        self.gap_analyzer = SkillGapAnalyzer()

    def generate_recommendations(self, user_skills, careers_list, top_n=5):
        """
        Generates ranked recommendations for all careers based on user skills.

        :param user_skills: List of user skills
        :param careers_list: List of career dicts (each having 'id', 'title', 'required_skills')
        :param top_n: Number of top recommendations to return
        :return: List of recommendation dicts sorted by match score
        """
        recommendations = []

        for career in careers_list:
            req_skills = career.get('required_skills', [])
            if isinstance(req_skills, str):
                req_skills = [s.strip() for s in req_skills.split(',') if s.strip()]

            score = self.matcher.calculate_match_score(user_skills, req_skills)
            gap = self.gap_analyzer.analyze(user_skills, req_skills)

            recommendations.append({
                "career_id": career.get('id'),
                "title": career.get('title'),
                "category": career.get('category'),
                "min_salary": career.get('min_salary'),
                "max_salary": career.get('max_salary'),
                "match_score": score,
                "matching_skills": gap['matching_skills'],
                "missing_skills": gap['missing_skills'],
                "coverage_percentage": gap['coverage_percentage']
            })

        # Sort descending by match score
        recommendations.sort(key=lambda x: x['match_score'], reverse=True)
        return recommendations[:top_n]
