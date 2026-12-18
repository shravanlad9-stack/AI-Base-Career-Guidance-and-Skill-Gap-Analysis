import os
from flask import Blueprint, render_template, request, flash, redirect, url_for, session
from utils.auth import login_required
from database.db import Database
from ml.career_matcher import CareerMatcher
from ml.skill_gap import SkillGapAnalyzer
from utils.career_fallback import load_fallback_careers, load_fallback_career_skills

career_bp = Blueprint('career', __name__)

CATEGORIES = [
    'Software Development', 'Data Science', 'Data Analytics', 'Artificial Intelligence',
    'Machine Learning', 'Web Development', 'Mobile Development', 'Cloud Computing',
    'DevOps', 'Cybersecurity', 'Database', 'Testing and QA', 'UI/UX', 'Business Intelligence'
]

@career_bp.route('/careers', endpoint='careers', methods=['GET'])
@career_bp.route('/careers', endpoint='list_careers', methods=['GET'])
def careers():
    """
    Renders user-facing career directory with server-side search and filtering.
    """
    search = request.args.get('q', '').strip().lower()
    category = request.args.get('category', '').strip()
    demand = request.args.get('demand', '').strip()
    growth = request.args.get('growth', '').strip()

    if Database.check_connection():
        careers_list = Database.get_all_careers(
            active_only=True,
            search=search,
            category=category,
            demand=demand,
            growth=growth
        )
    else:
        all_c = load_fallback_careers()
        careers_list = []
        for c in all_c:
            if search and not (search in c['career_name'].lower() or search in c['category'].lower() or search in c['short_description'].lower()):
                continue
            if category and category != 'All' and c['category'] != category:
                continue
            if demand and demand != 'All' and c['demand_level'] != demand:
                continue
            if growth and growth != 'All' and c['growth_level'] != growth:
                continue
            careers_list.append(c)

    return render_template(
        'careers.html',
        careers=careers_list,
        categories=CATEGORIES,
        search=request.args.get('q', '').strip(),
        selected_category=category,
        selected_demand=demand,
        selected_growth=growth
    )


@career_bp.route('/career/<int:career_id>', methods=['GET'])
def career_detail(career_id):
    """
    Renders detailed career profile specification page.
    Displays career metadata, distinct Required Skills, and Preferred Skills.
    """
    if Database.check_connection():
        career_record = Database.get_career_by_id(career_id)
        skills_req = Database.get_career_skills(career_id)
    else:
        all_c = load_fallback_careers()
        career_record = next((c for c in all_c if c['id'] == career_id), None)
        skills_req = load_fallback_career_skills(career_record['career_name']) if career_record else []

    if not career_record or not career_record.get('is_active', 1):
        flash('Career role not found or currently inactive.', 'danger')
        return redirect(url_for('career.careers'))

    required_skills = [s for s in skills_req if s.get('is_required') == 1 or s.get('requirement_type') == 'Required']
    preferred_skills = [s for s in skills_req if s.get('is_required') == 0 or s.get('requirement_type') == 'Preferred']

    user_id = session.get('user_id')
    user_match = None
    if user_id:
        from ml.career_matcher import generate_career_recommendations
        res = generate_career_recommendations(user_id, top_k=20)
        if res.get('success'):
            all_matches = res.get('all_matches') or res.get('recommendations', [])
            user_match = next((r for r in all_matches if r['career_id'] == career_id), None)

    return render_template(
        'career_detail.html',
        career=career_record,
        skills=skills_req,
        required_skills=required_skills,
        preferred_skills=preferred_skills,
        user_match=user_match
    )


# ----------------------------------------------------------------------
# CAREER KNOWLEDGE BASE REST API ENDPOINTS
# ----------------------------------------------------------------------

