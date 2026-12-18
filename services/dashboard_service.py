import logging
from database.db import Database
from utils.profile import (
    get_user_profile, get_user_education, get_user_skills,
    get_user_experience, get_user_projects, get_user_certifications,
    get_user_interests,
    get_profile_completion_details
)
from ml.career_matcher import CareerMatcher
from ml.skill_gap import SkillGapAnalyzer
from ml.roadmap_generator import RoadmapGenerator

logger = logging.getLogger(__name__)

def get_user_dashboard_stats(user_id):
    """
    Computes all real candidate metrics for dashboard command center.
    """
    profile = get_user_profile(user_id)
    skills = get_user_skills(user_id)
    education = get_user_education(user_id)
    experience = get_user_experience(user_id)
    projects = get_user_projects(user_id)
    certifications = get_user_certifications(user_id)
    interests = get_user_interests(user_id)

    completion_details = get_profile_completion_details(
        user_id,
        profile=profile,
        skills=skills,
        education=education,
        experience=experience,
        projects=projects,
        certifications=certifications,
        interests=interests
    )
    completion_pct = completion_details['percentage']

    resumes = Database.get_user_resumes(user_id) if Database.check_connection() else []
    resume_status = "Not Uploaded"
    resume_details = {
        'has_resume': False,
        'filename': '',
        'uploaded_at': '',
        'is_uploaded': False,
        'text_extracted': False,
        'skills_detected': False,
        'status_text': 'No resume uploaded'
    }

    if isinstance(resumes, list) and len(resumes) > 0:
        latest_res = resumes[0] if isinstance(resumes[0], dict) else {}
        st = latest_res.get('processing_status', 'uploaded')
        has_text = bool(latest_res.get('extracted_text') and str(latest_res.get('extracted_text')).strip())
        
        # Count resume-detected skills
        resume_skills_count = sum(1 for s in (skills or []) if s.get('source') == 'resume')
        has_skills = resume_skills_count > 0 or len(skills or []) > 0

        if st == 'completed':
            resume_status = "Analysis Complete"
        elif st == 'failed':
            resume_status = "Analysis Failed"
        else:
            resume_status = "Uploaded"

        resume_details = {
            'has_resume': True,
            'filename': latest_res.get('original_filename', 'Uploaded Resume'),
            'uploaded_at': str(latest_res.get('created_at', '') or latest_res.get('uploaded_at', '')),
            'is_uploaded': True,
            'text_extracted': has_text,
            'skills_detected': has_skills,
            'skills_count': resume_skills_count,
            'status_text': resume_status
        }

    matcher = CareerMatcher()
    # Keep the post-login dashboard responsive. Full SBERT scoring remains
    # available on the dedicated recommendations page; cached hybrid matches
    # are still returned here when they already exist.
    rec_result = matcher.evaluate_user_for_careers(user_id, top_k=5, enable_semantic=False)
    top_recs = rec_result.get('recommendations', []) if (isinstance(rec_result, dict) and rec_result.get('success')) else (rec_result if isinstance(rec_result, list) else [])
    top_match_score = top_recs[0]['match_score'] if (isinstance(top_recs, list) and len(top_recs) > 0 and isinstance(top_recs[0], dict)) else 0.0

    skills_list = skills if isinstance(skills, list) else []
    edu_list = education if isinstance(education, list) else []
    exp_list = experience if isinstance(experience, list) else []
    proj_list = projects if isinstance(projects, list) else []
    recs_list = top_recs if isinstance(top_recs, list) else []

    target_career_id = recs_list[0]['career_id'] if (len(recs_list) > 0 and isinstance(recs_list[0], dict) and 'career_id' in recs_list[0]) else 1
    analyzer = SkillGapAnalyzer()
    gap_analysis = analyzer.analyze_skill_gap(user_id, target_career_id)
    if not isinstance(gap_analysis, dict):
        gap_analysis = {}

    roadmap_gen = RoadmapGenerator()
    roadmap = roadmap_gen.generate_roadmap(user_id, target_career_id)
    if not isinstance(roadmap, dict):
        roadmap = {}

    nodes = roadmap.get('nodes', [])
    completed_nodes = [n for n in nodes if n.get('status') == 'Completed']
    in_progress_nodes = [n for n in nodes if n.get('status') == 'In Progress']

    return {
        'profile': profile,
        'profile_completion': completion_pct,
        'completion_details': completion_details,
        'skills_count': len(skills_list),
        'skills_list': skills_list,
        'education_count': len(edu_list),
        'experience_count': len(exp_list),
        'projects_count': len(proj_list),
        'resume_status': resume_status,
        'resume_details': resume_details,
        'has_resume': resume_details['has_resume'],
        'top_recommendations': recs_list,
        'top_match_score': top_match_score,
        'gap_analysis': gap_analysis,
        'skill_coverage': gap_analysis.get('skill_coverage', 0.0),
        'gap_percentage': gap_analysis.get('gap_percentage', 100.0),
        'missing_skills_count': gap_analysis.get('missing_count', 0),
        'roadmap': roadmap,
        'roadmap_nodes': nodes,
        'roadmap_completed_count': len(completed_nodes),
        'roadmap_total_count': len(nodes),
        'roadmap_completion': roadmap.get('completion_percentage', 0.0),
        'target_career_id': target_career_id,
        'target_career_name': gap_analysis.get('career_name', recs_list[0].get('career_name', 'Target Role') if recs_list else 'Software Developer')
    }

def get_intelligent_next_action(stats):
    """
    Determines next recommended action step for candidate based on current profile stage.
    """
    if stats['profile_completion'] < 80:
        return {
            'action': 'Complete Profile',
            'button_text': 'Update Profile Details',
            'url': '/profile',
            'badge': 'Step 1: Setup',
            'reason': 'Complete your education and career goals to improve career recommendation accuracy.'
        }
    elif not stats['has_resume']:
        return {
            'action': 'Upload Resume',
            'button_text': 'Upload Resume (PDF/DOCX)',
            'url': '/resume/upload',
            'badge': 'Step 2: Resume Intelligence',
            'reason': 'Upload your resume to extract candidate technical skills automatically.'
        }
    elif not stats['top_recommendations']:
        return {
            'action': 'Analyze Career Matches',
            'button_text': 'Run AI Career Matching',
            'url': '/recommendations',
            'badge': 'Step 3: AI Matching',
            'reason': 'Evaluate hybrid TF-IDF and SBERT vector match scores against 20 benchmark roles.'
        }
    elif stats['roadmap']['completion_percentage'] < 100:
        return {
            'action': 'Continue Learning Roadmap',
            'button_text': 'View Interactive Roadmap',
            'url': f"/roadmap/{stats['target_career_id']}",
            'badge': 'Step 4: Learning Path',
            'reason': f"Complete skill milestones to increase your coverage for {stats['target_career_name']}."
        }
    else:
        return {
            'action': 'Review Career Progress',
            'button_text': 'View Skill Analytics',
            'url': '/analytics',
            'badge': 'Career Ready',
            'reason': 'Track your skill distribution and market alignment metrics.'
        }
