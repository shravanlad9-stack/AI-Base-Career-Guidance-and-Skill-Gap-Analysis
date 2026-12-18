import logging
from database.db import Database
from utils.profile import get_user_skills
from ml.career_matcher import CareerMatcher
from ml.skill_gap import SkillGapAnalyzer
from ml.roadmap_generator import RoadmapGenerator

logger = logging.getLogger(__name__)

def get_user_skill_distribution(user_id):
    """
    Groups user skills by taxonomy category for candidate analytics doughnut chart.
    """
    skills = get_user_skills(user_id) if Database.check_connection() else []
    dist = {}
    for s in skills:
        cat = s.get('skill_category') or s.get('category') or 'Technical'
        dist[cat] = dist.get(cat, 0) + 1

    if not dist:
        dist = {'Technical': 0}

    return {
        'labels': list(dist.keys()),
        'values': list(dist.values())
    }

def get_user_career_matches(user_id):
    """
    Retrieves top 5 career recommendation scores for horizontal bar chart.
    """
    matcher = CareerMatcher()
    result = matcher.evaluate_user_for_careers(user_id)
    top_5 = result.get('recommendations', [])[:5] if result.get('success') else []

    labels = [r['career_name'] for r in top_5]
    scores = [r['match_score'] for r in top_5]

    return {
        'labels': labels,
        'scores': scores,
        'recommendations': top_5
    }

def get_user_skill_gap_summary(user_id, career_id=10):
    """
    Retrieves matched, partial, and missing skill breakdown for doughnut chart.
    """
    analyzer = SkillGapAnalyzer()
    analysis = analyzer.analyze_skill_gap(user_id, career_id)

    return {
        'career_name': analysis.get('career_name', 'Target Role'),
        'matched_count': analysis.get('matched_count', 0),
        'partial_count': analysis.get('partial_count', 0),
        'missing_count': analysis.get('missing_count', 0),
        'skill_coverage': analysis.get('skill_coverage', 0.0),
        'gap_percentage': analysis.get('gap_percentage', 100.0)
    }

def get_user_learning_progress(user_id, career_id=10):
    """
    Retrieves roadmap milestone node status distribution.
    """
    gen = RoadmapGenerator()
    roadmap = gen.generate_roadmap(user_id, career_id)
    nodes = roadmap.get('nodes', [])

    not_started = sum(1 for n in nodes if n.get('status') == 'Not Started')
    in_progress = sum(1 for n in nodes if n.get('status') == 'In Progress')
    completed = sum(1 for n in nodes if n.get('status') == 'Completed')

    return {
        'total_skills': len(nodes),
        'completed': completed,
        'in_progress': in_progress,
        'not_started': not_started,
        'completion_percentage': roadmap.get('completion_percentage', 0.0)
    }

def get_admin_statistics():
    """
    Retrieves real system database counts for admin analytics.
    """
    if Database.check_connection():
        return Database.get_admin_dashboard_stats()
    return {
        'total_users': 2, 'total_careers': 20, 'total_skills': 30,
        'total_requirements': 110, 'total_resumes': 1, 'total_recommendations': 20,
        'total_gap_analyses': 5, 'total_roadmaps': 3
    }

def get_popular_careers(limit=5):
    """
    Retrieves most recommended careers list for admin analytics.
    """
    if Database.check_connection():
        res = Database.get_most_recommended_careers(limit)
        return res if res else []
    return []

def get_popular_skills(limit=10):
    """
    Retrieves most common candidate skills for admin analytics.
    """
    if Database.check_connection():
        res = Database.get_popular_user_skills(limit)
        return res if res else []
    return []

def get_common_skill_gaps(limit=10):
    """
    Retrieves most common missing skills for admin research analytics.
    """
    if Database.check_connection():
        res = Database.get_common_skill_gaps(limit)
        return res if res else []
    return []