@career_bp.route('/api/careers', methods=['GET'])
def api_get_careers():
    """
    API endpoint returning all structured career knowledge base profiles in JSON.
    Supports filtering by search query (?q= or ?search=), category (?category=),
    demand level (?demand=), growth level (?growth=), and skill name (?skill=).
    """
    from flask import jsonify
    search = request.args.get('q', request.args.get('search', '')).strip().lower()
    category = request.args.get('category', '').strip()
    demand = request.args.get('demand', '').strip()
    growth = request.args.get('growth', '').strip()
    skill = request.args.get('skill', '').strip()

    if Database.check_connection():
        careers_list = Database.get_all_careers(
            active_only=True,
            search=search,
            category=category,
            demand=demand,
            growth=growth,
            skill_name=skill
        )
    else:
        all_c = load_fallback_careers()
        careers_list = []
        for c in all_c:
            if search and not (search in c['career_name'].lower() or search in c['category'].lower() or search in c['short_description'].lower()):
                continue
            if category and category != 'All' and c['category'] != category:
                continue
            if demand and demand != 'All' and c['demand_level'] != demand:
                continue
            if growth and growth != 'All' and c['growth_level'] != growth:
                continue
            careers_list.append(c)

    return jsonify({
        'success': True,
        'count': len(careers_list),
        'careers': careers_list
    }), 200


@career_bp.route('/api/careers/<int:career_id>', methods=['GET'])
@career_bp.route('/api/career/<int:career_id>', methods=['GET'])
def api_get_career_by_id(career_id):
    """
    API endpoint returning single career profile with structured required and preferred skills.
    """
    from flask import jsonify
    if Database.check_connection():
        career_record = Database.get_career_by_id(career_id)
        skills_req = Database.get_career_skills(career_id)
    else:
        all_c = load_fallback_careers()
        career_record = next((c for c in all_c if c['id'] == career_id), None)
        skills_req = load_fallback_career_skills(career_record['career_name']) if career_record else []

    if not career_record:
        return jsonify({'success': False, 'error': 'Career profile not found'}), 404

    req_skills = [s for s in skills_req if s.get('is_required') == 1 or s.get('requirement_type') == 'Required']
    pref_skills = [s for s in skills_req if s.get('is_required') == 0 or s.get('requirement_type') == 'Preferred']

    return jsonify({
        'success': True,
        'career': career_record,
        'required_skills': req_skills,
        'preferred_skills': pref_skills,
        'all_skills': skills_req,
        'summary': {
            'required_skills_count': len(req_skills),
            'preferred_skills_count': len(pref_skills),
            'total_skills_count': len(skills_req)
        }
    }), 200


@career_bp.route('/api/careers/<int:career_id>/skills', methods=['GET'])
def api_get_career_skills(career_id):
    """
    API endpoint returning itemized skills for a specific career role.
    Optional query parameter: ?type=Required or ?type=Preferred
    """
    from flask import jsonify
    req_type = request.args.get('type')
    if Database.check_connection():
        career_record = Database.get_career_by_id(career_id)
        skills = Database.get_career_skills(career_id, requirement_type=req_type)
    else:
        all_c = load_fallback_careers()
        career_record = next((c for c in all_c if c['id'] == career_id), None)
        skills = load_fallback_career_skills(career_record['career_name'], requirement_type=req_type) if career_record else []

    if not career_record:
        return jsonify({'success': False, 'error': 'Career profile not found'}), 404

    return jsonify({
        'success': True,
        'career_id': career_id,
        'career_name': career_record.get('career_name'),
        'count': len(skills),
        'skills': skills
    }), 200


# PRODUCTION AI RECOMMENDATIONS MODULE
@career_bp.route('/recommendations', endpoint='recommendations', methods=['GET'])
@career_bp.route('/career/recommendations', endpoint='career_recommendations', methods=['GET'])
@login_required
def recommendations():
    """
    Executes production AI career matching engine and renders candidate recommendations.
    """
    user_id = session.get('user_id')

    from ml.career_matcher import generate_career_recommendations, CareerMatcher
    matcher = CareerMatcher()
    res = generate_career_recommendations(user_id, top_k=5)

    candidate_skills = matcher.get_candidate_skills(user_id)

    return render_template(
        'recommendations.html',
        success=res.get('success', False),
        blocked_reason=res.get('blocked_reason', ''),
        message=res.get('message', ''),
        is_stale=res.get('is_stale', False),
        model_name=res.get('model_name', 'Hybrid'),
        model_version=res.get('model_version', 'career-matcher-v1.0'),
        experiment_id=res.get('experiment_id', 'EXP-2026-002'),
        recommendations=res.get('recommendations', []),
        candidate_skills=candidate_skills,
        skills_count=len(candidate_skills)
    )


@career_bp.route('/recommendations/recalculate', methods=['POST'])
@login_required
def recalculate_recommendations():
    """Forces recalculation of candidate career recommendation match scores."""
    user_id = session.get('user_id')
    from ml.career_matcher import generate_career_recommendations
    generate_career_recommendations(user_id, top_k=5, force_recalculate=True)
    flash('AI career recommendation scores recalculated successfully!', 'success')
    return redirect(url_for('career.recommendations'))


@career_bp.route('/career/recommendation-history', methods=['GET'])
@login_required
def recommendation_history():
    """
    Displays recommendation history for the logged-in user.
    """
    user_id = session.get('user_id')
    from ml.career_matcher import generate_career_recommendations
    res = generate_career_recommendations(user_id, top_k=10)

    history_records = []
    if res.get('success'):
        for r in res['recommendations']:
            history_records.append({
                'date': '2026-08-14',
                'career_name': r['career_name'],
                'match_score': r['match_score'],
                'model_version': r['model_version'],
                'career_id': r['career_id']
            })

    return render_template('recommendation_history.html', history=history_records)


@career_bp.route('/career-matches', endpoint='career_matches', methods=['GET'])
@career_bp.route('/api/career-matches', endpoint='api_career_matches', methods=['GET'])
def api_career_matches():
    """
    Career Match Index API endpoint returning candidate skill compatibility across all active careers.
    Requires user session authentication.
    """
    from flask import jsonify
    user_id = session.get('user_id')
    if not user_id:
        return jsonify({'success': False, 'error': 'Unauthorized access. Please log in.'}), 401

    top_k = request.args.get('top_k', 20, type=int)
    force = request.args.get('force', 'false').lower() in ('true', '1')

    from ml.career_matcher import CareerMatcher
    from ml.model_config import REQUIRED_SKILL_WEIGHT, PREFERRED_SKILL_WEIGHT
    matcher = CareerMatcher()
    res = matcher.evaluate_user_for_careers(user_id, top_k=top_k, force_recalculate=force)

    if not res.get('success'):
        return jsonify({
            'success': False,
            'blocked_reason': res.get('blocked_reason'),
            'message': res.get('message'),
            'matches': []
        }), 200

    matches_output = []
    for r in res.get('recommendations', []):
        try:
            r_score = float(r.get('rule_based_score', r.get('weighted_skill_score', r.get('match_score', 0.0))) or 0.0)
        except (ValueError, TypeError):
            r_score = 0.0

        try:
            s_score = float(r.get('semantic_score', r_score) or 0.0)
        except (ValueError, TypeError):
            s_score = 0.0

        try:
            c_score = float(r.get('combined_score', r.get('match_score', 0.0)) or 0.0)
        except (ValueError, TypeError):
            c_score = 0.0

        try:
            sbert_sim = float(r.get('sbert_similarity', 0.0) or 0.0)
        except (ValueError, TypeError):
            sbert_sim = 0.0

        try:
            req_skill_match = float(r.get('required_skill_match', r_score) or 0.0)
        except (ValueError, TypeError):
            req_skill_match = 0.0

        try:
            pref_skill_match = float(r.get('preferred_skill_match', 0.0) or 0.0)
        except (ValueError, TypeError):
            pref_skill_match = 0.0

        matched_skill_names = [s['skill_name'] if isinstance(s, dict) else str(s) for s in r.get('matched_skills', [])]
        missing_req = r.get('missing_required_skills', [])

        matches_output.append({
            'career_id': r.get('career_id'),
            'career_name': r.get('career_name'),
            'careerName': r.get('career_name'),
            'category': r.get('category'),
            'match_score': c_score,
            'combined_score': c_score,
            'combinedScore': c_score,
            'compatibility_score': c_score,
            'rule_based_score': r_score,
            'ruleBasedScore': r_score,
            'semantic_score': s_score,
            'semanticScore': s_score,
            'sbert_similarity': sbert_sim,
            'required_skill_match': req_skill_match,
            'preferred_skill_match': pref_skill_match,
            'matched_required_skills': r.get('matched_required_skills', matched_skill_names),
            'missing_required_skills': missing_req,
            'missingRequiredSkills': missing_req,
            'matched_preferred_skills': r.get('matched_preferred_skills', []),
            'missing_preferred_skills': r.get('missing_preferred_skills', []),
            'matched_skills': matched_skill_names,
            'matchedSkills': matched_skill_names,
            'missing_skills': [s['skill_name'] if isinstance(s, dict) else str(s) for s in r.get('missing_skills', [])],
            'matched_skills_count': r.get('matched_skills_count', len(matched_skill_names)),
            'missing_skills_count': r.get('missing_skills_count', len(r.get('missing_skills', []))),
            'demand_level': r.get('demand_level', 'High'),
            'growth_level': r.get('growth_level', 'Fast'),
            'match_label': r.get('match_label', 'Match Evaluation')
        })

    from ml.model_config import MATCHING_CONFIG
    return jsonify({
        'success': True,
        'user_id': user_id,
        'candidate_skills': res.get('candidate_skills', []),
        'candidate_skills_count': res.get('skills_count', len(res.get('candidate_skills', []))),
        'weights': {
            'rule_based_weight': MATCHING_CONFIG.get('rule_based_weight', 0.70),
            'semantic_weight': MATCHING_CONFIG.get('semantic_weight', 0.30),
            'required_weight': REQUIRED_SKILL_WEIGHT,
            'preferred_weight': PREFERRED_SKILL_WEIGHT
        },
        'matching_formula': {
            'required_skill_weight': REQUIRED_SKILL_WEIGHT,
            'preferred_skill_weight': PREFERRED_SKILL_WEIGHT,
            'formula': '(Required Match % * 0.80) + (Preferred Match % * 0.20)'
        },
        'compatibility_formula': {
            'rule_based_weight': MATCHING_CONFIG.get('rule_based_weight', 0.70),
            'semantic_weight': MATCHING_CONFIG.get('semantic_weight', 0.30),
            'formula': '(RuleScore * 0.70) + (SemanticScore * 0.30)'
        },
        'count': len(matches_output),
        'matches': matches_output,
        'recommendations': matches_output
    }), 200


@career_bp.route('/api/career/recommendations', methods=['GET'])
def api_career_recommendations():
    """
    API endpoint returning career recommendations in JSON format.
    Requires user session authentication.
    """
    from flask import jsonify
    user_id = session.get('user_id')
    if not user_id:
        return jsonify({'success': False, 'error': 'Unauthorized access.'}), 401

    from ml.career_matcher import generate_career_recommendations
    res = generate_career_recommendations(user_id, top_k=5)

    if not res.get('success'):
        return jsonify({
            'success': False,
            'blocked_reason': res.get('blocked_reason'),
            'message': res.get('message')
        }), 200

    # Sanitize outputs for client JSON response
    sanitized_recs = []
    for r in res.get('recommendations', []):
        r_score = r.get('rule_based_score', r.get('weighted_skill_score', r.get('match_score', 0.0)))
        s_score = r.get('semantic_score', r_score)
        c_score = r.get('combined_score', r.get('match_score', 0.0))
        matched_skill_names = [s['skill_name'] if isinstance(s, dict) else str(s) for s in r.get('matched_skills', [])]
        missing_req = r.get('missing_required_skills', [])

        sanitized_recs.append({
            'rank': r.get('rank'),
            'career_id': r.get('career_id'),
            'career_name': r.get('career_name'),
            'careerName': r.get('career_name'),
            'category': r.get('category'),
            'match_score': c_score,
            'combined_score': c_score,
            'combinedScore': c_score,
            'compatibility_score': c_score,
            'rule_based_score': r_score,
            'ruleBasedScore': r_score,
            'semantic_score': s_score,
            'semanticScore': s_score,
            'match_label': r.get('match_label'),
            'required_skill_match': r.get('required_skill_match'),
            'preferred_skill_match': r.get('preferred_skill_match'),
            'matched_required_skills': r.get('matched_required_skills', []),
            'missing_required_skills': missing_req,
            'missingRequiredSkills': missing_req,
            'matched_preferred_skills': r.get('matched_preferred_skills', []),
            'missing_preferred_skills': r.get('missing_preferred_skills', []),
            'matched_skills': matched_skill_names,
            'matchedSkills': matched_skill_names,
            'weighted_skill_score': r_score,
            'sbert_similarity': r.get('sbert_similarity', 0.0),
            'tfidf_similarity': r.get('tfidf_similarity', 0.0),
            'explanation': r.get('explanation')
        })

    from ml.model_config import MATCHING_CONFIG
    return jsonify({
        'success': True,
        'recommendations': sanitized_recs,
        'data': {
            'model': res.get('model_name'),
            'model_version': res.get('model_version'),
            'experiment_id': res.get('experiment_id'),
            'dataset_version': res.get('dataset_version'),
            'matching_weights': {
                'rule_based_weight': MATCHING_CONFIG.get('rule_based_weight', 0.70),
                'semantic_weight': MATCHING_CONFIG.get('semantic_weight', 0.30)
            },
            'recommendations': sanitized_recs
        }
    })



# PHASE 9 CAREER COMPARISON MODULE
@career_bp.route('/career/compare', methods=['GET'])
@login_required
def compare_careers():
    """
    Renders side-by-side comparison matrix for up to 3 career roles.
    """
    user_id = session.get('user_id')

    if Database.check_connection():
        all_careers = Database.get_all_careers(active_only=True)
    else:
        all_careers = load_fallback_careers()

    # Get selected career IDs (maximum 3)
    career_ids = request.args.getlist('id', type=int)
    if not career_ids:
        # Default top 3 benchmark careers (Data Scientist, Machine Learning Engineer, Software Developer)
        career_ids = [c['id'] for c in all_careers[:3]]
    elif len(career_ids) > 3:
        flash('You can compare a maximum of 3 careers side-by-side.', 'warning')
        career_ids = career_ids[:3]

    matcher = CareerMatcher()
    analyzer = SkillGapAnalyzer()

    recs_result = matcher.evaluate_user_for_careers(user_id, top_k=20)
    recs_list = recs_result.get('recommendations', []) if isinstance(recs_result, dict) else []

    compared_list = []
    for c_id in career_ids:
        c_record = next((c for c in all_careers if c['id'] == c_id), None)
        if c_record:
            gap = analyzer.analyze_skill_gap(user_id, c_id)
            # Find match score
            match_item = next((r for r in recs_list if r.get('career_id') == c_id), {'match_score': 0.0})

            compared_list.append({
                'career': c_record,
                'match_score': match_item.get('match_score', 0.0),
                'skill_coverage': gap.get('skill_coverage', 0.0),
                'matched_count': gap.get('matched_count', 0),
                'missing_count': gap.get('missing_count', 0),
                'matched_skills': gap.get('matched_skills', []),
                'missing_skills': gap.get('missing_skills', [])
            })

    # Determine Best Current Match, Strongest Skill Alignment, and Largest Skill Gap
    best_match = max(compared_list, key=lambda x: x['match_score']) if compared_list else None
    strongest_alignment = max(compared_list, key=lambda x: x['skill_coverage']) if compared_list else None
    largest_gap = min(compared_list, key=lambda x: x['skill_coverage']) if compared_list else None

    return render_template(
        'career_compare.html',
        all_careers=all_careers,
        compared=compared_list,
        selected_ids=career_ids,
        best_match=best_match,
        strongest_alignment=strongest_alignment,
        largest_gap=largest_gap
    )


# PLACEHOLDER ENDPOINTS FOR FUTURE ML MODULES
@career_bp.route('/skill-gap', endpoint='skill_gap', methods=['GET'])
def skill_gap():
    """Placeholder route for career skill-gap analysis."""
    return redirect(url_for('skill_gap.skill_gap_default'))

@career_bp.route('/roadmap', endpoint='roadmap', methods=['GET'])
def roadmap():
    """Placeholder route for learning roadmap generation."""
    return redirect(url_for('roadmap.roadmap_default'))
